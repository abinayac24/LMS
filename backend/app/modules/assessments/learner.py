"""Student API for assessments (Phase 3): list, start, attempt, autosave, submit, result.

SECURITY: nothing in this file imports or reads the answer-key table; answer keys and explanations are
only read by ``finalize.py`` (grading) and ``review.py`` (after the attempt, gated by the
assessment's review policy). Responses are explicit models with no key fields. The server owns the
clock: ``deadline_at`` is set at start and every response carries ``serverNow``.
"""

import uuid
from datetime import datetime, timedelta
from typing import Any, Literal, cast

from fastapi import APIRouter, Depends
from pydantic import Field
from pydantic.alias_generators import to_camel
from sqlalchemy import CursorResult, func, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError

from app.authz.context import AuthContext
from app.authz.dependencies import require_permission
from app.authz.permissions import P
from app.core.errors import ConflictError, NotFoundError, ValidationFailedError
from app.core.responses import Envelope, ok
from app.core.schemas import CamelModel, StrictRequest
from app.modules.assessments import attempt_rules as rules
from app.modules.assessments import timing_rules
from app.modules.assessments.finalize import GRACE_SECONDS, finalize_attempt, now, paper_questions
from app.modules.assessments.grading import build_paper, clean_answer
from app.modules.assessments.models import (
    Assessment,
    AssessmentAttempt,
    AssessmentAudience,
    AssessmentItem,
    AssessmentSection,
    AttemptAnswer,
    AttemptGrade,
    QuestionOption,
    QuestionVersion,
)
from app.modules.assessments.proctor_log import log_event
from app.modules.assessments.proctor_rules import is_enabled
from app.modules.assessments.review import build_review, review_open
from app.modules.assessments.rules import count_blanks
from app.modules.crud.ratelimit import attempt_rate_limit, write_rate_limit
from app.modules.crud.toolkit import audit
from app.modules.institution.models import Batch
from app.modules.lms.learning_rules import active_student_id
from app.modules.lms.models import Course
from app.modules.people.models import StudentEnrollment

router = APIRouter(tags=["assessments-learner"])
_ATTEMPT = P.ASSESSMENT_ATTEMPT


# ----------------------------------------------------------------------------- output models
class AttemptBrief(CamelModel):
    id: uuid.UUID
    attempt_no: int
    status: str
    score: float | None = None
    total_marks: float
    percent: float | None = None
    passed: bool | None = None
    pending_manual: int = 0
    started_at: str
    submitted_at: str | None = None


class LearnAssessmentOut(CamelModel):
    id: uuid.UUID
    title: str
    atype: str
    course_id: uuid.UUID | None = None
    course_code: str | None = None
    course_title: str | None = None
    state: str
    open_at: str | None = None
    close_at: str | None = None
    duration_minutes: int | None = None
    max_attempts: int
    attempts_used: int
    in_progress_attempt_id: uuid.UUID | None = None
    latest: AttemptBrief | None = None


class LearnAssessmentDetail(LearnAssessmentOut):
    instructions: str | None = None
    calculator: str
    pass_percent: float | None = None
    negative_marking: float
    question_count: int
    total_marks: float
    review_policy: str
    proctoring: dict[str, Any]
    attempts: list[AttemptBrief]


class LearnOption(CamelModel):
    position: int
    text: str


class LearnQuestion(CamelModel):
    id: str
    qtype: str
    stem: str
    passage: str | None = None
    marks: float
    options: list[LearnOption]
    blank_count: int = 0
    time_limit_sec: int | None = None
    hidden: bool = False  # not opened yet: no content is sent
    locked: bool = False  # time is up: no content is sent


class LearnSection(CamelModel):
    id: str
    title: str
    instructions: str | None = None
    questions: list[LearnQuestion]
    time_limit_sec: int | None = None
    # active (the furthest reached) | open (an earlier section that can still be revisited) |
    # locked | upcoming
    state: str = "active"
    # question-timed section: earlier questions stay open after "Next" until their own time is up
    back_questions: bool = False


class SavedAnswer(CamelModel):
    answer: dict[str, Any]
    marked: bool


class TimingOut(CamelModel):
    """Server-derived position in a timed assessment (empty/untimed: ``timed`` is false)."""

    timed: bool = False
    finished: bool = False
    active_section_id: str | None = None
    section_deadline_at: str | None = None
    active_question_id: str | None = None
    question_deadline_at: str | None = None
    locked_section_ids: list[str] = Field(default_factory=list)
    locked_question_ids: list[str] = Field(default_factory=list)
    # Earlier sections the student may still return to (``active_section_id`` is the furthest one).
    back_sections: bool = False
    open_section_ids: list[str] = Field(default_factory=list)
    # Own clocks of every open section / question (id -> ISO time), not only the active ones.
    section_deadlines: dict[str, str] = Field(default_factory=dict)
    question_deadlines: dict[str, str] = Field(default_factory=dict)
    # section id -> its newest opened question: "Next" on that question opens the following one.
    frontier_questions: dict[str, str] = Field(default_factory=dict)


