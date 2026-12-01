"""Staff management: users, faculty, trainers, placement officers, department heads.

Teaching/training assignments are *the source of scoped grants*: creating a faculty assignment
to a section also grants the Faculty role on exactly that section (and removing the last
assignment revokes it), so faculty reach only the sections/students they are assigned to.
"""

import uuid
from datetime import datetime
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Request, Response
from pydantic import AfterValidator, BaseModel, StringConstraints, model_validator
from sqlalchemy import Select, and_, delete, func, insert, select, update
from sqlalchemy.exc import IntegrityError

from app.authz.context import AuthContext
from app.authz.dependencies import require_permission
from app.authz.permissions import P
from app.authz.types import ResourceRef
from app.core.errors import BusinessRuleError, ConflictError, NotFoundError, ValidationFailedError
from app.core.responses import Envelope, ok
from app.core.schemas import CamelModel, StrictRequest
from app.modules.crud import idempotency as idem
from app.modules.crud.export import export_csv
from app.modules.crud.ratelimit import write_rate_limit
from app.modules.crud.toolkit import (
    ListParams,
    apply_search,
    apply_sort,
    audit,
    integrity_to_conflict,
    list_params,
    paginate,
)
from app.modules.identity.models import Role, TenantMembership, User, UserRole
from app.modules.institution.models import Batch, Campus, Department, Program, Section
from app.modules.institution.scoping import scope_clause
from app.modules.people.access import (
    create_account,
    email_new_account,
    grant_role,
    revoke_role_scope,
    set_membership_status,
)
from app.modules.people.models import (
    FacultyAssignment,
    FacultyProfile,
    StaffProfile,
    TrainerAssignment,
    TrainerProfile,
)
from app.modules.people.roles import AssignmentOut, describe_assignments

router = APIRouter(tags=["staff"])

Email = Annotated[
    str, StringConstraints(min_length=3, max_length=254), AfterValidator(lambda v: _norm_email(v))
]
FullName = Annotated[str, StringConstraints(min_length=2, max_length=120)]
Phone = Annotated[str, StringConstraints(max_length=40)]
EmpNo = Annotated[str, StringConstraints(min_length=1, max_length=40)]
Short = Annotated[str, StringConstraints(max_length=160)]


def _norm_email(value: str) -> str:
    value = value.strip().lower()
    if "@" not in value or value.startswith("@") or value.endswith("@"):
        raise ValueError("Enter a valid email address")
    return value


def _to_out(schema: type[BaseModel], row: Any, base: int = 0) -> Any:
    data = {a.key: getattr(row[base], a.key) for a in row[base].__mapper__.column_attrs}
    data.update({k: v for k, v in row._mapping.items() if isinstance(k, str)})
    return schema.model_validate(data)


# =========================================================== staff users
class UserCreate(StrictRequest):
    email: Email
    full_name: FullName
    phone: Phone | None = None
    employee_no: EmpNo | None = None
    designation: Short | None = None
    department_id: uuid.UUID | None = None
    password: Annotated[str, StringConstraints(max_length=128)] | None = None


class UserUpdate(StrictRequest):
    full_name: FullName | None = None
    phone: Phone | None = None
    employee_no: EmpNo | None = None
    designation: Short | None = None
    department_id: uuid.UUID | None = None


class UserOut(CamelModel):
    id: uuid.UUID
    email: str
    full_name: str
    phone: str | None = None
    status: str
    employee_no: str | None = None
    designation: str | None = None
    department_id: uuid.UUID | None = None
    department_name: str | None = None
    last_login_at: datetime | None = None
    created_at: datetime
    roles: list[AssignmentOut] = []
    temporary_password: str | None = None
    email_sent: bool = False


def _user_select() -> Select[Any]:
    return (
        select(
            User,
            TenantMembership.status.label("status"),
            StaffProfile.employee_no.label("employee_no"),
            StaffProfile.designation.label("designation"),
            StaffProfile.department_id.label("department_id"),
            Department.name.label("department_name"),
        )
        .join(TenantMembership, TenantMembership.user_id == User.id)
        .outerjoin(StaffProfile, StaffProfile.user_id == User.id)
        .outerjoin(Department, Department.id == StaffProfile.department_id)
        .where(TenantMembership.user_type == "staff")
    )


USER_SORT = {
    "fullName": User.full_name,
    "email": User.email,
    "status": TenantMembership.status,
    "createdAt": User.created_at,
    "lastLoginAt": User.last_login_at,
}


async def _users_with_roles(ctx: AuthContext, rows: list[Any]) -> list[UserOut]:
    outs = [_to_out(UserOut, r) for r in rows]
    if outs:
        by_user: dict[uuid.UUID, list[AssignmentOut]] = {}
        for a in await describe_assignments(ctx.db, user_ids=[o.id for o in outs]):
            by_user.setdefault(a.user_id, []).append(a)
        for o in outs:
            o.roles = by_user.get(o.id, [])
    return outs


async def _attach_roles(ctx: AuthContext, outs: list[UserOut]) -> None:
    by_user: dict[uuid.UUID, list[AssignmentOut]] = {}
    for a in await describe_assignments(ctx.db, user_ids=[o.id for o in outs]) if outs else []:
        by_user.setdefault(a.user_id, []).append(a)
    for o in outs:
        o.roles = by_user.get(o.id, [])


def _roles_text(roles: list[AssignmentOut]) -> str:
    return "; ".join(f"{r.role_name} ({r.scope_name or r.scope_type})" for r in roles)


async def _staff_user(ctx: AuthContext, user_id: uuid.UUID) -> UserOut:
    row = (await ctx.db.execute(_user_select().where(User.id == user_id))).first()
    if row is None:
        raise NotFoundError("User not found")
    return (await _users_with_roles(ctx, [row]))[0]


