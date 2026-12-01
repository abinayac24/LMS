"""Learning progress phase 1: last-accessed lesson tracking.

Revision ID: 0014
Revises: 0013

Additive migration, one tenant table (forced RLS, composite foreign keys, explicit grants):

* ``student_lesson_activity``: one row per (student, lesson) holding when the student last opened
  the lesson. It is deliberately separate from ``lesson_progress`` (completion), which is unchanged:
  opening a lesson never creates a completion. The row is created on first access and updated on
  later ones (``lms_app``: SELECT, INSERT, UPDATE; nothing is ever deleted by the application).
  Composite foreign keys keep a row inside its tenant and remove it with its lesson or student.

Downgrade drops the table (last-accessed history is lost; completion is untouched).
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0014"
down_revision: str | None = "0013"
branch_labels: None = None
depends_on: None = None


def _x(sql: str) -> None:
    op.execute(sa.text(sql))


def upgrade() -> None:
    _x(
        """
        CREATE TABLE student_lesson_activity (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          student_id uuid NOT NULL,
          lesson_id uuid NOT NULL,
          last_accessed_at timestamptz NOT NULL DEFAULT now(),
          created_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_student_lesson_activity_tenant_id_id UNIQUE (tenant_id, id),
          CONSTRAINT uq_student_lesson_activity_student_lesson UNIQUE (tenant_id, student_id, lesson_id),
          CONSTRAINT fk_student_lesson_activity_student FOREIGN KEY (tenant_id, student_id)
            REFERENCES student_profiles (tenant_id, id) ON DELETE CASCADE,
          CONSTRAINT fk_student_lesson_activity_lesson FOREIGN KEY (tenant_id, lesson_id)
            REFERENCES course_lessons (tenant_id, id) ON DELETE CASCADE
        )
        """
    )
    _x(
        "CREATE INDEX idx_student_lesson_activity_recent ON student_lesson_activity "
        "(tenant_id, student_id, last_accessed_at DESC)"
    )
    _x("CREATE INDEX idx_student_lesson_activity_lesson ON student_lesson_activity (tenant_id, lesson_id)")
    _x("ALTER TABLE student_lesson_activity ENABLE ROW LEVEL SECURITY")
    _x("ALTER TABLE student_lesson_activity FORCE ROW LEVEL SECURITY")
    _x(
        "CREATE POLICY tenant_isolation ON student_lesson_activity "
        "USING (tenant_id = app_tenant_id()) WITH CHECK (tenant_id = app_tenant_id())"
    )
    _x("REVOKE ALL ON student_lesson_activity FROM lms_app")
    _x("GRANT SELECT, INSERT, UPDATE ON student_lesson_activity TO lms_app")


def downgrade() -> None:
    _x("DROP TABLE IF EXISTS student_lesson_activity")
