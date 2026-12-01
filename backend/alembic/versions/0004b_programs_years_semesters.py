# ruff: noqa: S608  (migration SQL is built from frozen constants only, no user input)
"""Sprint 2: qualification catalogue, richer programs, program-campus availability, academic
year / semester lifecycle.

Revision ID: 0004b
Revises: 0004a

Additive and data-preserving:

* ``qualifications``: institution-managed catalogue, seeded with default options per tenant.
* ``programs``: qualification (FK), duration value/unit, delivery mode, description, effective
  dates and an optional default campus. Existing programs map ``degree_level`` to the generic
  default qualification of that level.
* ``program_campuses``: association (PK ``tenant_id, program_id, campus_id``). Backfilled from
  each program's department campus, so every existing program keeps its current availability.
* ``academic_years``: ``code``, ``institution_id``, ``calendar_key`` (always ``'default'`` for now:
  the hook for a future parallel-calendar setting; overlap and "one current year" are scoped by it)
  and the draft / scheduled / active / closed lifecycle. Old ``inactive`` rows become ``closed``.
* ``semesters``: ``code``, registration/examination windows and the same lifecycle.
* Actor columns and ``version`` on all of the above.

Overlap rejection for years/semesters is a transactional application check (advisory lock), not a
DB exclusion constraint, so legacy data with overlaps cannot make this migration fail.
The migration role is subject to FORCE RLS, so backfills switch FORCE off for the tables they
touch and switch it back on before the migration ends.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0004b"
down_revision: str | None = "0004a"
branch_labels: None = None
depends_on: None = None

LEVELS = "('certificate', 'diploma', 'undergraduate', 'postgraduate', 'doctorate')"
LIFECYCLE = "('draft', 'scheduled', 'active', 'closed')"

# (code, name, level): frozen copy of the defaults at the time of this migration.
DEFAULT_QUALIFICATIONS: list[tuple[str, str, str]] = [
    ("CERT", "Certificate", "certificate"),
    ("DIP", "Diploma", "diploma"),
    ("BACHELOR", "Bachelor's degree", "undergraduate"),
    ("BTECH", "B.Tech", "undergraduate"),
    ("BE", "B.E.", "undergraduate"),
    ("BSC", "B.Sc", "undergraduate"),
    ("BA", "B.A.", "undergraduate"),
    ("BCOM", "B.Com", "undergraduate"),
    ("BBA", "BBA", "undergraduate"),
    ("BCA", "BCA", "undergraduate"),
    ("MASTER", "Master's degree", "postgraduate"),
    ("MTECH", "M.Tech", "postgraduate"),
    ("ME", "M.E.", "postgraduate"),
    ("MSC", "M.Sc", "postgraduate"),
    ("MA", "M.A.", "postgraduate"),
    ("MCOM", "M.Com", "postgraduate"),
    ("MBA", "MBA", "postgraduate"),
    ("MCA", "MCA", "postgraduate"),
    ("PHD", "Ph.D.", "doctorate"),
]
LEVEL_FALLBACK = {
    "certificate": "CERT",
    "diploma": "DIP",
    "undergraduate": "BACHELOR",
    "postgraduate": "MASTER",
    "doctorate": "PHD",
}


def _x(sql: str) -> None:
    op.execute(sa.text(sql))


def _no_force(*tables: str) -> None:
    for t in tables:
        _x(f"ALTER TABLE {t} NO FORCE ROW LEVEL SECURITY")


def _force(*tables: str) -> None:
    for t in tables:
        _x(f"ALTER TABLE {t} FORCE ROW LEVEL SECURITY")


def _rls(table: str, grants: str = "SELECT, INSERT, UPDATE") -> None:
    _x(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
    _x(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
    _x(
        f"CREATE POLICY tenant_isolation ON {table} "
        "USING (tenant_id = app_tenant_id()) WITH CHECK (tenant_id = app_tenant_id())"
    )
    _x(f"REVOKE ALL ON {table} FROM lms_app")
    _x(f"GRANT {grants} ON {table} TO lms_app")


def upgrade() -> None:
    # ------------------------------------------------------------ qualifications
    _x(
        f"""
        CREATE TABLE qualifications (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          code text NOT NULL,
          name text NOT NULL,
          level text NOT NULL,
          is_default boolean NOT NULL DEFAULT false,
          status text NOT NULL DEFAULT 'active',
          created_by uuid, updated_by uuid,
          version integer NOT NULL DEFAULT 1,
          created_at timestamptz NOT NULL DEFAULT now(),
          updated_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_qualifications_tenant_id_id UNIQUE (tenant_id, id),
          CONSTRAINT uq_qualifications_tenant_code UNIQUE (tenant_id, code),
          CONSTRAINT uq_qualifications_tenant_name UNIQUE (tenant_id, name),
          CONSTRAINT ck_qualifications_level CHECK (level IN {LEVELS}),
          CONSTRAINT ck_qualifications_status CHECK (status IN ('active', 'inactive'))
        )
        """
    )
    _x(
        "CREATE TRIGGER trg_qualifications_updated_at BEFORE UPDATE ON qualifications "
        "FOR EACH ROW EXECUTE FUNCTION set_updated_at()"
    )
    _rls("qualifications")
    _no_force("qualifications")
    values = ", ".join(
        "('{}', '{}', '{}')".format(c, n.replace("'", "''"), lv)
        for c, n, lv in DEFAULT_QUALIFICATIONS
    )
    _x(
        "INSERT INTO qualifications (tenant_id, code, name, level, is_default) "
        f"SELECT t.id, d.code, d.name, d.level, true FROM tenants t "
        f"CROSS JOIN (VALUES {values}) AS d (code, name, level)"  # noqa: S608 - constants
    )
    _force("qualifications")

    # ------------------------------------------------------------------ programs
    _x(
        """
        ALTER TABLE programs
          ADD COLUMN qualification_id uuid,
          ADD COLUMN duration_value numeric(6, 2),
          ADD COLUMN duration_unit text,
          ADD COLUMN delivery_mode text NOT NULL DEFAULT 'on_campus',
          ADD COLUMN description text,
          ADD COLUMN effective_start_date date,
          ADD COLUMN effective_end_date date,
          ADD COLUMN default_campus_id uuid,
          ADD COLUMN created_by uuid,
          ADD COLUMN updated_by uuid,
          ADD COLUMN version integer NOT NULL DEFAULT 1
        """
    )
    _no_force("programs", "qualifications", "departments")
    fallback = " ".join(f"WHEN '{lv}' THEN '{code}'" for lv, code in LEVEL_FALLBACK.items())
    _x(
        "UPDATE programs p SET "
        "qualification_id = (SELECT q.id FROM qualifications q WHERE q.tenant_id = p.tenant_id "
        f"AND q.code = CASE p.degree_level {fallback} END), "  # noqa: S608 - constants
        "duration_value = p.duration_semesters, duration_unit = 'semesters', "
        "default_campus_id = (SELECT d.campus_id FROM departments d "
        "WHERE d.tenant_id = p.tenant_id AND d.id = p.department_id)"
    )
    _force("programs", "qualifications", "departments")
    _x("ALTER TABLE programs ALTER COLUMN qualification_id SET NOT NULL")
    _x(
        "ALTER TABLE programs ADD CONSTRAINT fk_programs_qualification "
        "FOREIGN KEY (tenant_id, qualification_id) REFERENCES qualifications (tenant_id, id)"
    )
    _x(
        "ALTER TABLE programs ADD CONSTRAINT fk_programs_default_campus "
        "FOREIGN KEY (tenant_id, default_campus_id) REFERENCES campuses (tenant_id, id)"
    )
    _x(
        "ALTER TABLE programs ADD CONSTRAINT ck_programs_duration_unit "
        "CHECK (duration_unit IS NULL OR duration_unit IN ('years', 'months', 'semesters'))"
    )
    _x(
        "ALTER TABLE programs ADD CONSTRAINT ck_programs_duration_value "
        "CHECK (duration_value IS NULL OR duration_value > 0)"
    )
    _x(
        "ALTER TABLE programs ADD CONSTRAINT ck_programs_delivery_mode "
        "CHECK (delivery_mode IN ('on_campus', 'online', 'hybrid'))"
    )
    _x(
        "ALTER TABLE programs ADD CONSTRAINT ck_programs_effective_dates "
        "CHECK (effective_end_date IS NULL OR effective_start_date IS NULL "
        "OR effective_end_date > effective_start_date)"
    )
    _x("CREATE INDEX ix_programs_tenant_qualification ON programs (tenant_id, qualification_id)")
    _x("CREATE INDEX ix_programs_tenant_status ON programs (tenant_id, status)")

    # ------------------------------------------------------------ program_campuses
    _x(
        """
        CREATE TABLE program_campuses (
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          program_id uuid NOT NULL,
          campus_id uuid NOT NULL,
          status text NOT NULL DEFAULT 'active',
          created_by uuid,
          created_at timestamptz NOT NULL DEFAULT now(),
          updated_at timestamptz NOT NULL DEFAULT now(),
          PRIMARY KEY (tenant_id, program_id, campus_id),
          CONSTRAINT ck_program_campuses_status CHECK (status IN ('active', 'inactive')),
          CONSTRAINT fk_program_campuses_program FOREIGN KEY (tenant_id, program_id)
            REFERENCES programs (tenant_id, id),
          CONSTRAINT fk_program_campuses_campus FOREIGN KEY (tenant_id, campus_id)
            REFERENCES campuses (tenant_id, id)
        )
        """
    )
    _x(
        "CREATE TRIGGER trg_program_campuses_updated_at BEFORE UPDATE ON program_campuses "
        "FOR EACH ROW EXECUTE FUNCTION set_updated_at()"
    )
    _x("CREATE INDEX ix_program_campuses_tenant_campus ON program_campuses (tenant_id, campus_id)")
    _rls("program_campuses")
    _no_force("program_campuses", "programs")
    _x(
        "INSERT INTO program_campuses (tenant_id, program_id, campus_id) "
        "SELECT p.tenant_id, p.id, p.default_campus_id FROM programs p "
        "WHERE p.default_campus_id IS NOT NULL"
    )
    _force("program_campuses", "programs")

    # ------------------------------------------------------------- academic_years
    _x(
        """
        ALTER TABLE academic_years
          ADD COLUMN code text,
          ADD COLUMN institution_id uuid,
          ADD COLUMN calendar_key text NOT NULL DEFAULT 'default',
          ADD COLUMN created_by uuid,
          ADD COLUMN updated_by uuid,
          ADD COLUMN version integer NOT NULL DEFAULT 1
        """
    )
    _no_force("academic_years", "institutions")
    _x(
        "UPDATE academic_years y SET institution_id = i.id "
        "FROM institutions i WHERE i.tenant_id = y.tenant_id"
    )
    _x(
        """
        UPDATE academic_years y SET code = s.code FROM (
          SELECT id,
                 left(n.base, 40) || CASE WHEN n.rn > 1 THEN '-' || n.rn::text ELSE '' END AS code
            FROM (
              SELECT id,
                     trim(both '-' from regexp_replace(upper(label), '[^A-Z0-9]+', '-', 'g')) AS base,
                     row_number() OVER (
                       PARTITION BY tenant_id,
                         trim(both '-' from regexp_replace(upper(label), '[^A-Z0-9]+', '-', 'g'))
                       ORDER BY created_at, id) AS rn
                FROM academic_years) n) s
        WHERE s.id = y.id
        """
    )
    _x("UPDATE academic_years SET code = 'YEAR-' || left(id::text, 8) WHERE code = ''")
    _x("UPDATE academic_years SET is_current = false WHERE status = 'inactive'")
    _x("UPDATE academic_years SET status = 'closed' WHERE status = 'inactive'")
    _force("academic_years", "institutions")
    _x("ALTER TABLE academic_years DROP CONSTRAINT ck_academic_years_status")
    _x(
        f"ALTER TABLE academic_years ADD CONSTRAINT ck_academic_years_status "
        f"CHECK (status IN {LIFECYCLE})"
    )
    _x(
        "ALTER TABLE academic_years ADD CONSTRAINT ck_academic_years_current_active "
        "CHECK (NOT is_current OR status = 'active')"
    )
    _x("ALTER TABLE academic_years ALTER COLUMN code SET NOT NULL")
    _x("ALTER TABLE academic_years ALTER COLUMN institution_id SET NOT NULL")
    _x(
        "ALTER TABLE academic_years ADD CONSTRAINT fk_academic_years_institution "
        "FOREIGN KEY (tenant_id, institution_id) REFERENCES institutions (tenant_id, id)"
    )
    _x(
        "ALTER TABLE academic_years ADD CONSTRAINT uq_academic_years_tenant_code "
        "UNIQUE (tenant_id, code)"
    )
    _x("DROP INDEX uq_academic_years_one_current")
    _x(
        "CREATE UNIQUE INDEX uq_academic_years_one_current_per_calendar "
        "ON academic_years (tenant_id, calendar_key) WHERE is_current"
    )
    _x(
        "CREATE INDEX ix_academic_years_tenant_dates ON academic_years (tenant_id, start_date, end_date)"
    )

    # ----------------------------------------------------------------- semesters
    _x(
        """
        ALTER TABLE semesters
          ADD COLUMN code text,
          ADD COLUMN registration_start_date date,
          ADD COLUMN registration_end_date date,
          ADD COLUMN examination_start_date date,
          ADD COLUMN examination_end_date date,
          ADD COLUMN created_by uuid,
          ADD COLUMN updated_by uuid,
          ADD COLUMN version integer NOT NULL DEFAULT 1
        """
    )
    _no_force("semesters")
    _x("UPDATE semesters SET code = 'S' || number::text")
    _x("UPDATE semesters SET status = 'closed' WHERE status = 'inactive'")
    _force("semesters")
    _x("ALTER TABLE semesters DROP CONSTRAINT ck_semesters_status")
    _x(f"ALTER TABLE semesters ADD CONSTRAINT ck_semesters_status CHECK (status IN {LIFECYCLE})")
    _x("ALTER TABLE semesters ALTER COLUMN code SET NOT NULL")
    _x(
        "ALTER TABLE semesters ADD CONSTRAINT uq_semesters_tenant_year_code "
        "UNIQUE (tenant_id, academic_year_id, code)"
    )
    _x(
        "ALTER TABLE semesters ADD CONSTRAINT ck_semesters_registration_window CHECK ("
        "(registration_start_date IS NULL) = (registration_end_date IS NULL) AND "
        "(registration_end_date IS NULL OR registration_end_date >= registration_start_date))"
    )
    _x(
        "ALTER TABLE semesters ADD CONSTRAINT ck_semesters_examination_window CHECK ("
        "(examination_start_date IS NULL) = (examination_end_date IS NULL) AND "
        "(examination_end_date IS NULL OR examination_end_date >= examination_start_date))"
    )
    _x("CREATE INDEX ix_semesters_tenant_dates ON semesters (tenant_id, start_date, end_date)")


def downgrade() -> None:
    for stmt in (
        "DROP INDEX IF EXISTS ix_semesters_tenant_dates",
        "ALTER TABLE semesters DROP CONSTRAINT IF EXISTS ck_semesters_examination_window",
        "ALTER TABLE semesters DROP CONSTRAINT IF EXISTS ck_semesters_registration_window",
        "ALTER TABLE semesters DROP CONSTRAINT IF EXISTS uq_semesters_tenant_year_code",
        "ALTER TABLE semesters DROP CONSTRAINT ck_semesters_status",
        "UPDATE semesters SET status = CASE WHEN status = 'closed' THEN 'inactive' ELSE 'active' END",
        "ALTER TABLE semesters ADD CONSTRAINT ck_semesters_status "
        "CHECK (status IN ('active', 'inactive'))",
        "ALTER TABLE semesters DROP COLUMN code, DROP COLUMN registration_start_date, "
        "DROP COLUMN registration_end_date, DROP COLUMN examination_start_date, "
        "DROP COLUMN examination_end_date, DROP COLUMN created_by, DROP COLUMN updated_by, "
        "DROP COLUMN version",
        "DROP INDEX IF EXISTS ix_academic_years_tenant_dates",
        "DROP INDEX IF EXISTS uq_academic_years_one_current_per_calendar",
        "CREATE UNIQUE INDEX uq_academic_years_one_current ON academic_years (tenant_id) "
        "WHERE is_current",
        "ALTER TABLE academic_years DROP CONSTRAINT IF EXISTS uq_academic_years_tenant_code",
        "ALTER TABLE academic_years DROP CONSTRAINT IF EXISTS fk_academic_years_institution",
        "ALTER TABLE academic_years DROP CONSTRAINT IF EXISTS ck_academic_years_current_active",
        "ALTER TABLE academic_years DROP CONSTRAINT ck_academic_years_status",
        "UPDATE academic_years SET is_current = false WHERE status <> 'active'",
        "UPDATE academic_years SET status = CASE WHEN status = 'closed' THEN 'inactive' "
        "ELSE 'active' END",
        "ALTER TABLE academic_years ADD CONSTRAINT ck_academic_years_status "
        "CHECK (status IN ('active', 'inactive'))",
        "ALTER TABLE academic_years DROP COLUMN code, DROP COLUMN institution_id, "
        "DROP COLUMN calendar_key, DROP COLUMN created_by, DROP COLUMN updated_by, "
        "DROP COLUMN version",
        "DROP TABLE IF EXISTS program_campuses",
        "DROP INDEX IF EXISTS ix_programs_tenant_status",
        "DROP INDEX IF EXISTS ix_programs_tenant_qualification",
        "ALTER TABLE programs DROP CONSTRAINT IF EXISTS ck_programs_effective_dates",
        "ALTER TABLE programs DROP CONSTRAINT IF EXISTS ck_programs_delivery_mode",
        "ALTER TABLE programs DROP CONSTRAINT IF EXISTS ck_programs_duration_value",
        "ALTER TABLE programs DROP CONSTRAINT IF EXISTS ck_programs_duration_unit",
        "ALTER TABLE programs DROP CONSTRAINT IF EXISTS fk_programs_default_campus",
        "ALTER TABLE programs DROP CONSTRAINT IF EXISTS fk_programs_qualification",
        "ALTER TABLE programs DROP COLUMN qualification_id, DROP COLUMN duration_value, "
        "DROP COLUMN duration_unit, DROP COLUMN delivery_mode, DROP COLUMN description, "
        "DROP COLUMN effective_start_date, DROP COLUMN effective_end_date, "
        "DROP COLUMN default_campus_id, DROP COLUMN created_by, DROP COLUMN updated_by, "
        "DROP COLUMN version",
        "DROP TABLE IF EXISTS qualifications CASCADE",
    ):
        _x(stmt)
