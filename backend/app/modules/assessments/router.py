"""Staff API for the question bank (Phase 1): banks, questions and immutable versions."""

import uuid
from typing import Any

from fastapi import APIRouter, Depends, Request, status
from pydantic import Field
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.authz.context import AuthContext
from app.authz.dependencies import require_permission
from app.authz.permissions import P
from app.core.errors import ConflictError, NotFoundError
from app.core.responses import Envelope, ok
from app.core.schemas import CamelModel, StrictRequest
from app.modules.assessments.analytics import router as analytics_router
from app.modules.assessments.authoring import router as authoring_router
from app.modules.assessments.calendar_feed import router as calendar_router
from app.modules.assessments.grading_staff import router as grading_router
from app.modules.assessments.imports import router as imports_router
from app.modules.assessments.learner import router as learner_router
from app.modules.assessments.models import (
    Question,
    QuestionBank,
    QuestionKey,
    QuestionOption,
    QuestionVersion,
)
from app.modules.assessments.proctoring import router as proctoring_router
from app.modules.assessments.progress import router as progress_router
from app.modules.assessments.question_store import insert_version
from app.modules.assessments.rules import (
    QuestionCreate,
    QuestionUpdate,
    StaffQuestionOut,
)
from app.modules.crud.ratelimit import write_rate_limit
from app.modules.crud.toolkit import (
    apply_search,
    apply_sort,
    audit,
    integrity_to_conflict,
    list_params,
    paginate,
)

router = APIRouter(tags=["assessments"])
router.include_router(authoring_router)
router.include_router(learner_router)
router.include_router(proctoring_router)
router.include_router(grading_router)
router.include_router(calendar_router)
router.include_router(progress_router)
router.include_router(imports_router)
router.include_router(analytics_router)

_READ = P.ASSESSMENT_READ
_MANAGE = P.ASSESSMENT_MANAGE


# ----------------------------------------------------------------------------- schemas
class BankCreate(StrictRequest):
    name: str = Field(min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=2000)
    course_id: uuid.UUID | None = None


class BankUpdate(StrictRequest):
    name: str | None = Field(default=None, min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=2000)
    status: str | None = Field(default=None, pattern="^(active|archived)$")
    version: int


class BankOut(CamelModel):
    id: uuid.UUID
    name: str
    description: str | None = None
    course_id: uuid.UUID | None = None
    status: str
    question_count: int = 0
    version: int
    created_at: str
    updated_at: str


class SetStatus(StrictRequest):
    status: str = Field(pattern="^(active|archived)$")
    version: int


def _bank_out(b: QuestionBank, count: int) -> BankOut:
    return BankOut(
        id=b.id,
        name=b.name,
        description=b.description,
        course_id=b.course_id,
        status=b.status,
        question_count=count,
        version=b.version,
        created_at=b.created_at.isoformat(),
        updated_at=b.updated_at.isoformat(),
    )


def _stale() -> ConflictError:
    return ConflictError(
        "This was changed by someone else. Refresh and try again.", code="STALE_VERSION"
    )


# ----------------------------------------------------------------------------- banks
_BANK_SORT = {
    "name": QuestionBank.name,
    "createdAt": QuestionBank.created_at,
    "updatedAt": QuestionBank.updated_at,
}


@router.get(
    "/question-banks", response_model=Envelope[list[BankOut]], summary="List question banks"
)
async def list_banks(
    request: Request, ctx: AuthContext = Depends(require_permission(_READ))
) -> dict[str, Any]:
    lp = list_params(request)
    count_sq = (
        select(func.count(Question.id))
        .where(Question.bank_id == QuestionBank.id, Question.status == "active")
        .scalar_subquery()
    )
    stmt = select(QuestionBank, count_sq)
    stmt = stmt.where(QuestionBank.status == (lp.status or "active"))
    stmt = apply_search(stmt, lp.q, [QuestionBank.name, QuestionBank.description])
    stmt = apply_sort(stmt, lp.sort, _BANK_SORT, default="name")
    rows, meta = await paginate(ctx.db, stmt, lp)
    return ok([_bank_out(b, int(n or 0)) for b, n in rows], meta)


