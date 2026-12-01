"""Access & role management on top of the existing authorization engine.

No second authorization system: roles/permissions/assignments are the same tables the engine
reads. This module only *manages* them, with these safeguards:

* system roles are immutable; custom roles are tenant-owned, fully editable (name, description,
  permissions, status) at any time, also while assigned, and are always referenced by id;
* editing is bounded by delegation: an actor can only manage a role whose permissions they hold
  themselves, and can never remove their own last way to manage roles;
* an inactive role keeps its assignments but grants nothing (the engine ignores it);
* no privilege escalation: a role may only contain permissions the actor holds;
* assigned-type roles (Faculty, Campus Admin, ...) can never be tenant-wide;
* student accounts only hold the Student role, staff accounts never do;
* the last tenant-wide Institution Admin cannot be revoked;
* every change invalidates the permission cache and writes an audit event.
"""

import re
import uuid
from datetime import UTC, datetime
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Query
from pydantic import StringConstraints, field_validator
from sqlalchemy import and_, delete, func, insert, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.authz.context import AuthContext
from app.authz.dependencies import require_permission
from app.authz.permissions import PERMISSION_INDEX, PERMISSIONS, P
from app.authz.system_roles import SYSTEM_ROLE_INDEX, VISIBLE_SYSTEM_ROLE_KEYS
from app.core.errors import BusinessRuleError, ConflictError, NotFoundError, ValidationFailedError
from app.core.responses import Envelope, ok
from app.core.schemas import CamelModel, StrictRequest
from app.modules.crud.toolkit import ListParams, audit, list_params, paginate
from app.modules.identity.models import (
    Permission,
    Role,
    RolePermission,
    TenantMembership,
    User,
    UserRole,
)
from app.modules.identity.repository import _active_assignment_clause
from app.modules.institution.models import Batch, Campus, Department, Program, Section
from app.modules.people.access import grant_role, invalidate_tenant, invalidate_user

router = APIRouter(tags=["access"])

HIERARCHY_MODELS: dict[str, Any] = {
    "campus": Campus,
    "department": Department,
    "program": Program,
    "batch": Batch,
    "section": Section,
}
CUSTOM_ROLE_SCOPES = ("tenant", *HIERARCHY_MODELS)
RoleKey = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]{2,62}$")]


# ----------------------------------------------------------------- schemas
class PermissionOut(CamelModel):
    key: str
    domain: str
    description: str
    scoped: bool


RoleStatus = Literal["active", "inactive"]


class RoleOut(CamelModel):
    id: uuid.UUID
    key: str
    name: str
    description: str
    is_system: bool
    status: RoleStatus = "active"
    permissions: list[str]
    assignment_count: int
    user_count: int = 0
    allowed_scope_types: list[str]
    # Whether the signed-in user may edit it: custom role whose permissions they all hold.
    can_edit: bool = False


class RoleCreate(StrictRequest):
    # The key is an internal stable slug; derived from the name when omitted. References use ids.
    key: RoleKey | None = None
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80)]
    description: Annotated[str, StringConstraints(max_length=300)] = ""
    permissions: list[str]
    status: RoleStatus = "active"


class RoleUpdate(StrictRequest):
    name: (
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80)] | None
    ) = None
    description: Annotated[str, StringConstraints(max_length=300)] | None = None
    permissions: list[str] | None = None
    status: RoleStatus | None = None


class AssignmentCreate(StrictRequest):
    user_id: uuid.UUID
    role_id: uuid.UUID
    scope_type: str = "tenant"
    scope_id: uuid.UUID | None = None
    valid_to: datetime | None = None

    @field_validator("valid_to")
    @classmethod
    def _future(cls, value: datetime | None) -> datetime | None:
        if value is not None and value.tzinfo is None:
            raise ValueError("valid_to must include a timezone")
        if value is not None and value <= datetime.now(UTC):
            raise ValueError("valid_to must be in the future")
        return value


class AssignmentOut(CamelModel):
    id: uuid.UUID
    user_id: uuid.UUID
    user_name: str
    user_email: str
    role_id: uuid.UUID
    role_key: str
    role_name: str
    scope_type: str
    scope_id: uuid.UUID | None = None
    scope_name: str | None = None
    valid_from: datetime
    valid_to: datetime | None = None


