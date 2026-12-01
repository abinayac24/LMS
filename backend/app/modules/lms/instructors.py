"""Course instructors management endpoints and scoped role sync."""

import uuid
from typing import Any

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import select

from app.authz.context import AuthContext
from app.authz.dependencies import require_permission
from app.authz.permissions import P
from app.authz.system_roles import SYSTEM_ROLE_INDEX
from app.authz.types import ResourceRef
from app.core.errors import BusinessRuleError, ConflictError, NotFoundError
from app.core.responses import Envelope, ok
from app.modules.crud.ratelimit import write_rate_limit
from app.modules.crud.toolkit import audit
from app.modules.identity.models import TenantMembership, User
from app.modules.institution.models import Department
from app.modules.lms.models import Course, CourseInstructor
from app.modules.lms.schemas import InstructorAssignIn, InstructorOut
from app.modules.people.access import grant_role, revoke_role_scope
from app.modules.people.models import FacultyProfile

router = APIRouter(tags=["lms-instructors"])

INSTRUCTOR_ROLE = "course_instructor"
LEGACY_INSTRUCTOR_ROLE = "faculty"  # what Sprint 1A granted; see alembic/proposed/


async def _require_assignable_instructor(ctx: AuthContext, user_id: uuid.UUID) -> None:
    """Only an ACTIVE STAFF member can be an instructor, and nobody can hand out permissions
    they do not hold themselves (the same rules as POST /role-assignments)."""
    row = (
        await ctx.db.execute(
            select(TenantMembership.user_type, TenantMembership.status, User.status)
            .join(User, User.id == TenantMembership.user_id)
            .where(TenantMembership.user_id == user_id)
        )
    ).one_or_none()
    if row is None:
        raise NotFoundError("User not found")
    user_type, membership_status, user_status = row
    if user_type != "staff":
        raise BusinessRuleError(
            "Only staff accounts can be course instructors (students cannot).",
            code="INSTRUCTOR_NOT_STAFF",
        )
    if membership_status != "active" or user_status != "active":
        raise BusinessRuleError(
            "This account is not active (invited or suspended accounts cannot be assigned).",
            code="INSTRUCTOR_NOT_ACTIVE",
        )
    missing = sorted(
        set(SYSTEM_ROLE_INDEX[INSTRUCTOR_ROLE].permissions) - await ctx.authz.permissions()
    )
    if missing:
        raise BusinessRuleError(
            "You cannot grant permissions you do not hold: " + ", ".join(missing),
            code="PRIVILEGE_ESCALATION",
        )


async def _fetch_instructors(ctx: AuthContext, course_id: uuid.UUID) -> list[InstructorOut]:
    stmt = (
        select(
            CourseInstructor,
            User.full_name,
            User.email,
            Department.name.label("department_name"),
        )
        .join(User, User.id == CourseInstructor.user_id)
        .outerjoin(FacultyProfile, FacultyProfile.id == CourseInstructor.user_id)
        .outerjoin(Department, Department.id == FacultyProfile.department_id)
        .where(CourseInstructor.course_id == course_id)
        .order_by(CourseInstructor.is_primary.desc(), CourseInstructor.assigned_at.asc())
    )
    rows = (await ctx.db.execute(stmt)).all()
    return [
        InstructorOut(
            id=ci.id,
            course_id=ci.course_id,
            user_id=ci.user_id,
            full_name=full_name,
            email=email,
            department_name=dept_name,
            is_primary=ci.is_primary,
            assigned_at=ci.assigned_at,
        )
        for ci, full_name, email, dept_name in rows
    ]


@router.get(
    "/courses/{course_id}/instructors",
    response_model=Envelope[list[InstructorOut]],
    summary="List instructors assigned to a course",
)
async def list_course_instructors(
    course_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.COURSE_VIEW)),
) -> dict[str, Any]:
    course = await ctx.db.get(Course, course_id)
    if course is None:
        raise NotFoundError("Course not found")
    await ctx.authz.authorize(P.COURSE_VIEW, ResourceRef("course", course_id))

    items = await _fetch_instructors(ctx, course_id)
    return ok(items)


