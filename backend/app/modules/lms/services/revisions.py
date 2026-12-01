"""Lesson draft saving service (extracted from ``PUT /courses/{id}/lessons/{id}/draft``)."""

import uuid

from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError

from app.authz.context import AuthContext
from app.authz.permissions import P
from app.core.errors import ConflictError, NotFoundError
from app.modules.crud.toolkit import audit
from app.modules.lms.common import course_for, load_lesson
from app.modules.lms.models import CourseLesson, CourseLessonResource, CourseLessonRevision
from app.modules.lms.resource_rules import check_file_resources
from app.modules.lms.schemas import DraftIn, ResourceIn


def stale_draft() -> ConflictError:
    return ConflictError(
        "The draft was changed by someone else. Reload the lesson and retry.", code="STALE_VERSION"
    )


async def get_revision(
    ctx: AuthContext, lesson_id: uuid.UUID, revision_id: uuid.UUID
) -> CourseLessonRevision:
    rev = (
        await ctx.db.execute(
            select(CourseLessonRevision).where(
                CourseLessonRevision.id == revision_id, CourseLessonRevision.lesson_id == lesson_id
            )
        )
    ).scalar_one_or_none()
    if rev is None:
        raise NotFoundError("Revision not found")
    return rev


async def next_revision_number(ctx: AuthContext, lesson_id: uuid.UUID) -> int:
    value = (
        await ctx.db.execute(
            select(func.coalesce(func.max(CourseLessonRevision.revision_number), 0)).where(
                CourseLessonRevision.lesson_id == lesson_id
            )
        )
    ).scalar_one()
    return int(value) + 1


def add_resources(ctx: AuthContext, revision_id: uuid.UUID, resources: list[ResourceIn]) -> None:
    for index, r in enumerate(resources, start=1):
        ctx.db.add(
            CourseLessonResource(
                tenant_id=ctx.tenant_id,
                revision_id=revision_id,
                kind=r.kind,
                file_id=r.file_id,
                url=r.url,
                title=r.title,
                is_primary=r.is_primary,
                is_downloadable=r.is_downloadable,
                position=index,
            )
        )


async def save_draft(
    ctx: AuthContext, course_id: uuid.UUID, lesson_id: uuid.UUID, body: DraftIn
) -> CourseLesson:
    """Create or update a lesson's draft revision (``body.version`` is the optimistic check).
    Flushes and audits; no commit."""
    await course_for(ctx, course_id, P.COURSE_CONTENT_MANAGE, write=True, lock="share")
    lesson = await load_lesson(ctx, course_id, lesson_id, lock=True)
    await check_file_resources(ctx, course_id, body.lesson_type, body.resources)

    draft: CourseLessonRevision | None = None
    if lesson.draft_revision_id is not None:
        draft = await get_revision(ctx, lesson_id, lesson.draft_revision_id)
        if body.version is None or body.version != draft.version:
            raise stale_draft()
        draft.title = body.title
        draft.lesson_type = body.lesson_type
        draft.body_markdown = body.body_markdown
        draft.duration_minutes = body.duration_minutes
        draft.version += 1
        draft.updated_by = ctx.user_id
        await ctx.db.flush()
        await ctx.db.execute(
            delete(CourseLessonResource).where(CourseLessonResource.revision_id == draft.id)
        )
    else:
        if body.version is not None:
            raise stale_draft()  # the draft the client edited no longer exists
        draft = CourseLessonRevision(
            tenant_id=ctx.tenant_id,
            lesson_id=lesson_id,
            revision_number=await next_revision_number(ctx, lesson_id),
            state="draft",
            title=body.title,
            lesson_type=body.lesson_type,
            body_markdown=body.body_markdown,
            duration_minutes=body.duration_minutes,
            created_by=ctx.user_id,
            updated_by=ctx.user_id,
        )
        ctx.db.add(draft)
        try:
            await ctx.db.flush()
        except IntegrityError as exc:
            raise stale_draft() from exc
        lesson.draft_revision_id = draft.id
        lesson.version += 1
        lesson.updated_by = ctx.user_id
    add_resources(ctx, draft.id, body.resources)
    await ctx.db.flush()
    await ctx.db.refresh(lesson)

    await audit(
        ctx,
        "lms.lesson.draft_saved",
        "course_lesson",
        lesson_id,
        {
            "revisionId": str(draft.id),
            "revisionNumber": draft.revision_number,
            "lessonType": draft.lesson_type,
            "bodyLength": len(draft.body_markdown),
            "resources": len(body.resources),
        },
    )
    return lesson
