"""Assessments, Phase 3: the student attempt engine.

Revision ID: 0047
Revises: 0046

* ``assessment_attempts``: one student's attempt. ``paper`` is the FROZEN paper (question versions,
  marks and option order) built at start; ``deadline_at`` is the SERVER deadline. A partial unique
  index allows one in-progress attempt per student per assessment.
* ``attempt_answers``: the latest saved answer per question (``seq`` makes autosave idempotent).
* ``attempt_grades``: marks per question with who graded it (``auto`` now; ``human``/``ai`` later).

No table here holds an answer key; keys stay in ``question_keys``. Forced RLS, composite tenant FKs,
explicit grants. Existing data is untouched.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0047"
down_revision: str | None = "0046"
branch_labels: None = None
depends_on: None = None


def _x(sql: str) -> None:
    op.execute(sa.text(sql))


def _rls(table: str, grants: str) -> None:
    _x(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
    _x(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
    _x(
        f"CREATE POLICY tenant_isolation ON {table} "
        "USING (tenant_id = app_tenant_id()) WITH CHECK (tenant_id = app_tenant_id())"
    )
    _x(f"REVOKE ALL ON {table} FROM lms_app")
    _x(f"GRANT {grants} ON {table} TO lms_app")


def upgrade() -> None:
    _x(
        """
        CREATE TABLE assessment_attempts (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          assessment_id uuid NOT NULL,
          student_id uuid NOT NULL,
          attempt_no integer NOT NULL,
          status text NOT NULL DEFAULT 'in_progress',
          paper jsonb NOT NULL,
          started_at timestamptz NOT NULL DEFAULT now(),
          deadline_at timestamptz NOT NULL,
          submitted_at timestamptz,
          submit_reason text,
          score numeric(9,2),
          total_marks numeric(9,2) NOT NULL DEFAULT 0,
          pending_manual integer NOT NULL DEFAULT 0,
          passed boolean,
          created_at timestamptz NOT NULL DEFAULT now(),
          updated_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_assessment_attempts_tenant_id_id UNIQUE (tenant_id, id),
          CONSTRAINT uq_assessment_attempts_no UNIQUE (tenant_id, assessment_id, student_id, attempt_no),
          CONSTRAINT ck_assessment_attempts_status CHECK (
            status IN ('in_progress','submitted','auto_submitted','terminated','graded')
          ),
          CONSTRAINT fk_assessment_attempts_assessment FOREIGN KEY (tenant_id, assessment_id)
            REFERENCES assessments (tenant_id, id),
          CONSTRAINT fk_assessment_attempts_student FOREIGN KEY (tenant_id, student_id)
            REFERENCES student_profiles (tenant_id, id)
        )
        """
    )
    _x(
        "CREATE UNIQUE INDEX uq_assessment_attempts_one_open ON assessment_attempts "
        "(tenant_id, assessment_id, student_id) WHERE status = 'in_progress'"
    )
    _x("CREATE INDEX idx_assessment_attempts_student ON assessment_attempts (tenant_id, student_id, started_at DESC)")
    _x("CREATE INDEX idx_assessment_attempts_open ON assessment_attempts (status, deadline_at) WHERE status = 'in_progress'")
    _x("CREATE TRIGGER trg_assessment_attempts_updated BEFORE UPDATE ON assessment_attempts "
       "FOR EACH ROW EXECUTE FUNCTION set_updated_at()")
    _rls("assessment_attempts", "SELECT, INSERT, UPDATE")

    _x(
        """
        CREATE TABLE attempt_answers (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          attempt_id uuid NOT NULL,
          question_version_id uuid NOT NULL,
          answer jsonb NOT NULL DEFAULT '{}'::jsonb,
          marked_for_review boolean NOT NULL DEFAULT false,
          seq bigint NOT NULL DEFAULT 0,
          saved_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_attempt_answers UNIQUE (tenant_id, attempt_id, question_version_id),
          CONSTRAINT fk_attempt_answers_attempt FOREIGN KEY (tenant_id, attempt_id)
            REFERENCES assessment_attempts (tenant_id, id) ON DELETE CASCADE,
          CONSTRAINT fk_attempt_answers_version FOREIGN KEY (tenant_id, question_version_id)
            REFERENCES question_versions (tenant_id, id)
        )
        """
    )
    _rls("attempt_answers", "SELECT, INSERT, UPDATE")

    _x(
        """
        CREATE TABLE attempt_grades (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          attempt_id uuid NOT NULL,
          question_version_id uuid NOT NULL,
          marks numeric(8,2) NOT NULL DEFAULT 0,
          max_marks numeric(8,2) NOT NULL,
          is_correct boolean,
          grader_kind text NOT NULL DEFAULT 'auto',
          status text NOT NULL DEFAULT 'final',
          feedback text,
          graded_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_attempt_grades UNIQUE (tenant_id, attempt_id, question_version_id),
          CONSTRAINT ck_attempt_grades_kind CHECK (grader_kind IN ('auto','human','ai')),
          CONSTRAINT ck_attempt_grades_status CHECK (status IN ('proposed','pending_manual','final')),
          CONSTRAINT fk_attempt_grades_attempt FOREIGN KEY (tenant_id, attempt_id)
            REFERENCES assessment_attempts (tenant_id, id) ON DELETE CASCADE,
          CONSTRAINT fk_attempt_grades_version FOREIGN KEY (tenant_id, question_version_id)
            REFERENCES question_versions (tenant_id, id)
        )
        """
    )
    _rls("attempt_grades", "SELECT, INSERT, UPDATE")


def downgrade() -> None:
    for table in ("attempt_grades", "attempt_answers", "assessment_attempts"):
        _x(f"DROP TABLE IF EXISTS {table}")
