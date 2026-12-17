"""Courses management API endpoints with ABAC scope filtering."""

import uuid
from typing import Any

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError

from app.authz.context import AuthContext
from app.authz.dependencies import require_permission
from app.authz.permissions import P
from app.authz.types import ResourceRef
from app.core.errors import ConflictError, NotFoundError, ValidationFailedError
from app.core.responses import Envelope, ok
from app.entitlements import limits
from app.modules.crud import idempotency as idem
from app.modules.crud.export import export_csv
from app.modules.crud.ratelimit import write_rate_limit
from app.modules.crud.toolkit import (
    apply_search,
    apply_sort,
    audit,
    integrity_to_conflict,
    list_params,
    paginate,
)
from app.modules.identity.models import User
from app.modules.institution.models import Batch, Campus, Department, Section
from app.modules.lms.common import ensure_not_importing
from app.modules.lms.files import part_key, storage_for
from app.modules.lms.models import (
    ContentFile,
    ContentFilePart,
    Course,
    CourseAssignment,
    CourseCategory,
    CourseInstructor,
    CourseLesson,
)
from app.modules.lms.schemas import (
    CourseCreate,
    CourseDuplicateIn,
    CourseOut,
    CourseUpdate,
    DependentsOut,
    InstructorSummaryOut,
)
from app.modules.lms.scoping import apply_course_scope
from app.modules.lms.services import courses as course_service

_check_placement_scope = course_service.check_placement_scope

router = APIRouter(tags=["lms-courses"])

_SORT_FIELDS = {
    "title": Course.title,
    "code": Course.code,
    "status": Course.status,
    "createdAt": Course.created_at,
    "updatedAt": Course.updated_at,
}


def _build_course_stmt() -> Any:
    """Build the base select query joining category, department, and campus."""
    return (
        select(
            Course,
            CourseCategory.name.label("category_name"),
            Department.name.label("department_name"),
            Campus.name.label("campus_name"),
        )
        .outerjoin(CourseCategory, CourseCategory.id == Course.category_id)
        .outerjoin(Department, Department.id == Course.department_id)
        .outerjoin(Campus, Campus.id == Course.campus_id)
    )


async def _enrich_instructors(ctx: AuthContext, courses: list[CourseOut]) -> None:
    """Bulk-load instructor summaries for a page of courses."""
    if not courses:
        return
    course_ids = [c.id for c in courses]
    stmt = (
        select(
            CourseInstructor.course_id,
            CourseInstructor.user_id,
            CourseInstructor.is_primary,
            User.full_name,
            User.email,
        )
        .join(User, User.id == CourseInstructor.user_id)
        .where(CourseInstructor.course_id.in_(course_ids))
        .order_by(CourseInstructor.is_primary.desc(), CourseInstructor.assigned_at.asc())
    )
    rows = (await ctx.db.execute(stmt)).all()
    by_course: dict[uuid.UUID, list[InstructorSummaryOut]] = {}
    for cid, uid, is_primary, fname, email in rows:
        by_course.setdefault(cid, []).append(
            InstructorSummaryOut(user_id=uid, full_name=fname, email=email, is_primary=is_primary)
        )
    for c in courses:
        c.instructors = by_course.get(c.id, [])
        c.instructor_count = len(c.instructors)


async def _enrich_assignments(ctx: AuthContext, courses: list[CourseOut]) -> None:
    """Bulk-load assigned batch and section labels for a page of courses."""
    if not courses:
        return
    course_ids = [c.id for c in courses]

    # Batch assignments
    batch_stmt = (
        select(CourseAssignment.course_id, Batch.name)
        .join(Batch, Batch.id == CourseAssignment.batch_id)
        .where(CourseAssignment.course_id.in_(course_ids))
        .order_by(Batch.name.asc())
    )
    batch_rows = (await ctx.db.execute(batch_stmt)).all()
    by_course_batches: dict[uuid.UUID, list[str]] = {}
    for cid, bname in batch_rows:
        by_course_batches.setdefault(cid, []).append(bname)

    # Section assignments (joined with their parent batch for clarity: "Batch · Section")
    sec_stmt = (
        select(CourseAssignment.course_id, Section.name, Batch.name)
        .join(Section, Section.id == CourseAssignment.section_id)
        .join(Batch, Batch.id == Section.batch_id)
        .where(CourseAssignment.course_id.in_(course_ids))
        .order_by(Batch.name.asc(), Section.name.asc())
    )
    sec_rows = (await ctx.db.execute(sec_stmt)).all()
    by_course_sections: dict[uuid.UUID, list[str]] = {}
    for cid, sname, bname in sec_rows:
        label = f"{bname} · {sname}" if bname else sname
        by_course_sections.setdefault(cid, []).append(label)

    for c in courses:
        c.assigned_batches = by_course_batches.get(c.id, [])
        c.assigned_sections = by_course_sections.get(c.id, [])


