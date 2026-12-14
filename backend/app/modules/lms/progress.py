"""Staff learning-progress monitoring (Phase 2): per-course summary, per-student detail, CSV export.

Everything is READ-ONLY and derived from the same data and rules as the learner API:
``learning._load_structure`` / ``_build_outlines`` (published visibility), ``_progress`` (required
lessons only), ``_status`` (not started / in progress / completed). Nothing is stored here.

Who is in a course's cohort: students with an ACTIVE enrolment in a batch/section the course is
assigned to (``course_assignments``), the same rule learners use. Who the caller may see:

* the course itself is authorised with ``course.view`` against the course (department / campus /
  instructor-course scope) through ``course_for``;
* every student must additionally sit in a batch the caller may view (``batch.view`` scope) or a
  section they may view (``section.view`` scope), pushed into SQL with ``scope_clause``;
* a student outside that scope is simply absent: the detail route answers 404, never 403.

Students with no progress or activity rows still appear (Not started, 0%). Only name, enrolment
number, batch and section are exposed (no email, phone or guardian data).
"""

import uuid
from collections import defaultdict
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, Response
from pydantic import Field
from sqlalchemy import and_, or_, select

from app.authz.context import AuthContext
from app.authz.dependencies import require_permission
from app.authz.permissions import P
from app.core.errors import NotFoundError
from app.core.responses import Envelope, ok
from app.core.schemas import CamelModel
from app.modules.crud.export import MAX_EXPORT_ROWS, rows_to_csv
from app.modules.crud.ratelimit import write_rate_limit
from app.modules.crud.toolkit import ListParams, audit, list_params
from app.modules.identity.models import User
from app.modules.institution.models import Batch, Section
from app.modules.institution.scoping import scope_clause
from app.modules.lms.common import course_for
from app.modules.lms.learning import (
    _build_outlines,
    _flatten,
    _load_structure,
    _progress,
    _status,
)
from app.modules.lms.models import (
    Course,
    CourseAssignment,
    LessonProgress,
    StudentLessonActivity,
)
from app.modules.lms.schemas import LearnLessonItem, LearnModuleItem
from app.modules.people.models import StudentEnrollment, StudentProfile

router = APIRouter(tags=["lms-progress"])

STATUSES = ("not_started", "in_progress", "completed")


# ----------------------------------------------------------------------------- schemas
class ProgressCourse(CamelModel):
    id: uuid.UUID
    code: str
    title: str
    status: str


class ProgressSummary(CamelModel):
    enrolled: int
    not_started: int
    in_progress: int
    completed: int
    completion_percent: int


class StudentProgress(CamelModel):
    student_id: uuid.UUID
    full_name: str
    enrollment_no: str
    batch_name: str
    section_name: str | None = None
    status: str
    completed_lessons: int
    total_lessons: int
    progress_percent: int
    last_lesson_id: uuid.UUID | None = None
    last_lesson_title: str | None = None
    last_accessed_at: datetime | None = None
    completed_at: datetime | None = None


class CourseProgressOut(CamelModel):
    course: ProgressCourse
    summary: ProgressSummary
    students: list[StudentProgress]


class LessonRef(CamelModel):
    id: uuid.UUID
    title: str


class StudentProgressDetail(CamelModel):
    course: ProgressCourse
    student: StudentProgress
    completed_required: int
    pending_required: list[LessonRef] = Field(default_factory=list)
    modules: list[LearnModuleItem]  # same shape as the learner curriculum (CurriculumTree)


class ProgressExportRow(CamelModel):
    student_name: str
    student_id: str
    batch: str
    section: str | None = None
    course_name: str
    course_status: str
    completed_lessons: int
    total_required_lessons: int
    completion_percent: int
    last_accessed_at: datetime | None = None


