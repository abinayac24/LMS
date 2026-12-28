"""Manual grading and the gradebook (Phase 5), staff side.

* Queue: finished attempts that still have descriptive answers waiting for a human.
* Grade sheet: one attempt's questions, the student's answers, current marks, feedback and history.
* ``PUT .../grades/{questionVersionId}``: set marks + feedback for a DESCRIPTIVE answer (first grading or
  a regrade). Every action appends a row to ``attempt_grade_history``; nothing is overwritten silently.
* Gradebook: one row per attempt with score / percent / pass, summary figures and a CSV export.

Reads need ``assessment.read``; writes need ``assessment.manage``. Course scope is applied through the
authoring ``_get``. Objective answers can never be edited here (they are auto-graded).
"""

import csv
import io
import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from fastapi import APIRouter, Depends, Response
from pydantic import Field
from sqlalchemy import select

from app.authz.context import AuthContext
from app.authz.dependencies import require_permission
from app.authz.permissions import P
from app.core.errors import ConflictError, NotFoundError, ValidationFailedError
from app.core.responses import Envelope, ok
from app.core.schemas import CamelModel, StrictRequest
from app.modules.assessments import attempt_rules as rules
from app.modules.assessments.authoring import _get
from app.modules.assessments.finalize import now, paper_questions
from app.modules.assessments.models import (
    Assessment,
    AssessmentAttempt,
    AttemptGrade,
    AttemptGradeHistory,
)
from app.modules.assessments.review import build_review
from app.modules.crud.export import csv_cell
from app.modules.crud.ratelimit import write_rate_limit
from app.modules.crud.toolkit import audit
from app.modules.identity.models import User
from app.modules.people.models import StudentProfile

router = APIRouter(tags=["assessments-grading"])
_READ = P.ASSESSMENT_READ
_MANAGE = P.ASSESSMENT_MANAGE
_FINISHED = ("submitted", "auto_submitted", "graded", "terminated")
MAX_FEEDBACK = 4000


# ----------------------------------------------------------------------------- schemas
class GradeIn(StrictRequest):
    marks: float = Field(ge=0, le=100000)
    feedback: str | None = Field(default=None, max_length=MAX_FEEDBACK)


class AttemptRow(CamelModel):
    attempt_id: uuid.UUID
    student_id: uuid.UUID
    student_name: str
    enrollment_no: str
    attempt_no: int
    status: str
    submit_reason: str | None
    submitted_at: str | None
    graded_at: str | None
    score: float | None
    total_marks: float
    percent: float | None
    passed: bool | None
    pending_manual: int
    violation_count: int


class GradebookSummary(CamelModel):
    attempts: int
    pending_grading: int
    graded: int
    average_percent: float | None
    pass_rate: float | None
    highest_percent: float | None
    lowest_percent: float | None


class GradebookOut(CamelModel):
    assessment_id: uuid.UUID
    title: str
    pass_percent: float | None
    summary: GradebookSummary
    rows: list[AttemptRow]


class HistoryRow(CamelModel):
    old_marks: float | None
    new_marks: float
    feedback: str | None
    graded_by: str | None
    at: str


class SheetQuestion(CamelModel):
    question_id: str
    section: str
    qtype: str
    stem: str
    passage: str | None
    options: list[dict[str, Any]]
    your_answer: dict[str, Any]
    correct_answer: dict[str, Any]
    explanation: str | None
    marks: float
    max_marks: float
    is_correct: bool | None
    manual: bool
    status: str
    feedback: str | None
    graded_by: str | None
    history: list[HistoryRow]


class SheetOut(CamelModel):
    assessment_id: uuid.UUID
    title: str
    attempt: AttemptRow
    questions: list[SheetQuestion]


# ----------------------------------------------------------------------------- helpers
def _iso(v: datetime | None) -> str | None:
    return v.isoformat() if v else None


