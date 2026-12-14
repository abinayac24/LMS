"""Audit Management: /api/v1/platform/audit-events (read-only, `audit_event.view_all`)."""

from datetime import datetime
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from fastapi.responses import Response
from pydantic import BaseModel

from app.authorization.dependencies import require_platform_permission
from app.core.exceptions import AppError
from app.core.pagination import PageDep, resolve_sort, validate_filters
from app.core.responses import SuccessEnvelope, success_body
from app.platform_admin import audit_log
from app.platform_admin.actor import PlatformActor

router = APIRouter(prefix="/platform/audit-events", tags=["platform-audit"])

ViewAudit = Annotated[PlatformActor, Depends(require_platform_permission("audit_event.view_all"))]


class AuditEntryOut(BaseModel):
    id: UUID
    occurred_at: datetime
    action: str
    resource_type: str
    resource_id: UUID | None
    organization_id: UUID | None
    actor_user_id: UUID | None
    actor_name: str | None
    reason: str | None
    before_values: dict[str, Any] | None
    after_values: dict[str, Any] | None
    request_id: str | None


@router.get("", summary="Search the audit trail")
def list_events(
    request: Request,
    actor: ViewAudit,
    page: PageDep,
    sort_by: str | None = None,
    sort_order: str | None = None,
    action: str | None = None,
    resource_type: str | None = None,
    actor_user_id: UUID | None = None,
    organization_id: UUID | None = None,
    resource_id: UUID | None = None,
    occurred_from: datetime | None = None,
    occurred_to: datetime | None = None,
) -> Any:
    sort = resolve_sort(
        sort_by,
        sort_order or "desc",
        allowed=audit_log.AUDIT_SORTABLE,
        default="occurred_at",
    )
    filters = validate_filters(
        {"action": action, "resource_type": resource_type},
        allowed={"action", "resource_type"},
    )
    if occurred_from and occurred_to and occurred_from > occurred_to:
        raise AppError(
            422,
            "INVALID_FILTER_VALUE",
            "Unsupported filter value",
            [{"field": "occurred_from", "message": "Must not be after occurred_to"}],
        )
    rows, total = audit_log.list_audit_events(
        page,
        sort,
        action=filters.get("action"),
        resource_type=filters.get("resource_type"),
        actor_user_id=actor_user_id,
        organization_id=organization_id,
        resource_id=resource_id,
        occurred_from=occurred_from,
        occurred_to=occurred_to,
    )
    data = [AuditEntryOut.model_validate(row) for row in rows]
    return SuccessEnvelope[list[AuditEntryOut]].model_validate(
        success_body(request, data, "OK", meta=page.meta(total))
    )


# Static path: declared after the list so "/actions" is never read as an id.
@router.get("/actions", summary="Every recorded action name (for the filter)")
def list_actions(request: Request, actor: ViewAudit) -> Any:
    return success_body(request, audit_log.list_actions())


@router.get("/resource-types", summary="Every recorded record type (for the filter)")
def list_resource_types(request: Request, actor: ViewAudit) -> Any:
    return success_body(request, audit_log.list_resource_types())


@router.get("/export", summary="Download the matching audit entries as a CSV file")
def export_events(
    actor: ViewAudit,
    action: str | None = None,
    resource_type: str | None = None,
    actor_user_id: UUID | None = None,
    organization_id: UUID | None = None,
    resource_id: UUID | None = None,
    occurred_from: datetime | None = None,
    occurred_to: datetime | None = None,
) -> Response:
    if occurred_from and occurred_to and occurred_from > occurred_to:
        raise AppError(
            422,
            "INVALID_FILTER_VALUE",
            "Unsupported filter value",
            [{"field": "occurred_from", "message": "Must not be after occurred_to"}],
        )
    rows, partial = audit_log.export_audit_events(
        action=action,
        resource_type=resource_type,
        actor_user_id=actor_user_id,
        organization_id=organization_id,
        resource_id=resource_id,
        occurred_from=occurred_from,
        occurred_to=occurred_to,
    )
    audit_log.record_export(actor.user_id, len(rows))
    return Response(
        audit_log.to_csv(rows),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": 'attachment; filename="audit-trail.csv"',
            "X-Export-Partial": "true" if partial else "false",
            "Cache-Control": "no-store",
        },
    )