async def _user_list_statement(ctx: AuthContext, params: ListParams) -> Select[Any] | None:
    stmt = _user_select()
    if params.status:
        stmt = stmt.where(TenantMembership.status == params.status)
    role_key = params.raw.get("roleKey")
    if role_key:
        stmt = stmt.where(
            User.id.in_(
                select(UserRole.user_id)
                .join(Role, Role.id == UserRole.role_id)
                .where(Role.key == role_key)
            )
        )
    stmt = apply_search(stmt, params.q, [User.full_name, User.email, StaffProfile.employee_no])
    stmt = apply_sort(stmt, params.sort, USER_SORT, "fullName")
    return stmt


@router.get("/users", response_model=Envelope[list[UserOut]], summary="List staff users")
async def list_users(
    ctx: AuthContext = Depends(require_permission(P.PEOPLE_USER_READ)),
    params: ListParams = Depends(list_params),
) -> dict[str, Any]:
    stmt = await _user_list_statement(ctx, params)
    if stmt is None:
        return ok([], {"total": 0, "page": params.page, "pageSize": params.page_size})
    rows, meta = await paginate(ctx.db, stmt, params)
    return ok(await _users_with_roles(ctx, rows), meta)


# Registered before "/users/{user_id}" so "export" is never read as an id.
@router.get(
    "/users/export",
    summary="Export staff users as CSV",
    response_class=Response,
    dependencies=[Depends(write_rate_limit)],
)
async def export_users(
    ctx: AuthContext = Depends(require_permission(P.EXPORT_DATA)),
    params: ListParams = Depends(list_params),
) -> Response:
    """Same filters and sort as the list; needs data.export AND staff read access."""
    await ctx.authz.require(P.PEOPLE_USER_READ)
    return await export_csv(
        ctx,
        await _user_list_statement(ctx, params),
        schema=UserOut,
        to_out=lambda r: _to_out(UserOut, r),
        audit_action="people.user.exported",
        entity="user",
        filename="staff.csv",
        params=params,
        finalize=_attach_roles,
        render={"roles": _roles_text},
    )


@router.post(
    "/users", status_code=201, response_model=Envelope[UserOut], summary="Create a staff user"
)
async def create_user(
    request: Request,
    response: Response,
    body: UserCreate,
    ctx: AuthContext = Depends(require_permission(P.PEOPLE_USER_MANAGE)),
) -> dict[str, Any]:
    if body.department_id is not None and await ctx.db.get(Department, body.department_id) is None:
        raise ValidationFailedError(
            "Unknown department", details=[{"field": "departmentId", "message": "Not found"}]
        )
    guard = await idem.begin(ctx, request, response, body)
    if guard.replay is not None:
        return guard.replay
    account = await create_account(
        ctx,
        email=body.email,
        full_name=body.full_name,
        phone=body.phone,
        user_type="staff",
        password=body.password,
    )
    try:
        await ctx.db.execute(
            insert(StaffProfile).values(
                id=uuid.uuid4(),
                tenant_id=ctx.tenant_id,
                user_id=account.user_id,
                employee_no=body.employee_no,
                designation=body.designation,
                department_id=body.department_id,
            )
        )
        await audit(ctx, "people.user.created", "user", account.user_id, {"email": body.email})
        out = await _staff_user(ctx, account.user_id)
        await guard.save(ctx, 201, ok(out))  # never carries the temporary password
        await ctx.db.commit()
    except IntegrityError as exc:
        await ctx.db.rollback()
        raise integrity_to_conflict(exc, {}) from exc
    out.email_sent = await email_new_account(
        ctx, account, email=body.email, full_name=body.full_name
    )
    out.temporary_password = None if out.email_sent else account.temporary_password
    return ok(out)


@router.get("/users/{user_id}", response_model=Envelope[UserOut], summary="Staff user detail")
async def get_user(
    user_id: uuid.UUID, ctx: AuthContext = Depends(require_permission(P.PEOPLE_USER_READ))
) -> dict[str, Any]:
    return ok(await _staff_user(ctx, user_id))


@router.patch("/users/{user_id}", response_model=Envelope[UserOut], summary="Update a staff user")
async def update_user(
    user_id: uuid.UUID,
    body: UserUpdate,
    ctx: AuthContext = Depends(require_permission(P.PEOPLE_USER_MANAGE)),
) -> dict[str, Any]:
    await _staff_user(ctx, user_id)
    changes = body.model_dump(exclude_unset=True)
    if (
        changes.get("department_id")
        and await ctx.db.get(Department, changes["department_id"]) is None
    ):
        raise ValidationFailedError(
            "Unknown department", details=[{"field": "departmentId", "message": "Not found"}]
        )
    user_fields = {k: changes.pop(k) for k in ("full_name", "phone") if k in changes}
    if user_fields:
        await ctx.db.execute(update(User).where(User.id == user_id).values(**user_fields))
    if changes:
        profile = await ctx.db.scalar(select(StaffProfile).where(StaffProfile.user_id == user_id))
        if profile is None:
            await ctx.db.execute(
                insert(StaffProfile).values(
                    id=uuid.uuid4(), tenant_id=ctx.tenant_id, user_id=user_id, **changes
                )
            )
        else:
            for k, v in changes.items():
                setattr(profile, k, v)
    try:
        await ctx.db.flush()
    except IntegrityError as exc:
        await ctx.db.rollback()
        raise integrity_to_conflict(exc, {}) from exc
    await audit(ctx, "people.user.updated", "user", user_id, {"fields": [*user_fields, *changes]})
    await ctx.db.commit()
    return ok(await _staff_user(ctx, user_id))


