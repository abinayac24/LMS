"""Assessment analytics (Phase 7), staff side, read-only.

* ``GET /assessments/{id}/analytics``: score distribution, pass rate and an item analysis (difficulty,
  discrimination, how often each option was picked). Needs ``assessment.read``; course scope applies.
* ``GET /assessments/{id}/analytics/export``: the item analysis as CSV (formula-safe), needs export data.
* ``GET /question-banks/{id}/reuse``: how often each question of a bank has been used and how it performed.

Answer keys are read here (staff only) to mark the correct option; nothing in this file is reachable by a learner.
"""

import csv
import io
import uuid
from typing import Any

from fastapi import APIRouter, Depends, Response
from sqlalchemy import func, select

from app.authz.context import AuthContext
from app.authz.dependencies import require_permission
from app.authz.permissions import P
from app.core.errors import NotFoundError
from app.core.responses import Envelope, ok
from app.core.schemas import CamelModel
from app.modules.assessments import analytics_rules as rules
from app.modules.assessments.authoring import _get
from app.modules.assessments.grading import answered
from app.modules.assessments.models import (
    Assessment,
    AssessmentAttempt,
    AssessmentItem,
    AttemptAnswer,
    AttemptGrade,
    Question,
    QuestionBank,
    QuestionKey,
    QuestionOption,
    QuestionVersion,
)
from app.modules.crud.export import csv_cell
from app.modules.crud.ratelimit import write_rate_limit
from app.modules.crud.toolkit import audit

router = APIRouter(tags=["assessments-analytics"])
_READ = P.ASSESSMENT_READ
_FINISHED = ("submitted", "auto_submitted", "graded", "terminated")
MAX_ATTEMPTS = 2000
FLAG_TEXT = {
    "too_easy": "Too easy",
    "too_hard": "Too hard",
    "weak_discrimination": "Weak discrimination",
    "negative_discrimination": "Strong students did worse",
    "often_skipped": "Often skipped",
}


class OptionStat(CamelModel):
    position: int
    text: str
    correct: bool
    picked: int
    picked_percent: float
    picked_by_top: int
    picked_by_bottom: int
    unused: bool


class QuestionStat(CamelModel):
    question_id: str
    section: str
    qtype: str
    stem: str
    marks: float
    attempts: int
    answered_percent: float
    correct_percent: float | None
    difficulty: float | None
    discrimination: float | None
    average_marks: float
    flags: list[str]
    options: list[OptionStat]


class AnalyticsOut(CamelModel):
    assessment_id: uuid.UUID
    title: str
    pass_percent: float | None
    attempts: int
    pass_rate: float | None
    scores: dict[str, float | None]
    distribution: list[dict[str, Any]]
    enough_for_discrimination: bool
    min_for_discrimination: int
    questions: list[QuestionStat]


def _stem(s: str) -> str:
    s = " ".join(s.split())
    return s if len(s) <= 160 else s[:157] + "..."


