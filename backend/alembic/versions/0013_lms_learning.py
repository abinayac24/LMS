"""Sprint 1D: student learning portal (course assignments and lesson progress).

Revision ID: 0013
Revises: 0012

Additive migration, two tenant tables (forced RLS, composite foreign keys, explicit grants):

* ``course_assignments``: which students may see a course. A row assigns a course to ONE batch or ONE
  section (exactly one of the two columns is set). A student sees a published course when they hold an
  ACTIVE enrolment in an assigned batch, or in an assigned section. Composite foreign keys keep a row
  inside its own tenant; deleting the course, batch or section removes its assignments (they are
  metadata, not history). ``lms_app`` can SELECT, INSERT and DELETE (assignments are replaced as a set).
* ``lesson_progress``: one row per (student, lesson) once the student marks the lesson complete;
  "undo" deletes the row. Progress belongs to the LESSON, not to a revision, so republishing a lesson
  does not reset anyone. Removing a lesson (or the student profile) removes the row.

No existing table or row is changed. Downgrade drops both tables (assignments and progress are lost).
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0013"
down_revision: str | None = "0012"
branch_labels: None = None
depends_on: None = None


def _x(sql: str) -> None:
    op.execute(sa.text(sql))


def _secure(table: str, grants: str) -> None:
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
        CREATE TABLE course_assignments (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          course_id uuid NOT NULL,
          batch_id uuid,
          section_id uuid,
          created_by uuid,
          created_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_course_assignments_tenant_id_id UNIQUE (tenant_id, id),
          CONSTRAINT ck_course_assignments_one_target CHECK (
            (batch_id IS NOT NULL AND section_id IS NULL)
            OR (batch_id IS NULL AND section_id IS NOT NULL)
          ),
          CONSTRAINT fk_course_assignments_course FOREIGN KEY (tenant_id, course_id)
            REFERENCES courses (tenant_id, id) ON DELETE CASCADE,
          CONSTRAINT fk_course_assignments_batch FOREIGN KEY (tenant_id, batch_id)
            REFERENCES batches (tenant_id, id) ON DELETE CASCADE,
          CONSTRAINT fk_course_assignments_section FOREIGN KEY (tenant_id, section_id)
            REFERENCES sections (tenant_id, id) ON DELETE CASCADE
        )
        """
    )
    _x(
        "CREATE UNIQUE INDEX uq_course_assignments_batch ON course_assignments "
        "(tenant_id, course_id, batch_id) WHERE batch_id IS NOT NULL"
    )
    _x(
        "CREATE UNIQUE INDEX uq_course_assignments_section ON course_assignments "
        "(tenant_id, course_id, section_id) WHERE section_id IS NOT NULL"
    )
    _x(
        "CREATE INDEX idx_course_assignments_batch ON course_assignments (tenant_id, batch_id) "
        "WHERE batch_id IS NOT NULL"
    )
    _x(
        "CREATE INDEX idx_course_assignments_section ON course_assignments (tenant_id, section_id) "
        "WHERE section_id IS NOT NULL"
    )
    _secure("course_assignments", "SELECT, INSERT, DELETE")

    _x(
        """
        CREATE TABLE lesson_progress (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          lesson_id uuid NOT NULL,
          student_id uuid NOT NULL,
          completed_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_lesson_progress_tenant_id_id UNIQUE (tenant_id, id),
          CONSTRAINT uq_lesson_progress_student_lesson UNIQUE (tenant_id, student_id, lesson_id),
          CONSTRAINT fk_lesson_progress_lesson FOREIGN KEY (tenant_id, lesson_id)
            REFERENCES course_lessons (tenant_id, id) ON DELETE CASCADE,
          CONSTRAINT fk_lesson_progress_student FOREIGN KEY (tenant_id, student_id)
            REFERENCES student_profiles (tenant_id, id) ON DELETE CASCADE
        )
        """
    )
    _x("CREATE INDEX idx_lesson_progress_lesson ON lesson_progress (tenant_id, lesson_id)")
    _secure("lesson_progress", "SELECT, INSERT, DELETE")


def downgrade() -> None:
    # Assignments and progress are lost. Nothing else references these tables.
    _x("DROP TABLE IF EXISTS lesson_progress")
    _x("DROP TABLE IF EXISTS course_assignments")