async def _set_user_status(ctx: AuthContext, user_id: uuid.UUID, status: str) -> dict[str, Any]:
    await _staff_user(ctx, user_id)
    if status == "suspended":
        if user_id == ctx.user_id:
            raise BusinessRuleError(
                "You cannot deactivate your own account", code="SELF_DEACTIVATION"
            )
        is_admin = await ctx.db.scalar(
            select(func.count(UserRole.id))
            .join(Role, Role.id == UserRole.role_id)
            .where(
                UserRole.user_id == user_id,
                Role.key == "institution_admin",
                UserRole.scope_type == "tenant",
            )
        )
        if is_admin:
            others = await ctx.db.scalar(
                select(func.count(UserRole.id))
                .join(Role, Role.id == UserRole.role_id)
                .join(
                    TenantMembership,
                    and_(
                        TenantMembership.user_id == UserRole.user_id,
                        TenantMembership.status == "active",
                    ),
                )
                .where(
                    Role.key == "institution_admin",
                    UserRole.scope_type == "tenant",
                    UserRole.user_id != user_id,
                )
            )
            if not others:
                raise BusinessRuleError(
                    "The last active Institution Admin cannot be deactivated", code="LAST_ADMIN"
                )
    await set_membership_status(ctx, user_id, status)
    await audit(
        ctx,
        f"people.user.{'deactivated' if status == 'suspended' else 'activated'}",
        "user",
        user_id,
    )
    await ctx.db.commit()
    return ok(await _staff_user(ctx, user_id))


@router.post(
    "/users/{user_id}/deactivate",
    response_model=Envelope[UserOut],
    summary="Deactivate a staff user",
)
async def deactivate_user(
    user_id: uuid.UUID, ctx: AuthContext = Depends(require_permission(P.PEOPLE_USER_MANAGE))
) -> dict[str, Any]:
    return await _set_user_status(ctx, user_id, "suspended")


@router.post(
    "/users/{user_id}/activate", response_model=Envelope[UserOut], summary="Reactivate a staff user"
)
async def activate_user(
    user_id: uuid.UUID, ctx: AuthContext = Depends(require_permission(P.PEOPLE_USER_MANAGE))
) -> dict[str, Any]:
    return await _set_user_status(ctx, user_id, "active")


# ============================================================== faculty
class FacultyCreate(StrictRequest):
    email: Email
    full_name: FullName
    phone: Phone | None = None
    employee_no: EmpNo
    department_id: uuid.UUID
    designation: Short | None = None
    qualifications: Annotated[str, StringConstraints(max_length=300)] | None = None
    password: Annotated[str, StringConstraints(max_length=128)] | None = None


class FacultyUpdate(StrictRequest):
    full_name: FullName | None = None
    phone: Phone | None = None
    designation: Short | None = None
    qualifications: Annotated[str, StringConstraints(max_length=300)] | None = None


class FacultyOut(CamelModel):
    id: uuid.UUID
    user_id: uuid.UUID
    email: str
    full_name: str
    phone: str | None = None
    employee_no: str
    department_id: uuid.UUID
    department_name: str | None = None
    campus_id: uuid.UUID | None = None
    campus_name: str | None = None
    designation: str | None = None
    qualifications: str | None = None
    status: str
    membership_status: str | None = None
    assignment_count: int = 0
    created_at: datetime
    temporary_password: str | None = None
    email_sent: bool = False


class FacultyAssignmentIn(StrictRequest):
    section_id: uuid.UUID
    subject_label: Annotated[str, StringConstraints(max_length=120)] = ""
    assignment_role: Literal["instructor", "assistant"] = "instructor"


class FacultyAssignmentOut(CamelModel):
    id: uuid.UUID
    faculty_id: uuid.UUID
    section_id: uuid.UUID
    section_name: str | None = None
    batch_name: str | None = None
    program_name: str | None = None
    subject_label: str
    assignment_role: str
    created_at: datetime


def _faculty_select() -> Select[Any]:
    return (
        select(
            FacultyProfile,
            User.email.label("email"),
            User.full_name.label("full_name"),
            User.phone.label("phone"),
            TenantMembership.status.label("membership_status"),
            Department.name.label("department_name"),
            Campus.id.label("campus_id"),
            Campus.name.label("campus_name"),
            select(func.count(FacultyAssignment.id))
            .where(FacultyAssignment.faculty_id == FacultyProfile.id)
            .scalar_subquery()
            .label("assignment_count"),
        )
        .join(User, User.id == FacultyProfile.user_id)
        .join(TenantMembership, TenantMembership.user_id == FacultyProfile.user_id)
        .join(Department, Department.id == FacultyProfile.department_id)
        .join(Campus, Campus.id == Department.campus_id)
    )


FACULTY_SORT = {
    "fullName": User.full_name,
    "email": User.email,
    "employeeNo": FacultyProfile.employee_no,
    "departmentName": Department.name,
    "status": FacultyProfile.status,
    "createdAt": FacultyProfile.created_at,
}


async def _faculty(ctx: AuthContext, faculty_id: uuid.UUID) -> Any:
    row = (await ctx.db.execute(_faculty_select().where(FacultyProfile.id == faculty_id))).first()
    if row is None:
        raise NotFoundError("Faculty member not found")
    return row


async def _faculty_list_statement(ctx: AuthContext, params: ListParams) -> Select[Any] | None:
    flt = await ctx.authz.scope_filter(P.PEOPLE_FACULTY_READ)
    if flt.is_empty:
        return None
    stmt = _faculty_select().where(scope_clause("faculty", FacultyProfile.id, flt))
    for name, column in (("departmentId", Department.id), ("campusId", Campus.id)):
        value = params.uuid_filter(name)
        if value is not None:
            stmt = stmt.where(column == value)
    if params.status:
        stmt = stmt.where(FacultyProfile.status == params.status)
    stmt = apply_search(stmt, params.q, [User.full_name, User.email, FacultyProfile.employee_no])
    stmt = apply_sort(stmt, params.sort, FACULTY_SORT, "fullName")
    return stmt


@router.get("/faculty", response_model=Envelope[list[FacultyOut]], summary="List faculty")
async def list_faculty(
    ctx: AuthContext = Depends(require_permission(P.PEOPLE_FACULTY_READ)),
    params: ListParams = Depends(list_params),
) -> dict[str, Any]:
    stmt = await _faculty_list_statement(ctx, params)
    if stmt is None:
        return ok([], {"total": 0, "page": params.page, "pageSize": params.page_size})
    rows, meta = await paginate(ctx.db, stmt, params)
    return ok([_to_out(FacultyOut, r) for r in rows], meta)


