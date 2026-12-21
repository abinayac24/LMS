"""Assessments, Phase 2: assessment authoring (settings, structure, audience).

Revision ID: 0046
Revises: 0045

* ``assessments``: the paper's settings and lifecycle (draft -> published -> closed -> archived).
  ``course_id`` is NULL for a standalone (institution-wide) assessment.
* ``assessment_sections`` / ``assessment_items``: structure. An item is either a FIXED question
  (``question_id`` + a ``question_version_id`` that is pinned when the assessment is published) or a
  POOL ("pick N of the questions in a bank that match ..."), whose eligible versions are pinned at
  publish in ``pinned_version_ids``. Nothing here holds an answer key.
* ``assessment_audiences``: one batch OR one section (mirrors ``course_assignments``).

Every table: tenant_id, forced RLS, composite tenant FKs, explicit grants. Existing data is untouched.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0046"
down_revision: str | None = "0045"
branch_labels: None = None
depends_on: None = None

TYPES = (
    "'practice_quiz','graded_quiz','timed_test','examination','aptitude','reasoning',"
    "'grammar','module_assessment','final_assessment','competency'"
)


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
        f"""
        CREATE TABLE assessments (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          title text NOT NULL,
          instructions text,
          atype text NOT NULL,
          course_id uuid,
          status text NOT NULL DEFAULT 'draft',
          open_at timestamptz,
          close_at timestamptz,
          duration_minutes integer,
          max_attempts integer NOT NULL DEFAULT 1,
          pass_percent numeric(5,2),
          negative_marking numeric(4,3) NOT NULL DEFAULT 0,
          calculator text NOT NULL DEFAULT 'off',
          shuffle_questions boolean NOT NULL DEFAULT false,
          shuffle_options boolean NOT NULL DEFAULT false,
          review_policy text NOT NULL DEFAULT 'score_only',
          proctoring jsonb NOT NULL DEFAULT '{{}}'::jsonb,
          published_at timestamptz,
          closed_at timestamptz,
          version integer NOT NULL DEFAULT 1,
          created_by uuid,
          updated_by uuid,
          created_at timestamptz NOT NULL DEFAULT now(),
          updated_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_assessments_tenant_id_id UNIQUE (tenant_id, id),
          CONSTRAINT ck_assessments_title CHECK (length(btrim(title)) > 0),
          CONSTRAINT ck_assessments_atype CHECK (atype IN ({TYPES})),
          CONSTRAINT ck_assessments_status
            CHECK (status IN ('draft','published','closed','archived')),
          CONSTRAINT ck_assessments_calculator CHECK (calculator IN ('off','basic','scientific')),
          CONSTRAINT ck_assessments_review
            CHECK (review_policy IN ('score_only','after_deadline','immediately')),
          CONSTRAINT ck_assessments_attempts CHECK (max_attempts BETWEEN 1 AND 20),
          CONSTRAINT ck_assessments_duration
            CHECK (duration_minutes IS NULL OR duration_minutes BETWEEN 1 AND 1440),
          CONSTRAINT ck_assessments_pass
            CHECK (pass_percent IS NULL OR pass_percent BETWEEN 0 AND 100),
          CONSTRAINT ck_assessments_negative CHECK (negative_marking BETWEEN 0 AND 1),
          CONSTRAINT ck_assessments_window
            CHECK (open_at IS NULL OR close_at IS NULL OR close_at > open_at),
          CONSTRAINT fk_assessments_course FOREIGN KEY (tenant_id, course_id)
            REFERENCES courses (tenant_id, id)
        )
        """
    )
    _x("CREATE INDEX idx_assessments_status ON assessments (tenant_id, status, created_at DESC)")
    _x("CREATE INDEX idx_assessments_course ON assessments (tenant_id, course_id)")
    _x("CREATE TRIGGER trg_assessments_updated BEFORE UPDATE ON assessments "
       "FOR EACH ROW EXECUTE FUNCTION set_updated_at()")
    _rls("assessments", "SELECT, INSERT, UPDATE, DELETE")

    _x(
        """
        CREATE TABLE assessment_audiences (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          assessment_id uuid NOT NULL,
          batch_id uuid,
          section_id uuid,
          created_by uuid,
          created_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT ck_assessment_audiences_one_target CHECK (
            (batch_id IS NOT NULL AND section_id IS NULL)
            OR (batch_id IS NULL AND section_id IS NOT NULL)
          ),
          CONSTRAINT fk_assessment_audiences_assessment FOREIGN KEY (tenant_id, assessment_id)
            REFERENCES assessments (tenant_id, id) ON DELETE CASCADE,
          CONSTRAINT fk_assessment_audiences_batch FOREIGN KEY (tenant_id, batch_id)
            REFERENCES batches (tenant_id, id) ON DELETE CASCADE,
          CONSTRAINT fk_assessment_audiences_section FOREIGN KEY (tenant_id, section_id)
            REFERENCES sections (tenant_id, id) ON DELETE CASCADE
        )
        """
    )
    _x(
        "CREATE UNIQUE INDEX uq_assessment_audiences_batch ON assessment_audiences "
        "(tenant_id, assessment_id, batch_id) WHERE batch_id IS NOT NULL"
    )
    _x(
        "CREATE UNIQUE INDEX uq_assessment_audiences_section ON assessment_audiences "
        "(tenant_id, assessment_id, section_id) WHERE section_id IS NOT NULL"
    )
    _x("CREATE INDEX idx_assessment_audiences_batch ON assessment_audiences (tenant_id, batch_id)")
    _x("CREATE INDEX idx_assessment_audiences_section ON assessment_audiences (tenant_id, section_id)")
    _rls("assessment_audiences", "SELECT, INSERT, DELETE")

    _x(
        """
        CREATE TABLE assessment_sections (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          assessment_id uuid NOT NULL,
          position integer NOT NULL,
          title text NOT NULL,
          instructions text,
          CONSTRAINT uq_assessment_sections_tenant_id_id UNIQUE (tenant_id, id),
          CONSTRAINT ck_assessment_sections_title CHECK (length(btrim(title)) > 0),
          CONSTRAINT fk_assessment_sections_assessment FOREIGN KEY (tenant_id, assessment_id)
            REFERENCES assessments (tenant_id, id) ON DELETE CASCADE
        )
        """
    )
    _x("CREATE INDEX idx_assessment_sections_assessment ON assessment_sections (tenant_id, assessment_id, position)")
    _rls("assessment_sections", "SELECT, INSERT, DELETE")

    _x(
        """
        CREATE TABLE assessment_items (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          assessment_id uuid NOT NULL,
          section_id uuid NOT NULL,
          position integer NOT NULL,
          kind text NOT NULL,
          question_id uuid,
          question_version_id uuid,
          marks numeric(7,2),
          bank_id uuid,
          pick_count integer,
          pool_difficulty text,
          pool_tags text[] NOT NULL DEFAULT '{}',
          pool_qtype text,
          pinned_version_ids uuid[],
          CONSTRAINT ck_assessment_items_kind CHECK (
            (kind = 'fixed' AND question_id IS NOT NULL AND bank_id IS NULL AND pick_count IS NULL)
            OR (kind = 'pool' AND question_id IS NULL AND bank_id IS NOT NULL
                AND pick_count IS NOT NULL AND pick_count > 0 AND marks IS NOT NULL)
          ),
          CONSTRAINT ck_assessment_items_marks CHECK (marks IS NULL OR marks > 0),
          CONSTRAINT fk_assessment_items_assessment FOREIGN KEY (tenant_id, assessment_id)
            REFERENCES assessments (tenant_id, id) ON DELETE CASCADE,
          CONSTRAINT fk_assessment_items_section FOREIGN KEY (tenant_id, section_id)
            REFERENCES assessment_sections (tenant_id, id) ON DELETE CASCADE,
          CONSTRAINT fk_assessment_items_question FOREIGN KEY (tenant_id, question_id)
            REFERENCES questions (tenant_id, id),
          CONSTRAINT fk_assessment_items_version FOREIGN KEY (tenant_id, question_version_id)
            REFERENCES question_versions (tenant_id, id),
          CONSTRAINT fk_assessment_items_bank FOREIGN KEY (tenant_id, bank_id)
            REFERENCES question_banks (tenant_id, id)
        )
        """
    )
    _x("CREATE INDEX idx_assessment_items_assessment ON assessment_items (tenant_id, assessment_id, section_id, position)")
    _x("CREATE INDEX idx_assessment_items_question ON assessment_items (tenant_id, question_id) WHERE question_id IS NOT NULL")
    # The pinned version is the only column that changes after creation (set at publish).
    _rls("assessment_items", "SELECT, INSERT, UPDATE, DELETE")


def downgrade() -> None:
    for table in (
        "assessment_items",
        "assessment_sections",
        "assessment_audiences",
        "assessments",
    ):
        _x(f"DROP TABLE IF EXISTS {table}")
