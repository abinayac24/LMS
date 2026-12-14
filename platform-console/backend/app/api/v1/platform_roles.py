"""Super Admin roles: /api/v1/platform/roles (ADR-0007, ADR-0039).

Custom platform roles can be created, renamed, given or stripped of permissions and deleted; system
roles are read-only. Every route needs a specific permission on top of an active platform role, and
the escalation rules live in the service (nobody hands out a permission they do not hold).
"""

import re
from datetime import datetime
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from app.api.v1.invitation_common import IdempotencyHeader
from app.authorization.dependencies import require_platform_permission
from app.core.exceptions import AppError
from app.core.idempotency import (
    fingerprint,
    idempotency_key,
    idempotent,
    platform_scope,
)
from app.core.pagination import PageDep, resolve_sort, validate_filters
from app.core.responses import SuccessEnvelope, get_request_id, success_body
from app.platform_admin import roles as role_service
from app.platform_admin.actor import PlatformActor

router = APIRouter(prefix="/platform/roles", tags=["platform-roles"])

View = Annotated[PlatformActor, Depends(require_platform_permission("role.view_all"))]
Create = Annotated[PlatformActor, Depends(require_platform_permission("role.create"))]
Update = Annotated[PlatformActor, Depends(require_platform_permission("role.update"))]
Delete = Annotated[PlatformActor, Depends(require_platform_permission("role.delete"))]

_PERMISSION_CODE = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$")
RoleName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Description = Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)]


class RoleOut(BaseModel):
    id: UUID
    code: str
    name: str
    description: str | None
    is_system: bool
    permission_count: int
    active_assignment_count: int
    created_at: datetime
    updated_at: datetime
    version: int


class RoleDetailOut(RoleOut):
    permissions: list[str]


def _check_codes(codes: list[str]) -> list[str]:
    for code in codes:
        if not _PERMISSION_CODE.match(code) or len(code) > 100:
            raise ValueError("Invalid permission code")
    if len(set(codes)) != len(codes):
        raise ValueError("Permission codes must be unique")
    return codes


class CreateRoleRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: Annotated[str, Field(pattern=r"^[a-z][a-z0-9_]{1,63}$")]
    name: RoleName
    description: Description | None = None
    permission_codes: Annotated[list[str], Field(max_length=300)]

    @field_validator("permission_codes")
    @classmethod
    def _valid_codes(cls, value: list[str]) -> list[str]:
        return _check_codes(value)


class UpdateRoleRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: RoleName | None = None
    description: Description | None = None
    version: Annotated[int, Field(ge=1)]


class SetPermissionsRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    permission_codes: Annotated[list[str], Field(max_length=300)]
    version: Annotated[int, Field(ge=1)]

    @field_validator("permission_codes")
    @classmethod
    def _valid_codes(cls, value: list[str]) -> list[str]:
        return _check_codes(value)


def _detail(request: Request, actor: PlatformActor, role_id: UUID, message: str) -> Any:
    row = role_service.get_role(actor, role_id)
    return SuccessEnvelope[RoleDetailOut].model_validate(
        success_body(request, RoleDetailOut.model_validate(row), message)
    )


@router.get("", summary="List platform roles")
def list_roles(
    request: Request,
    actor: View,
    page: PageDep,
    sort_by: str | None = None,
    sort_order: str | None = None,
    is_system: str | None = None,
    q: str | None = None,
) -> Any:
    sort = resolve_sort(
        sort_by,
        sort_order or "asc",
        allowed=role_service.SORTABLE_COLUMNS,
        default="name",
    )
    filters = validate_filters({"is_system": is_system, "q": q}, allowed={"is_system", "q"})
    system_filter: bool | None = None
    if "is_system" in filters:
        if filters["is_system"] not in ("true", "false"):
            raise AppError(
                422,
                "INVALID_FILTER_VALUE",
                "Unsupported filter value",
                [{"field": "is_system", "allowed": ["true", "false"]}],
            )
        system_filter = filters["is_system"] == "true"
    term = filters.get("q", "").strip()
    if term and len(term) < 2:
        raise AppError(
            422,
            "INVALID_FILTER_VALUE",
            "Unsupported filter value",
            [{"field": "q", "message": "Enter at least 2 characters"}],
        )
    rows, total = role_service.list_roles(
        actor, page, sort, is_system=system_filter, q=term or None
    )
    data = [RoleOut.model_validate(row) for row in rows]
    return SuccessEnvelope[list[RoleOut]].model_validate(
        success_body(request, data, "OK", meta=page.meta(total))
    )


@router.get("/{role_id}", summary="One platform role with its permissions")
def get_role(request: Request, role_id: UUID, actor: View) -> Any:
    return _detail(request, actor, role_id, "OK")


@router.post("", status_code=201, summary="Create a custom platform role")
def create_role(
    request: Request,
    body: CreateRoleRequest,
    actor: Create,
    idempotency: IdempotencyHeader = None,
) -> Any:
    key = idempotency_key(idempotency)
    fp = fingerprint(
        op="role.create",
        code=body.code,
        name=body.name,
        description=body.description or "",
        permissions=",".join(sorted(body.permission_codes)),
    )
    with idempotent(platform_scope(actor.user_id, key), fp) as slot:
        if slot.replay is not None:
            return _detail(request, actor, UUID(slot.replay["role_id"]), "Role already created")
        role_id = role_service.create_role(
            actor,
            code=body.code,
            name=body.name,
            description=body.description or None,
            permission_codes=body.permission_codes,
            request_id=get_request_id(request),
        )
        slot.complete({"role_id": str(role_id)})
    return _detail(request, actor, role_id, "Role created")


@router.patch("/{role_id}", summary="Rename a custom role or change its description")
def update_role(request: Request, role_id: UUID, body: UpdateRoleRequest, actor: Update) -> Any:
    if body.name is None and "description" not in body.model_fields_set:
        raise AppError(
            422,
            "VALIDATION_ERROR",
            "Request validation failed",
            [{"field": "name", "message": "Give a name or a description to change"}],
        )
    role_service.update_role(
        actor,
        role_id,
        name=body.name,
        description=body.description or None,
        description_given="description" in body.model_fields_set,
        version=body.version,
        request_id=get_request_id(request),
    )
    return _detail(request, actor, role_id, "Role updated")


@router.put("/{role_id}/permissions", summary="Set the permissions of a custom role")
def set_permissions(
    request: Request, role_id: UUID, body: SetPermissionsRequest, actor: Update
) -> Any:
    role_service.set_role_permissions(
        actor,
        role_id,
        permission_codes=body.permission_codes,
        version=body.version,
        request_id=get_request_id(request),
    )
    return _detail(request, actor, role_id, "Permissions updated")


@router.delete("/{role_id}", summary="Delete a custom role nobody uses")
def delete_role(request: Request, role_id: UUID, actor: Delete) -> Any:
    role_service.delete_role(actor, role_id, request_id=get_request_id(request))
    return SuccessEnvelope[None].model_validate(success_body(request, None, "Role deleted"))
