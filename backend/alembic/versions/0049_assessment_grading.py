"""Assessments Phase 5: manual grading with an append-only regrade history.

* ``attempt_grades.graded_by`` / ``version``: who last graded an answer and how many times it was set.
* ``attempt_grade_history``: one row per human grading action (insert/select only for the runtime role),
  so a regrade never loses the earlier mark.
* ``assessment_attempts.graded_at``: when the last pending answer of the attempt was graded.

No answer key is stored here. Forced RLS, composite tenant FKs, explicit grants.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0049"
down_revision: str | None = "0048"
branch_labels: None = None
depends_on: None = None


def _x(sql: str) -> None:
    op.execute(sa.text(sql))


def upgrade() -> None:
    _x("ALTER TABLE attempt_grades ADD COLUMN graded_by uuid")
    _x("ALTER TABLE attempt_grades ADD COLUMN version integer NOT NULL DEFAULT 1")
    _x("ALTER TABLE assessment_attempts ADD COLUMN graded_at timestamptz")
    _x(
        """
        CREATE TABLE attempt_grade_history (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          attempt_id uuid NOT NULL,
          question_version_id uuid NOT NULL,
          old_marks numeric(8,2),
          new_marks numeric(8,2) NOT NULL,
          feedback text,
          graded_by uuid,
          created_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT fk_grade_history_attempt FOREIGN KEY (tenant_id, attempt_id)
            REFERENCES assessment_attempts (tenant_id, id) ON DELETE CASCADE
        )
        """
    )
    _x(
        "CREATE INDEX ix_grade_history_attempt ON attempt_grade_history "
        "(tenant_id, attempt_id, created_at)"
    )
    _x("ALTER TABLE attempt_grade_history ENABLE ROW LEVEL SECURITY")
    _x("ALTER TABLE attempt_grade_history FORCE ROW LEVEL SECURITY")
    _x(
        "CREATE POLICY tenant_isolation ON attempt_grade_history "
        "USING (tenant_id = app_tenant_id()) WITH CHECK (tenant_id = app_tenant_id())"
    )
    _x("REVOKE ALL ON attempt_grade_history FROM lms_app")
    _x("GRANT SELECT, INSERT ON attempt_grade_history TO lms_app")


def downgrade() -> None:
    _x("DROP TABLE IF EXISTS attempt_grade_history")
    _x("ALTER TABLE assessment_attempts DROP COLUMN IF EXISTS graded_at")
    _x("ALTER TABLE attempt_grades DROP COLUMN IF EXISTS version")
    _x("ALTER TABLE attempt_grades DROP COLUMN IF EXISTS graded_by")
