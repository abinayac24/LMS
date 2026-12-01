"""Authentication use-cases: login, refresh (rotation + reuse detection), logout, profile.

Unit-of-work: every function commits explicitly, *before* raising when the failure itself
must be recorded (failed-attempt counters, audit rows, family revocation).
"""

import hashlib
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import func, insert, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.authz.engine import Authorizer, build_authorizer
from app.core.config import Settings
from app.core.errors import ForbiddenError, UnauthorizedError, ValidationFailedError
from app.db.tenant_context import bind_user
from app.modules.audit.service import RequestMeta, record_audit
from app.modules.auth.passwords import (
    check_password_strength,
    hash_password,
    needs_rehash,
    verify_dummy,
    verify_password,
)
from app.modules.auth.portal import Portal, assert_portal_allows
from app.modules.auth.schemas import ProfileOut, RoleOut, SessionData, TenantBrief, UserOut
from app.modules.auth.tokens import create_access_token, hash_refresh_token, new_refresh_token
from app.modules.identity.models import User, UserCredential, UserSession
from app.modules.identity.repository import (
    find_member_for_login,
    load_active_member,
    load_role_assignments,
)
from app.modules.tenants.resolver import TenantInfo


def _invalid_credentials() -> UnauthorizedError:
    # One message/code for unknown user, wrong password, locked and inactive accounts:
    # the response must not reveal which accounts exist.
    return UnauthorizedError("Invalid email or password", code="INVALID_CREDENTIALS")


def _invalid_refresh(code: str = "INVALID_REFRESH_TOKEN") -> UnauthorizedError:
    return UnauthorizedError("Session expired. Please sign in again.", code=code)


@dataclass(frozen=True)
class IssuedSession:
    session_id: uuid.UUID
    access_token: str
    expires_in: int
    refresh_token: str


async def _issue_session(
    db: AsyncSession,
    settings: Settings,
    tenant: TenantInfo,
    meta: RequestMeta,
    *,
    user_id: uuid.UUID,
    membership_id: uuid.UUID,
    user_type: str,
    family_id: uuid.UUID,
) -> IssuedSession:
    refresh_token = new_refresh_token()
    session_id = uuid.uuid4()
    await db.execute(
        insert(UserSession).values(
            id=session_id,
            tenant_id=tenant.id,
            user_id=user_id,
            family_id=family_id,
            refresh_token_hash=hash_refresh_token(settings, refresh_token),
            ip=meta.ip,
            user_agent=(meta.user_agent or "")[:512] or None,
            expires_at=datetime.now(UTC) + timedelta(days=settings.refresh_ttl_days),
        )
    )
    access_token, expires_in = create_access_token(
        settings,
        user_id=user_id,
        tenant_id=tenant.id,
        membership_id=membership_id,
        session_id=session_id,
        user_type=user_type,
    )
    return IssuedSession(session_id, access_token, expires_in, refresh_token)


async def build_profile(
    db: AsyncSession,
    authz: Authorizer,
    tenant: TenantInfo,
    *,
    user_id: uuid.UUID,
    email: str,
    full_name: str,
    user_type: str,
    must_change_password: bool = False,
) -> ProfileOut:
    assignments = await load_role_assignments(db, user_id)
    permissions = sorted(await authz.permissions())
    return ProfileOut(
        user=UserOut(id=user_id, email=email, full_name=full_name, user_type=user_type),
        tenant=TenantBrief(
            slug=tenant.slug, name=tenant.name, type=tenant.type, branding=tenant.branding
        ),
        roles=[
            RoleOut(
                key=a.role_key,
                name=a.role_name,
                scope_type=a.scope_type,
                scope_id=a.scope_id,
            )
            for a in assignments
        ],
        permissions=permissions,
        must_change_password=must_change_password,
    )


async def _session_data(
    db: AsyncSession,
    redis: Any,
    settings: Settings,
    tenant: TenantInfo,
    issued: IssuedSession,
    *,
    user_id: uuid.UUID,
    email: str,
    full_name: str,
    user_type: str,
    must_change_password: bool = False,
) -> SessionData:
    authz = build_authorizer(db, redis, settings.permission_cache_ttl_seconds, tenant.id, user_id)
    profile = await build_profile(
        db,
        authz,
        tenant,
        user_id=user_id,
        email=email,
        full_name=full_name,
        user_type=user_type,
        must_change_password=must_change_password,
    )
    return SessionData(
        **profile.model_dump(),
        access_token=issued.access_token,
        expires_in=issued.expires_in,
    )