@router.post(
    "/question-banks",
    response_model=Envelope[BankOut],
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(write_rate_limit)],
    summary="Create a question bank",
)
async def create_bank(
    body: BankCreate, ctx: AuthContext = Depends(require_permission(_MANAGE))
) -> dict[str, Any]:
    bank = QuestionBank(
        tenant_id=ctx.tenant_id,
        name=body.name.strip(),
        description=body.description,
        course_id=body.course_id,
        created_by=ctx.user_id,
        updated_by=ctx.user_id,
    )
    ctx.db.add(bank)
    try:
        await ctx.db.flush()
    except IntegrityError as exc:
        raise integrity_to_conflict(
            exc, {"uq_question_banks_name": f"A bank named {body.name!r} already exists"}
        ) from exc
    await audit(ctx, "assessment.bank.created", "question_bank", bank.id, {"name": bank.name})
    await ctx.db.commit()
    await ctx.db.refresh(bank)
    return ok(_bank_out(bank, 0))


async def _bank(ctx: AuthContext, bank_id: uuid.UUID, *, lock: bool = False) -> QuestionBank:
    bank = await ctx.db.get(QuestionBank, bank_id, with_for_update=lock)
    if bank is None:
        raise NotFoundError("Question bank not found")
    return bank


@router.patch(
    "/question-banks/{bank_id}",
    response_model=Envelope[BankOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Rename, describe, archive or restore a question bank",
)
async def update_bank(
    bank_id: uuid.UUID, body: BankUpdate, ctx: AuthContext = Depends(require_permission(_MANAGE))
) -> dict[str, Any]:
    bank = await _bank(ctx, bank_id, lock=True)
    if bank.version != body.version:
        raise _stale()
    if body.name is not None:
        bank.name = body.name.strip()
    if "description" in body.model_fields_set:
        bank.description = body.description
    if body.status is not None:
        bank.status = body.status
    bank.version += 1
    bank.updated_by = ctx.user_id
    try:
        await ctx.db.flush()
    except IntegrityError as exc:
        raise integrity_to_conflict(
            exc, {"uq_question_banks_name": "A bank with this name already exists"}
        ) from exc
    await audit(ctx, "assessment.bank.updated", "question_bank", bank.id, {"status": bank.status})
    count = await ctx.db.scalar(
        select(func.count(Question.id)).where(
            Question.bank_id == bank.id, Question.status == "active"
        )
    )
    await ctx.db.commit()
    await ctx.db.refresh(bank)
    return ok(_bank_out(bank, int(count or 0)))


# ----------------------------------------------------------------------------- questions
async def _staff_out(ctx: AuthContext, q: Question) -> StaffQuestionOut:
    v = (
        await ctx.db.execute(
            select(QuestionVersion).where(
                QuestionVersion.question_id == q.id,
                QuestionVersion.version_no == q.current_version_no,
            )
        )
    ).scalar_one()
    options = (
        (
            await ctx.db.execute(
                select(QuestionOption.text)
                .where(QuestionOption.question_version_id == v.id)
                .order_by(QuestionOption.position)
            )
        )
        .scalars()
        .all()
    )
    key = (
        await ctx.db.execute(select(QuestionKey).where(QuestionKey.question_version_id == v.id))
    ).scalar_one()
    return StaffQuestionOut(
        id=str(q.id),
        bank_id=str(q.bank_id),
        status=q.status,
        version=q.version,
        version_no=v.version_no,
        qtype=v.qtype,
        stem=v.stem,
        passage=v.passage,
        difficulty=v.difficulty,
        topic=v.topic,
        tags=list(v.tags),
        marks=float(v.marks),
        options=list(options),
        key=key.key,
        explanation=key.explanation,
        created_at=q.created_at.isoformat(),
        updated_at=q.updated_at.isoformat(),
    )


async def _insert_version(
    ctx: AuthContext, q: Question, version_no: int, body: QuestionCreate | QuestionUpdate
) -> None:
    await insert_version(ctx, q, version_no, body)


@router.get(
    "/question-banks/{bank_id}/questions",
    response_model=Envelope[list[StaffQuestionOut]],
    summary="List the questions of a bank",
)
async def list_questions(
    bank_id: uuid.UUID, request: Request, ctx: AuthContext = Depends(require_permission(_READ))
) -> dict[str, Any]:
    await _bank(ctx, bank_id)
    lp = list_params(request)
    stmt = (
        select(Question, QuestionVersion)
        .join(
            QuestionVersion,
            (QuestionVersion.question_id == Question.id)
            & (QuestionVersion.version_no == Question.current_version_no),
        )
        .where(Question.bank_id == bank_id, Question.status == (lp.status or "active"))
    )
    for name, col in (("qtype", QuestionVersion.qtype), ("difficulty", QuestionVersion.difficulty)):
        value = lp.raw.get(name)
        if value:
            stmt = stmt.where(col == value)
    tag = (lp.raw.get("tag") or "").strip().lower()
    if tag:
        stmt = stmt.where(QuestionVersion.tags.contains([tag]))
    stmt = apply_search(stmt, lp.q, [QuestionVersion.stem, QuestionVersion.topic])
    stmt = apply_sort(
        stmt,
        lp.sort,
        {
            "createdAt": Question.created_at,
            "updatedAt": Question.updated_at,
            "marks": QuestionVersion.marks,
        },
        default="-updatedAt",
    )
    rows, meta = await paginate(ctx.db, stmt, lp)
    return ok([await _staff_out(ctx, q) for q, _ in rows], meta)


@router.post(
    "/question-banks/{bank_id}/questions",
    response_model=Envelope[StaffQuestionOut],
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(write_rate_limit)],
    summary="Add a question to a bank",
)
async def create_question(
    bank_id: uuid.UUID,
    body: QuestionCreate,
    ctx: AuthContext = Depends(require_permission(_MANAGE)),
) -> dict[str, Any]:
    bank = await _bank(ctx, bank_id)
    if bank.status != "active":
        raise ConflictError("This bank is archived.", code="BANK_ARCHIVED")
    q = Question(
        tenant_id=ctx.tenant_id,
        bank_id=bank_id,
        current_version_no=1,
        created_by=ctx.user_id,
        updated_by=ctx.user_id,
    )
    ctx.db.add(q)
    await ctx.db.flush()
    await _insert_version(ctx, q, 1, body)
    await audit(ctx, "assessment.question.created", "question", q.id, {"qtype": body.qtype})
    await ctx.db.commit()
    await ctx.db.refresh(q)
    return ok(await _staff_out(ctx, q))


