"""The post-attempt review: what a student may see after finishing, decided by ``review_policy``.

This is the ONLY learner-facing code that reads answer keys / explanations, and it is only called
for a FINISHED attempt whose review stage has opened (``review_open``). Until then the learner gets
totals only.
"""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.assessments.finalize import paper_questions
from app.modules.assessments.models import (
    Assessment,
    AssessmentAttempt,
    AttemptAnswer,
    AttemptGrade,
    QuestionKey,
    QuestionOption,
    QuestionVersion,
)


def review_open(a: Assessment, attempt: AssessmentAttempt, now: datetime) -> bool:
    """May this finished attempt's questions, answers and keys be shown?"""
    if attempt.status == "in_progress":
        return False
    if a.review_policy == "immediately":
        return True
    if a.review_policy == "after_deadline":
        if a.close_at is not None:
            return now >= a.close_at
        return a.status in ("closed", "archived")
    return False  # score_only


def _show_key(qtype: str, key: dict[str, Any]) -> dict[str, Any]:
    if qtype in ("single_mcq", "true_false", "multi_mcq"):
        return {"correct": key.get("correct", [])}
    if qtype in ("fill_blank", "short_answer"):
        return {"answers": key.get("answers", [])}
    return {}


async def build_review(db: AsyncSession, attempt: AssessmentAttempt) -> list[dict[str, Any]]:
    questions = paper_questions(attempt.paper)
    ids = [uuid.UUID(q["versionId"]) for q in questions]
    versions = {
        v.id: v
        for v in (
            await db.execute(select(QuestionVersion).where(QuestionVersion.id.in_(ids)))
        ).scalars()
    }
    options: dict[uuid.UUID, dict[int, str]] = {}
    for o in (
        await db.execute(select(QuestionOption).where(QuestionOption.question_version_id.in_(ids)))
    ).scalars():
        options.setdefault(o.question_version_id, {})[o.position] = o.text
    keys = {
        k.question_version_id: k
        for k in (
            await db.execute(select(QuestionKey).where(QuestionKey.question_version_id.in_(ids)))
        ).scalars()
    }
    answers = {
        a.question_version_id: a.answer
        for a in (
            await db.execute(select(AttemptAnswer).where(AttemptAnswer.attempt_id == attempt.id))
        ).scalars()
    }
    grades = {
        g.question_version_id: g
        for g in (
            await db.execute(select(AttemptGrade).where(AttemptGrade.attempt_id == attempt.id))
        ).scalars()
    }
    out: list[dict[str, Any]] = []
    for s in attempt.paper["sections"]:
        for q in s["questions"]:
            vid = uuid.UUID(q["versionId"])
            v = versions[vid]
            k = keys.get(vid)
            g = grades.get(vid)
            opts = options.get(vid, {})
            out.append(
                {
                    "questionId": q["versionId"],
                    "section": s["title"],
                    "qtype": v.qtype,
                    "stem": v.stem,
                    "passage": v.passage,
                    "options": [
                        {"position": p, "text": opts[p]} for p in q["optionOrder"] if p in opts
                    ],
                    "yourAnswer": answers.get(vid, {}),
                    "correctAnswer": _show_key(v.qtype, k.key) if k else {},
                    "explanation": k.explanation if k else None,
                    "marks": float(g.marks) if g else 0.0,
                    "maxMarks": float(q["marks"]),
                    "isCorrect": g.is_correct if g else None,
                    "pendingManual": bool(g and g.status == "pending_manual"),
                }
            )
    return out
