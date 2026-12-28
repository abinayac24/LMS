"""Assessments Phase 6: staging for PDF / CSV / Excel question imports.

* ``question_import_batches``: one uploaded file (never stored, only its SHA-256) and its counts.
  ``UNIQUE (tenant, bank, sha256)`` makes an import idempotent per file.
* ``question_drafts``: one extracted question awaiting human review. Nothing becomes a question
  until a person approves the draft. The same table is the landing zone for a future AI generator.

Forced RLS, composite tenant FKs, explicit grants.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0050"
down_revision: str | None = "0049"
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
        CREATE TABLE question_import_batches (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          bank_id uuid NOT NULL,
          source text NOT NULL,
          filename text NOT NULL,
          file_sha256 text NOT NULL,
          total integer NOT NULL DEFAULT 0,
          warnings jsonb NOT NULL DEFAULT '[]'::jsonb,
          created_by uuid,
          created_at timestamptz NOT NULL DEFAULT now(),
          updated_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_question_import_batches_tenant_id_id UNIQUE (tenant_id, id),
          CONSTRAINT uq_question_import_batches_file UNIQUE (tenant_id, bank_id, file_sha256),
          CONSTRAINT fk_question_import_batches_bank FOREIGN KEY (tenant_id, bank_id)
            REFERENCES question_banks (tenant_id, id) ON DELETE CASCADE,
          CONSTRAINT ck_question_import_batches_source CHECK (source IN ('pdf','csv','xlsx','ai'))
        )
        """
    )
    _x(
        "CREATE TRIGGER trg_question_import_batches_updated_at BEFORE UPDATE ON "
        "question_import_batches FOR EACH ROW EXECUTE FUNCTION set_updated_at()"
    )
    _rls("question_import_batches", "SELECT, INSERT, UPDATE, DELETE")

    _x(
        """
        CREATE TABLE question_drafts (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          batch_id uuid NOT NULL,
          position integer NOT NULL,
          source_ref text,
          payload jsonb NOT NULL,
          confidence numeric(4,2) NOT NULL DEFAULT 1,
          warnings jsonb NOT NULL DEFAULT '[]'::jsonb,
          errors jsonb NOT NULL DEFAULT '[]'::jsonb,
          status text NOT NULL DEFAULT 'needs_review',
          question_id uuid,
          reviewed_by uuid,
          created_at timestamptz NOT NULL DEFAULT now(),
          updated_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_question_drafts_tenant_id_id UNIQUE (tenant_id, id),
          CONSTRAINT fk_question_drafts_batch FOREIGN KEY (tenant_id, batch_id)
            REFERENCES question_import_batches (tenant_id, id) ON DELETE CASCADE,
          CONSTRAINT fk_question_drafts_question FOREIGN KEY (tenant_id, question_id)
            REFERENCES questions (tenant_id, id) ON DELETE SET NULL (question_id),
          CONSTRAINT ck_question_drafts_status
            CHECK (status IN ('needs_review','approved','rejected')),
          CONSTRAINT ck_question_drafts_confidence CHECK (confidence BETWEEN 0 AND 1)
        )
        """
    )
    _x("CREATE INDEX ix_question_drafts_batch ON question_drafts (tenant_id, batch_id, position)")
    _x(
        "CREATE TRIGGER trg_question_drafts_updated_at BEFORE UPDATE ON question_drafts "
        "FOR EACH ROW EXECUTE FUNCTION set_updated_at()"
    )
    _rls("question_drafts", "SELECT, INSERT, UPDATE, DELETE")


def downgrade() -> None:
    _x("DROP TABLE IF EXISTS question_drafts")
    _x("DROP TABLE IF EXISTS question_import_batches")
