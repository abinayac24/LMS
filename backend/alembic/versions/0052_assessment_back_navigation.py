"""Assessments: configurable back-navigation for timed sections and questions.

* ``assessment_sections.allow_back_questions``: in a section with per-question times, may the student
  return to earlier questions while those questions still have time? (default false = forward only)
* ``assessments.allow_back_sections``: may the student return to earlier sections while those sections
  still have time? (default false = a finished section is locked for good)

Both are frozen into each attempt's paper when it starts, so editing them never changes a running
attempt. Columns on tables ``lms_app`` already uses, so no new RLS or grants are needed.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0052"
down_revision: str | None = "0051"
branch_labels: None = None
depends_on: None = None


def _x(sql: str) -> None:
    op.execute(sa.text(sql))


def upgrade() -> None:
    _x(
        "ALTER TABLE assessment_sections "
        "ADD COLUMN allow_back_questions boolean NOT NULL DEFAULT false"
    )
    _x("ALTER TABLE assessments ADD COLUMN allow_back_sections boolean NOT NULL DEFAULT false")


def downgrade() -> None:
    _x("ALTER TABLE assessments DROP COLUMN allow_back_sections")
    _x("ALTER TABLE assessment_sections DROP COLUMN allow_back_questions")
