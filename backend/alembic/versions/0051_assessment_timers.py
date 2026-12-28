"""Assessments: optional section and per-question time limits.

* ``assessment_sections.time_limit_minutes``: optional limit for a whole section.
* ``assessment_items.time_limit_seconds``: optional limit per question (for a pool item it applies
  to EACH picked question).
* ``assessment_attempts.timing``: explicit student advances (finish section / next question). Timeouts
  are never stored: they are derived from these timestamps and the frozen paper.

All NULL / empty = today's behaviour (only the overall duration applies). Columns on tables
``lms_app`` already uses, so no new RLS or grants are needed.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0051"
down_revision: str | None = "0050"
branch_labels: None = None
depends_on: None = None


def _x(sql: str) -> None:
    op.execute(sa.text(sql))


def upgrade() -> None:
    _x(
        "ALTER TABLE assessment_sections ADD COLUMN time_limit_minutes integer "
        "CONSTRAINT assessment_sections_time_limit_chk "
        "CHECK (time_limit_minutes IS NULL OR time_limit_minutes BETWEEN 1 AND 1440)"
    )
    _x(
        "ALTER TABLE assessment_items ADD COLUMN time_limit_seconds integer "
        "CONSTRAINT assessment_items_time_limit_chk "
        "CHECK (time_limit_seconds IS NULL OR time_limit_seconds BETWEEN 10 AND 86400)"
    )
    _x("ALTER TABLE assessment_attempts ADD COLUMN timing jsonb NOT NULL DEFAULT '{}'::jsonb")


def downgrade() -> None:
    _x("ALTER TABLE assessment_attempts DROP COLUMN timing")
    _x("ALTER TABLE assessment_items DROP COLUMN time_limit_seconds")
    _x("ALTER TABLE assessment_sections DROP COLUMN time_limit_minutes")
