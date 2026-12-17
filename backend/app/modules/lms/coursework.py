"""Assignments and submissions: authoring, learner workflow and evaluation.

Staff (``/courses/{id}/coursework``, ``/coursework/{id}``) author assignments (with an optional
rubric), attach reference files, publish or schedule them, read the submissions of the students they
may see and evaluate them. Lifecycle operations beyond publish (close, extend, reopen, archive,
history, analytics) live in ``coursework_ops.py``. Students (``/learn/coursework``) see the
published assignments of the courses they currently see, upload files, submit text and/or files and
read marks, rubric scores and feedback once an evaluation is returned.

Reused, not duplicated:

* audience = the course audience (published course + active enrolment in an assigned batch/section,
  ``learning_rules``); a student can never see a draft, scheduled-in-the-future or archived one;
* staff authorisation = ``course_for`` (course scope) + ``progress._cohort`` (batch/section scope of
  the students), the same rules as the progress screens;
* files = ``content_files`` + the signed-URL serving in ``file_access.py`` (rules in
  ``coursework_rules.py``); notifications = the outbox events written by ``audit`` (handled in
  ``workers/coursework_notifications.py``).

Permissions: ``course.view`` (read assignments), ``course.content.manage`` (create, edit, publish,
close, extend, attach, read submissions, evaluate), ``course.publish`` (reopen, restore, which are
the "re-authorise" actions), ``lms.learning.access`` (students). No new permission keys.

Lifecycle: draft -> scheduled -> published -> closed -> archived. A scheduled assignment becomes
visible at ``publish_at`` (evaluated on every read, so it never depends on a background job; the
worker only persists the change and sends the notices).
"""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, Request, Response, status
from pydantic import Field, field_validator, model_validator
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError

from app.authz.context import AuthContext
from app.authz.dependencies import require_permission
from app.authz.permissions import P
from app.core.errors import (
    AppError,
    BusinessRuleError,
    ConflictError,
    NotFoundError,
    ValidationFailedError,
)
from app.core.responses import Envelope, ok
from app.core.schemas import CamelModel, StrictRequest
from app.core.storage import StorageLimitExceeded
from app.entitlements import limits
from app.modules.crud.ratelimit import write_rate_limit
from app.modules.crud.toolkit import ListParams, audit, list_params
from app.modules.lms.common import course_for, user_names
from app.modules.lms.coursework_rules import effective_status, learner_visible
from app.modules.lms.files import file_key, storage_for
from app.modules.lms.filetypes import (
    ALLOWED_EXTENSIONS,
    SNIFF_BYTES,
    clean_filename,
    file_type_for,
    max_bytes,
)
from app.modules.lms.learning_rules import (
    active_student_id,
    assigned_course_ids,
    student_may_see_course,
)
from app.modules.lms.models import (
    Assignment,
    AssignmentEvaluation,
    AssignmentEvent,
    AssignmentResource,
    AssignmentRubricCriterion,
    AssignmentSubmission,
    AssignmentSubmissionFile,
    ContentFile,
    Course,
)
from app.modules.lms.progress import _cohort
from app.modules.people.models import StudentProfile

router = APIRouter(tags=["lms-coursework"])

STAFF_STATUSES = ("not_started", "overdue", "closed", "submitted", "under_review", "evaluated")
MAX_RESOURCES = 20
MAX_CRITERIA = 20
ORPHAN_UPLOADS_PER_FILE_SLOT = 3  # unsubmitted uploads a student may hold = max_files * this
Marks = Annotated[float, Field(ge=0, le=100000)]
EDITABLE = ("draft", "scheduled")
SCHEDULE_GRACE = timedelta(seconds=30)  # a publish time this close to now means "publish now"


def _dec(value: float) -> Decimal:
    return Decimal(str(round(value, 2)))


def _aware(value: datetime | None) -> datetime | None:
    if value is not None and value.tzinfo is None:
        raise ValueError("Use a date and time with a timezone")
    return value


def _now() -> datetime:
    return datetime.now(UTC)


# ----------------------------------------------------------------------------- schemas
class CriterionIn(StrictRequest):
    title: Annotated[str, Field(min_length=1, max_length=200)]
    description: Annotated[str, Field(max_length=1000)] | None = None
    max_marks: Annotated[float, Field(gt=0, le=100000)]


def _extensions(value: list[str] | None) -> list[str] | None:
    if value is None:
        return None
    cleaned = sorted({v.strip().lower().lstrip(".") for v in value if v.strip()})
    unknown = [v for v in cleaned if v not in ALLOWED_EXTENSIONS]
    if unknown:
        raise ValueError(f"Unsupported file type: {', '.join(unknown)}")
    return cleaned or None


class AssignmentCreate(StrictRequest):
    title: Annotated[str, Field(min_length=1, max_length=200)]
    instructions: Annotated[str, Field(max_length=20000)] = ""
    max_marks: Annotated[float, Field(gt=0, le=100000)]
    due_at: datetime | None = None
    allow_text: bool = True
    allow_file: bool = True
    allow_late: bool = False
    allow_resubmission: bool = False
    max_files: Annotated[int, Field(ge=1, le=10)] = 5
    max_file_mb: Annotated[int, Field(ge=1, le=200)] = 25
    allowed_extensions: list[str] | None = None
    rubric: Annotated[list[CriterionIn], Field(max_length=MAX_CRITERIA)] = Field(
        default_factory=list
    )

    _tz = field_validator("due_at")(_aware)
    _ext = field_validator("allowed_extensions")(_extensions)

    @model_validator(mode="after")
    def _one_type(self) -> "AssignmentCreate":
        if not (self.allow_text or self.allow_file):
            raise ValueError("Allow at least one submission type (text or file)")
        return self


class AssignmentUpdate(StrictRequest):
    title: Annotated[str, Field(min_length=1, max_length=200)] | None = None
    instructions: Annotated[str, Field(max_length=20000)] | None = None
    max_marks: Annotated[float, Field(gt=0, le=100000)] | None = None
    due_at: datetime | None = None
    publish_at: datetime | None = None  # scheduled assignments only
    allow_text: bool | None = None
    allow_file: bool | None = None
    allow_late: bool | None = None
    allow_resubmission: bool | None = None
    max_files: Annotated[int, Field(ge=1, le=10)] | None = None
    max_file_mb: Annotated[int, Field(ge=1, le=200)] | None = None
    allowed_extensions: list[str] | None = None
    rubric: Annotated[list[CriterionIn], Field(max_length=MAX_CRITERIA)] | None = (
        None  # None = keep
    )
    version: int | None = None

    _tz = field_validator("due_at", "publish_at")(_aware)
    _ext = field_validator("allowed_extensions")(_extensions)


class PublishIn(StrictRequest):
    publish_at: datetime | None = None  # omitted/now: publish immediately; future: schedule

    _tz = field_validator("publish_at")(_aware)


class ResourcesIn(StrictRequest):
    file_ids: Annotated[list[uuid.UUID], Field(max_length=MAX_RESOURCES)]


class ScoreIn(StrictRequest):
    criterion_id: uuid.UUID
    marks: Marks
    comment: Annotated[str, Field(max_length=1000)] | None = None


class EvaluationIn(StrictRequest):
    marks: Marks | None = None  # simple assignments; ignored (computed) when a rubric exists
    feedback: Annotated[str, Field(max_length=5000)] | None = None
    release: bool = False  # True returns the result to the student
    scores: Annotated[list[ScoreIn], Field(max_length=MAX_CRITERIA)] | None = None
    reason: Annotated[str, Field(max_length=500)] | None = (
        None  # required to change a returned result
    )


