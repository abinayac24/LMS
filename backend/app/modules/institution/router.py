"""Institution administration API: profile, hierarchy, academic years/semesters, calendar."""

import uuid
from dataclasses import dataclass
from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy import and_, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.authz.context import AuthContext
from app.authz.dependencies import require_permission
from app.authz.permissions import P
from app.authz.types import ResourceRef
from app.core.errors import ConflictError, NotFoundError, ValidationFailedError
from app.core.responses import Envelope, ok
from app.modules.crud.toolkit import audit, diff
from app.modules.institution import academics as ac
from app.modules.institution import cohorts as co
from app.modules.institution import events as ev
from app.modules.institution import schemas as s
from app.modules.institution.crud import (
    ParentSpec,
    Spec,
    build_router,
    fetch_row,
    require_unrestricted,
    row_to_out,
)
from app.modules.institution.impact import Impact, blockers_message, deny, payload
from app.modules.institution.lifecycle import add_lifecycle_routes
from app.modules.institution.models import (
    AcademicYear,
    Batch,
    CalendarEvent,
    Campus,
    Department,
    Institution,
    Program,
    ProgramCampus,
    Qualification,
    Section,
    Semester,
)
from app.modules.institution.scoping import scope_clause
from app.modules.institution.service import ensure_institution
from app.modules.institution.settings import get_setting
from app.modules.institution.settings import router as settings_router
from app.modules.people.models import (
    FacultyProfile,
    StudentEnrollment,
    StudentProfile,
    TrainerProfile,
)
from app.modules.tenants.models import Tenant

router = APIRouter(tags=["institution"])
LIFECYCLE = ("draft", "scheduled", "active", "closed")
BATCH_STATUSES = ("active", "closed")


