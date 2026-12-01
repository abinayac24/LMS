"""Platform use-cases: sign-in, institution provisioning and management, invitations, dashboard.

Tenant isolation is never bypassed here. A platform session has NO tenant; whenever tenant-owned
rows are needed the code names ONE tenant with ``switch_tenant`` (RLS then limits every query to
it) and clears it again. Creating and suspending tenants goes through the SECURITY DEFINER
functions of migration 0005, which themselves require the platform flag.
"""

import secrets
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import func, insert, select, text, update
from sqlalchemy.exc import IntegrityError

from app.core.config import Settings
from app.core.errors import (
    BusinessRuleError,
    ConflictError,
    NotFoundError,
    UnauthorizedError,
)
from app.db.tenant_context import clear_tenant, switch_tenant
from app.modules.audit.service import RequestMeta
from app.modules.auth.passwords import verify_dummy, verify_password
from app.modules.identity.models import Role, TenantMembership, User, UserCredential, UserRole
from app.modules.institution.models import Institution
from app.modules.notifications.email import send_emails_detailed
from app.modules.notifications.smtp_config import enforce_public_target
from app.modules.notifications.templates import invitation_email
from app.modules.platform import schemas as s
from app.modules.platform.audit import record_platform_audit
from app.modules.platform.deps import PlatformContext
from app.modules.platform.email_settings import resolve_platform_smtp
from app.modules.platform.models import PlatformAdmin, UserInvitation
from app.modules.platform.security import create_platform_token, hash_invitation_token
from app.modules.tenants.models import Tenant
from app.modules.tenants.provisioning import create_member, provision_system_roles

LOCKOUT_ATTEMPTS = 5
LOCKOUT_MINUTES = 15


# --------------------------------------------------------------------------- sign-in
def _invalid() -> UnauthorizedError:
    return UnauthorizedError("Invalid email or password", code="INVALID_CREDENTIALS")


async def platform_login(
    ctx_db: Any, settings: Settings, meta: RequestMeta, email: str, password: str
) -> tuple[PlatformAdmin, str, int]:
    db = ctx_db
    now = datetime.now(UTC)
    admin = await db.scalar(
        select(PlatformAdmin).where(PlatformAdmin.email == email.strip().lower())
    )

    async def fail(reason: str, admin_id: uuid.UUID | None) -> UnauthorizedError:
        await record_platform_audit(
            db,
            action="platform.login.failed",
            meta=meta,
            actor_admin_id=admin_id,
            outcome="failed",
            metadata={"reason": reason},  # never the email or password as typed
        )
        await db.commit()
        return _invalid()

    if admin is None:
        await verify_dummy(password)
        raise await fail("unknown_admin", None)
    if admin.locked_until is not None and admin.locked_until > now:
        await verify_dummy(password)
        raise await fail("locked", admin.id)
    if not await verify_password(admin.password_hash, password):
        attempts = admin.failed_attempts + 1
        locked_until = None
        if attempts >= LOCKOUT_ATTEMPTS:
            locked_until, attempts = now + timedelta(minutes=LOCKOUT_MINUTES), 0
        await db.execute(
            update(PlatformAdmin)
            .where(PlatformAdmin.id == admin.id)
            .values(failed_attempts=attempts, locked_until=locked_until)
        )
        raise await fail("bad_password", admin.id)
    if admin.status != "active":
        raise await fail("disabled", admin.id)

    await db.execute(
        update(PlatformAdmin)
        .where(PlatformAdmin.id == admin.id)
        .values(failed_attempts=0, locked_until=None, last_login_at=now)
    )
    await record_platform_audit(
        db, action="platform.login.success", meta=meta, actor_admin_id=admin.id
    )
    await db.commit()
    token, expires_in = create_platform_token(settings, admin.id)
    return admin, token, expires_in


# ------------------------------------------------------------------------ invitations
def invite_url(settings: Settings, slug: str, token: str) -> str:
    """Link to the institution's own sign-in host (``LOGIN_URL_TEMPLATE`` with ``{slug}``)."""
    base = settings.login_url_template.replace("{slug}", slug)
    root = base[: -len("/login")] if base.endswith("/login") else base.rstrip("/")
    # The token is in the URL fragment: browsers never send it to a server, so it cannot reach
    # proxy/access logs or Referer headers. ``tenant`` lets the development proxy (one fixed dev
    # slug) pick the right institution; in production the host decides and it is ignored.
    return f"{root}/accept-invitation?tenant={slug}#token={token}"


