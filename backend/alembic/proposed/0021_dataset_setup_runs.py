"""PROPOSED, NOT APPLIED: per-attempt history for Dataset Setup (additive, revises 0020).

Lives in ``alembic/proposed`` on purpose (compose start runs ``alembic upgrade head``): review it,
copy it unchanged to ``alembic/versions`` and apply it yourself. Until then the application keeps
working: history is simply not recorded and the version-update feature answers 503.
Design: docs/DATASET_HISTORY_AND_UPDATES_PROPOSAL.md.

Adds ONE table, ``dataset_setup_runs``: one row per import / retry / update_copy attempt of a
dataset in one institution. ``dataset_setup_items`` (the current-state row) is NOT changed.

* ``run_kind``: ``import`` (first attempt), ``retry`` (a later attempt on the same item) or
  ``update_copy`` (a newer catalogue version imported as a SEPARATE draft course; the item and its
  original course are never touched). ``course_code_override`` is only for ``update_copy``: the
  course code the importer must use instead of the package's (course codes are unique per
  institution), chosen and checked by the server when the run is created.
* ``attempt`` is numbered per item and per kind: ``import`` / ``retry`` runs share the item's own
  attempt counter (1, 2, 3...), ``update_copy`` runs count 1, 2, ... independently, so an update never
  disturbs the item's retry numbering or job ids (``UNIQUE (tenant_id, item_id, run_kind, attempt)``).
  A partial unique index ``uq_dataset_setup_runs_main_attempt`` on ``(tenant_id, item_id, attempt)
  WHERE run_kind IN ('import','retry')`` additionally forbids an import and a retry sharing an
  attempt number, so the worker's (item, attempt) lookup is never ambiguous.
* Tenant scoping: composite foreign keys ``(tenant_id, ...)`` to the item and to the package, forced
  RLS on ``tenant_id = app_tenant_id()``, the usual ``updated_at`` trigger. ``lms_app`` gets
  SELECT, INSERT and UPDATE only (history is never deleted by the application).
* Backfill (only what is recoverable): one ``import`` row per existing item with the item's own
  attempt count, status, error, package digest, package id, course id, requester and creation
  time. Version, package size, start and finish times were never recorded, so they stay NULL; no
  value is invented. ``queued_at`` is the item's ``created_at`` (the time the first attempt was
  queued); ``finished_at`` stays NULL even for finished items.

Downgrade drops only ``dataset_setup_runs`` (items, courses and packages are not touched).
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0021"
down_revision: str | None = "0020"
branch_labels: None = None
depends_on: None = None

KINDS = "('import','retry','update_copy')"
STATUSES = "('queued','processing','completed','failed','cancelled')"
TABLE = "dataset_setup_runs"


def _x(sql: str) -> None:
    op.execute(sa.text(sql))


def upgrade() -> None:
    _x(
        f"""
        CREATE TABLE {TABLE} (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          item_id uuid NOT NULL,
          domain text NOT NULL,
          dataset_key text NOT NULL,
          attempt integer NOT NULL,
          run_kind text NOT NULL DEFAULT 'import',
          dataset_version text,
          package_sha256 text NOT NULL,
          package_size_bytes bigint,
          import_id uuid,
          course_id uuid,
          course_code_override text,
          status text NOT NULL DEFAULT 'queued',
          error_code text,
          error_message text,
          requested_by uuid NOT NULL,
          queued_at timestamptz NOT NULL DEFAULT now(),
          started_at timestamptz,
          finished_at timestamptz,
          created_at timestamptz NOT NULL DEFAULT now(),
          updated_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_{TABLE}_tenant_id_id UNIQUE (tenant_id, id),
          CONSTRAINT uq_{TABLE}_attempt UNIQUE (tenant_id, item_id, run_kind, attempt),
          CONSTRAINT ck_{TABLE}_domain CHECK (domain IN ('courses','coding')),
          CONSTRAINT ck_{TABLE}_kind CHECK (run_kind IN {KINDS}),
          CONSTRAINT ck_{TABLE}_status CHECK (status IN {STATUSES}),
          CONSTRAINT ck_{TABLE}_attempt CHECK (attempt >= 1),
          CONSTRAINT ck_{TABLE}_times CHECK (
            finished_at IS NULL OR started_at IS NULL OR finished_at >= started_at),
          CONSTRAINT ck_{TABLE}_override CHECK (
            course_code_override IS NULL OR run_kind = 'update_copy'),
          CONSTRAINT fk_{TABLE}_item FOREIGN KEY (tenant_id, item_id)
            REFERENCES dataset_setup_items (tenant_id, id),
          CONSTRAINT fk_{TABLE}_import FOREIGN KEY (tenant_id, import_id)
            REFERENCES content_imports (tenant_id, id)
        )
        """
    )
    # import / retry share ONE attempt counter per item: the worker finds its run by (item, attempt),
    # so that pair must be unambiguous across the two kinds. update_copy numbers independently.
    _x(
        f"CREATE UNIQUE INDEX uq_{TABLE}_main_attempt ON {TABLE} (tenant_id, item_id, attempt) "
        "WHERE run_kind IN ('import','retry')"
    )
    _x(f"CREATE INDEX idx_{TABLE}_item ON {TABLE} (tenant_id, item_id, attempt DESC)")
    _x(f"CREATE INDEX idx_{TABLE}_recent ON {TABLE} (tenant_id, queued_at DESC)")
    _x(f"CREATE INDEX idx_{TABLE}_import ON {TABLE} (tenant_id, import_id)")
    # Backfill: only facts the item already holds. FORCE RLS applies to the table owner too, so the
    # items table is un-forced for this statement only (same transaction, restored below; the
    # established pattern of 0004a/0009). ON CONFLICT keeps a re-run harmless. The runs table has no
    # RLS yet at this point.
    _x("ALTER TABLE dataset_setup_items NO FORCE ROW LEVEL SECURITY")
    _x(
        f"""
        INSERT INTO {TABLE} (
          tenant_id, item_id, domain, dataset_key, attempt, run_kind, package_sha256, import_id,
          course_id, status, error_code, error_message, requested_by, queued_at, created_at
        )
        SELECT i.tenant_id, i.id, i.domain, i.dataset_key, GREATEST(i.attempts, 1),
               CASE WHEN i.attempts > 1 THEN 'retry' ELSE 'import' END,
               i.package_sha256, i.import_id, i.course_id,
               CASE i.status WHEN 'pending' THEN 'queued' ELSE i.status END,
               i.error_code, i.error_message, i.requested_by, i.created_at, i.created_at
          FROM dataset_setup_items i
        ON CONFLICT ON CONSTRAINT uq_{TABLE}_attempt DO NOTHING
        """
    )
    _x("ALTER TABLE dataset_setup_items FORCE ROW LEVEL SECURITY")

    _x(
        f"CREATE TRIGGER trg_{TABLE}_updated_at BEFORE UPDATE ON {TABLE} "
        "FOR EACH ROW EXECUTE FUNCTION set_updated_at()"
    )
    _x(f"ALTER TABLE {TABLE} ENABLE ROW LEVEL SECURITY")
    _x(f"ALTER TABLE {TABLE} FORCE ROW LEVEL SECURITY")
    _x(
        f"CREATE POLICY tenant_isolation ON {TABLE} "
        "USING (tenant_id = app_tenant_id()) WITH CHECK (tenant_id = app_tenant_id())"
    )
    _x(f"REVOKE ALL ON {TABLE} FROM lms_app")
    _x(f"GRANT SELECT, INSERT, UPDATE ON {TABLE} TO lms_app")


def downgrade() -> None:
    _x(f"DROP TABLE IF EXISTS {TABLE} CASCADE")