async def _compute(ctx: AuthContext, a: Assessment) -> AnalyticsOut:
    attempts = list(
        (
            await ctx.db.execute(
                select(AssessmentAttempt)
                .where(
                    AssessmentAttempt.assessment_id == a.id,
                    AssessmentAttempt.status.in_(_FINISHED),
                    AssessmentAttempt.pending_manual == 0,
                )
                .order_by(AssessmentAttempt.submitted_at.asc().nulls_last(), AssessmentAttempt.id)
                .limit(MAX_ATTEMPTS)
            )
        ).scalars()
    )
    percent = {
        t.id: (100 * float(t.score or 0) / float(t.total_marks) if t.total_marks else 0.0)
        for t in attempts
    }
    decided = [t for t in attempts if t.passed is not None]
    pass_rate = (
        round(100 * sum(1 for t in decided if t.passed) / len(decided), 1) if decided else None
    )
    ids = list(percent)
    grades: dict[tuple[uuid.UUID, uuid.UUID], AttemptGrade] = {}
    answers: dict[tuple[uuid.UUID, uuid.UUID], dict[str, Any]] = {}
    if ids:
        for grade_row in (
            await ctx.db.execute(select(AttemptGrade).where(AttemptGrade.attempt_id.in_(ids)))
        ).scalars():
            grades[(grade_row.attempt_id, grade_row.question_version_id)] = grade_row
        for answer_row in (
            await ctx.db.execute(select(AttemptAnswer).where(AttemptAnswer.attempt_id.in_(ids)))
        ).scalars():
            answers[(answer_row.attempt_id, answer_row.question_version_id)] = answer_row.answer

    # one entry per question version that appeared on any paper, in first-seen order
    meta: dict[uuid.UUID, tuple[str, float]] = {}
    for t in attempts:
        for s in t.paper["sections"]:
            for q in s["questions"]:
                meta.setdefault(uuid.UUID(q["versionId"]), (s["title"], float(q["marks"])))
    vids = list(meta)
    versions = (
        {
            v.id: v
            for v in (
                await ctx.db.execute(select(QuestionVersion).where(QuestionVersion.id.in_(vids)))
            ).scalars()
        }
        if vids
        else {}
    )
    options: dict[uuid.UUID, list[tuple[int, str]]] = {}
    keys: dict[uuid.UUID, dict[str, Any]] = {}
    if vids:
        for o in (
            await ctx.db.execute(
                select(QuestionOption)
                .where(QuestionOption.question_version_id.in_(vids))
                .order_by(QuestionOption.position)
            )
        ).scalars():
            options.setdefault(o.question_version_id, []).append((o.position, o.text))
        for k in (
            await ctx.db.execute(
                select(QuestionKey).where(QuestionKey.question_version_id.in_(vids))
            )
        ).scalars():
            keys[k.question_version_id] = k.key

    questions: list[QuestionStat] = []
    for vid in vids:
        v = versions.get(vid)
        if v is None:
            continue
        section, marks = meta[vid]
        rs: list[rules.Response] = []
        for t in attempts:
            g = grades.get((t.id, vid))
            if g is None or g.status == "pending_manual":
                continue  # this question was not on that student's paper
            ans = answers.get((t.id, vid))
            rs.append(
                rules.Response(
                    total_percent=percent[t.id],
                    marks=float(g.marks),
                    max_marks=float(g.max_marks),
                    answered=answered(ans),
                    correct=g.is_correct,
                    choice=tuple(int(c) for c in (ans or {}).get("choice") or []),
                )
            )
        st = rules.item_stats(rs, manual=v.qtype == "descriptive")
        opts: list[OptionStat] = []
        if v.qtype in rules.CHOICE_TYPES:
            correct = {int(c) for c in keys.get(vid, {}).get("correct", [])}
            opts = [OptionStat(**d) for d in rules.distractors(rs, options.get(vid, []), correct)]
        questions.append(
            QuestionStat(
                question_id=str(vid),
                section=section,
                qtype=v.qtype,
                stem=_stem(v.stem),
                marks=marks,
                attempts=st.attempts,
                answered_percent=st.answered_percent,
                correct_percent=st.correct_percent,
                difficulty=st.difficulty,
                discrimination=st.discrimination,
                average_marks=st.average_marks,
                flags=st.flags,
                options=opts,
            )
        )
    values = list(percent.values())
    return AnalyticsOut(
        assessment_id=a.id,
        title=a.title,
        pass_percent=float(a.pass_percent) if a.pass_percent is not None else None,
        attempts=len(attempts),
        pass_rate=pass_rate,
        scores=rules.describe(values),
        distribution=rules.histogram(values),
        enough_for_discrimination=len(attempts) >= rules.MIN_FOR_DISCRIMINATION,
        min_for_discrimination=rules.MIN_FOR_DISCRIMINATION,
        questions=questions,
    )


@router.get(
    "/assessments/{assessment_id}/analytics",
    response_model=Envelope[AnalyticsOut],
    summary="Score distribution and item analysis of the finished attempts",
)
async def analytics(
    assessment_id: uuid.UUID, ctx: AuthContext = Depends(require_permission(_READ))
) -> dict[str, Any]:
    return ok(await _compute(ctx, await _get(ctx, assessment_id)))


@router.get(
    "/assessments/{assessment_id}/analytics/export",
    summary="CSV of the item analysis",
)
async def analytics_export(
    assessment_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(_READ)),
    _: None = Depends(write_rate_limit),
) -> Response:
    await ctx.authz.require(P.EXPORT_DATA)
    a = await _get(ctx, assessment_id)
    data = await _compute(ctx, a)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(
        [
            "Section",
            "Question",
            "Type",
            "Marks",
            "Attempts",
            "Answered %",
            "Correct %",
            "Difficulty (p)",
            "Discrimination (d)",
            "Average marks",
            "Flags",
        ]
    )
    for q in data.questions:
        w.writerow(
            [
                csv_cell(v)
                for v in (
                    q.section,
                    q.stem,
                    q.qtype,
                    q.marks,
                    q.attempts,
                    q.answered_percent,
                    q.correct_percent,
                    q.difficulty,
                    q.discrimination,
                    q.average_marks,
                    "; ".join(FLAG_TEXT.get(f, f) for f in q.flags),
                )
            ]
        )
    await audit(
        ctx, "assessment.analytics.exported", "assessment", a.id, {"questions": len(data.questions)}
    )
    await ctx.db.commit()
    return Response(
        content=buf.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="item-analysis-{str(a.id)[:8]}.csv"',
            "Cache-Control": "no-store",
        },
    )


