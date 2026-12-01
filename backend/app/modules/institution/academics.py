"""Sprint 2 business rules: qualifications, programs (+campus availability), academic years and
semesters. Pure hooks plugged into the spec-driven CRUD (``crud.Spec``); routes live in router.py.

Calendar policy: every academic year belongs to a ``calendar_key`` (always ``"default"`` today).
Overlap and "one current year" are scoped by it, so a future institution-level parallel-calendar
setting only has to hand out other keys; until it exists overlaps are rejected for everyone.
"""

import re
import uuid
from datetime import date
from typing import Any

from sqlalchemy import delete, func, select, text
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.authz.context import AuthContext
from app.authz.permissions import P
from app.authz.types import ResourceRef
from app.core.errors import ConflictError, ValidationFailedError
from app.modules.institution.impact import Blocked, Impact, blockers_message
from app.modules.institution.models import (
    AcademicYear,
    Batch,
    Campus,
    Department,
    Program,
    ProgramCampus,
    Qualification,
    Semester,
)
from app.modules.institution.service import (
    DEFAULT_QUALIFICATIONS,
    LEVEL_FALLBACK,
    current_institution_id,
)
from app.modules.people.models import StudentEnrollment

DEFAULT_CALENDAR = "default"
OPEN_YEAR_STATUSES = ("draft", "scheduled", "active")  # parents that accept new children