# ----------------------------------------------------------------- helpers
async def _count(session: AsyncSession, stmt: Any) -> int:
    return int(
        (await session.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    )


async def _campus_dependents(session: AsyncSession, campus_id: uuid.UUID) -> list[Impact]:
    """Impact of deactivating a campus (the guard and the preview use this same list)."""
    in_campus = Department.campus_id == campus_id
    campus = await session.get(Campus, campus_id)
    other_active = await _count(
        session, select(Campus.id).where(Campus.status == "active", Campus.id != campus_id)
    )
    primary_rule = 1 if campus is not None and campus.is_primary and other_active else 0
    departments = await _count(
        session, select(Department.id).where(in_campus, Department.status == "active")
    )
    # Programs *offered at* the campus (program_campuses), wherever their department sits.
    offered = await _count(
        session,
        select(Program.id)
        .join(ProgramCampus, ProgramCampus.program_id == Program.id)
        .where(
            ProgramCampus.campus_id == campus_id,
            ProgramCampus.status == "active",
            Program.status == "active",
        ),
    )
    # Batches run at a campus (``batches.campus_id``); enrollments follow their batch.
    batches = await _count(
        session, select(Batch.id).where(Batch.campus_id == campus_id, Batch.status == "active")
    )
    enrollments = await _count(
        session,
        select(StudentEnrollment.id)
        .join(Batch, Batch.id == StudentEnrollment.batch_id)
        .where(Batch.campus_id == campus_id, StudentEnrollment.status == "active"),
    )
    events = await _count(
        session,
        select(CalendarEvent.id).where(
            CalendarEvent.campus_id == campus_id, CalendarEvent.status == "active"
        ),
    )
    return [
        Impact(
            "primary campus",
            primary_rule,
            note="This is the primary campus. Choose another primary campus first.",
        ),
        Impact("active departments", departments),
        Impact("active programs", offered),
        Impact("active batches", batches),
        Impact("active student enrollments", enrollments),
        Impact("active calendar events for this campus", events, "warning"),
    ]


async def _campus_after_deactivate(_session: AsyncSession, campus: Campus) -> None:
    # Only the primary flag is cleared (a DB check forbids an inactive primary); this can only
    # happen when no other active campus exists. Program availability is never touched.
    campus.is_primary = False


async def _department_dependents(session: AsyncSession, department_id: uuid.UUID) -> list[Impact]:
    programs = await _count(
        session,
        select(Program.id).where(
            Program.department_id == department_id, Program.status == "active"
        ),
    )
    faculty = await _count(
        session,
        select(FacultyProfile.id).where(
            FacultyProfile.department_id == department_id, FacultyProfile.status == "active"
        ),
    )
    children = await _count(
        session,
        select(Department.id).where(
            Department.parent_department_id == department_id, Department.status == "active"
        ),
    )
    events = await _count(
        session,
        select(CalendarEvent.id).where(
            CalendarEvent.department_id == department_id, CalendarEvent.status == "active"
        ),
    )
    return [
        Impact("active programs", programs),
        Impact("active faculty members", faculty),
        Impact("active sub-departments", children),
        Impact("active calendar events for this department", events, "warning"),
    ]


def _semester_count() -> Any:
    return (
        select(func.count(Semester.id))
        .where(Semester.academic_year_id == AcademicYear.id)
        .scalar_subquery()
        .label("semester_count")
    )


def _batch_section_count() -> Any:
    return (
        select(func.count(Section.id))
        .where(Section.batch_id == Batch.id, Section.status == "active")
        .scalar_subquery()
        .label("section_count")
    )


def _batch_student_count() -> Any:
    return (
        select(func.count(StudentEnrollment.id))
        .where(StudentEnrollment.batch_id == Batch.id, StudentEnrollment.status == "active")
        .scalar_subquery()
        .label("student_count")
    )


def _batch_year_filters(stmt: Any, params: Any) -> Any:
    """``admissionYear`` / ``graduationYear`` list filters (integers, not ids)."""
    for param, column in (
        ("admissionYear", Batch.admission_year),
        ("graduationYear", Batch.expected_graduation_year),
    ):
        raw = params.raw.get(param)
        if not raw:
            continue
        try:
            stmt = stmt.where(column == int(raw))
        except ValueError as exc:
            raise ValidationFailedError(
                "Invalid year filter", details=[{"field": param, "message": "Use a 4-digit year"}]
            ) from exc
    return stmt


def _program_campus_count() -> Any:
    return (
        select(func.count())
        .where(ProgramCampus.program_id == Program.id, ProgramCampus.status == "active")
        .scalar_subquery()
        .label("campus_count")
    )


def _program_campus_names() -> Any:
    offered = aliased(Campus)
    return (
        select(func.string_agg(offered.name, ", ").label("names"))
        .select_from(ProgramCampus)
        .join(offered, offered.id == ProgramCampus.campus_id)
        .where(ProgramCampus.program_id == Program.id, ProgramCampus.status == "active")
        .scalar_subquery()
        .label("campus_names")
    )


def _program_campus_filter(stmt: Any, params: Any) -> Any:
    """``campusId`` = programs *offered at* the campus (through program_campuses)."""
    campus_id = params.uuid_filter("campusId")
    if campus_id is None:
        return stmt
    return stmt.where(
        select(ProgramCampus.campus_id)
        .where(
            ProgramCampus.program_id == Program.id,
            ProgramCampus.campus_id == campus_id,
            ProgramCampus.status == "active",
        )
        .exists()
    )


# ------------------------------------------------------------- validations
async def _validate_section(session: AsyncSession, values: dict[str, Any], existing: Any) -> None:
    batch = await session.get(Batch, values["batch_id"])
    if batch is not None and batch.status == "closed":
        raise ConflictError("The batch is closed. Reopen it to change its sections.")
    capacity = values.get("capacity")
    if existing is not None and capacity is not None:
        enrolled = await _count(
            session,
            select(StudentEnrollment.id).where(
                StudentEnrollment.section_id == existing.id, StudentEnrollment.status == "active"
            ),
        )
        if capacity < enrolled:
            raise ValidationFailedError(
                "Capacity is below the number of enrolled students",
                details=[{"field": "capacity", "message": f"{enrolled} students are enrolled"}],
            )


async def _validate_event(session: AsyncSession, values: dict[str, Any], _existing: Any) -> None:
    campus_id, department_id = values.get("campus_id"), values.get("department_id")
    if campus_id and department_id:
        dept = await session.get(Department, department_id)
        if dept is not None and dept.campus_id != campus_id:
            raise ValidationFailedError("The department does not belong to the selected campus")


async def _prepare_campus(ctx: AuthContext, values: dict[str, Any], _existing: Any) -> None:
    """Server-side values for a new campus: institution, default timezone, first = primary."""
    institution = await ensure_institution(ctx.db, ctx.tenant_id)
    values["institution_id"] = institution.id
    if not values.get("timezone"):
        values["timezone"] = institution.timezone
    has_primary = await _count(
        ctx.db, select(Campus.id).where(Campus.is_primary, Campus.status == "active")
    )
    values["is_primary"] = not has_primary


async def _validate_department_parent(
    ctx: AuthContext, values: dict[str, Any], existing: Any
) -> None:
    """Optional hierarchy: same tenant (RLS), same campus, no self-parent, no cycle."""
    parent_id = values.get("parent_department_id")
    if parent_id is None or (existing is not None and existing.parent_department_id == parent_id):
        return
    if not await get_setting(ctx.db, ctx.tenant_id, "academics.nested_departments"):
        raise ValidationFailedError(
            "Sub-departments are turned off in the institution settings",
            details=[{"field": "parentDepartmentId", "message": "Sub-departments are turned off"}],
        )
    field_error = [{"field": "parentDepartmentId", "message": "Choose a different department"}]
    if existing is not None and parent_id == existing.id:
        raise ValidationFailedError("A department cannot be its own parent", details=field_error)
    parent = await ctx.db.get(Department, parent_id)
    if parent is None:
        raise ValidationFailedError(
            "Unknown parent department",
            details=[{"field": "parentDepartmentId", "message": "Department not found"}],
        )
    if parent.status != "active":
        raise ConflictError("The selected parent department is inactive")
    if parent.campus_id != values["campus_id"]:
        raise ValidationFailedError(
            "The parent department must belong to the same campus",
            details=[{"field": "parentDepartmentId", "message": "Different campus"}],
        )
    await ctx.authz.authorize(P.DEPARTMENT_UPDATE, ResourceRef("department", parent_id))
    if existing is not None:  # walk up from the new parent: reaching this department = a cycle
        cursor: Department | None = parent
        for _ in range(100):
            if cursor is None or cursor.parent_department_id is None:
                break
            if cursor.parent_department_id == existing.id:
                raise ValidationFailedError(
                    "That parent would create a loop in the department hierarchy",
                    details=field_error,
                )
            cursor = await ctx.db.get(Department, cursor.parent_department_id)


# ------------------------------------------------------------------- specs
_PARENT_DEPT = aliased(Department)


def _program_count() -> Any:
    return (
        select(func.count(Program.id))
        .where(Program.department_id == Department.id, Program.status == "active")
        .scalar_subquery()
        .label("program_count")
    )


def _department_count() -> Any:
    return (
        select(func.count(Department.id))
        .where(Department.campus_id == Campus.id, Department.status == "active")
        .scalar_subquery()
        .label("department_count")
    )


SPECS: list[Spec] = [
    Spec(
        name="campus",
        plural="campuses",
        model=Campus,
        kind="campus",
        read_perm=P.INSTITUTION_STRUCTURE_READ,
        manage_perm=P.INSTITUTION_STRUCTURE_MANAGE,
        create_schema=s.CampusCreate,
        update_schema=s.CampusUpdate,
        out_schema=s.CampusOut,
        base_select=lambda: select(Campus, _department_count()),
        sortable={
            "name": Campus.name,
            "code": Campus.code,
            "city": Campus.city,
            "countryCode": Campus.country_code,
            "isPrimary": Campus.is_primary,
            "status": Campus.status,
            "createdAt": Campus.created_at,
            "updatedAt": Campus.updated_at,
        },
        search=[Campus.name, Campus.code, Campus.city],
        filters={
            "city": Campus.city,
            "isPrimary": Campus.is_primary,
            "countryCode": Campus.country_code,
            "campusType": Campus.campus_type,
        },
        messages={
            "uq_campuses_tenant_code": "A campus with this code already exists",
            "uq_campuses_one_primary": "Another campus is already the primary campus",
            "tenant_campus_limit": (
                "This institution has reached the number of campuses its plan allows. "
                "Ask the platform administrator to raise the limit."
            ),
        },
        perms={
            "read": P.CAMPUS_VIEW,
            "create": P.CAMPUS_CREATE,
            "update": P.CAMPUS_UPDATE,
            "activate": P.CAMPUS_ACTIVATE,
            "deactivate": P.CAMPUS_DEACTIVATE,
        },
        prepare_create=_prepare_campus,
        dependents=_campus_dependents,
        after_deactivate=_campus_after_deactivate,
        default_sort="name",
    ),
    Spec(
        name="department",
        plural="departments",
        model=Department,
        kind="department",
        read_perm=P.INSTITUTION_STRUCTURE_READ,
        manage_perm=P.INSTITUTION_STRUCTURE_MANAGE,
        create_schema=s.DepartmentCreate,
        update_schema=s.DepartmentUpdate,
        out_schema=s.DepartmentOut,
        base_select=lambda: (
            select(
                Department,
                Campus.name.label("campus_name"),
                _PARENT_DEPT.name.label("parent_department_name"),
                _program_count(),
            )
            .join(Campus, Campus.id == Department.campus_id)
            .outerjoin(
                _PARENT_DEPT,
                and_(
                    _PARENT_DEPT.tenant_id == Department.tenant_id,
                    _PARENT_DEPT.id == Department.parent_department_id,
                ),
            )
        ),
        sortable={
            "name": Department.name,
            "code": Department.code,
            "campusName": Campus.name,
            "status": Department.status,
            "createdAt": Department.created_at,
            "updatedAt": Department.updated_at,
        },
        search=[Department.name, Department.code, Campus.name],
        filters={
            "campusId": Department.campus_id,
            "parentDepartmentId": Department.parent_department_id,
        },
        messages={"uq_departments_tenant_code": "A department with this code already exists"},
        parent=ParentSpec("campus_id", Campus, "campus", "campus"),
        perms={
            "read": P.DEPARTMENT_VIEW,
            "create": P.DEPARTMENT_CREATE,
            "update": P.DEPARTMENT_UPDATE,
            "activate": P.DEPARTMENT_ACTIVATE,
            "deactivate": P.DEPARTMENT_DEACTIVATE,
        },
        validate_ctx=_validate_department_parent,
        dependents=_department_dependents,
    ),
    Spec(
        name="qualification",
        plural="qualifications",
        model=Qualification,
        kind=None,
        read_perm=P.QUALIFICATION_VIEW,
        manage_perm=P.QUALIFICATION_MANAGE,
        create_schema=s.QualificationCreate,
        update_schema=s.QualificationUpdate,
        out_schema=s.QualificationOut,
        base_select=lambda: select(Qualification),
        sortable={
            "name": Qualification.name,
            "code": Qualification.code,
            "level": Qualification.level,
            "status": Qualification.status,
        },
        search=[Qualification.name, Qualification.code],
        filters={"level": Qualification.level},
        messages={
            "uq_qualifications_tenant_code": "A qualification with this code already exists",
            "uq_qualifications_tenant_name": "A qualification with this name already exists",
        },
        validate=ac.validate_qualification,
        dependents=ac.qualification_dependents,
        default_sort="name",
    ),
    Spec(
        name="program",
        plural="programs",
        model=Program,
        kind="program",
        read_perm=P.PROGRAM_VIEW,
        manage_perm=P.INSTITUTION_STRUCTURE_MANAGE,
        create_schema=s.ProgramCreate,
        update_schema=s.ProgramUpdate,
        out_schema=s.ProgramOut,
        base_select=lambda: (
            select(
                Program,
                Department.name.label("department_name"),
                Department.campus_id.label("campus_id"),
                Campus.name.label("campus_name"),
                Qualification.name.label("qualification_name"),
                _program_campus_count(),
                _program_campus_names(),
            )
            .join(Department, Department.id == Program.department_id)
            .join(Campus, Campus.id == Department.campus_id)
            .join(Qualification, Qualification.id == Program.qualification_id)
        ),
        sortable={
            "name": Program.name,
            "code": Program.code,
            "departmentName": Department.name,
            "qualificationName": Qualification.name,
            "degreeLevel": Program.degree_level,
            "deliveryMode": Program.delivery_mode,
            "status": Program.status,
            "createdAt": Program.created_at,
            "updatedAt": Program.updated_at,
        },
        search=[Program.name, Program.code, Department.name, Qualification.name],
        filters={
            "departmentId": Program.department_id,
            "degreeLevel": Program.degree_level,
            "qualificationId": Program.qualification_id,
            "deliveryMode": Program.delivery_mode,
        },
        extra_filter=lambda stmt, p: _program_campus_filter(stmt, p),
        messages={"uq_programs_tenant_code": "A program with this code already exists"},
        parent=ParentSpec("department_id", Department, "department", "department"),
        perms={
            "create": P.PROGRAM_CREATE,
            "update": P.PROGRAM_UPDATE,
            "activate": P.PROGRAM_ACTIVATE,
            "deactivate": P.PROGRAM_DEACTIVATE,
        },
        before_delete=ac.delete_program_availability,
        transient=("campus_ids",),
        prepare_create=ac.prepare_program,
        after_create=ac.create_program_campuses,
        validate_ctx=ac.validate_program_update,
        dependents=ac.program_dependents,
    ),
    Spec(
        name="academic_year",
        plural="academic-years",
        model=AcademicYear,
        kind=None,
        read_perm=P.ACADEMIC_YEAR_VIEW,
        manage_perm=P.INSTITUTION_STRUCTURE_MANAGE,
        create_schema=s.AcademicYearCreate,
        update_schema=s.AcademicYearUpdate,
        out_schema=s.AcademicYearOut,
        base_select=lambda: select(AcademicYear, _semester_count()),
        sortable={
            "label": AcademicYear.label,
            "code": AcademicYear.code,
            "startDate": AcademicYear.start_date,
            "endDate": AcademicYear.end_date,
            "status": AcademicYear.status,
        },
        search=[AcademicYear.label, AcademicYear.code],
        messages={
            "uq_academic_years_tenant_label": "An academic year with this name already exists",
            "uq_academic_years_tenant_code": "An academic year with this code already exists",
            "uq_academic_years_one_current_per_calendar": "Another academic year is already current",
        },
        perms={
            "create": P.ACADEMIC_YEAR_CREATE,
            "update": P.ACADEMIC_YEAR_UPDATE,
            "activate": P.ACADEMIC_YEAR_ACTIVATE,
            "deactivate": P.ACADEMIC_YEAR_CLOSE,
        },
        statuses=LIFECYCLE,
        lifecycle=True,
        prepare_create=ac.prepare_year,
        validate=ac.validate_year,
        dependents=ac.year_dependents,
        default_sort="-startDate",
    ),
    Spec(
        name="semester",
        plural="semesters",
        model=Semester,
        kind=None,
        read_perm=P.SEMESTER_VIEW,
        manage_perm=P.INSTITUTION_STRUCTURE_MANAGE,
        create_schema=s.SemesterCreate,
        update_schema=s.SemesterUpdate,
        out_schema=s.SemesterOut,
        base_select=lambda: select(Semester, AcademicYear.label.label("academic_year_label")).join(
            AcademicYear, AcademicYear.id == Semester.academic_year_id
        ),
        sortable={
            "number": Semester.number,
            "code": Semester.code,
            "name": Semester.name,
            "startDate": Semester.start_date,
            "academicYearLabel": AcademicYear.label,
            "status": Semester.status,
        },
        search=[Semester.name, Semester.code, AcademicYear.label],
        filters={"academicYearId": Semester.academic_year_id},
        messages={
            "uq_semesters_tenant_year_number": "This sequence number already exists in the academic year",
            "uq_semesters_tenant_year_code": "This semester code already exists in the academic year",
        },
        parent=ParentSpec(
            "academic_year_id", AcademicYear, None, "academic year", ac.OPEN_YEAR_STATUSES
        ),
        perms={
            "create": P.SEMESTER_CREATE,
            "update": P.SEMESTER_UPDATE,
            "activate": P.SEMESTER_UPDATE,
            "deactivate": P.SEMESTER_CLOSE,
        },
        statuses=LIFECYCLE,
        lifecycle=True,
        transient=("confirm_impact",),
        prepare_create=ac.prepare_semester,
        validate=ac.validate_semester,
        dependents=ac.semester_dependents,
        default_sort="startDate",
    ),
    Spec(
        name="batch",
        plural="batches",
        model=Batch,
        kind="batch",
        read_perm=P.BATCH_VIEW,
        manage_perm=P.INSTITUTION_STRUCTURE_MANAGE,
        create_schema=s.BatchCreate,
        update_schema=s.BatchUpdate,
        out_schema=s.BatchOut,
        base_select=lambda: (
            select(
                Batch,
                Program.name.label("program_name"),
                Program.code.label("program_code"),
                Program.department_id.label("department_id"),
                Department.name.label("department_name"),
                Campus.name.label("campus_name"),
                AcademicYear.label.label("academic_year_label"),
                _batch_section_count(),
                _batch_student_count(),
            )
            .join(Program, Program.id == Batch.program_id)
            .join(Department, Department.id == Program.department_id)
            .join(Campus, Campus.id == Batch.campus_id)
            .outerjoin(AcademicYear, AcademicYear.id == Batch.academic_year_id)
        ),
        sortable={
            "name": Batch.name,
            "batchCode": Batch.batch_code,
            "programName": Program.name,
            "campusName": Campus.name,
            "academicYearLabel": AcademicYear.label,
            "admissionYear": Batch.admission_year,
            "expectedGraduationYear": Batch.expected_graduation_year,
            "startDate": Batch.start_date,
            "status": Batch.status,
            "createdAt": Batch.created_at,
            "updatedAt": Batch.updated_at,
        },
        search=[Batch.name, Batch.batch_code, Program.name, Program.code],
        filters={
            "programId": Batch.program_id,
            "campusId": Batch.campus_id,
            "departmentId": Program.department_id,
            "academicYearId": Batch.academic_year_id,
        },
        extra_filter=lambda stmt, p: _batch_year_filters(stmt, p),
        messages={
            "uq_batches_tenant_program_name": "This program already has a batch with this name",
            "uq_batches_tenant_code": "A batch with this code already exists",
        },
        parent=ParentSpec("program_id", Program, "program", "program"),
        extra_parents=[
            ParentSpec(
                "academic_year_id", AcademicYear, None, "academic year", ac.OPEN_YEAR_STATUSES
            )
        ],
        perms={"create": P.BATCH_CREATE, "update": P.BATCH_UPDATE, "deactivate": P.BATCH_CLOSE},
        statuses=BATCH_STATUSES,
        lifecycle=True,
        prepare_create=co.prepare_batch,
        validate=co.validate_batch,
        dependents=co.batch_dependents,
    ),
    Spec(
        name="section",
        plural="sections",
        model=Section,
        kind="section",
        read_perm=P.SECTION_VIEW,
        manage_perm=P.INSTITUTION_STRUCTURE_MANAGE,
        create_schema=s.SectionCreate,
        update_schema=s.SectionUpdate,
        out_schema=s.SectionOut,
        base_select=lambda: (
            select(
                Section,
                Batch.name.label("batch_name"),
                Batch.batch_code.label("batch_code"),
                Batch.program_id.label("program_id"),
                Batch.campus_id.label("campus_id"),
                Campus.name.label("campus_name"),
                Program.name.label("program_name"),
                select(func.count(StudentEnrollment.id))
                .where(
                    StudentEnrollment.section_id == Section.id, StudentEnrollment.status == "active"
                )
                .scalar_subquery()
                .label("student_count"),
            )
            .join(Batch, Batch.id == Section.batch_id)
            .join(Program, Program.id == Batch.program_id)
            .join(Campus, Campus.id == Batch.campus_id)
        ),
        sortable={
            "name": Section.name,
            "code": Section.code,
            "batchName": Batch.name,
            "programName": Program.name,
            "campusName": Campus.name,
            "capacity": Section.capacity,
            "status": Section.status,
        },
        search=[Section.name, Section.code, Batch.name, Batch.batch_code, Program.name],
        filters={
            "batchId": Section.batch_id,
            "programId": Batch.program_id,
            "campusId": Batch.campus_id,
        },
        messages={
            "uq_sections_tenant_batch_name": "This batch already has a section with this name",
            "uq_sections_tenant_batch_code": "This batch already has a section with this code",
        },
        parent=ParentSpec("batch_id", Batch, "batch", "batch"),
        perms={
            "create": P.SECTION_CREATE,
            "update": P.SECTION_UPDATE,
            "activate": P.SECTION_ACTIVATE,
            "deactivate": P.SECTION_DEACTIVATE,
        },
        prepare_create=co.prepare_section,
        validate=_validate_section,
        dependents=co.section_dependents,
    ),
    Spec(
        name="calendar_event",
        plural="calendar-events",
        model=CalendarEvent,
        kind=None,
        read_perm=P.INSTITUTION_CALENDAR_READ,
        manage_perm=P.INSTITUTION_CALENDAR_MANAGE,
        create_schema=s.CalendarEventCreate,
        update_schema=s.CalendarEventUpdate,
        out_schema=s.CalendarEventOut,
        base_select=lambda: (
            select(
                CalendarEvent,
                Campus.name.label("campus_name"),
                Department.name.label("department_name"),
            )
            .outerjoin(Campus, Campus.id == CalendarEvent.campus_id)
            .outerjoin(Department, Department.id == CalendarEvent.department_id)
        ),
        sortable={
            "title": CalendarEvent.title,
            "startDate": CalendarEvent.start_date,
            "endDate": CalendarEvent.end_date,
            "eventType": CalendarEvent.event_type,
            "visibility": CalendarEvent.visibility,
        },
        search=[CalendarEvent.title, CalendarEvent.description],
        filters={
            "eventType": CalendarEvent.event_type,
            "visibility": CalendarEvent.visibility,
            "campusId": CalendarEvent.campus_id,
            "departmentId": CalendarEvent.department_id,
        },
        extra_parents=[
            ParentSpec("campus_id", Campus, None, "campus"),
            ParentSpec("department_id", Department, None, "department"),
        ],
        read_filter=ev.audience_filter,
        prepare_create=ev.prepare_event,
        validate_ctx=ev.validate_event_times,
        validate=_validate_event,
        default_sort="startDate",
        extra_filter=lambda stmt, p: _date_window(stmt, p),
    ),
]


def _date_window(stmt: Any, params: Any) -> Any:
    from datetime import date

    def parse(name: str) -> date | None:
        raw = params.raw.get(name)
        if not raw:
            return None
        try:
            return date.fromisoformat(raw)
        except ValueError as exc:
            raise ValidationFailedError(
                "Invalid date filter", details=[{"field": name, "message": "Use YYYY-MM-DD"}]
            ) from exc

    start, end = parse("from"), parse("to")
    if start:
        stmt = stmt.where(CalendarEvent.end_date >= start)
    if end:
        stmt = stmt.where(CalendarEvent.start_date <= end)
    return stmt


for _spec in SPECS:
    router.include_router(build_router(_spec))
router.include_router(settings_router)


# ------------------------------------------- academic years / semesters / programs
_year_spec = next(sp for sp in SPECS if sp.name == "academic_year")
_semester_spec = next(sp for sp in SPECS if sp.name == "semester")
_program_spec = next(sp for sp in SPECS if sp.name == "program")

add_lifecycle_routes(
    router,
    _year_spec,
    {
        "draft": P.ACADEMIC_YEAR_UPDATE,
        "schedule": P.ACADEMIC_YEAR_UPDATE,
        "activate": P.ACADEMIC_YEAR_ACTIVATE,
        "close": P.ACADEMIC_YEAR_CLOSE,
        "reopen": P.ACADEMIC_YEAR_ACTIVATE,
    },
    ac.before_year_transition,
)
add_lifecycle_routes(
    router,
    _semester_spec,
    {
        "draft": P.SEMESTER_UPDATE,
        "schedule": P.SEMESTER_UPDATE,
        "activate": P.SEMESTER_UPDATE,
        "close": P.SEMESTER_CLOSE,
        "reopen": P.SEMESTER_CLOSE,
    },
    ac.before_semester_transition,
)
# Batches are only closed or reopened (active <-> closed); scope-authorized, not tenant-wide.
add_lifecycle_routes(
    router,
    next(sp for sp in SPECS if sp.name == "batch"),
    {"close": P.BATCH_CLOSE, "reopen": P.BATCH_CLOSE},
    co.before_batch_transition,
    actions=("close", "reopen"),
)


@router.post(
    "/academic-years/{year_id}/set-current",
    response_model=Envelope[s.AcademicYearOut],
    tags=["academic-years"],
    summary="Make this the current academic year",
)
async def set_current_year(
    year_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.ACADEMIC_YEAR_ACTIVATE)),
) -> dict[str, Any]:
    await require_unrestricted(ctx, P.ACADEMIC_YEAR_ACTIVATE)
    year = await ctx.db.get(AcademicYear, year_id)
    if year is None:
        raise NotFoundError("Academic year not found")
    if year.status != "active":
        raise ConflictError("Only an active academic year can be the current year")
    if not year.is_current:
        await ac.lock_calendar(ctx.db, year.calendar_key)
        # Release the flag first: a partial unique index allows one current year per calendar.
        await ctx.db.execute(
            update(AcademicYear)
            .where(AcademicYear.is_current, AcademicYear.calendar_key == year.calendar_key)
            .values(is_current=False)
        )
        await ctx.db.refresh(year)
        year.is_current = True
        year.updated_by = ctx.user_id
        year.version = year.version + 1
        await ctx.db.flush()
        await audit(ctx, "institution.academic_year.set_current", "academic_year", year_id)
        await ctx.db.commit()
    return ok(row_to_out(_year_spec, await fetch_row(ctx, _year_spec, year_id)))


