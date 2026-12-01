"""Least-privilege DELETE grants for the institution "permanent delete" feature.

Revision ID: 0011a
Revises: 0011

``DELETE /{plural}/{id}`` (``modules/institution/crud.py``) exists for exactly nine spec-driven
resources, but the runtime role only ever had SELECT/INSERT/UPDATE on their tables, so every
hard delete failed with ``permission denied`` instead of the intended "still in use" refusal.

This grants DELETE on those nine tables and on ``program_campuses`` (a program removes its own
availability rows first, ``academics.delete_program_availability``) and on nothing else.
Rows still referenced by other records stay protected by the foreign keys, and forced row-level
security (``tenant_isolation``) applies to DELETE exactly as to every other command. Students,
users, credentials, people, audit and every other table keep their existing privileges.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0011a"
down_revision: str | None = "0011"
branch_labels: None = None
depends_on: None = None

# the nine Specs in modules/institution/router.py + the one table a program deletes explicitly
TABLES = (
    "campuses",
    "departments",
    "qualifications",
    "programs",
    "academic_years",
    "semesters",
    "batches",
    "sections",
    "calendar_events",
    "program_campuses",
)


def upgrade() -> None:
    for table in TABLES:
        op.execute(sa.text(f"GRANT DELETE ON {table} TO lms_app"))


def downgrade() -> None:
    for table in TABLES:
        op.execute(sa.text(f"REVOKE DELETE ON {table} FROM lms_app"))
