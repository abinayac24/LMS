"""Staff API for bulk question import (Phase 6): PDF / CSV / Excel -> drafts -> human review -> bank.

Nothing here creates a question until a person approves a draft. The uploaded file itself is never
stored (only its SHA-256, which makes re-uploading the same file a no-op). Every route has exactly
one authorization marker.
"""

import asyncio
import hashlib
import io
import uuid
from typing import Any, Literal

from fastapi import APIRouter, Depends, Query, Request, Response, status
from pydantic.alias_generators import to_camel
from sqlalchemy import delete, func, select

from app.authz.context import AuthContext
from app.authz.dependencies import require_permission
from app.authz.permissions import P
from app.core.errors import ConflictError, NotFoundError, ValidationFailedError
from app.core.responses import Envelope, ok
from app.core.schemas import CamelModel, StrictRequest
from app.modules.assessments import import_parsers as parsers
from app.modules.assessments.models import (
    Question,
    QuestionBank,
    QuestionDraft,
    QuestionImportBatch,
)
from app.modules.assessments.question_store import insert_version
from app.modules.assessments.rules import QuestionCreate
from app.modules.crud.ratelimit import write_rate_limit
from app.modules.crud.toolkit import audit

router = APIRouter(tags=["assessments"])

_READ = P.ASSESSMENT_READ
_MANAGE = P.ASSESSMENT_MANAGE


# ----------------------------------------------------------------------------- schemas
class Counts(CamelModel):
    needs_review: int = 0
    ready: int = 0
    with_errors: int = 0
    approved: int = 0
    rejected: int = 0


class BatchOut(CamelModel):
    id: str
    bank_id: str
    source: str
    filename: str
    total: int
    warnings: list[str]
    counts: Counts
    created_at: str
    replayed: bool = False


class DraftOut(CamelModel):
    id: str
    position: int
    source_ref: str | None
    payload: dict[str, Any]
    confidence: float
    warnings: list[str]
    errors: list[str]
    status: str
    question_id: str | None


class BatchDetail(BatchOut):
    drafts: list[DraftOut]


class DraftStatus(StrictRequest):
    status: Literal["rejected", "needs_review"]


class ApproveBody(StrictRequest):
    draft_ids: list[uuid.UUID] | None = None


class ApproveOut(CamelModel):
    approved: int
    skipped: int
    skipped_reasons: list[str]


# ----------------------------------------------------------------------------- helpers
def _draft_out(d: QuestionDraft) -> DraftOut:
    return DraftOut(
        id=str(d.id),
        position=d.position,
        source_ref=d.source_ref,
        payload={to_camel(k): v for k, v in d.payload.items()},
        confidence=float(d.confidence),
        warnings=list(d.warnings),
        errors=list(d.errors),
        status=d.status,
        question_id=str(d.question_id) if d.question_id else None,
    )


async def _counts(ctx: AuthContext, batch_ids: list[uuid.UUID]) -> dict[uuid.UUID, Counts]:
    if not batch_ids:
        return {}
    has_err = func.jsonb_array_length(QuestionDraft.errors) > 0
    rows = (
        await ctx.db.execute(
            select(
                QuestionDraft.batch_id,
                func.count().filter(QuestionDraft.status == "approved"),
                func.count().filter(QuestionDraft.status == "rejected"),
                func.count().filter((QuestionDraft.status == "needs_review") & has_err),
                func.count().filter((QuestionDraft.status == "needs_review") & ~has_err),
            )
            .where(QuestionDraft.batch_id.in_(batch_ids))
            .group_by(QuestionDraft.batch_id)
        )
    ).all()
    out = {bid: Counts() for bid in batch_ids}
    for bid, approved, rejected, errs, ready in rows:
        out[bid] = Counts(
            needs_review=int(errs) + int(ready),
            ready=int(ready),
            with_errors=int(errs),
            approved=int(approved),
            rejected=int(rejected),
        )
    return out


