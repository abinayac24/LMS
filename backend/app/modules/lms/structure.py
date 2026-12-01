"""Course outline: modules, sections, the outline read and the atomic reorder."""

import uuid
from typing import Any

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import aliased

from app.authz.context import AuthContext
from app.authz.dependencies import require_permission
from app.authz.permissions import P
from app.core.errors import BusinessRuleError, ConflictError
from app.core.responses import Envelope, ok
from app.modules.crud import idempotency as idem
from app.modules.crud.ratelimit import write_rate_limit
from app.modules.crud.toolkit import audit
from app.modules.lms.common import (
    course_for,
    lesson_state,
    load_module,
    load_section,
    renumber_modules,
    renumber_sections,
    require_publish,
)
from app.modules.lms.models import (
    CourseLesson,
    CourseLessonRevision,
    CourseModule,
    CourseSection,
)
from app.modules.lms.schemas import (
    ImpactOut,
    ModuleCreate,
    ModuleOut,
    ModuleUpdate,
    OrderIn,
    OutlineLessonOut,
    OutlineModuleOut,
    OutlineOut,
    OutlineSectionOut,
    SectionCreate,
    SectionOut,
    SectionUpdate,
)
from app.modules.lms.services import structure as structure_service

router = APIRouter(tags=["lms-structure"])


def _stale() -> ConflictError:
    return ConflictError(
        "This item was modified by another user. Please reload and retry.", code="STALE_VERSION"
    )


# ----------------------------------------------------------------------------- outline
@router.get(
    "/courses/{course_id}/outline",
    response_model=Envelope[OutlineOut],
    summary="Course outline: modules, sections and lessons with their publication state",
)
async def get_outline(
    course_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.COURSE_VIEW)),
) -> dict[str, Any]:
    course = await course_for(ctx, course_id, P.COURSE_VIEW)

    modules = (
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
    sections = (
        (
            await ctx.db.execute(
                select(CourseSection)
                .where(CourseSection.course_id == course_id)
                .order_by(CourseSection.position, CourseSection.created_at, CourseSection.id)
            )
        )
        .scalars()
        .all()
    )
    draft = aliased(CourseLessonRevision)
    pub = aliased(CourseLessonRevision)
    lesson_rows = (
        await ctx.db.execute(
            select(CourseLesson, draft.title, draft.lesson_type, pub.title, pub.lesson_type)
            .outerjoin(draft, draft.id == CourseLesson.draft_revision_id)
            .outerjoin(pub, pub.id == CourseLesson.published_revision_id)
            .where(CourseLesson.course_id == course_id)
            .order_by(CourseLesson.position, CourseLesson.created_at, CourseLesson.id)
        )
    ).all()

    by_section: dict[uuid.UUID, list[OutlineLessonOut]] = {}
    loose_by_module: dict[uuid.UUID, list[OutlineLessonOut]] = {}
    for lesson, d_title, d_type, p_title, p_type in lesson_rows:
        has_draft = lesson.draft_revision_id is not None
        has_pub = lesson.published_revision_id is not None
        item = OutlineLessonOut(
            id=lesson.id,
            title=d_title if has_draft else (p_title or ""),
            lesson_type=d_type if has_draft else (p_type or "text"),
            position=lesson.position,
            is_published=lesson.is_published,
            is_required=lesson.is_required,
            has_draft=has_draft,
            has_published=has_pub,
            state=lesson_state(lesson.is_published, has_draft, has_pub),
            version=lesson.version,
        )
        if lesson.section_id is None:
            loose_by_module.setdefault(lesson.module_id, []).append(item)
        else:
            by_section.setdefault(lesson.section_id, []).append(item)

    sections_by_module: dict[uuid.UUID, list[OutlineSectionOut]] = {}
    for s in sections:
        sections_by_module.setdefault(s.module_id, []).append(
            OutlineSectionOut(
                id=s.id,
                title=s.title,
                position=s.position,
                is_published=s.is_published,
                version=s.version,
                lessons=by_section.get(s.id, []),
            )
        )
    out = OutlineOut(
        course_id=course.id,
        course_title=course.title,
        course_code=course.code,
        course_status=course.status,
        modules=[
            OutlineModuleOut(
                id=m.id,
                title=m.title,
                position=m.position,
                is_published=m.is_published,
                version=m.version,
                lessons=loose_by_module.get(m.id, []),
                sections=sections_by_module.get(m.id, []),
            )
            for m in modules
        ],
    )
    return ok(out)


# ----------------------------------------------------------------------------- modules
@router.post(
    "/courses/{course_id}/modules",
    response_model=Envelope[ModuleOut],
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(write_rate_limit)],
    summary="Add a module",
)
async def create_module(
    course_id: uuid.UUID,
    request: Request,
    response: Response,
    body: ModuleCreate,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CONTENT_MANAGE)),
) -> dict[str, Any]:
    guard = await idem.begin(ctx, request, response, body)
    if guard.replay is not None:
        return guard.replay
    module = await structure_service.create_module(ctx, course_id, body)
    payload = ok(ModuleOut.model_validate(module))
    await guard.save(ctx, status.HTTP_201_CREATED, payload)
    await ctx.db.commit()
    return payload