class AttemptOut(CamelModel):
    id: uuid.UUID
    assessment_id: uuid.UUID
    title: str
    status: str
    attempt_no: int
    started_at: str
    deadline_at: str
    server_now: str
    duration_minutes: int | None = None
    calculator: str
    proctoring: dict[str, Any]
    violation_count: int = 0
    sections: list[LearnSection] = Field(default_factory=list)
    answers: dict[str, SavedAnswer] = Field(default_factory=dict)
    timing: TimingOut = Field(default_factory=TimingOut)


class SectionScore(CamelModel):
    title: str
    score: float
    max_marks: float


class ReviewQuestion(CamelModel):
    question_id: str
    section: str
    qtype: str
    stem: str
    passage: str | None = None
    options: list[LearnOption]
    your_answer: dict[str, Any]
    correct_answer: dict[str, Any]
    explanation: str | None = None
    marks: float
    max_marks: float
    is_correct: bool | None = None
    pending_manual: bool = False


class ResultOut(CamelModel):
    attempt_id: uuid.UUID
    assessment_id: uuid.UUID
    title: str
    attempt_no: int
    status: str
    submit_reason: str | None = None
    score: float | None = None
    total_marks: float
    percent: float | None = None
    passed: bool | None = None
    pass_percent: float | None = None
    pending_manual: int = 0
    violation_count: int = 0
    submitted_at: str | None = None
    sections: list[SectionScore]
    review_policy: str
    review_available: bool
    review_opens_at: str | None = None
    review: list[ReviewQuestion] | None = None


class AnswerIn(StrictRequest):
    question_id: uuid.UUID
    answer: dict[str, Any] = Field(default_factory=dict)
    marked: bool = False
    seq: int = Field(ge=0, le=2_000_000_000)


class AnswersIn(StrictRequest):
    items: list[AnswerIn] = Field(min_length=1, max_length=200)


class SavedOut(CamelModel):
    saved: int
    server_now: str
    deadline_at: str
    #: questions whose time is up (or not open yet): their answers were NOT stored
    rejected: list[str] = Field(default_factory=list)
    timing: TimingOut = Field(default_factory=TimingOut)


class AdvanceIn(StrictRequest):
    kind: Literal["question", "section"]
    id: str = Field(min_length=1, max_length=64)


class AdvanceOut(CamelModel):
    status: str
    server_now: str
    timing: TimingOut


# ----------------------------------------------------------------------------- helpers
def _iso(d: datetime | None) -> str | None:
    return d.isoformat() if d is not None else None


async def _student(ctx: AuthContext) -> uuid.UUID:
    sid = await active_student_id(ctx)
    if sid is None:
        raise NotFoundError("Assessment not found")
    return sid


def _audience_ids(student_id: uuid.UUID) -> Any:
    """Assessments offered to a batch/section where the student has an ACTIVE enrolment."""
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
    return select(AssessmentAudience.assessment_id).where(
        or_(AssessmentAudience.batch_id.in_(batches), AssessmentAudience.section_id.in_(sections))
    )


def _brief(a: AssessmentAttempt) -> AttemptBrief:
    score = float(a.score) if a.score is not None else None
    total = float(a.total_marks)
    return AttemptBrief(
        id=a.id,
        attempt_no=a.attempt_no,
        status=a.status,
        score=score,
        total_marks=total,
        percent=rules.percent(score, total),
        passed=a.passed,
        pending_manual=a.pending_manual,
        started_at=a.started_at.isoformat(),
        submitted_at=_iso(a.submitted_at),
    )


def _proctor(a: Assessment) -> dict[str, Any]:
    return {to_camel(k): v for k, v in (a.proctoring or {}).items()}


def _out(
    a: Assessment,
    course: tuple[str, str] | None,
    attempts: list[AssessmentAttempt],
    at: datetime,
) -> dict[str, Any]:
    open_one = next((x for x in attempts if x.status == "in_progress"), None)
    finished = [x for x in attempts if x.status != "in_progress"]
    state = rules.assessment_state(
        status=a.status,
        open_at=a.open_at,
        close_at=a.close_at,
        now=at,
        attempts_used=len(attempts),
        max_attempts=a.max_attempts,
        has_open_attempt=open_one is not None,
    )
    latest = max(finished, key=lambda x: x.attempt_no) if finished else None
    return {
        "id": a.id,
        "title": a.title,
        "atype": a.atype,
        "course_id": a.course_id,
        "course_code": course[0] if course else None,
        "course_title": course[1] if course else None,
        "state": state,
        "open_at": _iso(a.open_at),
        "close_at": _iso(a.close_at),
        "duration_minutes": a.duration_minutes,
        "max_attempts": a.max_attempts,
        "attempts_used": len(attempts),
        "in_progress_attempt_id": open_one.id if open_one else None,
        "latest": _brief(latest) if latest else None,
    }