# Registered before "/faculty/{id}" so "export" is never read as an id.
@router.get(
    "/faculty/export",
    summary="Export faculty as CSV",
    response_class=Response,
    dependencies=[Depends(write_rate_limit)],
)
async def export_faculty(
    ctx: AuthContext = Depends(require_permission(P.EXPORT_DATA)),
    params: ListParams = Depends(list_params),
) -> Response:
    """Same filters, scope and sort as the list; needs data.export AND faculty read access."""
    await ctx.authz.require(P.PEOPLE_FACULTY_READ)
    return await export_csv(
        ctx,
        await _faculty_list_statement(ctx, params),
        schema=FacultyOut,
        to_out=lambda r: _to_out(FacultyOut, r),
        audit_action="people.faculty.exported",
        entity="faculty",
        filename="faculty.csv",
        params=params,
    )


@router.post(
    "/faculty",
    status_code=201,
    response_model=Envelope[FacultyOut],
    summary="Create a faculty member",
)
async def create_faculty(
    request: Request,
    response: Response,
    body: FacultyCreate,
    ctx: AuthContext = Depends(require_permission(P.PEOPLE_FACULTY_MANAGE)),
) -> dict[str, Any]:
    department = await ctx.db.get(Department, body.department_id)
    if department is None:
        raise ValidationFailedError(
            "Unknown department", details=[{"field": "departmentId", "message": "Not found"}]
        )
    await ctx.authz.authorize(
        P.PEOPLE_FACULTY_MANAGE, ResourceRef("department", body.department_id)
    )
    if department.status != "active":
        raise ConflictError("The selected department is inactive")
    guard = await idem.begin(ctx, request, response, body)
    if guard.replay is not None:
        return guard.replay
    faculty_id = uuid.uuid4()
    account = await create_account(
        ctx,
        email=body.email,
        full_name=body.full_name,
        phone=body.phone,
        user_type="staff",
        password=body.password,
    )
    try:
        await ctx.db.execute(
            insert(FacultyProfile).values(
                id=faculty_id,
                tenant_id=ctx.tenant_id,
                user_id=account.user_id,
                employee_no=body.employee_no,
                department_id=body.department_id,
                designation=body.designation,
                qualifications=body.qualifications,
            )
        )
        await audit(
            ctx, "people.faculty.created", "faculty", faculty_id, {"employee_no": body.employee_no}
        )
        out = _to_out(FacultyOut, await _faculty(ctx, faculty_id))
        await guard.save(ctx, 201, ok(out))
        await ctx.db.commit()
    except IntegrityError as exc:
        await ctx.db.rollback()
        raise integrity_to_conflict(
            exc,
            {
                "uq_faculty_profiles_tenant_employee_no": "A faculty member with this employee number already exists"
            },
        ) from exc
    out.email_sent = await email_new_account(
        ctx, account, email=body.email, full_name=body.full_name
    )
    out.temporary_password = None if out.email_sent else account.temporary_password
    return ok(out)


@router.get("/faculty/{faculty_id}", response_model=Envelope[FacultyOut], summary="Faculty detail")
async def get_faculty(
    faculty_id: uuid.UUID, ctx: AuthContext = Depends(require_permission(P.PEOPLE_FACULTY_READ))
) -> dict[str, Any]:
    await ctx.authz.authorize(P.PEOPLE_FACULTY_READ, ResourceRef("faculty", faculty_id))
    return ok(_to_out(FacultyOut, await _faculty(ctx, faculty_id)))


@router.patch(
    "/faculty/{faculty_id}", response_model=Envelope[FacultyOut], summary="Update a faculty member"
)
async def update_faculty(
    faculty_id: uuid.UUID,
    body: FacultyUpdate,
    ctx: AuthContext = Depends(require_permission(P.PEOPLE_FACULTY_MANAGE)),
) -> dict[str, Any]:
    await ctx.authz.authorize(P.PEOPLE_FACULTY_MANAGE, ResourceRef("faculty", faculty_id))
    profile = await ctx.db.get(FacultyProfile, faculty_id)
    if profile is None:
        raise NotFoundError("Faculty member not found")
    changes = body.model_dump(exclude_unset=True)
    user_fields = {k: changes.pop(k) for k in ("full_name", "phone") if k in changes}
    if user_fields:
        await ctx.db.execute(update(User).where(User.id == profile.user_id).values(**user_fields))
    for k, v in changes.items():
        setattr(profile, k, v)
    await ctx.db.flush()
    await audit(
        ctx, "people.faculty.updated", "faculty", faculty_id, {"fields": [*user_fields, *changes]}
    )
    await ctx.db.commit()
    return ok(_to_out(FacultyOut, await _faculty(ctx, faculty_id)))


async def _set_faculty_status(
    ctx: AuthContext, faculty_id: uuid.UUID, status: str
) -> dict[str, Any]:
    await ctx.authz.authorize(P.PEOPLE_FACULTY_MANAGE, ResourceRef("faculty", faculty_id))
    profile = await ctx.db.get(FacultyProfile, faculty_id)
    if profile is None:
        raise NotFoundError("Faculty member not found")
    if status == "inactive" and profile.user_id == ctx.user_id:
        raise BusinessRuleError("You cannot deactivate your own account", code="SELF_DEACTIVATION")
    profile.status = status
    await set_membership_status(
        ctx, profile.user_id, "active" if status == "active" else "suspended"
    )
    await audit(
        ctx,
        f"people.faculty.{'activated' if status == 'active' else 'deactivated'}",
        "faculty",
        faculty_id,
    )
    await ctx.db.commit()
    return ok(_to_out(FacultyOut, await _faculty(ctx, faculty_id)))