def _row(a: AssessmentAttempt, name: str, no: str) -> AttemptRow:
    score = float(a.score) if a.score is not None else None
    total = float(a.total_marks)
    return AttemptRow(
        attempt_id=a.id,
        student_id=a.student_id,
        student_name=name,
        enrollment_no=no,
        attempt_no=a.attempt_no,
        status=a.status,
        submit_reason=a.submit_reason,
        submitted_at=_iso(a.submitted_at),
        graded_at=_iso(a.graded_at),
        score=score,
        total_marks=total,
        percent=rules.percent(score, total),
        passed=a.passed,
        pending_manual=a.pending_manual,
        violation_count=a.violation_count,
    )


async def _rows(
    ctx: AuthContext,
    assessment_id: uuid.UUID,
    *,
    attempt_id: uuid.UUID | None = None,
    pending_only: bool = False,
) -> list[AttemptRow]:
    stmt = (
        select(AssessmentAttempt, User.full_name, StudentProfile.enrollment_no)
        .join(StudentProfile, StudentProfile.id == AssessmentAttempt.student_id)
        .join(User, User.id == StudentProfile.user_id)
        .where(
            AssessmentAttempt.assessment_id == assessment_id,
            AssessmentAttempt.status.in_(_FINISHED),
        )
        .order_by(AssessmentAttempt.submitted_at.asc().nulls_last(), AssessmentAttempt.id)
        .limit(2000)
    )
    if attempt_id is not None:
        stmt = stmt.where(AssessmentAttempt.id == attempt_id)
    if pending_only:
        stmt = stmt.where(AssessmentAttempt.pending_manual > 0)
    return [_row(a, n, e) for a, n, e in (await ctx.db.execute(stmt)).all()]


async def _attempt(
    ctx: AuthContext, assessment_id: uuid.UUID, attempt_id: uuid.UUID, *, lock: bool = False
) -> AssessmentAttempt:
    stmt = select(AssessmentAttempt).where(
        AssessmentAttempt.id == attempt_id, AssessmentAttempt.assessment_id == assessment_id
    )
    if lock:
        stmt = stmt.with_for_update()
    a = (await ctx.db.execute(stmt)).scalar_one_or_none()
    if a is None:
        raise NotFoundError("Attempt not found")
    return a


async def _names(ctx: AuthContext, ids: set[uuid.UUID]) -> dict[uuid.UUID, str]:
    if not ids:
        return {}
    got = (await ctx.db.execute(select(User.id, User.full_name).where(User.id.in_(ids)))).all()
    return {i: n for i, n in got}


def _pass(a: Assessment, score: Decimal, maximum: Decimal, pending: int) -> bool | None:
    if pending or a.pass_percent is None or maximum == 0:
        return None
    return bool(score * 100 >= a.pass_percent * maximum)


# ----------------------------------------------------------------------------- routes
@router.get(
    "/assessments/{assessment_id}/grading/queue",
    response_model=Envelope[list[AttemptRow]],
    summary="Finished attempts that still wait for manual grading",
)
async def queue(
    assessment_id: uuid.UUID, ctx: AuthContext = Depends(require_permission(_READ))
) -> dict[str, Any]:
    await _get(ctx, assessment_id)
    return ok(await _rows(ctx, assessment_id, pending_only=True))