def _row_to_course(row: Any) -> CourseOut:
    course, cat_name, dept_name, camp_name = row
    return CourseOut(
        id=course.id,
        title=course.title,
        code=course.code,
        summary=course.summary,
        description=course.description,
        category_id=course.category_id,
        category_name=cat_name,
        department_id=course.department_id,
        department_name=dept_name,
        campus_id=course.campus_id,
        campus_name=camp_name,
        learning_objectives=list(course.learning_objectives or []),
        duration=course.duration,
        thumbnail_url=course.thumbnail_url,
        status=course.status,
        version=course.version,
        created_at=course.created_at,
        updated_at=course.updated_at,
    )


async def _apply_filters_and_scope(
    ctx: AuthContext, request: Request, stmt: Any
) -> tuple[Any, Any]:
    lp = list_params(request)
    flt = await ctx.authz.scope_filter(P.COURSE_VIEW)
    stmt = apply_course_scope(stmt, flt)

    # Optional query filters
    if lp.status:
        stmt = stmt.where(Course.status == lp.status)
    cat_id = lp.uuid_filter("categoryId")
    if cat_id:
        stmt = stmt.where(Course.category_id == cat_id)
    dept_id = lp.uuid_filter("departmentId")
    if dept_id:
        stmt = stmt.where(Course.department_id == dept_id)
    camp_id = lp.uuid_filter("campusId")
    if camp_id:
        stmt = stmt.where(Course.campus_id == camp_id)

    stmt = apply_search(stmt, lp.q, [Course.title, Course.code])
    stmt = apply_sort(stmt, lp.sort, _SORT_FIELDS, default="title")
    return stmt, lp



async def _ensure_not_quarantined(ctx: AuthContext, course_id: uuid.UUID) -> None:
    """Refuse a course that a platform administrator quarantined (revoked dataset).

    The database trigger is the real guard; this gives a readable 409. A database
    without the quarantine table (migration 0023 pending) has nothing quarantined.
    """
    try:
        async with ctx.db.begin_nested():
            row = (
                await ctx.db.execute(
                    text(
                        "SELECT action FROM dataset_quarantines WHERE course_id = :c "
                        "ORDER BY seq DESC LIMIT 1"
                    ),
                    {"c": course_id},
                )
            ).first()
    except Exception:  # noqa: BLE001 - table not present yet
        return
    if row is not None and row[0] == "quarantined":
        raise ConflictError(
            "This course came from a dataset that was revoked and is quarantined. "
            "Only a platform administrator can release it.",
            code="COURSE_QUARANTINED",
        )


@router.get(
    "/courses",
    response_model=Envelope[list[CourseOut]],
    summary="List courses",
)
async def list_courses(
    request: Request,
    ctx: AuthContext = Depends(require_permission(P.COURSE_VIEW)),
) -> dict[str, Any]:
    stmt = _build_course_stmt()
    stmt, lp = await _apply_filters_and_scope(ctx, request, stmt)

    rows, meta = await paginate(ctx.db, stmt, lp)
    items = [_row_to_course(r) for r in rows]
    await _enrich_instructors(ctx, items)
    await _enrich_assignments(ctx, items)
    return ok(items, meta)