@router.post(
    "/faculty/{faculty_id}/deactivate",
    response_model=Envelope[FacultyOut],
    summary="Deactivate faculty",
)
async def deactivate_faculty(
    faculty_id: uuid.UUID, ctx: AuthContext = Depends(require_permission(P.PEOPLE_FACULTY_MANAGE))
) -> dict[str, Any]:
    return await _set_faculty_status(ctx, faculty_id, "inactive")


@router.post(
    "/faculty/{faculty_id}/activate",
    response_model=Envelope[FacultyOut],
    summary="Reactivate faculty",
)
async def activate_faculty(
    faculty_id: uuid.UUID, ctx: AuthContext = Depends(require_permission(P.PEOPLE_FACULTY_MANAGE))
) -> dict[str, Any]:
    return await _set_faculty_status(ctx, faculty_id, "active")


async def _faculty_assignments(
    ctx: AuthContext, faculty_id: uuid.UUID
) -> list[FacultyAssignmentOut]:
    rows = (
        await ctx.db.execute(
            select(
                FacultyAssignment,
                Section.name.label("section_name"),
                Batch.name.label("batch_name"),
                Program.name.label("program_name"),
            )
            .join(Section, Section.id == FacultyAssignment.section_id)
            .join(Batch, Batch.id == Section.batch_id)
            .join(Program, Program.id == Batch.program_id)
            .where(FacultyAssignment.faculty_id == faculty_id)
            .order_by(Program.name, Batch.name, Section.name)
        )
    ).all()
    return [_to_out(FacultyAssignmentOut, r) for r in rows]


@router.get(
    "/faculty/{faculty_id}/assignments",
    response_model=Envelope[list[FacultyAssignmentOut]],
    summary="Teaching assignments",
)
async def list_faculty_assignments(
    faculty_id: uuid.UUID, ctx: AuthContext = Depends(require_permission(P.PEOPLE_FACULTY_READ))
) -> dict[str, Any]:
    await ctx.authz.authorize(P.PEOPLE_FACULTY_READ, ResourceRef("faculty", faculty_id))
    return ok(await _faculty_assignments(ctx, faculty_id))


@router.post(
    "/faculty/{faculty_id}/assignments",
    status_code=201,
    response_model=Envelope[list[FacultyAssignmentOut]],
    summary="Assign faculty to a section",
)
async def add_faculty_assignment(
    faculty_id: uuid.UUID,
    body: FacultyAssignmentIn,
    ctx: AuthContext = Depends(require_permission(P.PEOPLE_FACULTY_MANAGE)),
) -> dict[str, Any]:
    # The actor must control BOTH the faculty member and the section being assigned.
    await ctx.authz.authorize(P.PEOPLE_FACULTY_MANAGE, ResourceRef("faculty", faculty_id))
    await ctx.authz.authorize(P.PEOPLE_FACULTY_MANAGE, ResourceRef("section", body.section_id))
    profile = await ctx.db.get(FacultyProfile, faculty_id)
    section = await ctx.db.get(Section, body.section_id)
    if profile is None:
        raise NotFoundError("Faculty member not found")
    if section is None:
        raise ValidationFailedError(
            "Unknown section", details=[{"field": "sectionId", "message": "Not found"}]
        )
    if profile.status != "active" or section.status != "active":
        raise ConflictError("Both the faculty member and the section must be active")
    assignment_id = uuid.uuid4()
    try:
        await ctx.db.execute(
            insert(FacultyAssignment).values(
                id=assignment_id,
                tenant_id=ctx.tenant_id,
                faculty_id=faculty_id,
                section_id=body.section_id,
                subject_label=body.subject_label,
                assignment_role=body.assignment_role,
            )
        )
        await ctx.db.flush()
    except IntegrityError as exc:
        await ctx.db.rollback()
        raise ConflictError(
            "This faculty member is already assigned to the section for this subject",
            code="DUPLICATE",
        ) from exc
    await grant_role(ctx, profile.user_id, "faculty", "section", body.section_id)
    await audit(
        ctx,
        "people.faculty.assigned",
        "faculty",
        faculty_id,
        {"section_id": str(body.section_id), "subject": body.subject_label},
    )
    await ctx.db.commit()
    return ok(await _faculty_assignments(ctx, faculty_id))


@router.delete(
    "/faculty-assignments/{assignment_id}", status_code=204, summary="Remove a teaching assignment"
)
async def remove_faculty_assignment(
    assignment_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.PEOPLE_FACULTY_MANAGE)),
) -> None:
    assignment = await ctx.db.get(FacultyAssignment, assignment_id)
    if assignment is None:
        raise NotFoundError("Assignment not found")
    await ctx.authz.authorize(
        P.PEOPLE_FACULTY_MANAGE, ResourceRef("faculty", assignment.faculty_id)
    )
    await ctx.authz.authorize(
        P.PEOPLE_FACULTY_MANAGE, ResourceRef("section", assignment.section_id)
    )
    profile = await ctx.db.get(FacultyProfile, assignment.faculty_id)
    await ctx.db.execute(delete(FacultyAssignment).where(FacultyAssignment.id == assignment_id))
    remaining = await ctx.db.scalar(
        select(func.count(FacultyAssignment.id)).where(
            FacultyAssignment.faculty_id == assignment.faculty_id,
            FacultyAssignment.section_id == assignment.section_id,
        )
    )
    if profile is not None and not remaining:
        await revoke_role_scope(ctx, profile.user_id, "faculty", "section", assignment.section_id)
    await audit(
        ctx,
        "people.faculty.unassigned",
        "faculty",
        assignment.faculty_id,
        {"section_id": str(assignment.section_id)},
    )
    await ctx.db.commit()


# ============================================================== trainers
class TrainerCreate(StrictRequest):
    email: Email
    full_name: FullName
    phone: Phone | None = None
    employee_no: EmpNo
    specialization: Short | None = None
    trainer_type: Literal["internal", "external"] = "internal"
    password: Annotated[str, StringConstraints(max_length=128)] | None = None