def _batch_out(b: QuestionImportBatch, counts: Counts, *, replayed: bool = False) -> BatchOut:
    return BatchOut(
        id=str(b.id),
        bank_id=str(b.bank_id),
        source=b.source,
        filename=b.filename,
        total=b.total,
        warnings=list(b.warnings),
        counts=counts,
        created_at=b.created_at.isoformat(),
        replayed=replayed,
    )


async def _bank(ctx: AuthContext, bank_id: uuid.UUID) -> QuestionBank:
    bank = await ctx.db.get(QuestionBank, bank_id)
    if bank is None:
        raise NotFoundError("Question bank not found")
    return bank


async def _batch(
    ctx: AuthContext, batch_id: uuid.UUID, *, lock: bool = False
) -> QuestionImportBatch:
    b = await ctx.db.get(QuestionImportBatch, batch_id, with_for_update=lock)
    if b is None:
        raise NotFoundError("Import not found")
    return b


def _problem(exc: parsers.ImportProblem) -> ValidationFailedError:
    return ValidationFailedError(exc.message, code=exc.code)


async def _read_body(request: Request) -> bytes:
    declared = request.headers.get("content-length")
    if declared and declared.isdigit() and int(declared) > parsers.MAX_FILE_BYTES:
        raise _problem(parsers.ImportProblem("FILE_TOO_LARGE", "The file is larger than 10 MB."))
    buf = bytearray()
    async for chunk in request.stream():
        buf += chunk
        if len(buf) > parsers.MAX_FILE_BYTES:
            raise _problem(
                parsers.ImportProblem("FILE_TOO_LARGE", "The file is larger than 10 MB.")
            )
    if not buf:
        raise _problem(parsers.ImportProblem("EMPTY_FILE", "The file is empty."))
    return bytes(buf)


# ----------------------------------------------------------------------------- template
@router.get(
    "/question-imports/template",
    summary="Download the CSV or Excel import template",
    response_class=Response,
)
async def template(
    fmt: Literal["csv", "xlsx"] = Query("csv", alias="format"),
    ctx: AuthContext = Depends(require_permission(_READ)),
) -> Response:
    if fmt == "csv":
        import csv

        out = io.StringIO()
        w = csv.writer(out)
        w.writerow(parsers.TEMPLATE_HEADERS)
        w.writerows(parsers.TEMPLATE_ROWS)
        return Response(
            out.getvalue().encode("utf-8-sig"),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="question-import-template.csv"'},
        )
    import openpyxl

    wb = openpyxl.Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = "Questions"
    ws.append(parsers.TEMPLATE_HEADERS)
    for r in parsers.TEMPLATE_ROWS:
        ws.append(r)
    help_ = wb.create_sheet("How to fill")
    for line in (
        "One question per row. Only 'question' is required; the rest depend on the type.",
        "type: single_mcq, multi_mcq, true_false, fill_blank, short_answer, descriptive.",
        "option_a..option_f: the choices (MCQ). correct: the letter(s), e.g. B or A,C.",
        "true_false: put True or False in 'correct'.",
        "fill_blank: write ___ in the question for each blank; 'answer' holds the accepted "
        "answers, blanks separated by ; and alternatives by |.",
        "short_answer: 'answer' holds accepted answers separated by |.",
        "descriptive: graded manually; 'rubric' is guidance for the grader.",
        "marks, difficulty (easy/medium/hard), topic, tags (comma separated), explanation: optional.",
        "Every row becomes a DRAFT you review before it enters the bank.",
    ):
        help_.append([line])
    buf = io.BytesIO()
    wb.save(buf)
    return Response(
        buf.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="question-import-template.xlsx"'},
    )