async def login(
    db: AsyncSession,
    redis: Any,
    settings: Settings,
    tenant: TenantInfo,
    meta: RequestMeta,
    *,
    email: str,
    password: str,
    portal: Portal | None = None,
) -> tuple[SessionData, str]:
    """Returns ``(session payload, refresh token)``."""
    now = datetime.now(UTC)
    found = await find_member_for_login(db, email)

    if found is None:
        await verify_dummy(password)  # equalize timing with the real-user path
        await record_audit(
            db,
            tenant_id=tenant.id,
            action="auth.login.failed",
            meta=meta,
            metadata={
                "reason": "unknown_user",
                "email_hash": hashlib.sha256(email.encode()).hexdigest()[:16],
            },
        )
        await db.commit()
        raise _invalid_credentials()

    user, credential, membership = found.user, found.credential, found.membership

    async def fail(reason: str) -> UnauthorizedError:
        await record_audit(
            db,
            tenant_id=tenant.id,
            action="auth.login.failed",
            meta=meta,
            actor_user_id=user.id,
            entity_type="user",
            entity_id=user.id,
            metadata={"reason": reason},
        )
        await db.commit()
        return _invalid_credentials()

    if credential.locked_until is not None and credential.locked_until > now:
        await verify_dummy(password)
        raise await fail("locked")

    if not await verify_password(credential.password_hash, password):
        attempts = credential.failed_attempts + 1
        locked_until = None
        if attempts >= settings.lockout_max_attempts:
            locked_until = now + timedelta(minutes=settings.lockout_minutes)
            attempts = 0
            await record_audit(
                db,
                tenant_id=tenant.id,
                action="auth.account.locked",
                meta=meta,
                actor_user_id=user.id,
                entity_type="user",
                entity_id=user.id,
                metadata={"locked_until": locked_until.isoformat()},
            )
        await db.execute(
            update(UserCredential)
            .where(UserCredential.user_id == user.id)
            .values(failed_attempts=attempts, locked_until=locked_until)
        )
        raise await fail("bad_password")

    if user.status != "active" or membership.status != "active":
        raise await fail("inactive")

    # Right password but the wrong portal: say so (the password proves it is the account holder).
    assert_portal_allows(portal, membership.user_type)

    # --- success ---
    new_hash = await hash_password(password) if needs_rehash(credential.password_hash) else None
    await db.execute(
        update(UserCredential)
        .where(UserCredential.user_id == user.id)
        .values(
            failed_attempts=0,
            locked_until=None,
            **({"password_hash": new_hash} if new_hash else {}),
        )
    )
    await db.execute(update(User).where(User.id == user.id).values(last_login_at=now))
    await bind_user(db, user.id)

    issued = await _issue_session(
        db,
        settings,
        tenant,
        meta,
        user_id=user.id,
        membership_id=membership.id,
        user_type=membership.user_type,
        family_id=uuid.uuid4(),
    )
    await record_audit(
        db,
        tenant_id=tenant.id,
        action="auth.login.success",
        meta=meta,
        actor_user_id=user.id,
        entity_type="session",
        entity_id=issued.session_id,
    )
    data = await _session_data(
        db,
        redis,
        settings,
        tenant,
        issued,
        user_id=user.id,
        email=str(user.email),
        full_name=user.full_name,
        user_type=membership.user_type,
        must_change_password=credential.must_change_password,
    )
    await db.commit()
    return data, issued.refresh_token


async def _revoke_family(
    db: AsyncSession, tenant_id: uuid.UUID, family_id: uuid.UUID, reason: str, now: datetime
) -> None:
    """End a whole token family. Already-rotated rows are included on purpose: their access
    tokens would otherwise stay valid until expiry after a logout or a detected token theft."""
    await db.execute(
        update(UserSession)
        .where(
            UserSession.tenant_id == tenant_id,
            UserSession.family_id == family_id,
            or_(UserSession.revoked_at.is_(None), UserSession.revoked_reason == "rotated"),
        )
        .values(revoked_at=func.coalesce(UserSession.revoked_at, now), revoked_reason=reason)
    )


async def refresh(
    db: AsyncSession,
    redis: Any,
    settings: Settings,
    tenant: TenantInfo,
    meta: RequestMeta,
    *,
    refresh_token: str | None,
    portal: Portal | None = None,
) -> tuple[SessionData, str]:
    if not refresh_token:
        raise _invalid_refresh()
    now = datetime.now(UTC)
    # Row lock serializes concurrent refreshes of the same token.
    row = (
        await db.execute(
            select(UserSession)
            .where(UserSession.refresh_token_hash == hash_refresh_token(settings, refresh_token))
            .with_for_update()
        )
    ).scalar_one_or_none()
    if row is None:
        raise _invalid_refresh()

    if row.revoked_at is not None:
        if row.revoked_reason == "rotated":
            age = (now - row.revoked_at).total_seconds()
            if age <= settings.refresh_reuse_grace_seconds:
                # Benign race (e.g. two tabs): reject this call, keep the new session alive.
                raise _invalid_refresh("REFRESH_CONFLICT")
            await _revoke_family(db, tenant.id, row.family_id, "reuse_detected", now)
            await record_audit(
                db,
                tenant_id=tenant.id,
                action="auth.refresh.reuse_detected",
                meta=meta,
                actor_user_id=row.user_id,
                entity_type="session",
                entity_id=row.id,
                metadata={"family_id": str(row.family_id)},
            )
            await db.commit()
        raise _invalid_refresh()

    if row.expires_at <= now:
        raise _invalid_refresh()

    member = await load_active_member(db, row.user_id, row.id)
    if member is None or member.membership_status != "active" or member.user_status != "active":
        await _revoke_family(db, tenant.id, row.family_id, "admin", now)
        await db.commit()
        raise _invalid_refresh()

    assert_portal_allows(portal, member.user_type)  # before the token is rotated
    await bind_user(db, row.user_id)
    await db.execute(
        update(UserSession)
        .where(UserSession.id == row.id)
        .values(revoked_at=now, revoked_reason="rotated", last_used_at=now)
    )
    issued = await _issue_session(
        db,
        settings,
        tenant,
        meta,
        user_id=row.user_id,
        membership_id=member.membership_id,
        user_type=member.user_type,
        family_id=row.family_id,
    )
    await record_audit(
        db,
        tenant_id=tenant.id,
        action="auth.refresh.success",
        meta=meta,
        actor_user_id=row.user_id,
        entity_type="session",
        entity_id=issued.session_id,
    )
    data = await _session_data(
        db,
        redis,
        settings,
        tenant,
        issued,
        user_id=row.user_id,
        email=member.email,
        full_name=member.full_name,
        user_type=member.user_type,
        must_change_password=member.must_change_password,
    )
    await db.commit()
    return data, issued.refresh_token


