"""PROPOSED, NOT APPLIED: tenant-owned Moodle backup submissions (additive).

Revises 0023. Adds ONE tenant table, ``moodle_submissions``: one row per ``.mbz`` an institution administrator
uploads. It tracks the pipeline (uploaded -> scanning -> converting -> validating -> awaiting_platform_review)
and keeps the evidence of each step. It does NOT hold course content and it does NOT approve anything: approval
of a converted package stays with the platform's trusted governance store.

* ``original_state`` records where the original backup is. The lifecycle of originals (retention, access,
  deletion) is owner decision D6 and is undecided, so nothing in this table or in the code deletes or expires
  an original; the value is always ``quarantined_pending_d6`` until D6 is approved and implemented.
* Duplicate protection: ``UNIQUE (tenant_id, sha256)`` among rows that are not in a failed state, so the same
  backup cannot be queued twice by one institution; a failed attempt can be retried on its own row.
* Forced RLS on ``tenant_id = app_tenant_id()``; ``lms_app`` has SELECT, INSERT, UPDATE only (no DELETE).
* ``review`` is the platform reviewer's record (rights/privacy confirmation, disposition of unsupported activities),
  written ONLY by the platform route that also appends the decision to the trusted store; its SHA-256 is bound into
  that decision, so editing it afterwards makes the approval stale. ``import_id``/``course_id`` track the single
  governed draft import (composite FK to ``content_imports``); the decision itself is NOT stored here.
* ``rights_claim`` is what the uploader TYPED (rights holder, licence, grant reference). It is a claim, never
  verified here; the platform reviewer's decision is separate.

Downgrade drops the table (submission history and scan/conversion evidence are lost; original files in object
storage are NOT touched by a migration). Copy this file to ``alembic/versions/`` only after review; never apply it
to the live database without explicit authorization.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0024"
down_revision: str | None = "0023"
branch_labels: None = None
depends_on: None = None

T = "moodle_submissions"
STATUSES = (
    "'uploading','uploaded','scanning','scan_failed','converting','conversion_failed',"
    "'validating','validation_failed','awaiting_platform_review','importing','imported','import_failed','failed'"
)
FAILED = "'scan_failed','conversion_failed','validation_failed','failed'"


def _x(sql: str) -> None:
    op.execute(sa.text(sql))


def upgrade() -> None:
    _x(
        f"""
        CREATE TABLE {T} (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          status text NOT NULL DEFAULT 'uploading',
          original_filename text NOT NULL,
          size_bytes bigint,
          sha256 text,
          original_storage_key text NOT NULL,
          original_state text NOT NULL DEFAULT 'quarantined_pending_d6',
          package_storage_key text,
          package_sha256 text,
          package_size_bytes bigint,
          dataset_key text,
          rights_claim jsonb,
          scan jsonb,
          conversion jsonb,
          validation jsonb,
          error_code text,
          error_message text,
          attempt integer NOT NULL DEFAULT 0,
          review jsonb,
          import_id uuid,
          course_id uuid,
          import_attempt integer NOT NULL DEFAULT 0,
          import_error_code text,
          import_error_message text,
          created_by uuid NOT NULL,
          updated_by uuid,
          version integer NOT NULL DEFAULT 1,
          created_at timestamptz NOT NULL DEFAULT now(),
          updated_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_{T}_tenant_id_id UNIQUE (tenant_id, id),
          CONSTRAINT uq_{T}_storage_key UNIQUE (original_storage_key),
          -- the package copy this submission was imported from: same tenant by construction (composite FK)
          CONSTRAINT fk_{T}_import FOREIGN KEY (tenant_id, import_id) REFERENCES content_imports (tenant_id, id),
          CONSTRAINT ck_{T}_status CHECK (status IN ({STATUSES})),
          CONSTRAINT ck_{T}_original_state CHECK (original_state IN ('quarantined_pending_d6')),
          CONSTRAINT ck_{T}_sha CHECK (sha256 IS NULL OR sha256 ~ '^[0-9a-f]{{64}}$'),
          CONSTRAINT ck_{T}_uploaded CHECK (
            status IN ('uploading', {FAILED}) OR (size_bytes IS NOT NULL AND size_bytes > 0 AND sha256 IS NOT NULL)
          )
        )
        """
    )
    # the same backup cannot be queued twice by one institution; failed rows do not block a fresh attempt
    _x(
        f"CREATE UNIQUE INDEX uq_{T}_active_sha ON {T} (tenant_id, sha256) "
        f"WHERE sha256 IS NOT NULL AND status NOT IN ({FAILED})"
    )
    # one submission -> at most one package copy, and one package copy belongs to at most one submission
    _x(f"CREATE UNIQUE INDEX uq_{T}_import ON {T} (import_id) WHERE import_id IS NOT NULL")
    _x(f"CREATE INDEX idx_{T}_owner ON {T} (tenant_id, created_at DESC)")
    _x(f"CREATE TRIGGER trg_{T}_updated_at BEFORE UPDATE ON {T} FOR EACH ROW EXECUTE FUNCTION set_updated_at()")
    _x(f"ALTER TABLE {T} ENABLE ROW LEVEL SECURITY")
    _x(f"ALTER TABLE {T} FORCE ROW LEVEL SECURITY")
    _x(
        f"CREATE POLICY tenant_isolation ON {T} "
        "USING (tenant_id = app_tenant_id()) WITH CHECK (tenant_id = app_tenant_id())"
    )
    _x(f"REVOKE ALL ON {T} FROM lms_app")
    _x(f"GRANT SELECT, INSERT, UPDATE ON {T} TO lms_app")


def downgrade() -> None:
    _x(f"DROP TABLE IF EXISTS {T}")