class SubmitIn(StrictRequest):
    text_response: Annotated[str, Field(max_length=20000)] | None = None
    file_ids: Annotated[list[uuid.UUID], Field(max_length=10)] = Field(default_factory=list)
    client_token: Annotated[str, Field(min_length=8, max_length=64)] | None = None


class FileRef(CamelModel):
    id: uuid.UUID
    filename: str
    extension: str
    content_type: str
    size_bytes: int | None = None
    inline: bool = False


class CriterionOut(CamelModel):
    id: uuid.UUID
    title: str
    description: str | None = None
    max_marks: float
    position: int


class AssignmentOut(CamelModel):
    id: uuid.UUID
    course_id: uuid.UUID
    title: str
    instructions: str
    max_marks: float
    due_at: datetime | None = None
    publish_at: datetime | None = None
    published_at: datetime | None = None
    closed_at: datetime | None = None
    archived_at: datetime | None = None
    allow_text: bool
    allow_file: bool
    allow_late: bool
    allow_resubmission: bool
    max_files: int
    max_file_mb: int
    allowed_extensions: list[str] | None = None
    status: str  # draft | scheduled | published | closed | archived (effective)
    version: int
    created_at: datetime
    updated_at: datetime
    resources: list[FileRef] = Field(default_factory=list)
    rubric: list[CriterionOut] = Field(default_factory=list)
    # analytics (list view): students the caller may see
    enrolled: int | None = None
    submitted: int | None = None
    evaluated: int | None = None
    late: int | None = None
    pending_evaluation: int | None = None
    average_marks: float | None = None


class ScoreOut(CamelModel):
    criterion_id: uuid.UUID
    title: str
    max_marks: float
    marks: float
    comment: str | None = None


class AttemptOut(CamelModel):
    id: uuid.UUID
    attempt_no: int
    text_response: str | None = None
    is_late: bool
    status: str
    submitted_at: datetime
    files: list[FileRef] = Field(default_factory=list)
    marks: float | None = None
    feedback: str | None = None
    evaluated_at: datetime | None = None
    scores: list[ScoreOut] = Field(default_factory=list)
    evaluation_revisions: int = 0  # staff view


class StaffSubmissionRow(CamelModel):
    student_id: uuid.UUID
    full_name: str
    enrollment_no: str
    batch_name: str
    section_name: str | None = None
    status: str
    attempts: int
    latest_submission_id: uuid.UUID | None = None
    submitted_at: datetime | None = None
    is_late: bool = False
    marks: float | None = None


class SubmissionSummary(CamelModel):
    enrolled: int  # eligible students (in the caller's scope)
    not_submitted: int
    submitted: int  # students with at least one attempt
    awaiting_review: int
    under_review: int
    evaluated: int
    late: int
    pending_evaluation: int
    submission_percent: int
    average_marks: float | None = None


class SubmissionListOut(CamelModel):
    assignment: AssignmentOut
    summary: SubmissionSummary
    students: list[StaffSubmissionRow]


class StudentSubmissionDetail(CamelModel):
    assignment: AssignmentOut
    student: StaffSubmissionRow
    attempts: list[AttemptOut]


class EvaluationRevisionOut(CamelModel):
    revision: int
    marks: float | None = None
    feedback: str | None = None
    released: bool
    reason: str | None = None
    evaluated_by_name: str | None = None
    created_at: datetime
    scores: list[ScoreOut] = Field(default_factory=list)


class LearnAssignmentItem(CamelModel):
    id: uuid.UUID
    course_id: uuid.UUID
    course_title: str
    title: str
    due_at: datetime | None = None
    max_marks: float
    # not_started | submitted | under_review | evaluated | overdue | closed
    status: str
    lifecycle: str  # published | closed
    is_late: bool = False
    marks: float | None = None  # only once the evaluation is returned
    attempts: int = 0
    last_submitted_at: datetime | None = None


class LearnAssignmentDetail(LearnAssignmentItem):
    instructions: str
    allow_text: bool
    allow_file: bool
    allow_late: bool
    allow_resubmission: bool
    max_files: int
    max_file_mb: int
    allowed_extensions: list[str] | None = None
    resources: list[FileRef] = Field(default_factory=list)
    rubric: list[CriterionOut] = Field(default_factory=list)
    attempts_list: list[AttemptOut] = Field(default_factory=list)
    can_submit: bool
    cannot_submit_reason: str | None = None
    feedback: str | None = None  # latest returned feedback
    evaluated_at: datetime | None = None


class UploadedFileOut(CamelModel):
    file: FileRef


# ----------------------------------------------------------------------------- helpers
def _ref(f: ContentFile) -> FileRef:
    from app.modules.lms.filetypes import BY_EXTENSION

    kind = BY_EXTENSION.get(f.extension)
    return FileRef(
        id=f.id,
        filename=f.original_filename,
        extension=f.extension,
        content_type=f.content_type,
        size_bytes=f.size_bytes,
        inline=bool(kind and kind.inline),
    )


async def _resources(ctx: AuthContext, ids: list[uuid.UUID]) -> dict[uuid.UUID, list[FileRef]]:
    out: dict[uuid.UUID, list[FileRef]] = {i: [] for i in ids}
    if not ids:
        return out
    rows = (
        await ctx.db.execute(
            select(AssignmentResource.assignment_id, ContentFile)
            .join(ContentFile, ContentFile.id == AssignmentResource.file_id)
            .where(AssignmentResource.assignment_id.in_(ids), ContentFile.status == "ready")
            .order_by(AssignmentResource.position)
        )
    ).all()
    for aid, f in rows:
        out[aid].append(_ref(f))
    return out


async def _rubric(ctx: AuthContext, ids: list[uuid.UUID]) -> dict[uuid.UUID, list[CriterionOut]]:
    out: dict[uuid.UUID, list[CriterionOut]] = {i: [] for i in ids}
    if not ids:
        return out
    rows = (
        await ctx.db.execute(
            select(AssignmentRubricCriterion)
            .where(AssignmentRubricCriterion.assignment_id.in_(ids))
            .order_by(AssignmentRubricCriterion.position)
        )
    ).scalars()
    for c in rows:
        out[c.assignment_id].append(
            CriterionOut(
                id=c.id,
                title=c.title,
                description=c.description,
                max_marks=float(c.max_marks),
                position=c.position,
            )
        )
    return out


def _assignment_out(
    a: Assignment,
    resources: list[FileRef],
    rubric: list[CriterionOut],
    stats: dict[str, Any] | None = None,
) -> AssignmentOut:
    s = stats or {}
    return AssignmentOut(
        id=a.id,
        course_id=a.course_id,
        title=a.title,
        instructions=a.instructions,
        max_marks=float(a.max_marks),
        due_at=a.due_at,
        publish_at=a.publish_at,
        published_at=a.published_at,
        closed_at=a.closed_at,
        archived_at=a.archived_at,
        allow_text=a.allow_text,
        allow_file=a.allow_file,
        allow_late=a.allow_late,
        allow_resubmission=a.allow_resubmission,
        max_files=a.max_files,
        max_file_mb=a.max_file_mb,
        allowed_extensions=list(a.allowed_extensions) if a.allowed_extensions else None,
        status=effective_status(a, _now()),
        version=a.version,
        created_at=a.created_at,
        updated_at=a.updated_at,
        resources=resources,
        rubric=rubric,
        enrolled=s.get("enrolled"),
        submitted=s.get("submitted"),
        evaluated=s.get("evaluated"),
        late=s.get("late"),
        pending_evaluation=s.get("pending_evaluation"),
        average_marks=s.get("average_marks"),
    )


