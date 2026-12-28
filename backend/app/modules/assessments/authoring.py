"""Staff API for assessment authoring (Phase 2): settings, structure, audience and lifecycle.

Nothing here is visible to students (that is Phase 3). Access follows the question bank:
``assessment.read`` to look, ``assessment.manage`` to change. A published assessment keeps its
structure frozen: fixed questions are pinned to the exact version that was current at publish, and a
pool pins the versions it may draw from, so later edits to the bank never change a live paper.
"""

import uuid
from datetime import UTC, datetime
from typing import Any, cast

from fastapi import APIRouter, Depends, Request, status
from pydantic.alias_generators import to_camel
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import aliased

from app.authz.context import AuthContext
from app.authz.dependencies import require_permission
from app.authz.permissions import P
from app.authz.types import ResourceRef
from app.core.errors import ConflictError, NotFoundError, ValidationFailedError
from app.core.responses import Envelope, ok
from app.core.schemas import CamelModel
from app.modules.assessments.authoring_rules import (
    PRESETS,
    AssessmentCreate,
    AssessmentUpdate,
    AudienceIn,
    PublishIn,
    SetStatusIn,
    StructureIn,
    check_window,
    item_marks,
    preset_defaults,
    publish_issues,
)
from app.modules.assessments.models import (
    Assessment,
    AssessmentAttempt,
    AssessmentAudience,
    AssessmentItem,
    AssessmentSection,
    Question,
    QuestionBank,
    QuestionVersion,
)
from app.modules.crud.ratelimit import write_rate_limit
from app.modules.crud.toolkit import apply_search, apply_sort, audit, list_params, paginate
from app.modules.institution.models import Batch, Section
from app.modules.lms.common import course_for
from app.modules.lms.models import Course, CourseAssignment

router = APIRouter(tags=["assessments"])

_READ = P.ASSESSMENT_READ
_MANAGE = P.ASSESSMENT_MANAGE

# Settings that cannot change once an assessment is published (a student may already be relying on
# them). Everything else (title, instructions, schedule, attempts, review policy) stays editable.
_LOCKED_AFTER_PUBLISH = (
    "duration_minutes",
    "pass_percent",
    "negative_marking",
    "calculator",
    "shuffle_questions",
    "shuffle_options",
    "allow_back_sections",
    "proctoring",
)


# ----------------------------------------------------------------------------- output models
class ItemOut(CamelModel):
    id: uuid.UUID
    kind: str
    question_id: uuid.UUID | None = None
    stem: str | None = None
    qtype: str | None = None
    difficulty: str | None = None
    inactive: bool = False
    pinned: bool = False
    marks: float = 0
    marks_override: float | None = None
    bank_id: uuid.UUID | None = None
    bank_name: str | None = None
    pick_count: int | None = None
    pool_difficulty: str | None = None
    pool_tags: list[str] = []
    pool_qtype: str | None = None
    eligible: int | None = None
    total: float = 0
    time_limit_seconds: int | None = None


class SectionOut(CamelModel):
    id: uuid.UUID
    title: str
    instructions: str | None = None
    time_limit_minutes: int | None = None
    allow_back_questions: bool = False
    items: list[ItemOut]


class AudienceOut(CamelModel):
    batch_ids: list[uuid.UUID]
    section_ids: list[uuid.UUID]
    batches: list[dict[str, Any]]
    sections: list[dict[str, Any]]


class SummaryOut(CamelModel):
    id: uuid.UUID
    title: str
    atype: str
    status: str
    course_id: uuid.UUID | None = None
    course_title: str | None = None
    open_at: datetime | None = None
    close_at: datetime | None = None
    duration_minutes: int | None = None
    question_count: int = 0
    total_marks: float = 0
    audience_count: int = 0
    #: attempts any student has started (in progress or finished); decides unpublish and delete
    attempt_count: int = 0
    version: int
    updated_at: datetime


class DetailOut(SummaryOut):
    instructions: str | None = None
    max_attempts: int
    pass_percent: float | None = None
    negative_marking: float
    calculator: str
    shuffle_questions: bool
    shuffle_options: bool
    allow_back_sections: bool = False
    review_policy: str
    proctoring: dict[str, Any]
    published_at: datetime | None = None
    sections: list[SectionOut]
    audience: AudienceOut
    issues: list[str]


