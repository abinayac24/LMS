"""Dashboard API endpoints under /api/v1/platform/dashboard.

Requires platform permission 'dashboard.view'.
"""

from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict

from app.authorization.dependencies import require_platform_permission
from app.core.responses import SuccessEnvelope, get_request_id, success_body
from app.platform_admin import dashboard as service
from app.platform_admin.actor import PlatformActor

router = APIRouter(prefix="/platform/dashboard", tags=["platform-dashboard"])

View = Annotated[PlatformActor, Depends(require_platform_permission("dashboard.view"))]

HealthStatus = Literal["ok", "degraded", "down"]


class OrgSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")
    total: int
    active: int
    suspended: int


class CampusSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")
    total: int
    active: int


class PlatformUsersSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")
    total: int
    active: int
    suspended: int


class InvitationsSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")
    platform: int
    tenant: int


class LicensesSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")
    active: int
    in_grace: int
    expiring_soon: int


class RevenueSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")
    month_minor: int
    currency: str
    overdue_invoices: int


class PlanRequestsSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")
    pending: int


class DashboardSummaryResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    organizations: OrgSummary
    campuses: CampusSummary
    platform_users: PlatformUsersSummary
    active_platform_sessions: int
    pending_invitations: InvitationsSummary
    licenses: LicensesSummary
    revenue: RevenueSummary
    plan_requests: PlanRequestsSummary


class DashboardOrgItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    name: str
    code: str
    plan_name: str
    status: str
    usage_percent: float | None = None
    primary_contact_name: str | None = None
    primary_contact_email: str | None = None
    expires_at: str | None = None


class DashboardHealthResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    api: HealthStatus
    database: HealthStatus
    redis: HealthStatus
    worker: HealthStatus
    checked_at: str


@router.get(
    "/summary",
    summary="Dashboard aggregate counts",
    response_model=SuccessEnvelope[DashboardSummaryResponse],
    response_model_exclude_none=True,
)
def summary(request: Request, _actor: View) -> SuccessEnvelope[dict[str, Any]]:
    data = service.get_dashboard_summary()
    return SuccessEnvelope.model_validate(
        success_body(request, data, meta={"request_id": get_request_id(request)})
    )


@router.get(
    "/organizations",
    summary="Dashboard organizations overview table",
    response_model=SuccessEnvelope[list[DashboardOrgItem]],
    response_model_exclude_none=True,
)
def organizations(request: Request, _actor: View) -> SuccessEnvelope[list[dict[str, Any]]]:
    data = service.get_dashboard_organizations()
    return SuccessEnvelope.model_validate(
        success_body(request, data, meta={"request_id": get_request_id(request)})
    )


@router.get(
    "/health",
    summary="Service health statuses",
    response_model=SuccessEnvelope[DashboardHealthResponse],
    response_model_exclude_none=True,
)
def health(request: Request, _actor: View) -> SuccessEnvelope[dict[str, Any]]:
    data = service.get_dashboard_health()
    return SuccessEnvelope.model_validate(
        success_body(request, data, meta={"request_id": get_request_id(request)})
    )