# ----------------------------------------------------------------------------- queries
async def _cohort(
    ctx: AuthContext, course: Course, student_id: uuid.UUID | None = None
) -> list[Any]:
    """Students of the course that the caller may see: (id, name, enrolment no, batch, section)."""
    batches = select(CourseAssignment.batch_id).where(
        CourseAssignment.course_id == course.id, CourseAssignment.batch_id.is_not(None)
    )
    sections = select(CourseAssignment.section_id).where(
        CourseAssignment.course_id == course.id, CourseAssignment.section_id.is_not(None)
    )
    batch_scope = await ctx.authz.scope_filter(P.BATCH_VIEW)
    section_scope = await ctx.authz.scope_filter(P.SECTION_VIEW)
    stmt = (
        select(
            StudentProfile.id,
            User.full_name,
            StudentProfile.enrollment_no,
            Batch.name,
            Section.name,
        )
        .select_from(StudentEnrollment)
        .join(StudentProfile, StudentProfile.id == StudentEnrollment.student_id)
        .join(User, User.id == StudentProfile.user_id)
        .join(Batch, Batch.id == StudentEnrollment.batch_id)
        .outerjoin(Section, Section.id == StudentEnrollment.section_id)
        .where(
            StudentEnrollment.status == "active",
            StudentProfile.status == "active",
            or_(
                StudentEnrollment.batch_id.in_(batches),
                StudentEnrollment.section_id.in_(sections),
            ),
            or_(
                scope_clause("batch", StudentEnrollment.batch_id, batch_scope),
                and_(
                    StudentEnrollment.section_id.is_not(None),
                    scope_clause("section", StudentEnrollment.section_id, section_scope),
                ),
            ),
        )
        .order_by(User.full_name, StudentProfile.id)
    )
    if student_id is not None:
        stmt = stmt.where(StudentProfile.id == student_id)
    seen: set[uuid.UUID] = set()
    rows: list[Any] = []
    for row in (await ctx.db.execute(stmt)).all():  # one row per student
        if row[0] not in seen:
            seen.add(row[0])
            rows.append(row)
    return rows


async def _compute(
    ctx: AuthContext, course: Course, cohort: list[Any]
) -> list[tuple[StudentProgress, list[LearnModuleItem]]]:
    """Progress of every cohort student from the learner rules (one structure load, bulk marks)."""
    structure = await _load_structure(ctx, [course.id])
    visible = {
        lesson.id: lesson
        for lesson in _flatten(_build_outlines(structure, set()).get(course.id, []))
    }
    ids = [row[0] for row in cohort]
    done: dict[uuid.UUID, dict[uuid.UUID, datetime]] = defaultdict(dict)
    last: dict[uuid.UUID, tuple[uuid.UUID, datetime]] = {}
    if ids and visible:
        for sid, lid, at in (
            await ctx.db.execute(
                select(
                    LessonProgress.student_id, LessonProgress.lesson_id, LessonProgress.completed_at
                ).where(
                    LessonProgress.student_id.in_(ids), LessonProgress.lesson_id.in_(list(visible))
                )
            )
        ).all():
            done[sid][lid] = at
        for sid, lid, at in (
            await ctx.db.execute(
                select(
                    StudentLessonActivity.student_id,
                    StudentLessonActivity.lesson_id,
                    StudentLessonActivity.last_accessed_at,
                ).where(
                    StudentLessonActivity.student_id.in_(ids),
                    StudentLessonActivity.lesson_id.in_(list(visible)),
                )
            )
        ).all():
            if sid not in last or at > last[sid][1]:
                last[sid] = (lid, at)
    out: list[tuple[StudentProgress, list[LearnModuleItem]]] = []
    for sid, name, enrollment_no, batch_name, section_name in cohort:
        marks = done.get(sid, {})
        outline = _build_outlines(structure, set(marks)).get(course.id, [])
        flat = _flatten(outline)
        completed, total, percent = _progress(flat)
        last_id, last_at = last.get(sid, (None, None))
        status = _status(flat, touched=last_id is not None)
        finished = (
            max((marks[lesson.id] for lesson in flat if lesson.is_required), default=None)
            if status == "completed"
            else None
        )
        out.append(
            (
                StudentProgress(
                    student_id=sid,
                    full_name=name,
                    enrollment_no=enrollment_no,
                    batch_name=batch_name,
                    section_name=section_name,
                    status=status,
                    completed_lessons=completed,
                    total_lessons=total,
                    progress_percent=percent,
                    last_lesson_id=last_id,
                    last_lesson_title=visible[last_id].title if last_id else None,
                    last_accessed_at=last_at,
                    completed_at=finished,
                ),
                outline,
            )
        )
    return out


def _course_out(course: Course) -> ProgressCourse:
    return ProgressCourse(id=course.id, code=course.code, title=course.title, status=course.status)