async def _program_campus_rows(ctx: AuthContext, program_id: uuid.UUID) -> list[s.ProgramCampusOut]:
    program = await ctx.db.get(Program, program_id)
    assert program is not None
    rows = (
        await ctx.db.execute(
            select(ProgramCampus.status, Campus.id, Campus.code, Campus.name)
            .join(Campus, Campus.id == ProgramCampus.campus_id)
            .where(ProgramCampus.program_id == program_id)
            .order_by(Campus.name)
        )
    ).all()
    return [
        s.ProgramCampusOut(
            campus_id=cid,
            campus_code=code,
            campus_name=name,
            is_default=cid == program.default_campus_id,
            status=status,
        )
        for status, cid, code, name in rows
    ]


@router.get(
    "/programs/{program_id}/campuses",
    response_model=Envelope[list[s.ProgramCampusOut]],
    tags=["programs"],
    summary="Campuses where the program is offered",
)
async def get_program_campuses(
    program_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.PROGRAM_VIEW)),
) -> dict[str, Any]:
    await ctx.authz.authorize(P.PROGRAM_VIEW, ResourceRef("program", program_id))
    program = await ctx.db.get(Program, program_id)
    if program is None:
        raise NotFoundError("Program not found")
    return ok(await _program_campus_rows(ctx, program_id))