async def full_out(ctx: AuthContext, a: Assignment) -> AssignmentOut:
    return _assignment_out(
        a, (await _resources(ctx, [a.id]))[a.id], (await _rubric(ctx, [a.id]))[a.id]
    )


async def log_event(
    ctx: AuthContext,
    a: Assignment,
    event: str,
    from_status: str | None,
    to_status: str | None,
    details: dict[str, Any] | None = None,
) -> None:
    ctx.db.add(
        AssignmentEvent(
            tenant_id=ctx.tenant_id,
            assignment_id=a.id,
            event=event,
            from_status=from_status,
            to_status=to_status,
            details=details or {},
            actor_user_id=ctx.user_id,
        )
    )
    await ctx.db.flush()


async def staff_assignment(
    ctx: AuthContext,
    assignment_id: uuid.UUID,
    permission: str,
    *,
    write: bool = False,
    lock: bool = False,
) -> tuple[Assignment, Course]:
    stmt = select(Assignment).where(Assignment.id == assignment_id)
    if lock:
        stmt = stmt.with_for_update()
    a = (await ctx.db.execute(stmt)).scalar_one_or_none()
    if a is None:
        raise NotFoundError("Assignment not found")
    course = await course_for(ctx, a.course_id, permission, write=write)  # 404 out of scope
    return a, course


def _status_of(
    latest: AssignmentSubmission | None,
    due_at: datetime | None,
    now: datetime,
    closed: bool = False,
) -> str:
    if latest is not None:
        return latest.status
    if closed:
        return "closed"
    return "overdue" if due_at is not None and now > due_at else "not_started"


async def _latest(
    ctx: AuthContext, assignment_ids: list[uuid.UUID], student_ids: list[uuid.UUID]
) -> tuple[
    dict[tuple[uuid.UUID, uuid.UUID], AssignmentSubmission], dict[tuple[uuid.UUID, uuid.UUID], int]
]:
    """Latest attempt and attempt count per (assignment, student)."""
    latest: dict[tuple[uuid.UUID, uuid.UUID], AssignmentSubmission] = {}
    counts: dict[tuple[uuid.UUID, uuid.UUID], int] = {}
    if not assignment_ids or not student_ids:
        return latest, counts
    rows = (
        await ctx.db.execute(
            select(AssignmentSubmission)
            .where(
                AssignmentSubmission.assignment_id.in_(assignment_ids),
                AssignmentSubmission.student_id.in_(student_ids),
            )
            .order_by(AssignmentSubmission.attempt_no)
        )
    ).scalars()
    for s in rows:
        key = (s.assignment_id, s.student_id)
        latest[key] = s  # ascending attempt_no: the last one wins
        counts[key] = counts.get(key, 0) + 1
    return latest, counts


def stats_for(
    assignment_id: uuid.UUID,
    student_ids: list[uuid.UUID],
    latest: dict[tuple[uuid.UUID, uuid.UUID], AssignmentSubmission],
) -> dict[str, Any]:
    """Analytics of one assignment over the students the caller may see."""
    mine = [latest[(assignment_id, s)] for s in student_ids if (assignment_id, s) in latest]
    evaluated = [m for m in mine if m.status == "evaluated"]
    marks = [float(m.marks) for m in evaluated if m.marks is not None]
    return {
        "enrolled": len(student_ids),
        "submitted": len(mine),
        "evaluated": len(evaluated),
        "late": sum(1 for m in mine if m.is_late),
        "pending_evaluation": len(mine) - len(evaluated),
        "average_marks": round(sum(marks) / len(marks), 2) if marks else None,
    }


def _scores_out(raw: list[dict[str, Any]], rubric: dict[uuid.UUID, CriterionOut]) -> list[ScoreOut]:
    out: list[ScoreOut] = []
    for item in raw:
        try:
            cid = uuid.UUID(str(item["criterionId"]))
        except (KeyError, ValueError):
            continue
        crit = rubric.get(cid)
        if crit is None:
            continue
        out.append(
            ScoreOut(
                criterion_id=cid,
                title=crit.title,
                max_marks=crit.max_marks,
                marks=float(item.get("marks", 0)),
                comment=item.get("comment"),
            )
        )
    return out


async def _attempts(
    ctx: AuthContext, a: Assignment, student_id: uuid.UUID, *, learner: bool
) -> list[AttemptOut]:
    """Attempts oldest first. A learner only sees marks, scores and feedback once returned."""
    subs = list(
        (
            await ctx.db.execute(
                select(AssignmentSubmission)
                .where(
                    AssignmentSubmission.assignment_id == a.id,
                    AssignmentSubmission.student_id == student_id,
                )
                .order_by(AssignmentSubmission.attempt_no)
            )
        ).scalars()
    )
    if not subs:
        return []
    ids = [s.id for s in subs]
    files: dict[uuid.UUID, list[FileRef]] = {i: [] for i in ids}
    for sid, f in (
        await ctx.db.execute(
            select(AssignmentSubmissionFile.submission_id, ContentFile)
            .join(ContentFile, ContentFile.id == AssignmentSubmissionFile.file_id)
            .where(AssignmentSubmissionFile.submission_id.in_(ids))
            .order_by(AssignmentSubmissionFile.position)
        )
    ).all():
        files[sid].append(_ref(f))
    latest_eval: dict[uuid.UUID, AssignmentEvaluation] = {}
    revisions: dict[uuid.UUID, int] = {}
    for ev in (
        await ctx.db.execute(
            select(AssignmentEvaluation)
            .where(AssignmentEvaluation.submission_id.in_(ids))
            .order_by(AssignmentEvaluation.revision)
        )
    ).scalars():
        latest_eval[ev.submission_id] = ev
        revisions[ev.submission_id] = revisions.get(ev.submission_id, 0) + 1
    rubric = {c.id: c for c in (await _rubric(ctx, [a.id]))[a.id]}
    out: list[AttemptOut] = []
    for s in subs:
        visible = not learner or s.status == "evaluated"
        ev = latest_eval.get(s.id)
        out.append(
            AttemptOut(
                id=s.id,
                attempt_no=s.attempt_no,
                text_response=s.text_response,
                is_late=s.is_late,
                status=s.status,
                submitted_at=s.submitted_at,
                files=files[s.id],
                marks=float(s.marks) if visible and s.marks is not None else None,
                feedback=s.feedback if visible else None,
                evaluated_at=s.evaluated_at if visible else None,
                scores=_scores_out(ev.scores, rubric) if visible and ev else [],
                evaluation_revisions=0 if learner else revisions.get(s.id, 0),
            )
        )
    return out


