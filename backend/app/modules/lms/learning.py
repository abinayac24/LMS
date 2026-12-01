"""Student learning portal API (Sprint 1D): my courses, course outline, lesson completion.

Everything here reuses the Sprint 1B/1C structures: the PUBLISHED revision of a lesson, published
modules/sections, and the signed-URL file access in ``file_access.py``. Visibility is decided by
``learning_rules`` (published course + active student + active enrolment in an assigned batch/section)
and by the publication flags of every level; drafts and unpublished revisions never appear.
"""

import uuid
from collections import defaultdict
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert

from app.authz.context import AuthContext
from app.authz.dependencies import require_permission
from app.authz.permissions import P
from app.core.errors import NotFoundError
from app.core.responses import Envelope, ok
from app.modules.crud.ratelimit import write_rate_limit
from app.modules.crud.toolkit import audit
from app.modules.identity.models import User
from app.modules.lms.file_access import _published_chain
from app.modules.lms.learning_rules import (
    active_student_id,
    assigned_course_ids,
    student_may_see_course,
)
from app.modules.lms.models import (
    Course,
    CourseCategory,
    CourseInstructor,
    CourseLesson,
    CourseLessonRevision,
    CourseModule,
    CourseSection,
    LessonProgress,
    StudentLessonActivity,
)
from app.modules.lms.schemas import (
    CompletionOut,
    LearnCourseDetailOut,
    LearnCourseOut,
    LearnLessonItem,
    LearnModuleItem,
    LearnSectionItem,
)

router = APIRouter(tags=["lms-learning"])


async def _student(ctx: AuthContext) -> uuid.UUID:
    student_id = await active_student_id(ctx)
    if student_id is None:
        raise NotFoundError("Course not found")
    return student_id


async def _visible_courses(
    ctx: AuthContext, student_id: uuid.UUID, only: uuid.UUID | None = None
) -> list[Course]:
    stmt = (
        select(Course)
        .where(Course.status == "published", Course.id.in_(assigned_course_ids(student_id)))
        .order_by(Course.title, Course.id)
    )
    if only is not None:
        stmt = stmt.where(Course.id == only)
    return list((await ctx.db.execute(stmt)).scalars())


Structure = tuple[list[CourseModule], list[CourseSection], list[Any]]


async def _load_structure(ctx: AuthContext, course_ids: list[uuid.UUID]) -> Structure:
    """Published modules, sections and lessons (with their published revision) of the courses.
    Student-independent, so staff progress loads it once for every student."""
    if not course_ids:
        return [], [], []
    modules = (
        (
            await ctx.db.execute(
                select(CourseModule)
                .where(CourseModule.course_id.in_(course_ids), CourseModule.is_published.is_(True))
                .order_by(CourseModule.course_id, CourseModule.position)
            )
        )
        .scalars()
        .all()
    )
    sections = (
        (
            await ctx.db.execute(
                select(CourseSection)
                .where(
                    CourseSection.course_id.in_(course_ids), CourseSection.is_published.is_(True)
                )
                .order_by(CourseSection.module_id, CourseSection.position)
            )
        )
        .scalars()
        .all()
    )
    rows = (
        await ctx.db.execute(
            select(CourseLesson, CourseLessonRevision)
            .join(
                CourseLessonRevision, CourseLessonRevision.id == CourseLesson.published_revision_id
            )
            .where(
                CourseLesson.course_id.in_(course_ids),
                CourseLesson.is_published.is_(True),
                CourseLessonRevision.state == "published",
            )
            .order_by(CourseLesson.module_id, CourseLesson.position)
        )
    ).all()
    return list(modules), list(sections), list(rows)