class TrainerUpdate(StrictRequest):
    full_name: FullName | None = None
    phone: Phone | None = None
    specialization: Short | None = None
    trainer_type: Literal["internal", "external"] | None = None


class TrainerOut(CamelModel):
    id: uuid.UUID
    user_id: uuid.UUID
    email: str
    full_name: str
    phone: str | None = None
    employee_no: str
    specialization: str | None = None
    trainer_type: str
    status: str
    membership_status: str | None = None
    assignment_count: int = 0
    created_at: datetime
    temporary_password: str | None = None
    email_sent: bool = False


class TrainerAssignmentIn(StrictRequest):
    batch_id: uuid.UUID | None = None
    section_id: uuid.UUID | None = None
    focus_label: Annotated[str, StringConstraints(max_length=120)] = ""

    @model_validator(mode="after")
    def _one_target(self) -> "TrainerAssignmentIn":
        if (self.section_id is None) == (self.batch_id is None):
            raise ValueError("Provide exactly one of batchId or sectionId")
        return self


class TrainerAssignmentOut(CamelModel):
    id: uuid.UUID
    trainer_id: uuid.UUID
    batch_id: uuid.UUID | None = None
    batch_name: str | None = None
    section_id: uuid.UUID | None = None
    section_name: str | None = None
    program_name: str | None = None
    focus_label: str
    created_at: datetime


def _trainer_select() -> Select[Any]:
    return (
        select(
            TrainerProfile,
            User.email.label("email"),
            User.full_name.label("full_name"),
            User.phone.label("phone"),
            TenantMembership.status.label("membership_status"),
            select(func.count(TrainerAssignment.id))
            .where(TrainerAssignment.trainer_id == TrainerProfile.id)
            .scalar_subquery()
            .label("assignment_count"),
        )
        .join(User, User.id == TrainerProfile.user_id)
        .join(TenantMembership, TenantMembership.user_id == TrainerProfile.user_id)
    )


TRAINER_SORT = {
    "fullName": User.full_name,
    "email": User.email,
    "employeeNo": TrainerProfile.employee_no,
    "trainerType": TrainerProfile.trainer_type,
    "status": TrainerProfile.status,
    "createdAt": TrainerProfile.created_at,
}


async def _trainer(ctx: AuthContext, trainer_id: uuid.UUID) -> Any:
    row = (await ctx.db.execute(_trainer_select().where(TrainerProfile.id == trainer_id))).first()
    if row is None:
        raise NotFoundError("Trainer not found")
    return row


async def _trainer_list_statement(ctx: AuthContext, params: ListParams) -> Select[Any] | None:
    stmt = _trainer_select()
    if params.status:
        stmt = stmt.where(TrainerProfile.status == params.status)
    if params.raw.get("trainerType"):
        stmt = stmt.where(TrainerProfile.trainer_type == params.raw["trainerType"])
    stmt = apply_search(
        stmt,
        params.q,
        [User.full_name, User.email, TrainerProfile.employee_no, TrainerProfile.specialization],
    )
    stmt = apply_sort(stmt, params.sort, TRAINER_SORT, "fullName")
    return stmt


@router.get("/trainers", response_model=Envelope[list[TrainerOut]], summary="List trainers")
async def list_trainers(
    ctx: AuthContext = Depends(require_permission(P.PEOPLE_TRAINER_READ)),
    params: ListParams = Depends(list_params),
) -> dict[str, Any]:
    stmt = await _trainer_list_statement(ctx, params)
    if stmt is None:
        return ok([], {"total": 0, "page": params.page, "pageSize": params.page_size})
    rows, meta = await paginate(ctx.db, stmt, params)
    return ok([_to_out(TrainerOut, r) for r in rows], meta)


# Registered before "/trainers/{id}" so "export" is never read as an id.
@router.get(
    "/trainers/export",
    summary="Export trainers as CSV",
    response_class=Response,
    dependencies=[Depends(write_rate_limit)],
)
async def export_trainers(
    ctx: AuthContext = Depends(require_permission(P.EXPORT_DATA)),
    params: ListParams = Depends(list_params),
) -> Response:
    """Same filters, scope and sort as the list; needs data.export AND trainer read access."""
    await ctx.authz.require(P.PEOPLE_TRAINER_READ)
    return await export_csv(
        ctx,
        await _trainer_list_statement(ctx, params),
        schema=TrainerOut,
        to_out=lambda r: _to_out(TrainerOut, r),
        audit_action="people.trainer.exported",
        entity="trainer",
        filename="trainers.csv",
        params=params,
    )


@router.post(
    "/trainers", status_code=201, response_model=Envelope[TrainerOut], summary="Create a trainer"
)
async def create_trainer(
    request: Request,
    response: Response,
    body: TrainerCreate,
    ctx: AuthContext = Depends(require_permission(P.PEOPLE_TRAINER_MANAGE)),
) -> dict[str, Any]:
    guard = await idem.begin(ctx, request, response, body)
    if guard.replay is not None:
        return guard.replay
    trainer_id = uuid.uuid4()
    account = await create_account(
        ctx,
        email=body.email,
        full_name=body.full_name,
        phone=body.phone,
        user_type="staff",
        password=body.password,
    )
    try:
        await ctx.db.execute(
            insert(TrainerProfile).values(
                id=trainer_id,
                tenant_id=ctx.tenant_id,
                user_id=account.user_id,
                employee_no=body.employee_no,
                specialization=body.specialization,
                trainer_type=body.trainer_type,
            )
        )
        await audit(
            ctx, "people.trainer.created", "trainer", trainer_id, {"employee_no": body.employee_no}
        )
        out = _to_out(TrainerOut, await _trainer(ctx, trainer_id))
        await guard.save(ctx, 201, ok(out))
        await ctx.db.commit()
    except IntegrityError as exc:
        await ctx.db.rollback()
        raise integrity_to_conflict(
            exc,
            {
                "uq_trainer_profiles_tenant_employee_no": "A trainer with this employee number already exists"
            },
        ) from exc
    out.email_sent = await email_new_account(
        ctx, account, email=body.email, full_name=body.full_name
    )
    out.temporary_password = None if out.email_sent else account.temporary_password
    return ok(out)


