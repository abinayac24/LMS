# ruff: noqa: S608  (migration SQL is built from frozen constants only, no user input)
"""Remove system-seeded defaults from EVERY existing institution (repeatable, data-safe).

Provenance. Only two kinds of institution-level records ever carried reliable seed metadata:

* ``qualifications.is_default = true``: the 19 qualifications inserted by migration 0004b (and later
  by ``ensure_default_qualifications``) for every tenant;
* ``roles.is_system = true``: the role templates cloned into every tenant (``authz/system_roles.py``).

Nothing else (campuses, departments, programs, years, semesters, batches, sections, calendar
events, people) has seed provenance: demo and customer records are indistinguishable there, so they
are NEVER removed by a migration (deleting by name would risk customer data).

What this migration does, for all tenants at once:

1. Deletes seeded qualifications that no program uses. Seeded ones that a program already uses are
   kept (the program depends on them) but stop being "default": they become ordinary qualifications
   of that institution. ``is_default`` is then false everywhere.
2. Deletes predefined system roles that nobody holds, except the three core technical roles
   (Institution Admin, Staff baseline, Student). Roles that are held keep their assignments: removing
   a user's access is not something a clean-up may do. Custom roles are never touched.

Safety. Row-level security stays FORCED afterwards. The tables are un-forced only inside this
transaction (the same technique migrations 0004a-0004c used), so the NOT EXISTS checks see the real
data of every tenant; any error rolls the whole migration back. It is idempotent: a second run finds
nothing to remove. Nothing is truncated; tenants, users and migration history are untouched.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0009"
down_revision: str | None = "0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TABLES = ("qualifications", "programs", "roles", "role_permissions", "user_roles")
CORE_ROLES = "('institution_admin', 'staff', 'student')"


def _x(sql: str) -> None:
    op.execute(sa.text(sql))


def upgrade() -> None:
    for table in TABLES:
        _x(f"ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY")

    # --- roles: predefined, non-core, held by nobody
    unused_roles = (
        "SELECT r.tenant_id, r.id FROM roles r "
        f"WHERE r.is_system AND r.key NOT IN {CORE_ROLES} "
        "AND NOT EXISTS (SELECT 1 FROM user_roles ur "
        "                WHERE ur.tenant_id = r.tenant_id AND ur.role_id = r.id)"
    )
    _x(
        "DELETE FROM role_permissions rp USING roles r "
        "WHERE rp.tenant_id = r.tenant_id AND rp.role_id = r.id AND r.is_system "
        f"AND r.key NOT IN {CORE_ROLES} "
        "AND NOT EXISTS (SELECT 1 FROM user_roles ur "
        "                WHERE ur.tenant_id = r.tenant_id AND ur.role_id = r.id)"
    )
    _x(f"DELETE FROM roles WHERE (tenant_id, id) IN ({unused_roles})")

    # --- qualifications: seeded and unused are removed; used ones become ordinary records
    _x(
        "DELETE FROM qualifications q WHERE q.is_default "
        "AND NOT EXISTS (SELECT 1 FROM programs p "
        "                WHERE p.tenant_id = q.tenant_id AND p.qualification_id = q.id)"
    )
    _x("UPDATE qualifications SET is_default = false WHERE is_default")

    for table in TABLES:
        _x(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")


def downgrade() -> None:
    # Deleted seed data is not restored (it was never customer data). Nothing to undo.
    pass
