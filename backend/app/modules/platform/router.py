"""Platform API (``/api/v1/platform``) and the public invitation endpoint (``/api/v1/auth``).

Platform routes carry exactly one marker, ``require_platform_admin`` (or ``public_endpoint`` for
sign-in). They never resolve a tenant from the request and never use tenant permissions.
"""

import uuid
from datetime import UTC, date, datetime, time, timedelta
from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db_session, get_request_meta, get_settings_dep, get_tenant
from app.authz.dependencies import public_endpoint
from app.core.config import Settings
from app.core.errors import BusinessRuleError, ValidationFailedError
from app.core.responses import Envelope, ok
from app.modules.audit.service import RequestMeta, record_audit
from app.modules.auth.passwords import check_password_strength, hash_password
from app.modules.crud.toolkit import ListParams, apply_search, apply_sort, list_params, paginate
from app.modules.identity.models import User, UserCredential
from app.modules.platform import email_settings, service
from app.modules.platform import schemas as s
from app.modules.platform.deps import PlatformContext, get_platform_db, require_platform_admin
from app.modules.platform.email_settings import (
    PlatformEmailOut,
    PlatformEmailTest,
    PlatformEmailUpdate,
)
from app.modules.platform.governance import router as dataset_governance_router
from app.modules.platform.models import PlatformAdmin, PlatformAuditEvent, UserInvitation
from app.modules.platform.security import hash_invitation_token
from app.modules.tenants.models import Tenant
from app.modules.tenants.resolver import TenantInfo

router = APIRouter(prefix="/platform", tags=["platform"])
router.include_router(dataset_governance_router)
onboarding_router = APIRouter(prefix="/auth", tags=["auth"])

Ctx = Depends(require_platform_admin)


# ------------------------------------------------------------------------ sign-in
@router.post(
    "/auth/login",
    response_model=Envelope[s.PlatformSession],
    dependencies=[Depends(public_endpoint)],
    summary="Platform administrator sign-in",
)
async def platform_sign_in(
    body: s.PlatformLogin,
    db: AsyncSession = Depends(get_platform_db),
    settings: Settings = Depends(get_settings_dep),
    meta: RequestMeta = Depends(get_request_meta),
) -> dict[str, Any]:
    admin, token, expires_in = await service.platform_login(
        db, settings, meta, body.email, body.password
    )
    return ok(
        s.PlatformSession(
            access_token=token,
            expires_in=expires_in,
            admin=s.PlatformAdminOut(id=admin.id, email=admin.email, full_name=admin.full_name),
        )
    )


@router.get(
    "/auth/me", response_model=Envelope[s.PlatformAdminOut], summary="Current platform admin"
)
async def platform_me(ctx: PlatformContext = Ctx) -> dict[str, Any]:
    return ok(s.PlatformAdminOut(id=ctx.admin_id, email=ctx.admin_email, full_name=ctx.admin_name))


# --------------------------------------------------------------------- dashboard
@router.get("/dashboard", response_model=Envelope[s.DashboardOut], summary="Platform overview")
async def platform_dashboard(ctx: PlatformContext = Ctx) -> dict[str, Any]:
    return ok(await service.dashboard(ctx))


# ------------------------------------------------------------------ institutions
_SORT = {
    "name": Tenant.name,
    "slug": Tenant.slug,
    "status": Tenant.status,
    "createdAt": Tenant.created_at,
}


@router.get(
    "/institutions",
    response_model=Envelope[list[s.InstitutionSummary]],
    summary="List institutions",
)
async def list_institutions(
    ctx: PlatformContext = Ctx, params: ListParams = Depends(list_params)
) -> dict[str, Any]:
    stmt = select(Tenant)
    if params.status:
        if params.status == "inactive":
            stmt = stmt.where(Tenant.status != "active")
        else:
            stmt = stmt.where(Tenant.status == params.status)
    if kind := params.raw.get("type"):
        stmt = stmt.where(Tenant.type == kind)
    stmt = apply_search(stmt, params.q, [Tenant.name, Tenant.slug])
    stmt = apply_sort(stmt, params.sort, _SORT, "-createdAt")
    rows, meta = await paginate(ctx.db, stmt, params)
    items = [
        s.InstitutionSummary(
            id=t.id,
            name=t.name,
            slug=t.slug,
            institution_type=t.type,
            status=t.status,
            created_at=t.created_at,
        )
        for (t,) in rows
    ]
    return ok(items, meta)