@router.post(
    "/courses",
    response_model=Envelope[CourseOut],
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(write_rate_limit)],
    summary="Create a course",
)
async def create_course(
    request: Request,
    response: Response,
    body: CourseCreate,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CREATE)),
) -> dict[str, Any]:
    guard = await idem.begin(ctx, request, response, body)
    if guard.replay is not None:
        return guard.replay

    course = await course_service.create_course(ctx, body)

    out = CourseOut(
        id=course.id,
        title=course.title,
        code=course.code,
        summary=course.summary,
        description=course.description,
        category_id=course.category_id,
        department_id=course.department_id,
        campus_id=course.campus_id,
        learning_objectives=list(course.learning_objectives or []),
        duration=course.duration,
        thumbnail_url=course.thumbnail_url,
        status=course.status,
        version=course.version,
        created_at=course.created_at,
        updated_at=course.updated_at,
    )
    payload = ok(out)
    await guard.save(ctx, status.HTTP_201_CREATED, payload)
    await ctx.db.commit()
    return payload


@router.get(
    "/courses/export",
    summary="Export courses as CSV",
)
async def export_courses(
    request: Request,
    ctx: AuthContext = Depends(require_permission(P.EXPORT_DATA)),
) -> Response:
    await ctx.authz.require(P.COURSE_VIEW)
    stmt = _build_course_stmt()
    stmt, lp = await _apply_filters_and_scope(ctx, request, stmt)

    async def _finalize(c_ctx: AuthContext, items: list[Any]) -> None:
        await _enrich_instructors(c_ctx, items)
        await _enrich_assignments(c_ctx, items)

    return await export_csv(
        ctx,
        stmt,
        schema=CourseOut,
        to_out=_row_to_course,
        audit_action="lms.course.exported",
        entity="course",
        filename="courses.csv",
        params=lp,
        render={
            "learningObjectives": lambda v: "; ".join(v) if isinstance(v, list) else str(v),
            "assignedSections": lambda v: "; ".join(v) if isinstance(v, list) else str(v),
            "assignedBatches": lambda v: "; ".join(v) if isinstance(v, list) else str(v),
        },
        finalize=_finalize,
    )


@router.get(
    "/courses/{course_id}",
    response_model=Envelope[CourseOut],
    summary="Get course details",
)
async def get_course(
    course_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.COURSE_VIEW)),
) -> dict[str, Any]:
    stmt = _build_course_stmt().where(Course.id == course_id)
    row = (await ctx.db.execute(stmt)).first()
    if row is None:
        raise NotFoundError("Course not found")
    await ctx.authz.authorize(P.COURSE_VIEW, ResourceRef("course", course_id))

    out = _row_to_course(row)
    await _enrich_instructors(ctx, [out])
    await _enrich_assignments(ctx, [out])
    return ok(out)


