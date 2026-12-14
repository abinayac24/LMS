"""Super Admin user administration: /api/v1/platform/users and /platform/assignments (ADR-0007).

Every route needs a specific permission on top of an active platform role, and spends the caller's
platform rate-limit budget (`require_platform_permission`). The escalation rules (hold what you
grant, no acting on a stronger account, someone keeps full authority, no self-change) live in the
services (ADR-0039); sessions are described by device only, never by address (ADR-0036).
"""

from datetime import datetime
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, field_validator

from app.api.v1.invitation_common import IdempotencyHeader
from app.authorization.assignments import (
    change_platform_assignment,
    grant_platform_role,
)
from app.authorization.dependencies import actor_holds, require_platform_permission
from app.core.client import client_ip
from app.core.exceptions import AppError
from app.core.idempotency import (
    fingerprint,
    idempotency_key,
    idempotent,
    platform_scope,
)
from app.core.pagination import PageDep, resolve_sort, validate_filters
from app.core.responses import SuccessEnvelope, get_request_id, success_body
from app.platform_admin import users as user_service
from app.platform_admin.actor import PlatformActor

router = APIRouter(prefix="/platform", tags=["platform-users"])

ViewUsers = Annotated[PlatformActor, Depends(require_platform_permission("user.view_all"))]
UpdateUsers = Annotated[PlatformActor, Depends(require_platform_permission("user.update"))]
ViewSessions = Annotated[PlatformActor, Depends(require_platform_permission("session.view_all"))]
EndSessions = Annotated[PlatformActor, Depends(require_platform_permission("session.delete_all"))]
CreateAssignment = Annotated[
    PlatformActor, Depends(require_platform_permission("role_assignment.create"))
]
UpdateAssignment = Annotated[
    PlatformActor, Depends(require_platform_permission("role_assignment.update"))
]
DeleteAssignment = Annotated[
    PlatformActor, Depends(require_platform_permission("role_assignment.delete"))
]


class RoleAssignmentOut(BaseModel):
    assignment_id: UUID
    role_id: UUID
    code: str
    name: str
    status: Literal["ACTIVE", "SUSPENDED", "REVOKED"]
    expires_at: datetime | None


class PlatformUserOut(BaseModel):
    id: UUID
    email: str
    full_name: str
    status: Literal["INVITED", "ACTIVE", "SUSPENDED", "DEACTIVATED"]
    created_at: datetime
    roles: list[RoleAssignmentOut]


class PlatformUserDetailOut(PlatformUserOut):
    # None means the viewer may not see role assignments (no `role_assignment.view_all`).
    effective_permissions: list[str] | None


class SessionAdminOut(BaseModel):
    id: UUID
    created_at: datetime
    last_used_at: datetime
    expires_at: datetime
    revoked_at: datetime | None
    revoked_reason: str | None
    device: str | None  # "Firefox on Windows"; never the raw User-Agent or an IP address
    active: bool


class RevokedOut(BaseModel):
    revoked: int


class ReasonRequest(BaseModel):
    # A code from a fixed list, never free text: nothing personal can end up in the audit trail.
    model_config = ConfigDict(extra="forbid")

    reason_code: Literal["security_concern", "policy_violation", "left_company", "other"]


class AssignRoleRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role_id: UUID
    expires_at: datetime | None = None

    @field_validator("expires_at")
    @classmethod
    def _future_with_timezone(cls, value: datetime | None) -> datetime | None:
        return user_service.validate_expiry(value)


def _detail(request: Request, actor: PlatformActor, user_id: UUID, message: str) -> Any:
    row = user_service.get_user(
        actor, user_id, with_permissions=actor_holds(actor, "role_assignment.view_all")
    )
    return SuccessEnvelope[PlatformUserDetailOut].model_validate(
        success_body(request, PlatformUserDetailOut.model_validate(row), message)
    )


def _assignment(request: Request, actor: PlatformActor, assignment_id: UUID, message: str) -> Any:
    row = user_service.get_assignment(actor, assignment_id)
    return SuccessEnvelope[RoleAssignmentOut].model_validate(
        success_body(request, RoleAssignmentOut.model_validate(row), message)
    )


def _search_term(value: str | None) -> str | None:
    term = (value or "").strip()
    if term and len(term) < 2:
        raise AppError(
            422,
            "INVALID_FILTER_VALUE",
            "Unsupported filter value",
            [{"field": "q", "message": "Enter at least 2 characters"}],
        )
    return term or None


# ------------------------------------------- users --------------------------------------------


@router.get("/users", summary="List platform users")
def list_users(
    request: Request,
    actor: ViewUsers,
    page: PageDep,
    sort_by: str | None = None,
    sort_order: str | None = None,
    q: str | None = None,
    status: str | None = None,
    role_id: UUID | None = None,
) -> Any:
    sort = resolve_sort(
        sort_by,
        sort_order or "desc",
        allowed=user_service.USER_SORTABLE,
        default="created_at",
    )
    filters = validate_filters({"status": status}, allowed={"status"})
    if "status" in filters and filters["status"] not in user_service.STATUS_FILTERS:
        raise AppError(
            422,
            "INVALID_FILTER_VALUE",
            "Unsupported filter value",
            [{"field": "status", "allowed": list(user_service.STATUS_FILTERS)}],
        )
    rows, total = user_service.list_users(
        actor,
        page,
        sort,
        q=_search_term(q),
        status=filters.get("status"),
        role_id=role_id,
    )
    data = [PlatformUserOut.model_validate(row) for row in rows]
    return SuccessEnvelope[list[PlatformUserOut]].model_validate(
        success_body(request, data, "OK", meta=page.meta(total))
    )