# ----------------------------------------------------------------------------- upload
@router.post(
    "/question-banks/{bank_id}/imports",
    response_model=Envelope[BatchOut],
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(write_rate_limit)],
    summary="Upload a PDF, CSV or Excel file; extracted questions are staged for review",
)
async def upload(
    bank_id: uuid.UUID,
    request: Request,
    response: Response,
    filename: str = Query(min_length=1, max_length=200),
    ctx: AuthContext = Depends(require_permission(_MANAGE)),
) -> dict[str, Any]:
    bank = await _bank(ctx, bank_id)
    if bank.status != "active":
        raise ConflictError("This bank is archived.", code="BANK_ARCHIVED")
    name = filename.replace("\\", "/").rsplit("/", 1)[-1].strip()[:200] or "upload"
    data = await _read_body(request)
    try:
        kind = parsers.sniff_kind(name, data)
    except parsers.ImportProblem as exc:
        raise _problem(exc) from exc

    digest = hashlib.sha256(data).hexdigest()
    existing = (
        await ctx.db.execute(
            select(QuestionImportBatch).where(
                QuestionImportBatch.bank_id == bank_id, QuestionImportBatch.file_sha256 == digest
            )
        )
    ).scalar_one_or_none()
    if existing is not None:  # idempotent per file: the same file is never staged twice
        response.status_code = status.HTTP_200_OK
        counts = (await _counts(ctx, [existing.id]))[existing.id]
        return ok(_batch_out(existing, counts, replayed=True))

    try:
        parsed, notes = await asyncio.to_thread(parsers.parse_upload, kind, data)
    except parsers.ImportProblem as exc:
        raise _problem(exc) from exc

    batch = QuestionImportBatch(
        tenant_id=ctx.tenant_id,
        bank_id=bank_id,
        source=kind,
        filename=name,
        file_sha256=digest,
        total=len(parsed),
        warnings=notes,
        created_by=ctx.user_id,
    )
    ctx.db.add(batch)
    await ctx.db.flush()
    for i, p in enumerate(parsed, start=1):
        ctx.db.add(
            QuestionDraft(
                tenant_id=ctx.tenant_id,
                batch_id=batch.id,
                position=i,
                source_ref=p.source_ref,
                payload=p.payload,
                confidence=p.confidence,
                warnings=p.warnings,
                errors=parsers.check_payload(p.payload),
            )
        )
    await audit(
        ctx,
        "assessment.question_import.created",
        "question_import",
        batch.id,
        {"source": kind, "total": len(parsed)},
    )
    await ctx.db.commit()
    await ctx.db.refresh(batch)
    counts = (await _counts(ctx, [batch.id]))[batch.id]
    return ok(_batch_out(batch, counts))


# ----------------------------------------------------------------------------- read
@router.get(
    "/question-banks/{bank_id}/imports",
    response_model=Envelope[list[BatchOut]],
    summary="List the imports of a bank",
)
async def list_imports(
    bank_id: uuid.UUID, ctx: AuthContext = Depends(require_permission(_READ))
) -> dict[str, Any]:
    await _bank(ctx, bank_id)
    rows = (
        (
            await ctx.db.execute(
                select(QuestionImportBatch)
                .where(QuestionImportBatch.bank_id == bank_id)
                .order_by(QuestionImportBatch.created_at.desc())
                .limit(50)
            )
        )
        .scalars()
        .all()
    )
    counts = await _counts(ctx, [b.id for b in rows])
    return ok([_batch_out(b, counts[b.id]) for b in rows])


@router.get(
    "/question-imports/{batch_id}",
    response_model=Envelope[BatchDetail],
    summary="One import with its drafts",
)
async def get_import(
    batch_id: uuid.UUID, ctx: AuthContext = Depends(require_permission(_READ))
) -> dict[str, Any]:
    b = await _batch(ctx, batch_id)
    drafts = (
        (
            await ctx.db.execute(
                select(QuestionDraft)
                .where(QuestionDraft.batch_id == batch_id)
                .order_by(QuestionDraft.position)
            )
        )
        .scalars()
        .all()
    )
    counts = (await _counts(ctx, [b.id]))[b.id]
    base = _batch_out(b, counts)
    return ok(BatchDetail(**base.model_dump(), drafts=[_draft_out(d) for d in drafts]))


# ----------------------------------------------------------------------------- review
async def _draft(ctx: AuthContext, draft_id: uuid.UUID) -> QuestionDraft:
    d = await ctx.db.get(QuestionDraft, draft_id, with_for_update=True)
    if d is None:
        raise NotFoundError("Draft not found")
    return d