async def _replace_rubric(
    ctx: AuthContext, a: Assignment, criteria: list[CriterionIn], max_marks: Decimal
) -> None:
    """Replace the rubric (only before publication, so no evaluation refers to it)."""
    total = sum((_dec(c.max_marks) for c in criteria), Decimal(0))
    if criteria and total != max_marks:
        raise BusinessRuleError(
            f"The criteria add up to {total:g} marks but the assignment is worth {max_marks:g}. "
            "Adjust them so they match.",
            code="RUBRIC_TOTAL_MISMATCH",
        )
    await ctx.db.execute(
        delete(AssignmentRubricCriterion).where(AssignmentRubricCriterion.assignment_id == a.id)
    )
    for position, c in enumerate(criteria, start=1):
        ctx.db.add(
            AssignmentRubricCriterion(
                tenant_id=ctx.tenant_id,
                assignment_id=a.id,
                title=c.title,
                description=c.description,
                max_marks=_dec(c.max_marks),
                position=position,
            )
        )
    await ctx.db.flush()


async def _check_rubric_total(ctx: AuthContext, a: Assignment) -> None:
    total = await ctx.db.scalar(
        select(func.coalesce(func.sum(AssignmentRubricCriterion.max_marks), 0)).where(
            AssignmentRubricCriterion.assignment_id == a.id
        )
    )
    has = await ctx.db.scalar(
        select(func.count())
        .select_from(AssignmentRubricCriterion)
        .where(AssignmentRubricCriterion.assignment_id == a.id)
    )
    if has and Decimal(total) != a.max_marks:
        raise BusinessRuleError(
            "The rubric criteria no longer add up to the maximum marks. Fix the rubric first.",
            code="RUBRIC_TOTAL_MISMATCH",
        )


# ============================================================================= STAFF
@router.get(
    "/courses/{course_id}/coursework",
    response_model=Envelope[list[AssignmentOut]],
    summary="Assignments of a course, with analytics for the students you may see",
)
async def list_assignments(
    course_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.COURSE_VIEW)),
) -> dict[str, Any]:
    course = await course_for(ctx, course_id, P.COURSE_VIEW)
    rows = list(
        (
            await ctx.db.execute(
                select(Assignment)
                .where(Assignment.course_id == course_id)
                .order_by(Assignment.created_at.desc())
            )
        ).scalars()
    )
    ids = [a.id for a in rows]
    cohort = [r[0] for r in await _cohort(ctx, course)] if rows else []
    latest, _ = await _latest(ctx, ids, cohort)
    resources = await _resources(ctx, ids)
    rubric = await _rubric(ctx, ids)
    return ok(
        [
            _assignment_out(a, resources[a.id], rubric[a.id], stats_for(a.id, cohort, latest))
            for a in rows
        ]
    )


@router.post(
    "/courses/{course_id}/coursework",
    response_model=Envelope[AssignmentOut],
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(write_rate_limit)],
    summary="Create a draft assignment",
)
async def create_assignment(
    course_id: uuid.UUID,
    body: AssignmentCreate,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CONTENT_MANAGE)),
) -> dict[str, Any]:
    await course_for(ctx, course_id, P.COURSE_CONTENT_MANAGE, write=True)
    a = Assignment(
        tenant_id=ctx.tenant_id,
        course_id=course_id,
        title=body.title,
        instructions=body.instructions,
        max_marks=_dec(body.max_marks),
        due_at=body.due_at,
        allow_text=body.allow_text,
        allow_file=body.allow_file,
        allow_late=body.allow_late,
        allow_resubmission=body.allow_resubmission,
        max_files=body.max_files,
        max_file_mb=body.max_file_mb,
        allowed_extensions=body.allowed_extensions,
        status="draft",
        created_by=ctx.user_id,
        updated_by=ctx.user_id,
    )
    ctx.db.add(a)
    await ctx.db.flush()
    await _replace_rubric(ctx, a, body.rubric, a.max_marks)
    await ctx.db.refresh(a)
    await audit(ctx, "lms.assignment.created", "assignment", a.id, {"courseId": str(course_id)})
    await log_event(ctx, a, "created", None, "draft")
    out = await full_out(ctx, a)
    await ctx.db.commit()
    return ok(out)


@router.get(
    "/coursework/{assignment_id}",
    response_model=Envelope[AssignmentOut],
    summary="An assignment (staff view, drafts included)",
)
async def get_assignment(
    assignment_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.COURSE_VIEW)),
) -> dict[str, Any]:
    a, _ = await staff_assignment(ctx, assignment_id, P.COURSE_VIEW)
    return ok(await full_out(ctx, a))


@router.patch(
    "/coursework/{assignment_id}",
    response_model=Envelope[AssignmentOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Edit a DRAFT or SCHEDULED assignment",
)
async def update_assignment(
    assignment_id: uuid.UUID,
    body: AssignmentUpdate,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CONTENT_MANAGE)),
) -> dict[str, Any]:
    a, _ = await staff_assignment(
        ctx, assignment_id, P.COURSE_CONTENT_MANAGE, write=True, lock=True
    )
    if effective_status(a, _now()) not in EDITABLE:
        raise ConflictError(
            "A published assignment can no longer be edited. You can extend its deadline, "
            "close it or archive it.",
            code="NOT_EDITABLE",
        )
    if body.version is not None and body.version != a.version:
        raise ConflictError("Someone else changed this assignment.", code="STALE_VERSION")
    sent = body.model_fields_set - {"version", "rubric"}
    required = {
        "title",
        "instructions",
        "max_marks",
        "allow_text",
        "allow_file",
        "allow_late",
        "allow_resubmission",
        "max_files",
        "max_file_mb",
    }
    for name in sent:
        value = getattr(body, name)
        if name in required and value is None:
            raise ValidationFailedError(f"{name} cannot be empty")
        if name == "publish_at":
            if a.status != "scheduled" or value is None or value <= _now():
                raise ValidationFailedError(
                    "A scheduled assignment needs a publish time in the future"
                )
        setattr(a, name, _dec(value) if name == "max_marks" else value)
    if not (a.allow_text or a.allow_file):
        raise ValidationFailedError("Allow at least one submission type (text or file)")
    if "rubric" in body.model_fields_set and body.rubric is not None:
        await _replace_rubric(ctx, a, body.rubric, a.max_marks)
    elif "max_marks" in sent:
        await _check_rubric_total(ctx, a)
    a.version += 1
    a.updated_by = ctx.user_id
    await ctx.db.flush()
    await ctx.db.refresh(a)
    changed = sorted(sent | ({"rubric"} if "rubric" in body.model_fields_set else set()))
    await audit(ctx, "lms.assignment.updated", "assignment", a.id, {"fields": changed})
    await log_event(ctx, a, "updated", a.status, a.status, {"fields": changed})
    out = await full_out(ctx, a)
    await ctx.db.commit()
    return ok(out)