@router.get(
    "/assessments/{assessment_id}/attempts/{attempt_id}/grading",
    response_model=Envelope[SheetOut],
    summary="One attempt's questions, answers, marks and regrade history",
)
async def sheet(
    assessment_id: uuid.UUID,
    attempt_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(_READ)),
) -> dict[str, Any]:
    a = await _get(ctx, assessment_id)
    attempt = await _attempt(ctx, assessment_id, attempt_id)
    if attempt.status not in _FINISHED:
        raise ConflictError("This attempt is still in progress", code="ATTEMPT_IN_PROGRESS")
    rows = await _rows(ctx, assessment_id, attempt_id=attempt_id)
    review = await build_review(ctx.db, attempt)
    grades = {
        g.question_version_id: g
        for g in (
            await ctx.db.execute(select(AttemptGrade).where(AttemptGrade.attempt_id == attempt_id))
        ).scalars()
    }
    history: dict[uuid.UUID, list[AttemptGradeHistory]] = {}
    for h in (
        await ctx.db.execute(
            select(AttemptGradeHistory)
            .where(AttemptGradeHistory.attempt_id == attempt_id)
            .order_by(AttemptGradeHistory.created_at, AttemptGradeHistory.id)
        )
    ).scalars():
        history.setdefault(h.question_version_id, []).append(h)
    names = await _names(
        ctx,
        {h.graded_by for hs in history.values() for h in hs if h.graded_by}
        | {g.graded_by for g in grades.values() if g.graded_by},
    )
    questions: list[SheetQuestion] = []
    for q in review:
        vid = uuid.UUID(q["questionId"])
        g = grades.get(vid)
        questions.append(
            SheetQuestion(
                question_id=q["questionId"],
                section=q["section"],
                qtype=q["qtype"],
                stem=q["stem"],
                passage=q["passage"],
                options=q["options"],
                your_answer=q["yourAnswer"],
                correct_answer=q["correctAnswer"],
                explanation=q["explanation"],
                marks=q["marks"],
                max_marks=q["maxMarks"],
                is_correct=q["isCorrect"],
                manual=q["qtype"] == "descriptive",
                status=g.status if g else "final",
                feedback=g.feedback if g else None,
                graded_by=names.get(g.graded_by) if g and g.graded_by else None,
                history=[
                    HistoryRow(
                        old_marks=float(h.old_marks) if h.old_marks is not None else None,
                        new_marks=float(h.new_marks),
                        feedback=h.feedback,
                        graded_by=names.get(h.graded_by) if h.graded_by else None,
                        at=h.created_at.isoformat(),
                    )
                    for h in history.get(vid, [])
                ],
            )
        )
    return ok(SheetOut(assessment_id=a.id, title=a.title, attempt=rows[0], questions=questions))


@router.put(
    "/assessments/{assessment_id}/attempts/{attempt_id}/grades/{question_version_id}",
    response_model=Envelope[AttemptRow],
    dependencies=[Depends(write_rate_limit)],
    summary="Grade (or regrade) one descriptive answer",
)
async def grade_answer(
    assessment_id: uuid.UUID,
    attempt_id: uuid.UUID,
    question_version_id: uuid.UUID,
    body: GradeIn,
    ctx: AuthContext = Depends(require_permission(_MANAGE)),
) -> dict[str, Any]:
    a = await _get(ctx, assessment_id)
    attempt = await _attempt(ctx, assessment_id, attempt_id, lock=True)
    if attempt.status not in _FINISHED:
        raise ConflictError("This attempt is still in progress", code="ATTEMPT_IN_PROGRESS")
    question = next(
        (q for q in paper_questions(attempt.paper) if q["versionId"] == str(question_version_id)),
        None,
    )
    if question is None:
        raise NotFoundError("Question not found in this attempt")
    if question["qtype"] != "descriptive":
        raise ConflictError(
            "Only descriptive answers are graded by hand; this one is scored automatically",
            code="NOT_MANUAL",
        )
    maximum = Decimal(str(question["marks"]))
    marks = Decimal(str(round(body.marks, 2)))
    if marks > maximum:
        raise ValidationFailedError(f"Marks cannot exceed {maximum} for this question")
    grade = (
        await ctx.db.execute(
            select(AttemptGrade)
            .where(
                AttemptGrade.attempt_id == attempt_id,
                AttemptGrade.question_version_id == question_version_id,
            )
            .with_for_update()
        )
    ).scalar_one_or_none()
    if grade is None:
        raise NotFoundError("Grade row not found")
    feedback = (body.feedback or "").strip() or None
    was_pending = grade.status == "pending_manual"
    ctx.db.add(
        AttemptGradeHistory(
            tenant_id=attempt.tenant_id,
            attempt_id=attempt_id,
            question_version_id=question_version_id,
            old_marks=None if was_pending else grade.marks,
            new_marks=marks,
            feedback=feedback,
            graded_by=ctx.user_id,
        )
    )
    grade.marks = marks
    grade.is_correct = marks >= maximum
    grade.grader_kind = "human"
    grade.status = "final"
    grade.feedback = feedback
    grade.graded_by = ctx.user_id
    grade.graded_at = now()
    grade.version += 1
    await ctx.db.flush()

    grades = list(
        (
            await ctx.db.execute(select(AttemptGrade).where(AttemptGrade.attempt_id == attempt_id))
        ).scalars()
    )
    total = sum((g.marks for g in grades), Decimal("0"))
    if total < 0:
        total = Decimal("0")
    pending = sum(1 for g in grades if g.status == "pending_manual")
    attempt.score = total
    attempt.pending_manual = pending
    attempt.passed = _pass(a, total, attempt.total_marks, pending)
    completed = pending == 0 and attempt.status in ("submitted", "auto_submitted")
    if completed:
        attempt.status = "graded"
        attempt.graded_at = now()
    await audit(
        ctx,
        "assessment.answer_graded",
        "assessment_attempt",
        attempt_id,
        {"regrade": not was_pending, "marks": float(marks), "pending": pending},
    )
    if completed:
        await audit(
            ctx,
            "assessment.attempt_graded",
            "assessment_attempt",
            attempt_id,
            {"assessmentId": str(assessment_id), "score": float(total)},
        )
    await ctx.db.commit()
    await ctx.db.refresh(attempt)
    return ok((await _rows(ctx, assessment_id, attempt_id=attempt_id))[0])


