"""Routes of the console link: ``/api/v1/internal/console``. Shared-secret auth, no browser use."""

import uuid

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_settings_dep
from app.core.config import Settings
from app.entitlements import resolver as entitlements_resolver
from app.modules.console import analytics, service
from app.modules.console import schemas as s
from app.modules.console.deps import get_console_db, require_console_service

router = APIRouter(
    prefix="/internal/console",
    tags=["internal-console"],
    dependencies=[Depends(require_console_service)],
)
_Db = Depends(get_console_db)
_Cfg = Depends(get_settings_dep)


@router.get("/stats", response_model=s.Stats, summary="Counts for the console dashboard")
async def stats(db: AsyncSession = _Db) -> s.Stats:
    return await service.stats(db)


@router.get("/organizations", response_model=s.OrganizationPage, summary="List organizations")
async def list_organizations(
    q: str | None = Query(default=None, max_length=100),
    status: str | None = Query(default=None, pattern="^(active|suspended|pending|archived)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    sort: str = Query(default="created_at", pattern="^(created_at|name|status)$"),
    order: str = Query(default="desc", pattern="^(asc|desc)$"),
    ids: str | None = Query(
        default=None, max_length=4000, description="comma-separated tenant ids"
    ),
    db: AsyncSession = _Db,
) -> s.OrganizationPage:
    wanted = [uuid.UUID(x) for x in ids.split(",") if x.strip()] if ids is not None else None
    return await service.list_organizations(
        db,
        q=q,
        status=status,
        page=page,
        page_size=page_size,
        sort=sort,
        descending=order == "desc",
        ids=wanted,
    )


@router.post(
    "/organizations",
    status_code=201,
    response_model=s.CreatedOrganization,
    summary="Create an organization, its first administrator and the invitation",
)
async def create_organization(
    body: s.OrganizationCreate, db: AsyncSession = _Db, settings: Settings = _Cfg
) -> s.CreatedOrganization:
    return await service.create_organization(db, settings, body)


@router.get(
    "/organizations/{tenant_id}", response_model=s.OrganizationDetail, summary="One organization"
)
async def get_organization(tenant_id: uuid.UUID, db: AsyncSession = _Db) -> s.OrganizationDetail:
    return await service.organization_detail(db, tenant_id)


@router.patch(
    "/organizations/{tenant_id}", response_model=s.OrganizationDetail, summary="Edit profile fields"
)
async def update_organization(
    tenant_id: uuid.UUID, body: s.OrganizationUpdate, db: AsyncSession = _Db
) -> s.OrganizationDetail:
    return await service.update_organization(db, tenant_id, body)


@router.post(
    "/organizations/{tenant_id}/suspend", response_model=s.OrganizationDetail, summary="Suspend"
)
async def suspend(tenant_id: uuid.UUID, db: AsyncSession = _Db) -> s.OrganizationDetail:
    return await service.set_status(db, tenant_id, active=False)


@router.post(
    "/organizations/{tenant_id}/activate", response_model=s.OrganizationDetail, summary="Activate"
)
async def activate(tenant_id: uuid.UUID, db: AsyncSession = _Db) -> s.OrganizationDetail:
    return await service.set_status(db, tenant_id, active=True)


@router.put(
    "/organizations/{tenant_id}/limits", response_model=s.OrganizationDetail, summary="Set limits"
)
async def set_limits(
    tenant_id: uuid.UUID, body: s.LimitsIn, db: AsyncSession = _Db
) -> s.OrganizationDetail:
    return await service.set_limits(db, tenant_id, body)


@router.post(
    "/organizations/{tenant_id}/admin-change",
    response_model=s.AdminChangeOut,
    summary="Change administrator, optionally revoking the current ones and/or inviting",
)
async def admin_change(
    tenant_id: uuid.UUID,
    body: s.AdminChangeIn,
    db: AsyncSession = _Db,
    settings: Settings = _Cfg,
) -> s.AdminChangeOut:
    return await service.change_admin(db, settings, tenant_id, body)


@router.post(
    "/organizations/{tenant_id}/admin-invitation",
    response_model=s.InvitationIssued,
    summary="Issue (or re-issue) the first administrator's invitation",
)
async def admin_invitation(
    tenant_id: uuid.UUID,
    body: s.AdminInvitationIn | None = None,
    db: AsyncSession = _Db,
    settings: Settings = _Cfg,
) -> s.InvitationIssued:
    return await service.issue_admin_invitation(
        db, settings, tenant_id, body or s.AdminInvitationIn()
    )


@router.get(
    "/invitations",
    response_model=s.InvitationList,
    summary="Every organization's administrator invitations (no tokens)",
)
async def list_invitations(db: AsyncSession = _Db) -> s.InvitationList:
    return await service.list_admin_invitations(db)


@router.post(
    "/organizations/{tenant_id}/admin-invitation/revoke",
    response_model=s.InvitationRevoked,
    summary="End an administrator's open invitation now",
)
async def revoke_invitation(
    tenant_id: uuid.UUID, body: s.InvitationRevokeIn, db: AsyncSession = _Db
) -> s.InvitationRevoked:
    return await service.revoke_admin_invitation(db, tenant_id, body.user_id)


@router.put(
    "/organizations/{tenant_id}/entitlements",
    response_model=s.EntitlementsOut,
    summary="Set the plan snapshot (features, limits, term) the LMS applies to this organization",
)
async def put_entitlements(
    tenant_id: uuid.UUID, body: s.EntitlementsIn, request: Request, db: AsyncSession = _Db
) -> s.EntitlementsOut:
    snapshot, applied = await service.put_entitlements(db, tenant_id, body)
    await entitlements_resolver.invalidate(request.app, tenant_id)
    return s.EntitlementsOut(
        entitlements=snapshot,
        shadow=await entitlements_resolver.shadow_counts(request.app, tenant_id),
        applied=applied,
    )


@router.get(
    "/organizations/{tenant_id}/entitlements",
    response_model=s.EntitlementsOut,
    summary="The plan snapshot and what report-only mode would have refused",
)
async def get_entitlements(
    tenant_id: uuid.UUID, request: Request, db: AsyncSession = _Db
) -> s.EntitlementsOut:
    return s.EntitlementsOut(
        entitlements=await service.get_entitlements(db, tenant_id),
        shadow=await entitlements_resolver.shadow_counts(request.app, tenant_id),
    )


_Range = Query(default="all", alias="range", pattern="^(all|7d|30d|90d|1y)$")


@router.get("/analytics", summary="Platform-wide usage and growth for a time range")
async def platform_analytics(range_: str = _Range, db: AsyncSession = _Db) -> dict[str, object]:
    return await analytics.platform_analytics(db, range_)


@router.get("/organizations/{tenant_id}/analytics", summary="One organization's usage and growth")
async def organization_analytics(
    tenant_id: uuid.UUID, range_: str = _Range, db: AsyncSession = _Db
) -> dict[str, object]:
    return await analytics.organization_analytics(db, tenant_id, range_)


@router.get(
    "/organizations/{tenant_id}/usage",
    summary="Live usage per plan limit, head counts and the last staff sign-in",
)
async def get_usage(tenant_id: uuid.UUID, db: AsyncSession = _Db) -> dict[str, object]:
    return await service.get_usage(db, tenant_id)