@router.delete(
    "/coursework/{assignment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(write_rate_limit)],
    summary="Delete a DRAFT assignment",
)
async def delete_assignment(
    assignment_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CONTENT_MANAGE)),
) -> Response:
    a, _ = await staff_assignment(
        ctx, assignment_id, P.COURSE_CONTENT_MANAGE, write=True, lock=True
    )
    if a.status != "draft":
        raise ConflictError(
            "Only a draft can be deleted. Archive an assignment that students have seen.",
            code="NOT_DRAFT",
        )
    await audit(ctx, "lms.assignment.deleted", "assignment", a.id, {"courseId": str(a.course_id)})
    await ctx.db.delete(a)
    await ctx.db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/coursework/{assignment_id}/publish",
    response_model=Envelope[AssignmentOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Publish now, or schedule publication for a future time",
)
async def publish_assignment(
    assignment_id: uuid.UUID,
    body: PublishIn | None = None,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CONTENT_MANAGE)),
) -> dict[str, Any]:
    a, _ = await staff_assignment(
        ctx, assignment_id, P.COURSE_CONTENT_MANAGE, write=True, lock=True
    )
    now = _now()
    before = effective_status(a, now)
    if before not in EDITABLE:
        raise ConflictError("This assignment is already published.", code="ALREADY_PUBLISHED")
    if not a.instructions.strip():
        raise BusinessRuleError("Write the instructions before publishing.", code="NOT_PUBLISHABLE")
    await _check_rubric_total(ctx, a)
    when = (body.publish_at if body else None) or now
    if a.due_at is not None and a.due_at <= max(when, now):
        raise BusinessRuleError(
            "The deadline must be after the publication time. Edit the deadline first.",
            code="DEADLINE_BEFORE_PUBLISH",
        )
    a.updated_by = ctx.user_id
    a.version += 1
    if when > now + SCHEDULE_GRACE:
        a.status, a.publish_at = "scheduled", when
        action, event = "lms.assignment.scheduled", "scheduled"
    else:
        a.status, a.published_at = "published", now
        action, event = "lms.assignment.published", "published"
    await ctx.db.flush()
    await ctx.db.refresh(a)
    await audit(
        ctx,
        action,
        "assignment",
        a.id,
        {
            "courseId": str(a.course_id),
            "publishAt": a.publish_at.isoformat() if a.publish_at else None,
        },
    )
    await log_event(
        ctx,
        a,
        event,
        before,
        a.status,
        {"publishAt": a.publish_at.isoformat() if a.publish_at else None},
    )
    out = await full_out(ctx, a)
    await ctx.db.commit()
    return ok(out)


@router.put(
    "/coursework/{assignment_id}/resources",
    response_model=Envelope[AssignmentOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Set the reference files (already uploaded to the course)",
)
async def set_resources(
    assignment_id: uuid.UUID,
    body: ResourcesIn,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CONTENT_MANAGE)),
) -> dict[str, Any]:
    a, _ = await staff_assignment(
        ctx, assignment_id, P.COURSE_CONTENT_MANAGE, write=True, lock=True
    )
    if a.status == "archived":
        raise ConflictError("An archived assignment cannot be changed.", code="NOT_EDITABLE")
    ids = list(dict.fromkeys(body.file_ids))
    if ids:
        ok_ids = set(
            (
                await ctx.db.execute(
                    select(ContentFile.id).where(
                        ContentFile.id.in_(ids),
                        ContentFile.course_id == a.course_id,
                        ContentFile.status == "ready",
                        ContentFile.id.not_in(select(AssignmentSubmissionFile.file_id)),
                        ContentFile.created_by.not_in(select(StudentProfile.user_id)),
                    )
                )
            ).scalars()
        )
        if ok_ids != set(ids):
            raise ValidationFailedError(
                "Every reference file must be a finished upload of this course.",
                details=[{"field": "fileIds", "message": "Unknown or unavailable file"}],
            )
    await ctx.db.execute(delete(AssignmentResource).where(AssignmentResource.assignment_id == a.id))
    for position, fid in enumerate(ids, start=1):
        ctx.db.add(
            AssignmentResource(
                tenant_id=ctx.tenant_id, assignment_id=a.id, file_id=fid, position=position
            )
        )
    await ctx.db.flush()
    await audit(ctx, "lms.assignment.resources_changed", "assignment", a.id, {"files": len(ids)})
    await log_event(ctx, a, "resources_changed", a.status, a.status, {"files": len(ids)})
    out = await full_out(ctx, a)
    await ctx.db.commit()
    return ok(out)


def _row(
    cohort_row: Any,
    latest: AssignmentSubmission | None,
    attempts: int,
    due_at: datetime | None,
    now: datetime,
    closed: bool,
) -> StaffSubmissionRow:
    sid, name, enrollment_no, batch_name, section_name = cohort_row
    return StaffSubmissionRow(
        student_id=sid,
        full_name=name,
        enrollment_no=enrollment_no,
        batch_name=batch_name,
        section_name=section_name,
        status=_status_of(latest, due_at, now, closed),
        attempts=attempts,
        latest_submission_id=latest.id if latest else None,
        submitted_at=latest.submitted_at if latest else None,
        is_late=bool(latest and latest.is_late),
        marks=float(latest.marks) if latest and latest.marks is not None else None,
    )


@router.get(
    "/coursework/{assignment_id}/submissions",
    response_model=Envelope[SubmissionListOut],
    summary="Submission status of every student you may see (search, filters, paging)",
)
async def list_submissions(
    assignment_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CONTENT_MANAGE)),
    params: ListParams = Depends(list_params),
) -> dict[str, Any]:
    a, course = await staff_assignment(ctx, assignment_id, P.COURSE_CONTENT_MANAGE)
    cohort = await _cohort(ctx, course)
    ids = [r[0] for r in cohort]
    latest, counts = await _latest(ctx, [a.id], ids)
    now = _now()
    closed = effective_status(a, now) in ("closed", "archived")
    rows = [
        _row(r, latest.get((a.id, r[0])), counts.get((a.id, r[0]), 0), a.due_at, now, closed)
        for r in cohort
    ]
    stats = stats_for(a.id, ids, latest)
    tally = {s: sum(1 for r in rows if r.status == s) for s in STAFF_STATUSES}
    summary = SubmissionSummary(
        enrolled=stats["enrolled"],
        not_submitted=len(rows) - stats["submitted"],
        submitted=stats["submitted"],
        awaiting_review=tally["submitted"],
        under_review=tally["under_review"],
        evaluated=stats["evaluated"],
        late=stats["late"],
        pending_evaluation=stats["pending_evaluation"],
        submission_percent=round(100 * stats["submitted"] / len(rows)) if rows else 0,
        average_marks=stats["average_marks"],
    )
    if params.status == "pending_evaluation":
        rows = [r for r in rows if r.status in ("submitted", "under_review")]
    elif params.status in STAFF_STATUSES:
        rows = [r for r in rows if r.status == params.status]
    if params.raw.get("late") == "true":
        rows = [r for r in rows if r.is_late]
    if params.q:
        needle = params.q.lower()
        rows = [
            r for r in rows if needle in r.full_name.lower() or needle in r.enrollment_no.lower()
        ]
    page = rows[params.offset : params.offset + params.page_size]
    return ok(
        SubmissionListOut(assignment=await full_out(ctx, a), summary=summary, students=page),
        {"total": len(rows), "page": params.page, "pageSize": params.page_size},
    )


@router.get(
    "/coursework/{assignment_id}/submissions/students/{student_id}",
    response_model=Envelope[StudentSubmissionDetail],
    summary="Every attempt of one student (text, files, marks, rubric scores, feedback)",
)
async def student_submissions(
    assignment_id: uuid.UUID,
    student_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CONTENT_MANAGE)),
) -> dict[str, Any]:
    a, course = await staff_assignment(ctx, assignment_id, P.COURSE_CONTENT_MANAGE)
    cohort = await _cohort(ctx, course, student_id)
    if not cohort:  # not in this course's audience or outside the caller's scope
        raise NotFoundError("Student not found")
    latest, counts = await _latest(ctx, [a.id], [student_id])
    key = (a.id, student_id)
    now = _now()
    return ok(
        StudentSubmissionDetail(
            assignment=await full_out(ctx, a),
            student=_row(
                cohort[0],
                latest.get(key),
                counts.get(key, 0),
                a.due_at,
                now,
                effective_status(a, now) in ("closed", "archived"),
            ),
            attempts=await _attempts(ctx, a, student_id, learner=False),
        )
    )