async def _question(ctx: AuthContext, question_id: uuid.UUID, *, lock: bool = False) -> Question:
    q = await ctx.db.get(Question, question_id, with_for_update=lock)
    if q is None:
        raise NotFoundError("Question not found")
    return q


@router.get(
    "/questions/{question_id}",
    response_model=Envelope[StaffQuestionOut],
    summary="Get a question with its answer key (staff only)",
)
async def get_question(
    question_id: uuid.UUID, ctx: AuthContext = Depends(require_permission(_READ))
) -> dict[str, Any]:
    return ok(await _staff_out(ctx, await _question(ctx, question_id)))


@router.put(
    "/questions/{question_id}",
    response_model=Envelope[StaffQuestionOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Edit a question (stores a new immutable version)",
)
async def update_question(
    question_id: uuid.UUID,
    body: QuestionUpdate,
    ctx: AuthContext = Depends(require_permission(_MANAGE)),
) -> dict[str, Any]:
    q = await _question(ctx, question_id, lock=True)
    if q.version != body.version:
        raise _stale()
    if q.status != "active":
        raise ConflictError("Restore the question before editing it.", code="QUESTION_ARCHIVED")
    await _insert_version(ctx, q, q.current_version_no + 1, body)
    q.current_version_no += 1
    q.version += 1
    q.updated_by = ctx.user_id
    await audit(
        ctx, "assessment.question.updated", "question", q.id, {"versionNo": q.current_version_no}
    )
    await ctx.db.commit()
    await ctx.db.refresh(q)
    return ok(await _staff_out(ctx, q))


@router.post(
    "/questions/{question_id}/status",
    response_model=Envelope[StaffQuestionOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Archive or restore a question",
)
async def set_question_status(
    question_id: uuid.UUID,
    body: SetStatus,
    ctx: AuthContext = Depends(require_permission(_MANAGE)),
) -> dict[str, Any]:
    q = await _question(ctx, question_id, lock=True)
    if q.version != body.version:
        raise _stale()
    q.status = body.status
    q.version += 1
    q.updated_by = ctx.user_id
    await audit(ctx, f"assessment.question.{body.status}", "question", q.id)
    await ctx.db.commit()
    await ctx.db.refresh(q)
    return ok(await _staff_out(ctx, q))
