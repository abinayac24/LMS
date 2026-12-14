"""Course creation service (extracted from ``POST /courses``)."""

import uuid

from sqlalchemy import delete
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.authz.context import AuthContext
from app.authz.permissions import P
from app.core.errors import ForbiddenError, ValidationFailedError
from app.entitlements import limits
from app.modules.crud.toolkit import audit, integrity_to_conflict
from app.modules.institution.models import Campus, Department
from app.modules.lms.models import Course, CourseCategory, CourseModule
from app.modules.lms.schemas import CourseCreate


async def delete_course_tree(db: AsyncSession, course: Course) -> None:
    """Delete a DRAFT course and everything under it. Flushes; the caller commits.

    ``DELETE FROM courses`` cascades down two routes: the lesson tree (modules -> lessons ->
    revisions -> resources) and ``content_files``. Resources reference ``content_files`` by a
    foreign key that is checked when the ``content_files`` cascade runs, and PostgreSQL orders the
    two cascades by trigger name, so file rows could be removed while a resource still pointed at
    them (an imported course, whose lessons always reference files, could not be deleted). The
    lesson tree therefore goes first, in its own statement; the course delete that follows finds
    no resource left and removes the file rows, the assignments and the rest.

    Callers have already refused courses that are not drafts or have published content (the
    revision guard triggers refuse deleting a published revision on its own). Both statements run
    under the caller's tenant-bound session, so RLS limits them to this institution.
    """
    await db.execute(delete(CourseModule).where(CourseModule.course_id == course.id))
    await db.delete(course)
    await db.flush()


async def check_placement_scope(
    ctx: AuthContext, department_id: uuid.UUID | None, campus_id: uuid.UUID | None
) -> None:
    """Where a course may live is limited by the caller's ``course.create`` scope: a Department
    Head can place a course only in their own department(s). Used on create and on re-placement."""
    create_scope = await ctx.authz.scope_filter(P.COURSE_CREATE)
    if create_scope.unrestricted:
        return
    if department_id is None and "department" in create_scope.ids_by_type:
        raise ForbiddenError("Department must be specified under your assigned scope")
    if department_id is not None and "department" in create_scope.ids_by_type:
        if department_id not in create_scope.ids_by_type["department"]:
            raise ForbiddenError("You cannot create a course outside your assigned department")
    if campus_id is not None and "campus" in create_scope.ids_by_type:
        if campus_id not in create_scope.ids_by_type["campus"]:
            raise ForbiddenError("You cannot create a course outside your assigned campus")


async def create_course(ctx: AuthContext, body: CourseCreate) -> Course:
    """Create a draft course. Flushes and audits; the caller commits."""
    await limits.ensure_capacity(ctx.db, ctx.tenant_id, ctx.user_type, "max_courses")
    # Validate ABAC scope on creation (e.g. Department Head cannot create outside their department)
    await check_placement_scope(ctx, body.department_id, body.campus_id)

    # Validate foreign keys
    if body.category_id is not None:
        cat = await ctx.db.get(CourseCategory, body.category_id)
        if cat is None:
            raise ValidationFailedError(
                "Category not found",
                details=[{"field": "categoryId", "message": "Invalid category reference"}],
            )
    if body.department_id is not None:
        dept = await ctx.db.get(Department, body.department_id)
        if dept is None:
            raise ValidationFailedError(
                "Department not found",
                details=[{"field": "departmentId", "message": "Invalid department reference"}],
            )
    if body.campus_id is not None:
        camp = await ctx.db.get(Campus, body.campus_id)
        if camp is None:
            raise ValidationFailedError(
                "Campus not found",
                details=[{"field": "campusId", "message": "Invalid campus reference"}],
            )

    course = Course(
        tenant_id=ctx.tenant_id,
        title=body.title.strip(),
        code=body.code.strip().upper(),
        summary=body.summary,
        description=body.description,
        category_id=body.category_id,
        department_id=body.department_id,
        campus_id=body.campus_id,
        learning_objectives=body.learning_objectives,
        duration=body.duration,
        thumbnail_url=body.thumbnail_url,
        status="draft",  # New courses start in draft status
        created_by=ctx.user_id,
        updated_by=ctx.user_id,
        version=1,
    )
    ctx.db.add(course)
    try:
        await ctx.db.flush()
    except IntegrityError as exc:
        raise integrity_to_conflict(
            exc,
            {"uq_courses_tenant_code": f"A course with code {body.code!r} already exists"},
        ) from exc

    await audit(
        ctx,
        "lms.course.created",
        "course",
        course.id,
        {"title": course.title, "code": course.code, "status": course.status},
    )
    return course
