"""Phase 3C: academic dashboards and the coursework calendar (read-only).

Nothing here owns business rules. Lifecycle comes from ``coursework_rules.effective_status`` /
``learner_visible``, a learner's assignment state from ``coursework.learner_items``, course progress
from ``learning._course_cards`` and ``progress._compute``, and staff visibility from the same
``apply_course_scope`` / ``_cohort`` helpers the course, progress and assignment pages use. A staff
caller therefore never sees a course, batch or section outside their scope, and only aggregates and
assignment titles are returned to staff (no per-student data).
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import and_, or_, select

from app.authz.context import AuthContext
from app.authz.dependencies import require_permission
from app.authz.permissions import P
from app.core.errors import ValidationFailedError
from app.core.responses import Envelope, ok
from app.core.schemas import CamelModel
from app.modules.lms.coursework import _latest, learner_items, stats_for
from app.modules.lms.coursework_rules import effective_status, learner_visible
from app.modules.lms.learning import _course_cards, _visible_courses
from app.modules.lms.learning_rules import active_student_id, assigned_course_ids
from app.modules.lms.models import (
    Assignment,
    AssignmentEvent,
    AssignmentSubmission,
    Course,
)
from app.modules.lms.progress import _cohort, _compute
from app.modules.lms.scoping import apply_course_scope

router = APIRouter(tags=["lms-dashboard"])

MAX_WINDOW = timedelta(days=100)
MAX_STAFF_COURSES = 100  # courses analysed per request (cohort + progress are per course)
MAX_COMPLETION_ROWS = 12
LIST_LIMIT = 6


def _now() -> datetime:
    return datetime.now(UTC)


def _window(start: datetime, end: datetime) -> tuple[datetime, datetime]:
    if start.tzinfo is None:
        start = start.replace(tzinfo=UTC)
    if end.tzinfo is None:
        end = end.replace(tzinfo=UTC)
    if end <= start or end - start > MAX_WINDOW:
        raise ValidationFailedError(
            "Invalid date range",
            details=[{"field": "to", "message": "Use a range of at most 100 days."}],
        )
    return start, end


def _in(col: Any, start: datetime, end: datetime) -> Any:
    return and_(col.is_not(None), col >= start, col < end)


# ----------------------------------------------------------------------------- schemas
class CalendarEvent(CamelModel):
    id: str
    # published | scheduled | deadline | closed | submitted | evaluated
    kind: str
    at: datetime
    title: str
    course_id: uuid.UUID
    course_title: str
    assignment_id: uuid.UUID
    # learner: not_started | submitted | under_review | evaluated | overdue | closed
    # staff: the assignment's lifecycle (scheduled | published | closed)
    status: str
    extended: bool = False  # deadline events: the deadline was extended after publication
    original_due_at: datetime | None = None
    marks: float | None = None
    max_marks: float | None = None


class StudentCourseStats(CamelModel):
    enrolled: int
    not_started: int
    in_progress: int
    completed: int
    overall_percent: int


class StudentAssignmentStats(CamelModel):
    total: int
    not_started: int
    pending: int  # not started or overdue: work the student still owes
    submitted: int  # submitted, not yet reviewed
    under_review: int
    awaiting_evaluation: int  # submitted + under review
    evaluated: int
    overdue: int
    closed: int


class DashCourse(CamelModel):
    id: uuid.UUID
    code: str
    title: str
    status: str
    progress_percent: int
    completed_lessons: int
    total_lessons: int
    next_lesson_id: uuid.UUID | None = None
    last_lesson_id: uuid.UUID | None = None
    last_accessed_at: datetime | None = None


class DashAssignment(CamelModel):
    id: uuid.UUID
    course_id: uuid.UUID
    course_title: str
    title: str
    due_at: datetime | None = None
    max_marks: float
    status: str
    lifecycle: str
    is_late: bool = False
    marks: float | None = None
    attempts: int = 0
    last_submitted_at: datetime | None = None
    extended: bool = False


class DashResult(CamelModel):
    assignment_id: uuid.UUID
    title: str
    course_title: str
    marks: float | None = None
    max_marks: float
    evaluated_at: datetime | None = None


class StudentDashboardOut(CamelModel):
    courses: StudentCourseStats
    assignments: StudentAssignmentStats
    continue_learning: DashCourse | None = None
    recent_courses: list[DashCourse]
    upcoming: list[DashAssignment]
    overdue: list[DashAssignment]
    awaiting_evaluation: list[DashAssignment]
    recent_results: list[DashResult]
    next_deadline_at: datetime | None = None


class StaffStats(CamelModel):
    courses_in_scope: int
    published_courses: int
    active_assignments: int
    scheduled_assignments: int
    eligible_students: int
    pending_submissions: int  # eligible students who have not submitted, for active assignments
    awaiting_evaluation: int
    evaluated: int
    late_submissions: int


class StaffDeadline(CamelModel):
    assignment_id: uuid.UUID
    course_id: uuid.UUID
    course_title: str
    title: str
    due_at: datetime
    extended: bool = False
    enrolled: int
    submitted: int
    pending_evaluation: int


class CourseCompletion(CamelModel):
    course_id: uuid.UUID
    code: str
    title: str
    enrolled: int
    not_started: int
    in_progress: int
    completed: int
    completion_percent: int


class StaffDashboardOut(CamelModel):
    stats: StaffStats
    upcoming_deadlines: list[StaffDeadline]
    needs_evaluation: list[StaffDeadline]
    course_completion: list[CourseCompletion]
    truncated: bool = False  # more courses in scope than analysed in one request


# ----------------------------------------------------------------------------- shared
async def _extended_ids(ctx: AuthContext, assignment_ids: list[uuid.UUID]) -> set[uuid.UUID]:
    """Assignments whose deadline was extended after publication (from the change history)."""
    if not assignment_ids:
        return set()
    rows = await ctx.db.execute(
        select(AssignmentEvent.assignment_id)
        .where(
            AssignmentEvent.assignment_id.in_(assignment_ids),
            AssignmentEvent.event == "deadline_extended",
        )
        .distinct()
    )
    return {r[0] for r in rows}


async def _original_due(
    ctx: AuthContext, assignment_ids: list[uuid.UUID]
) -> dict[uuid.UUID, datetime]:
    """First recorded deadline of an extended assignment (``from`` of its first extension)."""
    out: dict[uuid.UUID, datetime] = {}
    if not assignment_ids:
        return out
    rows = await ctx.db.execute(
        select(AssignmentEvent.assignment_id, AssignmentEvent.details)
        .where(
            AssignmentEvent.assignment_id.in_(assignment_ids),
            AssignmentEvent.event == "deadline_extended",
        )
        .order_by(AssignmentEvent.created_at)
    )
    for aid, details in rows:
        raw = (details or {}).get("from")
        if aid not in out and isinstance(raw, str):
            try:
                out[aid] = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            except ValueError:
                continue
    return out


def _dash_assignment(item: dict[str, Any], extended: bool) -> DashAssignment:
    return DashAssignment(**item, extended=extended)


# ----------------------------------------------------------------------------- student
@router.get(
    "/learn/dashboard",
    response_model=Envelope[StudentDashboardOut],
    summary="Student academic dashboard: courses, progress and assignments",
)
async def student_dashboard(
    ctx: AuthContext = Depends(require_permission(P.LMS_LEARNING_ACCESS)),
) -> dict[str, Any]:
    student_id = await active_student_id(ctx)
    now = _now()
    if student_id is None:  # not an active student: an empty, valid dashboard
        return ok(
            StudentDashboardOut(
                courses=StudentCourseStats(
                    enrolled=0, not_started=0, in_progress=0, completed=0, overall_percent=0
                ),
                assignments=StudentAssignmentStats(
                    total=0,
                    not_started=0,
                    pending=0,
                    submitted=0,
                    under_review=0,
                    awaiting_evaluation=0,
                    evaluated=0,
                    overdue=0,
                    closed=0,
                ),
                recent_courses=[],
                upcoming=[],
                overdue=[],
                awaiting_evaluation=[],
                recent_results=[],
            )
        )

    cards, _ = await _course_cards(ctx, student_id, await _visible_courses(ctx, student_id))
    by = {
        s: [c for c in cards if c.status == s] for s in ("not_started", "in_progress", "completed")
    }
    total_l = sum(c.total_lessons for c in cards)
    done_l = sum(c.completed_lessons for c in cards)

    def dash_course(c: Any) -> DashCourse:
        return DashCourse(
            id=c.id,
            code=c.code,
            title=c.title,
            status=c.status,
            progress_percent=c.progress_percent,
            completed_lessons=c.completed_lessons,
            total_lessons=c.total_lessons,
            next_lesson_id=c.next_lesson_id,
            last_lesson_id=c.last_lesson_id,
            last_accessed_at=c.last_accessed_at,
        )

    touched = sorted(
        (c for c in cards if c.last_accessed_at is not None),
        key=lambda c: c.last_accessed_at,
        reverse=True,
    )
    resumable = [c for c in touched if c.status == "in_progress" and c.next_lesson_id]
    fresh = [c for c in cards if c.status == "not_started" and c.next_lesson_id]
    cont = (resumable or fresh or [None])[0]

    items = await learner_items(ctx, student_id, now)
    counts = {
        k: 0 for k in ("not_started", "submitted", "under_review", "evaluated", "overdue", "closed")
    }
    for i in items:
        counts[i["status"]] = counts.get(i["status"], 0) + 1
    extended = await _extended_ids(ctx, [i["id"] for i in items if i["due_at"] is not None])

    def pick(pred: Any, key: Any = None, reverse: bool = False) -> list[DashAssignment]:
        rows = [i for i in items if pred(i)]
        if key:
            rows.sort(key=key, reverse=reverse)
        return [_dash_assignment(i, i["id"] in extended) for i in rows[:LIST_LIMIT]]

    upcoming = pick(
        lambda i: (
            i["status"] == "not_started"
            and i["lifecycle"] == "published"
            and i["due_at"] is not None
            and i["due_at"] >= now
        ),
        key=lambda i: i["due_at"],
    )
    open_items = [
        i
        for i in items
        if i["status"] == "not_started"
        and i["lifecycle"] == "published"
        and i["due_at"] is not None
        and i["due_at"] >= now
    ]
    awaiting = pick(
        lambda i: i["status"] in ("submitted", "under_review"),
        key=lambda i: i["last_submitted_at"] or now,
        reverse=True,
    )
    overdue = pick(
        lambda i: i["status"] == "overdue", key=lambda i: i["due_at"] or now, reverse=True
    )

    results = (
        await ctx.db.execute(
            select(AssignmentSubmission, Assignment, Course.title)
            .join(Assignment, Assignment.id == AssignmentSubmission.assignment_id)
            .join(Course, Course.id == Assignment.course_id)
            .where(
                AssignmentSubmission.student_id == student_id,
                AssignmentSubmission.status == "evaluated",
                learner_visible(now),
                Course.id.in_([c.id for c in cards] or [uuid.UUID(int=0)]),
            )
            .order_by(AssignmentSubmission.evaluated_at.desc().nulls_last())
            .limit(40)
        )
    ).all()
    seen: set[uuid.UUID] = set()
    recent: list[DashResult] = []
    for sub, a, course_title in results:  # latest attempt per assignment only
        if a.id in seen:
            continue
        seen.add(a.id)
        recent.append(
            DashResult(
                assignment_id=a.id,
                title=a.title,
                course_title=course_title,
                marks=float(sub.marks) if sub.marks is not None else None,
                max_marks=float(a.max_marks),
                evaluated_at=sub.evaluated_at,
            )
        )
        if len(recent) == LIST_LIMIT:
            break

    stats = StudentAssignmentStats(
        total=len(items),
        not_started=counts["not_started"],
        pending=counts["not_started"] + counts["overdue"],
        submitted=counts["submitted"],
        under_review=counts["under_review"],
        awaiting_evaluation=counts["submitted"] + counts["under_review"],
        evaluated=counts["evaluated"],
        overdue=counts["overdue"],
        closed=counts["closed"],
    )
    return ok(
        StudentDashboardOut(
            courses=StudentCourseStats(
                enrolled=len(cards),
                not_started=len(by["not_started"]),
                in_progress=len(by["in_progress"]),
                completed=len(by["completed"]),
                overall_percent=round(100 * done_l / total_l) if total_l else 0,
            ),
            assignments=stats,
            continue_learning=dash_course(cont) if cont else None,
            recent_courses=[dash_course(c) for c in touched[:4]],
            upcoming=upcoming,
            overdue=overdue,
            awaiting_evaluation=awaiting,
            recent_results=recent,
            next_deadline_at=min((i["due_at"] for i in open_items), default=None),
        )
    )


@router.get(
    "/learn/calendar",
    response_model=Envelope[list[CalendarEvent]],
    summary="My coursework calendar: publication, deadlines, closures, submissions and results",
)
async def student_calendar(
    start: datetime = Query(alias="from"),
    end: datetime = Query(alias="to"),
    ctx: AuthContext = Depends(require_permission(P.LMS_LEARNING_ACCESS)),
) -> dict[str, Any]:
    start, end = _window(start, end)
    student_id = await active_student_id(ctx)
    if student_id is None:
        return ok([])
    now = _now()
    base = (
        select(Assignment, Course.title)
        .join(Course, Course.id == Assignment.course_id)
        .where(
            learner_visible(now),
            Course.status == "published",
            Course.id.in_(assigned_course_ids(student_id)),
        )
    )
    in_window = or_(
        _in(Assignment.due_at, start, end),
        _in(Assignment.published_at, start, end),
        _in(Assignment.publish_at, start, end),
        _in(Assignment.closed_at, start, end),
    )
    rows = (await ctx.db.execute(base.where(in_window))).all()

    # The student's own submissions/results in the window (assignments may be outside it).
    subs = (
        await ctx.db.execute(
            select(AssignmentSubmission, Assignment, Course.title)
            .join(Assignment, Assignment.id == AssignmentSubmission.assignment_id)
            .join(Course, Course.id == Assignment.course_id)
            .where(
                AssignmentSubmission.student_id == student_id,
                or_(
                    _in(AssignmentSubmission.submitted_at, start, end),
                    and_(
                        AssignmentSubmission.status == "evaluated",
                        _in(AssignmentSubmission.evaluated_at, start, end),
                    ),
                ),
                learner_visible(now),
                Course.status == "published",
                Course.id.in_(assigned_course_ids(student_id)),
            )
        )
    ).all()

    ids = list({a.id for a, _ in rows} | {a.id for _, a, _ in subs})
    latest, _ = await _latest(ctx, ids, [student_id])
    extended = await _extended_ids(ctx, ids)
    original = await _original_due(ctx, ids)

    def state(a: Assignment) -> str:
        sub = latest.get((a.id, student_id))
        if sub is not None:
            return sub.status
        if effective_status(a, now) == "closed":
            return "closed"
        return "overdue" if a.due_at is not None and now > a.due_at else "not_started"

    events: list[CalendarEvent] = []

    def add(kind: str, at: datetime | None, a: Assignment, course_title: str, **kw: Any) -> None:
        if at is None or not (start <= at < end):
            return
        events.append(
            CalendarEvent(
                id=f"{kind}:{a.id}:{kw.pop('suffix', '')}",
                kind=kind,
                at=at,
                title=a.title,
                course_id=a.course_id,
                course_title=course_title,
                assignment_id=a.id,
                status=state(a),
                max_marks=float(a.max_marks),
                **kw,
            )
        )

    for a, course_title in rows:
        add("published", a.published_at or a.publish_at, a, course_title)
        add(
            "deadline",
            a.due_at,
            a,
            course_title,
            extended=a.id in extended,
            original_due_at=original.get(a.id),
        )
        if effective_status(a, now) == "closed":
            add("closed", a.closed_at, a, course_title)
    for sub, a, course_title in subs:
        add("submitted", sub.submitted_at, a, course_title, suffix=str(sub.attempt_no))
        if sub.status == "evaluated":
            add(
                "evaluated",
                sub.evaluated_at,
                a,
                course_title,
                suffix=str(sub.attempt_no),
                marks=float(sub.marks) if sub.marks is not None else None,
            )
    events.sort(key=lambda e: (e.at, e.kind))
    return ok(events)


# ----------------------------------------------------------------------------- staff
async def _scoped_courses(ctx: AuthContext) -> list[Course]:
    flt = await ctx.authz.scope_filter(P.COURSE_VIEW)
    stmt = apply_course_scope(select(Course), flt).order_by(Course.title, Course.id)
    return list((await ctx.db.execute(stmt)).scalars())


@router.get(
    "/coursework/dashboard",
    response_model=Envelope[StaffDashboardOut],
    summary="Academic operations overview for the courses and students you may see",
)
async def staff_dashboard(
    ctx: AuthContext = Depends(require_permission(P.COURSE_VIEW)),
) -> dict[str, Any]:
    now = _now()
    courses = await _scoped_courses(ctx)
    published = [c for c in courses if c.status == "published"]
    analysed = published[:MAX_STAFF_COURSES]
    by_id = {c.id: c for c in analysed}

    assignments = list(
        (
            await ctx.db.execute(
                select(Assignment).where(
                    Assignment.course_id.in_(list(by_id) or [uuid.UUID(int=0)]),
                    Assignment.status.in_(
                        ("scheduled", "published", "closed")
                    ),  # not draft/archived
                )
            )
        ).scalars()
    )
    cohorts: dict[uuid.UUID, list[uuid.UUID]] = {}
    cohort_rows: dict[uuid.UUID, list[Any]] = {}
    for c in analysed:  # same scope-aware cohort as the course progress / submissions pages
        rows = await _cohort(ctx, c)
        cohort_rows[c.id] = rows
        cohorts[c.id] = [r[0] for r in rows]
    everyone = {sid for ids in cohorts.values() for sid in ids}
    latest, _ = await _latest(ctx, [a.id for a in assignments], list(everyone))
    extended = await _extended_ids(ctx, [a.id for a in assignments])

    active = [a for a in assignments if effective_status(a, now) == "published"]
    stats_by = {a.id: stats_for(a.id, cohorts[a.course_id], latest) for a in assignments}
    eligible = {sid for a in active for sid in cohorts[a.course_id]}

    def deadline(a: Assignment) -> StaffDeadline:
        st = stats_by[a.id]
        return StaffDeadline(
            assignment_id=a.id,
            course_id=a.course_id,
            course_title=by_id[a.course_id].title,
            title=a.title,
            due_at=a.due_at,
            extended=a.id in extended,
            enrolled=st["enrolled"],
            submitted=st["submitted"],
            pending_evaluation=st["pending_evaluation"],
        )

    upcoming = sorted((a for a in active if a.due_at and a.due_at >= now), key=lambda a: a.due_at)
    needing = sorted(
        (
            a
            for a in assignments
            if effective_status(a, now) in ("published", "closed")
            and stats_by[a.id]["pending_evaluation"] > 0
            and a.due_at is not None
        ),
        key=lambda a: a.due_at,
    )

    completion: list[CourseCompletion] = []
    for c in sorted(analysed, key=lambda c: -len(cohorts[c.id]))[:MAX_COMPLETION_ROWS]:
        if not cohorts[c.id]:
            continue
        progress = [p for p, _ in await _compute(ctx, c, cohort_rows[c.id])]
        n = {
            s: sum(1 for p in progress if p.status == s)
            for s in ("not_started", "in_progress", "completed")
        }
        completion.append(
            CourseCompletion(
                course_id=c.id,
                code=c.code,
                title=c.title,
                enrolled=len(progress),
                not_started=n["not_started"],
                in_progress=n["in_progress"],
                completed=n["completed"],
                completion_percent=round(100 * n["completed"] / len(progress)),
            )
        )

    live = [a for a in assignments if effective_status(a, now) in ("published", "closed")]
    return ok(
        StaffDashboardOut(
            stats=StaffStats(
                courses_in_scope=len(courses),
                published_courses=len(published),
                active_assignments=len(active),
                scheduled_assignments=sum(
                    1 for a in assignments if effective_status(a, now) == "scheduled"
                ),
                eligible_students=len(eligible),
                pending_submissions=sum(
                    stats_by[a.id]["enrolled"] - stats_by[a.id]["submitted"] for a in active
                ),
                awaiting_evaluation=sum(stats_by[a.id]["pending_evaluation"] for a in live),
                evaluated=sum(stats_by[a.id]["evaluated"] for a in live),
                late_submissions=sum(stats_by[a.id]["late"] for a in live),
            ),
            upcoming_deadlines=[deadline(a) for a in upcoming[:8]],
            needs_evaluation=[deadline(a) for a in needing[:LIST_LIMIT]],
            course_completion=completion,
            truncated=len(published) > MAX_STAFF_COURSES,
        )
    )


@router.get(
    "/coursework/calendar",
    response_model=Envelope[list[CalendarEvent]],
    summary="Assignment calendar for the courses you may see (no student-level data)",
)
async def staff_calendar(
    start: datetime = Query(alias="from"),
    end: datetime = Query(alias="to"),
    ctx: AuthContext = Depends(require_permission(P.COURSE_VIEW)),
) -> dict[str, Any]:
    start, end = _window(start, end)
    now = _now()
    flt = await ctx.authz.scope_filter(P.COURSE_VIEW)
    course_ids = apply_course_scope(select(Course.id), flt)
    rows = (
        await ctx.db.execute(
            select(Assignment, Course.title)
            .join(Course, Course.id == Assignment.course_id)
            .where(
                Course.id.in_(course_ids),
                Assignment.status.in_(("scheduled", "published", "closed")),
                or_(
                    _in(Assignment.due_at, start, end),
                    _in(Assignment.published_at, start, end),
                    _in(Assignment.publish_at, start, end),
                    _in(Assignment.closed_at, start, end),
                ),
            )
        )
    ).all()
    ids = [a.id for a, _ in rows]
    extended = await _extended_ids(ctx, ids)
    original = await _original_due(ctx, ids)
    events: list[CalendarEvent] = []

    def add(kind: str, at: datetime | None, a: Assignment, course_title: str, **kw: Any) -> None:
        if at is None or not (start <= at < end):
            return
        events.append(
            CalendarEvent(
                id=f"{kind}:{a.id}",
                kind=kind,
                at=at,
                title=a.title,
                course_id=a.course_id,
                course_title=course_title,
                assignment_id=a.id,
                status=effective_status(a, now),
                max_marks=float(a.max_marks),
                **kw,
            )
        )

    for a, course_title in rows:
        life = effective_status(a, now)
        if life == "scheduled":
            add("scheduled", a.publish_at, a, course_title)
        else:
            add("published", a.published_at or a.publish_at, a, course_title)
        add(
            "deadline",
            a.due_at,
            a,
            course_title,
            extended=a.id in extended,
            original_due_at=original.get(a.id),
        )
        if life == "closed":
            add("closed", a.closed_at, a, course_title)
    events.sort(key=lambda e: (e.at, e.kind))
    return ok(events)