def _build_outlines(
    structure: Structure, done: set[uuid.UUID]
) -> dict[uuid.UUID, list[LearnModuleItem]]:
    """The learner outline for one student's set of completed lesson ids."""
    modules, sections, rows = structure
    section_ids = {s.id for s in sections}
    module_ids = {m.id for m in modules}
    loose: dict[uuid.UUID, list[LearnLessonItem]] = defaultdict(list)
    in_section: dict[uuid.UUID, list[LearnLessonItem]] = defaultdict(list)
    for lesson, rev in rows:
        if lesson.module_id not in module_ids:  # a hidden module hides everything inside it
            continue
        item = LearnLessonItem(
            id=lesson.id,
            title=rev.title,
            lesson_type=rev.lesson_type,
            duration_minutes=rev.duration_minutes,
            is_required=lesson.is_required,
            completed=lesson.id in done,
        )
        if lesson.section_id is None:
            loose[lesson.module_id].append(item)
        elif lesson.section_id in section_ids:  # a hidden section hides its lessons
            in_section[lesson.section_id].append(item)
    by_module_sections: dict[uuid.UUID, list[LearnSectionItem]] = defaultdict(list)
    for s in sections:
        by_module_sections[s.module_id].append(
            LearnSectionItem(
                id=s.id,
                title=s.title,
                description=s.description,
                lessons=in_section[s.id],
                **_counts(in_section[s.id]),
            )
        )
    out: dict[uuid.UUID, list[LearnModuleItem]] = defaultdict(list)
    for m in modules:
        module_lessons = loose[m.id] + [
            lesson for s in by_module_sections[m.id] for lesson in s.lessons
        ]
        out[m.course_id].append(
            LearnModuleItem(
                id=m.id,
                title=m.title,
                description=m.description,
                lessons=loose[m.id],
                sections=by_module_sections[m.id],
                **_counts(module_lessons),
            )
        )
    return out


async def _outlines(
    ctx: AuthContext, student_id: uuid.UUID, course_ids: list[uuid.UUID]
) -> dict[uuid.UUID, list[LearnModuleItem]]:
    """Published structure per course, in reading order, with the student's completion marks."""
    if not course_ids:
        return {}
    structure = await _load_structure(ctx, course_ids)
    done = set(
        (
            await ctx.db.execute(
                select(LessonProgress.lesson_id).where(LessonProgress.student_id == student_id)
            )
        ).scalars()
    )
    return _build_outlines(structure, done)


def _flatten(modules: list[LearnModuleItem]) -> list[LearnLessonItem]:
    flat: list[LearnLessonItem] = []
    for m in modules:
        flat.extend(m.lessons)  # loose lessons come before the sections
        for s in m.sections:
            flat.extend(s.lessons)
    return flat


def _progress(flat: list[LearnLessonItem]) -> tuple[int, int, int]:
    counted = [lesson for lesson in flat if lesson.is_required]
    total = len(counted)
    completed = sum(1 for lesson in counted if lesson.completed)
    return completed, total, (round(100 * completed / total) if total else 0)


def _counts(lessons: list[LearnLessonItem]) -> dict[str, int]:
    """Required-lesson counts for a module/section (optional lessons are ignored)."""
    completed, total, percent = _progress(lessons)
    return {"completed_lessons": completed, "total_lessons": total, "progress_percent": percent}


def _status(flat: list[LearnLessonItem], *, touched: bool) -> str:
    """not_started / in_progress / completed, derived on every read from the CURRENT published
    content and the student's marks, so content changes and undo recalculate it. A course without
    required published lessons can never be completed."""
    completed, total, _ = _progress(flat)
    if total > 0 and completed == total:
        return "completed"
    return "in_progress" if touched or completed > 0 else "not_started"


async def _completed_at(
    ctx: AuthContext, student_id: uuid.UUID, flat: list[LearnLessonItem]
) -> datetime | None:
    """When the last required lesson was completed (only meaningful for a completed course)."""
    required = [lesson.id for lesson in flat if lesson.is_required]
    if not required:
        return None
    return await ctx.db.scalar(
        select(func.max(LessonProgress.completed_at)).where(
            LessonProgress.student_id == student_id, LessonProgress.lesson_id.in_(required)
        )
    )


