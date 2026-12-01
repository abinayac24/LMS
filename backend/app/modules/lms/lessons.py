"""Lessons: create (with the first draft revision), read, flags, delete."""

import uuid
from typing import Any

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy import func, select

from app.authz.context import AuthContext
from app.authz.dependencies import require_permission
from app.authz.permissions import P
from app.core.errors import ConflictError
from app.core.responses import Envelope, ok
from app.modules.crud import idempotency as idem
from app.modules.crud.ratelimit import write_rate_limit
from app.modules.crud.toolkit import audit
from app.modules.lms.common import (
    course_for,
    load_lesson,
    renumber_lessons,
    require_publish,
)
from app.modules.lms.models import CourseLesson, CourseLessonRevision
from app.modules.lms.schemas import ImpactOut, LessonCreate, LessonOut, LessonUpdate
from app.modules.lms.serializers import lesson_detail
from app.modules.lms.services import lessons as lesson_service

router = APIRouter(tags=["lms-lessons"])


@router.post(
    "/courses/{course_id}/lessons",
    response_model=Envelope[LessonOut],
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(write_rate_limit)],
    summary="Add a lesson (created with an empty first draft)",
)
async def create_lesson(
    course_id: uuid.UUID,
    request: Request,
    response: Response,
    body: LessonCreate,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CONTENT_MANAGE)),
) -> dict[str, Any]:
    guard = await idem.begin(ctx, request, response, body)
    if guard.replay is not None:
        return guard.replay
    lesson = await lesson_service.create_lesson(ctx, course_id, body)
    payload = ok(await lesson_detail(ctx, lesson))
    await guard.save(ctx, status.HTTP_201_CREATED, payload)
    await ctx.db.commit()
    return payload


@router.get(
    "/courses/{course_id}/lessons/{lesson_id}",
    response_model=Envelope[LessonOut],
    summary="A lesson with its draft and published revisions (staff only)",
)
async def get_lesson(
    course_id: uuid.UUID,
    lesson_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.COURSE_VIEW)),
) -> dict[str, Any]:
    await course_for(ctx, course_id, P.COURSE_VIEW)
    lesson = await load_lesson(ctx, course_id, lesson_id)
    return ok(await lesson_detail(ctx, lesson))


@router.patch(
    "/courses/{course_id}/lessons/{lesson_id}",
    response_model=Envelope[LessonOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Lesson flags: required, published (content is edited through the draft)",
)
async def update_lesson(
    course_id: uuid.UUID,
    lesson_id: uuid.UUID,
    body: LessonUpdate,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CONTENT_MANAGE)),
) -> dict[str, Any]:
    await course_for(ctx, course_id, P.COURSE_CONTENT_MANAGE, write=True, lock="share")
    lesson = await load_lesson(ctx, course_id, lesson_id, lock=True)
    if lesson.version != body.version:
        raise ConflictError(
            "This lesson was modified by another user. Please reload and retry.",
            code="STALE_VERSION",
        )
    if body.is_published is not None and body.is_published != lesson.is_published:
        await require_publish(ctx, course_id)
        if body.is_published and lesson.published_revision_id is None:
            raise ConflictError("Publish a revision of this lesson first.", code="NOT_PUBLISHABLE")
    before = {"isPublished": lesson.is_published, "isRequired": lesson.is_required}
    if body.is_required is not None:
        lesson.is_required = body.is_required
    if body.is_published is not None:
        lesson.is_published = body.is_published
    lesson.version += 1
    lesson.updated_by = ctx.user_id
    await ctx.db.flush()
    await ctx.db.refresh(lesson)
    await audit(
        ctx,
        "lms.lesson.updated",
        "course_lesson",
        lesson.id,
        before_state=before,
        after_state={"isPublished": lesson.is_published, "isRequired": lesson.is_required},
    )
    payload = ok(await lesson_detail(ctx, lesson))
    await ctx.db.commit()
    return payload


def _lesson_impact(lesson: CourseLesson) -> ImpactOut:
    published = lesson.published_revision_id is not None
    return ImpactOut(
        can_delete=True,
        requires_publish_permission=published,
        lesson_count=1,
        published_lesson_count=1 if published else 0,
        warnings=(
            [
                "This lesson has published content. Deleting it removes it for learners and needs the publish permission."
            ]
            if published
            else []
        ),
    )


@router.get(
    "/courses/{course_id}/lessons/{lesson_id}/dependents",
    response_model=Envelope[ImpactOut],
    summary="What deleting a lesson would remove",
)
async def lesson_dependents(
    course_id: uuid.UUID,
    lesson_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.COURSE_VIEW)),
) -> dict[str, Any]:
    await course_for(ctx, course_id, P.COURSE_VIEW)
    return ok(_lesson_impact(await load_lesson(ctx, course_id, lesson_id)))


@router.delete(
    "/courses/{course_id}/lessons/{lesson_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(write_rate_limit)],
    summary="Delete a lesson and all of its revisions",
)
async def delete_lesson(
    course_id: uuid.UUID,
    lesson_id: uuid.UUID,
    confirm: bool = False,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CONTENT_MANAGE)),
) -> Response:
    await course_for(ctx, course_id, P.COURSE_CONTENT_MANAGE, write=True, lock=True)
    lesson = await load_lesson(ctx, course_id, lesson_id, lock=True)
    impact = _lesson_impact(lesson)
    if impact.requires_publish_permission:
        await require_publish(ctx, course_id)
        if not confirm:
            raise ConflictError(
                "This lesson has published content. Confirm to delete it.",
                code="IMPACT_CONFIRMATION_REQUIRED",
            )
    revisions = int(
        (
            await ctx.db.execute(
                select(func.count())
                .select_from(CourseLessonRevision)
                .where(CourseLessonRevision.lesson_id == lesson_id)
            )
        ).scalar_one()
    )
    module_id, section_id = lesson.module_id, lesson.section_id
    before = {
        "moduleId": str(module_id),
        "sectionId": str(section_id) if section_id else None,
        "wasPublished": impact.published_lesson_count == 1,
        "revisions": revisions,
    }
    await ctx.db.delete(lesson)
    await ctx.db.flush()
    await renumber_lessons(ctx, module_id, section_id)
    await audit(ctx, "lms.lesson.deleted", "course_lesson", lesson_id, before_state=before)
    await ctx.db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
