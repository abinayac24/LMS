"""Lesson revisions: draft editing, history, publish, rollback and staff preview.

Lifecycle (database triggers enforce immutability; this module keeps the pointers consistent):

* ``PUT /draft``      creates the draft revision, or updates it (``version`` checked).
* ``DELETE /draft``   discards it (a never-published lesson keeps its only draft).
* ``POST /draft/publish``  supersedes the old published revision, publishes the draft and swaps
  ``published_revision_id``; needs ``course.publish``.
* ``POST /revisions/{id}/restore``  copies any revision into a NEW draft (rollback).
"""

import uuid
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.authz.context import AuthContext
from app.authz.dependencies import require_permission
from app.authz.permissions import P
from app.core.errors import BusinessRuleError, ConflictError, NotFoundError, ValidationFailedError
from app.core.responses import Envelope, ok
from app.modules.crud.ratelimit import write_rate_limit
from app.modules.crud.toolkit import audit
from app.modules.lms.common import course_for, load_lesson, require_publish
from app.modules.lms.content_rules import publish_problems
from app.modules.lms.models import ContentFile, CourseLessonResource, CourseLessonRevision
from app.modules.lms.schemas import (
    DraftIn,
    LessonOut,
    PublishIn,
    RestoreIn,
    RevisionOut,
    RevisionSummaryOut,
)
from app.modules.lms.serializers import lesson_detail, revision_details, revision_summaries
from app.modules.lms.services import revisions as revision_service

router = APIRouter(tags=["lms-revisions"])


_stale = revision_service.stale_draft
_revision = revision_service.get_revision
_next_number = revision_service.next_revision_number
_add_resources = revision_service.add_resources


# ----------------------------------------------------------------------------- reads
@router.get(
    "/courses/{course_id}/lessons/{lesson_id}/revisions",
    response_model=Envelope[list[RevisionSummaryOut]],
    summary="Revision history of a lesson (newest first)",
)
async def list_revisions(
    course_id: uuid.UUID,
    lesson_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.COURSE_VIEW)),
) -> dict[str, Any]:
    await course_for(ctx, course_id, P.COURSE_VIEW)
    await load_lesson(ctx, course_id, lesson_id)
    rows = (
        (
            await ctx.db.execute(
                select(CourseLessonRevision)
                .where(CourseLessonRevision.lesson_id == lesson_id)
                .order_by(CourseLessonRevision.revision_number.desc())
            )
        )
        .scalars()
        .all()
    )
    return ok(await revision_summaries(ctx, list(rows)))


@router.get(
    "/courses/{course_id}/lessons/{lesson_id}/revisions/{revision_id}",
    response_model=Envelope[RevisionOut],
    summary="One revision with its content and resources",
)
async def get_revision(
    course_id: uuid.UUID,
    lesson_id: uuid.UUID,
    revision_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.COURSE_VIEW)),
) -> dict[str, Any]:
    await course_for(ctx, course_id, P.COURSE_VIEW)
    await load_lesson(ctx, course_id, lesson_id)
    rev = await _revision(ctx, lesson_id, revision_id)
    return ok((await revision_details(ctx, [rev]))[0])


@router.get(
    "/courses/{course_id}/lessons/{lesson_id}/preview",
    response_model=Envelope[RevisionOut],
    summary="Staff preview: draft, published or a specific revision",
)
async def preview_lesson(
    course_id: uuid.UUID,
    lesson_id: uuid.UUID,
    source: str = Query(default="auto", description="auto | draft | published | <revisionId>"),
    ctx: AuthContext = Depends(require_permission(P.COURSE_VIEW)),
) -> dict[str, Any]:
    await course_for(ctx, course_id, P.COURSE_VIEW)
    lesson = await load_lesson(ctx, course_id, lesson_id)
    revision_id: uuid.UUID | None
    if source == "draft":
        revision_id = lesson.draft_revision_id
    elif source == "published":
        revision_id = lesson.published_revision_id
    elif source == "auto":
        revision_id = lesson.draft_revision_id or lesson.published_revision_id
    else:
        try:
            revision_id = uuid.UUID(source)
        except ValueError as exc:
            raise ValidationFailedError(
                "Invalid preview source",
                details=[
                    {"field": "source", "message": "Use auto, draft, published or a revision id"}
                ],
            ) from exc
    if revision_id is None:
        raise NotFoundError("There is nothing to preview for that source")
    rev = await _revision(ctx, lesson_id, revision_id)
    return ok((await revision_details(ctx, [rev]))[0])