async def _last_access(
    ctx: AuthContext, student_id: uuid.UUID, flat: list[LearnLessonItem]
) -> tuple[uuid.UUID | None, datetime | None]:
    """The most recently opened lesson that is STILL visible (it is in the published outline,
    which already applies enrolment, publication and hidden-parent rules)."""
    visible = [lesson.id for lesson in flat]
    if not visible:
        return None, None
    row = (
        await ctx.db.execute(
            select(StudentLessonActivity.lesson_id, StudentLessonActivity.last_accessed_at)
            .where(
                StudentLessonActivity.student_id == student_id,
                StudentLessonActivity.lesson_id.in_(visible),
            )
            .order_by(StudentLessonActivity.last_accessed_at.desc())
            .limit(1)
        )
    ).first()
    return (row[0], row[1]) if row else (None, None)


async def _course_cards(
    ctx: AuthContext, student_id: uuid.UUID, courses: list[Course]
) -> tuple[list[LearnCourseOut], dict[uuid.UUID, list[LearnModuleItem]]]:
    ids = [c.id for c in courses]
    outlines = await _outlines(ctx, student_id, ids)
    category_ids = [c.category_id for c in courses if c.category_id]
    categories = {
        cid: name
        for cid, name in (
            await ctx.db.execute(
                select(CourseCategory.id, CourseCategory.name).where(
                    CourseCategory.id.in_(category_ids)
                )
            )
        ).all()
    }
    instructors: dict[uuid.UUID, list[str]] = defaultdict(list)
    for course_id, name in (
        await ctx.db.execute(
            select(CourseInstructor.course_id, User.full_name)
            .join(User, User.id == CourseInstructor.user_id)
            .where(CourseInstructor.course_id.in_(ids))
            .order_by(CourseInstructor.is_primary.desc(), User.full_name)
        )
    ).all():
        instructors[course_id].append(name)
    cards: list[LearnCourseOut] = []
    for c in courses:
        flat = _flatten(outlines.get(c.id, []))
        completed, total, percent = _progress(flat)
        last_id, last_at = await _last_access(ctx, student_id, flat)
        status = _status(flat, touched=last_id is not None)
        # Resume: last opened visible lesson, else the first uncompleted REQUIRED lesson; a
        # completed course has no resume target (the UI offers review through last_lesson_id).
        if status == "completed":
            nxt = None
        else:
            nxt = last_id or next(
                (lesson.id for lesson in flat if lesson.is_required and not lesson.completed), None
            )
        cards.append(
            LearnCourseOut(
                id=c.id,
                code=c.code,
                title=c.title,
                summary=c.summary,
                description=c.description,
                category_name=categories.get(c.category_id) if c.category_id else None,
                thumbnail_url=c.thumbnail_url,
                duration=c.duration,
                instructors=instructors.get(c.id, []),
                total_lessons=total,
                completed_lessons=completed,
                progress_percent=percent,
                next_lesson_id=nxt,
                last_lesson_id=last_id,
                last_accessed_at=last_at,
                started=status != "not_started",
                status=status,  # type: ignore[arg-type]
                completed_at=await _completed_at(ctx, student_id, flat)
                if status == "completed"
                else None,
            )
        )
    return cards, outlines


@router.get(
    "/learn/courses",
    response_model=Envelope[list[LearnCourseOut]],
    summary="My Learning: the courses assigned to me (published only) with my progress",
)
async def my_courses(
    ctx: AuthContext = Depends(require_permission(P.LMS_LEARNING_ACCESS)),
) -> dict[str, Any]:
    student_id = await active_student_id(ctx)
    if student_id is None:
        return ok([])  # not an active student: nothing is assigned
    cards, _ = await _course_cards(ctx, student_id, await _visible_courses(ctx, student_id))
    return ok(cards)


