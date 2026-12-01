"""Phase 2 step 1: import package staging (``content_imports``).

Revision ID: 0018
Revises: 0017

One additive tenant table. A content-import PACKAGE (a ZIP) exists before any course does, so it
cannot be a ``content_files`` row (``content_files.course_id`` is NOT NULL and tied to a course).
This table tracks the package and its processing lifecycle; the bytes live in object storage under
``tenants/<tenant_id>/lms/imports/<import_id>/``. Nothing here references a course: resource files
become ``content_files`` only after the target course exists (a later step).

* forced RLS on ``tenant_id = app_tenant_id()``, composite-FK target ``UNIQUE (tenant_id, id)``;
* ``lms_app`` gets SELECT, INSERT, UPDATE only (rows are retired with ``status = 'deleted'``);
* the status set already contains the later lifecycle states so extraction/parsing/import do not
  need to alter the CHECK.

Downgrade drops the table. Package objects already in storage are NOT removed by a migration:
purge ``tenants/*/lms/imports`` from the object store.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0018"
down_revision: str | None = "0017"
branch_labels: None = None
depends_on: None = None

STATUSES = (
    "('uploading','uploaded','validating','ready','importing','completed','failed','deleted')"
)


def _x(sql: str) -> None:
    op.execute(sa.text(sql))


def upgrade() -> None:
    _x(
        f"""
        CREATE TABLE content_imports (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          kind text NOT NULL DEFAULT 'course_package',
          status text NOT NULL DEFAULT 'uploading',
          storage_backend text NOT NULL DEFAULT 'local',
          storage_key text NOT NULL,
          original_filename text NOT NULL,
          size_bytes bigint,
          sha256 text,
          error_code text,
          error_message text,
          created_by uuid NOT NULL,
          updated_by uuid,
          version integer NOT NULL DEFAULT 1,
          uploaded_at timestamptz,
          deleted_at timestamptz,
          created_at timestamptz NOT NULL DEFAULT now(),
          updated_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_content_imports_tenant_id_id UNIQUE (tenant_id, id),
          CONSTRAINT uq_content_imports_storage_key UNIQUE (storage_key),
          CONSTRAINT ck_content_imports_kind CHECK (kind IN ('course_package')),
          CONSTRAINT ck_content_imports_status CHECK (status IN {STATUSES}),
          CONSTRAINT ck_content_imports_uploaded CHECK (
            status IN ('uploading', 'failed', 'deleted')
            OR (size_bytes IS NOT NULL AND size_bytes > 0 AND sha256 IS NOT NULL
                AND uploaded_at IS NOT NULL)
          )
        )
        """
    )
    _x(
        "CREATE INDEX idx_content_imports_owner ON content_imports (tenant_id, created_by, created_at DESC)"
    )
    _x(
        "CREATE INDEX idx_content_imports_stale ON content_imports (tenant_id, created_at) "
        "WHERE status = 'uploading'"
    )
    _x(
        "CREATE TRIGGER trg_content_imports_updated_at BEFORE UPDATE ON content_imports "
        "FOR EACH ROW EXECUTE FUNCTION set_updated_at()"
    )
    _x("ALTER TABLE content_imports ENABLE ROW LEVEL SECURITY")
    _x("ALTER TABLE content_imports FORCE ROW LEVEL SECURITY")
    _x(
        "CREATE POLICY tenant_isolation ON content_imports "
        "USING (tenant_id = app_tenant_id()) WITH CHECK (tenant_id = app_tenant_id())"
    )
    _x("REVOKE ALL ON content_imports FROM lms_app")
    _x("GRANT SELECT, INSERT, UPDATE ON content_imports TO lms_app")


def downgrade() -> None:
    _x("DROP TABLE IF EXISTS content_imports CASCADE")