# ----------------------------------------------------------------------------- draft
@router.put(
    "/courses/{course_id}/lessons/{lesson_id}/draft",
    response_model=Envelope[LessonOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Create or update the draft revision",
)
async def save_draft(
    course_id: uuid.UUID,
    lesson_id: uuid.UUID,
    body: DraftIn,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CONTENT_MANAGE)),
) -> dict[str, Any]:
    lesson = await revision_service.save_draft(ctx, course_id, lesson_id, body)
    payload = ok(await lesson_detail(ctx, lesson))
    await ctx.db.commit()
    return payload


@router.delete(
    "/courses/{course_id}/lessons/{lesson_id}/draft",
    response_model=Envelope[LessonOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Discard the draft revision",
)
async def discard_draft(
    course_id: uuid.UUID,
    lesson_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CONTENT_MANAGE)),
) -> dict[str, Any]:
    await course_for(ctx, course_id, P.COURSE_CONTENT_MANAGE, write=True, lock="share")
    lesson = await load_lesson(ctx, course_id, lesson_id, lock=True)
    if lesson.draft_revision_id is None:
        raise NotFoundError("This lesson has no draft")
    if lesson.published_revision_id is None:
        raise ConflictError(
            "A lesson that was never published keeps its draft. Delete the lesson instead.",
            code="LAST_DRAFT",
        )
    draft = await _revision(ctx, lesson_id, lesson.draft_revision_id)
    number = draft.revision_number
    lesson.draft_revision_id = None
    lesson.version += 1
    lesson.updated_by = ctx.user_id
    await ctx.db.flush()
    await ctx.db.delete(draft)
    await ctx.db.flush()
    await ctx.db.refresh(lesson)
    await audit(
        ctx, "lms.lesson.draft_discarded", "course_lesson", lesson_id, {"revisionNumber": number}
    )
    payload = ok(await lesson_detail(ctx, lesson))
    await ctx.db.commit()
    return payload


# ----------------------------------------------------------------------------- publish
@router.post(
    "/courses/{course_id}/lessons/{lesson_id}/draft/publish",
    response_model=Envelope[LessonOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Publish the draft revision (swaps the published pointer)",
)
async def publish_draft(
    course_id: uuid.UUID,
    lesson_id: uuid.UUID,
    body: PublishIn,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CONTENT_MANAGE)),
) -> dict[str, Any]:
    await course_for(ctx, course_id, P.COURSE_CONTENT_MANAGE, write=True, lock="share")
    await require_publish(ctx, course_id)
    lesson = await load_lesson(ctx, course_id, lesson_id, lock=True)
    if lesson.draft_revision_id is None:
        raise ConflictError("There is no draft to publish.", code="NO_DRAFT")
    draft = await _revision(ctx, lesson_id, lesson.draft_revision_id)
    if draft.version != body.version:
        raise _stale()

    resources = (
        (
            await ctx.db.execute(
                select(CourseLessonResource).where(CourseLessonResource.revision_id == draft.id)
            )
        )
        .scalars()
        .all()
    )
    problems = publish_problems(
        draft.lesson_type,
        draft.title,
        draft.body_markdown,
        [(r.kind, r.is_primary) for r in resources],
    )
    file_ids = [r.file_id for r in resources if r.file_id is not None]
    if file_ids:  # a file deleted since the draft was saved must not be published
        ready = set(
            (
                await ctx.db.execute(
                    select(ContentFile.id).where(
                        ContentFile.id.in_(file_ids), ContentFile.status == "ready"
                    )
                )
            ).scalars()
        )
        if any(f not in ready for f in file_ids):
            problems.append("An attached file is no longer available. Replace or remove it.")
    if problems:
        raise BusinessRuleError(
            "This draft cannot be published yet",
            details=[{"field": "draft", "message": p} for p in problems],
            code="NOT_PUBLISHABLE",
        )

    first_publication = lesson.published_revision_id is None
    previous_number: int | None = None
    if lesson.published_revision_id is not None:
        old = await _revision(ctx, lesson_id, lesson.published_revision_id)
        previous_number = old.revision_number
        old.state = "superseded"  # must precede the new "published" row (one published per lesson)
        await ctx.db.flush()

    now = datetime.now(UTC)
    draft.state = "published"
    draft.published_at = now
    draft.published_by = ctx.user_id
    draft.change_note = body.change_note
    draft.version += 1
    draft.updated_by = ctx.user_id
    await ctx.db.flush()

    lesson.published_revision_id = draft.id
    lesson.draft_revision_id = None
    if first_publication:
        lesson.is_published = True
    lesson.version += 1
    lesson.updated_by = ctx.user_id
    await ctx.db.flush()
    await ctx.db.refresh(lesson)

    await audit(
        ctx,
        "lms.lesson.revision_published",
        "course_lesson",
        lesson_id,
        {
            "revisionId": str(draft.id),
            "revisionNumber": draft.revision_number,
            "previousRevisionNumber": previous_number,
            "firstPublication": first_publication,
        },
    )
    payload = ok(await lesson_detail(ctx, lesson))
    await ctx.db.commit()
    return payload