async def count(session: AsyncSession, stmt: Any) -> int:
    return int(
        (await session.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    )


def _field_error(message: str, field: str, detail: str | None = None) -> ValidationFailedError:
    return ValidationFailedError(message, details=[{"field": field, "message": detail or message}])


# ================================================================ qualifications
async def qualification_dependents(session: AsyncSession, item_id: uuid.UUID) -> list[Impact]:
    n = await count(
        session,
        select(Program.id).where(Program.qualification_id == item_id, Program.status == "active"),
    )
    return [Impact("active programs", n)]


async def validate_qualification(_s: AsyncSession, values: dict[str, Any], existing: Any) -> None:
    """Every qualification belongs to the institution and is freely editable (no seeded ones)."""
    return None


# ===================================================================== programs
async def _active_qualification(
    session: AsyncSession, qualification_id: uuid.UUID
) -> Qualification:
    qualification = await session.get(Qualification, qualification_id)
    if qualification is None:
        raise _field_error("Unknown qualification", "qualificationId", "Qualification not found")
    if qualification.status != "active":
        raise ConflictError("The selected qualification is inactive")
    return qualification


async def _check_duration(values: dict[str, Any]) -> None:
    if (values.get("duration_value") is None) != (values.get("duration_unit") is None):
        raise _field_error(
            "Enter both the duration value and its unit",
            "durationUnit",
            "Duration value and unit go together",
        )


async def delete_program_availability(session: AsyncSession, program: Any) -> None:
    """A program owns its campus-availability rows; they go with it (batches etc. still block)."""
    await session.execute(delete(ProgramCampus).where(ProgramCampus.program_id == program.id))


async def prepare_program(ctx: AuthContext, values: dict[str, Any], _existing: Any) -> None:
    """Resolve the qualification, the department's campus and the initial campus availability."""
    session = ctx.db
    await _check_duration(values)
    if values.get("qualification_id") is None:
        level = values.get("degree_level") or "undergraduate"
        qualification = await session.scalar(
            select(Qualification).where(
                Qualification.code == LEVEL_FALLBACK[level], Qualification.status == "active"
            )
        )
        if qualification is None:
            # Institutions start with no qualifications. A program created with only a degree level
            # (API convenience) gets that level's generic award, created now at the customer's own
            # request and editable like any other qualification.
            code = LEVEL_FALLBACK[level]
            generic = next((q for q in DEFAULT_QUALIFICATIONS if q[0] == code), None)
            if generic is None or await session.scalar(
                select(Qualification.id).where(Qualification.code == code)
            ):
                raise _field_error(
                    "Choose a qualification", "qualificationId", "Choose a qualification"
                )
            await session.execute(
                pg_insert(Qualification).values(
                    id=uuid.uuid4(),
                    tenant_id=ctx.tenant_id,
                    code=generic[0],
                    name=generic[1],
                    level=generic[2],
                    is_default=False,
                )
            )
            qualification = await session.scalar(
                select(Qualification).where(Qualification.code == code)
            )
            assert qualification is not None
        values["qualification_id"] = qualification.id
    else:
        qualification = await _active_qualification(session, values["qualification_id"])
    values["degree_level"] = values.get("degree_level") or qualification.level

    department = await session.get(Department, values["department_id"])
    assert department is not None  # existence was checked with the parent
    campus_ids: list[uuid.UUID] = list(
        values["_extras"].get("campus_ids") or [department.campus_id]
    )
    default = values.get("default_campus_id")
    if default is not None and default not in campus_ids:
        campus_ids.append(default)
    if default is None and len(campus_ids) == 1:
        values["default_campus_id"] = campus_ids[0]
    for campus_id in dict.fromkeys(campus_ids):
        campus = await session.get(Campus, campus_id, with_for_update={"read": True})
        if campus is None:
            raise _field_error("Unknown campus", "campusIds", "Campus not found")
        if campus.status != "active":
            raise ConflictError(f"Campus {campus.name} is inactive")
        if campus_id != department.campus_id:  # the home campus is covered by the department
            await ctx.authz.authorize(P.PROGRAM_CREATE, ResourceRef("campus", campus_id))
    values["_extras"]["campus_ids"] = list(dict.fromkeys(campus_ids))


async def create_program_campuses(
    ctx: AuthContext, program_id: uuid.UUID, _values: dict[str, Any], extras: dict[str, Any]
) -> None:
    for campus_id in extras["campus_ids"]:
        await ctx.db.execute(
            pg_insert(ProgramCampus)
            .values(
                tenant_id=ctx.tenant_id,
                program_id=program_id,
                campus_id=campus_id,
                status="active",
                created_by=ctx.user_id,
            )
            .on_conflict_do_nothing()
        )


async def validate_program_update(ctx: AuthContext, values: dict[str, Any], existing: Any) -> None:
    """Qualification/default-campus/duration rules for PATCH (creation is handled above)."""
    if existing is None:
        return
    session = ctx.db
    await _check_duration(values)
    if values["qualification_id"] != existing.qualification_id:
        qualification = await _active_qualification(session, values["qualification_id"])
        if values["degree_level"] == existing.degree_level:  # level follows the new award
            existing.degree_level = qualification.level
    default = values.get("default_campus_id")
    if default is not None and default != existing.default_campus_id:
        offered = await session.scalar(
            select(ProgramCampus.campus_id).where(
                ProgramCampus.program_id == existing.id,
                ProgramCampus.campus_id == default,
                ProgramCampus.status == "active",
            )
        )
        if offered is None:
            raise _field_error(
                "The default campus must be one of the program's campuses",
                "defaultCampusId",
                "Add the campus to the program's campuses first",
            )


async def program_dependents(session: AsyncSession, program_id: uuid.UUID) -> list[Impact]:
    """Impact of deactivating a program (preview and guard share this list)."""
    batches = await count(
        session, select(Batch.id).where(Batch.program_id == program_id, Batch.status == "active")
    )
    enrollments = await count(
        session,
        select(StudentEnrollment.id).where(
            StudentEnrollment.program_id == program_id, StudentEnrollment.status == "active"
        ),
    )
    return [Impact("active batches", batches), Impact("active student enrollments", enrollments)]


# ============================================================ academic years
async def lock_calendar(session: AsyncSession, key: str) -> None:
    """Serialise overlap checks per institution calendar (released at commit/rollback)."""
    await session.execute(
        text("SELECT pg_advisory_xact_lock(hashtext('calendar:' || app_tenant_id()::text || :k))"),
        {"k": key},
    )


def default_code(label: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "-", label).strip("-").upper()[:50] or "YEAR"


async def prepare_year(ctx: AuthContext, values: dict[str, Any], _existing: Any) -> None:
    values["institution_id"] = await current_institution_id(ctx.db, ctx.tenant_id)
    values["calendar_key"] = DEFAULT_CALENDAR  # parallel calendars are not enabled yet
    values["is_current"] = False
    if not values.get("code"):
        values["code"] = default_code(values["label"])


def _range(start: date, end: date) -> str:
    return f"{start:%d %b %Y} to {end:%d %b %Y}"


async def validate_year(session: AsyncSession, values: dict[str, Any], existing: Any) -> None:
    start, end = values["start_date"], values["end_date"]
    if end <= start:
        raise _field_error("End date must be after the start date", "endDate")
    if existing is not None and existing.status == "closed":
        raise ConflictError("A closed academic year cannot be edited. Reopen it first.")
    calendar = existing.calendar_key if existing is not None else DEFAULT_CALENDAR
    await lock_calendar(session, calendar)
    clash = (
        await session.execute(
            select(AcademicYear)
            .where(
                AcademicYear.calendar_key == calendar,
                AcademicYear.start_date <= end,
                AcademicYear.end_date >= start,
                *([AcademicYear.id != existing.id] if existing is not None else []),
            )
            .limit(1)
        )
    ).scalar_one_or_none()
    if clash is not None:
        raise ConflictError(
            f"These dates overlap academic year {clash.label} ({_range(clash.start_date, clash.end_date)}).",
            code="ACADEMIC_YEAR_OVERLAP",
        )
    if existing is not None:
        outside = await count(
            session,
            select(Semester.id).where(
                Semester.academic_year_id == existing.id,
                (Semester.start_date < start) | (Semester.end_date > end),
            ),
        )
        if outside:
            raise _field_error(
                f"{outside} semester(s) would fall outside the new dates",
                "startDate",
                "Move or change those semesters first",
            )


async def year_dependents(session: AsyncSession, year_id: uuid.UUID) -> list[Impact]:
    """Impact of closing an academic year: open semesters block, the rest only warns."""
    open_semesters = await count(
        session,
        select(Semester.id).where(
            Semester.academic_year_id == year_id, Semester.status != "closed"
        ),
    )
    batches = await count(
        session, select(Batch.id).where(Batch.academic_year_id == year_id, Batch.status == "active")
    )
    enrollments = await count(
        session,
        select(StudentEnrollment.id).where(
            StudentEnrollment.academic_year_id == year_id, StudentEnrollment.status == "active"
        ),
    )
    return [
        Impact("open semesters", open_semesters),
        Impact("active batches", batches, "warning"),
        Impact("active student enrollments", enrollments, "warning"),
    ]


async def before_year_transition(
    ctx: AuthContext, year: AcademicYear, target: str, _a: str
) -> None:
    if target == "closed":
        impacts = await year_dependents(ctx.db, year.id)
        reason = blockers_message(impacts, "academic year", "Close them first.")
        if reason:
            raise Blocked(reason, impacts)
    if target != "active":
        year.is_current = False  # only an active year can be current


# ================================================================== semesters
async def prepare_semester(ctx: AuthContext, values: dict[str, Any], _existing: Any) -> None:
    if not values.get("code"):
        values["code"] = f"S{values['number']}"
    values["status"] = "draft"


_WINDOWS = ("registration", "examination")


async def validate_semester(session: AsyncSession, values: dict[str, Any], existing: Any) -> None:
    year = await session.get(AcademicYear, values["academic_year_id"])
    if year is None:
        raise ValidationFailedError("Unknown academic year")
    if existing is not None and existing.status == "closed":
        raise ConflictError("A closed semester cannot be edited. Reopen it first.")
    start, end = values["start_date"], values["end_date"]
    if end <= start:
        raise _field_error("End date must be after the start date", "endDate")
    if start < year.start_date or end > year.end_date:
        raise _field_error(
            "Semester dates must fall within the academic year",
            "startDate",
            f"Academic year runs {_range(year.start_date, year.end_date)}",
        )
    for prefix in _WINDOWS:
        w_start, w_end = values.get(f"{prefix}_start_date"), values.get(f"{prefix}_end_date")
        label = prefix.capitalize()
        if (w_start is None) != (w_end is None):
            raise _field_error(f"{label} start and end dates go together", f"{prefix}StartDate")
        if w_start is not None and w_end is not None:
            if w_end < w_start:
                raise _field_error(
                    f"{label} end date cannot be before its start", f"{prefix}EndDate"
                )
            if w_start < year.start_date or w_end > year.end_date:
                raise _field_error(
                    f"{label} dates must fall within the academic year",
                    f"{prefix}StartDate",
                    f"Academic year runs {_range(year.start_date, year.end_date)}",
                )
    await lock_calendar(session, year.calendar_key)
    clash = (
        await session.execute(
            select(Semester)
            .where(
                Semester.academic_year_id == year.id,
                Semester.start_date <= end,
                Semester.end_date >= start,
                *([Semester.id != existing.id] if existing is not None else []),
            )
            .limit(1)
        )
    ).scalar_one_or_none()
    if clash is not None:
        raise ConflictError(
            f"These dates overlap semester {clash.name} ({_range(clash.start_date, clash.end_date)}).",
            code="SEMESTER_OVERLAP",
        )
    if existing is not None:
        changed = any(
            values.get(f) != getattr(existing, f)
            for f in (
                "start_date",
                "end_date",
                "registration_start_date",
                "registration_end_date",
                "examination_start_date",
                "examination_end_date",
            )
        )
        # same calculation as the /dependents preview
        enrolled = sum(
            i.count
            for i in await semester_dependents(session, existing.id)
            if i.severity == "confirm"
        )
        if changed and enrolled and not values.get("_extras", {}).get("confirm_impact"):
            raise ConflictError(
                f"{enrolled} student enrollment(s) use this semester. Review the impact and "
                "confirm to change its dates.",
                code="IMPACT_CONFIRMATION_REQUIRED",
            )


async def semester_enrollments(session: AsyncSession, semester_id: uuid.UUID) -> int:
    return await count(
        session,
        select(StudentEnrollment.id).where(
            StudentEnrollment.semester_id == semester_id, StudentEnrollment.status == "active"
        ),
    )


async def semester_dependents(session: AsyncSession, semester_id: uuid.UUID) -> list[Impact]:
    """Impact of changing a semester's dates: affected enrollments need an explicit confirmation."""
    return [
        Impact(
            "active student enrollments",
            await semester_enrollments(session, semester_id),
            "confirm",
        )
    ]


async def before_semester_transition(
    ctx: AuthContext, semester: Semester, target: str, _action: str
) -> None:
    year = await ctx.db.get(AcademicYear, semester.academic_year_id)
    if year is None:
        raise ConflictError("The academic year no longer exists")
    if target != "closed" and year.status == "closed":
        raise ConflictError("The academic year is closed. Reopen it first.")
    if target == "active" and year.status != "active":
        raise ConflictError("Activate the academic year before activating its semesters.")