@router.patch(
    "/courses/{course_id}",
    response_model=Envelope[CourseOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Update course details",
)
async def update_course(
    course_id: uuid.UUID,
    body: CourseUpdate,
    ctx: AuthContext = Depends(require_permission(P.COURSE_UPDATE)),
) -> dict[str, Any]:
    course = await ctx.db.get(Course, course_id, with_for_update=True)
    if course is None:
        raise NotFoundError("Course not found")
    await ctx.authz.authorize(P.COURSE_UPDATE, ResourceRef("course", course_id))
    await ensure_not_importing(ctx, course_id)

    if course.version != body.version:
        raise ConflictError(
            "The course was modified by another user. Please reload and retry.",
            code="STALE_VERSION",
        )

    # Classification and placement (category, department, campus) decide who else can see and
    # manage the course, so ordinary `course.update` (Faculty) cannot change them: that needs
    # `course.create` on this course (Institution/Academic Admin, Department Head), and the new
    # department/campus must lie inside the caller's own scope. Unchanged values are accepted
    # (the edit form always sends all three).
    placement_changed = (
        ("category_id" in body.model_fields_set and body.category_id != course.category_id)
        or ("department_id" in body.model_fields_set and body.department_id != course.department_id)
        or ("campus_id" in body.model_fields_set and body.campus_id != course.campus_id)
    )
    if placement_changed:
        await ctx.authz.authorize(P.COURSE_CREATE, ResourceRef("course", course_id))
        await _check_placement_scope(
            ctx,
            body.department_id
            if "department_id" in body.model_fields_set
            else course.department_id,
            body.campus_id if "campus_id" in body.model_fields_set else course.campus_id,
        )

    before = {
        "title": course.title,
        "code": course.code,
        "status": course.status,
        "categoryId": str(course.category_id) if course.category_id else None,
        "departmentId": str(course.department_id) if course.department_id else None,
        "campusId": str(course.campus_id) if course.campus_id else None,
    }

    if body.title is not None:
        course.title = body.title.strip()
    if body.code is not None:
        course.code = body.code.strip().upper()
    if body.summary is not None:
        course.summary = body.summary
    if body.description is not None:
        course.description = body.description
    if "category_id" in body.model_fields_set:
        if body.category_id is not None:
            cat = await ctx.db.get(CourseCategory, body.category_id)
            if cat is None:
                raise ValidationFailedError("Category not found")
        course.category_id = body.category_id
    if "department_id" in body.model_fields_set:
        if body.department_id is not None:
            dept = await ctx.db.get(Department, body.department_id)
            if dept is None:
                raise ValidationFailedError("Department not found")
        course.department_id = body.department_id
    if "campus_id" in body.model_fields_set:
        if body.campus_id is not None:
            camp = await ctx.db.get(Campus, body.campus_id)
            if camp is None:
                raise ValidationFailedError("Campus not found")
        course.campus_id = body.campus_id
    if body.learning_objectives is not None:
        course.learning_objectives = body.learning_objectives
    if body.duration is not None:
        course.duration = body.duration
    if body.thumbnail_url is not None:
        course.thumbnail_url = body.thumbnail_url

    course.version += 1
    course.updated_by = ctx.user_id

    try:
        await ctx.db.flush()
    except IntegrityError as exc:
        raise integrity_to_conflict(
            exc,
            {"uq_courses_tenant_code": f"A course with code {course.code!r} already exists"},
        ) from exc

    after = {
        "title": course.title,
        "code": course.code,
        "status": course.status,
        "categoryId": str(course.category_id) if course.category_id else None,
        "departmentId": str(course.department_id) if course.department_id else None,
        "campusId": str(course.campus_id) if course.campus_id else None,
    }
    await audit(
        ctx, "lms.course.updated", "course", course.id, before_state=before, after_state=after
    )
    await ctx.db.commit()

    stmt = _build_course_stmt().where(Course.id == course.id)
    row = (await ctx.db.execute(stmt)).first()
    out = _row_to_course(row)
    await _enrich_instructors(ctx, [out])
    await _enrich_assignments(ctx, [out])
    return ok(out)


@router.post(
    "/courses/{course_id}/duplicate",
    response_model=Envelope[CourseOut],
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(write_rate_limit)],
    summary="Duplicate course metadata as a new draft",
)
async def duplicate_course(
    course_id: uuid.UUID,
    body: CourseDuplicateIn,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CREATE)),
) -> dict[str, Any]:
    course = await ctx.db.get(Course, course_id)
    if course is None:
        raise NotFoundError("Course not found")
    await ctx.authz.authorize(P.COURSE_VIEW, ResourceRef("course", course_id))
    await ensure_not_importing(ctx, course_id)
    await limits.ensure_capacity(ctx.db, ctx.tenant_id, ctx.user_type, "max_courses")

    new_title = body.new_title or f"{course.title} (Copy)"
    new_code = (body.new_code or f"{course.code}-COPY").strip().upper()

    # Ensure unique code if copy-collision occurs
    attempt = 1
    final_code = new_code
    while True:
        exists = await ctx.db.scalar(select(Course.id).where(Course.code == final_code))
        if not exists:
            break
        attempt += 1
        final_code = f"{new_code}-{attempt}"

    new_course = Course(
        tenant_id=ctx.tenant_id,
        title=new_title,
        code=final_code,
        summary=course.summary,
        description=course.description,
        category_id=course.category_id,
        department_id=course.department_id,
        campus_id=course.campus_id,
        learning_objectives=list(course.learning_objectives or []),
        duration=course.duration,
        thumbnail_url=course.thumbnail_url,
        status="draft",
        created_by=ctx.user_id,
        updated_by=ctx.user_id,
        version=1,
    )
    ctx.db.add(new_course)
    await ctx.db.flush()

    await audit(
        ctx,
        "lms.course.duplicated",
        "course",
        new_course.id,
        {"original_course_id": str(course_id), "new_code": new_course.code},
    )
    await ctx.db.commit()

    stmt = _build_course_stmt().where(Course.id == new_course.id)
    row = (await ctx.db.execute(stmt)).first()
    out = _row_to_course(row)
    return ok(out)