# ----------------------------------------------------------------------------- rollback
@router.post(
    "/courses/{course_id}/lessons/{lesson_id}/revisions/{revision_id}/restore",
    response_model=Envelope[LessonOut],
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(write_rate_limit)],
    summary="Rollback: copy a revision into a new draft",
)
async def restore_revision(
    course_id: uuid.UUID,
    lesson_id: uuid.UUID,
    revision_id: uuid.UUID,
    body: RestoreIn,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CONTENT_MANAGE)),
) -> dict[str, Any]:
    await course_for(ctx, course_id, P.COURSE_CONTENT_MANAGE, write=True, lock="share")
    lesson = await load_lesson(ctx, course_id, lesson_id, lock=True)
    source = await _revision(ctx, lesson_id, revision_id)

    if lesson.draft_revision_id is not None:
        if not body.replace_draft:
            raise ConflictError(
                "The lesson already has a draft. Send replaceDraft to overwrite it.",
                code="DRAFT_EXISTS",
            )
        old_draft = await _revision(ctx, lesson_id, lesson.draft_revision_id)
        lesson.draft_revision_id = None
        await ctx.db.flush()
        await ctx.db.delete(old_draft)
        await ctx.db.flush()

    source_resources = (
        (
            await ctx.db.execute(
                select(CourseLessonResource)
                .where(CourseLessonResource.revision_id == source.id)
                .order_by(CourseLessonResource.position)
            )
        )
        .scalars()
        .all()
    )
    draft = CourseLessonRevision(
        tenant_id=ctx.tenant_id,
        lesson_id=lesson_id,
        revision_number=await _next_number(ctx, lesson_id),
        state="draft",
        title=source.title,
        lesson_type=source.lesson_type,
        body_markdown=source.body_markdown,
        duration_minutes=source.duration_minutes,
        change_note=None,
        restored_from_revision_id=source.id,
        created_by=ctx.user_id,
        updated_by=ctx.user_id,
    )
    ctx.db.add(draft)
    try:
        await ctx.db.flush()
    except IntegrityError as exc:
        raise _stale() from exc
    for r in source_resources:
        ctx.db.add(
            CourseLessonResource(
                tenant_id=ctx.tenant_id,
                revision_id=draft.id,
                kind=r.kind,
                file_id=r.file_id,
                url=r.url,
                title=r.title,
                is_primary=r.is_primary,
                is_downloadable=r.is_downloadable,
                position=r.position,
            )
        )
    lesson.draft_revision_id = draft.id
    lesson.version += 1
    lesson.updated_by = ctx.user_id
    await ctx.db.flush()
    await ctx.db.refresh(lesson)

    await audit(
        ctx,
        "lms.lesson.revision_restored",
        "course_lesson",
        lesson_id,
        {
            "fromRevisionNumber": source.revision_number,
            "newRevisionNumber": draft.revision_number,
            "replacedDraft": body.replace_draft,
        },
    )
    payload = ok(await lesson_detail(ctx, lesson))
    await ctx.db.commit()
    return payload