async def _issue_invitation(
    ctx: PlatformContext, tenant_id: uuid.UUID, user_id: uuid.UUID
) -> tuple[str, datetime]:
    """New single-use token for a user of the CURRENT tenant; older pending ones are expired."""
    db = ctx.db
    now = datetime.now(UTC)
    await db.execute(
        update(UserInvitation)
        .where(UserInvitation.user_id == user_id, UserInvitation.accepted_at.is_(None))
        .values(expires_at=now)
    )
    token = secrets.token_urlsafe(32)
    expires = now + timedelta(hours=ctx.settings.invitation_ttl_hours)
    await db.execute(
        insert(UserInvitation).values(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            user_id=user_id,
            token_hash=hash_invitation_token(token),
            expires_at=expires,
        )
    )
    return token, expires


async def _send_invitation(
    ctx: PlatformContext,
    *,
    tenant_id: uuid.UUID,
    slug: str,
    institution: str,
    to: str,
    full_name: str,
    token: str,
) -> bool:
    """Send AFTER the transaction committed; never raises. The audit row records only whether the
    mail server accepted it (no link, no token)."""
    settings = ctx.settings
    config, _source = await resolve_platform_smtp(ctx.db, settings)
    mail = invitation_email(
        to=to,
        full_name=full_name,
        institution=institution,
        accept_url=invite_url(settings, slug, token),
        expires_hours=settings.invitation_ttl_hours,
    )
    error = (
        await send_emails_detailed(config, [mail], enforce_public=enforce_public_target(settings))
    )[0]
    await record_platform_audit(
        ctx.db,
        action="onboarding.invitation_sent" if error is None else "onboarding.invitation_failed",
        meta=ctx.meta,
        actor_admin_id=ctx.admin_id,
        entity_type="institution",
        entity_id=tenant_id,
        tenant_id=tenant_id,
        outcome="success" if error is None else "failed",
        metadata={"admin_email": to, "delivered": error is None},
    )
    await ctx.db.commit()
    return error is None


# ----------------------------------------------------------------------- provisioning
async def provision_institution(
    ctx: PlatformContext, body: s.InstitutionCreate
) -> s.ProvisionResult:
    """Create the tenant, its system roles, institution record, first Institution Admin and an
    invitation in ONE transaction: any failure rolls everything back (no half-created institution).
    Duplicate submissions are serialised by an advisory lock on the code and rejected by the
    unique slug / email constraints."""
    db = ctx.db
    slug = body.code.lower()
    await db.execute(
        text("SELECT pg_advisory_xact_lock(hashtext('platform:provision:' || :s))"), {"s": slug}
    )
    if await db.scalar(select(Tenant.id).where(Tenant.slug == slug)) is not None:
        raise ConflictError("An institution with this code already exists", code="DUPLICATE")

    try:
        tenant_id = (
            await db.execute(
                text("SELECT platform_create_tenant(:n, :s, :t, :tz)"),
                {"n": body.name, "s": slug, "t": body.institution_type, "tz": body.timezone},
            )
        ).scalar_one()
        await switch_tenant(db, tenant_id)  # every tenant-owned row below uses this tenant id
        await provision_system_roles(db, tenant_id)
        institution = await db.scalar(select(Institution).where(Institution.tenant_id == tenant_id))
        assert institution is not None
        institution.institution_code = body.code.upper()
        institution.primary_email = body.contact_email
        institution.primary_phone = body.contact_phone
        institution.address_line_1 = body.address
        await db.flush()

        # The first administrator gets a random, never-disclosed password: nobody can sign in
        # until the invitation is accepted and a password is chosen.
        member = await create_member(
            db,
            tenant_id,
            email=body.admin_email,
            full_name=body.admin_name,
            password=secrets.token_urlsafe(48),
            role_key="institution_admin",
        )
        await db.execute(
            update(UserCredential)
            .where(UserCredential.user_id == member.user_id)
            .values(must_change_password=True)
        )
        token, expires = await _issue_invitation(ctx, tenant_id, member.user_id)
        common = {"actor_admin_id": ctx.admin_id, "meta": ctx.meta, "tenant_id": tenant_id}
        await record_platform_audit(
            db,
            action="institution.created",
            entity_type="institution",
            entity_id=tenant_id,
            metadata={"name": body.name, "code": body.code.upper(), "type": body.institution_type},
            **common,
        )
        await record_platform_audit(
            db,
            action="institution_admin.created",
            entity_type="user",
            entity_id=member.user_id,
            metadata={"email": body.admin_email, "full_name": body.admin_name},
            **common,
        )
        await record_platform_audit(
            db,
            action="onboarding.invitation_created",
            entity_type="user",
            entity_id=member.user_id,
            metadata={"expires_at": expires.isoformat()},
            **common,
        )
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()  # nothing of the institution survives
        text_ = str(exc.orig)
        if "uq_users_email" in text_:
            raise ConflictError(
                "This administrator email address is already registered on the platform",
                code="ADMIN_EMAIL_IN_USE",
            ) from exc
        if "uq_tenants_slug" in text_:
            raise ConflictError(
                "An institution with this code already exists", code="DUPLICATE"
            ) from exc
        raise

    sent = await _send_invitation(
        ctx,
        tenant_id=tenant_id,
        slug=slug,
        institution=body.name,
        to=body.admin_email,
        full_name=body.admin_name,
        token=token,
    )
    detail = await institution_detail(ctx, tenant_id)
    return s.ProvisionResult(institution=detail, invitation_email_sent=sent)


