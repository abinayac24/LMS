"""ABAC glue for the institution hierarchy.

* ``register_hierarchy_authz`` plugs scope resolvers into the existing authorization engine
  (item-level checks: "does this campus/department/.../student fall under a scope the caller
  was granted?").
* ``scope_clause`` turns the same grants into SQL for collection endpoints, so lists are
  filtered in the database and never over-fetch.

Both read the ``scope_ancestry`` view (``security_invoker``: RLS still applies).
"""

import uuid
from typing import Any, cast

from sqlalchemy import ColumnElement, false, or_, select, true
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import column, table

from app.authz.registry import registry
from app.authz.types import ScopeFilter

HIERARCHY_KINDS = ("campus", "department", "program", "batch", "section", "student", "faculty")
# scope_type of a grant -> column of scope_ancestry holding that ancestor
SCOPE_COLUMNS = {
    "campus": "campus_id",
    "department": "department_id",
    "program": "program_id",
    "batch": "batch_id",
    "section": "section_id",
}

ancestry = table(
    "scope_ancestry",
    column("tenant_id", UUID(as_uuid=True)),
    column("kind"),
    column("id", UUID(as_uuid=True)),
    column("campus_id", UUID(as_uuid=True)),
    column("department_id", UUID(as_uuid=True)),
    column("program_id", UUID(as_uuid=True)),
    column("batch_id", UUID(as_uuid=True)),
    column("section_id", UUID(as_uuid=True)),
)


def scope_clause(kind: str, id_column: Any, flt: ScopeFilter) -> ColumnElement[bool]:
    """SQL predicate: rows of ``kind`` that fall under any scope in ``flt``."""
    if flt.unrestricted:
        return true()
    conditions: list[ColumnElement[bool]] = []
    for scope_type, ids in flt.ids_by_type.items():
        col = SCOPE_COLUMNS.get(scope_type)
        if col is not None and ids:
            conditions.append(ancestry.c[col].in_(list(ids)))
    if not conditions:
        return false()
    return cast(
        ColumnElement[bool],
        id_column.in_(select(ancestry.c.id).where(ancestry.c.kind == kind, or_(*conditions))),
    )


def _resolver(kind: str):  # type: ignore[no-untyped-def]
    async def resolve(session: AsyncSession, resource_id: uuid.UUID) -> dict[str, uuid.UUID] | None:
        row = (
            await session.execute(
                select(
                    ancestry.c.campus_id,
                    ancestry.c.department_id,
                    ancestry.c.program_id,
                    ancestry.c.batch_id,
                    ancestry.c.section_id,
                ).where(ancestry.c.kind == kind, ancestry.c.id == resource_id)
            )
        ).first()
        if row is None:
            return None
        chain = {
            scope: value
            for scope, value in zip(SCOPE_COLUMNS, row, strict=True)
            if value is not None
        }
        # A node always belongs to itself, e.g. a campus grant covers that campus row.
        return chain

    return resolve


_registered = False


def register_hierarchy_authz() -> None:
    global _registered  # noqa: PLW0603 - registration must happen exactly once per process
    if _registered:
        return
    for kind in HIERARCHY_KINDS:
        registry.register_scope_resolver(kind, _resolver(kind))
    _registered = True