def _filter(rows: list[StudentProgress], params: ListParams) -> list[StudentProgress]:
    if params.status in STATUSES:
        rows = [r for r in rows if r.status == params.status]
    if params.q:
        needle = params.q.lower()
        rows = [
            r for r in rows if needle in r.full_name.lower() or needle in r.enrollment_no.lower()
        ]
    return rows


# ----------------------------------------------------------------------------- routes
@router.get(
    "/courses/{course_id}/progress",
    response_model=Envelope[CourseProgressOut],
    summary="Learning progress of the students in a course (scoped to the caller)",
)
async def course_progress(
    course_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.COURSE_VIEW)),
    params: ListParams = Depends(list_params),
) -> dict[str, Any]:
    course = await course_for(ctx, course_id, P.COURSE_VIEW)
    everyone = [p for p, _ in await _compute(ctx, course, await _cohort(ctx, course))]
    counts = {s: sum(1 for r in everyone if r.status == s) for s in STATUSES}
    summary = ProgressSummary(
        enrolled=len(everyone),
        not_started=counts["not_started"],
        in_progress=counts["in_progress"],
        completed=counts["completed"],
        completion_percent=round(100 * counts["completed"] / len(everyone)) if everyone else 0,
    )
    rows = _filter(everyone, params)
    page = rows[params.offset : params.offset + params.page_size]
    return ok(
        CourseProgressOut(course=_course_out(course), summary=summary, students=page),
        {"total": len(rows), "page": params.page, "pageSize": params.page_size},
    )


@router.get(
    "/courses/{course_id}/progress/export",
    summary="Export course progress as CSV",
    response_class=Response,
    dependencies=[Depends(write_rate_limit)],
)
async def export_course_progress(
    course_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.EXPORT_DATA)),
    params: ListParams = Depends(list_params),
) -> Response:
    """Same cohort, scope and filters as the list; needs data.export AND course.view on the course."""
    course = await course_for(ctx, course_id, P.COURSE_VIEW)
    rows = _filter([p for p, _ in await _compute(ctx, course, await _cohort(ctx, course))], params)
    truncated = len(rows) > MAX_EXPORT_ROWS
    rows = rows[:MAX_EXPORT_ROWS]
    items = [
        ProgressExportRow(
            student_name=r.full_name,
            student_id=r.enrollment_no,
            batch=r.batch_name,
            section=r.section_name,
            course_name=course.title,
            course_status=r.status,
            completed_lessons=r.completed_lessons,
            total_required_lessons=r.total_lessons,
            completion_percent=r.progress_percent,
            last_accessed_at=r.last_accessed_at,
        )
        for r in rows
    ]
    content = rows_to_csv(ProgressExportRow, items)
    await audit(
        ctx,
        "lms.course.progress_exported",
        "course",
        course.id,
        {"rows": len(items), "truncated": truncated, "filters": dict(params.raw)},
    )
    await ctx.db.commit()
    headers = {"Content-Disposition": f'attachment; filename="course-progress-{course.code}.csv"'}
    if truncated:
        headers["X-Export-Truncated"] = "true"
    return Response(content, media_type="text/csv; charset=utf-8", headers=headers)


@router.get(
    "/courses/{course_id}/progress/students/{student_id}",
    response_model=Envelope[StudentProgressDetail],
    summary="One student's progress in a course: modules, sections and lessons",
)
async def student_progress(
    course_id: uuid.UUID,
    student_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.COURSE_VIEW)),
) -> dict[str, Any]:
    course = await course_for(ctx, course_id, P.COURSE_VIEW)
    cohort = await _cohort(ctx, course, student_id)
    if not cohort:  # not enrolled in this course's audience, or outside the caller's scope
        raise NotFoundError("Student not found")
    ((progress, outline),) = await _compute(ctx, course, cohort)
    flat = _flatten(outline)
    required: list[LearnLessonItem] = [lesson for lesson in flat if lesson.is_required]
    return ok(
        StudentProgressDetail(
            course=_course_out(course),
            student=progress,
            completed_required=sum(1 for lesson in required if lesson.completed),
            pending_required=[
                LessonRef(id=lesson.id, title=lesson.title)
                for lesson in required
                if not lesson.completed
            ],
            modules=outline,
        )
    )