@router.patch(
    "/courses/{course_id}/modules/{module_id}",
    response_model=Envelope[ModuleOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Edit a module or toggle its publication",
)
async def update_module(
    course_id: uuid.UUID,
    module_id: uuid.UUID,
    body: ModuleUpdate,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CONTENT_MANAGE)),
) -> dict[str, Any]:
    await course_for(ctx, course_id, P.COURSE_CONTENT_MANAGE, write=True, lock="share")
    module = await load_module(ctx, course_id, module_id, lock=True)
    if module.version != body.version:
        raise _stale()
    if body.is_published is not None and body.is_published != module.is_published:
        await require_publish(ctx, course_id)
    before = {"title": module.title, "isPublished": module.is_published}
    if body.title is not None:
        module.title = body.title
    if "description" in body.model_fields_set:
        module.description = body.description
    if body.is_published is not None:
        module.is_published = body.is_published
    module.version += 1
    module.updated_by = ctx.user_id
    await ctx.db.flush()
    await ctx.db.refresh(module)  # updated_at is set by the database trigger
    await audit(
        ctx,
        "lms.module.updated",
        "course_module",
        module.id,
        before_state=before,
        after_state={"title": module.title, "isPublished": module.is_published},
    )
    await ctx.db.commit()
    return ok(ModuleOut.model_validate(module))


async def _module_impact(ctx: AuthContext, module_id: uuid.UUID) -> ImpactOut:
    sections = int(
        (
            await ctx.db.execute(
                select(func.count())
                .select_from(CourseSection)
                .where(CourseSection.module_id == module_id)
            )
        ).scalar_one()
    )
    lessons, published = (
        await ctx.db.execute(
            select(
                func.count(),
                func.count(CourseLesson.published_revision_id),
            ).where(CourseLesson.module_id == module_id)
        )
    ).one()
    return _impact(sections=sections, lessons=int(lessons), published=int(published))


def _impact(*, sections: int, lessons: int, published: int) -> ImpactOut:
    warnings: list[str] = []
    if sections:
        warnings.append(f"{sections} section(s) will be deleted.")
    if lessons:
        warnings.append(f"{lessons} lesson(s) and their drafts will be deleted.")
    if published:
        warnings.append(
            f"{published} lesson(s) have published content; deleting them needs the publish permission."
        )
    return ImpactOut(
        can_delete=True,
        requires_publish_permission=published > 0,
        section_count=sections,
        lesson_count=lessons,
        published_lesson_count=published,
        warnings=warnings,
    )


async def _check_delete(
    ctx: AuthContext, course_id: uuid.UUID, impact: ImpactOut, confirm: bool
) -> None:
    if impact.published_lesson_count > 0:
        await require_publish(ctx, course_id)
    if impact.lesson_count > 0 and not confirm:
        raise ConflictError(
            "This deletes lessons. Confirm to continue.", code="IMPACT_CONFIRMATION_REQUIRED"
        )


@router.get(
    "/courses/{course_id}/modules/{module_id}/dependents",
    response_model=Envelope[ImpactOut],
    summary="What deleting a module would remove",
)
async def module_dependents(
    course_id: uuid.UUID,
    module_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.COURSE_VIEW)),
) -> dict[str, Any]:
    await course_for(ctx, course_id, P.COURSE_VIEW)
    await load_module(ctx, course_id, module_id)
    return ok(await _module_impact(ctx, module_id))


