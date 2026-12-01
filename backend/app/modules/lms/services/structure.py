"""Module and section creation services (extracted from the structure endpoints)."""

import uuid

from sqlalchemy import func, select

from app.authz.context import AuthContext
from app.authz.permissions import P
from app.core.errors import BusinessRuleError
from app.modules.crud.toolkit import audit
from app.modules.lms.common import course_for, load_module, next_position
from app.modules.lms.content_rules import MAX_MODULES_PER_COURSE, MAX_SECTIONS_PER_MODULE
from app.modules.lms.models import CourseModule, CourseSection
from app.modules.lms.schemas import ModuleCreate, SectionCreate


async def create_module(ctx: AuthContext, course_id: uuid.UUID, body: ModuleCreate) -> CourseModule:
    """Append a module to a course. Locks the course row; flushes and audits; no commit."""
    await course_for(ctx, course_id, P.COURSE_CONTENT_MANAGE, write=True, lock=True)

    count = int(
        (
            await ctx.db.execute(
                select(func.count())
                .select_from(CourseModule)
                .where(CourseModule.course_id == course_id)
            )
        ).scalar_one()
    )
    if count >= MAX_MODULES_PER_COURSE:
        raise BusinessRuleError(
            f"A course can have at most {MAX_MODULES_PER_COURSE} modules", code="LIMIT_REACHED"
        )
    module = CourseModule(
        tenant_id=ctx.tenant_id,
        course_id=course_id,
        title=body.title,
        description=body.description,
        position=await next_position(
            ctx, CourseModule.position, CourseModule.course_id == course_id
        ),
        created_by=ctx.user_id,
        updated_by=ctx.user_id,
    )
    ctx.db.add(module)
    await ctx.db.flush()
    await audit(
        ctx,
        "lms.module.created",
        "course_module",
        module.id,
        {"courseId": str(course_id), "title": module.title},
    )
    return module


async def create_section(
    ctx: AuthContext, course_id: uuid.UUID, module_id: uuid.UUID, body: SectionCreate
) -> CourseSection:
    """Append a section to a module. Locks the course row; flushes and audits; no commit."""
    await course_for(ctx, course_id, P.COURSE_CONTENT_MANAGE, write=True, lock=True)
    await load_module(ctx, course_id, module_id)

    count = int(
        (
            await ctx.db.execute(
                select(func.count())
                .select_from(CourseSection)
                .where(CourseSection.module_id == module_id)
            )
        ).scalar_one()
    )
    if count >= MAX_SECTIONS_PER_MODULE:
        raise BusinessRuleError(
            f"A module can have at most {MAX_SECTIONS_PER_MODULE} sections", code="LIMIT_REACHED"
        )
    section = CourseSection(
        tenant_id=ctx.tenant_id,
        course_id=course_id,
        module_id=module_id,
        title=body.title,
        description=body.description,
        position=await next_position(
            ctx, CourseSection.position, CourseSection.module_id == module_id
        ),
        created_by=ctx.user_id,
        updated_by=ctx.user_id,
    )
    ctx.db.add(section)
    await ctx.db.flush()
    await audit(
        ctx,
        "lms.section.created",
        "course_section",
        section.id,
        {"courseId": str(course_id), "moduleId": str(module_id), "title": section.title},
    )
    return section