@router.get(
    "/assessments/{assessment_id}/gradebook",
    response_model=Envelope[GradebookOut],
    summary="Scores of every finished attempt, with summary figures",
)
async def gradebook(
    assessment_id: uuid.UUID, ctx: AuthContext = Depends(require_permission(_READ))
) -> dict[str, Any]:
    a = await _get(ctx, assessment_id)
    rows = await _rows(ctx, assessment_id)
    scored = [r.percent for r in rows if r.percent is not None and r.pending_manual == 0]
    decided = [r for r in rows if r.passed is not None]
    return ok(
        GradebookOut(
            assessment_id=a.id,
            title=a.title,
            pass_percent=float(a.pass_percent) if a.pass_percent is not None else None,
            summary=GradebookSummary(
                attempts=len(rows),
                pending_grading=sum(1 for r in rows if r.pending_manual > 0),
                graded=sum(1 for r in rows if r.pending_manual == 0),
                average_percent=round(sum(scored) / len(scored), 1) if scored else None,
                pass_rate=(
                    round(100 * sum(1 for r in decided if r.passed) / len(decided), 1)
                    if decided
                    else None
                ),
                highest_percent=max(scored) if scored else None,
                lowest_percent=min(scored) if scored else None,
            ),
            rows=rows,
        )
    )


@router.get(
    "/assessments/{assessment_id}/gradebook/export",
    summary="CSV of the gradebook",
)
async def gradebook_export(
    assessment_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(_READ)),
    _: None = Depends(write_rate_limit),
) -> Response:
    await ctx.authz.require(P.EXPORT_DATA)
    a = await _get(ctx, assessment_id)
    rows = await _rows(ctx, assessment_id)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(
        [
            "Student",
            "Enrollment no",
            "Attempt",
            "Status",
            "Score",
            "Total",
            "Percent",
            "Passed",
            "Waiting for grading",
            "Violations",
            "Submitted at",
        ]
    )
    for r in rows:
        w.writerow(
            [
                csv_cell(v)
                for v in (
                    r.student_name,
                    r.enrollment_no,
                    r.attempt_no,
                    r.status,
                    r.score,
                    r.total_marks,
                    r.percent,
                    r.passed,
                    r.pending_manual,
                    r.violation_count,
                    r.submitted_at,
                )
            ]
        )
    await audit(
        ctx,
        "assessment.gradebook.exported",
        "assessment",
        assessment_id,
        {"rows": len(rows)},
    )
    await ctx.db.commit()
    return Response(
        content=buf.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="gradebook-{str(a.id)[:8]}.csv"',
            "Cache-Control": "no-store",
        },
    )
