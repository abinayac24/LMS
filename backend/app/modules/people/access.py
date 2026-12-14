"""Account creation and role-grant helpers shared by every people module.

All writes run on the caller's tenant-bound session (RLS), stamp ``tenant_id`` from the
authenticated context, and invalidate the permission cache after any grant change.
"""

import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import delete, func, insert, select
from sqlalchemy.exc import IntegrityError

from app.authz.cache import PermissionCache
from app.authz.context import AuthContext
from app.authz.system_roles import SYSTEM_ROLE_INDEX
from app.core.config import get_settings
from app.core.errors import BusinessRuleError, ConflictError
from app.entitlements import limits
from app.modules.auth.passwords import check_password_strength, generate_password, hash_password
from app.modules.crud.toolkit import audit
from app.modules.identity.models import Role, TenantMembership, User, UserCredential, UserRole
from app.modules.notifications.email import send_emails
from app.modules.notifications.smtp_config import (
    SmtpConfig,
    enforce_public_target,
    resolve_smtp,
)
from app.modules.notifications.templates import credentials_email
from app.modules.tenants.models import Tenant
from app.modules.tenants.provisioning import ensure_system_role


@dataclass(frozen=True)
class NewAccount:
    user_id: uuid.UUID
    membership_id: uuid.UUID
    temporary_password: str | None  # set only when the server generated the password
    initial_password: str  # what the account was created with (for the welcome email only)


async def create_account(
    ctx: AuthContext,
    *,
    email: str,
    full_name: str,
    phone: str | None,
    user_type: str,
    password: str | None,
    password_hash: str | None = None,
) -> NewAccount:
    """User + credentials + active membership + baseline role. Does not commit."""
    # Plan limit on people (enforce mode only): every account (staff, faculty, trainer, student, bulk
    # import) is created here, so this is the one place that counts them.
    await limits.ensure_capacity(
        ctx.db,
        ctx.tenant_id,
        ctx.user_type,
        "max_students" if user_type == "student" else "max_staff",
    )
    generated = None
    if password_hash is None:
        if password is None:
            generated = password = generate_password()
        else:
            check_password_strength(password)
        password_hash = await hash_password(password)
    initial = password or ""

    user_id, membership_id = uuid.uuid4(), uuid.uuid4()
    try:
        # No RETURNING: a new user only becomes visible (RLS) once its membership exists.
        await ctx.db.execute(
            insert(User).values(
                id=user_id, email=email.lower(), full_name=full_name, phone=phone, status="active"
            )
        )
        await ctx.db.execute(
            insert(UserCredential).values(
                user_id=user_id, password_hash=password_hash, must_change_password=True
            )
        )
        await ctx.db.execute(
            insert(TenantMembership).values(
                id=membership_id,
                tenant_id=ctx.tenant_id,
                user_id=user_id,
                user_type=user_type,
                status="active",
            )
        )
    except IntegrityError as exc:
        await ctx.db.rollback()
        if "uq_users_email" in str(exc.orig):
            raise ConflictError(
                "An account with this email already exists", code="DUPLICATE"
            ) from exc
        raise
    await _grant(ctx, user_id, "student" if user_type == "student" else "staff", "tenant", None)
    await audit(
        ctx,
        "people.account.created",
        "user",
        user_id,
        {
            "user_type": user_type,
            "email": email.lower(),
            "password_generated": generated is not None,
        },
    )
    return NewAccount(user_id, membership_id, generated, initial)


async def role_id(ctx: AuthContext, key: str) -> uuid.UUID:
    found = await ctx.db.scalar(select(Role.id).where(Role.key == key))
    if found is None:
        if key not in SYSTEM_ROLE_INDEX:
            raise BusinessRuleError(f"Role {key!r} is not provisioned for this institution")
        # A feature (e.g. faculty assignment) needs a technical role the institution has not used
        # yet: create it now from its template, only for this institution.
        found = await ensure_system_role(ctx.db, ctx.tenant_id, key)
    return found


async def _grant(
    ctx: AuthContext,
    user_id: uuid.UUID,
    role_key: str,
    scope_type: str,
    scope_id: uuid.UUID | None,
    valid_to: datetime | None = None,
) -> uuid.UUID:
    rid = await role_id(ctx, role_key)
    zero = uuid.UUID(int=0)
    existing = await ctx.db.scalar(
        select(UserRole.id).where(
            UserRole.user_id == user_id,
            UserRole.role_id == rid,
            UserRole.scope_type == scope_type,
            func.coalesce(UserRole.scope_id, zero) == (scope_id or zero),
        )
    )
    if existing is not None:
        return existing
    assignment_id = uuid.uuid4()
    await ctx.db.execute(
        insert(UserRole).values(
            id=assignment_id,
            tenant_id=ctx.tenant_id,
            user_id=user_id,
            role_id=rid,
            scope_type=scope_type,
            scope_id=scope_id,
            valid_to=valid_to,
        )
    )
    return assignment_id