class PresetOut(CamelModel):
    atype: str
    label: str
    hint: str
    defaults: dict[str, Any]


def _stale() -> ConflictError:
    return ConflictError(
        "This was changed by someone else. Refresh and try again.", code="STALE_VERSION"
    )


def _fail(field: str, message: str) -> ValidationFailedError:
    return ValidationFailedError(
        "Invalid assessment", details=[{"field": field, "message": message}]
    )


def _camel_proctor(p: dict[str, Any]) -> dict[str, Any]:
    return {
        "enabled": bool(p.get("enabled", False)),
        "fullscreen": bool(p.get("fullscreen", False)),
        "blockClipboard": bool(p.get("block_clipboard", False)),
        "blockContextMenu": bool(p.get("block_context_menu", False)),
        "detectTabSwitch": bool(p.get("detect_tab_switch", False)),
        "maxViolations": int(p.get("max_violations", 3)),
    }


# ----------------------------------------------------------------------------- loading helpers
async def _get(ctx: AuthContext, assessment_id: uuid.UUID, *, lock: bool = False) -> Assessment:
    stmt = select(Assessment).where(Assessment.id == assessment_id)
    if lock:
        stmt = stmt.with_for_update()
    a = (await ctx.db.execute(stmt)).scalar_one_or_none()
    if a is None:
        raise NotFoundError("Assessment not found")
    if a.course_id is not None:
        # a course-linked assessment is only visible inside the caller's course scope
        await ctx.authz.authorize(P.COURSE_VIEW, ResourceRef("course", a.course_id))
    return a


async def _pool_versions(
    ctx: AuthContext,
    bank_id: uuid.UUID,
    difficulty: str | None,
    tags: list[str],
    qtype: str | None,
) -> list[uuid.UUID]:
    """Current version ids of the ACTIVE questions in a bank that match a pool's filters."""
    stmt = (
        select(QuestionVersion.id)
        .join(
            Question,
            (Question.id == QuestionVersion.question_id)
            & (Question.current_version_no == QuestionVersion.version_no),
        )
        .where(Question.bank_id == bank_id, Question.status == "active")
    )
    if difficulty:
        stmt = stmt.where(QuestionVersion.difficulty == difficulty)
    if qtype:
        stmt = stmt.where(QuestionVersion.qtype == qtype)
    if tags:
        stmt = stmt.where(QuestionVersion.tags.contains(tags))
    return list((await ctx.db.execute(stmt)).scalars())


async def _item_rows(ctx: AuthContext, assessment_ids: list[uuid.UUID]) -> list[dict[str, Any]]:
    """Items joined to the question content they point at (pinned version, else the current one)."""
    pinned = aliased(QuestionVersion)
    current = aliased(QuestionVersion)
    rows = (
        await ctx.db.execute(
            select(AssessmentItem, Question.status, pinned, current, QuestionBank.name)
            .outerjoin(Question, Question.id == AssessmentItem.question_id)
            .outerjoin(pinned, pinned.id == AssessmentItem.question_version_id)
            .outerjoin(
                current,
                (current.question_id == Question.id)
                & (current.version_no == Question.current_version_no),
            )
            .outerjoin(QuestionBank, QuestionBank.id == AssessmentItem.bank_id)
            .where(AssessmentItem.assessment_id.in_(assessment_ids))
            .order_by(AssessmentItem.position)
        )
    ).all()
    out: list[dict[str, Any]] = []
    for item, qstatus, pv, cv, bank_name in rows:
        v = pv or cv
        eligible: int | None = None
        if item.kind == "pool":
            if item.pinned_version_ids is not None:
                eligible = len(item.pinned_version_ids)
            else:
                eligible = len(
                    await _pool_versions(
                        ctx,
                        cast(uuid.UUID, item.bank_id),
                        item.pool_difficulty,
                        item.pool_tags,
                        item.pool_qtype,
                    )
                )
        total = item_marks(
            item.kind, item.marks, v.marks if v is not None else None, item.pick_count
        )
        out.append(
            {
                "item": item,
                "version": v,
                "qstatus": qstatus,
                "bank_name": bank_name,
                "eligible": eligible,
                "total": total,
            }
        )
    return out


