"""Row -> response builders for lessons and revisions."""

import uuid

from sqlalchemy import select

from app.authz.context import AuthContext
from app.modules.lms.common import lesson_state, user_names
from app.modules.lms.models import (
    ContentFile,
    CourseLesson,
    CourseLessonResource,
    CourseLessonRevision,
)
from app.modules.lms.schemas import LessonOut, ResourceOut, RevisionOut, RevisionSummaryOut


async def load_resources(
    ctx: AuthContext, revision_ids: list[uuid.UUID]
) -> dict[uuid.UUID, list[ResourceOut]]:
    if not revision_ids:
        return {}
    rows = (
        await ctx.db.execute(
            select(CourseLessonResource, ContentFile)
            .outerjoin(ContentFile, ContentFile.id == CourseLessonResource.file_id)
            .where(CourseLessonResource.revision_id.in_(revision_ids))
            .order_by(CourseLessonResource.position, CourseLessonResource.created_at)
        )
    ).all()
    out: dict[uuid.UUID, list[ResourceOut]] = {}
    for r, f in rows:
        item = ResourceOut.model_validate(r)
        if f is not None:
            item.file_name = f.original_filename
            item.file_category = f.category
            item.file_content_type = f.content_type
            item.file_size_bytes = f.size_bytes
            item.file_status = f.status
        out.setdefault(r.revision_id, []).append(item)
    return out


async def revision_summaries(
    ctx: AuthContext, revisions: list[CourseLessonRevision]
) -> list[RevisionSummaryOut]:
    names = await user_names(
        ctx, [r.created_by for r in revisions] + [r.published_by for r in revisions]
    )
    return [
        RevisionSummaryOut(
            id=r.id,
            revision_number=r.revision_number,
            state=r.state,
            title=r.title,
            lesson_type=r.lesson_type,
            change_note=r.change_note,
            restored_from_revision_id=r.restored_from_revision_id,
            created_by=r.created_by,
            created_by_name=names.get(r.created_by) if r.created_by else None,
            created_at=r.created_at,
            published_at=r.published_at,
            published_by=r.published_by,
            published_by_name=names.get(r.published_by) if r.published_by else None,
            version=r.version,
        )
        for r in revisions
    ]


async def revision_details(
    ctx: AuthContext, revisions: list[CourseLessonRevision]
) -> list[RevisionOut]:
    summaries = await revision_summaries(ctx, revisions)
    resources = await load_resources(ctx, [r.id for r in revisions])
    return [
        RevisionOut(
            **s.model_dump(),
            body_markdown=r.body_markdown,
            duration_minutes=r.duration_minutes,
            resources=resources.get(r.id, []),
        )
        for s, r in zip(summaries, revisions, strict=True)
    ]


async def lesson_detail(ctx: AuthContext, lesson: CourseLesson) -> LessonOut:
    ids = [i for i in (lesson.draft_revision_id, lesson.published_revision_id) if i is not None]
    revisions = (
        (await ctx.db.execute(select(CourseLessonRevision).where(CourseLessonRevision.id.in_(ids))))
        .scalars()
        .all()
        if ids
        else []
    )
    by_id = {r.id: r for r in revisions}
    draft = by_id.get(lesson.draft_revision_id) if lesson.draft_revision_id else None
    published = by_id.get(lesson.published_revision_id) if lesson.published_revision_id else None
    details = {
        d.id: d
        for d in await revision_details(ctx, [r for r in (draft, published) if r is not None])
    }
    return LessonOut(
        id=lesson.id,
        course_id=lesson.course_id,
        module_id=lesson.module_id,
        section_id=lesson.section_id,
        position=lesson.position,
        is_published=lesson.is_published,
        is_required=lesson.is_required,
        has_draft=draft is not None,
        has_published=published is not None,
        state=lesson_state(lesson.is_published, draft is not None, published is not None),
        version=lesson.version,
        draft=details.get(draft.id) if draft else None,
        published=details.get(published.id) if published else None,
        created_at=lesson.created_at,
        updated_at=lesson.updated_at,
    )
