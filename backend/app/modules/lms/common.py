"""Shared helpers for the course-structure and lesson-authoring routes."""

import uuid
from collections.abc import Iterable
from typing import Any, Literal

from sqlalchemy import func, select

from app.authz.context import AuthContext
from app.authz.permissions import P
from app.authz.types import ResourceRef
from app.core.errors import ConflictError, NotFoundError
from app.modules.identity.models import User
from app.modules.lms.models import (
    ContentImport,
    Course,
    CourseLesson,
    CourseModule,
    CourseSection,
)


async def ensure_not_importing(ctx: AuthContext, course_id: uuid.UUID) -> None:
    """Refuse a change to a course that a package import is still building (409).

    The lock is the import itself: a ``content_imports`` row in ``importing`` status whose report
    records this course. Only that import's own job (its ``BulkAuditCollector`` carries the row id
    and the row belongs to the job's user) may keep writing. Call after authorization, so callers
    who cannot see the course still get 404/403 and learn nothing about imports. The query runs on
    the tenant-bound session (RLS), so another tenant's imports are never visible here.
    """
    row = (
        await ctx.db.execute(
            select(ContentImport.id, ContentImport.created_by).where(
                ContentImport.status == "importing",
                func.jsonb_extract_path_text(ContentImport.report, "import", "courseId")
                == str(course_id),
            )
        )
    ).first()
    if row is None:
        return
    collector = getattr(ctx, "audit_collector", None)
    if (
        collector is not None
        and getattr(collector, "import_id", None) == row.id
        and row.created_by == ctx.user_id
    ):
        return  # the importer itself
    raise ConflictError(
        "This course is still being imported from a package. Wait until the import finishes.",
        code="COURSE_IMPORTING",
    )


async def course_for(
    ctx: AuthContext,
    course_id: uuid.UUID,
    permission: str,
    *,
    write: bool = False,
    lock: bool | Literal["share"] = False,
) -> Course:
    """Load a course and authorize ``permission`` against it (404 when absent or out of scope).

    ``write`` refuses archived courses. ``lock=True`` takes ``FOR UPDATE`` on the course row: it
    serialises structure changes (reordering, caps, numbering) and deletions. ``lock="share"``
    takes ``FOR SHARE``: publishing and visibility changes run concurrently with each other but
    never alongside a delete/reorder/archive, which wait for them and then see their result.
    """
    stmt = select(Course).where(Course.id == course_id)
    if lock == "share":
        stmt = stmt.with_for_update(read=True)
    elif lock:
        stmt = stmt.with_for_update()
    course = (await ctx.db.execute(stmt)).scalar_one_or_none()
    if course is None:
        raise NotFoundError("Course not found")
    await ctx.authz.authorize(permission, ResourceRef("course", course_id))
    if write and course.status == "archived":
        raise ConflictError(
            "This course is archived. Restore it before changing its content.",
            code="COURSE_ARCHIVED",
        )
    if write:
        await ensure_not_importing(ctx, course_id)
    return course


async def require_publish(ctx: AuthContext, course_id: uuid.UUID) -> None:
    """Second check inside a handler whose route marker is ``course.content.manage``."""
    await ctx.authz.authorize(P.COURSE_PUBLISH, ResourceRef("course", course_id))


def lesson_state(is_published: bool, has_draft: bool, has_published: bool) -> str:
    if not has_published:
        return "draft"
    if not is_published:
        return "hidden"
    return "published_with_draft" if has_draft else "published"


async def user_names(ctx: AuthContext, ids: Iterable[uuid.UUID | None]) -> dict[uuid.UUID, str]:
    wanted = {i for i in ids if i is not None}
    if not wanted:
        return {}
    rows = (await ctx.db.execute(select(User.id, User.full_name).where(User.id.in_(wanted)))).all()
    return {uid: name for uid, name in rows}


async def next_position(ctx: AuthContext, column: Any, *conditions: Any) -> int:
    stmt = select(func.coalesce(func.max(column), 0)).where(*conditions)
    value: int = (await ctx.db.execute(stmt)).scalar_one()
    return value + 1


async def load_module(
    ctx: AuthContext, course_id: uuid.UUID, module_id: uuid.UUID, *, lock: bool = False
) -> CourseModule:
    stmt = select(CourseModule).where(
        CourseModule.id == module_id, CourseModule.course_id == course_id
    )
    if lock:
        stmt = stmt.with_for_update()
    module = (await ctx.db.execute(stmt)).scalar_one_or_none()
    if module is None:
        raise NotFoundError("Module not found")
    return module


async def load_section(
    ctx: AuthContext, course_id: uuid.UUID, section_id: uuid.UUID, *, lock: bool = False
) -> CourseSection:
    stmt = select(CourseSection).where(
        CourseSection.id == section_id, CourseSection.course_id == course_id
    )
    if lock:
        stmt = stmt.with_for_update()
    section = (await ctx.db.execute(stmt)).scalar_one_or_none()
    if section is None:
        raise NotFoundError("Section not found")
    return section


async def load_lesson(
    ctx: AuthContext, course_id: uuid.UUID, lesson_id: uuid.UUID, *, lock: bool = False
) -> CourseLesson:
    stmt = select(CourseLesson).where(
        CourseLesson.id == lesson_id, CourseLesson.course_id == course_id
    )
    if lock:
        stmt = stmt.with_for_update()
    lesson = (await ctx.db.execute(stmt)).scalar_one_or_none()
    if lesson is None:
        raise NotFoundError("Lesson not found")
    return lesson


async def renumber_modules(ctx: AuthContext, course_id: uuid.UUID) -> None:
    rows = (
        (
            await ctx.db.execute(
                select(CourseModule)
                .where(CourseModule.course_id == course_id)
                .order_by(CourseModule.position, CourseModule.created_at, CourseModule.id)
            )
        )
        .scalars()
        .all()
    )
    for index, row in enumerate(rows, start=1):
        if row.position != index:
            row.position = index


async def renumber_sections(ctx: AuthContext, module_id: uuid.UUID) -> None:
    rows = (
        (
            await ctx.db.execute(
                select(CourseSection)
                .where(CourseSection.module_id == module_id)
                .order_by(CourseSection.position, CourseSection.created_at, CourseSection.id)
            )
        )
        .scalars()
        .all()
    )
    for index, row in enumerate(rows, start=1):
        if row.position != index:
            row.position = index


async def renumber_lessons(
    ctx: AuthContext, module_id: uuid.UUID, section_id: uuid.UUID | None
) -> None:
    cond = (
        CourseLesson.section_id.is_(None)
        if section_id is None
        else CourseLesson.section_id == section_id
    )
    rows = (
        (
            await ctx.db.execute(
                select(CourseLesson)
                .where(CourseLesson.module_id == module_id, cond)
                .order_by(CourseLesson.position, CourseLesson.created_at, CourseLesson.id)
            )
        )
        .scalars()
        .all()
    )
    for index, row in enumerate(rows, start=1):
        if row.position != index:
            row.position = index