@router.delete(
    "/courses/{course_id}/modules/{module_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(write_rate_limit)],
    summary="Delete a module with its sections and lessons",
)
async def delete_module(
    course_id: uuid.UUID,
    module_id: uuid.UUID,
    confirm: bool = False,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CONTENT_MANAGE)),
) -> Response:
    await course_for(ctx, course_id, P.COURSE_CONTENT_MANAGE, write=True, lock=True)
    module = await load_module(ctx, course_id, module_id)
    impact = await _module_impact(ctx, module_id)
    await _check_delete(ctx, course_id, impact, confirm)
    before = {
        "title": module.title,
        "sections": impact.section_count,
        "lessons": impact.lesson_count,
        "publishedLessons": impact.published_lesson_count,
    }
    await ctx.db.delete(module)
    await ctx.db.flush()
    await renumber_modules(ctx, course_id)
    await audit(ctx, "lms.module.deleted", "course_module", module_id, before_state=before)
    await ctx.db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ----------------------------------------------------------------------------- sections
@router.post(
    "/courses/{course_id}/modules/{module_id}/sections",
    response_model=Envelope[SectionOut],
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(write_rate_limit)],
    summary="Add a section to a module",
)
async def create_section(
    course_id: uuid.UUID,
    module_id: uuid.UUID,
    request: Request,
    response: Response,
    body: SectionCreate,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CONTENT_MANAGE)),
) -> dict[str, Any]:
    guard = await idem.begin(ctx, request, response, body)
    if guard.replay is not None:
        return guard.replay
    section = await structure_service.create_section(ctx, course_id, module_id, body)
    payload = ok(SectionOut.model_validate(section))
    await guard.save(ctx, status.HTTP_201_CREATED, payload)
    await ctx.db.commit()
    return payload


@router.patch(
    "/courses/{course_id}/sections/{section_id}",
    response_model=Envelope[SectionOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Edit a section or toggle its publication",
)
async def update_section(
    course_id: uuid.UUID,
    section_id: uuid.UUID,
    body: SectionUpdate,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CONTENT_MANAGE)),
) -> dict[str, Any]:
    await course_for(ctx, course_id, P.COURSE_CONTENT_MANAGE, write=True, lock="share")
    section = await load_section(ctx, course_id, section_id, lock=True)
    if section.version != body.version:
        raise _stale()
    if body.is_published is not None and body.is_published != section.is_published:
        await require_publish(ctx, course_id)
    before = {"title": section.title, "isPublished": section.is_published}
    if body.title is not None:
        section.title = body.title
    if "description" in body.model_fields_set:
        section.description = body.description
    if body.is_published is not None:
        section.is_published = body.is_published
    section.version += 1
    section.updated_by = ctx.user_id
    await ctx.db.flush()
    await ctx.db.refresh(section)  # updated_at is set by the database trigger
    await audit(
        ctx,
        "lms.section.updated",
        "course_section",
        section.id,
        before_state=before,
        after_state={"title": section.title, "isPublished": section.is_published},
    )
    await ctx.db.commit()
    return ok(SectionOut.model_validate(section))


async def _section_impact(ctx: AuthContext, section_id: uuid.UUID) -> ImpactOut:
    lessons, published = (
        await ctx.db.execute(
            select(func.count(), func.count(CourseLesson.published_revision_id)).where(
                CourseLesson.section_id == section_id
            )
        )
    ).one()
    return _impact(sections=0, lessons=int(lessons), published=int(published))


@router.get(
    "/courses/{course_id}/sections/{section_id}/dependents",
    response_model=Envelope[ImpactOut],
    summary="What deleting a section would remove",
)
async def section_dependents(
    course_id: uuid.UUID,
    section_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.COURSE_VIEW)),
) -> dict[str, Any]:
    await course_for(ctx, course_id, P.COURSE_VIEW)
    await load_section(ctx, course_id, section_id)
    return ok(await _section_impact(ctx, section_id))


