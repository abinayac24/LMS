# ruff: noqa: S608  (migration SQL is built from frozen constants only, no user input)
"""Sprint 3: richer batches (campus, codes, years, lifecycle), section codes, calendar events with
times and audience.

Revision ID: 0004c
Revises: 0004b

Additive and data-preserving:

* ``batches``: ``batch_code`` (tenant-unique, backfilled), ``campus_id`` (FK, backfilled from the
  program's default campus, which Sprint 2 guaranteed), admission / expected-graduation year,
  start / expected-end date, actor columns + ``version``. ``academic_year_id`` becomes optional.
  Status becomes ``active`` / ``closed`` (old ``inactive`` rows become ``closed``).
  "Program is offered at the campus" is an application rule (``program_campuses`` rows flip
  status instead of being deleted, so a plain FK cannot express "active").
* ``sections``: ``code`` (unique per batch, backfilled from the name), actor columns + ``version``.
* ``calendar_events``: optional start/end time of day + timezone (an event is all-day unless it has
  both times), audience ``visibility`` (all / staff / students), more event types, actor columns
  + ``version``. The date columns stay the source of the day range, so existing queries and the
  impact checks keep working.

The migration role is subject to FORCE RLS, so backfills switch FORCE off for the tables they
touch and switch it back on before the migration ends.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0004c"
down_revision: str | None = "0004b"
branch_labels: None = None
depends_on: None = None

EVENT_TYPES = (
    "('holiday', 'exam', 'event', 'deadline', 'other', "
    "'registration', 'orientation', 'break', 'meeting', 'training')"
)
OLD_EVENT_TYPES = "('holiday', 'exam', 'event', 'deadline', 'other')"


def _x(sql: str) -> None:
    op.execute(sa.text(sql))


def _no_force(*tables: str) -> None:
    for t in tables:
        _x(f"ALTER TABLE {t} NO FORCE ROW LEVEL SECURITY")


def _force(*tables: str) -> None:
    for t in tables:
        _x(f"ALTER TABLE {t} FORCE ROW LEVEL SECURITY")


def _code_sql(base: str) -> str:
    """SQL expression: upper-case, dash-separated version of ``base``."""
    return f"trim(both '-' from regexp_replace(upper({base}), '[^A-Z0-9]+', '-', 'g'))"


def upgrade() -> None:
    # ------------------------------------------------------------------ batches
    _x(
        """
        ALTER TABLE batches
          ADD COLUMN batch_code text,
          ADD COLUMN campus_id uuid,
          ADD COLUMN admission_year integer,
          ADD COLUMN expected_graduation_year integer,
          ADD COLUMN start_date date,
          ADD COLUMN expected_end_date date,
          ADD COLUMN created_by uuid,
          ADD COLUMN updated_by uuid,
          ADD COLUMN version integer NOT NULL DEFAULT 1
        """
    )
    _no_force("batches", "programs", "academic_years", "program_campuses", "departments")
    _x(
        "UPDATE batches b SET "
        # the program's default campus, else a campus it is offered at, else its department's
        "campus_id = COALESCE("
        "(SELECT p.default_campus_id FROM programs p "
        "WHERE p.tenant_id = b.tenant_id AND p.id = b.program_id), "
        "(SELECT pc.campus_id FROM program_campuses pc "
        "WHERE pc.tenant_id = b.tenant_id AND pc.program_id = b.program_id "
        "ORDER BY (pc.status = 'active') DESC, pc.created_at LIMIT 1), "
        "(SELECT d.campus_id FROM programs p JOIN departments d "
        "ON d.tenant_id = p.tenant_id AND d.id = p.department_id "
        "WHERE p.tenant_id = b.tenant_id AND p.id = b.program_id)), "
        "admission_year = (SELECT EXTRACT(YEAR FROM y.start_date)::int FROM academic_years y "
        "WHERE y.tenant_id = b.tenant_id AND y.id = b.academic_year_id)"
    )
    _x(
        f"""
        UPDATE batches b SET batch_code = s.code FROM (
          SELECT n.id,
                 left(n.base, 40) || CASE WHEN n.rn > 1 THEN '-' || n.rn::text ELSE '' END AS code
            FROM (
              SELECT bb.id,
                     {_code_sql("pp.code || '-' || bb.name")} AS base,
                     row_number() OVER (
                       PARTITION BY bb.tenant_id, {_code_sql("pp.code || '-' || bb.name")}
                       ORDER BY bb.created_at, bb.id) AS rn
                FROM batches bb
                JOIN programs pp ON pp.tenant_id = bb.tenant_id AND pp.id = bb.program_id) n) s
        WHERE s.id = b.id
        """
    )
    _x("UPDATE batches SET batch_code = 'BATCH-' || left(id::text, 8) WHERE batch_code = ''")
    _x("UPDATE batches SET status = 'closed' WHERE status = 'inactive'")
    _force("batches", "programs", "academic_years", "program_campuses", "departments")
    _x("ALTER TABLE batches DROP CONSTRAINT ck_batches_status")
    _x(
        "ALTER TABLE batches ADD CONSTRAINT ck_batches_status CHECK (status IN ('active', 'closed'))"
    )
    _x("ALTER TABLE batches ALTER COLUMN academic_year_id DROP NOT NULL")
    _x("ALTER TABLE batches ALTER COLUMN batch_code SET NOT NULL")
    _x("ALTER TABLE batches ALTER COLUMN campus_id SET NOT NULL")
    _x(
        "ALTER TABLE batches ADD CONSTRAINT fk_batches_campus "
        "FOREIGN KEY (tenant_id, campus_id) REFERENCES campuses (tenant_id, id)"
    )
    _x("ALTER TABLE batches ADD CONSTRAINT uq_batches_tenant_code UNIQUE (tenant_id, batch_code)")
    _x(
        "ALTER TABLE batches ADD CONSTRAINT ck_batches_admission_year "
        "CHECK (admission_year IS NULL OR admission_year BETWEEN 1900 AND 2200)"
    )
    _x(
        "ALTER TABLE batches ADD CONSTRAINT ck_batches_graduation_year CHECK ("
        "expected_graduation_year IS NULL OR "
        "(expected_graduation_year BETWEEN 1900 AND 2300 AND "
        "(admission_year IS NULL OR expected_graduation_year >= admission_year)))"
    )
    _x(
        "ALTER TABLE batches ADD CONSTRAINT ck_batches_dates CHECK ("
        "start_date IS NULL OR expected_end_date IS NULL OR expected_end_date > start_date)"
    )
    _x("CREATE INDEX ix_batches_tenant_campus ON batches (tenant_id, campus_id)")
    _x("CREATE INDEX ix_batches_tenant_status ON batches (tenant_id, status)")

    # ----------------------------------------------------------------- sections
    _x(
        """
        ALTER TABLE sections
          ADD COLUMN code text,
          ADD COLUMN created_by uuid,
          ADD COLUMN updated_by uuid,
          ADD COLUMN version integer NOT NULL DEFAULT 1
        """
    )
    _no_force("sections")
    _x(
        f"""
        UPDATE sections s SET code = c.code FROM (
          SELECT n.id,
                 left(n.base, 28) || CASE WHEN n.rn > 1 THEN '-' || n.rn::text ELSE '' END AS code
            FROM (
              SELECT ss.id,
                     {_code_sql("ss.name")} AS base,
                     row_number() OVER (
                       PARTITION BY ss.tenant_id, ss.batch_id, {_code_sql("ss.name")}
                       ORDER BY ss.created_at, ss.id) AS rn
                FROM sections ss) n) c
        WHERE c.id = s.id
        """
    )
    _x("UPDATE sections SET code = 'SEC-' || left(id::text, 8) WHERE code = ''")
    _force("sections")
    _x("ALTER TABLE sections ALTER COLUMN code SET NOT NULL")
    _x(
        "ALTER TABLE sections ADD CONSTRAINT uq_sections_tenant_batch_code "
        "UNIQUE (tenant_id, batch_id, code)"
    )

    # ---------------------------------------------------------- calendar_events
    _x(
        """
        ALTER TABLE calendar_events
          ADD COLUMN is_all_day boolean NOT NULL DEFAULT true,
          ADD COLUMN start_time time,
          ADD COLUMN end_time time,
          ADD COLUMN timezone text,
          ADD COLUMN visibility text NOT NULL DEFAULT 'all',
          ADD COLUMN created_by uuid,
          ADD COLUMN updated_by uuid,
          ADD COLUMN version integer NOT NULL DEFAULT 1
        """
    )
    _x("ALTER TABLE calendar_events DROP CONSTRAINT ck_calendar_events_type")
    _x(
        f"ALTER TABLE calendar_events ADD CONSTRAINT ck_calendar_events_type "
        f"CHECK (event_type IN {EVENT_TYPES})"
    )
    _x(
        "ALTER TABLE calendar_events ADD CONSTRAINT ck_calendar_events_visibility "
        "CHECK (visibility IN ('all', 'staff', 'students'))"
    )
    _x(
        "ALTER TABLE calendar_events ADD CONSTRAINT ck_calendar_events_times CHECK ("
        "(is_all_day AND start_time IS NULL AND end_time IS NULL) OR "
        "(NOT is_all_day AND start_time IS NOT NULL AND end_time IS NOT NULL AND timezone IS NOT NULL "
        "AND (end_date > start_date OR end_time >= start_time)))"
    )
    _x(
        "CREATE INDEX ix_calendar_events_tenant_visibility "
        "ON calendar_events (tenant_id, visibility, start_date)"
    )


def downgrade() -> None:
    for stmt in (
        "DROP INDEX IF EXISTS ix_calendar_events_tenant_visibility",
        "ALTER TABLE calendar_events DROP CONSTRAINT IF EXISTS ck_calendar_events_times",
        "ALTER TABLE calendar_events DROP CONSTRAINT IF EXISTS ck_calendar_events_visibility",
        "ALTER TABLE calendar_events DROP CONSTRAINT ck_calendar_events_type",
        "UPDATE calendar_events SET event_type = 'other' "
        f"WHERE event_type NOT IN {OLD_EVENT_TYPES}",
        "ALTER TABLE calendar_events ADD CONSTRAINT ck_calendar_events_type "
        f"CHECK (event_type IN {OLD_EVENT_TYPES})",
        "ALTER TABLE calendar_events DROP COLUMN is_all_day, DROP COLUMN start_time, "
        "DROP COLUMN end_time, DROP COLUMN timezone, DROP COLUMN visibility, "
        "DROP COLUMN created_by, DROP COLUMN updated_by, DROP COLUMN version",
        "ALTER TABLE sections DROP CONSTRAINT IF EXISTS uq_sections_tenant_batch_code",
        "ALTER TABLE sections DROP COLUMN code, DROP COLUMN created_by, "
        "DROP COLUMN updated_by, DROP COLUMN version",
        "DROP INDEX IF EXISTS ix_batches_tenant_status",
        "DROP INDEX IF EXISTS ix_batches_tenant_campus",
        "ALTER TABLE batches DROP CONSTRAINT IF EXISTS ck_batches_dates",
        "ALTER TABLE batches DROP CONSTRAINT IF EXISTS ck_batches_graduation_year",
        "ALTER TABLE batches DROP CONSTRAINT IF EXISTS ck_batches_admission_year",
        "ALTER TABLE batches DROP CONSTRAINT IF EXISTS uq_batches_tenant_code",
        "ALTER TABLE batches DROP CONSTRAINT IF EXISTS fk_batches_campus",
        # Batches created without an academic year cannot go back to a NOT NULL column.
        "UPDATE batches b SET academic_year_id = (SELECT y.id FROM academic_years y "
        "WHERE y.tenant_id = b.tenant_id ORDER BY y.start_date LIMIT 1) "
        "WHERE academic_year_id IS NULL",
        "ALTER TABLE batches ALTER COLUMN academic_year_id SET NOT NULL",
        "ALTER TABLE batches DROP CONSTRAINT ck_batches_status",
        "UPDATE batches SET status = 'inactive' WHERE status = 'closed'",
        "ALTER TABLE batches ADD CONSTRAINT ck_batches_status "
        "CHECK (status IN ('active', 'inactive'))",
        "ALTER TABLE batches DROP COLUMN batch_code, DROP COLUMN campus_id, "
        "DROP COLUMN admission_year, DROP COLUMN expected_graduation_year, "
        "DROP COLUMN start_date, DROP COLUMN expected_end_date, DROP COLUMN created_by, "
        "DROP COLUMN updated_by, DROP COLUMN version",
    ):
        _x(stmt)