# ----------------------------------------------------------------- helpers
async def scope_names(
    db: AsyncSession, pairs: set[tuple[str, uuid.UUID]]
) -> dict[tuple[str, uuid.UUID], str]:
    out: dict[tuple[str, uuid.UUID], str] = {}
    for scope_type, model in HIERARCHY_MODELS.items():
        ids = {i for t, i in pairs if t == scope_type}
        if not ids:
            continue
        rows = (await db.execute(select(model.id, model.name).where(model.id.in_(ids)))).all()
        out.update({(scope_type, rid): name for rid, name in rows})
    return out


async def describe_assignments(
    db: AsyncSession,
    *,
    user_ids: list[uuid.UUID] | None = None,
    role_id: uuid.UUID | None = None,
    role_key: str | None = None,
    assignment_ids: list[uuid.UUID] | None = None,
) -> list[AssignmentOut]:
    stmt = (
        select(UserRole, Role.key, Role.name, User.full_name, User.email)
        .join(Role, Role.id == UserRole.role_id)
        .join(User, User.id == UserRole.user_id)
        .order_by(User.full_name, Role.name, UserRole.scope_type)
    )
    if user_ids is not None:
        stmt = stmt.where(UserRole.user_id.in_(user_ids))
    if role_id is not None:
        stmt = stmt.where(UserRole.role_id == role_id)
    if role_key is not None:
        stmt = stmt.where(Role.key == role_key)
    if assignment_ids is not None:
        stmt = stmt.where(UserRole.id.in_(assignment_ids))
    rows = (await db.execute(stmt)).all()
    names = await scope_names(db, {(r[0].scope_type, r[0].scope_id) for r in rows if r[0].scope_id})
    return [
        AssignmentOut(
            id=a.id,
            user_id=a.user_id,
            user_name=full_name,
            user_email=str(email),
            role_id=a.role_id,
            role_key=key,
            role_name=name,
            scope_type=a.scope_type,
            scope_id=a.scope_id,
            scope_name=names.get((a.scope_type, a.scope_id)) if a.scope_id else None,
            valid_from=a.valid_from,
            valid_to=a.valid_to,
        )
        for a, key, name, full_name, email in rows
    ]


async def _role_out(db: AsyncSession, role: Role, held: set[str] | None = None) -> RoleOut:
    perms = (
        (
            await db.execute(
                select(Permission.key)
                .join(RolePermission, RolePermission.permission_id == Permission.id)
                .where(RolePermission.role_id == role.id)
                .order_by(Permission.key)
            )
        )
        .scalars()
        .all()
    )
    count = await db.scalar(select(func.count(UserRole.id)).where(UserRole.role_id == role.id))
    users = await db.scalar(
        select(func.count(func.distinct(UserRole.user_id))).where(UserRole.role_id == role.id)
    )
    template = SYSTEM_ROLE_INDEX.get(role.key) if role.is_system else None
    return RoleOut(
        id=role.id,
        key=role.key,
        name=role.name,
        description=role.description,
        is_system=role.is_system,
        status=role.status,
        permissions=list(perms),
        assignment_count=int(count or 0),
        user_count=int(users or 0),
        allowed_scope_types=list(template.allowed_scope_types if template else CUSTOM_ROLE_SCOPES),
        can_edit=(not role.is_system) and held is not None and set(perms) <= held,
    )


async def _validated_permissions(ctx: AuthContext, keys: list[str]) -> list[str]:
    unique = sorted(set(keys))
    unknown = [k for k in unique if k not in PERMISSION_INDEX]
    if unknown:
        raise ValidationFailedError(
            "Unknown permissions", details=[{"field": "permissions", "message": ", ".join(unknown)}]
        )
    if not unique:
        raise ValidationFailedError("A role needs at least one permission")
    held = await ctx.authz.permissions()
    escalation = [k for k in unique if k not in held]
    if escalation:
        raise BusinessRuleError(
            "You cannot grant permissions you do not hold: " + ", ".join(escalation),
            code="PRIVILEGE_ESCALATION",
        )
    return unique