# ----------------------------------------------------------------------------- bank reuse
class ReuseRow(CamelModel):
    question_id: uuid.UUID
    stem: str
    qtype: str
    difficulty: str
    topic: str | None
    assessments: int
    attempts: int
    correct_percent: float | None
    average_percent: float | None
    never_used: bool


class ReuseOut(CamelModel):
    bank_id: uuid.UUID
    total: int
    never_used: int
    rows: list[ReuseRow]


@router.get(
    "/question-banks/{bank_id}/reuse",
    response_model=Envelope[ReuseOut],
    summary="How often each question of a bank was used in assessments and how it performed",
)
async def bank_reuse(
    bank_id: uuid.UUID, ctx: AuthContext = Depends(require_permission(_READ))
) -> dict[str, Any]:
    bank = (
        await ctx.db.execute(select(QuestionBank).where(QuestionBank.id == bank_id))
    ).scalar_one_or_none()
    if bank is None:
        raise NotFoundError("Question bank not found")
    qs = list(
        (
            await ctx.db.execute(
                select(Question)
                .where(Question.bank_id == bank_id, Question.status == "active")
                .order_by(Question.created_at.desc())
                .limit(2000)
            )
        ).scalars()
    )
    qids = [q.id for q in qs]
    if not qids:
        return ok(ReuseOut(bank_id=bank_id, total=0, never_used=0, rows=[]))
    vers = (
        (await ctx.db.execute(select(QuestionVersion).where(QuestionVersion.question_id.in_(qids))))
        .scalars()
        .all()
    )
    owner = {v.id: v.question_id for v in vers}
    current = {
        v.question_id: v
        for v in sorted(vers, key=lambda x: x.version_no)  # last write wins = newest version
    }
    used: dict[uuid.UUID, set[uuid.UUID]] = {}
    items = (
        await ctx.db.execute(
            select(AssessmentItem, Assessment.status)
            .join(Assessment, Assessment.id == AssessmentItem.assessment_id)
            .where(
                Assessment.status != "draft",
                (AssessmentItem.question_id.in_(qids))
                | (AssessmentItem.bank_id == bank_id)
                | (AssessmentItem.question_version_id.in_(list(owner))),
            )
        )
    ).all()
    for it, _status in items:
        found: set[uuid.UUID] = set()
        if it.question_id in owner.values():
            found.add(it.question_id)
        if it.question_version_id in owner:
            found.add(owner[it.question_version_id])
        for pv in it.pinned_version_ids or []:
            if pv in owner:
                found.add(owner[pv])
        for qid in found:
            used.setdefault(qid, set()).add(it.assessment_id)
    perf: dict[uuid.UUID, tuple[int, float, float, int]] = {}
    grade_rows = (
        await ctx.db.execute(
            select(
                QuestionVersion.question_id,
                func.count(AttemptGrade.id),
                func.coalesce(func.sum(AttemptGrade.marks), 0),
                func.coalesce(func.sum(AttemptGrade.max_marks), 0),
                func.count(AttemptGrade.id).filter(AttemptGrade.is_correct.is_(True)),
            )
            .join(QuestionVersion, QuestionVersion.id == AttemptGrade.question_version_id)
            .where(QuestionVersion.question_id.in_(qids), AttemptGrade.status == "final")
            .group_by(QuestionVersion.question_id)
        )
    ).all()
    for qid, n, earned, possible, right in grade_rows:
        perf[qid] = (int(n), float(earned), float(possible), int(right))
    rows: list[ReuseRow] = []
    for q in qs:
        v = current.get(q.id)
        if v is None:
            continue
        n, earned, possible, right = perf.get(q.id, (0, 0.0, 0.0, 0))
        rows.append(
            ReuseRow(
                question_id=q.id,
                stem=_stem(v.stem),
                qtype=v.qtype,
                difficulty=v.difficulty,
                topic=v.topic,
                assessments=len(used.get(q.id, ())),
                attempts=n,
                correct_percent=round(100 * right / n, 1) if n else None,
                average_percent=round(100 * earned / possible, 1) if possible else None,
                never_used=q.id not in used,
            )
        )
    rows.sort(key=lambda r: (not r.never_used, -r.assessments, r.stem))
    return ok(
        ReuseOut(
            bank_id=bank_id,
            total=len(rows),
            never_used=sum(1 for r in rows if r.never_used),
            rows=rows,
        )
    )
