"""Calendar feeds for assessments (Phase 5), kept apart from the assignment calendar.

* Student ``GET /learn/assessment-calendar``: the opening and closing of assessments offered to me, and the
  result of each of my finished attempts (only the figures the result page already shows).
* Staff ``GET /assessment-calendar``: opening and closing of published/closed assessments in the courses the
  caller may see (and standalone ones). No per-student data.

The frontend merges these into the existing calendar through its ``extra`` hook.
"""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import and_, or_, select

from app.authz.context import AuthContext
from app.authz.dependencies import require_permission
from app.authz.permissions import P
from app.core.responses import Envelope, ok
from app.core.schemas import CamelModel
from app.modules.assessments.learner import _audience_ids, _student
from app.modules.assessments.models import Assessment, AssessmentAttempt
from app.modules.lms.dashboard import _scoped_courses
from app.modules.lms.models import Course

router = APIRouter(tags=["assessments-calendar"])
_MAX_WINDOW = timedelta(days=100)


class AssessmentCalendarEvent(CamelModel):
    id: str
    kind: str  # assessment_opens | assessment_closes | assessment_result
    at: datetime
    title: str
    course_id: uuid.UUID | None
    course_title: str | None
    assessment_id: uuid.UUID
    attempt_id: uuid.UUID | None = None
    status: str | None = None
    marks: float | None = None
    max_marks: float | None = None


def _window(start: datetime, end: datetime) -> tuple[datetime, datetime]:
    if start.tzinfo is None:
        start = start.replace(tzinfo=UTC)
    if end.tzinfo is None:
        end = end.replace(tzinfo=UTC)
    if end <= start:
        end = start + timedelta(days=1)
    return start, min(end, start + _MAX_WINDOW)


def _between(col: Any, start: datetime, end: datetime) -> Any:
    return and_(col.is_not(None), col >= start, col < end)


def _dates(
    a: Assessment, course_title: str | None, start: datetime, end: datetime
) -> list[AssessmentCalendarEvent]:
    out: list[AssessmentCalendarEvent] = []
    for kind, at in (("assessment_opens", a.open_at), ("assessment_closes", a.close_at)):
        if at is not None and start <= at < end:
            out.append(
                AssessmentCalendarEvent(
                    id=f"{kind}:{a.id}",
                    kind=kind,
                    at=at,
                    title=a.title,
                    course_id=a.course_id,
                    course_title=course_title,
                    assessment_id=a.id,
                    status=a.status,
                )
            )
    return out


@router.get(
    "/learn/assessment-calendar",
    response_model=Envelope[list[AssessmentCalendarEvent]],
    summary="My assessment dates and results",
)
async def student_feed(
    start: datetime = Query(alias="from"),
    end: datetime = Query(alias="to"),
    ctx: AuthContext = Depends(require_permission(P.ASSESSMENT_ATTEMPT)),
) -> dict[str, Any]:
    start, end = _window(start, end)
    sid = await _student(ctx)
    rows = (
        await ctx.db.execute(
            select(Assessment, Course.title)
            .outerjoin(Course, Course.id == Assessment.course_id)
            .where(
                Assessment.status.in_(("published", "closed")),
                Assessment.id.in_(_audience_ids(sid)),
                or_(
                    _between(Assessment.open_at, start, end),
                    _between(Assessment.close_at, start, end),
                ),
            )
            .limit(500)
        )
    ).all()
    events = [e for a, t in rows for e in _dates(a, t, start, end)]
    mine = (
        await ctx.db.execute(
            select(AssessmentAttempt, Assessment, Course.title)
            .join(Assessment, Assessment.id == AssessmentAttempt.assessment_id)
            .outerjoin(Course, Course.id == Assessment.course_id)
            .where(
                AssessmentAttempt.student_id == sid,
                AssessmentAttempt.status.in_(
                    ("graded", "terminated", "submitted", "auto_submitted")
                ),
                AssessmentAttempt.pending_manual == 0,
                _between(AssessmentAttempt.submitted_at, start, end),
            )
            .limit(500)
        )
    ).all()
    for at, a, title in mine:
        when = at.graded_at or at.submitted_at
        if when is None or not (start <= when < end):
            continue
        events.append(
            AssessmentCalendarEvent(
                id=f"assessment_result:{at.id}",
                kind="assessment_result",
                at=when,
                title=a.title,
                course_id=a.course_id,
                course_title=title,
                assessment_id=a.id,
                attempt_id=at.id,
                status=at.status,
                marks=float(at.score) if at.score is not None else None,
                max_marks=float(at.total_marks),
            )
        )
    events.sort(key=lambda e: (e.at, e.kind))
    return ok(events)


@router.get(
    "/assessment-calendar",
    response_model=Envelope[list[AssessmentCalendarEvent]],
    summary="Assessment opening and closing dates for the courses I may see",
)
async def staff_feed(
    start: datetime = Query(alias="from"),
    end: datetime = Query(alias="to"),
    ctx: AuthContext = Depends(require_permission(P.ASSESSMENT_READ)),
) -> dict[str, Any]:
    start, end = _window(start, end)
    course_ids = [c.id for c in await _scoped_courses(ctx)]
    rows = (
        await ctx.db.execute(
            select(Assessment, Course.title)
            .outerjoin(Course, Course.id == Assessment.course_id)
            .where(
                Assessment.status.in_(("published", "closed")),
                or_(Assessment.course_id.is_(None), Assessment.course_id.in_(course_ids)),
                or_(
                    _between(Assessment.open_at, start, end),
                    _between(Assessment.close_at, start, end),
                ),
            )
            .limit(1000)
        )
    ).all()
    events = [e for a, t in rows for e in _dates(a, t, start, end)]
    events.sort(key=lambda e: (e.at, e.kind))
    return ok(events)
