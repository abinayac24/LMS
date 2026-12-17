"""Who may see a course as a learner (Sprint 1D; replaces the temporary Sprint 1C rule).

A student sees a course when ALL of these hold: the course status is ``published``; the student's
profile is ``active``; and the student holds an ``active`` enrolment in a batch or section the course
is assigned to (``course_assignments``). The tenant comes from the request context (forced RLS), never
from the client. Module/section/lesson visibility (``is_published`` + a published revision) is checked
separately by the callers.
"""

import uuid

from sqlalchemy import Select, func, literal_column, or_, select
from sqlalchemy.dialects.postgresql import insert

from app.authz.context import AuthContext
from app.modules.institution.models import Batch
from app.modules.lms.models import (
    Course,
    CourseAssignment,
    LessonProgress,
    StudentLessonActivity,
)
from app.modules.people.models import StudentEnrollment, StudentProfile


async def active_student_id(ctx: AuthContext) -> uuid.UUID | None:
    """The caller's student profile id, only for an ACTIVE student account."""
    if ctx.user_type != "student":
        return None
    row = (
        await ctx.db.execute(
            select(StudentProfile.id, StudentProfile.status).where(
                StudentProfile.user_id == ctx.user_id
            )
        )
    ).first()
    return row[0] if row is not None and row[1] == "active" else None


def assigned_course_ids(student_id: uuid.UUID) -> Select[tuple[uuid.UUID]]:
    """Courses assigned to a batch/section where the student has an ACTIVE enrolment in an ACTIVE
    (not closed) batch. A batch assignment covers all of its sections; a section assignment only that
    section. A closed batch's students no longer see the course (the assignment rows are kept)."""
    mine = (
        StudentEnrollment.student_id == student_id,
        StudentEnrollment.status == "active",
        Batch.status == "active",
    )
    batches = (
        select(StudentEnrollment.batch_id)
        .join(Batch, Batch.id == StudentEnrollment.batch_id)
        .where(*mine)
    )
    sections = (
        select(StudentEnrollment.section_id)
        .join(Batch, Batch.id == StudentEnrollment.batch_id)
        .where(*mine, StudentEnrollment.section_id.is_not(None))
    )
    return select(CourseAssignment.course_id).where(
        or_(CourseAssignment.batch_id.in_(batches), CourseAssignment.section_id.in_(sections))
    )


async def student_may_see_course(ctx: AuthContext, course: Course) -> bool:
    if course.status != "published":
        return False
    student_id = await active_student_id(ctx)
    if student_id is None:
        return False
    found = await ctx.db.scalar(
        assigned_course_ids(student_id).where(CourseAssignment.course_id == course.id).limit(1)
    )
    return found is not None


#: Repeated opens inside this window (page refetches) do not rewrite the row.
ACCESS_WRITE_THROTTLE = "10 seconds"


async def record_lesson_access(
    ctx: AuthContext, student_id: uuid.UUID, lesson_id: uuid.UUID
) -> None:
    """Upsert the student's last-accessed time. Callers must have passed the visibility checks.
    Writes into ``student_lesson_activity`` only; never touches ``lesson_progress``."""
    stmt = insert(StudentLessonActivity).values(
        tenant_id=ctx.tenant_id, student_id=student_id, lesson_id=lesson_id
    )
    await ctx.db.execute(
        stmt.on_conflict_do_update(
            index_elements=["tenant_id", "student_id", "lesson_id"],
            set_={"last_accessed_at": func.now()},
            where=StudentLessonActivity.last_accessed_at
            < func.now() - literal_column(f"interval '{ACCESS_WRITE_THROTTLE}'"),
        )
    )
    await ctx.db.commit()


async def lesson_completed(ctx: AuthContext, lesson_id: uuid.UUID) -> bool:
    student_id = await active_student_id(ctx)
    if student_id is None:
        return False
    found = await ctx.db.scalar(
        select(func.count()).where(
            LessonProgress.student_id == student_id, LessonProgress.lesson_id == lesson_id
        )
    )
    return bool(found)