@dataclass
class _CampusPlan:
    program: Program
    existing: dict[uuid.UUID, ProgramCampus]
    added: list[uuid.UUID]
    removed: list[uuid.UUID]
    new_default: uuid.UUID | None
    impacts: list[Impact]


async def _program_campus_removal_impact(
    session: AsyncSession,
    program: Program,
    removed: list[uuid.UUID],
    default_choice_missing: bool,
) -> list[Impact]:
    """Impact of taking campuses away from a program (preview and guard share this list).

    A campus cannot be taken away while the program still has an active batch running there, nor
    while students are enrolled in such a batch (batches carry ``campus_id``).
    """
    if not removed:
        return []
    batches = await ac.count(
        session,
        select(Batch.id).where(
            Batch.program_id == program.id, Batch.campus_id.in_(removed), Batch.status == "active"
        ),
    )
    enrollments = await ac.count(
        session,
        select(StudentEnrollment.id)
        .join(Batch, Batch.id == StudentEnrollment.batch_id)
        .where(
            Batch.program_id == program.id,
            Batch.campus_id.in_(removed),
            StudentEnrollment.status == "active",
        ),
    )
    return [
        Impact("active batches of this program at the removed campuses", batches),
        Impact("active student enrollments in those batches", enrollments),
        Impact(
            "default campus",
            1 if default_choice_missing else 0,
            note="The default campus is being removed. Choose a new default campus first.",
        ),
    ]