async def logout(
    db: AsyncSession,
    settings: Settings,
    tenant: TenantInfo,
    meta: RequestMeta,
    *,
    refresh_token: str | None,
) -> None:
    """Idempotent: always succeeds. Revokes the whole token family of the presented cookie."""
    if not refresh_token:
        return
    now = datetime.now(UTC)
    row = (
        await db.execute(
            select(UserSession).where(
                UserSession.refresh_token_hash == hash_refresh_token(settings, refresh_token)
            )
        )
    ).scalar_one_or_none()
    if row is None:
        return
    await _revoke_family(db, tenant.id, row.family_id, "logout", now)
    await record_audit(
        db,
        tenant_id=tenant.id,
        action="auth.logout",
        meta=meta,
        actor_user_id=row.user_id,
        entity_type="session",
        entity_id=row.id,
    )
    await db.commit()


async def change_password(
    db: AsyncSession,
    settings: Settings,
    tenant: TenantInfo,
    meta: RequestMeta,
    *,
    user_id: uuid.UUID,
    session_id: uuid.UUID,
    current_password: str,
    new_password: str,
) -> None:
    """Replace the password (also the forced first-login change).

    Requires the current password, applies the strength rule, rejects reuse, ends every other
    session of the user and clears the must-change flag. Wrong current passwords count toward
    the same lockout as failed logins.
    """
    now = datetime.now(UTC)
    credential = await db.scalar(
        select(UserCredential).where(UserCredential.user_id == user_id).with_for_update()
    )
    if credential is None:
        raise UnauthorizedError("Session is no longer valid", code="SESSION_INVALID")
    if credential.locked_until is not None and credential.locked_until > now:
        raise ForbiddenError("Too many failed attempts. Try again later.", code="ACCOUNT_LOCKED")

    if not await verify_password(credential.password_hash, current_password):
        attempts = credential.failed_attempts + 1
        locked_until = None
        if attempts >= settings.lockout_max_attempts:
            locked_until = now + timedelta(minutes=settings.lockout_minutes)
            attempts = 0
        await db.execute(
            update(UserCredential)
            .where(UserCredential.user_id == user_id)
            .values(failed_attempts=attempts, locked_until=locked_until)
        )
        await record_audit(
            db,
            tenant_id=tenant.id,
            action="auth.password.change_failed",
            meta=meta,
            actor_user_id=user_id,
            entity_type="user",
            entity_id=user_id,
        )
        await db.commit()
        raise ValidationFailedError(
            "Current password is incorrect",
            details=[{"field": "currentPassword", "message": "Incorrect password"}],
        )

    check_password_strength(new_password, "newPassword")
    if new_password == current_password or await verify_password(
        credential.password_hash, new_password
    ):
        raise ValidationFailedError(
            "Choose a different password",
            details=[
                {"field": "newPassword", "message": "The new password must differ from the old one"}
            ],
        )

    await db.execute(
        update(UserCredential)
        .where(UserCredential.user_id == user_id)
        .values(
            password_hash=await hash_password(new_password),
            must_change_password=False,
            password_changed_at=now,
            failed_attempts=0,
            locked_until=None,
        )
    )
    # Sign out everywhere else (a stolen/old session must not outlive the password change).
    current_family = await db.scalar(
        select(UserSession.family_id).where(UserSession.id == session_id)
    )
    await db.execute(
        update(UserSession)
        .where(
            UserSession.user_id == user_id,
            UserSession.tenant_id == tenant.id,
            UserSession.family_id != current_family,
            or_(UserSession.revoked_at.is_(None), UserSession.revoked_reason == "rotated"),
        )
        .values(
            revoked_at=func.coalesce(UserSession.revoked_at, now), revoked_reason="password_changed"
        )
    )
    await record_audit(
        db,
        tenant_id=tenant.id,
        action="auth.password.changed",
        meta=meta,
        actor_user_id=user_id,
        entity_type="user",
        entity_id=user_id,
    )
    await db.commit()