@router.get("/users/{user_id}", summary="One platform user")
def get_user(request: Request, user_id: UUID, actor: ViewUsers) -> Any:
    return _detail(request, actor, user_id, "OK")


@router.post("/users/{user_id}/suspend", summary="Suspend an account and end its sessions")
def suspend_user(request: Request, user_id: UUID, body: ReasonRequest, actor: UpdateUsers) -> Any:
    user_service.suspend_user(
        actor,
        user_id,
        reason_code=body.reason_code,
        request_id=get_request_id(request),
        ip=client_ip(request),
    )
    return _detail(request, actor, user_id, "Account suspended")


@router.post("/users/{user_id}/reactivate", summary="Reactivate a suspended account")
def reactivate_user(
    request: Request, user_id: UUID, body: ReasonRequest, actor: UpdateUsers
) -> Any:
    user_service.reactivate_user(
        actor,
        user_id,
        reason_code=body.reason_code,
        request_id=get_request_id(request),
        ip=client_ip(request),
    )
    return _detail(request, actor, user_id, "Account reactivated")


# ------------------------------------------ sessions ------------------------------------------


@router.get("/users/{user_id}/sessions", summary="A platform user's sessions")
def list_user_sessions(
    request: Request,
    user_id: UUID,
    actor: ViewSessions,
    page: PageDep,
    sort_by: str | None = None,
    sort_order: str | None = None,
    status: str | None = None,
) -> Any:
    sort = resolve_sort(
        sort_by,
        sort_order or "desc",
        allowed=user_service.SESSION_SORTABLE,
        default="created_at",
    )
    filters = validate_filters({"status": status}, allowed={"status"})
    if "status" in filters and filters["status"] not in user_service.SESSION_STATUS_FILTERS:
        raise AppError(
            422,
            "INVALID_FILTER_VALUE",
            "Unsupported filter value",
            [{"field": "status", "allowed": list(user_service.SESSION_STATUS_FILTERS)}],
        )
    rows, total = user_service.list_user_sessions(
        actor, user_id, page, sort, status=filters.get("status")
    )
    data = [SessionAdminOut.model_validate(row) for row in rows]
    return SuccessEnvelope[list[SessionAdminOut]].model_validate(
        success_body(request, data, "OK", meta=page.meta(total))
    )


@router.post("/users/{user_id}/sessions/revoke-all", summary="End all of a user's sessions")
def revoke_all_sessions(request: Request, user_id: UUID, actor: EndSessions) -> Any:
    ended = user_service.revoke_all_user_sessions(
        actor, user_id, request_id=get_request_id(request), ip=client_ip(request)
    )
    return SuccessEnvelope[RevokedOut].model_validate(
        success_body(request, RevokedOut(revoked=ended), "Sessions ended")
    )


@router.post("/users/{user_id}/sessions/{session_id}/revoke", summary="End one session")
def revoke_session(request: Request, user_id: UUID, session_id: UUID, actor: EndSessions) -> Any:
    ended = user_service.revoke_user_session(
        actor,
        user_id,
        session_id,
        request_id=get_request_id(request),
        ip=client_ip(request),
    )
    return SuccessEnvelope[RevokedOut].model_validate(
        success_body(request, RevokedOut(revoked=ended), "Session ended")
    )


# ----------------------------------------- assignments ----------------------------------------


@router.post(
    "/users/{user_id}/assignments",
    status_code=201,
    summary="Give a user a platform role",
)
def assign_role(
    request: Request,
    user_id: UUID,
    body: AssignRoleRequest,
    actor: CreateAssignment,
    idempotency: IdempotencyHeader = None,
) -> Any:
    key = idempotency_key(idempotency)
    fp = fingerprint(
        op="assign",
        user=str(user_id),
        role=str(body.role_id),
        expires=str(body.expires_at),
    )
    with idempotent(platform_scope(actor.user_id, key), fp) as slot:
        if slot.replay is not None:
            return _assignment(
                request,
                actor,
                UUID(slot.replay["assignment_id"]),
                "Role already assigned",
            )
        assignment_id = grant_platform_role(
            actor,
            target_user_id=user_id,
            role_id=body.role_id,
            expires_at=body.expires_at,
            request_id=get_request_id(request),
        )
        slot.complete({"assignment_id": str(assignment_id)})
    return _assignment(request, actor, assignment_id, "Role assigned")


def _change(
    request: Request,
    actor: PlatformActor,
    assignment_id: UUID,
    change: str,
    message: str,
) -> Any:
    change_platform_assignment(
        actor,
        assignment_id=assignment_id,
        change=change,
        request_id=get_request_id(request),
    )
    return _assignment(request, actor, assignment_id, message)


@router.post("/assignments/{assignment_id}/suspend", summary="Suspend a role assignment")
def suspend_assignment(request: Request, assignment_id: UUID, actor: UpdateAssignment) -> Any:
    return _change(request, actor, assignment_id, "suspend", "Role suspended")


@router.post("/assignments/{assignment_id}/restore", summary="Restore a suspended assignment")
def restore_assignment(request: Request, assignment_id: UUID, actor: UpdateAssignment) -> Any:
    return _change(request, actor, assignment_id, "restore", "Role restored")


@router.post("/assignments/{assignment_id}/revoke", summary="Revoke a role assignment")
def revoke_assignment(request: Request, assignment_id: UUID, actor: DeleteAssignment) -> Any:
    return _change(request, actor, assignment_id, "revoke", "Role revoked")