async def _my_attempts(
    ctx: AuthContext, student_id: uuid.UUID, ids: list[uuid.UUID]
) -> dict[uuid.UUID, list[AssessmentAttempt]]:
    out: dict[uuid.UUID, list[AssessmentAttempt]] = {}
    if not ids:
        return out
    rows = (
        await ctx.db.execute(
            select(AssessmentAttempt)
            .where(
                AssessmentAttempt.student_id == student_id,
                AssessmentAttempt.assessment_id.in_(ids),
            )
            .order_by(AssessmentAttempt.attempt_no)
        )
    ).scalars()
    for r in rows:
        out.setdefault(r.assessment_id, []).append(r)
    return out


async def _visible(ctx: AuthContext, student_id: uuid.UUID, assessment_id: uuid.UUID) -> Assessment:
    a = (
        await ctx.db.execute(
            select(Assessment).where(
                Assessment.id == assessment_id,
                Assessment.status.in_(("published", "closed")),
                Assessment.id.in_(_audience_ids(student_id)),
            )
        )
    ).scalar_one_or_none()
    if a is None:
        raise NotFoundError("Assessment not found")
    return a


async def _my_attempt(
    ctx: AuthContext, student_id: uuid.UUID, attempt_id: uuid.UUID, *, lock: str | None = None
) -> AssessmentAttempt:
    stmt = select(AssessmentAttempt).where(
        AssessmentAttempt.id == attempt_id, AssessmentAttempt.student_id == student_id
    )
    if lock == "update":
        stmt = stmt.with_for_update()
    elif lock == "share":
        stmt = stmt.with_for_update(read=True)
    row = (await ctx.db.execute(stmt)).scalar_one_or_none()
    if row is None:
        raise NotFoundError("Attempt not found")
    return row


def _expired(at: AssessmentAttempt, moment: datetime) -> bool:
    return moment > at.deadline_at + timedelta(seconds=GRACE_SECONDS)


def _state(attempt: AssessmentAttempt, moment: datetime) -> timing_rules.TimingState:
    return timing_rules.derive(
        attempt.paper, attempt.timing, attempt.started_at, attempt.deadline_at, moment
    )


def _timing_out(state: timing_rules.TimingState, paper: dict[str, Any]) -> TimingOut:
    return TimingOut(
        back_sections=bool((paper.get("navigation") or {}).get("backSections")),
        open_section_ids=state.open_sections,
        section_deadlines={k: v.isoformat() for k, v in state.section_deadlines.items()},
        question_deadlines={k: v.isoformat() for k, v in state.question_deadlines.items()},
        frontier_questions=state.frontier_questions,
        timed=state.timed,
        finished=state.finished,
        active_section_id=state.active_section_id,
        section_deadline_at=_iso(state.section_deadline),
        active_question_id=state.active_question_id,
        question_deadline_at=_iso(state.question_deadline),
        locked_section_ids=state.locked_sections,
        locked_question_ids=state.locked_questions,
    )


def _sections_done(
    state: timing_rules.TimingState | None, attempt: AssessmentAttempt, moment: datetime
) -> bool:
    """Every timed section ended before the overall deadline (the grace is for the last autosave)."""
    return (
        state is not None
        and state.finished
        and state.finished_at is not None
        and state.finished_at < attempt.deadline_at
        and moment > state.finished_at + timedelta(seconds=GRACE_SECONDS)
    )


async def _settle_if_expired(ctx: AuthContext, attempt: AssessmentAttempt) -> AssessmentAttempt:
    """Lazy auto-submit: a read after the deadline, or after the last timed section, ends the attempt.

    (The cron settles the deadline case too.)
    """
    moment = now()
    if attempt.status != "in_progress":
        return attempt
    over = _expired(attempt, moment)
    state = None if over else _state(attempt, moment)
    if over or _sections_done(state, attempt, moment):
        locked = await _my_attempt(ctx, attempt.student_id, attempt.id, lock="update")
        if locked.status == "in_progress":
            end = locked.deadline_at
            if state is not None and state.finished_at is not None:
                end = min(end, state.finished_at)
            await finalize_attempt(ctx.db, locked, reason="time_up", at=end)
            await ctx.db.commit()
            await ctx.db.refresh(locked)
        return locked
    return attempt


