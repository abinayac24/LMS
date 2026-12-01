"""Institution administration + people management tables.

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-13

* Every new tenant table: ``tenant_id``, ``UNIQUE (tenant_id, id)``, composite foreign keys,
  ENABLE + FORCE row-level security, updated_at trigger and explicit least-privilege grants
  for the runtime role ``lms_app`` (DELETE only where the workflow needs it).
* Hierarchy integrity is enforced by the database itself: an enrollment's batch must belong
  to its program and its section to its batch, through composite foreign keys over
  ``(tenant_id, id, parent_id)`` unique keys.
* ``scope_ancestry`` is a ``security_invoker`` view (RLS of the base tables still applies)
  that flattens campus -> department -> program -> batch -> section for the ABAC engine.
* ``tenants`` gets RLS (not forced; the owner role manages tenants) so the runtime role can
  update only the *current* tenant's profile columns.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


# (table, body, extra statements, grant_delete)
TABLES: list[tuple[str, str, list[str], bool]] = [
    (
        "campuses",
        """
        code text NOT NULL, name text NOT NULL, address text, city text,
        status text NOT NULL DEFAULT 'active',
        CONSTRAINT uq_campuses_tenant_code UNIQUE (tenant_id, code),
        CONSTRAINT ck_campuses_status CHECK (status IN ('active', 'inactive'))
        """,
        [],
        False,
    ),
    (
        "departments",
        """
        campus_id uuid NOT NULL, code text NOT NULL, name text NOT NULL,
        status text NOT NULL DEFAULT 'active',
        CONSTRAINT uq_departments_tenant_code UNIQUE (tenant_id, code),
        CONSTRAINT ck_departments_status CHECK (status IN ('active', 'inactive')),
        CONSTRAINT fk_departments_campus FOREIGN KEY (tenant_id, campus_id)
          REFERENCES campuses (tenant_id, id)
        """,
        ["CREATE INDEX ix_departments_tenant_campus ON departments (tenant_id, campus_id)"],
        False,
    ),
    (
        "programs",
        """
        department_id uuid NOT NULL, code text NOT NULL, name text NOT NULL,
        degree_level text NOT NULL DEFAULT 'undergraduate',
        duration_semesters integer NOT NULL DEFAULT 8,
        status text NOT NULL DEFAULT 'active',
        CONSTRAINT uq_programs_tenant_code UNIQUE (tenant_id, code),
        CONSTRAINT ck_programs_status CHECK (status IN ('active', 'inactive')),
        CONSTRAINT ck_programs_degree_level CHECK (degree_level IN
          ('certificate', 'diploma', 'undergraduate', 'postgraduate', 'doctorate')),
        CONSTRAINT ck_programs_duration CHECK (duration_semesters BETWEEN 1 AND 24),
        CONSTRAINT fk_programs_department FOREIGN KEY (tenant_id, department_id)
          REFERENCES departments (tenant_id, id)
        """,
        ["CREATE INDEX ix_programs_tenant_department ON programs (tenant_id, department_id)"],
        False,
    ),
    (
        "academic_years",
        """
        label text NOT NULL, start_date date NOT NULL, end_date date NOT NULL,
        is_current boolean NOT NULL DEFAULT false,
        status text NOT NULL DEFAULT 'active',
        CONSTRAINT uq_academic_years_tenant_label UNIQUE (tenant_id, label),
        CONSTRAINT ck_academic_years_status CHECK (status IN ('active', 'inactive')),
        CONSTRAINT ck_academic_years_dates CHECK (end_date > start_date)
        """,
        [
            "CREATE UNIQUE INDEX uq_academic_years_one_current "
            "ON academic_years (tenant_id) WHERE is_current"
        ],
        False,
    ),
    (
        "semesters",
        """
        academic_year_id uuid NOT NULL, number integer NOT NULL, name text NOT NULL,
        start_date date NOT NULL, end_date date NOT NULL,
        status text NOT NULL DEFAULT 'active',
        CONSTRAINT uq_semesters_tenant_year_number UNIQUE (tenant_id, academic_year_id, number),
        CONSTRAINT ck_semesters_status CHECK (status IN ('active', 'inactive')),
        CONSTRAINT ck_semesters_number CHECK (number BETWEEN 1 AND 24),
        CONSTRAINT ck_semesters_dates CHECK (end_date > start_date),
        CONSTRAINT fk_semesters_academic_year FOREIGN KEY (tenant_id, academic_year_id)
          REFERENCES academic_years (tenant_id, id)
        """,
        [],
        False,
    ),
    (
        "batches",
        """
        program_id uuid NOT NULL, academic_year_id uuid NOT NULL, name text NOT NULL,
        status text NOT NULL DEFAULT 'active',
        CONSTRAINT uq_batches_tenant_program_name UNIQUE (tenant_id, program_id, name),
        CONSTRAINT uq_batches_tenant_id_id_program UNIQUE (tenant_id, id, program_id),
        CONSTRAINT ck_batches_status CHECK (status IN ('active', 'inactive')),
        CONSTRAINT fk_batches_program FOREIGN KEY (tenant_id, program_id)
          REFERENCES programs (tenant_id, id),
        CONSTRAINT fk_batches_academic_year FOREIGN KEY (tenant_id, academic_year_id)
          REFERENCES academic_years (tenant_id, id)
        """,
        ["CREATE INDEX ix_batches_tenant_program ON batches (tenant_id, program_id)"],
        False,
    ),
    (
        "sections",
        """
        batch_id uuid NOT NULL, name text NOT NULL, capacity integer,
        status text NOT NULL DEFAULT 'active',
        CONSTRAINT uq_sections_tenant_batch_name UNIQUE (tenant_id, batch_id, name),
        CONSTRAINT uq_sections_tenant_id_id_batch UNIQUE (tenant_id, id, batch_id),
        CONSTRAINT ck_sections_status CHECK (status IN ('active', 'inactive')),
        CONSTRAINT ck_sections_capacity CHECK (capacity IS NULL OR capacity BETWEEN 1 AND 1000),
        CONSTRAINT fk_sections_batch FOREIGN KEY (tenant_id, batch_id)
          REFERENCES batches (tenant_id, id)
        """,
        ["CREATE INDEX ix_sections_tenant_batch ON sections (tenant_id, batch_id)"],
        False,
    ),
    (
        "calendar_events",
        """
        title text NOT NULL, event_type text NOT NULL DEFAULT 'event', description text,
        start_date date NOT NULL, end_date date NOT NULL,
        campus_id uuid, department_id uuid,
        status text NOT NULL DEFAULT 'active',
        CONSTRAINT ck_calendar_events_status CHECK (status IN ('active', 'inactive')),
        CONSTRAINT ck_calendar_events_type CHECK (event_type IN
          ('holiday', 'exam', 'event', 'deadline', 'other')),
        CONSTRAINT ck_calendar_events_dates CHECK (end_date >= start_date),
        CONSTRAINT fk_calendar_events_campus FOREIGN KEY (tenant_id, campus_id)
          REFERENCES campuses (tenant_id, id),
        CONSTRAINT fk_calendar_events_department FOREIGN KEY (tenant_id, department_id)
          REFERENCES departments (tenant_id, id)
        """,
        ["CREATE INDEX ix_calendar_events_tenant_start ON calendar_events (tenant_id, start_date)"],
        False,
    ),
    (
        "student_profiles",
        """
        user_id uuid NOT NULL, enrollment_no text NOT NULL, date_of_birth date, gender text,
        guardian_name text, guardian_phone text, address text,
        status text NOT NULL DEFAULT 'active',
        CONSTRAINT uq_student_profiles_tenant_enrollment_no UNIQUE (tenant_id, enrollment_no),
        CONSTRAINT uq_student_profiles_tenant_user UNIQUE (tenant_id, user_id),
        CONSTRAINT ck_student_profiles_status CHECK (status IN
          ('applied', 'active', 'on_leave', 'graduated', 'dropped', 'alumni')),
        CONSTRAINT ck_student_profiles_gender CHECK (gender IS NULL OR gender IN
          ('female', 'male', 'other', 'undisclosed')),
        CONSTRAINT fk_student_profiles_membership FOREIGN KEY (tenant_id, user_id)
          REFERENCES tenant_memberships (tenant_id, user_id)
        """,
        [],
        False,
    ),
    (
        "student_enrollments",
        """
        student_id uuid NOT NULL, program_id uuid NOT NULL, academic_year_id uuid NOT NULL,
        batch_id uuid NOT NULL, section_id uuid, semester_id uuid,
        status text NOT NULL DEFAULT 'draft', started_on date, ended_on date,
        CONSTRAINT ck_student_enrollments_status CHECK (status IN
          ('draft', 'active', 'completed', 'withdrawn')),
        CONSTRAINT ck_student_enrollments_dates CHECK (
          ended_on IS NULL OR started_on IS NULL OR ended_on >= started_on),
        CONSTRAINT fk_student_enrollments_student FOREIGN KEY (tenant_id, student_id)
          REFERENCES student_profiles (tenant_id, id),
        CONSTRAINT fk_student_enrollments_program FOREIGN KEY (tenant_id, program_id)
          REFERENCES programs (tenant_id, id),
        CONSTRAINT fk_student_enrollments_academic_year FOREIGN KEY (tenant_id, academic_year_id)
          REFERENCES academic_years (tenant_id, id),
        CONSTRAINT fk_student_enrollments_semester FOREIGN KEY (tenant_id, semester_id)
          REFERENCES semesters (tenant_id, id),
        CONSTRAINT fk_student_enrollments_batch_program FOREIGN KEY (tenant_id, batch_id, program_id)
          REFERENCES batches (tenant_id, id, program_id),
        CONSTRAINT fk_student_enrollments_section_batch FOREIGN KEY (tenant_id, section_id, batch_id)
          REFERENCES sections (tenant_id, id, batch_id)
        """,
        [
            "CREATE UNIQUE INDEX uq_student_enrollments_one_active "
            "ON student_enrollments (tenant_id, student_id) WHERE status = 'active'",
            "CREATE INDEX ix_student_enrollments_tenant_student "
            "ON student_enrollments (tenant_id, student_id)",
            "CREATE INDEX ix_student_enrollments_tenant_batch ON student_enrollments (tenant_id, batch_id)",
            "CREATE INDEX ix_student_enrollments_tenant_section "
            "ON student_enrollments (tenant_id, section_id) WHERE section_id IS NOT NULL",
        ],
        False,
    ),
    (
        "student_documents",
        """
        student_id uuid NOT NULL, doc_type text NOT NULL DEFAULT 'other', title text NOT NULL,
        reference text, status text NOT NULL DEFAULT 'pending', verified_by uuid, notes text,
        CONSTRAINT ck_student_documents_type CHECK (doc_type IN
          ('id_proof', 'transcript', 'certificate', 'photo', 'other')),
        CONSTRAINT ck_student_documents_status CHECK (status IN ('pending', 'verified', 'rejected')),
        CONSTRAINT fk_student_documents_student FOREIGN KEY (tenant_id, student_id)
          REFERENCES student_profiles (tenant_id, id)
        """,
        [
            "CREATE INDEX ix_student_documents_tenant_student ON student_documents (tenant_id, student_id)"
        ],
        False,
    ),
    (
        "faculty_profiles",
        """
        user_id uuid NOT NULL, employee_no text NOT NULL, department_id uuid NOT NULL,
        designation text, qualifications text, status text NOT NULL DEFAULT 'active',
        CONSTRAINT uq_faculty_profiles_tenant_employee_no UNIQUE (tenant_id, employee_no),
        CONSTRAINT uq_faculty_profiles_tenant_user UNIQUE (tenant_id, user_id),
        CONSTRAINT ck_faculty_profiles_status CHECK (status IN ('active', 'inactive')),
        CONSTRAINT fk_faculty_profiles_membership FOREIGN KEY (tenant_id, user_id)
          REFERENCES tenant_memberships (tenant_id, user_id),
        CONSTRAINT fk_faculty_profiles_department FOREIGN KEY (tenant_id, department_id)
          REFERENCES departments (tenant_id, id)
        """,
        [
            "CREATE INDEX ix_faculty_profiles_tenant_department ON faculty_profiles (tenant_id, department_id)"
        ],
        False,
    ),
    (
        "trainer_profiles",
        """
        user_id uuid NOT NULL, employee_no text NOT NULL, specialization text,
        trainer_type text NOT NULL DEFAULT 'internal', status text NOT NULL DEFAULT 'active',
        CONSTRAINT uq_trainer_profiles_tenant_employee_no UNIQUE (tenant_id, employee_no),
        CONSTRAINT uq_trainer_profiles_tenant_user UNIQUE (tenant_id, user_id),
        CONSTRAINT ck_trainer_profiles_status CHECK (status IN ('active', 'inactive')),
        CONSTRAINT ck_trainer_profiles_type CHECK (trainer_type IN ('internal', 'external')),
        CONSTRAINT fk_trainer_profiles_membership FOREIGN KEY (tenant_id, user_id)
          REFERENCES tenant_memberships (tenant_id, user_id)
        """,
        [],
        False,
    ),
    (
        "staff_profiles",
        """
        user_id uuid NOT NULL, employee_no text, designation text, department_id uuid,
        CONSTRAINT uq_staff_profiles_tenant_user UNIQUE (tenant_id, user_id),
        CONSTRAINT fk_staff_profiles_membership FOREIGN KEY (tenant_id, user_id)
          REFERENCES tenant_memberships (tenant_id, user_id),
        CONSTRAINT fk_staff_profiles_department FOREIGN KEY (tenant_id, department_id)
          REFERENCES departments (tenant_id, id)
        """,
        [],
        False,
    ),
    (
        "faculty_assignments",
        """
        faculty_id uuid NOT NULL, section_id uuid NOT NULL,
        subject_label text NOT NULL DEFAULT '', assignment_role text NOT NULL DEFAULT 'instructor',
        CONSTRAINT uq_faculty_assignments_unique UNIQUE (tenant_id, faculty_id, section_id, subject_label),
        CONSTRAINT ck_faculty_assignments_role CHECK (assignment_role IN ('instructor', 'assistant')),
        CONSTRAINT fk_faculty_assignments_faculty FOREIGN KEY (tenant_id, faculty_id)
          REFERENCES faculty_profiles (tenant_id, id),
        CONSTRAINT fk_faculty_assignments_section FOREIGN KEY (tenant_id, section_id)
          REFERENCES sections (tenant_id, id)
        """,
        [
            "CREATE INDEX ix_faculty_assignments_tenant_faculty ON faculty_assignments (tenant_id, faculty_id)",
            "CREATE INDEX ix_faculty_assignments_tenant_section ON faculty_assignments (tenant_id, section_id)",
        ],
        True,
    ),
    (
        "trainer_assignments",
        """
        trainer_id uuid NOT NULL, batch_id uuid, section_id uuid, focus_label text NOT NULL DEFAULT '',
        CONSTRAINT ck_trainer_assignments_target CHECK (
          (batch_id IS NOT NULL)::int + (section_id IS NOT NULL)::int = 1),
        CONSTRAINT fk_trainer_assignments_trainer FOREIGN KEY (tenant_id, trainer_id)
          REFERENCES trainer_profiles (tenant_id, id),
        CONSTRAINT fk_trainer_assignments_batch FOREIGN KEY (tenant_id, batch_id)
          REFERENCES batches (tenant_id, id),
        CONSTRAINT fk_trainer_assignments_section FOREIGN KEY (tenant_id, section_id)
          REFERENCES sections (tenant_id, id)
        """,
        [
            "CREATE UNIQUE INDEX uq_trainer_assignments_batch "
            "ON trainer_assignments (tenant_id, trainer_id, batch_id) WHERE batch_id IS NOT NULL",
            "CREATE UNIQUE INDEX uq_trainer_assignments_section "
            "ON trainer_assignments (tenant_id, trainer_id, section_id) WHERE section_id IS NOT NULL",
        ],
        True,
    ),
    (
        "import_jobs",
        """
        import_type text NOT NULL, status text NOT NULL, total_rows integer NOT NULL DEFAULT 0,
        valid_rows integer NOT NULL DEFAULT 0, error_rows integer NOT NULL DEFAULT 0,
        summary jsonb NOT NULL DEFAULT '{}'::jsonb, created_by uuid,
        CONSTRAINT ck_import_jobs_type CHECK (import_type IN ('students', 'faculty')),
        CONSTRAINT ck_import_jobs_status CHECK (status IN ('validated', 'committed', 'rejected'))
        """,
        ["CREATE INDEX ix_import_jobs_tenant_created ON import_jobs (tenant_id, created_at DESC)"],
        False,
    ),
]

SCOPE_VIEW = """
CREATE VIEW scope_ancestry WITH (security_invoker = true) AS
  SELECT c.tenant_id, 'campus'::text AS kind, c.id,
         c.id AS campus_id, NULL::uuid AS department_id, NULL::uuid AS program_id,
         NULL::uuid AS batch_id, NULL::uuid AS section_id
    FROM campuses c
  UNION ALL
  SELECT d.tenant_id, 'department', d.id, d.campus_id, d.id, NULL::uuid, NULL::uuid, NULL::uuid
    FROM departments d
  UNION ALL
  SELECT p.tenant_id, 'program', p.id, d.campus_id, d.id, p.id, NULL::uuid, NULL::uuid
    FROM programs p JOIN departments d ON d.tenant_id = p.tenant_id AND d.id = p.department_id
  UNION ALL
  SELECT b.tenant_id, 'batch', b.id, d.campus_id, d.id, p.id, b.id, NULL::uuid
    FROM batches b
    JOIN programs p ON p.tenant_id = b.tenant_id AND p.id = b.program_id
    JOIN departments d ON d.tenant_id = p.tenant_id AND d.id = p.department_id
  UNION ALL
  SELECT s.tenant_id, 'section', s.id, d.campus_id, d.id, p.id, b.id, s.id
    FROM sections s
    JOIN batches b ON b.tenant_id = s.tenant_id AND b.id = s.batch_id
    JOIN programs p ON p.tenant_id = b.tenant_id AND p.id = b.program_id
    JOIN departments d ON d.tenant_id = p.tenant_id AND d.id = p.department_id
  UNION ALL
  SELECT sp.tenant_id, 'student', sp.id, d.campus_id, d.id, p.id, b.id, e.section_id
    FROM student_profiles sp
    LEFT JOIN student_enrollments e
      ON e.tenant_id = sp.tenant_id AND e.student_id = sp.id AND e.status = 'active'
    LEFT JOIN batches b ON b.tenant_id = e.tenant_id AND b.id = e.batch_id
    LEFT JOIN programs p ON p.tenant_id = e.tenant_id AND p.id = e.program_id
    LEFT JOIN departments d ON d.tenant_id = p.tenant_id AND d.id = p.department_id
  UNION ALL
  SELECT f.tenant_id, 'faculty', f.id, d.campus_id, d.id, NULL::uuid, NULL::uuid, NULL::uuid
    FROM faculty_profiles f JOIN departments d ON d.tenant_id = f.tenant_id AND d.id = f.department_id
