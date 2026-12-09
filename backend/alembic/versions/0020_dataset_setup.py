"""Dataset Setup: per-institution dataset configuration and default-dataset tracking.

Revision ID: 0020
Revises: 0019

PROPOSED, NOT APPLIED. This file lives in ``alembic/proposed/`` on purpose: backend start-up and the
test suite run everything in ``alembic/versions/``. To apply it, review it, copy it to
``alembic/versions/`` (the head is currently 0019) and run ``alembic upgrade head`` yourself.

Two additive tenant tables (no existing table is altered):

* ``dataset_setups``: ONE row per institution (``UNIQUE (tenant_id)``) holding what the institution
  chose for Courses and Coding (``none`` = not chosen yet, ``default``, ``manual``, ``both``).
  Saving the choice imports nothing.
* ``dataset_setup_items``: one row per (institution, domain, default dataset). The unique key is
  what prevents a default dataset being imported twice into one institution, however often
  processing is started or retried. ``import_id`` points at the ordinary ``content_imports`` row
  that carries the package through validation and import (composite FK, same tenant only);
  ``course_id`` is recorded for display and has no FK so a deleted course never blocks anything.

Both tables: forced RLS on ``tenant_id = app_tenant_id()``, composite-FK target
``UNIQUE (tenant_id, id)``, ``updated_at`` trigger. ``lms_app`` gets SELECT, INSERT, UPDATE only.

Downgrade drops both tables (courses and packages that were imported are NOT touched).
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0020"
down_revision: str | None = "0019"
branch_labels: None = None
depends_on: None = None

MODES = "('none','default','manual','both')"
ITEM_STATUSES = "('pending','processing','completed','failed')"


def _x(sql: str) -> None:
    op.execute(sa.text(sql))


def _tenant_table_hardening(table: str) -> None:
    _x(
        f"CREATE TRIGGER trg_{table}_updated_at BEFORE UPDATE ON {table} "
        "FOR EACH ROW EXECUTE FUNCTION set_updated_at()"
    )
    _x(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
    _x(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
    _x(
        f"CREATE POLICY tenant_isolation ON {table} "
        "USING (tenant_id = app_tenant_id()) WITH CHECK (tenant_id = app_tenant_id())"
    )
    _x(f"REVOKE ALL ON {table} FROM lms_app")
    _x(f"GRANT SELECT, INSERT, UPDATE ON {table} TO lms_app")


def upgrade() -> None:
    _x(
        f"""
        CREATE TABLE dataset_setups (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          courses_mode text NOT NULL DEFAULT 'none',
          coding_mode text NOT NULL DEFAULT 'none',
          created_by uuid,
          updated_by uuid,
          version integer NOT NULL DEFAULT 1,
          created_at timestamptz NOT NULL DEFAULT now(),
          updated_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_dataset_setups_tenant UNIQUE (tenant_id),
          CONSTRAINT uq_dataset_setups_tenant_id_id UNIQUE (tenant_id, id),
          CONSTRAINT ck_dataset_setups_courses_mode CHECK (courses_mode IN {MODES}),
          CONSTRAINT ck_dataset_setups_coding_mode CHECK (coding_mode IN {MODES})
        )
        """
    )
    _tenant_table_hardening("dataset_setups")

    _x(
        f"""
        CREATE TABLE dataset_setup_items (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          domain text NOT NULL,
          dataset_key text NOT NULL,
          package_sha256 text NOT NULL,
          import_id uuid,
          status text NOT NULL DEFAULT 'pending',
          attempts integer NOT NULL DEFAULT 0,
          course_id uuid,
          error_code text,
          error_message text,
          requested_by uuid NOT NULL,
          created_at timestamptz NOT NULL DEFAULT now(),
          updated_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_dataset_setup_items_tenant_id_id UNIQUE (tenant_id, id),
          CONSTRAINT uq_dataset_setup_items_dataset UNIQUE (tenant_id, domain, dataset_key),
          CONSTRAINT ck_dataset_setup_items_domain CHECK (domain IN ('courses','coding')),
          CONSTRAINT ck_dataset_setup_items_status CHECK (status IN {ITEM_STATUSES}),
          CONSTRAINT fk_dataset_setup_items_import FOREIGN KEY (tenant_id, import_id)
            REFERENCES content_imports (tenant_id, id)
        )
        """
    )
    _x("CREATE INDEX idx_dataset_setup_items_import ON dataset_setup_items (tenant_id, import_id)")
    _tenant_table_hardening("dataset_setup_items")


def downgrade() -> None:
    _x("DROP TABLE IF EXISTS dataset_setup_items CASCADE")
    _x("DROP TABLE IF EXISTS dataset_setups CASCADE")