@router.delete(
    "/courses/{course_id}/sections/{section_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(write_rate_limit)],
    summary="Delete a section with its lessons",
)
async def delete_section(
    course_id: uuid.UUID,
    section_id: uuid.UUID,
    confirm: bool = False,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CONTENT_MANAGE)),
) -> Response:
    await course_for(ctx, course_id, P.COURSE_CONTENT_MANAGE, write=True, lock=True)
    section = await load_section(ctx, course_id, section_id)
    impact = await _section_impact(ctx, section_id)
    await _check_delete(ctx, course_id, impact, confirm)
    module_id = section.module_id
    before = {
        "title": section.title,
        "lessons": impact.lesson_count,
        "publishedLessons": impact.published_lesson_count,
    }
    await ctx.db.delete(section)
    await ctx.db.flush()
    await renumber_sections(ctx, module_id)
    await audit(ctx, "lms.section.deleted", "course_section", section_id, before_state=before)
    await ctx.db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ----------------------------------------------------------------------------- reorder
@router.put(
    "/courses/{course_id}/outline/order",
    response_model=Envelope[OutlineOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Reorder modules, sections and lessons (and move lessons) atomically",
)
async def reorder_outline(
    course_id: uuid.UUID,
    body: OrderIn,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CONTENT_MANAGE)),
) -> dict[str, Any]:
    await course_for(ctx, course_id, P.COURSE_CONTENT_MANAGE, write=True, lock=True)

    modules = {
        m.id: m
        for m in (
            await ctx.db.execute(select(CourseModule).where(CourseModule.course_id == course_id))
        )
        .scalars()
        .all()
    }
    sections = {
        s.id: s
        for s in (
            await ctx.db.execute(select(CourseSection).where(CourseSection.course_id == course_id))
        )
        .scalars()
        .all()
    }
    lessons = {
        item.id: item
        for item in (
            await ctx.db.execute(select(CourseLesson).where(CourseLesson.course_id == course_id))
        )
        .scalars()
        .all()
    }

    sent_modules = [m.id for m in body.modules]
    sent_sections = [s.id for m in body.modules for s in m.sections]
    sent_lessons = [
        *(lid for m in body.modules for lid in m.lesson_ids),
        *(lid for m in body.modules for s in m.sections for lid in s.lesson_ids),
    ]
    for label, sent in (
        ("modules", sent_modules),
        ("sections", sent_sections),
        ("lessons", sent_lessons),
    ):
        if len(sent) != len(set(sent)):
            raise BusinessRuleError(f"The same {label[:-1]} is listed twice", code="INVALID_ORDER")
    if (
        set(sent_modules) != set(modules)
        or set(sent_sections) != set(sections)
        or set(sent_lessons) != set(lessons)
    ):
        raise ConflictError(
            "The course outline changed while you were editing it. Reload and try again.",
            code="OUTLINE_CHANGED",
        )
    for m in body.modules:
        for s in m.sections:
            if sections[s.id].module_id != m.id:
                raise BusinessRuleError(
                    "A section cannot be moved to another module", code="INVALID_ORDER"
                )

    changed = 0
    for m_index, m in enumerate(body.modules, start=1):
        mod = modules[m.id]
        if mod.position != m_index:
            mod.position = m_index
            mod.updated_by = ctx.user_id
            changed += 1
        for l_index, lid in enumerate(m.lesson_ids, start=1):
            changed += _place(lessons[lid], m.id, None, l_index, ctx.user_id)
        for s_index, s in enumerate(m.sections, start=1):
            sec = sections[s.id]
            if sec.position != s_index:
                sec.position = s_index
                sec.updated_by = ctx.user_id
                changed += 1
            for l_index, lid in enumerate(s.lesson_ids, start=1):
                changed += _place(lessons[lid], m.id, s.id, l_index, ctx.user_id)
    await ctx.db.flush()
    await audit(
        ctx,
        "lms.course.outline_reordered",
        "course",
        course_id,
        {
            "modules": len(modules),
            "sections": len(sections),
            "lessons": len(lessons),
            "changed": changed,
        },
    )
    await ctx.db.commit()
    return await get_outline(course_id, ctx)


def _place(
    lesson: CourseLesson,
    module_id: uuid.UUID,
    section_id: uuid.UUID | None,
    position: int,
    user_id: uuid.UUID,
) -> int:
    if (
        lesson.module_id == module_id
        and lesson.section_id == section_id
        and lesson.position == position
    ):
        return 0
    lesson.module_id = module_id
    lesson.section_id = section_id
    lesson.position = position
    lesson.updated_by = user_id
    return 1