async def _plan_program_campuses(
    ctx: AuthContext, program_id: uuid.UUID, body: s.ProgramCampusesUpdate
) -> _CampusPlan:
    """Validate a campus-availability change and work out its impact. Changes nothing."""
    await ctx.authz.authorize(P.PROGRAM_UPDATE, ResourceRef("program", program_id))
    program = await ctx.db.get(Program, program_id, with_for_update=True)  # serialise changes
    if program is None:
        raise NotFoundError("Program not found")
    wanted = list(dict.fromkeys(body.campus_ids))
    department = await ctx.db.get(Department, program.department_id)
    home_campus = department.campus_id if department is not None else None
    default = body.default_campus_id
    if default is not None and default not in wanted:
        raise ValidationFailedError(
            "The default campus must be one of the selected campuses",
            details=[{"field": "defaultCampusId", "message": "Select it as a campus too"}],
        )
    existing = {
        pc.campus_id: pc
        for pc in (
            await ctx.db.execute(
                select(ProgramCampus).where(ProgramCampus.program_id == program_id)
            )
        ).scalars()
    }
    active_now = {cid for cid, pc in existing.items() if pc.status == "active"}
    added = [c for c in wanted if c not in active_now]
    removed = sorted(active_now - set(wanted), key=str)
    for campus_id in [*added, *removed]:  # every campus whose availability changes is in scope
        # share-lock: a campus cannot be deactivated while this change is in flight
        campus = await ctx.db.get(Campus, campus_id, with_for_update={"read": True})
        if campus is None:
            raise ValidationFailedError(
                "Unknown campus", details=[{"field": "campusIds", "message": "Campus not found"}]
            )
        if campus_id in added and campus.status != "active":
            raise ConflictError(f"Campus {campus.name} is inactive")
        if campus_id != home_campus:  # the department's own campus is covered by the program
            await ctx.authz.authorize(P.PROGRAM_UPDATE, ResourceRef("campus", campus_id))
    # The default is never changed implicitly: dropping it requires choosing a replacement.
    keeps_default = program.default_campus_id in wanted
    new_default = (
        default if default is not None else (program.default_campus_id if keeps_default else None)
    )
    default_missing = (
        program.default_campus_id is not None and not keeps_default and default is None
    )
    impacts = await _program_campus_removal_impact(ctx.db, program, removed, default_missing)
    return _CampusPlan(program, existing, added, removed, new_default, impacts)


