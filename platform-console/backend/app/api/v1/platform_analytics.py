"""Usage & Analytics: /platform/analytics (platform overview) and /platform/analytics/{org}.

Reading needs `analytics.view`; the CSV needs `analytics.export`. Counts only; never student or
staff names. The full license key is shown only to a caller who also holds `license.view`.
"""

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, Response

from app.authorization.dependencies import require_platform_permission
from app.authorization.grants import load_platform_grants
from app.authorization.policy import Resource, Subject, evaluate
from app.core.client import client_ip
from app.core.responses import get_request_id, success_body
from app.platform_admin import analytics
from app.platform_admin.actor import PlatformActor

router = APIRouter(prefix="/platform/analytics", tags=["platform-analytics"])

ViewAnalytics = Annotated[PlatformActor, Depends(require_platform_permission("analytics.view"))]
ExportAnalytics = Annotated[PlatformActor, Depends(require_platform_permission("analytics.export"))]

RangeParam = Annotated[str, Query(alias="range", pattern="^(all|7d|30d|90d|1y)$")]


def _csv_response(body: str, name: str) -> Response:
    return Response(
        body,
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{name}"',
            "Cache-Control": "no-store",
        },
    )


@router.get("", summary="Platform-wide usage, capacity and revenue")
def overview(request: Request, _actor: ViewAnalytics, range_: RangeParam = "all") -> Any:
    return success_body(request, analytics.platform_overview(range_))


@router.get("/export", summary="Download the organizations table for the range as CSV")
def export_platform(
    request: Request, actor: ExportAnalytics, range_: RangeParam = "all"
) -> Response:
    data = analytics.platform_overview(range_)
    analytics.record_export(
        actor.user_id,
        "platform",
        range_,
        len(data["organizations"]),
        request_id=get_request_id(request),
        ip=client_ip(request),
    )
    return _csv_response(analytics.platform_csv(data), f"usage-analytics-{range_}.csv")


@router.get("/{organization_id}", summary="One organization's analytics")
def organization(
    request: Request, organization_id: UUID, actor: ViewAnalytics, range_: RangeParam = "all"
) -> Any:
    may_see_key = evaluate(
        Subject(actor.user_id),
        "license.view",
        Resource(type="license"),
        load_platform_grants(actor.user_id),
    ).allowed
    return success_body(
        request, analytics.organization_detail(organization_id, range_, include_key=may_see_key)
    )


@router.get("/{organization_id}/export", summary="Download one organization's usage as CSV")
def export_organization(
    request: Request, organization_id: UUID, actor: ExportAnalytics, range_: RangeParam = "all"
) -> Response:
    data = analytics.organization_detail(organization_id, range_, include_key=False)
    analytics.record_export(
        actor.user_id,
        "organization",
        range_,
        len(data["usage"]),
        org_id=organization_id,
        request_id=get_request_id(request),
        ip=client_ip(request),
    )
    return _csv_response(
        analytics.organization_csv(data), f"usage-{data['organization']['code']}-{range_}.csv"
    )
