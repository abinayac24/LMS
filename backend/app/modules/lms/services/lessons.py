"""Lesson creation service (extracted from ``POST /courses/{id}/lessons``)."""

import uuid

from sqlalchemy import func, select

from app.authz.context import AuthContext
from app.authz.permissions import P
from app.core.errors import BusinessRuleError
from app.modules.crud.toolkit import audit
from app.modules.lms.common import course_for, load_module, load_section, next_position
from app.modules.lms.content_rules import MAX_LESSONS_PER_COURSE
from app.modules.lms.models import CourseLesson, CourseLessonRevision
from app.modules.lms.schemas import LessonCreate


async def create_lesson(ctx: AuthContext, course_id: uuid.UUID, body: LessonCreate) -> CourseLesson:
    """Add a lesson with an empty first draft revision. Locks the course row; flushes and
    audits; no commit."""
    await course_for(ctx, course_id, P.COURSE_CONTENT_MANAGE, write=True, lock=True)
    await load_module(ctx, course_id, body.module_id)
    if body.section_id is not None:
        section = await load_section(ctx, course_id, body.section_id)
        if section.module_id != body.module_id:
            raise BusinessRuleError(
                "The section does not belong to that module", code="INVALID_PARENT"
            )

    count = int(
        (
            await ctx.db.execute(
                select(func.count())
                .select_from(CourseLesson)
                .where(CourseLesson.course_id == course_id)
            )
        ).scalar_one()
    )
    if count >= MAX_LESSONS_PER_COURSE:
        raise BusinessRuleError(
            f"A course can have at most {MAX_LESSONS_PER_COURSE} lessons", code="LIMIT_REACHED"
        )

    parent_cond = (
        CourseLesson.section_id.is_(None)
        if body.section_id is None
        else CourseLesson.section_id == body.section_id
    )
    lesson = CourseLesson(
        tenant_id=ctx.tenant_id,
        course_id=course_id,
        module_id=body.module_id,
        section_id=body.section_id,
        position=await next_position(
            ctx, CourseLesson.position, CourseLesson.module_id == body.module_id, parent_cond
        ),
        created_by=ctx.user_id,
        updated_by=ctx.user_id,
    )
    ctx.db.add(lesson)
    await ctx.db.flush()
    draft = CourseLessonRevision(
        tenant_id=ctx.tenant_id,
        lesson_id=lesson.id,
        revision_number=1,
        state="draft",
        title=body.title,
        lesson_type=body.lesson_type,
        body_markdown="",
        created_by=ctx.user_id,
        updated_by=ctx.user_id,
    )
    ctx.db.add(draft)
    await ctx.db.flush()
    lesson.draft_revision_id = draft.id
    await ctx.db.flush()
    await ctx.db.refresh(lesson)

    await audit(
        ctx,
        "lms.lesson.created",
        "course_lesson",
        lesson.id,
        {
            "courseId": str(course_id),
            "moduleId": str(body.module_id),
            "sectionId": str(body.section_id) if body.section_id else None,
            "lessonType": body.lesson_type,
            "title": body.title,
        },
    )
    return lesson