@router.post(
    "/programs/{program_id}/campuses/preview",
    tags=["programs"],
    summary="Impact of a campus-availability change (same body as PUT, changes nothing)",
)
async def preview_program_campuses(
    program_id: uuid.UUID,
    body: s.ProgramCampusesUpdate,
    ctx: AuthContext = Depends(require_permission(P.PROGRAM_UPDATE)),
) -> dict[str, Any]:
    plan = await _plan_program_campuses(ctx, program_id, body)
    return ok(
        {
            **payload(plan.impacts),
            "added": [str(c) for c in plan.added],
            "removed": [str(c) for c in plan.removed],
        }
    )


@router.put(
    "/programs/{program_id}/campuses",
    response_model=Envelope[list[s.ProgramCampusOut]],
    tags=["programs"],
    summary="Set the campuses where the program is offered",
)
async def set_program_campuses(
    program_id: uuid.UUID,
    body: s.ProgramCampusesUpdate,
    ctx: AuthContext = Depends(require_permission(P.PROGRAM_UPDATE)),
) -> dict[str, Any]:
    plan = await _plan_program_campuses(ctx, program_id, body)
    reason = blockers_message(
        plan.impacts, "program's campus availability", "Resolve them before removing a campus."
    )
    if reason:
        await deny(
            ctx,
            action="campuses_update",
            entity_type="program",
            entity_id=program_id,
            reason=reason,
            code="HAS_ACTIVE_DEPENDENTS",
            impacts=plan.impacts,
        )
        raise ConflictError(reason, code="HAS_ACTIVE_DEPENDENTS")
    program, existing, new_default = plan.program, plan.existing, plan.new_default
    for campus_id in plan.added:
        if campus_id in existing:
            existing[campus_id].status = "active"
        else:
            ctx.db.add(
                ProgramCampus(
                    tenant_id=ctx.tenant_id,
                    program_id=program_id,
                    campus_id=campus_id,
                    status="active",
                    created_by=ctx.user_id,
                )
            )
    for campus_id in plan.removed:
        existing[campus_id].status = "inactive"
    if new_default is None and not plan.removed and not plan.added:
        new_default = program.default_campus_id
    changed = bool(plan.added or plan.removed) or new_default != program.default_campus_id
    if changed:
        program.default_campus_id = new_default
        program.updated_by = ctx.user_id
        program.version = program.version + 1
        await ctx.db.flush()
        touched = {*plan.added, *plan.removed, *([new_default] if new_default else [])}
        names = {
            str(row.id): row.name
            for row in (
                await ctx.db.execute(select(Campus.id, Campus.name).where(Campus.id.in_(touched)))
            )
        }
        await audit(
            ctx,
            "institution.program.campuses_updated",
            "program",
            program_id,
            {
                "added": [names.get(str(c), str(c)) for c in plan.added],
                "removed": [names.get(str(c), str(c)) for c in plan.removed],
                "defaultCampus": names.get(str(new_default)) if new_default else None,
                "defaultCampusId": str(new_default) if new_default else None,
                "addedIds": [str(c) for c in plan.added],
                "removedIds": [str(c) for c in plan.removed],
            },
        )
        await ctx.db.commit()
    return ok(await _program_campus_rows(ctx, program_id))