async def _set_role_permissions(ctx: AuthContext, role_id: uuid.UUID, keys: list[str]) -> None:
    await ctx.db.execute(delete(RolePermission).where(RolePermission.role_id == role_id))
    result = await ctx.db.execute(
        select(Permission.key, Permission.id).where(Permission.key.in_(keys))
    )
    ids: dict[str, uuid.UUID] = {k: v for k, v in result.all()}
    for key in keys:
        await ctx.db.execute(
            insert(RolePermission).values(
                tenant_id=ctx.tenant_id, role_id=role_id, permission_id=ids[key]
            )
        )


def _slug(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
    if not slug or not slug[0].isalpha():
        slug = f"role_{slug}".strip("_")
    return slug[:56].strip("_").ljust(3, "x")


async def _unique_key(ctx: AuthContext, wanted: str) -> str:
    taken = set((await ctx.db.execute(select(Role.key))).scalars()) | set(SYSTEM_ROLE_INDEX)
    key, n = wanted, 2
    while key in taken:
        key, n = f"{wanted}_{n}", n + 1
    return key


async def _assert_unique_name(
    ctx: AuthContext, name: str, exclude: uuid.UUID | None = None
) -> None:
    stmt = select(Role.id).where(func.lower(Role.name) == name.lower())
    if exclude is not None:
        stmt = stmt.where(Role.id != exclude)
    if await ctx.db.scalar(stmt) is not None:
        raise ConflictError("A role with this name already exists", code="DUPLICATE")


async def _current_permissions(ctx: AuthContext, role_id: uuid.UUID) -> list[str]:
    return list(
        (
            await ctx.db.execute(
                select(Permission.key)
                .join(RolePermission, RolePermission.permission_id == Permission.id)
                .where(RolePermission.role_id == role_id)
                .order_by(Permission.key)
            )
        )
        .scalars()
        .all()
    )


async def _assert_within_authority(ctx: AuthContext, current: list[str]) -> None:
    """Delegation boundary: only a role made of permissions the actor holds may be managed."""
    beyond = sorted(set(current) - await ctx.authz.permissions())
    if beyond:
        raise BusinessRuleError(
            "This role contains permissions you do not hold, so you cannot change it: "
            + ", ".join(beyond),
            code="PRIVILEGE_ESCALATION",
        )


async def _assert_keeps_access(
    ctx: AuthContext, role_id: uuid.UUID, new_keys: list[str], active: bool
) -> None:
    """The actor must not lose their last way to manage roles through this very change."""
    others = set(
        (
            await ctx.db.execute(
                select(Permission.key)
                .select_from(UserRole)
                .join(
                    RolePermission,
                    and_(
                        RolePermission.tenant_id == UserRole.tenant_id,
                        RolePermission.role_id == UserRole.role_id,
                    ),
                )
                .join(Permission, Permission.id == RolePermission.permission_id)
                .join(Role, and_(Role.tenant_id == UserRole.tenant_id, Role.id == UserRole.role_id))
                .where(
                    UserRole.user_id == ctx.user_id,
                    UserRole.role_id != role_id,
                    _active_assignment_clause(),
                    Role.status == "active",
                )
            )
        ).scalars()
    )
    via_this_role = bool(
        await ctx.db.scalar(
            select(func.count(UserRole.id)).where(
                UserRole.user_id == ctx.user_id,
                UserRole.role_id == role_id,
                _active_assignment_clause(),
            )
        )
    )
    after = others | (set(new_keys) if (active and via_this_role) else set())
    if P.ACCESS_ROLE_MANAGE not in after:
        raise BusinessRuleError(
            "This change would remove your own access to manage roles. Ask another "
            "administrator to make it, or keep the role management permission.",
            code="LAST_ADMIN_ACCESS",
        )


# ------------------------------------------------------------------- routes
@router.get(
    "/permissions", response_model=Envelope[list[PermissionOut]], summary="Permission catalogue"
)
async def list_permissions(
    ctx: AuthContext = Depends(require_permission(P.ACCESS_ROLE_READ)),
) -> dict[str, Any]:
    return ok(
        [
            PermissionOut(key=p.key, domain=p.domain, description=p.description, scoped=p.scoped)
            for p in PERMISSIONS
        ]
    )


@router.get("/roles", response_model=Envelope[list[RoleOut]], summary="List roles")
async def list_roles(
    include_system: Annotated[bool, Query(alias="includeSystem")] = False,
    ctx: AuthContext = Depends(require_permission(P.ACCESS_ROLE_READ)),
) -> dict[str, Any]:
    """The institution's own (custom) roles plus the read-only Institution Admin. Other system
    roles are internal technical definitions: not listed unless ``includeSystem=true``."""
    stmt = select(Role).order_by(Role.is_system.desc(), Role.name)
    if not include_system:
        stmt = stmt.where(
            Role.is_system.is_(False) | Role.key.in_(sorted(VISIBLE_SYSTEM_ROLE_KEYS))
        )
    roles = (await ctx.db.execute(stmt)).scalars().all()
    held = set(await ctx.authz.permissions())
    return ok([await _role_out(ctx.db, r, held) for r in roles])


@router.get("/roles/{role_id}", response_model=Envelope[RoleOut], summary="Role detail")
async def get_role(
    role_id: uuid.UUID, ctx: AuthContext = Depends(require_permission(P.ACCESS_ROLE_READ))
) -> dict[str, Any]:
    role = await ctx.db.get(Role, role_id)
    if role is None:
        raise NotFoundError("Role not found")
    return ok(await _role_out(ctx.db, role, set(await ctx.authz.permissions())))


@router.post(
    "/roles", status_code=201, response_model=Envelope[RoleOut], summary="Create a custom role"
)
async def create_role(
    body: RoleCreate, ctx: AuthContext = Depends(require_permission(P.ACCESS_ROLE_MANAGE))
) -> dict[str, Any]:
    if body.key is not None and body.key in SYSTEM_ROLE_INDEX:
        raise ConflictError("This key is reserved for a system role", code="DUPLICATE")
    await _assert_unique_name(ctx, body.name)
    keys = await _validated_permissions(ctx, body.permissions)
    key = body.key or await _unique_key(ctx, _slug(body.name))
    role_id = uuid.uuid4()
    try:
        await ctx.db.execute(
            insert(Role).values(
                id=role_id,
                tenant_id=ctx.tenant_id,
                key=key,
                name=body.name,
                description=body.description,
                is_system=False,
                status=body.status,
            )
        )
        await _set_role_permissions(ctx, role_id, keys)
    except IntegrityError as exc:
        await ctx.db.rollback()
        raise ConflictError("A role with this key already exists", code="DUPLICATE") from exc
    await audit(
        ctx,
        "access.role.created",
        "role",
        role_id,
        {"key": key, "permissions": keys},
        after_state={
            "name": body.name,
            "description": body.description,
            "status": body.status,
            "permissions": keys,
        },
    )
    await ctx.db.commit()
    role = await ctx.db.get(Role, role_id)
    assert role is not None
    return ok(await _role_out(ctx.db, role, set(await ctx.authz.permissions())))


@router.patch("/roles/{role_id}", response_model=Envelope[RoleOut], summary="Update a custom role")
async def update_role(
    role_id: uuid.UUID,
    body: RoleUpdate,
    ctx: AuthContext = Depends(require_permission(P.ACCESS_ROLE_MANAGE)),
) -> dict[str, Any]:
    """Edit name, description, permissions and status at any time, also while the role is
    assigned. Assignments are never touched; permission and status changes apply to every holder
    immediately (the permission cache of the institution is dropped)."""
    role = await ctx.db.get(Role, role_id)
    if role is None:
        raise NotFoundError("Role not found")
    if role.is_system:
        raise BusinessRuleError("System roles cannot be modified", code="SYSTEM_ROLE_IMMUTABLE")

    before_perms = await _current_permissions(ctx, role_id)
    await _assert_within_authority(ctx, before_perms)
    before = {
        "name": role.name,
        "description": role.description,
        "status": role.status,
        "permissions": before_perms,
    }
    new_perms = before_perms
    if body.permissions is not None:
        new_perms = await _validated_permissions(ctx, body.permissions)
    new_status = body.status or role.status
    if new_perms != before_perms or new_status != role.status:
        await _assert_keeps_access(ctx, role_id, new_perms, new_status == "active")

    if body.name is not None and body.name.lower() != role.name.lower():
        await _assert_unique_name(ctx, body.name, exclude=role_id)
    if body.name is not None:
        role.name = body.name
    if body.description is not None:
        role.description = body.description
    role.status = new_status
    perms_changed = new_perms != before_perms
    if perms_changed:
        await _set_role_permissions(ctx, role_id, new_perms)
    await ctx.db.flush()
    after = {
        "name": role.name,
        "description": role.description,
        "status": role.status,
        "permissions": new_perms,
    }
    holders = await ctx.db.scalar(
        select(func.count(func.distinct(UserRole.user_id))).where(UserRole.role_id == role_id)
    )
    if perms_changed or new_status != before["status"]:
        await invalidate_tenant(ctx)  # every holder sees the change on their next request
    await audit(
        ctx,
        "access.role.updated",
        "role",
        role_id,
        {"fields": list(body.model_dump(exclude_unset=True)), "users_affected": int(holders or 0)},
        before_state=before,
        after_state=after,
    )
    if perms_changed:
        await audit(
            ctx,
            "access.role.permissions_changed",
            "role",
            role_id,
            {
                "added": sorted(set(new_perms) - set(before_perms)),
                "removed": sorted(set(before_perms) - set(new_perms)),
                "users_affected": int(holders or 0),
            },
        )
    if new_status != before["status"]:
        await audit(
            ctx,
            "access.role.activated" if new_status == "active" else "access.role.deactivated",
            "role",
            role_id,
            {"users_affected": int(holders or 0)},
        )
    await ctx.db.commit()
    return ok(await _role_out(ctx.db, role, set(await ctx.authz.permissions())))


@router.delete("/roles/{role_id}", status_code=204, summary="Delete an unused custom role")
async def delete_role(
    role_id: uuid.UUID, ctx: AuthContext = Depends(require_permission(P.ACCESS_ROLE_MANAGE))
) -> None:
    role = await ctx.db.get(Role, role_id)
    if role is None:
        raise NotFoundError("Role not found")
    if role.is_system:
        raise BusinessRuleError("System roles cannot be deleted", code="SYSTEM_ROLE_IMMUTABLE")
    in_use = await ctx.db.scalar(select(func.count(UserRole.id)).where(UserRole.role_id == role_id))
    if in_use:
        raise ConflictError(
            f"The role is assigned to {in_use} user(s). Revoke those assignments first."
        )
    await ctx.db.execute(delete(Role).where(Role.id == role_id))
    await audit(ctx, "access.role.deleted", "role", role_id, {"key": role.key})
    await ctx.db.commit()


@router.get(
    "/role-assignments",
    response_model=Envelope[list[AssignmentOut]],
    summary="List role assignments",
)
async def list_assignments(
    ctx: AuthContext = Depends(require_permission(P.ACCESS_ROLE_READ)),
    params: ListParams = Depends(list_params),
) -> dict[str, Any]:
    stmt = (
        select(UserRole.id)
        .join(Role, Role.id == UserRole.role_id)
        .join(User, User.id == UserRole.user_id)
        .order_by(User.full_name, Role.name)
    )
    for name, column in (("userId", UserRole.user_id), ("roleId", UserRole.role_id)):
        value = params.uuid_filter(name)
        if value is not None:
            stmt = stmt.where(column == value)
    if params.q:
        like = f"%{params.q}%"
        stmt = stmt.where(
            (User.full_name.ilike(like)) | (User.email.ilike(like)) | (Role.name.ilike(like))
        )
    rows, meta = await paginate(ctx.db, stmt, params)
    wanted = {r[0] for r in rows}
    order = {r[0]: i for i, r in enumerate(rows)}
    described = sorted(
        await describe_assignments(ctx.db, assignment_ids=list(wanted)), key=lambda a: order[a.id]
    )
    return ok(described, meta)


@router.post(
    "/role-assignments",
    status_code=201,
    response_model=Envelope[AssignmentOut],
    summary="Assign a role",
)
async def create_assignment(
    body: AssignmentCreate, ctx: AuthContext = Depends(require_permission(P.ACCESS_ROLE_MANAGE))
) -> dict[str, Any]:
    role = await ctx.db.get(Role, body.role_id)
    if role is None:
        raise ValidationFailedError(
            "Unknown role", details=[{"field": "roleId", "message": "Role not found"}]
        )
    if role.status != "active":
        raise BusinessRuleError(
            "This role is inactive. Activate it before assigning it.", code="ROLE_INACTIVE"
        )
    membership = await ctx.db.scalar(
        select(TenantMembership).where(TenantMembership.user_id == body.user_id)
    )
    if membership is None:
        raise ValidationFailedError(
            "Unknown user", details=[{"field": "userId", "message": "User not found"}]
        )

    template = SYSTEM_ROLE_INDEX.get(role.key) if role.is_system else None
    allowed = template.allowed_scope_types if template else CUSTOM_ROLE_SCOPES
    if body.scope_type not in allowed:
        raise BusinessRuleError(
            f"{role.name} can only be assigned at: {', '.join(allowed)}", code="INVALID_SCOPE"
        )
    if (body.scope_type == "tenant") != (body.scope_id is None):
        raise ValidationFailedError(
            "Provide scopeId for scoped assignments (and omit it for tenant-wide)"
        )
    if body.scope_id is not None:
        model = HIERARCHY_MODELS.get(body.scope_type)
        if model is None or await ctx.db.get(model, body.scope_id) is None:
            raise ValidationFailedError(
                "The scope does not exist",
                details=[{"field": "scopeId", "message": f"Unknown {body.scope_type}"}],
            )
    is_student_role = template is not None and template.user_type == "student"
    if (membership.user_type == "student") != is_student_role:
        raise BusinessRuleError(
            "Student accounts hold only the Student role; staff accounts never do"
        )

    role_perms = set((await _role_out(ctx.db, role)).permissions)
    escalation = sorted(role_perms - await ctx.authz.permissions())
    if escalation:
        raise BusinessRuleError(
            "You cannot grant a role containing permissions you do not hold",
            code="PRIVILEGE_ESCALATION",
        )

    try:
        assignment_id = await grant_role(
            ctx, body.user_id, role.key, body.scope_type, body.scope_id, body.valid_to
        )
    except IntegrityError as exc:
        await ctx.db.rollback()
        raise ConflictError("This assignment already exists") from exc
    await ctx.db.commit()
    described = await describe_assignments(ctx.db, assignment_ids=[assignment_id])
    return ok(described[0])


@router.delete(
    "/role-assignments/{assignment_id}", status_code=204, summary="Revoke a role assignment"
)
async def revoke_assignment(
    assignment_id: uuid.UUID, ctx: AuthContext = Depends(require_permission(P.ACCESS_ROLE_MANAGE))
) -> None:
    assignment = await ctx.db.get(UserRole, assignment_id)
    if assignment is None:
        raise NotFoundError("Assignment not found")
    role = await ctx.db.get(Role, assignment.role_id)
    if role is not None and role.key == "institution_admin" and assignment.scope_type == "tenant":
        admins = await ctx.db.scalar(
            select(func.count(UserRole.id))
            .join(Role, Role.id == UserRole.role_id)
            .join(
                TenantMembership,
                (TenantMembership.user_id == UserRole.user_id)
                & (TenantMembership.status == "active"),
            )
            .where(Role.key == "institution_admin", UserRole.scope_type == "tenant")
        )
        if (admins or 0) <= 1:
            raise BusinessRuleError(
                "The last Institution Admin cannot be removed", code="LAST_ADMIN"
            )
    await ctx.db.execute(delete(UserRole).where(UserRole.id == assignment_id))
    await invalidate_user(ctx, assignment.user_id)
    await audit(
        ctx,
        "access.role.revoked",
        "user",
        assignment.user_id,
        {
            "role": role.key if role else None,
            "scope_type": assignment.scope_type,
            "scope_id": str(assignment.scope_id) if assignment.scope_id else None,
        },
    )
    await ctx.db.commit()