@router.patch(
    "/question-drafts/{draft_id}",
    response_model=Envelope[DraftOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Edit an extracted question before approving it",
)
async def edit_draft(
    draft_id: uuid.UUID,
    body: QuestionCreate,
    ctx: AuthContext = Depends(require_permission(_MANAGE)),
) -> dict[str, Any]:
    d = await _draft(ctx, draft_id)
    if d.status == "approved":
        raise ConflictError("This draft was already approved.", code="ALREADY_APPROVED")
    payload = body.model_dump(mode="json")
    d.payload = payload
    d.errors = parsers.check_payload(payload)
    d.status = "needs_review"
    d.reviewed_by = ctx.user_id
    await ctx.db.commit()
    await ctx.db.refresh(d)
    return ok(_draft_out(d))


@router.post(
    "/question-drafts/{draft_id}/status",
    response_model=Envelope[DraftOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Reject a draft, or put a rejected one back for review",
)
async def set_draft_status(
    draft_id: uuid.UUID,
    body: DraftStatus,
    ctx: AuthContext = Depends(require_permission(_MANAGE)),
) -> dict[str, Any]:
    d = await _draft(ctx, draft_id)
    if d.status == "approved":
        raise ConflictError("This draft was already approved.", code="ALREADY_APPROVED")
    d.status = body.status
    d.reviewed_by = ctx.user_id
    await ctx.db.commit()
    await ctx.db.refresh(d)
    return ok(_draft_out(d))


@router.post(
    "/question-imports/{batch_id}/approve",
    response_model=Envelope[ApproveOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Save reviewed drafts as questions in the bank",
)
async def approve(
    batch_id: uuid.UUID,
    body: ApproveBody,
    ctx: AuthContext = Depends(require_permission(_MANAGE)),
) -> dict[str, Any]:
    batch = await _batch(ctx, batch_id, lock=True)
    bank = await _bank(ctx, batch.bank_id)
    if bank.status != "active":
        raise ConflictError("This bank is archived.", code="BANK_ARCHIVED")
    stmt = (
        select(QuestionDraft)
        .where(QuestionDraft.batch_id == batch_id, QuestionDraft.status == "needs_review")
        .order_by(QuestionDraft.position)
        .with_for_update()
    )
    if body.draft_ids is not None:
        stmt = stmt.where(QuestionDraft.id.in_(body.draft_ids))
    drafts = (await ctx.db.execute(stmt)).scalars().all()
    approved = 0
    skipped: list[str] = []
    for d in drafts:
        problems = parsers.check_payload(d.payload)  # re-checked: the rules may have changed
        if problems:
            d.errors = problems
            skipped.append(f"{d.source_ref or d.position}: {problems[0]}")
            continue
        qbody = QuestionCreate.model_validate(d.payload)
        q = Question(
            tenant_id=ctx.tenant_id,
            bank_id=bank.id,
            current_version_no=1,
            created_by=ctx.user_id,
            updated_by=ctx.user_id,
        )
        ctx.db.add(q)
        await ctx.db.flush()
        await insert_version(ctx, q, 1, qbody)
        d.status = "approved"
        d.question_id = q.id
        d.errors = []
        d.reviewed_by = ctx.user_id
        approved += 1
    if approved:
        await audit(
            ctx,
            "assessment.question_import.approved",
            "question_import",
            batch_id,
            {"approved": approved, "source": batch.source},
        )
    await ctx.db.commit()
    return ok(ApproveOut(approved=approved, skipped=len(skipped), skipped_reasons=skipped[:20]))


@router.delete(
    "/question-imports/{batch_id}",
    dependencies=[Depends(write_rate_limit)],
    summary="Discard an import and its drafts (approved questions stay in the bank)",
)
async def discard(
    batch_id: uuid.UUID, ctx: AuthContext = Depends(require_permission(_MANAGE))
) -> dict[str, Any]:
    b = await _batch(ctx, batch_id, lock=True)
    await ctx.db.execute(delete(QuestionDraft).where(QuestionDraft.batch_id == batch_id))
    await ctx.db.delete(b)
    await audit(ctx, "assessment.question_import.discarded", "question_import", batch_id, {})
    await ctx.db.commit()
    return ok({"discarded": True})
