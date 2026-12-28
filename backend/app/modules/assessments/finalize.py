"""Ending an attempt: auto-grade the objective answers and record the result.

SERVER-SIDE ONLY. This is the one place (with ``review.py``) that reads answer keys; no learner route
imports it for its own output, and nothing here is ever returned to a learner except the totals.
Used by the submit route, the lazy "deadline passed" path and the ARQ expiry sweep, all with a
session that is already tenant-bound.
"""

import uuid
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.assessments.grading import grade
from app.modules.assessments.models import (
    Assessment,
    AssessmentAttempt,
    AttemptAnswer,
    AttemptGrade,
    QuestionKey,
)
from app.modules.assessments.proctor_log import log_event
from app.modules.assessments.proctor_rules import is_enabled

#: Seconds after ``deadline_at`` during which the last autosave / submit is still accepted.
GRACE_SECONDS = 5


def now() -> datetime:
    return datetime.now(UTC)


def paper_questions(paper: dict[str, Any]) -> list[dict[str, Any]]:
    return [q for s in paper["sections"] for q in s["questions"]]


async def finalize_attempt(
    db: AsyncSession, attempt: AssessmentAttempt, *, reason: str, at: datetime | None = None
) -> AssessmentAttempt:
    """Grade and close an in-progress attempt (caller holds the row lock and commits)."""
    if attempt.status != "in_progress":
        return attempt
    assessment = (
        await db.execute(select(Assessment).where(Assessment.id == attempt.assessment_id))
    ).scalar_one()
    questions = paper_questions(attempt.paper)
    version_ids = [uuid.UUID(q["versionId"]) for q in questions]
    keys = {
        k.question_version_id: k.key
        for k in (
            await db.execute(
                select(QuestionKey).where(QuestionKey.question_version_id.in_(version_ids))
            )
        ).scalars()
    }
    answers = {
        a.question_version_id: a.answer
        for a in (
            await db.execute(select(AttemptAnswer).where(AttemptAnswer.attempt_id == attempt.id))
        ).scalars()
    }
    negative = float(assessment.negative_marking)
    total = Decimal("0")
    maximum = Decimal("0")
    pending = 0
    for q in questions:
        vid = uuid.UUID(q["versionId"])
        marks = float(q["marks"])
        g = grade(q["qtype"], keys.get(vid, {}), answers.get(vid), marks, negative)
        maximum += Decimal(str(marks))
        total += Decimal(str(g.marks))
        if g.status == "pending_manual":
            pending += 1
        values = {
            "tenant_id": attempt.tenant_id,
            "attempt_id": attempt.id,
            "question_version_id": vid,
            "marks": Decimal(str(g.marks)),
            "max_marks": Decimal(str(marks)),
            "is_correct": g.correct,
            "grader_kind": "auto",
            "status": "final" if g.status == "auto" else "pending_manual",
        }
        await db.execute(
            insert(AttemptGrade)
            .values(**values)
            .on_conflict_do_update(
                index_elements=["tenant_id", "attempt_id", "question_version_id"],
                set_={k: values[k] for k in ("marks", "is_correct", "status")},
            )
        )
    if total < 0:
        total = Decimal("0")
    attempt.score = total
    attempt.total_marks = maximum
    attempt.pending_manual = pending
    pass_percent = assessment.pass_percent
    attempt.passed = (
        None
        if pending or pass_percent is None or maximum == 0
        else bool(total * 100 >= pass_percent * maximum)
    )
    attempt.submitted_at = at or now()
    attempt.submit_reason = reason
    if reason == "violations":
        attempt.status = "terminated"
    else:
        attempt.status = (
            "graded" if pending == 0 else ("auto_submitted" if reason == "time_up" else "submitted")
        )
    if is_enabled(assessment.proctoring or {}):
        log_event(
            db,
            attempt,
            "attempt_ended",
            detail={
                "reason": reason,
                "status": attempt.status,
                "violations": attempt.violation_count,
            },
        )
    await db.flush()
    return attempt