@router.post(
    "/institutions",
    status_code=201,
    response_model=Envelope[s.ProvisionResult],
    summary="Create an institution and invite its first administrator",
)
async def create_institution(
    body: s.InstitutionCreate, ctx: PlatformContext = Ctx
) -> dict[str, Any]:
    return ok(await service.provision_institution(ctx, body))


@router.get(
    "/institutions/{institution_id}",
    response_model=Envelope[s.InstitutionDetail],
    summary="Institution detail",
)
async def get_institution(institution_id: uuid.UUID, ctx: PlatformContext = Ctx) -> dict[str, Any]:
    return ok(await service.institution_detail(ctx, institution_id))


@router.patch(
    "/institutions/{institution_id}",
    response_model=Envelope[s.InstitutionDetail],
    summary="Edit institution information",
)
async def patch_institution(
    institution_id: uuid.UUID, body: s.InstitutionUpdate, ctx: PlatformContext = Ctx
) -> dict[str, Any]:
    return ok(await service.update_institution(ctx, institution_id, body))


@router.post(
    "/institutions/{institution_id}/activate",
    response_model=Envelope[s.InstitutionDetail],
    summary="Activate an institution",
)
async def activate_institution(
    institution_id: uuid.UUID, ctx: PlatformContext = Ctx
) -> dict[str, Any]:
    return ok(await service.set_institution_status(ctx, institution_id, active=True))


@router.post(
    "/institutions/{institution_id}/deactivate",
    response_model=Envelope[s.InstitutionDetail],
    summary="Deactivate an institution (data is preserved)",
)
async def deactivate_institution(
    institution_id: uuid.UUID, ctx: PlatformContext = Ctx
) -> dict[str, Any]:
    return ok(await service.set_institution_status(ctx, institution_id, active=False))


@router.post(
    "/institutions/{institution_id}/admins/{user_id}/invitation",
    response_model=Envelope[s.InvitationResult],
    summary="Send a new invitation to an administrator who has not activated yet",
)
async def resend_invitation(
    institution_id: uuid.UUID, user_id: uuid.UUID, ctx: PlatformContext = Ctx
) -> dict[str, Any]:
    return ok(await service.resend_invitation(ctx, institution_id, user_id))


# ------------------------------------------------------------------ email settings
@router.get(
    "/email-settings", response_model=Envelope[PlatformEmailOut], summary="Platform email settings"
)
async def get_email(ctx: PlatformContext = Ctx) -> dict[str, Any]:
    return ok(await email_settings.get_email_settings(ctx))


@router.put(
    "/email-settings",
    response_model=Envelope[PlatformEmailOut],
    summary="Save platform email (SMTP) settings",
)
async def put_email(body: PlatformEmailUpdate, ctx: PlatformContext = Ctx) -> dict[str, Any]:
    return ok(await email_settings.save_email_settings(ctx, body))


@router.post(
    "/email-settings/test",
    response_model=Envelope[PlatformEmailTest],
    summary="Send a test email to the signed-in platform admin",
)
async def test_email(ctx: PlatformContext = Ctx) -> dict[str, Any]:
    return ok(await email_settings.send_test_email(ctx))


# ---------------------------------------------------------------------- audit log
def _day(params: ListParams, name: str) -> date | None:
    raw = params.raw.get(name)
    if not raw:
        return None
    try:
        return date.fromisoformat(raw)
    except ValueError as exc:
        raise ValidationFailedError(
            "Invalid date filter", details=[{"field": name, "message": "Use YYYY-MM-DD"}]
        ) from exc