"""


def upgrade() -> None:
    for name, body, extra, grant_delete in TABLES:
        op.execute(
            sa.text(
                f"""
                CREATE TABLE {name} (
                  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
                  tenant_id uuid NOT NULL REFERENCES tenants (id),
                  {body},
                  created_at timestamptz NOT NULL DEFAULT now(),
                  updated_at timestamptz NOT NULL DEFAULT now(),
                  CONSTRAINT uq_{name}_tenant_id_id UNIQUE (tenant_id, id)
                )
                """
            )
        )
        for stmt in extra:
            op.execute(sa.text(stmt))
        op.execute(
            sa.text(
                f"CREATE TRIGGER trg_{name}_updated_at BEFORE UPDATE ON {name} "
                "FOR EACH ROW EXECUTE FUNCTION set_updated_at()"
            )
        )
        op.execute(sa.text(f"ALTER TABLE {name} ENABLE ROW LEVEL SECURITY"))
        op.execute(sa.text(f"ALTER TABLE {name} FORCE ROW LEVEL SECURITY"))
        op.execute(
            sa.text(
                f"CREATE POLICY tenant_isolation ON {name} "
                "USING (tenant_id = app_tenant_id()) WITH CHECK (tenant_id = app_tenant_id())"
            )
        )
        privileges = "SELECT, INSERT, UPDATE" + (", DELETE" if grant_delete else "")
        op.execute(sa.text(f"REVOKE ALL ON {name} FROM lms_app"))
        op.execute(sa.text(f"GRANT {privileges} ON {name} TO lms_app"))

    op.execute(sa.text(SCOPE_VIEW))
    op.execute(sa.text("REVOKE ALL ON scope_ancestry FROM lms_app"))
    op.execute(sa.text("GRANT SELECT ON scope_ancestry TO lms_app"))

    # Institution profile: lms_app may update only descriptive columns of the CURRENT tenant.
    op.execute(sa.text("ALTER TABLE tenants ENABLE ROW LEVEL SECURITY"))
    op.execute(sa.text("CREATE POLICY tenants_read ON tenants FOR SELECT USING (true)"))
    op.execute(
        sa.text(
            "CREATE POLICY tenants_update_own ON tenants FOR UPDATE "
            "USING (id = app_tenant_id()) WITH CHECK (id = app_tenant_id())"
        )
    )
    op.execute(
        sa.text("GRANT UPDATE (name, type, timezone, settings, branding) ON tenants TO lms_app")
    )


def downgrade() -> None:
    op.execute(
        sa.text("REVOKE UPDATE (name, type, timezone, settings, branding) ON tenants FROM lms_app")
    )
    op.execute(sa.text("DROP POLICY IF EXISTS tenants_update_own ON tenants"))
    op.execute(sa.text("DROP POLICY IF EXISTS tenants_read ON tenants"))
    op.execute(sa.text("ALTER TABLE tenants DISABLE ROW LEVEL SECURITY"))
    op.execute(sa.text("DROP VIEW IF EXISTS scope_ancestry"))
    for name, *_ in reversed(TABLES):
        op.execute(sa.text(f"DROP TABLE IF EXISTS {name} CASCADE"))
