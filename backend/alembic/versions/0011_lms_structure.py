"""Sprint 1B: course structure and content authoring.

Revision ID: 0011
Revises: 0010

Additive migration:

* ``course_modules`` / ``course_sections`` / ``course_lessons``: Course -> Module -> (Section) -> Lesson,
  every parent link a composite FK so a child can never point into another course/tenant.
* ``course_lesson_revisions``: per-lesson draft / published / superseded content. A published or
  superseded revision (and its resources) is immutable: enforced by triggers, not only by the API.
* ``course_lesson_resources``: file or link references of one revision. ``file_id`` has NO foreign key
  yet (``content_files`` arrives with Sprint 1C, which adds the composite FK); the API refuses
  ``kind = 'file'`` until then.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0011"
down_revision: str | None = "0010"
branch_labels: None = None
depends_on: None = None

TABLES = (
    "course_modules",
    "course_sections",
    "course_lessons",
    "course_lesson_revisions",
    "course_lesson_resources",
)


def _x(sql: str) -> None:
    op.execute(sa.text(sql))


def _secure(table: str) -> None:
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
    _x(f"GRANT SELECT, INSERT, UPDATE, DELETE ON {table} TO lms_app")


def upgrade() -> None:
    # ------------------------------------------------------------- modules
    _x(
        """
        CREATE TABLE course_modules (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          course_id uuid NOT NULL,
          title text NOT NULL,
          description text,
          position integer NOT NULL,
          is_published boolean NOT NULL DEFAULT false,
          available_from timestamptz,
          available_until timestamptz,
          created_by uuid,
          updated_by uuid,
          version integer NOT NULL DEFAULT 1,
          created_at timestamptz NOT NULL DEFAULT now(),
          updated_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_course_modules_tenant_id_id UNIQUE (tenant_id, id),
          CONSTRAINT uq_course_modules_tenant_id_id_course UNIQUE (tenant_id, id, course_id),
          CONSTRAINT ck_course_modules_position CHECK (position >= 1),
          CONSTRAINT ck_course_modules_window
            CHECK (available_from IS NULL OR available_until IS NULL OR available_from < available_until),
          CONSTRAINT fk_course_modules_course FOREIGN KEY (tenant_id, course_id)
            REFERENCES courses (tenant_id, id) ON DELETE CASCADE
        )
        """
    )
    _x("CREATE INDEX idx_course_modules_order ON course_modules (tenant_id, course_id, position)")
    _secure("course_modules")

    # ------------------------------------------------------------- sections
    _x(
        """
        CREATE TABLE course_sections (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          course_id uuid NOT NULL,
          module_id uuid NOT NULL,
          title text NOT NULL,
          description text,
          position integer NOT NULL,
          is_published boolean NOT NULL DEFAULT false,
          created_by uuid,
          updated_by uuid,
          version integer NOT NULL DEFAULT 1,
          created_at timestamptz NOT NULL DEFAULT now(),
          updated_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_course_sections_tenant_id_id UNIQUE (tenant_id, id),
          CONSTRAINT uq_course_sections_tenant_id_id_module UNIQUE (tenant_id, id, module_id),
          CONSTRAINT ck_course_sections_position CHECK (position >= 1),
          CONSTRAINT fk_course_sections_module FOREIGN KEY (tenant_id, module_id, course_id)
            REFERENCES course_modules (tenant_id, id, course_id) ON DELETE CASCADE
        )
        """
    )
    _x("CREATE INDEX idx_course_sections_order ON course_sections (tenant_id, module_id, position)")
    _x("CREATE INDEX idx_course_sections_course ON course_sections (tenant_id, course_id)")
    _secure("course_sections")

    # ------------------------------------------------------------- lessons (pointer FKs added below)
    _x(
        """
        CREATE TABLE course_lessons (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          course_id uuid NOT NULL,
          module_id uuid NOT NULL,
          section_id uuid,
          position integer NOT NULL,
          is_published boolean NOT NULL DEFAULT false,
          is_required boolean NOT NULL DEFAULT true,
          available_from timestamptz,
          available_until timestamptz,
          published_revision_id uuid,
          draft_revision_id uuid,
          created_by uuid,
          updated_by uuid,
          version integer NOT NULL DEFAULT 1,
          created_at timestamptz NOT NULL DEFAULT now(),
          updated_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_course_lessons_tenant_id_id UNIQUE (tenant_id, id),
          CONSTRAINT ck_course_lessons_position CHECK (position >= 1),
          CONSTRAINT ck_course_lessons_window
            CHECK (available_from IS NULL OR available_until IS NULL OR available_from < available_until),
          CONSTRAINT fk_course_lessons_module FOREIGN KEY (tenant_id, module_id, course_id)
            REFERENCES course_modules (tenant_id, id, course_id) ON DELETE CASCADE,
          CONSTRAINT fk_course_lessons_section FOREIGN KEY (tenant_id, section_id, module_id)
            REFERENCES course_sections (tenant_id, id, module_id) ON DELETE CASCADE
        )
        """
    )
    _x(
        "CREATE INDEX idx_course_lessons_order ON course_lessons "
        "(tenant_id, module_id, section_id, position)"
    )
    _x("CREATE INDEX idx_course_lessons_course ON course_lessons (tenant_id, course_id)")
    _secure("course_lessons")

    # ------------------------------------------------------------- revisions
    _x(
        """
        CREATE TABLE course_lesson_revisions (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          lesson_id uuid NOT NULL,
          revision_number integer NOT NULL,
          state text NOT NULL DEFAULT 'draft',
          title text NOT NULL,
          lesson_type text NOT NULL,
          body_markdown text NOT NULL DEFAULT '',
          duration_minutes integer,
          change_note text,
          restored_from_revision_id uuid,
          created_by uuid,
          updated_by uuid,
          published_at timestamptz,
          published_by uuid,
          version integer NOT NULL DEFAULT 1,
          created_at timestamptz NOT NULL DEFAULT now(),
          updated_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_course_lesson_revisions_tenant_id_id UNIQUE (tenant_id, id),
          CONSTRAINT uq_course_lesson_revisions_tenant_id_id_lesson UNIQUE (tenant_id, id, lesson_id),
          CONSTRAINT uq_course_lesson_revisions_number UNIQUE (tenant_id, lesson_id, revision_number),
          CONSTRAINT ck_course_lesson_revisions_state CHECK (state IN ('draft', 'published', 'superseded')),
          CONSTRAINT ck_course_lesson_revisions_type
            CHECK (lesson_type IN ('text', 'document', 'video', 'link')),
          CONSTRAINT ck_course_lesson_revisions_duration CHECK (duration_minutes IS NULL OR duration_minutes >= 0),
          CONSTRAINT ck_course_lesson_revisions_published
            CHECK ((state = 'draft') = (published_at IS NULL)),
          CONSTRAINT fk_course_lesson_revisions_lesson FOREIGN KEY (tenant_id, lesson_id)
            REFERENCES course_lessons (tenant_id, id) ON DELETE CASCADE
        )
        """
    )
    _x(
        "CREATE UNIQUE INDEX uq_course_lesson_revisions_one_draft ON course_lesson_revisions "
        "(tenant_id, lesson_id) WHERE state = 'draft'"
    )
    _x(
        "CREATE UNIQUE INDEX uq_course_lesson_revisions_one_published ON course_lesson_revisions "
        "(tenant_id, lesson_id) WHERE state = 'published'"
    )
    _secure("course_lesson_revisions")

    # pointer foreign keys: a lesson can only point at ITS OWN revisions
    _x(
        "ALTER TABLE course_lessons ADD CONSTRAINT fk_course_lessons_published_revision "
        "FOREIGN KEY (tenant_id, published_revision_id, id) "
        "REFERENCES course_lesson_revisions (tenant_id, id, lesson_id)"
    )
    _x(
        "ALTER TABLE course_lessons ADD CONSTRAINT fk_course_lessons_draft_revision "
        "FOREIGN KEY (tenant_id, draft_revision_id, id) "
        "REFERENCES course_lesson_revisions (tenant_id, id, lesson_id)"
    )

    # ------------------------------------------------------------- resources
    _x(
        """
        CREATE TABLE course_lesson_resources (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          revision_id uuid NOT NULL,
          kind text NOT NULL,
          file_id uuid,
          url text,
          title text NOT NULL,
          is_primary boolean NOT NULL DEFAULT false,
          is_downloadable boolean NOT NULL DEFAULT false,
          position integer NOT NULL DEFAULT 1,
          created_at timestamptz NOT NULL DEFAULT now(),
          updated_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_course_lesson_resources_tenant_id_id UNIQUE (tenant_id, id),
          CONSTRAINT ck_course_lesson_resources_kind CHECK (kind IN ('file', 'link')),
          CONSTRAINT ck_course_lesson_resources_target CHECK (
            (kind = 'file' AND file_id IS NOT NULL AND url IS NULL)
            OR (kind = 'link' AND url IS NOT NULL AND file_id IS NULL)
          ),
          CONSTRAINT ck_course_lesson_resources_url CHECK (url IS NULL OR char_length(url) <= 2000),
          CONSTRAINT fk_course_lesson_resources_revision FOREIGN KEY (tenant_id, revision_id)
            REFERENCES course_lesson_revisions (tenant_id, id) ON DELETE CASCADE
        )
        """
    )
    _x(
        "CREATE UNIQUE INDEX uq_course_lesson_resources_one_primary ON course_lesson_resources "
        "(tenant_id, revision_id) WHERE is_primary"
    )
    _x(
        "CREATE INDEX idx_course_lesson_resources_revision ON course_lesson_resources "
        "(tenant_id, revision_id, position)"
    )
    _secure("course_lesson_resources")

    # ------------------------------------------------------------- integrity triggers
    _x(
        """
        CREATE FUNCTION lms_revision_guard() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
          IF NEW.lesson_id IS DISTINCT FROM OLD.lesson_id
             OR NEW.revision_number IS DISTINCT FROM OLD.revision_number
             OR NEW.created_by IS DISTINCT FROM OLD.created_by THEN
            RAISE EXCEPTION 'lesson revision identity is immutable' USING ERRCODE = 'check_violation';
          END IF;
          IF OLD.state = 'draft' THEN
            IF NEW.state NOT IN ('draft', 'published') THEN
              RAISE EXCEPTION 'a draft revision can only be published' USING ERRCODE = 'check_violation';
            END IF;
            RETURN NEW;
          END IF;
          -- published / superseded: content and publication metadata are frozen
          IF NEW.title IS DISTINCT FROM OLD.title
             OR NEW.lesson_type IS DISTINCT FROM OLD.lesson_type
             OR NEW.body_markdown IS DISTINCT FROM OLD.body_markdown
             OR NEW.duration_minutes IS DISTINCT FROM OLD.duration_minutes
             OR NEW.change_note IS DISTINCT FROM OLD.change_note
             OR NEW.restored_from_revision_id IS DISTINCT FROM OLD.restored_from_revision_id
             OR NEW.published_at IS DISTINCT FROM OLD.published_at
             OR NEW.published_by IS DISTINCT FROM OLD.published_by THEN
            RAISE EXCEPTION 'a published lesson revision is immutable' USING ERRCODE = 'check_violation';
          END IF;
          IF OLD.state = 'superseded' AND NEW.state <> 'superseded' THEN
            RAISE EXCEPTION 'a superseded revision cannot be republished' USING ERRCODE = 'check_violation';
          END IF;
          IF OLD.state = 'published' AND NEW.state = 'draft' THEN
            RAISE EXCEPTION 'a published revision cannot return to draft' USING ERRCODE = 'check_violation';
          END IF;
          RETURN NEW;
        END
        $$
        """
    )
    _x(
        "CREATE TRIGGER trg_course_lesson_revisions_guard BEFORE UPDATE ON course_lesson_revisions "
        "FOR EACH ROW EXECUTE FUNCTION lms_revision_guard()"
    )
    _x(
        """
        CREATE FUNCTION lms_revision_delete_guard() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
          -- non-draft revisions disappear only together with their lesson (cascade)
          IF OLD.state <> 'draft' AND EXISTS (
            SELECT 1 FROM course_lessons WHERE tenant_id = OLD.tenant_id AND id = OLD.lesson_id
          ) THEN
            RAISE EXCEPTION 'a published lesson revision cannot be deleted' USING ERRCODE = 'check_violation';
          END IF;
          RETURN OLD;
        END
        $$
        """
    )
    _x(
        "CREATE TRIGGER trg_course_lesson_revisions_delete_guard BEFORE DELETE ON course_lesson_revisions "
        "FOR EACH ROW EXECUTE FUNCTION lms_revision_delete_guard()"
    )
    _x(
        """
        CREATE FUNCTION lms_resource_guard() RETURNS trigger LANGUAGE plpgsql AS $$
        DECLARE
          st text;
        BEGIN
          IF TG_OP = 'UPDATE' AND NEW.revision_id IS DISTINCT FROM OLD.revision_id THEN
            RAISE EXCEPTION 'a resource cannot move between revisions' USING ERRCODE = 'check_violation';
          END IF;
          SELECT state INTO st FROM course_lesson_revisions
            WHERE id = CASE WHEN TG_OP = 'DELETE' THEN OLD.revision_id ELSE NEW.revision_id END;
          -- st is NULL when the revision itself is being deleted (cascade): allowed
          IF st IS NOT NULL AND st <> 'draft' THEN
            RAISE EXCEPTION 'resources of a published lesson revision are immutable'
              USING ERRCODE = 'check_violation';
          END IF;
          RETURN CASE WHEN TG_OP = 'DELETE' THEN OLD ELSE NEW END;
        END
        $$
        """
    )
    _x(
        "CREATE TRIGGER trg_course_lesson_resources_guard "
        "BEFORE INSERT OR UPDATE OR DELETE ON course_lesson_resources "
        "FOR EACH ROW EXECUTE FUNCTION lms_resource_guard()"
    )
    _x(
        """
        CREATE FUNCTION lms_lesson_pointer_guard() RETURNS trigger LANGUAGE plpgsql AS $$
        DECLARE
          st text;
        BEGIN
          IF NEW.published_revision_id IS NOT NULL
             AND (TG_OP = 'INSERT' OR NEW.published_revision_id IS DISTINCT FROM OLD.published_revision_id) THEN
            SELECT state INTO st FROM course_lesson_revisions WHERE id = NEW.published_revision_id;
            IF st IS DISTINCT FROM 'published' THEN
              RAISE EXCEPTION 'published_revision_id must reference a published revision'
                USING ERRCODE = 'check_violation';
            END IF;
          END IF;
          IF NEW.draft_revision_id IS NOT NULL
             AND (TG_OP = 'INSERT' OR NEW.draft_revision_id IS DISTINCT FROM OLD.draft_revision_id) THEN
            SELECT state INTO st FROM course_lesson_revisions WHERE id = NEW.draft_revision_id;
            IF st IS DISTINCT FROM 'draft' THEN
              RAISE EXCEPTION 'draft_revision_id must reference a draft revision'
                USING ERRCODE = 'check_violation';
            END IF;
          END IF;
          RETURN NEW;
        END
        $$
        """
    )
    _x(
        "CREATE TRIGGER trg_course_lessons_pointer_guard BEFORE INSERT OR UPDATE ON course_lessons "
        "FOR EACH ROW EXECUTE FUNCTION lms_lesson_pointer_guard()"
    )


def downgrade() -> None:
    for table in reversed(TABLES):
        _x(f"DROP TABLE IF EXISTS {table} CASCADE")
    for fn in (
        "lms_lesson_pointer_guard",
        "lms_resource_guard",
        "lms_revision_delete_guard",
        "lms_revision_guard",
    ):
        _x(f"DROP FUNCTION IF EXISTS {fn}()")
