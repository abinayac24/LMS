"""LMS scope resolver and ABAC filtering for courses."""

import uuid
from typing import Any

from sqlalchemy import Select, false, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.authz.registry import registry
from app.authz.types import ScopeFilter
from app.modules.lms.models import Course


async def resolve_course_ancestry(
    session: AsyncSession, course_id: uuid.UUID
) -> dict[str, uuid.UUID] | None:
    """Resolve a course's hierarchy node (course, department, campus) for item-level authorization."""
    course = await session.get(Course, course_id)
    if course is None:
        return None
    chain: dict[str, uuid.UUID] = {"course": course.id}
    if course.department_id is not None:
        chain["department"] = course.department_id
    if course.campus_id is not None:
        chain["campus"] = course.campus_id
    return chain


def apply_course_scope(stmt: Select[Any], flt: ScopeFilter) -> Select[Any]:
    """Filter courses in SQL according to the caller's ABAC scope grants."""
    if flt.unrestricted:
        return stmt
    if flt.is_empty:
        return stmt.where(false())

    conditions = []
    if "department" in flt.ids_by_type and flt.ids_by_type["department"]:
        conditions.append(Course.department_id.in_(list(flt.ids_by_type["department"])))
    if "campus" in flt.ids_by_type and flt.ids_by_type["campus"]:
        conditions.append(Course.campus_id.in_(list(flt.ids_by_type["campus"])))
    if "course" in flt.ids_by_type and flt.ids_by_type["course"]:
        conditions.append(Course.id.in_(list(flt.ids_by_type["course"])))

    if not conditions:
        return stmt.where(false())
    return stmt.where(or_(*conditions))


_registered = False


def register_lms_authz() -> None:
    """Register course scope resolver with the centralized authorization engine."""
    global _registered  # noqa: PLW0603
    if _registered:
        return
    registry.register_scope_resolver("course", resolve_course_ancestry)
    _registered = True