def _item_out(r: dict[str, Any]) -> ItemOut:
    item: AssessmentItem = r["item"]
    v: QuestionVersion | None = r["version"]
    if item.kind == "pool":
        return ItemOut(
            id=item.id,
            kind="pool",
            bank_id=item.bank_id,
            bank_name=r["bank_name"],
            pick_count=item.pick_count,
            pool_difficulty=item.pool_difficulty,
            pool_tags=list(item.pool_tags or []),
            pool_qtype=item.pool_qtype,
            eligible=r["eligible"],
            marks=float(item.marks or 0),
            total=r["total"],
            pinned=item.pinned_version_ids is not None,
            time_limit_seconds=item.time_limit_seconds,
        )
    return ItemOut(
        id=item.id,
        kind="fixed",
        question_id=item.question_id,
        stem=(v.stem[:240] if v else None),
        qtype=(v.qtype if v else None),
        difficulty=(v.difficulty if v else None),
        inactive=(v is None or r["qstatus"] != "active"),
        pinned=item.question_version_id is not None,
        marks=float(item.marks if item.marks is not None else (v.marks if v else 0)),
        marks_override=float(item.marks) if item.marks is not None else None,
        total=r["total"],
        time_limit_seconds=item.time_limit_seconds,
    )


async def _audience(ctx: AuthContext, assessment_id: uuid.UUID) -> AudienceOut:
    rows = (
        await ctx.db.execute(
            select(AssessmentAudience).where(AssessmentAudience.assessment_id == assessment_id)
        )
    ).scalars()
    batch_ids: list[uuid.UUID] = []
    section_ids: list[uuid.UUID] = []
    for r in rows:
        if r.batch_id is not None:
            batch_ids.append(r.batch_id)
        elif r.section_id is not None:
            section_ids.append(r.section_id)
    batches = (
        await ctx.db.execute(
            select(Batch.id, Batch.name, Batch.status).where(Batch.id.in_(batch_ids))
        )
    ).all()
    sections = (
        await ctx.db.execute(
            select(Section.id, Section.name, Batch.name, Section.status)
            .join(Batch, Batch.id == Section.batch_id)
            .where(Section.id.in_(section_ids))
        )
    ).all()
    return AudienceOut(
        batch_ids=batch_ids,
        section_ids=section_ids,
        batches=[{"id": str(i), "name": n, "status": s} for i, n, s in batches],
        sections=[{"id": str(i), "name": f"{b} / {n}", "status": s} for i, n, b, s in sections],
    )


async def _summaries(ctx: AuthContext, rows: list[Assessment]) -> list[SummaryOut]:
    if not rows:
        return []
    ids = [a.id for a in rows]
    items = await _item_rows(ctx, ids)
    count: dict[uuid.UUID, int] = {}
    marks: dict[uuid.UUID, float] = {}
    for r in items:
        aid = r["item"].assessment_id
        n = r["item"].pick_count if r["item"].kind == "pool" else 1
        count[aid] = count.get(aid, 0) + int(n or 0)
        marks[aid] = marks.get(aid, 0.0) + r["total"]
    aud: dict[uuid.UUID, int] = {
        r[0]: int(r[1])
        for r in (
            await ctx.db.execute(
                select(AssessmentAudience.assessment_id, func.count(AssessmentAudience.id))
                .where(AssessmentAudience.assessment_id.in_(ids))
                .group_by(AssessmentAudience.assessment_id)
            )
        ).all()
    }
    attempts: dict[uuid.UUID, int] = {
        r[0]: int(r[1])
        for r in (
            await ctx.db.execute(
                select(AssessmentAttempt.assessment_id, func.count(AssessmentAttempt.id))
                .where(AssessmentAttempt.assessment_id.in_(ids))
                .group_by(AssessmentAttempt.assessment_id)
            )
        ).all()
    }
    course_ids = {a.course_id for a in rows if a.course_id}
    titles: dict[uuid.UUID, str] = {}
    if course_ids:
        titles = {
            r[0]: r[1]
            for r in (
                await ctx.db.execute(
                    select(Course.id, Course.title).where(Course.id.in_(course_ids))
                )
            ).all()
        }
    return [
        SummaryOut(
            id=a.id,
            title=a.title,
            atype=a.atype,
            status=a.status,
            course_id=a.course_id,
            course_title=titles.get(a.course_id) if a.course_id else None,
            open_at=a.open_at,
            close_at=a.close_at,
            duration_minutes=a.duration_minutes,
            question_count=count.get(a.id, 0),
            total_marks=round(marks.get(a.id, 0.0), 2),
            audience_count=int(aud.get(a.id, 0)),
            attempt_count=attempts.get(a.id, 0),
            version=a.version,
            updated_at=a.updated_at,
        )
        for a in rows
    ]


