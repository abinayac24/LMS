"""My Progress, assessment part (Phase 5): the student's own results next to lessons and assignments.

``GET /learn/assessment-progress`` returns one row per assessment the student has finished at least one
attempt of (best scored attempt, latest attempt id) plus summary figures. Only numbers the result page
already shows; no question content, no keys.
"""

import uuid
from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy import select

from app.authz.context import AuthContext
from app.authz.dependencies import require_permission
from app.authz.permissions import P
from app.core.responses import Envelope, ok
from app.core.schemas import CamelModel
from app.modules.assessments import attempt_rules as rules
from app.modules.assessments.learner import _audience_ids, _student
from app.modules.assessments.models import Assessment, AssessmentAttempt
from app.modules.lms.models import Course

router = APIRouter(tags=["assessments-progress"])
_DONE = ("submitted", "auto_submitted", "graded", "terminated")


class ProgressItem(CamelModel):
    assessment_id: uuid.UUID
    title: str
    atype: str
    course_id: uuid.UUID | None
    course_title: str | None
    attempts: int
    latest_attempt_id: uuid.UUID
    latest_status: str
    best_score: float | None
    total_marks: float
    best_percent: float | None
    passed: bool | None
    pending_manual: int
    last_submitted_at: str | None


class ProgressSummary(CamelModel):
    offered: int
    attempted: int
    not_attempted: int
    passed: int
    failed: int
    awaiting_grading: int
    average_percent: float | None


class AssessmentProgressOut(CamelModel):
    summary: ProgressSummary
    items: list[ProgressItem]


@router.get(
    "/learn/assessment-progress",
    response_model=Envelope[AssessmentProgressOut],
    summary="My assessment results: best score per assessment and summary figures",
)
async def my_progress(
    ctx: AuthContext = Depends(require_permission(P.ASSESSMENT_ATTEMPT)),
) -> dict[str, Any]:
    sid = await _student(ctx)
    offered = list(
        (
            await ctx.db.execute(
                select(Assessment.id).where(
                    Assessment.status.in_(("published", "closed")),
                    Assessment.id.in_(_audience_ids(sid)),
                )
            )
        ).scalars()
    )
    rows = (
        await ctx.db.execute(
            select(AssessmentAttempt, Assessment, Course.title)
            .join(Assessment, Assessment.id == AssessmentAttempt.assessment_id)
            .outerjoin(Course, Course.id == Assessment.course_id)
            .where(AssessmentAttempt.student_id == sid, AssessmentAttempt.status.in_(_DONE))
            .order_by(AssessmentAttempt.submitted_at.asc().nulls_last(), AssessmentAttempt.id)
            .limit(2000)
        )
    ).all()
    grouped: dict[uuid.UUID, list[tuple[AssessmentAttempt, Assessment, str | None]]] = {}
    for at, a, ctitle in rows:
        grouped.setdefault(a.id, []).append((at, a, ctitle))
    items: list[ProgressItem] = []
    for tries in grouped.values():
        a, ctitle = tries[0][1], tries[0][2]
        latest = tries[-1][0]
        scored = [t[0] for t in tries if t[0].pending_manual == 0 and t[0].score is not None]
        best = max(
            scored, key=lambda t: float(t.score or 0) / (float(t.total_marks) or 1), default=None
        )
        items.append(
            ProgressItem(
                assessment_id=a.id,
                title=a.title,
                atype=a.atype,
                course_id=a.course_id,
                course_title=ctitle,
                attempts=len(tries),
                latest_attempt_id=latest.id,
                latest_status=latest.status,
                best_score=float(best.score) if best and best.score is not None else None,
                total_marks=float(best.total_marks if best else latest.total_marks),
                best_percent=(
                    rules.percent(float(best.score), float(best.total_marks))
                    if best and best.score is not None
                    else None
                ),
                passed=any(t[0].passed for t in tries)
                if any(t[0].passed is not None for t in tries)
                else None,
                pending_manual=sum(t[0].pending_manual for t in tries),
                last_submitted_at=(
                    latest.submitted_at.isoformat() if latest.submitted_at else None
                ),
            )
        )
    items.sort(key=lambda i: i.last_submitted_at or "", reverse=True)
    pct = [i.best_percent for i in items if i.best_percent is not None]
    return ok(
        AssessmentProgressOut(
            summary=ProgressSummary(
                offered=len(offered),
                attempted=len(items),
                not_attempted=len([o for o in offered if o not in grouped]),
                passed=sum(1 for i in items if i.passed is True),
                failed=sum(1 for i in items if i.passed is False),
                awaiting_grading=sum(1 for i in items if i.pending_manual > 0),
                average_percent=round(sum(pct) / len(pct), 1) if pct else None,
            ),
            items=items,
        )
    )