@router.post(
    "/courses/{course_id}/instructors",
    response_model=Envelope[list[InstructorOut]],
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(write_rate_limit)],
    summary="Assign an instructor to a course",
)
async def assign_course_instructor(
    course_id: uuid.UUID,
    body: InstructorAssignIn,
    ctx: AuthContext = Depends(require_permission(P.COURSE_INSTRUCTOR_MANAGE)),
) -> dict[str, Any]:
    course = await ctx.db.get(Course, course_id)
    if course is None:
        raise NotFoundError("Course not found")
    await ctx.authz.authorize(P.COURSE_INSTRUCTOR_MANAGE, ResourceRef("course", course_id))

    await _require_assignable_instructor(ctx, body.user_id)

    existing = await ctx.db.scalar(
        select(CourseInstructor).where(
            CourseInstructor.course_id == course_id,
            CourseInstructor.user_id == body.user_id,
        )
    )
    if existing is not None:
        raise ConflictError(
            "User is already assigned as an instructor to this course", code="DUPLICATE"
        )

    # If assigning as primary, demote any other primary
    if body.is_primary:
        primaries = (
            (
                await ctx.db.execute(
                    select(CourseInstructor).where(
                        CourseInstructor.course_id == course_id,
                        CourseInstructor.is_primary == True,  # noqa: E712
                    )
                )
            )
            .scalars()
            .all()
        )
        for p in primaries:
            p.is_primary = False

    instructor_rec = CourseInstructor(
        tenant_id=ctx.tenant_id,
        course_id=course_id,
        user_id=body.user_id,
        is_primary=body.is_primary,
        created_by=ctx.user_id,
    )
    ctx.db.add(instructor_rec)

    # Scoped role grant: the Course Instructor role (view / update / content authoring only) on
    # this specific course. Not Faculty: that role carries assessment and student permissions.
    await grant_role(
        ctx,
        user_id=body.user_id,
        role_key=INSTRUCTOR_ROLE,
        scope_type="course",
        scope_id=course_id,
    )

    await audit(
        ctx,
        "lms.course.instructor_assigned",
        "course",
        course_id,
        {
            "instructor_user_id": str(body.user_id),
            "is_primary": body.is_primary,
        },
    )
    await ctx.db.commit()

    items = await _fetch_instructors(ctx, course_id)
    return ok(items)


@router.delete(
    "/courses/{course_id}/instructors/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(write_rate_limit)],
    summary="Remove an instructor from a course",
)
async def remove_course_instructor(
    course_id: uuid.UUID,
    user_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.COURSE_INSTRUCTOR_MANAGE)),
) -> Response:
    course = await ctx.db.get(Course, course_id)
    if course is None:
        raise NotFoundError("Course not found")
    await ctx.authz.authorize(P.COURSE_INSTRUCTOR_MANAGE, ResourceRef("course", course_id))

    record = await ctx.db.scalar(
        select(CourseInstructor).where(
            CourseInstructor.course_id == course_id,
            CourseInstructor.user_id == user_id,
        )
    )
    if record is None:
        raise NotFoundError("Instructor assignment not found on this course")

    await ctx.db.delete(record)

    # Revoke the course-scoped grant. Assignments made before the Course Instructor role existed
    # hold the Faculty role on the course; they are revoked the same way until they are migrated.
    for role_key in (INSTRUCTOR_ROLE, LEGACY_INSTRUCTOR_ROLE):
        await revoke_role_scope(
            ctx, user_id=user_id, role_key=role_key, scope_type="course", scope_id=course_id
        )

    await audit(
        ctx,
        "lms.course.instructor_removed",
        "course",
        course_id,
        {"instructor_user_id": str(user_id)},
    )
    await ctx.db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