# ------------------------------------------------------------ campus extras
_campus_spec = next(sp for sp in SPECS if sp.name == "campus")


@router.post(
    "/campuses/{campus_id}/set-primary",
    response_model=Envelope[s.CampusOut],
    tags=["campuses"],
    summary="Make this the primary campus",
)
async def set_primary_campus(
    campus_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.CAMPUS_SET_PRIMARY)),
) -> dict[str, Any]:
    # Choosing the primary campus is an institution-wide decision, never campus-scoped.
    await require_unrestricted(ctx, P.CAMPUS_SET_PRIMARY)
    campus = await ctx.db.get(Campus, campus_id)
    if campus is None:
        raise NotFoundError("Campus not found")
    if campus.status != "active":
        raise ConflictError("An inactive campus cannot be the primary campus")
    if not campus.is_primary:
        previous = await ctx.db.scalar(select(Campus.id).where(Campus.is_primary))
        # Release the flag first: a partial unique index allows one active primary campus.
        await ctx.db.execute(
            update(Campus)
            .where(Campus.is_primary)
            .values(is_primary=False, updated_by=ctx.user_id, version=Campus.version + 1)
        )
        await ctx.db.refresh(campus)
        campus.is_primary = True
        campus.updated_by = ctx.user_id
        campus.version = campus.version + 1
        await ctx.db.flush()
        await audit(
            ctx,
            "institution.campus.primary_changed",
            "campus",
            campus_id,
            {"from": str(previous) if previous else None, "to": str(campus_id)},
        )
        if previous is not None:
            # The previous primary was changed too, so its own history must show it.
            await audit(
                ctx,
                "institution.campus.primary_released",
                "campus",
                previous,
                {"from": str(previous), "to": str(campus_id)},
            )
        await ctx.db.commit()
    return ok(row_to_out(_campus_spec, await fetch_row(ctx, _campus_spec, campus_id)))


# ------------------------------------------------------------------ profile
_BRANDING_KEYS = {"primary_color": "primaryColor", "logo_url": "logoUrl"}
# API field -> institutions column (identical names are not listed)
_PROFILE_COLUMNS = {
    "name": "display_name",
    "email": "primary_email",
    "phone": "primary_phone",
    "website": "website_url",
}
_PROFILE_PLAIN = (
    "institution_code",
    "legal_name",
    "institution_type",
    "timezone",
    "locale",
    "description",
    "address_line_1",
    "address_line_2",
    "city",
    "state_region",
    "postal_code",
    "country_code",
)