async def _learner_sections(
    ctx: AuthContext, attempt: AssessmentAttempt, state: timing_rules.TimingState
) -> list[LearnSection]:
    """The paper as the student may see it NOW.

    In a timed assessment a question that has not opened yet (``hidden``) or whose time is up
    (``locked``) is sent as an empty placeholder, so nobody can read ahead or reuse a closed question.
    The text of those questions is not even read from the database.
    """
    withheld = set(state.hidden_questions) | set(state.locked_questions)
    questions = [q for q in paper_questions(attempt.paper) if q["versionId"] not in withheld]
    ids = [uuid.UUID(q["versionId"]) for q in questions]
    versions = {
        v.id: v
        for v in (
            await ctx.db.execute(select(QuestionVersion).where(QuestionVersion.id.in_(ids)))
        ).scalars()
    }
    options: dict[uuid.UUID, dict[int, str]] = {}
    for o in (
        await ctx.db.execute(
            select(QuestionOption).where(QuestionOption.question_version_id.in_(ids))
        )
    ).scalars():
        options.setdefault(o.question_version_id, {})[o.position] = o.text
    sections: list[LearnSection] = []
    for s in attempt.paper["sections"]:
        qs: list[LearnQuestion] = []
        for q in s["questions"]:
            if q["versionId"] in withheld:
                qs.append(
                    LearnQuestion(
                        id=q["versionId"],
                        qtype=q["qtype"],
                        stem="",
                        marks=float(q["marks"]),
                        options=[],
                        time_limit_sec=q.get("timeLimitSec"),
                        hidden=q["versionId"] in state.hidden_questions,
                        locked=q["versionId"] in state.locked_questions,
                    )
                )
                continue
            vid = uuid.UUID(q["versionId"])
            v = versions[vid]
            opts = options.get(vid, {})
            qs.append(
                LearnQuestion(
                    id=q["versionId"],
                    qtype=v.qtype,
                    stem=v.stem,
                    passage=v.passage,
                    marks=float(q["marks"]),
                    options=[
                        LearnOption(position=p, text=opts[p]) for p in q["optionOrder"] if p in opts
                    ],
                    blank_count=count_blanks(v.stem) if v.qtype == "fill_blank" else 0,
                    time_limit_sec=q.get("timeLimitSec"),
                )
            )
        if qs:
            sections.append(
                LearnSection(
                    id=s["id"],
                    title=s["title"],
                    instructions=s.get("instructions"),
                    questions=qs,
                    time_limit_sec=s.get("timeLimitSec"),
                    back_questions=bool(s.get("backQuestions")),
                    state=(
                        "locked"
                        if s["id"] in state.locked_sections
                        else "active"
                        if not state.timed or s["id"] == state.active_section_id
                        else "open"
                        if s["id"] in state.open_sections
                        else "upcoming"
                    ),
                )
            )
    return sections


async def _attempt_out(ctx: AuthContext, attempt: AssessmentAttempt, a: Assessment) -> AttemptOut:
    base = {
        "id": attempt.id,
        "assessment_id": a.id,
        "title": a.title,
        "status": attempt.status,
        "attempt_no": attempt.attempt_no,
        "started_at": attempt.started_at.isoformat(),
        "deadline_at": attempt.deadline_at.isoformat(),
        "server_now": now().isoformat(),
        "duration_minutes": a.duration_minutes,
        "calculator": a.calculator,
        "proctoring": _proctor(a),
        "violation_count": attempt.violation_count,
    }
    if attempt.status != "in_progress":
        return AttemptOut(**base)
    saved = {
        str(x.question_version_id): SavedAnswer(answer=x.answer, marked=x.marked_for_review)
        for x in (
            await ctx.db.execute(
                select(AttemptAnswer).where(AttemptAnswer.attempt_id == attempt.id)
            )
        ).scalars()
    }
    state = _state(attempt, now())
    return AttemptOut(
        **base,
        sections=await _learner_sections(ctx, attempt, state),
        answers=saved,
        timing=_timing_out(state, attempt.paper),
    )


# ----------------------------------------------------------------------------- list / detail
@router.get(
    "/learn/assessments",
    response_model=Envelope[list[LearnAssessmentOut]],
    summary="My assessments",
)
async def my_assessments(
    ctx: AuthContext = Depends(require_permission(_ATTEMPT)),
) -> dict[str, Any]:
    sid = await _student(ctx)
    rows = (
        await ctx.db.execute(
            select(Assessment, Course.code, Course.title)
            .outerjoin(Course, Course.id == Assessment.course_id)
            .where(
                Assessment.status.in_(("published", "closed")),
                Assessment.id.in_(_audience_ids(sid)),
            )
            .order_by(Assessment.close_at.asc().nulls_last(), Assessment.title)
            .limit(500)
        )
    ).all()
    attempts = await _my_attempts(ctx, sid, [r[0].id for r in rows])
    at = now()
    out = [
        LearnAssessmentOut(**_out(a, (code, ctitle) if code else None, attempts.get(a.id, []), at))
        for a, code, ctitle in rows
    ]
    return ok(out)