# ------------------------------------------------------------------------ read models
async def _summary_row(t: Tenant) -> s.InstitutionSummary:
    return s.InstitutionSummary(
        id=t.id,
        name=t.name,
        slug=t.slug,
        institution_type=t.type,
        status=t.status,
        created_at=t.created_at,
    )


async def institution_detail(ctx: PlatformContext, tenant_id: uuid.UUID) -> s.InstitutionDetail:
    db = ctx.db
    tenant = await db.get(Tenant, tenant_id)
    if tenant is None:
        raise NotFoundError("Institution not found")
    summary = await _summary_row(tenant)
    await switch_tenant(db, tenant_id)
    try:
        institution = await db.scalar(select(Institution).where(Institution.tenant_id == tenant_id))
        members = int(
            await db.scalar(
                select(func.count(TenantMembership.id)).where(TenantMembership.status == "active")
            )
            or 0
        )
        rows = (
            await db.execute(
                select(
                    User.id,
                    User.full_name,
                    User.email,
                    TenantMembership.status,
                    UserCredential.must_change_password,
                )
                .join(UserRole, UserRole.user_id == User.id)
                .join(Role, Role.id == UserRole.role_id)
                .join(TenantMembership, TenantMembership.user_id == User.id)
                .outerjoin(UserCredential, UserCredential.user_id == User.id)
                .where(Role.key == "institution_admin", UserRole.scope_type == "tenant")
                .order_by(User.full_name)
            )
        ).all()
        pending: dict[uuid.UUID, datetime] = {}
        if rows:
            for user_id, expires_at in (
                await db.execute(
                    select(UserInvitation.user_id, func.max(UserInvitation.expires_at))
                    .where(UserInvitation.accepted_at.is_(None))
                    .group_by(UserInvitation.user_id)
                )
            ).all():
                pending[user_id] = expires_at
        now = datetime.now(UTC)
        admins = []
        for user_id, name, email, membership_status, must_change in rows:
            if membership_status != "active":
                state = "suspended"
            elif not must_change:
                state = "active"
            elif pending.get(user_id) is not None and pending[user_id] > now:
                state = "invited"
            else:
                state = "invitation_expired"
            admins.append(
                s.InstitutionAdminOut(
                    user_id=user_id,
                    full_name=name,
                    email=email,
                    state=state,
                    invitation_expires_at=pending.get(user_id) if state == "invited" else None,
                )
            )
    finally:
        await clear_tenant(db)
    return s.InstitutionDetail(
        **summary.model_dump(),
        institution_code=institution.institution_code if institution else None,
        contact_email=institution.primary_email if institution else None,
        contact_phone=institution.primary_phone if institution else None,
        address=institution.address_line_1 if institution else None,
        timezone=tenant.timezone,
        member_count=members,
        admins=admins,
    )


async def dashboard(ctx: PlatformContext) -> s.DashboardOut:
    db = ctx.db
    tenants = list((await db.execute(select(Tenant).order_by(Tenant.created_at.desc()))).scalars())
    total_users = 0
    for t in tenants:  # one explicit tenant context at a time; RLS limits each count to it
        await switch_tenant(db, t.id)
        total_users += int(
            await db.scalar(
                select(func.count(TenantMembership.id)).where(TenantMembership.status == "active")
            )
            or 0
        )
    await clear_tenant(db)
    active = sum(1 for t in tenants if t.status == "active")
    return s.DashboardOut(
        total_institutions=len(tenants),
        active_institutions=active,
        inactive_institutions=len(tenants) - active,
        total_users=total_users,
        recent_institutions=[await _summary_row(t) for t in tenants[:5]],
    )