@router.post(
    "/courses/{course_id}/archive",
    response_model=Envelope[CourseOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Archive a course",
)
async def archive_course(
    course_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.COURSE_ARCHIVE)),
) -> dict[str, Any]:
    course = await ctx.db.get(Course, course_id, with_for_update=True)
    if course is None:
        raise NotFoundError("Course not found")
    await ctx.authz.authorize(P.COURSE_ARCHIVE, ResourceRef("course", course_id))
    await ensure_not_importing(ctx, course_id)

    if course.status == "archived":
        # Already archived, return current state
        stmt = _build_course_stmt().where(Course.id == course_id)
        out = _row_to_course((await ctx.db.execute(stmt)).first())
        await _enrich_instructors(ctx, [out])
        return ok(out)

    old_status = course.status
    course.status = "archived"
    course.version += 1
    course.updated_by = ctx.user_id

    await audit(ctx, "lms.course.archived", "course", course.id, {"from_status": old_status})
    await ctx.db.commit()

    stmt = _build_course_stmt().where(Course.id == course_id)
    out = _row_to_course((await ctx.db.execute(stmt)).first())
    await _enrich_instructors(ctx, [out])
    return ok(out)


@router.post(
    "/courses/{course_id}/restore",
    response_model=Envelope[CourseOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Restore an archived course",
)
async def restore_course(
    course_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.COURSE_ARCHIVE)),
) -> dict[str, Any]:
    course = await ctx.db.get(Course, course_id, with_for_update=True)
    if course is None:
        raise NotFoundError("Course not found")
    await ctx.authz.authorize(P.COURSE_ARCHIVE, ResourceRef("course", course_id))
    await ensure_not_importing(ctx, course_id)
    await _ensure_not_quarantined(ctx, course_id)

    if course.status != "archived":
        raise ConflictError("Course is not archived", code="NOT_ARCHIVED")

    # An archived course does not count against the plan; restoring it does.
    await limits.ensure_capacity(ctx.db, ctx.tenant_id, ctx.user_type, "max_courses")

    course.status = "draft"
    course.version += 1
    course.updated_by = ctx.user_id

    await audit(ctx, "lms.course.restored", "course", course.id, {"to_status": "draft"})
    await ctx.db.commit()

    stmt = _build_course_stmt().where(Course.id == course_id)
    out = _row_to_course((await ctx.db.execute(stmt)).first())
    await _enrich_instructors(ctx, [out])
    return ok(out)


async def _published_lesson_count(ctx: AuthContext, course_id: uuid.UUID) -> int:
    """Lessons with a published revision (their history is immutable; Sprint 1B)."""
    value = await ctx.db.scalar(
        select(func.count(CourseLesson.id)).where(
            CourseLesson.course_id == course_id, CourseLesson.published_revision_id.is_not(None)
        )
    )
    return int(value or 0)


@router.get(
    "/courses/{course_id}/dependents",
    response_model=Envelope[DependentsOut],
    summary="Check course dependents before delete or archive",
)
async def check_course_dependents(
    course_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.COURSE_VIEW)),
) -> dict[str, Any]:
    course = await ctx.db.get(Course, course_id)
    if course is None:
        raise NotFoundError("Course not found")
    await ctx.authz.authorize(P.COURSE_VIEW, ResourceRef("course", course_id))

    blockers = []
    warnings = []

    if course.status != "draft":
        blockers.append(
            "Course is not in draft status. Only draft courses may be deleted; published or active courses must be archived."
        )

    if await _published_lesson_count(ctx, course_id) > 0:
        blockers.append(
            "The course has published lesson content. Archive it instead of deleting it."
        )

    instructor_count = await ctx.db.scalar(
        select(func.count(CourseInstructor.id)).where(CourseInstructor.course_id == course_id)
    )
    if instructor_count and instructor_count > 0:
        warnings.append(f"{instructor_count} assigned instructor(s) will be unassigned.")

    return ok(
        DependentsOut(
            can_delete=len(blockers) == 0,
            blockers=blockers,
            warnings=warnings,
        )
    )