@router.get(
    "/audit", response_model=Envelope[list[s.PlatformAuditOut]], summary="Platform audit history"
)
async def platform_audit(
    ctx: PlatformContext = Ctx, params: ListParams = Depends(list_params)
) -> dict[str, Any]:
    """Filters: ``action`` (substring), ``tenantId``, ``outcome``, ``from``, ``to``."""
    stmt = (
        select(PlatformAuditEvent, Tenant.name.label("tenant_name"), PlatformAdmin.full_name)
        .outerjoin(Tenant, Tenant.id == PlatformAuditEvent.tenant_id)
        .outerjoin(PlatformAdmin, PlatformAdmin.id == PlatformAuditEvent.actor_admin_id)
    )
    if action := params.raw.get("action"):
        stmt = apply_search(stmt, action, [PlatformAuditEvent.action])
    if (tenant_id := params.uuid_filter("tenantId")) is not None:
        stmt = stmt.where(PlatformAuditEvent.tenant_id == tenant_id)
    if outcome := params.raw.get("outcome"):
        stmt = stmt.where(PlatformAuditEvent.outcome == outcome)
    if start := _day(params, "from"):
        stmt = stmt.where(PlatformAuditEvent.occurred_at >= datetime.combine(start, time.min, UTC))
    if end := _day(params, "to"):
        stmt = stmt.where(
            PlatformAuditEvent.occurred_at
            < datetime.combine(end + timedelta(days=1), time.min, UTC)
        )
    stmt = apply_sort(
        stmt, params.sort, {"occurredAt": PlatformAuditEvent.occurred_at}, "-occurredAt"
    )
    rows, meta = await paginate(ctx.db, stmt, params)
    items = [
        s.PlatformAuditOut(
            id=e.id,
            occurred_at=e.occurred_at,
            action=e.action,
            entity_type=e.entity_type,
            entity_id=e.entity_id,
            tenant_id=e.tenant_id,
            tenant_name=tenant_name,
            actor_name=actor_name,
            outcome=e.outcome,
            metadata=e.event_metadata,
        )
        for e, tenant_name, actor_name in rows
    ]
    return ok(items, meta)


# ---------------------------------------------------- invitation acceptance (tenant host)
@onboarding_router.post(
    "/accept-invitation",
    status_code=204,
    dependencies=[Depends(public_endpoint)],
    summary="Activate an invited account and choose a password",
)
async def accept_invitation(
    body: s.AcceptInvitation,
    tenant: TenantInfo = Depends(get_tenant),
    db: AsyncSession = Depends(get_db_session),
    meta: RequestMeta = Depends(get_request_meta),
) -> None:
    """The tenant comes from the host (never the body) and the session is tenant-bound, so a token
    issued by another institution simply does not exist here. The link is single use and expires."""
    now = datetime.now(UTC)
    invalid = BusinessRuleError(
        "This invitation link is not valid. Open the link from your latest invitation email, "
        "or ask your administrator for a new one.",
        code="INVITATION_INVALID",
    )
    invitation = await db.scalar(
        select(UserInvitation)
        .where(UserInvitation.token_hash == hash_invitation_token(body.token))
        .with_for_update()
    )
    if invitation is None:
        raise invalid
    # The token is a 256-bit secret, so telling its holder WHY it no longer works leaks nothing.
    if invitation.accepted_at is not None:
        raise BusinessRuleError(
            "This invitation has already been used. Sign in with your email and the password "
            "you chose.",
            code="INVITATION_USED",
        )
    if invitation.expires_at <= now:
        raise BusinessRuleError(
            "This invitation link has expired. Ask your administrator to send a new one.",
            code="INVITATION_EXPIRED",
        )
    user = await db.get(User, invitation.user_id)
    if user is None or user.status != "active":
        raise invalid
    check_password_strength(body.password)
    new_hash = await hash_password(body.password)
    await db.execute(
        update(UserCredential)
        .where(UserCredential.user_id == user.id)
        .values(
            password_hash=new_hash,
            must_change_password=False,
            failed_attempts=0,
            locked_until=None,
            password_changed_at=now,
        )
    )
    invitation.accepted_at = now
    await record_audit(
        db,
        tenant_id=tenant.id,
        action="auth.invitation_accepted",
        meta=meta,
        actor_user_id=user.id,
        entity_type="user",
        entity_id=user.id,
    )
    await db.commit()