async def _submission_for_staff(
    ctx: AuthContext, a: Assignment, course: Course, submission_id: uuid.UUID, *, lock: bool = False
) -> AssignmentSubmission:
    stmt = select(AssignmentSubmission).where(
        AssignmentSubmission.id == submission_id, AssignmentSubmission.assignment_id == a.id
    )
    if lock:
        stmt = stmt.with_for_update()
    sub = (await ctx.db.execute(stmt)).scalar_one_or_none()
    if sub is None or not await _cohort(ctx, course, sub.student_id):
        raise NotFoundError("Submission not found")  # also for a student outside the caller's scope
    return sub


def _revision_out(
    ev: AssignmentEvaluation, names: dict[uuid.UUID, str], rubric: dict[uuid.UUID, CriterionOut]
) -> EvaluationRevisionOut:
    return EvaluationRevisionOut(
        revision=ev.revision,
        marks=float(ev.marks) if ev.marks is not None else None,
        feedback=ev.feedback,
        released=ev.released,
        reason=ev.reason,
        evaluated_by_name=names.get(ev.evaluated_by) if ev.evaluated_by else None,
        created_at=ev.created_at,
        scores=_scores_out(ev.scores, rubric),
    )


@router.get(
    "/coursework/{assignment_id}/submissions/{submission_id}/evaluations",
    response_model=Envelope[list[EvaluationRevisionOut]],
    summary="Evaluation history of a submission (every save and return, newest first)",
)
async def evaluation_history(
    assignment_id: uuid.UUID,
    submission_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CONTENT_MANAGE)),
) -> dict[str, Any]:
    a, course = await staff_assignment(ctx, assignment_id, P.COURSE_CONTENT_MANAGE)
    sub = await _submission_for_staff(ctx, a, course, submission_id)
    rows = list(
        (
            await ctx.db.execute(
                select(AssignmentEvaluation)
                .where(AssignmentEvaluation.submission_id == sub.id)
                .order_by(AssignmentEvaluation.revision.desc())
            )
        ).scalars()
    )
    names = await user_names(ctx, [r.evaluated_by for r in rows])
    rubric = {c.id: c for c in (await _rubric(ctx, [a.id]))[a.id]}
    return ok([_revision_out(r, names, rubric) for r in rows])


@router.put(
    "/coursework/{assignment_id}/submissions/{submission_id}/evaluation",
    response_model=Envelope[AttemptOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Save an evaluation (under review) or return it to the student (release)",
)
async def evaluate_submission(
    assignment_id: uuid.UUID,
    submission_id: uuid.UUID,
    body: EvaluationIn,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CONTENT_MANAGE)),
) -> dict[str, Any]:
    a, course = await staff_assignment(ctx, assignment_id, P.COURSE_CONTENT_MANAGE)
    sub = await _submission_for_staff(ctx, a, course, submission_id, lock=True)
    newer = await ctx.db.scalar(
        select(func.count())
        .select_from(AssignmentSubmission)
        .where(
            AssignmentSubmission.assignment_id == a.id,
            AssignmentSubmission.student_id == sub.student_id,
            AssignmentSubmission.attempt_no > sub.attempt_no,
        )
    )
    if newer:
        raise ConflictError(
            "The student submitted again. Evaluate the latest attempt.", code="NOT_LATEST_ATTEMPT"
        )
    re_evaluation = sub.status == "evaluated"
    if re_evaluation:
        if not body.release:
            raise ConflictError(
                "This result was already returned. Save with 'Return to student' to change it.",
                code="ALREADY_RETURNED",
            )
        if len((body.reason or "").strip()) < 3:
            raise BusinessRuleError(
                "Give a reason for changing a result that was already returned.",
                code="REASON_REQUIRED",
            )

    criteria = (await _rubric(ctx, [a.id]))[a.id]
    by_id = {c.id: c for c in criteria}
    score_rows: list[dict[str, Any]] = []
    if criteria:
        given = {s.criterion_id: s for s in (body.scores or [])}
        if len(given) != len(body.scores or []) or set(given) - set(by_id):
            raise ValidationFailedError("Scores must be given once for each rubric criterion.")
        for cid, s in given.items():
            if _dec(s.marks) > _dec(by_id[cid].max_marks):
                raise BusinessRuleError(
                    f"'{by_id[cid].title}' is worth at most {by_id[cid].max_marks:g} marks.",
                    code="MARKS_EXCEED_MAX",
                )
            score_rows.append(
                {
                    "criterionId": str(cid),
                    "marks": float(_dec(s.marks)),
                    "comment": (s.comment or "").strip() or None,
                }
            )
        if body.release and set(given) != set(by_id):
            raise BusinessRuleError(
                "Score every criterion before returning the result.", code="MARKS_REQUIRED"
            )
        marks: Decimal | None = (
            sum((Decimal(str(r["marks"])) for r in score_rows), Decimal(0)) if score_rows else None
        )
    else:
        if body.scores:
            raise ValidationFailedError("This assignment has no rubric.")
        marks = _dec(body.marks) if body.marks is not None else None
    if marks is not None and marks > a.max_marks:
        raise BusinessRuleError(
            f"Marks cannot exceed the maximum of {a.max_marks:g}.", code="MARKS_EXCEED_MAX"
        )
    if body.release and marks is None:
        raise BusinessRuleError(
            "Enter the marks before returning the result.", code="MARKS_REQUIRED"
        )

    before = {"marks": float(sub.marks) if sub.marks is not None else None, "status": sub.status}
    now = _now()
    sub.marks = marks
    sub.feedback = (body.feedback or "").strip() or None
    if sub.reviewed_at is None:
        sub.reviewed_by, sub.reviewed_at = ctx.user_id, now
    if body.release:
        sub.status = "evaluated"
        sub.evaluated_by, sub.evaluated_at = ctx.user_id, now
    else:
        sub.status = "under_review"
    revision = (
        await ctx.db.scalar(
            select(func.coalesce(func.max(AssignmentEvaluation.revision), 0)).where(
                AssignmentEvaluation.submission_id == sub.id
            )
        )
        or 0
    ) + 1
    ctx.db.add(
        AssignmentEvaluation(
            tenant_id=ctx.tenant_id,
            submission_id=sub.id,
            revision=revision,
            marks=marks,
            feedback=sub.feedback,
            scores=score_rows,
            released=body.release,
            reason=(body.reason or "").strip() or None,
            evaluated_by=ctx.user_id,
        )
    )
    await ctx.db.flush()
    await ctx.db.refresh(sub)
    action = (
        "lms.assignment.re_evaluated"
        if re_evaluation
        else "lms.assignment.evaluated"
        if body.release
        else "lms.assignment.evaluation_saved"
    )
    await audit(
        ctx,
        action,
        "assignment_submission",
        sub.id,
        {"assignmentId": str(a.id), "attemptNo": sub.attempt_no, "revision": revision},
        before_state=before,
        after_state={"marks": float(marks) if marks is not None else None, "status": sub.status},
        reason=(body.reason or "").strip() or None,
    )
    attempts = await _attempts(ctx, a, sub.student_id, learner=False)
    out = next(x for x in attempts if x.id == sub.id)
    await ctx.db.commit()
    return ok(out)