@router.get(
    "/learn/courses/{course_id}",
    response_model=Envelope[LearnCourseDetailOut],
    summary="A course as a learner sees it: objectives and the published curriculum",
)
async def my_course(
    course_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.LMS_LEARNING_ACCESS)),
) -> dict[str, Any]:
    student_id = await _student(ctx)
    courses = await _visible_courses(ctx, student_id, only=course_id)
    if not courses:
        raise NotFoundError("Course not found")
    cards, outlines = await _course_cards(ctx, student_id, courses)
    objectives = [str(o) for o in (courses[0].learning_objectives or [])]
    return ok(
        LearnCourseDetailOut(
            **cards[0].model_dump(),
            learning_objectives=objectives,
            modules=outlines.get(course_id, []),
        )
    )


async def _completion_out(
    ctx: AuthContext, student_id: uuid.UUID, course_id: uuid.UUID, lesson_id: uuid.UUID, done: bool
) -> CompletionOut:
    flat = _flatten((await _outlines(ctx, student_id, [course_id])).get(course_id, []))
    completed, total, percent = _progress(flat)
    touched = any(lesson.completed for lesson in flat) or (
        (await _last_access(ctx, student_id, flat))[0] is not None
    )
    status = _status(flat, touched=touched)
    return CompletionOut(
        lesson_id=lesson_id,
        completed=done,
        completed_lessons=completed,
        total_lessons=total,
        progress_percent=percent,
        status=status,  # type: ignore[arg-type]
        completed_at=await _completed_at(ctx, student_id, flat) if status == "completed" else None,
    )


async def _visible_lesson(ctx: AuthContext, lesson_id: uuid.UUID) -> tuple[uuid.UUID, uuid.UUID]:
    student_id = await _student(ctx)
    chain = await _published_chain(ctx, lesson_id)
    if chain is None:
        raise NotFoundError("Lesson not found")
    course = chain[0]
    if not await student_may_see_course(ctx, course):
        raise NotFoundError("Lesson not found")
    return student_id, course.id


@router.post(
    "/learn/lessons/{lesson_id}/complete",
    response_model=Envelope[CompletionOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Mark a lesson complete (idempotent)",
)
async def complete_lesson(
    lesson_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.LMS_LEARNING_ACCESS)),
) -> dict[str, Any]:
    student_id, course_id = await _visible_lesson(ctx, lesson_id)
    inserted = await ctx.db.scalar(
        insert(LessonProgress)
        .values(tenant_id=ctx.tenant_id, lesson_id=lesson_id, student_id=student_id)
        .on_conflict_do_nothing(index_elements=["tenant_id", "student_id", "lesson_id"])
        .returning(LessonProgress.id)
    )
    out = await _completion_out(ctx, student_id, course_id, lesson_id, True)
    if inserted is not None and out.status == "completed":
        # A NEW mark that leaves every required lesson done: the course just became completed
        # when this lesson is required (an optional mark cannot change a completed course).
        lesson_required = await ctx.db.scalar(
            select(CourseLesson.is_required).where(CourseLesson.id == lesson_id)
        )
        if lesson_required:
            await audit(
                ctx,
                "lms.course.completed",
                "course",
                course_id,
                {"student_id": str(student_id), "lesson_id": str(lesson_id)},
            )
    await ctx.db.commit()
    return ok(out)


@router.delete(
    "/learn/lessons/{lesson_id}/complete",
    response_model=Envelope[CompletionOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Undo a lesson completion (idempotent)",
)
async def uncomplete_lesson(
    lesson_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.LMS_LEARNING_ACCESS)),
) -> dict[str, Any]:
    student_id, course_id = await _visible_lesson(ctx, lesson_id)
    await ctx.db.execute(
        delete(LessonProgress).where(
            LessonProgress.student_id == student_id, LessonProgress.lesson_id == lesson_id
        )
    )
    await ctx.db.commit()
    return ok(await _completion_out(ctx, student_id, course_id, lesson_id, False))