async def _counts(ctx: AuthContext, a: Assessment) -> tuple[int, float]:
    """Question count and total marks of the (published, pinned) paper."""
    items = (
        (await ctx.db.execute(select(AssessmentItem).where(AssessmentItem.assessment_id == a.id)))
        .scalars()
        .all()
    )
    version_ids = [
        i.question_version_id for i in items if i.kind == "fixed" and i.question_version_id
    ]
    vmarks = {
        v.id: float(v.marks)
        for v in (
            await ctx.db.execute(select(QuestionVersion).where(QuestionVersion.id.in_(version_ids)))
        ).scalars()
    }
    count, total = 0, 0.0
    for i in items:
        if i.kind == "fixed":
            count += 1
            own = vmarks.get(i.question_version_id, 0.0) if i.question_version_id else 0.0
            total += float(i.marks) if i.marks is not None else own
        else:
            n = min(i.pick_count or 0, len(i.pinned_version_ids or []))
            count += n
            total += n * float(i.marks or 0)
    return count, total


@router.get(
    "/learn/assessments/{assessment_id}",
    response_model=Envelope[LearnAssessmentDetail],
    summary="One assessment: instructions, rules and my attempts",
)
async def my_assessment(
    assessment_id: uuid.UUID, ctx: AuthContext = Depends(require_permission(_ATTEMPT))
) -> dict[str, Any]:
    sid = await _student(ctx)
    a = await _visible(ctx, sid, assessment_id)
    mine = (await _my_attempts(ctx, sid, [a.id])).get(a.id, [])
    course = (
        (
            await ctx.db.execute(select(Course.code, Course.title).where(Course.id == a.course_id))
        ).first()
        if a.course_id
        else None
    )
    count, total = await _counts(ctx, a)
    base = _out(a, (course[0], course[1]) if course else None, mine, now())
    return ok(
        LearnAssessmentDetail(
            **base,
            instructions=a.instructions,
            calculator=a.calculator,
            pass_percent=float(a.pass_percent) if a.pass_percent is not None else None,
            negative_marking=float(a.negative_marking),
            question_count=count,
            total_marks=total,
            review_policy=a.review_policy,
            proctoring=_proctor(a),
            attempts=[_brief(x) for x in mine],
        )
    )


# ----------------------------------------------------------------------------- start
async def _build_paper(ctx: AuthContext, a: Assessment, attempt_id: uuid.UUID) -> dict[str, Any]:
    sections = (
        (
            await ctx.db.execute(
                select(AssessmentSection)
                .where(AssessmentSection.assessment_id == a.id)
                .order_by(AssessmentSection.position)
            )
        )
        .scalars()
        .all()
    )
    items = (
        (await ctx.db.execute(select(AssessmentItem).where(AssessmentItem.assessment_id == a.id)))
        .scalars()
        .all()
    )
    wanted: set[uuid.UUID] = set()
    for i in items:
        if i.kind == "fixed" and i.question_version_id:
            wanted.add(i.question_version_id)
        wanted.update(i.pinned_version_ids or [])
    qtypes = {
        v.id: (v.qtype, v.stem)
        for v in (
            await ctx.db.execute(select(QuestionVersion).where(QuestionVersion.id.in_(wanted)))
        ).scalars()
    }
    n_opts: dict[uuid.UUID, int] = {}
    for vid, cnt in (
        await ctx.db.execute(
            select(QuestionOption.question_version_id, func.count())
            .where(QuestionOption.question_version_id.in_(wanted))
            .group_by(QuestionOption.question_version_id)
        )
    ).all():
        n_opts[vid] = cnt
    versions = {
        str(vid): {
            "qtype": qt,
            "n_options": n_opts.get(vid, 0),
            "n_blanks": count_blanks(stem) if qt == "fill_blank" else 0,
        }
        for vid, (qt, stem) in qtypes.items()
    }
    plain_items: list[dict[str, Any]] = []
    for i in items:
        if i.kind == "fixed" and not i.question_version_id:
            raise ConflictError("This assessment is not ready", code="NOT_READY")
        marks = i.marks
        if marks is None:  # a fixed item without an override uses the question's own marks
            vm = (
                await ctx.db.execute(
                    select(QuestionVersion.marks).where(QuestionVersion.id == i.question_version_id)
                )
            ).scalar_one()
            marks = vm
        plain_items.append(
            {
                "kind": i.kind,
                "section_id": str(i.section_id),
                "position": i.position,
                "version_id": i.question_version_id,
                "marks": marks,
                "pick_count": i.pick_count or 0,
                "pinned": [str(x) for x in (i.pinned_version_ids or [])],
                "time_limit_sec": i.time_limit_seconds,
            }
        )
    paper = build_paper(
        [
            {
                "id": str(s.id),
                "title": s.title,
                "instructions": s.instructions,
                "time_limit_sec": (s.time_limit_minutes or 0) * 60 or None,
                "allow_back_questions": s.allow_back_questions,
            }
            for s in sections
        ],
        plain_items,
        versions,
        shuffle_questions=a.shuffle_questions,
        shuffle_options=a.shuffle_options,
        seed=str(attempt_id),
        allow_back_sections=a.allow_back_sections,
    )
    if not paper_questions(paper):
        raise ConflictError("This assessment has no questions", code="NOT_READY")
    return paper