# ============================================================================= STUDENT
async def _learner_assignment(
    ctx: AuthContext, assignment_id: uuid.UUID
) -> tuple[Assignment, Course, uuid.UUID]:
    student_id = await active_student_id(ctx)
    if student_id is None:
        raise NotFoundError("Assignment not found")
    a = (
        await ctx.db.execute(
            select(Assignment).where(Assignment.id == assignment_id, learner_visible(_now()))
        )
    ).scalar_one_or_none()
    course = await ctx.db.get(Course, a.course_id) if a else None
    if a is None or course is None or not await student_may_see_course(ctx, course):
        raise NotFoundError("This assignment is not available.")
    return a, course, student_id


def _can_submit(
    a: Assignment, latest: AssignmentSubmission | None, now: datetime
) -> tuple[bool, str | None]:
    if effective_status(a, now) != "published":
        return False, "Submissions are closed for this assignment."
    if latest is not None and latest.status == "evaluated":
        return False, "Your submission has been evaluated."
    if latest is not None and not a.allow_resubmission:
        return False, "You have already submitted. Resubmission is not allowed for this assignment."
    if a.due_at is not None and now > a.due_at and not a.allow_late:
        return False, "The deadline has passed and late submissions are not accepted."
    return True, None


def _learn_item(
    a: Assignment,
    course_title: str,
    latest: AssignmentSubmission | None,
    attempts: int,
    now: datetime,
) -> dict[str, Any]:
    released = latest is not None and latest.status == "evaluated"
    lifecycle = effective_status(a, now)
    return {
        "id": a.id,
        "course_id": a.course_id,
        "course_title": course_title,
        "title": a.title,
        "due_at": a.due_at,
        "max_marks": float(a.max_marks),
        "status": _status_of(latest, a.due_at, now, lifecycle == "closed"),
        "lifecycle": lifecycle,
        "is_late": bool(latest and latest.is_late),
        "marks": float(latest.marks) if released and latest and latest.marks is not None else None,
        "attempts": attempts,
        "last_submitted_at": latest.submitted_at if latest else None,
    }


async def learner_items(
    ctx: AuthContext, student_id: uuid.UUID, now: datetime
) -> list[dict[str, Any]]:
    """The student's visible assignments with their state (shared by the list and the dashboard)."""
    rows = (
        await ctx.db.execute(
            select(Assignment, Course.title)
            .join(Course, Course.id == Assignment.course_id)
            .where(
                learner_visible(now),
                Course.status == "published",
                Course.id.in_(assigned_course_ids(student_id)),
            )
            .order_by(Assignment.due_at.asc().nulls_last(), Assignment.title)
        )
    ).all()
    latest, counts = await _latest(ctx, [a.id for a, _ in rows], [student_id])
    return [
        _learn_item(a, t, latest.get((a.id, student_id)), counts.get((a.id, student_id), 0), now)
        for a, t in rows
    ]


@router.get(
    "/learn/coursework",
    response_model=Envelope[list[LearnAssignmentItem]],
    summary="My assignments (published, from the courses I currently see)",
)
async def my_assignments(
    ctx: AuthContext = Depends(require_permission(P.LMS_LEARNING_ACCESS)),
) -> dict[str, Any]:
    student_id = await active_student_id(ctx)
    if student_id is None:
        return ok([])
    return ok([LearnAssignmentItem(**i) for i in await learner_items(ctx, student_id, _now())])


async def _learn_detail(
    ctx: AuthContext, a: Assignment, course: Course, student_id: uuid.UUID
) -> LearnAssignmentDetail:
    latest, counts = await _latest(ctx, [a.id], [student_id])
    key = (a.id, student_id)
    last = latest.get(key)
    now = _now()
    can, reason = _can_submit(a, last, now)
    released = last is not None and last.status == "evaluated"
    return LearnAssignmentDetail(
        **_learn_item(a, course.title, last, counts.get(key, 0), now),
        instructions=a.instructions,
        allow_text=a.allow_text,
        allow_file=a.allow_file,
        allow_late=a.allow_late,
        allow_resubmission=a.allow_resubmission,
        max_files=a.max_files,
        max_file_mb=a.max_file_mb,
        allowed_extensions=list(a.allowed_extensions) if a.allowed_extensions else None,
        resources=(await _resources(ctx, [a.id]))[a.id],
        rubric=(await _rubric(ctx, [a.id]))[a.id],
        attempts_list=await _attempts(ctx, a, student_id, learner=True),
        can_submit=can,
        cannot_submit_reason=reason,
        feedback=last.feedback if released and last else None,
        evaluated_at=last.evaluated_at if released and last else None,
    )


@router.get(
    "/learn/coursework/{assignment_id}",
    response_model=Envelope[LearnAssignmentDetail],
    summary="An assignment with my submission history, marks and feedback",
)
async def my_assignment(
    assignment_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.LMS_LEARNING_ACCESS)),
) -> dict[str, Any]:
    a, course, student_id = await _learner_assignment(ctx, assignment_id)
    return ok(await _learn_detail(ctx, a, course, student_id))