@router.get("/trainers/{trainer_id}", response_model=Envelope[TrainerOut], summary="Trainer detail")
async def get_trainer(
    trainer_id: uuid.UUID, ctx: AuthContext = Depends(require_permission(P.PEOPLE_TRAINER_READ))
) -> dict[str, Any]:
    return ok(_to_out(TrainerOut, await _trainer(ctx, trainer_id)))


@router.patch(
    "/trainers/{trainer_id}", response_model=Envelope[TrainerOut], summary="Update a trainer"
)
async def update_trainer(
    trainer_id: uuid.UUID,
    body: TrainerUpdate,
    ctx: AuthContext = Depends(require_permission(P.PEOPLE_TRAINER_MANAGE)),
) -> dict[str, Any]:
    profile = await ctx.db.get(TrainerProfile, trainer_id)
    if profile is None:
        raise NotFoundError("Trainer not found")
    changes = body.model_dump(exclude_unset=True)
    user_fields = {k: changes.pop(k) for k in ("full_name", "phone") if k in changes}
    if user_fields:
        await ctx.db.execute(update(User).where(User.id == profile.user_id).values(**user_fields))
    for k, v in changes.items():
        setattr(profile, k, v)
    await ctx.db.flush()
    await audit(
        ctx, "people.trainer.updated", "trainer", trainer_id, {"fields": [*user_fields, *changes]}
    )
    await ctx.db.commit()
    return ok(_to_out(TrainerOut, await _trainer(ctx, trainer_id)))


async def _set_trainer_status(
    ctx: AuthContext, trainer_id: uuid.UUID, status: str
) -> dict[str, Any]:
    profile = await ctx.db.get(TrainerProfile, trainer_id)
    if profile is None:
        raise NotFoundError("Trainer not found")
    if status == "inactive" and profile.user_id == ctx.user_id:
        raise BusinessRuleError("You cannot deactivate your own account", code="SELF_DEACTIVATION")
    profile.status = status
    await set_membership_status(
        ctx, profile.user_id, "active" if status == "active" else "suspended"
    )
    await audit(
        ctx,
        f"people.trainer.{'activated' if status == 'active' else 'deactivated'}",
        "trainer",
        trainer_id,
    )
    await ctx.db.commit()
    return ok(_to_out(TrainerOut, await _trainer(ctx, trainer_id)))


@router.post(
    "/trainers/{trainer_id}/deactivate",
    response_model=Envelope[TrainerOut],
    summary="Deactivate trainer",
)
async def deactivate_trainer(
    trainer_id: uuid.UUID, ctx: AuthContext = Depends(require_permission(P.PEOPLE_TRAINER_MANAGE))
) -> dict[str, Any]:
    return await _set_trainer_status(ctx, trainer_id, "inactive")


@router.post(
    "/trainers/{trainer_id}/activate",
    response_model=Envelope[TrainerOut],
    summary="Reactivate trainer",
)
async def activate_trainer(
    trainer_id: uuid.UUID, ctx: AuthContext = Depends(require_permission(P.PEOPLE_TRAINER_MANAGE))
) -> dict[str, Any]:
    return await _set_trainer_status(ctx, trainer_id, "active")


async def _trainer_assignments(
    ctx: AuthContext, trainer_id: uuid.UUID
) -> list[TrainerAssignmentOut]:
    rows = (
        await ctx.db.execute(
            select(
                TrainerAssignment,
                Batch.name.label("batch_name"),
                Section.name.label("section_name"),
                Program.name.label("program_name"),
            )
            .outerjoin(Section, Section.id == TrainerAssignment.section_id)
            .outerjoin(
                Batch, Batch.id == func.coalesce(TrainerAssignment.batch_id, Section.batch_id)
            )
            .outerjoin(Program, Program.id == Batch.program_id)
            .where(TrainerAssignment.trainer_id == trainer_id)
            .order_by(TrainerAssignment.created_at.desc())
        )
    ).all()
    return [_to_out(TrainerAssignmentOut, r) for r in rows]


@router.get(
    "/trainers/{trainer_id}/assignments",
    response_model=Envelope[list[TrainerAssignmentOut]],
    summary="Training assignments",
)
async def list_trainer_assignments(
    trainer_id: uuid.UUID, ctx: AuthContext = Depends(require_permission(P.PEOPLE_TRAINER_READ))
) -> dict[str, Any]:
    return ok(await _trainer_assignments(ctx, trainer_id))


@router.post(
    "/trainers/{trainer_id}/assignments",
    status_code=201,
    response_model=Envelope[list[TrainerAssignmentOut]],
    summary="Assign a trainer to a batch or section",
)
async def add_trainer_assignment(
    trainer_id: uuid.UUID,
    body: TrainerAssignmentIn,
    ctx: AuthContext = Depends(require_permission(P.PEOPLE_TRAINER_MANAGE)),
) -> dict[str, Any]:
    profile = await ctx.db.get(TrainerProfile, trainer_id)
    if profile is None:
        raise NotFoundError("Trainer not found")
    if profile.status != "active":
        raise ConflictError("The trainer is inactive")
    target: Any = await ctx.db.get(
        Section if body.section_id else Batch, body.section_id or body.batch_id
    )
    if target is None:
        raise ValidationFailedError("Unknown batch or section")
    if target.status != "active":
        raise ConflictError("The selected batch/section is inactive")
    assignment_id = uuid.uuid4()
    try:
        await ctx.db.execute(
            insert(TrainerAssignment).values(
                id=assignment_id,
                tenant_id=ctx.tenant_id,
                trainer_id=trainer_id,
                batch_id=body.batch_id,
                section_id=body.section_id,
                focus_label=body.focus_label,
            )
        )
        await ctx.db.flush()
    except IntegrityError as exc:
        await ctx.db.rollback()
        raise ConflictError(
            "The trainer is already assigned to this batch/section", code="DUPLICATE"
        ) from exc
    await grant_role(
        ctx,
        profile.user_id,
        "trainer",
        "section" if body.section_id else "batch",
        body.section_id or body.batch_id,
    )
    await audit(
        ctx,
        "people.trainer.assigned",
        "trainer",
        trainer_id,
        {
            "batch_id": str(body.batch_id) if body.batch_id else None,
            "section_id": str(body.section_id) if body.section_id else None,
        },
    )
    await ctx.db.commit()
    return ok(await _trainer_assignments(ctx, trainer_id))