async def grant_role(
    ctx: AuthContext,
    user_id: uuid.UUID,
    role_key: str,
    scope_type: str,
    scope_id: uuid.UUID | None,
    valid_to: datetime | None = None,
) -> uuid.UUID:
    """Idempotent scoped grant + cache invalidation + audit. Does not commit."""
    template = SYSTEM_ROLE_INDEX.get(role_key)
    if template and scope_type not in template.allowed_scope_types:
        raise BusinessRuleError(
            f"The {template.name} role can only be assigned at: {', '.join(template.allowed_scope_types)}"
        )
    assignment_id = await _grant(ctx, user_id, role_key, scope_type, scope_id, valid_to)
    await invalidate_user(ctx, user_id)
    await audit(
        ctx,
        "access.role.assigned",
        "user",
        user_id,
        {
            "role": role_key,
            "scope_type": scope_type,
            "scope_id": str(scope_id) if scope_id else None,
        },
    )
    return assignment_id


async def revoke_role_scope(
    ctx: AuthContext, user_id: uuid.UUID, role_key: str, scope_type: str, scope_id: uuid.UUID | None
) -> None:
    rid = await role_id(ctx, role_key)
    zero = uuid.UUID(int=0)
    await ctx.db.execute(
        delete(UserRole).where(
            UserRole.user_id == user_id,
            UserRole.role_id == rid,
            UserRole.scope_type == scope_type,
            func.coalesce(UserRole.scope_id, zero) == (scope_id or zero),
        )
    )
    await invalidate_user(ctx, user_id)
    await audit(
        ctx,
        "access.role.revoked",
        "user",
        user_id,
        {
            "role": role_key,
            "scope_type": scope_type,
            "scope_id": str(scope_id) if scope_id else None,
        },
    )


async def invalidate_user(ctx: AuthContext, user_id: uuid.UUID) -> None:
    cache = ctx.authz.cache
    if cache is not None:
        await cache.invalidate_user(ctx.tenant_id, user_id)


async def invalidate_tenant(ctx: AuthContext) -> None:
    cache: PermissionCache | None = ctx.authz.cache
    if cache is not None:
        await cache.invalidate_tenant(ctx.tenant_id)


async def set_membership_status(ctx: AuthContext, user_id: uuid.UUID, status: str) -> None:
    membership = await ctx.db.scalar(
        select(TenantMembership).where(TenantMembership.user_id == user_id)
    )
    if membership is not None:
        membership.status = status
        await ctx.db.flush()


def user_label(user: Any) -> str:
    return f"{user.full_name} <{user.email}>"


@dataclass(frozen=True)
class CredentialsToSend:
    email: str
    full_name: str
    password: str


async def mail_config(ctx: AuthContext) -> tuple[SmtpConfig | None, str]:
    """(SMTP config, sign-in URL) for this institution: its own settings, else the platform default."""
    settings = get_settings()
    tenant = await ctx.db.get(Tenant, ctx.tenant_id)
    config, _source = resolve_smtp(settings, tenant.settings if tenant else None)
    template = (config.sign_in_url if config else None) or settings.login_url_template
    return config, template.replace("{slug}", ctx.tenant.slug)


async def email_credentials(ctx: AuthContext, items: list[CredentialsToSend]) -> list[bool]:
    """Email each new user their temporary password. Call AFTER the transaction committed.

    Returns per-item success (all ``False`` when SMTP is not configured). A failure never
    raises: the caller then falls back to showing the password to the administrator once.
    """
    if not items:
        return []
    settings = get_settings()
    config, url = await mail_config(ctx)
    mails = [
        credentials_email(
            to=i.email,
            full_name=i.full_name,
            institution=ctx.tenant.name,
            login_url=url,
            password=i.password,
        )
        for i in items
    ]
    return await send_emails(config, mails, enforce_public=enforce_public_target(settings))


async def email_new_account(
    ctx: AuthContext, account: NewAccount, *, email: str, full_name: str
) -> bool:
    sent = (
        await email_credentials(
            ctx, [CredentialsToSend(email.lower(), full_name, account.initial_password)]
        )
    )[0]
    if (await mail_config(ctx))[0] is not None:
        await _record_delivery(ctx, account.user_id, sent)
    return sent


async def _record_delivery(ctx: AuthContext, user_id: uuid.UUID, sent: bool) -> None:
    """Audit (separate small transaction) whether the welcome email went out."""
    await audit(ctx, "people.account.credentials_emailed", "user", user_id, {"delivered": sent})
    await ctx.db.commit()
