"""Sprint 3 business rules for batches and sections. Pure hooks plugged into the spec-driven CRUD
(``crud.Spec``); routes and specs live in router.py.

A batch is a cohort admitted to a program *at a campus*: the program must be offered there
(``program_campuses``) and the campus must be active. Batches are ``active`` or ``closed``;
closing freezes the batch (no edits, no new sections or enrollments) and never removes or changes
its sections or enrollments. The "which program may run at which campus" rule is the one Sprint 2
left open for this sprint.
"""

import re
import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.authz.context import AuthContext
from app.authz.permissions import P
from app.authz.types import ResourceRef
from app.core.errors import ConflictError, ValidationFailedError
from app.modules.institution.academics import count
from app.modules.institution.impact import Impact
from app.modules.institution.models import (
    AcademicYear,
    Batch,
    Campus,
    Department,
    Program,
    ProgramCampus,
    Section,
)
from app.modules.institution.settings import get_setting
from app.modules.people.models import StudentEnrollment


def _field_error(message: str, field: str, detail: str | None = None) -> ValidationFailedError:
    return ValidationFailedError(message, details=[{"field": field, "message": detail or message}])


def make_code(*parts: str, limit: int = 50) -> str:
    """Upper-case, dash-separated code built from ``parts`` ("" when nothing usable remains)."""
    joined = re.sub(r"[^A-Za-z0-9]+", "-", "-".join(parts)).strip("-").upper()
    return joined[:limit].strip("-")


# ===================================================================== batches
async def prepare_batch(ctx: AuthContext, values: dict[str, Any], _existing: Any) -> None:
    """Resolve the campus, check the program runs there, and fill the derived defaults."""
    session = ctx.db
    if values.get("academic_year_id") is None and await get_setting(
        session, ctx.tenant_id, "academics.require_batch_academic_year"
    ):
        raise _field_error(
            "Choose an academic year",
            "academicYearId",
            "The institution settings require an academic year on every batch",
        )
    program = await session.get(Program, values["program_id"])
    assert program is not None  # existence and status were checked with the parent
    campus_id = values.get("campus_id") or program.default_campus_id
    if campus_id is None:
        raise _field_error("Choose a campus", "campusId", "The program has no default campus")
    # share-lock: the campus cannot be deactivated while this batch is being created
    campus = await session.get(Campus, campus_id, with_for_update={"read": True})
    if campus is None:
        raise _field_error("Unknown campus", "campusId", "Campus not found")
    if campus.status != "active":
        raise ConflictError(f"Campus {campus.name} is inactive")
    offered = await session.scalar(
        select(ProgramCampus.campus_id).where(
            ProgramCampus.program_id == program.id,
            ProgramCampus.campus_id == campus_id,
            ProgramCampus.status == "active",
        )
    )
    if offered is None:
        raise _field_error(
            "The program is not offered at this campus",
            "campusId",
            "Add the campus to the program's campuses first",
        )
    department = await session.get(Department, program.department_id)
    if department is None or department.campus_id != campus_id:
        # the program's own campus is covered by program authorization; any other needs campus scope
        await ctx.authz.authorize(P.BATCH_CREATE, ResourceRef("campus", campus_id))
    values["campus_id"] = campus_id
    year_id = values.get("academic_year_id")
    if values.get("admission_year") is None and year_id is not None:
        year = await session.get(AcademicYear, year_id)
        if year is not None:
            values["admission_year"] = year.start_date.year
    if not values.get("batch_code"):
        values["batch_code"] = make_code(program.code, values["name"]) or "BATCH"
    values["status"] = "active"


async def validate_batch(_s: AsyncSession, values: dict[str, Any], existing: Any) -> None:
    if existing is not None and existing.status == "closed":
        raise ConflictError("A closed batch cannot be edited. Reopen it first.")
    admission, graduation = values.get("admission_year"), values.get("expected_graduation_year")
    if admission is not None and graduation is not None and graduation < admission:
        raise _field_error(
            "Expected graduation year cannot be before the admission year",
            "expectedGraduationYear",
        )
    start, end = values.get("start_date"), values.get("expected_end_date")
    if start is not None and end is not None and end <= start:
        raise _field_error("Expected end date must be after the start date", "expectedEndDate")


async def batch_dependents(session: AsyncSession, batch_id: uuid.UUID) -> list[Impact]:
    """Impact of closing a batch. Nothing blocks and nothing is changed: its sections and
    enrollments stay as they are, but no new sections or enrollments can be added."""
    sections = await count(
        session, select(Section.id).where(Section.batch_id == batch_id, Section.status == "active")
    )
    enrollments = await count(
        session,
        select(StudentEnrollment.id).where(
            StudentEnrollment.batch_id == batch_id, StudentEnrollment.status == "active"
        ),
    )
    return [
        Impact("active sections", sections, "warning"),
        Impact("active student enrollments", enrollments, "warning"),
    ]


async def before_batch_transition(
    ctx: AuthContext, batch: Batch, target: str, _action: str
) -> None:
    """Reopening needs everything the batch hangs off to be usable again."""
    if target != "active":
        return
    program = await ctx.db.get(Program, batch.program_id)
    if program is None or program.status != "active":
        raise ConflictError("The program is inactive. Activate it before reopening the batch.")
    campus = await ctx.db.get(Campus, batch.campus_id)
    if campus is None or campus.status != "active":
        raise ConflictError("The campus is inactive. Activate it before reopening the batch.")
    if batch.academic_year_id is not None:
        year = await ctx.db.get(AcademicYear, batch.academic_year_id)
        if year is not None and year.status == "closed":
            raise ConflictError(
                "The academic year is closed. Reopen it before reopening the batch."
            )


# ==================================================================== sections
async def prepare_section(_ctx: AuthContext, values: dict[str, Any], _existing: Any) -> None:
    if not values.get("code"):
        values["code"] = make_code(values["name"], limit=32) or "SEC"


async def section_dependents(session: AsyncSession, section_id: uuid.UUID) -> list[Impact]:
    n = await count(
        session,
        select(StudentEnrollment.id).where(
            StudentEnrollment.section_id == section_id, StudentEnrollment.status == "active"
        ),
    )
    return [Impact("active student enrollments", n)]