@router.delete(
    "/trainer-assignments/{assignment_id}", status_code=204, summary="Remove a training assignment"
)
async def remove_trainer_assignment(
    assignment_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.PEOPLE_TRAINER_MANAGE)),
) -> None:
    assignment = await ctx.db.get(TrainerAssignment, assignment_id)
    if assignment is None:
        raise NotFoundError("Assignment not found")
    profile = await ctx.db.get(TrainerProfile, assignment.trainer_id)
    await ctx.db.execute(delete(TrainerAssignment).where(TrainerAssignment.id == assignment_id))
    if profile is not None:
        await revoke_role_scope(
            ctx,
            profile.user_id,
            "trainer",
            "section" if assignment.section_id else "batch",
            assignment.section_id or assignment.batch_id,
        )
    await audit(ctx, "people.trainer.unassigned", "trainer", assignment.trainer_id)
    await ctx.db.commit()


# ============================================= placement officers & heads
class OfficerAssign(StrictRequest):
    user_id: uuid.UUID


class HeadAssign(StrictRequest):
    user_id: uuid.UUID
    department_id: uuid.UUID


async def _active_staff_member(ctx: AuthContext, user_id: uuid.UUID) -> None:
    membership = await ctx.db.scalar(
        select(TenantMembership).where(TenantMembership.user_id == user_id)
    )
    if membership is None or membership.user_type != "staff":
        raise ValidationFailedError(
            "The user must be a staff member",
            details=[{"field": "userId", "message": "Not a staff user"}],
        )
    if membership.status != "active":
        raise ConflictError("The user account is not active")


@router.get(
    "/placement-officers",
    response_model=Envelope[list[AssignmentOut]],
    summary="List placement officers",
)
async def list_officers(
    ctx: AuthContext = Depends(require_permission(P.PEOPLE_PLACEMENT_OFFICER_READ)),
) -> dict[str, Any]:
    return ok(await describe_assignments(ctx.db, role_key="placement_officer"))


@router.post(
    "/placement-officers",
    status_code=201,
    response_model=Envelope[list[AssignmentOut]],
    summary="Appoint a placement officer",
)
async def appoint_officer(
    body: OfficerAssign,
    ctx: AuthContext = Depends(require_permission(P.PEOPLE_PLACEMENT_OFFICER_MANAGE)),
) -> dict[str, Any]:
    await _active_staff_member(ctx, body.user_id)
    await grant_role(ctx, body.user_id, "placement_officer", "tenant", None)
    await audit(ctx, "people.placement_officer.appointed", "user", body.user_id)
    await ctx.db.commit()
    return ok(await describe_assignments(ctx.db, role_key="placement_officer"))


@router.delete(
    "/placement-officers/{user_id}", status_code=204, summary="Remove a placement officer"
)
async def remove_officer(
    user_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.PEOPLE_PLACEMENT_OFFICER_MANAGE)),
) -> None:
    await revoke_role_scope(ctx, user_id, "placement_officer", "tenant", None)
    await audit(ctx, "people.placement_officer.removed", "user", user_id)
    await ctx.db.commit()


@router.get(
    "/department-heads",
    response_model=Envelope[list[AssignmentOut]],
    summary="List department heads",
)
async def list_heads(
    ctx: AuthContext = Depends(require_permission(P.PEOPLE_DEPARTMENT_HEAD_READ)),
) -> dict[str, Any]:
    return ok(await describe_assignments(ctx.db, role_key="department_head"))


@router.post(
    "/department-heads",
    status_code=201,
    response_model=Envelope[list[AssignmentOut]],
    summary="Appoint a department head",
)
async def appoint_head(
    body: HeadAssign,
    ctx: AuthContext = Depends(require_permission(P.PEOPLE_DEPARTMENT_HEAD_MANAGE)),
) -> dict[str, Any]:
    await _active_staff_member(ctx, body.user_id)
    department = await ctx.db.get(Department, body.department_id)
    if department is None:
        raise ValidationFailedError(
            "Unknown department", details=[{"field": "departmentId", "message": "Not found"}]
        )
    if department.status != "active":
        raise ConflictError("The department is inactive")
    await grant_role(ctx, body.user_id, "department_head", "department", body.department_id)
    await audit(
        ctx,
        "people.department_head.appointed",
        "user",
        body.user_id,
        {"department_id": str(body.department_id)},
    )
    await ctx.db.commit()
    return ok(await describe_assignments(ctx.db, role_key="department_head"))


@router.delete(
    "/department-heads/{assignment_id}", status_code=204, summary="Remove a department head"
)
async def remove_head(
    assignment_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.PEOPLE_DEPARTMENT_HEAD_MANAGE)),
) -> None:
    assignment = await ctx.db.get(UserRole, assignment_id)
    role = await ctx.db.get(Role, assignment.role_id) if assignment else None
    if assignment is None or role is None or role.key != "department_head":
        raise NotFoundError("Department head assignment not found")
    await revoke_role_scope(
        ctx, assignment.user_id, "department_head", assignment.scope_type, assignment.scope_id
    )
    await audit(ctx, "people.department_head.removed", "user", assignment.user_id)
    await ctx.db.commit()
