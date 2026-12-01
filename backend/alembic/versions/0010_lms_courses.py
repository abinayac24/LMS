# ruff: noqa: S608  (migration SQL is built from frozen constants only, no user input)
"""Sprint 1A: LMS course management foundations (categories, courses, course instructors).

Revision ID: 0010
Revises: 0009

Additive migration introducing the LMS core course entities:

* ``course_categories``: Hierarchical categories per tenant with forced RLS and self-referencing FK.
* ``courses``: Core course entity with department/campus/category links, composite FKs, status lifecycle (draft, published, archived), and forced RLS.
* ``course_instructors``: Course instructor assignments per tenant with composite FKs and forced RLS.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0010"
down_revision: str | None = "0009"
branch_labels: None = None
depends_on: None = None

COURSE_STATUSES = "('draft', 'published', 'archived')"


def _x(sql: str) -> None:
    op.execute(sa.text(sql))


def upgrade() -> None:
    # ------------------------------------------------------------- 1. course_categories
    _x(
        """
        CREATE TABLE course_categories (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          name text NOT NULL,
          code text NOT NULL,
          description text,
          parent_id uuid,
          created_by uuid,
          updated_by uuid,
          version integer NOT NULL DEFAULT 1,
          created_at timestamptz NOT NULL DEFAULT now(),
          updated_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_course_categories_tenant_id_id UNIQUE (tenant_id, id),
          CONSTRAINT uq_course_categories_tenant_code UNIQUE (tenant_id, code),
          CONSTRAINT fk_course_categories_parent FOREIGN KEY (tenant_id, parent_id)
            REFERENCES course_categories (tenant_id, id) ON DELETE RESTRICT
        )
        """
    )
    _x(
        "CREATE TRIGGER trg_course_categories_updated_at BEFORE UPDATE ON course_categories "
        "FOR EACH ROW EXECUTE FUNCTION set_updated_at()"
    )
    _x("ALTER TABLE course_categories ENABLE ROW LEVEL SECURITY")
    _x("ALTER TABLE course_categories FORCE ROW LEVEL SECURITY")
    _x(
        "CREATE POLICY tenant_isolation ON course_categories "
        "USING (tenant_id = app_tenant_id()) WITH CHECK (tenant_id = app_tenant_id())"
    )
    _x("REVOKE ALL ON course_categories FROM lms_app")
    _x("GRANT SELECT, INSERT, UPDATE, DELETE ON course_categories TO lms_app")

    # ------------------------------------------------------------- 2. courses
    _x(
        f"""
        CREATE TABLE courses (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          title text NOT NULL,
          code text NOT NULL,
          summary text,
          description text,
          category_id uuid,
          department_id uuid,
          campus_id uuid,
          learning_objectives jsonb NOT NULL DEFAULT '[]'::jsonb,
          duration text,
          thumbnail_url text,
          status text NOT NULL DEFAULT 'draft',
          created_by uuid,
          updated_by uuid,
          version integer NOT NULL DEFAULT 1,
          created_at timestamptz NOT NULL DEFAULT now(),
          updated_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_courses_tenant_id_id UNIQUE (tenant_id, id),
          CONSTRAINT uq_courses_tenant_code UNIQUE (tenant_id, code),
          CONSTRAINT ck_courses_status CHECK (status IN {COURSE_STATUSES}),
          CONSTRAINT ck_courses_learning_objectives CHECK (jsonb_typeof(learning_objectives) = 'array'),
          CONSTRAINT fk_courses_category FOREIGN KEY (tenant_id, category_id)
            REFERENCES course_categories (tenant_id, id) ON DELETE RESTRICT,
          CONSTRAINT fk_courses_department FOREIGN KEY (tenant_id, department_id)
            REFERENCES departments (tenant_id, id) ON DELETE RESTRICT,
          CONSTRAINT fk_courses_campus FOREIGN KEY (tenant_id, campus_id)
            REFERENCES campuses (tenant_id, id) ON DELETE SET NULL
        )
        """
    )
    _x(
        "CREATE TRIGGER trg_courses_updated_at BEFORE UPDATE ON courses "
        "FOR EACH ROW EXECUTE FUNCTION set_updated_at()"
    )
    _x("ALTER TABLE courses ENABLE ROW LEVEL SECURITY")
    _x("ALTER TABLE courses FORCE ROW LEVEL SECURITY")
    _x(
        "CREATE POLICY tenant_isolation ON courses "
        "USING (tenant_id = app_tenant_id()) WITH CHECK (tenant_id = app_tenant_id())"
    )
    _x("REVOKE ALL ON courses FROM lms_app")
    _x("GRANT SELECT, INSERT, UPDATE, DELETE ON courses TO lms_app")

    _x("CREATE INDEX idx_courses_tenant_category ON courses (tenant_id, category_id)")
    _x("CREATE INDEX idx_courses_tenant_department ON courses (tenant_id, department_id)")
    _x("CREATE INDEX idx_courses_tenant_campus ON courses (tenant_id, campus_id)")
    _x("CREATE INDEX idx_courses_tenant_status ON courses (tenant_id, status)")

    # ------------------------------------------------------------- 3. course_instructors
    _x(
        """
        CREATE TABLE course_instructors (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          course_id uuid NOT NULL,
          user_id uuid NOT NULL REFERENCES users (id),
          is_primary boolean NOT NULL DEFAULT false,
          assigned_at timestamptz NOT NULL DEFAULT now(),
          created_by uuid,
          created_at timestamptz NOT NULL DEFAULT now(),
          updated_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_course_instructors_tenant_id_id UNIQUE (tenant_id, id),
          CONSTRAINT uq_course_instructors_course_user UNIQUE (tenant_id, course_id, user_id),
          CONSTRAINT fk_course_instructors_course FOREIGN KEY (tenant_id, course_id)
            REFERENCES courses (tenant_id, id) ON DELETE CASCADE
        )
        """
    )
    _x(
        "CREATE TRIGGER trg_course_instructors_updated_at BEFORE UPDATE ON course_instructors "
        "FOR EACH ROW EXECUTE FUNCTION set_updated_at()"
    )
    _x("ALTER TABLE course_instructors ENABLE ROW LEVEL SECURITY")
    _x("ALTER TABLE course_instructors FORCE ROW LEVEL SECURITY")
    _x(
        "CREATE POLICY tenant_isolation ON course_instructors "
        "USING (tenant_id = app_tenant_id()) WITH CHECK (tenant_id = app_tenant_id())"
    )
    _x("REVOKE ALL ON course_instructors FROM lms_app")
    _x("GRANT SELECT, INSERT, UPDATE, DELETE ON course_instructors TO lms_app")

    _x("CREATE INDEX idx_course_instructors_user ON course_instructors (tenant_id, user_id)")
    _x("CREATE INDEX idx_course_instructors_course ON course_instructors (tenant_id, course_id)")


def downgrade() -> None:
    _x("DROP TABLE IF EXISTS course_instructors CASCADE")
    _x("DROP TABLE IF EXISTS courses CASCADE")
    _x("DROP TABLE IF EXISTS course_categories CASCADE")