async def _detail(ctx: AuthContext, a: Assessment) -> DetailOut:
    (summary,) = await _summaries(ctx, [a])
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
    item_rows = await _item_rows(ctx, [a.id])
    by_section: dict[uuid.UUID, list[ItemOut]] = {s.id: [] for s in sections}
    for r in item_rows:
        by_section.setdefault(r["item"].section_id, []).append(_item_out(r))
    out_sections = [
        SectionOut(
            id=s.id,
            title=s.title,
            instructions=s.instructions,
            time_limit_minutes=s.time_limit_minutes,
            allow_back_questions=s.allow_back_questions,
            items=by_section[s.id],
        )
        for s in sections
    ]
    issues: list[str] = []
    if a.status == "draft":
        issues = publish_issues(
            title=a.title,
            open_at=a.open_at,
            close_at=a.close_at,
            duration_minutes=a.duration_minutes,
            audience_count=summary.audience_count,
            sections=[
                {
                    "title": s.title,
                    "time_limit_minutes": s.time_limit_minutes,
                    "items": [
                        {
                            "time_limit_seconds": i.time_limit_seconds,
                            "kind": i.kind,
                            "total": i.total,
                            "inactive": i.inactive,
                            "eligible": i.eligible or 0,
                            "pick_count": i.pick_count or 0,
                        }
                        for i in s.items
                    ],
                }
                for s in out_sections
            ],
            now=datetime.now(UTC),
        )
    return DetailOut(
        **summary.model_dump(),
        instructions=a.instructions,
        max_attempts=a.max_attempts,
        pass_percent=float(a.pass_percent) if a.pass_percent is not None else None,
        negative_marking=float(a.negative_marking),
        calculator=a.calculator,
        shuffle_questions=a.shuffle_questions,
        shuffle_options=a.shuffle_options,
        allow_back_sections=a.allow_back_sections,
        review_policy=a.review_policy,
        proctoring=_camel_proctor(a.proctoring or {}),
        published_at=a.published_at,
        sections=out_sections,
        audience=await _audience(ctx, a.id),
        issues=issues,
    )


def _touch(ctx: AuthContext, a: Assessment) -> None:
    a.version += 1
    a.updated_by = ctx.user_id


# ----------------------------------------------------------------------------- presets / list
def _camelise(d: dict[str, Any]) -> dict[str, Any]:
    return {to_camel(k): v for k, v in d.items()}


@router.get(
    "/assessments/presets",
    response_model=Envelope[list[PresetOut]],
    summary="Assessment types and their default settings",
)
async def presets(ctx: AuthContext = Depends(require_permission(_READ))) -> dict[str, Any]:
    out = []
    for atype, p in PRESETS.items():
        d = preset_defaults(atype)
        d["proctoring"] = _camel_proctor(d["proctoring"])
        out.append(PresetOut(atype=atype, label=p["label"], hint=p["hint"], defaults=_camelise(d)))
    return ok(out)


_SORT = {
    "title": Assessment.title,
    "createdAt": Assessment.created_at,
    "updatedAt": Assessment.updated_at,
    "openAt": Assessment.open_at,
    "closeAt": Assessment.close_at,
}


@router.get("/assessments", response_model=Envelope[list[SummaryOut]], summary="List assessments")
async def list_assessments(
    request: Request, ctx: AuthContext = Depends(require_permission(_READ))
) -> dict[str, Any]:
    lp = list_params(request)
    stmt = select(Assessment)
    if lp.status:
        stmt = stmt.where(Assessment.status == lp.status)
    else:
        stmt = stmt.where(Assessment.status != "archived")
    if (t := lp.raw.get("atype")) is not None and t != "":
        stmt = stmt.where(Assessment.atype == t)
    if (cid := lp.uuid_filter("courseId")) is not None:
        stmt = stmt.where(Assessment.course_id == cid)
    if lp.raw.get("standalone") == "true":
        stmt = stmt.where(Assessment.course_id.is_(None))
    stmt = apply_search(stmt, lp.q, [Assessment.title])
    stmt = apply_sort(stmt, lp.sort, _SORT, default="-updatedAt")
    rows, meta = await paginate(ctx.db, stmt, lp)
    return ok(await _summaries(ctx, [r[0] for r in rows]), meta)