def _profile_out(institution: Institution, tenant: Tenant) -> s.InstitutionProfileOut:
    branding = tenant.branding or {}
    accreditations = [
        s.AccreditationOut(
            body=a.get("body", ""),
            identifier=a.get("identifier"),
            valid_until=a.get("valid_until"),
        )
        for a in institution.accreditations or []
    ]
    return s.InstitutionProfileOut(
        slug=tenant.slug,
        institution_code=institution.institution_code,
        name=institution.display_name,
        legal_name=institution.legal_name,
        institution_type=institution.institution_type,
        status=institution.status,
        timezone=institution.timezone,
        locale=institution.locale,
        description=institution.description,
        website=institution.website_url,
        email=institution.primary_email,
        phone=institution.primary_phone,
        address_line_1=institution.address_line_1,
        address_line_2=institution.address_line_2,
        city=institution.city,
        state_region=institution.state_region,
        postal_code=institution.postal_code,
        country_code=institution.country_code,
        accreditations=accreditations,
        primary_color=branding.get("primaryColor"),
        logo_url=branding.get("logoUrl"),
        version=institution.version,
        updated_at=institution.updated_at,
    )


async def _load_profile(ctx: AuthContext) -> tuple[Institution, Tenant]:
    tenant = await ctx.db.get(Tenant, ctx.tenant_id)
    if tenant is None:
        raise NotFoundError("Institution not found")
    return await ensure_institution(ctx.db, ctx.tenant_id), tenant


@router.get(
    "/institution/profile",
    response_model=Envelope[s.InstitutionProfileOut],
    tags=["institution"],
    summary="Institution profile",
)
async def get_profile(
    ctx: AuthContext = Depends(require_permission(P.INSTITUTION_VIEW)),
) -> dict[str, Any]:
    institution, tenant = await _load_profile(ctx)
    await ctx.db.commit()  # persists a lazily created institution row, if any
    return ok(_profile_out(institution, tenant))


@router.patch(
    "/institution/profile",
    response_model=Envelope[s.InstitutionProfileOut],
    tags=["institution"],
    summary="Update the institution profile",
)
async def update_profile(
    body: s.InstitutionProfileUpdate,
    ctx: AuthContext = Depends(require_permission(P.INSTITUTION_UPDATE)),
) -> dict[str, Any]:
    institution, tenant = await _load_profile(ctx)
    changes = body.model_dump(exclude_unset=True)
    expected_version = changes.pop("version", None)
    if expected_version is not None and expected_version != institution.version:
        raise ConflictError(
            "The profile was changed by someone else. Reload it and try again.",
            code="STALE_VERSION",
        )
    before = _profile_out(institution, tenant).model_dump(mode="json")

    for api_name, column in _PROFILE_COLUMNS.items():
        if api_name in changes:
            setattr(institution, column, changes[api_name])
    for column in _PROFILE_PLAIN:
        if column in changes:
            setattr(institution, column, changes[column])
    if "accreditations" in changes:
        institution.accreditations = [
            {
                "body": a["body"],
                "identifier": a.get("identifier"),
                "valid_until": a["valid_until"].isoformat() if a.get("valid_until") else None,
            }
            for a in changes["accreditations"] or []
        ]
    branding = dict(tenant.branding or {})
    for api_name, key in _BRANDING_KEYS.items():
        if api_name in changes:
            branding[key] = changes[api_name]
    if changes:
        institution.updated_by = ctx.user_id
        institution.version = institution.version + 1
    # The tenant row keeps the platform-facing name/type/timezone/branding in step.
    await ctx.db.execute(
        update(Tenant)
        .where(Tenant.id == ctx.tenant_id)
        .values(
            name=institution.display_name,
            type=institution.institution_type,
            timezone=institution.timezone,
            branding=branding,
        )
    )
    await ctx.db.flush()
    ctx.db.expire(tenant)
    tenant = await ctx.db.get(Tenant, ctx.tenant_id)  # type: ignore[assignment]
    assert tenant is not None
    after = _profile_out(institution, tenant).model_dump(mode="json")
    delta = diff(before, after, [k for k in after if k not in ("version", "updated_at")])
    legal = {"name", "legal_name", "institution_code", "institution_type"} & set(delta)
    await audit(
        ctx,
        "institution.profile.updated",
        "institution",
        institution.id,
        {"changes": delta, "legalIdentityChanged": bool(legal)},
    )
    await ctx.db.commit()
    await ctx.db.refresh(institution)
    return ok(_profile_out(institution, tenant))


# ----------------------------------------------------------------- overview
@router.get("/institution/overview", tags=["institution"], summary="Dashboard counters")
async def overview(
    ctx: AuthContext = Depends(require_permission(P.DASHBOARD_VIEW)),
) -> dict[str, Any]:
    """Counters limited to what the caller may read (scope-filtered, never tenant-wide leaks)."""
    metrics: list[tuple[str, str, str, Any]] = [
        ("campuses", P.INSTITUTION_STRUCTURE_READ, "campus", Campus),
        ("departments", P.INSTITUTION_STRUCTURE_READ, "department", Department),
        ("programs", P.INSTITUTION_STRUCTURE_READ, "program", Program),
        ("batches", P.INSTITUTION_STRUCTURE_READ, "batch", Batch),
        ("sections", P.INSTITUTION_STRUCTURE_READ, "section", Section),
        ("students", P.PEOPLE_STUDENT_READ, "student", StudentProfile),
        ("faculty", P.PEOPLE_FACULTY_READ, "faculty", FacultyProfile),
    ]
    out: dict[str, Any] = {}
    for key, permission, kind, model in metrics:
        if not await ctx.authz.has_permission(permission):
            continue
        flt = await ctx.authz.scope_filter(permission)
        stmt = select(model.id).where(scope_clause(kind, model.id, flt))
        if hasattr(model, "status"):
            stmt = stmt.where(model.status == "active")
        out[key] = 0 if flt.is_empty else await _count(ctx.db, stmt)
    if await ctx.authz.has_permission(P.PEOPLE_TRAINER_READ):
        out["trainers"] = await _count(
            ctx.db, select(TrainerProfile.id).where(TrainerProfile.status == "active")
        )
    year = await ctx.db.scalar(select(AcademicYear.label).where(AcademicYear.is_current))
    out["currentAcademicYear"] = year
    return ok(out)
