"""Sprint 1C: learning resource files (metadata only; the bytes live in object storage).

Revision ID: 0012
Revises: 0011b

NOTE on the parent revision: the Sprint 1C brief asked for ``down_revision = "0011a"``, but
``0011b`` (course instructor grants) was approved, moved into ``versions/`` and applied before this
migration existed. Revising ``0011a`` would create a second head, so this migration revises
``0011b``, the real head. ``0011b`` itself is untouched.

Additive migration:

* ``content_files``: one row per uploaded file of a course (document, video, image, other). Large
  binaries are NEVER stored in PostgreSQL: ``storage_key`` points into the object store
  (``tenants/<tenant_id>/lms/files/<file_id>``). Rows are soft-deleted (``status = 'deleted'``);
  ``lms_app`` has no DELETE grant. A course delete removes the rows through the foreign key.
* ``content_file_parts``: the parts of an upload in progress (chunked uploads keep every request
  small); removed when the upload completes or is abandoned.
* ``course_lesson_resources.file_id`` gets its composite foreign key to ``content_files``
  (the column existed since 0011 without one). The check is ``NO ACTION`` (end of statement) so a
  course delete, which removes resources and files in one cascade, is not blocked by its own order.

Downgrade: drops the foreign key, then both tables. ANY uploaded file rows are lost and file
resources would point at nothing, so before downgrading, remove file resources from lessons
(drafts and history keep ``kind = 'file'`` rows otherwise; the downgrade deletes those resource rows
first so the lesson content stays consistent). Objects already written to storage are NOT removed by
a migration: purge ``tenants/*/lms/files`` and ``tenants/*/lms/uploads`` from the object store.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0012"
down_revision: str | None = "0011b"
branch_labels: None = None
depends_on: None = None

FILE_STATUSES = "('pending', 'ready', 'deleted')"
CATEGORIES = "('document', 'video', 'image', 'other')"


def _x(sql: str) -> None:
    op.execute(sa.text(sql))


def _secure(table: str, grants: str, updated_at: bool = True) -> None:
    if updated_at:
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
    _x(f"GRANT {grants} ON {table} TO lms_app")


def upgrade() -> None:
    _x(
        f"""
        CREATE TABLE content_files (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          course_id uuid NOT NULL,
          storage_backend text NOT NULL DEFAULT 'local',
          storage_key text NOT NULL,
          original_filename text NOT NULL,
          extension text NOT NULL,
          category text NOT NULL,
          content_type text NOT NULL,
          declared_size_bytes bigint NOT NULL,
          size_bytes bigint,
          sha256 text,
          part_size_bytes integer NOT NULL,
          part_count integer NOT NULL,
          status text NOT NULL DEFAULT 'pending',
          created_by uuid,
          updated_by uuid,
          version integer NOT NULL DEFAULT 1,
          completed_at timestamptz,
          deleted_at timestamptz,
          created_at timestamptz NOT NULL DEFAULT now(),
          updated_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_content_files_tenant_id_id UNIQUE (tenant_id, id),
          CONSTRAINT uq_content_files_storage_key UNIQUE (storage_key),
          CONSTRAINT ck_content_files_status CHECK (status IN {FILE_STATUSES}),
          CONSTRAINT ck_content_files_category CHECK (category IN {CATEGORIES}),
          CONSTRAINT ck_content_files_sizes CHECK (
            declared_size_bytes > 0 AND (size_bytes IS NULL OR size_bytes > 0)
            AND part_size_bytes > 0 AND part_count > 0
          ),
          CONSTRAINT ck_content_files_ready CHECK (
            status <> 'ready' OR (size_bytes IS NOT NULL AND sha256 IS NOT NULL AND completed_at IS NOT NULL)
          ),
          CONSTRAINT fk_content_files_course FOREIGN KEY (tenant_id, course_id)
            REFERENCES courses (tenant_id, id) ON DELETE CASCADE
        )
        """
    )
    _x("CREATE INDEX idx_content_files_course ON content_files (tenant_id, course_id, status)")
    _x(
        "CREATE INDEX idx_content_files_stale ON content_files (tenant_id, created_at) "
        "WHERE status = 'pending'"
    )
    _secure("content_files", "SELECT, INSERT, UPDATE")

    _x(
        """
        CREATE TABLE content_file_parts (
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          file_id uuid NOT NULL,
          part_number integer NOT NULL,
          size_bytes integer NOT NULL,
          sha256 text NOT NULL,
          created_at timestamptz NOT NULL DEFAULT now(),
          PRIMARY KEY (tenant_id, file_id, part_number),
          CONSTRAINT ck_content_file_parts_number CHECK (part_number >= 1),
          CONSTRAINT ck_content_file_parts_size CHECK (size_bytes > 0),
          CONSTRAINT fk_content_file_parts_file FOREIGN KEY (tenant_id, file_id)
            REFERENCES content_files (tenant_id, id) ON DELETE CASCADE
        )
        """
    )
    _secure("content_file_parts", "SELECT, INSERT, UPDATE, DELETE", updated_at=False)

    _x(
        "ALTER TABLE course_lesson_resources ADD CONSTRAINT fk_course_lesson_resources_file "
        "FOREIGN KEY (tenant_id, file_id) REFERENCES content_files (tenant_id, id)"
    )
    _x(
        "CREATE INDEX idx_course_lesson_resources_file ON course_lesson_resources "
        "(tenant_id, file_id) WHERE file_id IS NOT NULL"
    )


def downgrade() -> None:
    # file resources cannot survive without their files; remove them from revisions first. Published
    # revisions are immutable (trigger), so the guard trigger is bypassed for this one statement
    # only by disabling it inside the transaction.
    # (forced RLS is lifted only inside this transaction so the owner sees every institution's rows,
    # the technique migrations 0009/0011b use)
    _x("ALTER TABLE course_lesson_resources NO FORCE ROW LEVEL SECURITY")
    _x("ALTER TABLE course_lesson_resources DISABLE TRIGGER trg_course_lesson_resources_guard")
    _x("DELETE FROM course_lesson_resources WHERE kind = 'file'")
    _x("ALTER TABLE course_lesson_resources ENABLE TRIGGER trg_course_lesson_resources_guard")
    _x("ALTER TABLE course_lesson_resources FORCE ROW LEVEL SECURITY")
    _x("DROP INDEX IF EXISTS idx_course_lesson_resources_file")
    _x(
        "ALTER TABLE course_lesson_resources DROP CONSTRAINT IF EXISTS fk_course_lesson_resources_file"
    )
    _x("DROP TABLE IF EXISTS content_file_parts CASCADE")
    _x("DROP TABLE IF EXISTS content_files CASCADE")