# ----------------------------------------------------------------------------- create / read / update
@router.post(
    "/assessments",
    response_model=Envelope[DetailOut],
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(write_rate_limit)],
    summary="Create a draft assessment (omitted settings take the type's preset)",
)
async def create_assessment(
    body: AssessmentCreate, ctx: AuthContext = Depends(require_permission(_MANAGE))
) -> dict[str, Any]:
    if body.course_id is not None:
        await course_for(ctx, body.course_id, P.COURSE_VIEW, write=True)
    d = preset_defaults(body.atype)
    sent = body.model_fields_set
    for k in ("duration_minutes", "pass_percent"):  # an explicit null means "none"
        if k in sent:
            d[k] = getattr(body, k)
    for k in (
        "max_attempts",
        "negative_marking",
        "calculator",
        "shuffle_questions",
        "shuffle_options",
        "allow_back_sections",
        "review_policy",
    ):
        if getattr(body, k) is not None:
            d[k] = getattr(body, k)
    if body.proctoring is not None:
        d["proctoring"] = body.proctoring.model_dump()
    a = Assessment(
        tenant_id=ctx.tenant_id,
        title=body.title.strip(),
        instructions=body.instructions,
        atype=body.atype,
        course_id=body.course_id,
        open_at=body.open_at,
        close_at=body.close_at,
        created_by=ctx.user_id,
        updated_by=ctx.user_id,
        **d,
    )
    ctx.db.add(a)
    await ctx.db.flush()
    await audit(ctx, "assessment.created", "assessment", a.id, {"atype": a.atype, "title": a.title})
    await ctx.db.commit()
    await ctx.db.refresh(a)
    return ok(await _detail(ctx, a))


@router.get(
    "/assessments/{assessment_id}", response_model=Envelope[DetailOut], summary="Assessment detail"
)
async def get_assessment(
    assessment_id: uuid.UUID, ctx: AuthContext = Depends(require_permission(_READ))
) -> dict[str, Any]:
    return ok(await _detail(ctx, await _get(ctx, assessment_id)))