@router.delete(
    "/courses/{course_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(write_rate_limit)],
    summary="Delete a draft course",
)
async def delete_course(
    course_id: uuid.UUID,
    request: Request,
    ctx: AuthContext = Depends(require_permission(P.COURSE_DELETE)),
) -> Response:
    course = await ctx.db.get(Course, course_id, with_for_update=True)
    if course is None:
        raise NotFoundError("Course not found")
    await ctx.authz.authorize(P.COURSE_DELETE, ResourceRef("course", course_id))
    await ensure_not_importing(ctx, course_id)

    if course.status != "draft":
        raise ConflictError(
            "Only draft courses can be deleted. Please archive active or published courses.",
            code="NOT_DRAFT",
        )
    if await _published_lesson_count(ctx, course_id) > 0:
        raise ConflictError(
            "The course has published lesson content. Archive it instead of deleting it.",
            code="HAS_PUBLISHED_CONTENT",
        )

    # the file rows go with the course (foreign key); their bytes in object storage are removed
    # after the commit (best effort: a leftover object is unreachable, nothing references it)
    file_keys = list(
        (
            await ctx.db.execute(
                select(ContentFile.storage_key).where(
                    ContentFile.course_id == course_id, ContentFile.status == "ready"
                )
            )
        ).scalars()
    )
    part_keys = [
        part_key(ctx.tenant_id, fid, n)
        for fid, n in (
            await ctx.db.execute(
                select(ContentFilePart.file_id, ContentFilePart.part_number)
                .join(ContentFile, ContentFile.id == ContentFilePart.file_id)
                .where(ContentFile.course_id == course_id)
            )
        ).all()
    ]

    before = {"title": course.title, "code": course.code, "status": course.status}
    await course_service.delete_course_tree(ctx.db, course)
    await audit(ctx, "lms.course.deleted", "course", course_id, before_state=before)
    await ctx.db.commit()
    storage = storage_for(request)
    for key in [*file_keys, *part_keys]:
        try:
            await storage.delete(key)
        except Exception:  # noqa: BLE001, S110
            pass
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/courses/{course_id}/publish",
    response_model=Envelope[CourseOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Publish a course so assigned students can see its published lessons",
)
async def publish_course(
    course_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.COURSE_PUBLISH)),
) -> dict[str, Any]:
    course = await ctx.db.get(Course, course_id, with_for_update=True)
    if course is None:
        raise NotFoundError("Course not found")
    await ctx.authz.authorize(P.COURSE_PUBLISH, ResourceRef("course", course_id))
    await ensure_not_importing(ctx, course_id)
    await _ensure_not_quarantined(ctx, course_id)
    if course.status == "archived":
        raise ConflictError(
            "Restore the archived course before publishing it", code="COURSE_ARCHIVED"
        )
    if course.status != "published":
        if await _published_lesson_count(ctx, course_id) == 0:
            raise ConflictError(
                "Publish at least one lesson before publishing the course",
                code="NOTHING_TO_PUBLISH",
            )
        course.status = "published"
        course.version += 1
        course.updated_by = ctx.user_id
        await audit(ctx, "lms.course.published", "course", course.id, {"from_status": "draft"})
        await ctx.db.commit()
    out = _row_to_course(
        (await ctx.db.execute(_build_course_stmt().where(Course.id == course_id))).first()
    )
    await _enrich_instructors(ctx, [out])
    return ok(out)


@router.post(
    "/courses/{course_id}/unpublish",
    response_model=Envelope[CourseOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Unpublish a course: students stop seeing it at once (content and history are kept)",
)
async def unpublish_course(
    course_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.COURSE_PUBLISH)),
) -> dict[str, Any]:
    course = await ctx.db.get(Course, course_id, with_for_update=True)
    if course is None:
        raise NotFoundError("Course not found")
    await ctx.authz.authorize(P.COURSE_PUBLISH, ResourceRef("course", course_id))
    await ensure_not_importing(ctx, course_id)
    if course.status == "published":
        course.status = "draft"
        course.version += 1
        course.updated_by = ctx.user_id
        await audit(ctx, "lms.course.unpublished", "course", course.id, {"to_status": "draft"})
        await ctx.db.commit()
    elif course.status == "archived":
        raise ConflictError("The course is archived", code="COURSE_ARCHIVED")
    out = _row_to_course(
        (await ctx.db.execute(_build_course_stmt().where(Course.id == course_id))).first()
    )
    await _enrich_instructors(ctx, [out])
    return ok(out)