# ------------------------------------------------------------------------ management
async def update_institution(
    ctx: PlatformContext, tenant_id: uuid.UUID, body: s.InstitutionUpdate
) -> s.InstitutionDetail:
    db = ctx.db
    tenant = await db.get(Tenant, tenant_id)
    if tenant is None:
        raise NotFoundError("Institution not found")
    changes = body.model_dump(exclude_unset=True)
    await switch_tenant(db, tenant_id)
    institution = await db.scalar(select(Institution).where(Institution.tenant_id == tenant_id))
    before = {
        "name": tenant.name,
        "institution_type": tenant.type,
        "contact_email": institution.primary_email if institution else None,
        "contact_phone": institution.primary_phone if institution else None,
        "address": institution.address_line_1 if institution else None,
    }
    if "name" in changes and changes["name"] is not None:
        tenant.name = changes["name"]
        if institution:
            institution.display_name = changes["name"]
    if "institution_type" in changes and changes["institution_type"] is not None:
        tenant.type = changes["institution_type"]
        if institution:
            institution.institution_type = changes["institution_type"]
    if institution:
        if "contact_email" in changes:
            institution.primary_email = changes["contact_email"]
        if "contact_phone" in changes:
            institution.primary_phone = changes["contact_phone"]
        if "address" in changes:
            institution.address_line_1 = changes["address"]
    await db.flush()
    after = {k: changes.get(k, v) for k, v in before.items()}
    changed = sorted(k for k in before if before[k] != after[k])
    await clear_tenant(db)
    if changed:
        await record_platform_audit(
            db,
            action="institution.updated",
            meta=ctx.meta,
            actor_admin_id=ctx.admin_id,
            entity_type="institution",
            entity_id=tenant_id,
            tenant_id=tenant_id,
            metadata={
                "fields": changed,
                "before": {k: before[k] for k in changed},
                "after": {k: after[k] for k in changed},
            },
        )
    await db.commit()
    return await institution_detail(ctx, tenant_id)


async def set_institution_status(
    ctx: PlatformContext, tenant_id: uuid.UUID, *, active: bool
) -> s.InstitutionDetail:
    """Suspend or reactivate. Data is untouched; the tenant resolver refuses inactive tenants on
    every request, so sign-in and existing sessions stop immediately."""
    db = ctx.db
    tenant = await db.get(Tenant, tenant_id)
    if tenant is None:
        raise NotFoundError("Institution not found")
    target = "active" if active else "suspended"
    if tenant.status == target:
        return await institution_detail(ctx, tenant_id)
    if active and tenant.status not in ("suspended", "pending"):
        raise BusinessRuleError(
            f"A {tenant.status} institution cannot be activated", code="INVALID_TRANSITION"
        )
    if not active and tenant.status != "active":
        raise BusinessRuleError(
            f"A {tenant.status} institution cannot be deactivated", code="INVALID_TRANSITION"
        )
    previous = tenant.status
    await db.execute(
        text("SELECT platform_set_tenant_status(:i, :s)"), {"i": tenant_id, "s": target}
    )
    await record_platform_audit(
        db,
        action="institution.activated" if active else "institution.deactivated",
        meta=ctx.meta,
        actor_admin_id=ctx.admin_id,
        entity_type="institution",
        entity_id=tenant_id,
        tenant_id=tenant_id,
        metadata={"from": previous, "to": target},
    )
    await db.commit()
    db.expire_all()
    return await institution_detail(ctx, tenant_id)


async def resend_invitation(
    ctx: PlatformContext, tenant_id: uuid.UUID, user_id: uuid.UUID
) -> s.InvitationResult:
    db = ctx.db
    tenant = await db.get(Tenant, tenant_id)
    if tenant is None:
        raise NotFoundError("Institution not found")
    await switch_tenant(db, tenant_id)
    row = (
        await db.execute(
            select(User.full_name, User.email, UserCredential.must_change_password)
            .join(UserRole, UserRole.user_id == User.id)
            .join(Role, Role.id == UserRole.role_id)
            .outerjoin(UserCredential, UserCredential.user_id == User.id)
            .where(
                User.id == user_id,
                Role.key == "institution_admin",
                UserRole.scope_type == "tenant",
            )
        )
    ).first()
    if row is None:
        await clear_tenant(db)
        raise NotFoundError("Administrator not found")
    full_name, email, must_change = row
    if not must_change:
        await clear_tenant(db)
        raise BusinessRuleError(
            "This administrator has already activated the account", code="ALREADY_ACTIVATED"
        )
    token, expires = await _issue_invitation(ctx, tenant_id, user_id)
    await clear_tenant(db)
    await record_platform_audit(
        db,
        action="onboarding.invitation_created",
        meta=ctx.meta,
        actor_admin_id=ctx.admin_id,
        entity_type="user",
        entity_id=user_id,
        tenant_id=tenant_id,
        metadata={"expires_at": expires.isoformat(), "resend": True},
    )
    await db.commit()
    sent = await _send_invitation(
        ctx,
        tenant_id=tenant_id,
        slug=tenant.slug,
        institution=tenant.name,
        to=email,
        full_name=full_name,
        token=token,
    )
    return s.InvitationResult(invitation_email_sent=sent, expires_at=expires)