@router.patch(
    "/assessments/{assessment_id}",
    response_model=Envelope[DetailOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Change an assessment's settings (some are locked once published)",
)
async def update_assessment(
    assessment_id: uuid.UUID,
    body: AssessmentUpdate,
    ctx: AuthContext = Depends(require_permission(_MANAGE)),
) -> dict[str, Any]:
    a = await _get(ctx, assessment_id, lock=True)
    if a.version != body.version:
        raise _stale()
    if a.status in ("closed", "archived"):
        raise ConflictError(f"A {a.status} assessment cannot be edited", code="ASSESSMENT_LOCKED")
    new: dict[str, Any] = {
        "duration_minutes": body.duration_minutes,
        "pass_percent": body.pass_percent,
        "negative_marking": body.negative_marking,
        "calculator": body.calculator,
        "shuffle_questions": body.shuffle_questions,
        "shuffle_options": body.shuffle_options,
        "allow_back_sections": body.allow_back_sections,
        "proctoring": body.proctoring.model_dump(),
    }
    if a.status == "published":
        for k in _LOCKED_AFTER_PUBLISH:
            cur = getattr(a, k)
            if k in ("pass_percent", "negative_marking") and cur is not None:
                cur = float(cur)
            if new[k] != cur:
                raise _fail(k, "This setting is locked once the assessment is published")
    check_window(body.open_at, body.close_at)
    a.title = body.title.strip()
    a.instructions = body.instructions
    a.open_at = body.open_at
    a.close_at = body.close_at
    a.max_attempts = body.max_attempts
    a.review_policy = body.review_policy
    if a.status == "draft":
        for k, v in new.items():
            setattr(a, k, v)
    _touch(ctx, a)
    try:
        await ctx.db.flush()
    except IntegrityError as exc:
        raise _fail("settings", "A setting is outside its allowed range") from exc
    await audit(ctx, "assessment.updated", "assessment", a.id, {"status": a.status})
    await ctx.db.commit()
    await ctx.db.refresh(a)
    return ok(await _detail(ctx, a))


@router.delete(
    "/assessments/{assessment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(write_rate_limit)],
    summary="Delete an assessment that no student has attempted",
)
async def delete_assessment(
    assessment_id: uuid.UUID, ctx: AuthContext = Depends(require_permission(_MANAGE))
) -> None:
    """Any status, but only while there are no attempts: results are never destroyed (close and archive instead)."""
    a = await _get(ctx, assessment_id, lock=True)
    attempts = await _attempt_count(ctx, a.id)
    if attempts:
        raise ConflictError(
            f"{attempts} attempt{'s' if attempts != 1 else ''} already exist, so this cannot be deleted. "
            "Close it to stop new attempts, then archive it. Student results are kept.",
            code="HAS_ATTEMPTS",
        )
    title, was = a.title, a.status
    await ctx.db.delete(a)
    await audit(
        ctx, "assessment.deleted", "assessment", assessment_id, {"title": title, "status": was}
    )
    await ctx.db.commit()


async def _attempt_count(ctx: AuthContext, assessment_id: uuid.UUID) -> int:
    return int(
        await ctx.db.scalar(
            select(func.count(AssessmentAttempt.id)).where(
                AssessmentAttempt.assessment_id == assessment_id
            )
        )
        or 0
    )


# ----------------------------------------------------------------------------- structure
@router.put(
    "/assessments/{assessment_id}/structure",
    response_model=Envelope[DetailOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Replace the sections and questions of a draft assessment",
)
async def put_structure(
    assessment_id: uuid.UUID,
    body: StructureIn,
    ctx: AuthContext = Depends(require_permission(_MANAGE)),
) -> dict[str, Any]:
    a = await _get(ctx, assessment_id, lock=True)
    if a.version != body.version:
        raise _stale()
    if a.status != "draft":
        raise ConflictError(
            "The questions are frozen once an assessment is published", code="ASSESSMENT_FROZEN"
        )
    fixed = [i.question_id for s in body.sections for i in s.items if i.kind == "fixed"]
    qids = set(fixed)
    bids = {i.bank_id for s in body.sections for i in s.items if i.kind == "pool"}
    if len(qids) != len(fixed):
        raise _fail("items", "A question can be used only once in an assessment")
    if qids:
        found: dict[uuid.UUID, str] = {
            r[0]: r[1]
            for r in (
                await ctx.db.execute(
                    select(Question.id, Question.status).where(Question.id.in_(qids))
                )
            ).all()
        }
        if set(found) != qids:
            raise NotFoundError("A selected question was not found")
        if any(s != "active" for s in found.values()):
            raise _fail("items", "An archived question cannot be added")
    if bids:
        have = set(
            (
                await ctx.db.execute(select(QuestionBank.id).where(QuestionBank.id.in_(bids)))
            ).scalars()
        )
        if have != bids:
            raise NotFoundError("A selected question bank was not found")

    await ctx.db.execute(delete(AssessmentItem).where(AssessmentItem.assessment_id == a.id))
    await ctx.db.execute(delete(AssessmentSection).where(AssessmentSection.assessment_id == a.id))
    await ctx.db.flush()
    for si, s in enumerate(body.sections):
        sec = AssessmentSection(
            tenant_id=ctx.tenant_id,
            assessment_id=a.id,
            position=si,
            title=s.title.strip(),
            instructions=s.instructions,
            time_limit_minutes=s.time_limit_minutes,
            allow_back_questions=s.allow_back_questions,
        )
        ctx.db.add(sec)
        await ctx.db.flush()
        for ii, it in enumerate(s.items):
            ctx.db.add(
                AssessmentItem(
                    tenant_id=ctx.tenant_id,
                    assessment_id=a.id,
                    section_id=sec.id,
                    position=ii,
                    kind=it.kind,
                    question_id=it.question_id,
                    marks=it.marks,
                    bank_id=it.bank_id,
                    pick_count=it.pick_count,
                    pool_difficulty=it.difficulty,
                    pool_tags=[t.strip() for t in it.tags if t.strip()],
                    pool_qtype=it.qtype,
                    time_limit_seconds=it.time_limit_seconds,
                )
            )
    await ctx.db.flush()
    _touch(ctx, a)
    await audit(
        ctx,
        "assessment.structure_saved",
        "assessment",
        a.id,
        {"sections": len(body.sections), "items": sum(len(s.items) for s in body.sections)},
    )
    await ctx.db.commit()
    await ctx.db.refresh(a)
    return ok(await _detail(ctx, a))


# ----------------------------------------------------------------------------- audience
@router.put(
    "/assessments/{assessment_id}/audience",
    response_model=Envelope[AudienceOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Replace the batches and sections that can take the assessment",
)
async def put_audience(
    assessment_id: uuid.UUID,
    body: AudienceIn,
    ctx: AuthContext = Depends(require_permission(_MANAGE)),
) -> dict[str, Any]:
    a = await _get(ctx, assessment_id, lock=True)
    if a.status in ("closed", "archived"):
        raise ConflictError(f"A {a.status} assessment cannot be edited", code="ASSESSMENT_LOCKED")
    old = await _audience(ctx, a.id)
    want_b, want_s = set(body.batch_ids), set(body.section_ids)
    have_b, have_s = set(old.batch_ids), set(old.section_ids)
    add_b, drop_b = want_b - have_b, have_b - want_b
    add_s, drop_s = want_s - have_s, have_s - want_s
    for bid in add_b | drop_b:
        await ctx.authz.authorize(P.BATCH_VIEW, ResourceRef("batch", bid))
    for sid in add_s | drop_s:
        await ctx.authz.authorize(P.SECTION_VIEW, ResourceRef("section", sid))
    if add_b:
        found = (
            await ctx.db.execute(select(Batch.id, Batch.status).where(Batch.id.in_(add_b)))
        ).all()
        if {i for i, _ in found} != add_b:
            raise NotFoundError("Batch not found")
        if any(s != "active" for _, s in found):
            raise _fail("batchIds", "A closed batch cannot be added")
    sec_batch: dict[uuid.UUID, uuid.UUID] = {}
    if add_s:
        found_s = (
            await ctx.db.execute(
                select(Section.id, Section.status, Section.batch_id).where(Section.id.in_(add_s))
            )
        ).all()
        if {i for i, _, _ in found_s} != add_s:
            raise NotFoundError("Section not found")
        if any(s != "active" for _, s, _ in found_s):
            raise _fail("sectionIds", "An inactive section cannot be added")
        sec_batch = {i: b for i, _, b in found_s}
    if a.course_id is not None and (add_b or add_s):
        # a course-linked assessment may only reach students who can already see the course
        rows = (
            await ctx.db.execute(
                select(CourseAssignment.batch_id, CourseAssignment.section_id).where(
                    CourseAssignment.course_id == a.course_id
                )
            )
        ).all()
        c_batches = {b for b, _ in rows if b is not None}
        c_sections = {s for _, s in rows if s is not None}
        if not add_b <= c_batches:
            raise _fail("batchIds", "A batch must already be assigned to the course")
        for sid in add_s:
            if sid not in c_sections and sec_batch[sid] not in c_batches:
                raise _fail("sectionIds", "A section must already be assigned to the course")
    if drop_b:
        await ctx.db.execute(
            delete(AssessmentAudience).where(
                AssessmentAudience.assessment_id == a.id, AssessmentAudience.batch_id.in_(drop_b)
            )
        )
    if drop_s:
        await ctx.db.execute(
            delete(AssessmentAudience).where(
                AssessmentAudience.assessment_id == a.id, AssessmentAudience.section_id.in_(drop_s)
            )
        )
    for bid in add_b:
        ctx.db.add(
            AssessmentAudience(
                tenant_id=ctx.tenant_id, assessment_id=a.id, batch_id=bid, created_by=ctx.user_id
            )
        )
    for sid in add_s:
        ctx.db.add(
            AssessmentAudience(
                tenant_id=ctx.tenant_id, assessment_id=a.id, section_id=sid, created_by=ctx.user_id
            )
        )
    await ctx.db.flush()
    _touch(ctx, a)
    await audit(
        ctx,
        "assessment.audience_changed",
        "assessment",
        a.id,
        {
            "added_batches": [str(i) for i in add_b],
            "removed_batches": [str(i) for i in drop_b],
            "added_sections": [str(i) for i in add_s],
            "removed_sections": [str(i) for i in drop_s],
        },
    )
    await ctx.db.commit()
    return ok(await _audience(ctx, a.id))


# ----------------------------------------------------------------------------- lifecycle
@router.post(
    "/assessments/{assessment_id}/publish",
    response_model=Envelope[DetailOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Publish a draft: validates it and pins the question versions",
)
async def publish(
    assessment_id: uuid.UUID,
    body: PublishIn,
    ctx: AuthContext = Depends(require_permission(_MANAGE)),
) -> dict[str, Any]:
    a = await _get(ctx, assessment_id, lock=True)
    if a.version != body.version:
        raise _stale()
    if a.status != "draft":
        raise ConflictError("Only a draft can be published", code="NOT_A_DRAFT")
    detail = await _detail(ctx, a)
    if detail.issues:
        raise ValidationFailedError(
            "This assessment is not ready to publish",
            details=[{"field": "assessment", "message": m} for m in detail.issues],
        )
    for r in await _item_rows(ctx, [a.id]):
        item: AssessmentItem = r["item"]
        if item.kind == "fixed":
            v: QuestionVersion = r["version"]
            item.question_version_id = v.id
        else:
            assert item.bank_id is not None
            item.pinned_version_ids = await _pool_versions(
                ctx, item.bank_id, item.pool_difficulty, item.pool_tags, item.pool_qtype
            )
    a.status = "published"
    a.published_at = datetime.now(UTC)
    _touch(ctx, a)
    await ctx.db.flush()
    await audit(
        ctx,
        "assessment.published",
        "assessment",
        a.id,
        {"questions": detail.question_count, "total_marks": detail.total_marks},
    )
    await ctx.db.commit()
    await ctx.db.refresh(a)
    return ok(await _detail(ctx, a))


@router.post(
    "/assessments/{assessment_id}/unpublish",
    response_model=Envelope[DetailOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Take a published assessment back to draft (only while no student has attempted it)",
)
async def unpublish(
    assessment_id: uuid.UUID,
    body: SetStatusIn,
    ctx: AuthContext = Depends(require_permission(_MANAGE)),
) -> dict[str, Any]:
    a = await _get(ctx, assessment_id, lock=True)
    if a.version != body.version:
        raise _stale()
    if a.status != "published":
        raise ConflictError("Only a published assessment can be unpublished", code="NOT_PUBLISHED")
    attempts = await _attempt_count(ctx, a.id)
    if attempts:
        raise ConflictError(
            f"{attempts} attempt{'s' if attempts != 1 else ''} already exist, so the questions can no "
            "longer change. Close the assessment instead.",
            code="HAS_ATTEMPTS",
        )
    a.status = "draft"
    a.published_at = None
    _touch(ctx, a)
    await ctx.db.flush()
    await audit(ctx, "assessment.unpublished", "assessment", a.id, {})
    await ctx.db.commit()
    await ctx.db.refresh(a)
    return ok(await _detail(ctx, a))


async def _transition(
    ctx: AuthContext,
    assessment_id: uuid.UUID,
    version: int,
    allowed: tuple[str, ...],
    to: str,
    action: str,
) -> dict[str, Any]:
    a = await _get(ctx, assessment_id, lock=True)
    if a.version != version:
        raise _stale()
    if a.status not in allowed:
        raise ConflictError(
            f"A {a.status} assessment cannot be moved to {to}", code="BAD_TRANSITION"
        )
    a.status = to
    if to == "closed":
        a.closed_at = datetime.now(UTC)
    _touch(ctx, a)
    await ctx.db.flush()
    await audit(ctx, action, "assessment", a.id, {"to": to})
    await ctx.db.commit()
    await ctx.db.refresh(a)
    return ok(await _detail(ctx, a))


@router.post(
    "/assessments/{assessment_id}/close",
    response_model=Envelope[DetailOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Close a published assessment (no new attempts)",
)
async def close(
    assessment_id: uuid.UUID,
    body: SetStatusIn,
    ctx: AuthContext = Depends(require_permission(_MANAGE)),
) -> dict[str, Any]:
    return await _transition(
        ctx, assessment_id, body.version, ("published",), "closed", "assessment.closed"
    )


@router.post(
    "/assessments/{assessment_id}/archive",
    response_model=Envelope[DetailOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Archive a draft or closed assessment",
)
async def archive(
    assessment_id: uuid.UUID,
    body: SetStatusIn,
    ctx: AuthContext = Depends(require_permission(_MANAGE)),
) -> dict[str, Any]:
    return await _transition(
        ctx, assessment_id, body.version, ("draft", "closed"), "archived", "assessment.archived"
    )
