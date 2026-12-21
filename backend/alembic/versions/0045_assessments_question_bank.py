"""Assessments, Phase 0/1: question banks, questions and their immutable versions.

Revision ID: 0045
Revises: 0040

NUMBERING NOTE: written against head 0040 (the student hard-delete migration). If another migration
is merged first, only ``down_revision`` below needs to change.

Design (see the assessment-module plan):

* ``question_banks``: a named, institution-level bank (optionally tied to a course). Not deleted by
  the app, only archived.
* ``questions``: the stable identity of a question (bank, status, pointer to the latest version).
* ``question_versions`` / ``question_options`` / ``question_keys``: the content. They are
  **insert-only for the app role** (no UPDATE/DELETE grant) and a trigger also refuses changes, so a
  version that an assessment later pins can never change under a student. Editing a question
  inserts a new version.
* The answer key, accepted answers and explanation live ONLY in ``question_keys``. Learner-facing
  code never selects from it (enforced by the key-leak test).

Every table: tenant_id, forced RLS on ``tenant_id = app_tenant_id()``, composite tenant FKs,
explicit grants. Existing data is never touched. Downgrade drops the tables (all questions lost).
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0045"
down_revision: str | None = "0040"
branch_labels: None = None
depends_on: None = None

TYPES = "'single_mcq','multi_mcq','true_false','fill_blank','short_answer','descriptive'"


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
        CREATE TABLE question_banks (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          name text NOT NULL,
          description text,
          course_id uuid,
          status text NOT NULL DEFAULT 'active',
          created_by uuid,
          updated_by uuid,
          version integer NOT NULL DEFAULT 1,
          created_at timestamptz NOT NULL DEFAULT now(),
          updated_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_question_banks_tenant_id_id UNIQUE (tenant_id, id),
          CONSTRAINT fk_question_banks_course FOREIGN KEY (tenant_id, course_id)
            REFERENCES courses (tenant_id, id),
          CONSTRAINT ck_question_banks_status CHECK (status IN ('active','archived')),
          CONSTRAINT ck_question_banks_name CHECK (length(btrim(name)) BETWEEN 1 AND 160)
        )
        """
    )
    _x("CREATE UNIQUE INDEX uq_question_banks_name ON question_banks (tenant_id, lower(name))")
    _x("CREATE INDEX idx_question_banks_course ON question_banks (tenant_id, course_id)")
    _x(
        "CREATE TRIGGER trg_question_banks_updated_at BEFORE UPDATE ON question_banks "
        "FOR EACH ROW EXECUTE FUNCTION set_updated_at()"
    )
    _rls("question_banks", "SELECT, INSERT, UPDATE")

    _x(
        """
        CREATE TABLE questions (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          bank_id uuid NOT NULL,
          status text NOT NULL DEFAULT 'active',
          current_version_no integer NOT NULL DEFAULT 1,
          created_by uuid,
          updated_by uuid,
          version integer NOT NULL DEFAULT 1,
          created_at timestamptz NOT NULL DEFAULT now(),
          updated_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_questions_tenant_id_id UNIQUE (tenant_id, id),
          CONSTRAINT fk_questions_bank FOREIGN KEY (tenant_id, bank_id)
            REFERENCES question_banks (tenant_id, id),
          CONSTRAINT ck_questions_status CHECK (status IN ('active','archived'))
        )
        """
    )
    _x("CREATE INDEX idx_questions_bank ON questions (tenant_id, bank_id, status)")
    _x(
        "CREATE TRIGGER trg_questions_updated_at BEFORE UPDATE ON questions "
        "FOR EACH ROW EXECUTE FUNCTION set_updated_at()"
    )
    _rls("questions", "SELECT, INSERT, UPDATE")

    _x(
        f"""
        CREATE TABLE question_versions (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          question_id uuid NOT NULL,
          version_no integer NOT NULL,
          qtype text NOT NULL,
          stem text NOT NULL,
          passage text,
          difficulty text NOT NULL DEFAULT 'medium',
          topic text,
          tags text[] NOT NULL DEFAULT '{{}}',
          marks numeric(7,2) NOT NULL DEFAULT 1,
          created_by uuid,
          created_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_question_versions_tenant_id_id UNIQUE (tenant_id, id),
          CONSTRAINT uq_question_versions_no UNIQUE (question_id, version_no),
          CONSTRAINT fk_question_versions_question FOREIGN KEY (tenant_id, question_id)
            REFERENCES questions (tenant_id, id),
          CONSTRAINT ck_question_versions_type CHECK (qtype IN ({TYPES})),
          CONSTRAINT ck_question_versions_difficulty CHECK (difficulty IN ('easy','medium','hard')),
          CONSTRAINT ck_question_versions_marks CHECK (marks > 0 AND marks <= 1000),
          CONSTRAINT ck_question_versions_stem CHECK (length(btrim(stem)) > 0)
        )
        """
    )
    _x("CREATE INDEX idx_question_versions_question ON question_versions (tenant_id, question_id)")
    _rls("question_versions", "SELECT, INSERT")

    _x(
        """
        CREATE TABLE question_options (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          question_version_id uuid NOT NULL,
          position integer NOT NULL,
          text text NOT NULL,
          CONSTRAINT uq_question_options_pos UNIQUE (question_version_id, position),
          CONSTRAINT fk_question_options_version FOREIGN KEY (tenant_id, question_version_id)
            REFERENCES question_versions (tenant_id, id),
          CONSTRAINT ck_question_options_text CHECK (length(btrim(text)) > 0)
        )
        """
    )
    _rls("question_options", "SELECT, INSERT")

    _x(
        """
        CREATE TABLE question_keys (
          question_version_id uuid PRIMARY KEY,
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          key jsonb NOT NULL,
          explanation text,
          CONSTRAINT fk_question_keys_version FOREIGN KEY (tenant_id, question_version_id)
            REFERENCES question_versions (tenant_id, id)
        )
        """
    )
    _rls("question_keys", "SELECT, INSERT")

    # Defence in depth: even a future grant mistake cannot let a stored version change.
    _x(
        """
        CREATE OR REPLACE FUNCTION question_content_immutable() RETURNS trigger
        LANGUAGE plpgsql AS $$
        BEGIN
          RAISE EXCEPTION '% rows are immutable; insert a new question version instead', TG_TABLE_NAME
            USING ERRCODE = '42501';
        END $$
        """
    )
    for table in ("question_versions", "question_options", "question_keys"):
        _x(
            f"CREATE TRIGGER trg_{table}_immutable BEFORE UPDATE OR DELETE ON {table} "
            "FOR EACH ROW EXECUTE FUNCTION question_content_immutable()"
        )


def downgrade() -> None:
    for table in (
        "question_keys",
        "question_options",
        "question_versions",
        "questions",
        "question_banks",
    ):
        _x(f"DROP TABLE IF EXISTS {table}")
    _x("DROP FUNCTION IF EXISTS question_content_immutable()")