@router.post(
    "/learn/assessments/{assessment_id}/start",
    response_model=Envelope[AttemptOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Start (or resume) an attempt",
)
async def start(
    assessment_id: uuid.UUID, ctx: AuthContext = Depends(require_permission(_ATTEMPT))
) -> dict[str, Any]:
    sid = await _student(ctx)
    a = await _visible(ctx, sid, assessment_id)
    # wait for a staff unpublish/delete in flight, then see its result (no attempt on a draft)
    await ctx.db.refresh(a, with_for_update={"read": True})
    mine = list(
        (
            await ctx.db.execute(
                select(AssessmentAttempt)
                .where(AssessmentAttempt.assessment_id == a.id, AssessmentAttempt.student_id == sid)
                .order_by(AssessmentAttempt.attempt_no)
                .with_for_update()
            )
        ).scalars()
    )
    open_one = next((x for x in mine if x.status == "in_progress"), None)
    if open_one is not None:
        open_one = await _settle_if_expired(ctx, open_one)
        if open_one.status == "in_progress":
            return ok(await _attempt_out(ctx, open_one, a))
        mine = [open_one if x.id == open_one.id else x for x in mine]
    moment = now()
    if a.status != "published":
        raise ConflictError("This assessment is closed", code="ASSESSMENT_CLOSED")
    if a.open_at is not None and moment < a.open_at:
        raise ConflictError("This assessment has not opened yet", code="NOT_OPEN")
    if a.close_at is not None and moment >= a.close_at:
        raise ConflictError("This assessment is closed", code="ASSESSMENT_CLOSED")
    if len(mine) >= a.max_attempts:
        raise ConflictError("You have used all your attempts", code="NO_ATTEMPTS_LEFT")
    attempt_id = uuid.uuid4()
    paper = await _build_paper(ctx, a, attempt_id)
    total = sum(float(q["marks"]) for q in paper_questions(paper))
    attempt = AssessmentAttempt(
        id=attempt_id,
        tenant_id=ctx.tenant_id,
        assessment_id=a.id,
        student_id=sid,
        attempt_no=(max((x.attempt_no for x in mine), default=0) + 1),
        status="in_progress",
        paper=paper,
        started_at=moment,
        deadline_at=rules.compute_deadline(
            moment, timing_rules.effective_duration_minutes(a.duration_minutes, paper), a.close_at
        ),
        total_marks=total,
    )
    ctx.db.add(attempt)
    try:
        await ctx.db.flush()
    except IntegrityError:
        await ctx.db.rollback()
        existing = (
            await ctx.db.execute(
                select(AssessmentAttempt).where(
                    AssessmentAttempt.assessment_id == a.id,
                    AssessmentAttempt.student_id == sid,
                    AssessmentAttempt.status == "in_progress",
                )
            )
        ).scalar_one_or_none()
        if existing is None:
            raise ConflictError(
                "Could not start the attempt, try again", code="START_CONFLICT"
            ) from None
        a = await _visible(ctx, sid, assessment_id)
        return ok(await _attempt_out(ctx, existing, a))
    if is_enabled(a.proctoring or {}):
        log_event(ctx.db, attempt, "attempt_started", detail={"attempt_no": attempt.attempt_no})
    await audit(
        ctx,
        "assessment.attempt_started",
        "assessment_attempt",
        attempt.id,
        {"assessment_id": str(a.id), "attempt_no": attempt.attempt_no},
    )
    await ctx.db.commit()
    await ctx.db.refresh(attempt)
    return ok(await _attempt_out(ctx, attempt, a))


# ----------------------------------------------------------------------------- attempt
async def _assessment_of(ctx: AuthContext, attempt: AssessmentAttempt) -> Assessment:
    return (
        await ctx.db.execute(select(Assessment).where(Assessment.id == attempt.assessment_id))
    ).scalar_one()


@router.get(
    "/learn/attempts/{attempt_id}",
    response_model=Envelope[AttemptOut],
    summary="Resume: the frozen paper, my saved answers and the server clock",
)
async def get_attempt(
    attempt_id: uuid.UUID, ctx: AuthContext = Depends(require_permission(_ATTEMPT))
) -> dict[str, Any]:
    sid = await _student(ctx)
    attempt = await _settle_if_expired(ctx, await _my_attempt(ctx, sid, attempt_id))
    return ok(await _attempt_out(ctx, attempt, await _assessment_of(ctx, attempt)))


@router.put(
    "/learn/attempts/{attempt_id}/answers",
    response_model=Envelope[SavedOut],
    dependencies=[Depends(attempt_rate_limit)],
    summary="Autosave answers (idempotent per question by sequence number)",
)
async def save_answers(
    attempt_id: uuid.UUID,
    body: AnswersIn,
    ctx: AuthContext = Depends(require_permission(_ATTEMPT)),
) -> dict[str, Any]:
    sid = await _student(ctx)
    attempt = await _my_attempt(ctx, sid, attempt_id, lock="share")
    moment = now()
    if attempt.status != "in_progress" or _expired(attempt, moment):
        raise ConflictError("This attempt has ended", code="ATTEMPT_ENDED")
    shape = {q["versionId"]: q for q in paper_questions(attempt.paper)}
    state = _state(attempt, moment)
    rejected: list[str] = []
    saved = 0
    for item in body.items:
        q = shape.get(str(item.question_id))
        if q is None:
            raise ValidationFailedError(
                "Invalid answer",
                details=[{"field": "questionId", "message": "This question is not on your paper"}],
            )
        if not state.can_save(str(item.question_id), moment):
            # time is up (or it has not opened): keep the batch going, report it so the queue drops it
            rejected.append(str(item.question_id))
            continue
        try:
            cleaned = clean_answer(q["qtype"], item.answer, len(q["optionOrder"]), q["nBlanks"])
        except ValueError as exc:
            raise ValidationFailedError(
                "Invalid answer", details=[{"field": "answer", "message": str(exc)}]
            ) from exc
        stmt = insert(AttemptAnswer).values(
            tenant_id=ctx.tenant_id,
            attempt_id=attempt.id,
            question_version_id=item.question_id,
            answer=cleaned,
            marked_for_review=item.marked,
            seq=item.seq,
            saved_at=moment,
        )
        res = await ctx.db.execute(
            stmt.on_conflict_do_update(
                index_elements=["tenant_id", "attempt_id", "question_version_id"],
                set_={
                    "answer": stmt.excluded.answer,
                    "marked_for_review": stmt.excluded.marked_for_review,
                    "seq": stmt.excluded.seq,
                    "saved_at": stmt.excluded.saved_at,
                },
                where=AttemptAnswer.seq < stmt.excluded.seq,
            )
        )
        saved += cast(CursorResult[Any], res).rowcount or 0
    await ctx.db.commit()
    return ok(
        SavedOut(
            saved=saved,
            server_now=now().isoformat(),
            deadline_at=attempt.deadline_at.isoformat(),
            rejected=rejected,
            timing=_timing_out(state, attempt.paper),
        )
    )


@router.post(
    "/learn/attempts/{attempt_id}/advance",
    response_model=Envelope[AdvanceOut],
    dependencies=[Depends(attempt_rate_limit)],
    summary="Next question / Finish section (idempotent; the server only ever moves forward)",
)
async def advance(
    attempt_id: uuid.UUID,
    body: AdvanceIn,
    ctx: AuthContext = Depends(require_permission(_ATTEMPT)),
) -> dict[str, Any]:
    """Record an explicit move. A stale or repeated request changes nothing and returns the truth.

    Timeouts are never sent here: the server derives them from the clock, so a browser that is slow,
    offline or lying cannot extend or shorten a timer. ``kind=question`` closes the current question of a
    forward-only section; ``kind=section`` ends the current section for good.
    """
    sid = await _student(ctx)
    attempt = await _my_attempt(ctx, sid, attempt_id, lock="update")
    moment = now()
    if attempt.status != "in_progress" or _expired(attempt, moment):
        raise ConflictError("This attempt has ended", code="ATTEMPT_ENDED")
    state = _state(attempt, moment)
    timing = dict(attempt.timing or {})
    changed = False
    if state.timed and not state.finished:
        # "Next" is valid on the newest opened question of any open section (an earlier section the
        # student returned to still has its own frontier question).
        if body.kind == "question" and body.id in state.frontier_questions.values():
            questions = dict(timing.get("questions") or {})
            questions[body.id] = {"closedAt": moment.isoformat()}
            timing["questions"] = questions
            changed = True
        elif body.kind == "section" and body.id == state.active_section_id:
            sections = dict(timing.get("sections") or {})
            sections[body.id] = {"endedAt": moment.isoformat()}
            timing["sections"] = sections
            changed = True
    if changed:
        attempt.timing = timing  # a new dict, so the JSONB change is detected
        state = _state(attempt, moment)
        if state.finished:  # that was the last section / question: nothing is left to do
            await finalize_attempt(ctx.db, attempt, reason="submitted")
            await audit(
                ctx,
                "assessment.attempt_submitted",
                "assessment_attempt",
                attempt.id,
                {"reason": attempt.submit_reason, "status": attempt.status},
            )
    await ctx.db.commit()
    return ok(
        AdvanceOut(
            status=attempt.status,
            server_now=moment.isoformat(),
            timing=_timing_out(state, attempt.paper),
        )
    )


async def _sections_scores(ctx: AuthContext, attempt: AssessmentAttempt) -> list[SectionScore]:
    grades = {
        g.question_version_id: float(g.marks)
        for g in (
            await ctx.db.execute(select(AttemptGrade).where(AttemptGrade.attempt_id == attempt.id))
        ).scalars()
    }
    out = []
    for s in attempt.paper["sections"]:
        if not s["questions"]:
            continue
        score = sum(grades.get(uuid.UUID(q["versionId"]), 0.0) for q in s["questions"])
        out.append(
            SectionScore(
                title=s["title"],
                score=round(max(score, 0.0), 2),
                max_marks=sum(float(q["marks"]) for q in s["questions"]),
            )
        )
    return out


async def _result(ctx: AuthContext, attempt: AssessmentAttempt, with_review: bool) -> ResultOut:
    a = await _assessment_of(ctx, attempt)
    score = float(attempt.score) if attempt.score is not None else None
    total = float(attempt.total_marks)
    opened = review_open(a, attempt, now())
    opens_at = _iso(a.close_at) if a.review_policy == "after_deadline" and not opened else None
    review = None
    if with_review and opened:
        review = [ReviewQuestion(**r) for r in await build_review(ctx.db, attempt)]
    return ResultOut(
        attempt_id=attempt.id,
        assessment_id=a.id,
        title=a.title,
        attempt_no=attempt.attempt_no,
        status=attempt.status,
        submit_reason=attempt.submit_reason,
        score=score,
        total_marks=total,
        percent=rules.percent(score, total),
        passed=attempt.passed,
        pass_percent=float(a.pass_percent) if a.pass_percent is not None else None,
        pending_manual=attempt.pending_manual,
        violation_count=attempt.violation_count,
        submitted_at=_iso(attempt.submitted_at),
        sections=await _sections_scores(ctx, attempt),
        review_policy=a.review_policy,
        review_available=opened,
        review_opens_at=opens_at,
        review=review,
    )


@router.post(
    "/learn/attempts/{attempt_id}/submit",
    response_model=Envelope[ResultOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Submit the attempt (idempotent) and get the score",
)
async def submit(
    attempt_id: uuid.UUID, ctx: AuthContext = Depends(require_permission(_ATTEMPT))
) -> dict[str, Any]:
    sid = await _student(ctx)
    attempt = await _my_attempt(ctx, sid, attempt_id, lock="update")
    if attempt.status == "in_progress":
        late = _expired(attempt, now())
        await finalize_attempt(
            ctx.db,
            attempt,
            reason="time_up" if late else "submitted",
            at=attempt.deadline_at if late else None,
        )
        await audit(
            ctx,
            "assessment.attempt_submitted",
            "assessment_attempt",
            attempt.id,
            {"reason": attempt.submit_reason, "status": attempt.status},
        )
        await ctx.db.commit()
        await ctx.db.refresh(attempt)
    return ok(await _result(ctx, attempt, with_review=False))


@router.get(
    "/learn/attempts/{attempt_id}/result",
    response_model=Envelope[ResultOut],
    summary="Result of a finished attempt; the review appears only when the policy allows",
)
async def result(
    attempt_id: uuid.UUID, ctx: AuthContext = Depends(require_permission(_ATTEMPT))
) -> dict[str, Any]:
    sid = await _student(ctx)
    attempt = await _settle_if_expired(ctx, await _my_attempt(ctx, sid, attempt_id))
    if attempt.status == "in_progress":
        raise ConflictError("This attempt is still in progress", code="ATTEMPT_IN_PROGRESS")
    return ok(await _result(ctx, attempt, with_review=True))
