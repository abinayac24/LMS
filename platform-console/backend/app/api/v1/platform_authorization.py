"""Permission catalog and authorization history: /api/v1/platform/permissions and
/platform/authorization-history (ADR-0007).

Read-only. The catalog needs `role.view_all`; the history needs `audit_event.view_all` and only ever
returns the allow-listed authorization actions of platform-level events, with the actor's display
name taken from the account (the audit values themselves carry no personal data, ADR-0021).
"""

from datetime import datetime
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel

from app.authorization.dependencies import require_platform_permission
from app.core.exceptions import AppError
from app.core.pagination import PageDep, resolve_sort, validate_filters
from app.core.responses import SuccessEnvelope, success_body
from app.platform_admin import roles as role_service
from app.platform_admin.actor import PlatformActor

router = APIRouter(prefix="/platform", tags=["platform-authorization"])

ViewRoles = Annotated[PlatformActor, Depends(require_platform_permission("role.view_all"))]
ViewAudit = Annotated[PlatformActor, Depends(require_platform_permission("audit_event.view_all"))]


class PermissionOut(BaseModel):
    id: UUID
    code: str
    description: str
    resource: str
    action: str


class HistoryEntryOut(BaseModel):
    id: UUID
    occurred_at: datetime
    action: str
    resource_type: str
    resource_id: UUID | None
    actor_user_id: UUID | None
    actor_name: str | None
    reason: str | None
    before_values: dict[str, Any] | None
    after_values: dict[str, Any] | None
    request_id: str | None


@router.get("/permissions", summary="The permission catalog")
def list_permissions(
    request: Request,
    actor: ViewRoles,
    page: PageDep,
    sort_by: str | None = None,
    sort_order: str | None = None,
    resource: str | None = None,
) -> Any:
    sort = resolve_sort(
        sort_by,
        sort_order or "asc",
        allowed=role_service.PERMISSION_SORTABLE,
        default="code",
    )
    filters = validate_filters({"resource": resource}, allowed={"resource"})
    rows, total = role_service.list_permissions(actor, page, sort, resource=filters.get("resource"))
    data = [PermissionOut.model_validate(row) for row in rows]
    return SuccessEnvelope[list[PermissionOut]].model_validate(
        success_body(request, data, "OK", meta=page.meta(total))
    )


@router.get("/authorization-history", summary="Who changed roles, access and sessions")
def authorization_history(
    request: Request,
    actor: ViewAudit,
    page: PageDep,
    sort_by: str | None = None,
    sort_order: str | None = None,
    action: str | None = None,
    actor_user_id: UUID | None = None,
    resource_id: UUID | None = None,
    occurred_from: datetime | None = None,
    occurred_to: datetime | None = None,
) -> Any:
    sort = resolve_sort(
        sort_by,
        sort_order or "desc",
        allowed=role_service.HISTORY_SORTABLE,
        default="occurred_at",
    )
    filters = validate_filters({"action": action}, allowed={"action"})
    if "action" in filters and filters["action"] not in role_service.HISTORY_ACTIONS:
        raise AppError(
            422,
            "INVALID_FILTER_VALUE",
            "Unsupported filter value",
            [{"field": "action", "allowed": list(role_service.HISTORY_ACTIONS)}],
        )
    if occurred_from and occurred_to and occurred_from > occurred_to:
        raise AppError(
            422,
            "INVALID_FILTER_VALUE",
            "Unsupported filter value",
            [{"field": "occurred_from", "message": "Must not be after occurred_to"}],
        )
    rows, total = role_service.list_authorization_history(
        actor,
        page,
        sort,
        action=filters.get("action"),
        actor_user_id=actor_user_id,
        resource_id=resource_id,
        occurred_from=occurred_from,
        occurred_to=occurred_to,
    )
    data = [HistoryEntryOut.model_validate(row) for row in rows]
    return SuccessEnvelope[list[HistoryEntryOut]].model_validate(
        success_body(request, data, "OK", meta=page.meta(total))
    )
