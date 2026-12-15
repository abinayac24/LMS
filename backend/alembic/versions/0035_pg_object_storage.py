"""PostgreSQL object storage (chunked BYTEA) for learning resources and dataset packages.

Revises 0034. ADDITIVE and OFF by default: nothing reads these tables until ``STORAGE_BACKEND=postgres`` is
configured, and no existing table, row, grant or policy is changed. Existing ``storage_backend`` values and
``storage_key`` strings stay valid, because the PostgreSQL adapter is addressed by the SAME keys
(``tenants/<tenant_id>/lms/...``) as the disk and S3 adapters.

Tables (both tenant-owned, ENABLE + FORCE ROW LEVEL SECURITY, policy ``tenant_id = app_tenant_id()``):

* ``storage_objects``: one row per stored object: key, exact size, SHA-256, chunk size, content type. Immutable
  (an UPDATE is refused for every role by a trigger); replacing an object is DELETE + INSERT in one transaction.
  A CHECK ties the key to the row's tenant, so a row can never describe another institution's path.
* ``storage_object_chunks``: the bytes, in ``chunk_size`` pieces of ``bytea`` (4 MiB by default; every chunk but the
  last is exactly that size), so a 500 MB video is ~125 rows, never one giant value, and HTTP Range requests read
  only the chunks (and the byte slice) they need. The foreign key to ``storage_objects`` is DEFERRABLE INITIALLY
  DEFERRED so the adapter can write chunks first and the object row last in ONE transaction: an object is visible only
  when complete, and a failed upload leaves nothing behind.

Grants for ``lms_app``: SELECT, INSERT, DELETE only (never UPDATE, never TRUNCATE). Owner: the role that runs the
migration (``lms_owner``). Ownership of existing ``dataset_*`` / ``library_*`` / ``moodle_submissions`` tables is NOT
touched.

Rollback: ``alembic downgrade 0034`` drops both tables (objects held ONLY in PostgreSQL are lost: copy them back to
the disk/S3 store first; the Docker files are never removed by any step). Nothing else depends on them.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0035"
down_revision: str | None = "0034"
branch_labels: None = None
depends_on: None = None


def _x(sql: str) -> None:
    op.execute(sa.text(sql))


def upgrade() -> None:
    _x(
        """
        CREATE FUNCTION storage_objects_immutable() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
          RAISE EXCEPTION '% rows are immutable: delete and re-insert instead', TG_TABLE_NAME
            USING ERRCODE = 'integrity_constraint_violation';
        END $$
        """
    )
    _x(
        """
        CREATE TABLE storage_objects (
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          storage_key text NOT NULL,
          size_bytes bigint NOT NULL,
          sha256 text NOT NULL,
          chunk_size integer NOT NULL,
          chunk_count integer NOT NULL,
          content_type text,
          created_at timestamptz NOT NULL DEFAULT now(),
          PRIMARY KEY (tenant_id, storage_key),
          CONSTRAINT ck_storage_objects_key CHECK (storage_key LIKE 'tenants/' || tenant_id::text || '/%'),
          CONSTRAINT ck_storage_objects_size CHECK (size_bytes >= 0),
          CONSTRAINT ck_storage_objects_sha CHECK (sha256 ~ '^[0-9a-f]{64}$'),
          CONSTRAINT ck_storage_objects_chunks CHECK (
            chunk_size BETWEEN 65536 AND 16777216 AND chunk_count >= 0
            AND chunk_count = (size_bytes + chunk_size - 1) / chunk_size
          )
        )
        """
    )
    _x(
        """
        CREATE TABLE storage_object_chunks (
          tenant_id uuid NOT NULL,
          storage_key text NOT NULL,
          chunk_index integer NOT NULL,
          data bytea NOT NULL,
          PRIMARY KEY (tenant_id, storage_key, chunk_index),
          CONSTRAINT ck_storage_object_chunks_index CHECK (chunk_index >= 0),
          CONSTRAINT ck_storage_object_chunks_data CHECK (octet_length(data) > 0),
          CONSTRAINT fk_storage_object_chunks_object FOREIGN KEY (tenant_id, storage_key)
            REFERENCES storage_objects (tenant_id, storage_key) ON DELETE CASCADE
            DEFERRABLE INITIALLY DEFERRED
        )
        """
    )
    # chunks are large and already compressed media/zips: skip TOAST compression CPU, keep them out of line
    _x("ALTER TABLE storage_object_chunks ALTER COLUMN data SET STORAGE EXTERNAL")
    for table in ("storage_objects", "storage_object_chunks"):
        _x(
            f"CREATE TRIGGER trg_{table}_immutable BEFORE UPDATE ON {table} "
            "FOR EACH ROW EXECUTE FUNCTION storage_objects_immutable()"
        )
        _x(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        _x(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        _x(
            f"CREATE POLICY tenant_isolation ON {table} "
            "USING (tenant_id = app_tenant_id()) WITH CHECK (tenant_id = app_tenant_id())"
        )
        _x(f"REVOKE ALL ON {table} FROM lms_app")
        _x(f"GRANT SELECT, INSERT, DELETE ON {table} TO lms_app")


def downgrade() -> None:
    _x("DROP TABLE IF EXISTS storage_object_chunks CASCADE")
    _x("DROP TABLE IF EXISTS storage_objects CASCADE")
    _x("DROP FUNCTION IF EXISTS storage_objects_immutable()")
