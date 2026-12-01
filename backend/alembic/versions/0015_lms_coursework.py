"""Phase 3: assignments and submissions (course work).

Revision ID: 0015
Revises: 0014

Additive migration, four tenant tables (forced RLS, composite foreign keys, explicit grants):

* ``assignments``: staff-authored coursework of ONE course (draft -> published). Who may see it is
  NOT stored here: it is the course audience (``course_assignments`` batches/sections + enrolment),
  exactly like lessons. ``lms_app``: SELECT, INSERT, UPDATE, DELETE (only drafts are deleted).
* ``assignment_resources``: reference files of an assignment (``content_files`` of the same
  course, uploaded with the existing upload infrastructure). SELECT, INSERT, DELETE (the set is
  replaced as a whole).
* ``assignment_submissions``: one row per ATTEMPT of a student (``attempt_no``). Evaluation (marks,
  feedback, status) lives on the attempt it grades. Never deleted by the application:
  SELECT, INSERT, UPDATE.
* ``assignment_submission_files``: files of a submission (``content_files``); a file can belong to
  one submission only. SELECT, INSERT.

Downgrade drops the four tables (all assignments and submissions are lost; the uploaded files stay
in ``content_files`` and in object storage).
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0015"
down_revision: str | None = "0014"
branch_labels: None = None
depends_on: None = None


def _x(sql: str) -> None:
    op.execute(sa.text(sql))


def _secure(table: str, grants: str, updated_at: bool = False) -> None:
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
        """
        CREATE TABLE assignments (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          course_id uuid NOT NULL,
          title text NOT NULL,
          instructions text NOT NULL DEFAULT '',
          max_marks numeric(7,2) NOT NULL,
          due_at timestamptz,
          allow_text boolean NOT NULL DEFAULT true,
          allow_file boolean NOT NULL DEFAULT true,
          allow_late boolean NOT NULL DEFAULT false,
          allow_resubmission boolean NOT NULL DEFAULT false,
          status text NOT NULL DEFAULT 'draft',
          published_at timestamptz,
          created_by uuid,
          updated_by uuid,
          version integer NOT NULL DEFAULT 1,
          created_at timestamptz NOT NULL DEFAULT now(),
          updated_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_assignments_tenant_id_id UNIQUE (tenant_id, id),
          CONSTRAINT ck_assignments_status CHECK (status IN ('draft', 'published')),
          CONSTRAINT ck_assignments_max_marks CHECK (max_marks > 0),
          CONSTRAINT ck_assignments_submission_type CHECK (allow_text OR allow_file),
          CONSTRAINT fk_assignments_course FOREIGN KEY (tenant_id, course_id)
            REFERENCES courses (tenant_id, id) ON DELETE CASCADE
        )
        """
    )
    _x("CREATE INDEX idx_assignments_course ON assignments (tenant_id, course_id, status)")
    _secure("assignments", "SELECT, INSERT, UPDATE, DELETE", updated_at=True)

    _x(
        """
        CREATE TABLE assignment_resources (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          assignment_id uuid NOT NULL,
          file_id uuid NOT NULL,
          position integer NOT NULL DEFAULT 1,
          created_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_assignment_resources_tenant_id_id UNIQUE (tenant_id, id),
          CONSTRAINT uq_assignment_resources_file UNIQUE (tenant_id, assignment_id, file_id),
          CONSTRAINT fk_assignment_resources_assignment FOREIGN KEY (tenant_id, assignment_id)
            REFERENCES assignments (tenant_id, id) ON DELETE CASCADE,
          CONSTRAINT fk_assignment_resources_file FOREIGN KEY (tenant_id, file_id)
            REFERENCES content_files (tenant_id, id)
        )
        """
    )
    _x("CREATE INDEX idx_assignment_resources_file ON assignment_resources (tenant_id, file_id)")
    _secure("assignment_resources", "SELECT, INSERT, DELETE")

    _x(
        """
        CREATE TABLE assignment_submissions (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          assignment_id uuid NOT NULL,
          student_id uuid NOT NULL,
          attempt_no integer NOT NULL,
          text_response text,
          is_late boolean NOT NULL DEFAULT false,
          status text NOT NULL DEFAULT 'submitted',
          submitted_at timestamptz NOT NULL DEFAULT now(),
          marks numeric(7,2),
          feedback text,
          reviewed_by uuid,
          reviewed_at timestamptz,
          evaluated_by uuid,
          evaluated_at timestamptz,
          created_at timestamptz NOT NULL DEFAULT now(),
          updated_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_assignment_submissions_tenant_id_id UNIQUE (tenant_id, id),
          CONSTRAINT uq_assignment_submissions_attempt
            UNIQUE (tenant_id, assignment_id, student_id, attempt_no),
          CONSTRAINT ck_assignment_submissions_status
            CHECK (status IN ('submitted', 'under_review', 'evaluated')),
          CONSTRAINT ck_assignment_submissions_marks CHECK (marks IS NULL OR marks >= 0),
          CONSTRAINT ck_assignment_submissions_attempt CHECK (attempt_no >= 1),
          CONSTRAINT fk_assignment_submissions_assignment FOREIGN KEY (tenant_id, assignment_id)
            REFERENCES assignments (tenant_id, id) ON DELETE CASCADE,
          CONSTRAINT fk_assignment_submissions_student FOREIGN KEY (tenant_id, student_id)
            REFERENCES student_profiles (tenant_id, id) ON DELETE CASCADE
        )
        """
    )
    _x(
        "CREATE INDEX idx_assignment_submissions_student ON assignment_submissions "
        "(tenant_id, student_id, assignment_id)"
    )
    _secure("assignment_submissions", "SELECT, INSERT, UPDATE", updated_at=True)

    _x(
        """
        CREATE TABLE assignment_submission_files (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          submission_id uuid NOT NULL,
          file_id uuid NOT NULL,
          position integer NOT NULL DEFAULT 1,
          created_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_assignment_submission_files_tenant_id_id UNIQUE (tenant_id, id),
          CONSTRAINT uq_assignment_submission_files_file UNIQUE (tenant_id, file_id),
          CONSTRAINT fk_assignment_submission_files_submission FOREIGN KEY (tenant_id, submission_id)
            REFERENCES assignment_submissions (tenant_id, id) ON DELETE CASCADE,
          CONSTRAINT fk_assignment_submission_files_file FOREIGN KEY (tenant_id, file_id)
            REFERENCES content_files (tenant_id, id)
        )
        """
    )
    _x(
        "CREATE INDEX idx_assignment_submission_files_submission ON assignment_submission_files "
        "(tenant_id, submission_id)"
    )
    _secure("assignment_submission_files", "SELECT, INSERT")


def downgrade() -> None:
    # Assignments and submissions are lost; uploaded files remain in content_files / storage.
    _x("DROP TABLE IF EXISTS assignment_submission_files")
    _x("DROP TABLE IF EXISTS assignment_submissions")
    _x("DROP TABLE IF EXISTS assignment_resources")
    _x("DROP TABLE IF EXISTS assignments")