@router.put(
    "/learn/coursework/{assignment_id}/files",
    response_model=Envelope[UploadedFileOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Upload one file for a submission (raw bytes; use the returned id when submitting)",
)
async def upload_submission_file(
    assignment_id: uuid.UUID,
    request: Request,
    filename: str = Query(min_length=1, max_length=255),
    ctx: AuthContext = Depends(require_permission(P.LMS_LEARNING_ACCESS)),
) -> dict[str, Any]:
    a, course, student_id = await _learner_assignment(ctx, assignment_id)
    if not a.allow_file:
        raise BusinessRuleError("This assignment does not accept files.", code="FILES_NOT_ALLOWED")
    latest, _ = await _latest(ctx, [a.id], [student_id])
    can, reason = _can_submit(a, latest.get((a.id, student_id)), _now())
    if not can:
        raise BusinessRuleError(reason or "Submissions are closed.", code="SUBMISSION_CLOSED")
    try:
        name, extension = clean_filename(filename)
        kind = file_type_for(extension)
    except ValueError as exc:
        raise ValidationFailedError(
            str(exc),
            details=[{"field": "filename", "message": str(exc)}],
            code="FILE_TYPE_NOT_ALLOWED",
        ) from exc
    if kind.category == "video":
        raise ValidationFailedError(
            "Videos cannot be submitted. Share a link in your text answer instead.",
            code="FILE_TYPE_NOT_ALLOWED",
        )
    if a.allowed_extensions and extension not in a.allowed_extensions:
        raise ValidationFailedError(
            f"This assignment accepts only: {', '.join('.' + e for e in a.allowed_extensions)}.",
            code="FILE_TYPE_NOT_ALLOWED",
        )
    # Abuse cap: unsubmitted uploads of this student in this course (cleaned up after 24 h).
    pending = await ctx.db.scalar(
        select(func.count())
        .select_from(ContentFile)
        .where(
            ContentFile.course_id == course.id,
            ContentFile.created_by == ctx.user_id,
            ContentFile.status == "ready",
            ContentFile.id.not_in(select(AssignmentSubmissionFile.file_id)),
        )
    )
    if (pending or 0) >= a.max_files * ORPHAN_UPLOADS_PER_FILE_SLOT:
        raise BusinessRuleError(
            "You have too many files waiting to be submitted. Submit, or remove some, then try again.",
            code="TOO_MANY_UPLOADS",
        )
    settings = request.app.state.settings
    limit = min(a.max_file_mb * 1024 * 1024, max_bytes(settings, kind.category))
    declared = request.headers.get("content-length")
    if declared is not None and declared.isdigit() and int(declared) > limit:
        raise BusinessRuleError(
            f"Files can be at most {limit // (1024 * 1024)} MB for this assignment.",
            code="FILE_TOO_LARGE",
        )
    if declared is not None and declared.isdigit():  # plan limits, early on the declared size
        await limits.ensure_upload(ctx.db, ctx.tenant_id, ctx.user_type, int(declared))
    storage = storage_for(request)
    file_id = uuid.uuid4()
    key = file_key(ctx.tenant_id, file_id)
    tenant_id, user_id, course_id, backend = (
        ctx.tenant_id,
        ctx.user_id,
        course.id,
        settings.storage_backend,
    )
    try:
        size, digest = await storage.put_stream(key, request.stream(), max_bytes=limit)
    except StorageLimitExceeded as exc:
        raise BusinessRuleError(
            f"Files can be at most {limit // (1024 * 1024)} MB for this assignment.",
            code="FILE_TOO_LARGE",
        ) from exc
    if size == 0:
        await storage.delete(key)
        raise ValidationFailedError("The file is empty")
    try:  # plan limits again on the real size (the declared one can be missing or wrong)
        await limits.ensure_upload(ctx.db, ctx.tenant_id, ctx.user_type, size)
    except AppError:
        await storage.delete(key)
        raise
    head = bytearray()
    async for block in storage.iter_range(key, 0, min(size, SNIFF_BYTES) - 1):
        head.extend(block)
    if not kind.matches(bytes(head)):
        await storage.delete(key)
        raise BusinessRuleError(
            f"The file content does not look like a .{extension} file.", code="FILE_TYPE_MISMATCH"
        )
    f = ContentFile(
        id=file_id,
        tenant_id=tenant_id,
        course_id=course_id,
        storage_backend=backend,
        storage_key=key,
        original_filename=name,
        extension=extension,
        category=kind.category,
        content_type=kind.content_type,
        declared_size_bytes=size,
        size_bytes=size,
        sha256=digest,
        part_size_bytes=size,
        part_count=1,
        status="ready",
        created_by=user_id,
        updated_by=user_id,
        completed_at=_now(),
    )
    ctx.db.add(f)
    await ctx.db.flush()
    await ctx.db.refresh(f)
    out = UploadedFileOut(file=_ref(f))
    await ctx.db.commit()
    return ok(out)


@router.delete(
    "/learn/coursework/{assignment_id}/files/{file_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(write_rate_limit)],
    summary="Discard one of my uploads that has not been submitted yet",
)
async def discard_upload(
    assignment_id: uuid.UUID,
    file_id: uuid.UUID,
    request: Request,
    ctx: AuthContext = Depends(require_permission(P.LMS_LEARNING_ACCESS)),
) -> Response:
    _a, course, _student = await _learner_assignment(ctx, assignment_id)
    f = (
        await ctx.db.execute(
            select(ContentFile)
            .where(
                ContentFile.id == file_id,
                ContentFile.course_id == course.id,
                ContentFile.created_by == ctx.user_id,
                ContentFile.status == "ready",
                ContentFile.id.not_in(select(AssignmentSubmissionFile.file_id)),
            )
            .with_for_update()
        )
    ).scalar_one_or_none()
    if f is None:
        raise NotFoundError("File not found")
    await storage_for(request).delete(f.storage_key)
    f.status = "deleted"
    f.deleted_at = _now()
    await ctx.db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/learn/coursework/{assignment_id}/submit",
    response_model=Envelope[LearnAssignmentDetail],
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(write_rate_limit)],
    summary="Submit my work (a new attempt when resubmission is allowed)",
)
async def submit_assignment(
    assignment_id: uuid.UUID,
    body: SubmitIn,
    ctx: AuthContext = Depends(require_permission(P.LMS_LEARNING_ACCESS)),
) -> dict[str, Any]:
    a, course, student_id = await _learner_assignment(ctx, assignment_id)
    if body.client_token:
        # A repeated click or a network retry sends the same token: answer with the attempt that
        # already exists instead of creating (or rejecting) a second one.
        existing = await ctx.db.scalar(
            select(AssignmentSubmission.id).where(
                AssignmentSubmission.assignment_id == a.id,
                AssignmentSubmission.student_id == student_id,
                AssignmentSubmission.client_token == body.client_token,
            )
        )
        if existing is not None:
            return ok(await _learn_detail(ctx, a, course, student_id))
    latest, _ = await _latest(ctx, [a.id], [student_id])
    last = latest.get((a.id, student_id))
    now = _now()
    can, reason = _can_submit(a, last, now)
    if not can:
        raise BusinessRuleError(reason or "Submissions are closed.", code="SUBMISSION_CLOSED")
    text = (body.text_response or "").strip()
    file_ids = list(dict.fromkeys(body.file_ids))
    if text and not a.allow_text:
        raise BusinessRuleError(
            "This assignment does not accept a text answer.", code="TEXT_NOT_ALLOWED"
        )
    if file_ids and not a.allow_file:
        raise BusinessRuleError("This assignment does not accept files.", code="FILES_NOT_ALLOWED")
    if len(file_ids) > a.max_files:
        raise BusinessRuleError(
            f"You can attach at most {a.max_files} files to this assignment.", code="TOO_MANY_FILES"
        )
    if not text and not file_ids:
        raise ValidationFailedError("Write an answer or attach a file before submitting.")
    if file_ids:
        mine = set(
            (
                await ctx.db.execute(
                    select(ContentFile.id).where(
                        ContentFile.id.in_(file_ids),
                        ContentFile.course_id == course.id,
                        ContentFile.status == "ready",
                        ContentFile.created_by == ctx.user_id,
                        ContentFile.id.not_in(select(AssignmentSubmissionFile.file_id)),
                    )
                )
            ).scalars()
        )
        if mine != set(file_ids):
            raise ValidationFailedError(
                "One of the files is not available. Upload it again.",
                details=[{"field": "fileIds", "message": "Unknown or already used file"}],
            )
    sub = AssignmentSubmission(
        tenant_id=ctx.tenant_id,
        assignment_id=a.id,
        student_id=student_id,
        attempt_no=(last.attempt_no + 1) if last else 1,
        text_response=text or None,
        is_late=a.due_at is not None and now > a.due_at,
        status="submitted",
        client_token=body.client_token,
    )
    ctx.db.add(sub)
    try:
        await ctx.db.flush()
    except IntegrityError as exc:  # same token or same attempt number sent twice at once
        await ctx.db.rollback()
        raise ConflictError(
            "Your submission was already received. Reload the page to see it.",
            code="DUPLICATE_SUBMISSION",
        ) from exc
    for position, fid in enumerate(file_ids, start=1):
        ctx.db.add(
            AssignmentSubmissionFile(
                tenant_id=ctx.tenant_id, submission_id=sub.id, file_id=fid, position=position
            )
        )
    await ctx.db.flush()
    await audit(
        ctx,
        "lms.assignment.submitted",
        "assignment_submission",
        sub.id,
        {
            "assignmentId": str(a.id),
            "attemptNo": sub.attempt_no,
            "late": sub.is_late,
            "files": len(file_ids),
        },
    )
    out = await _learn_detail(ctx, a, course, student_id)
    await ctx.db.commit()
    return ok(out)
