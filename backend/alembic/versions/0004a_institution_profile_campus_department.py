"""Sprint 1: institutions entity, richer campuses/departments, actor + version columns.

Revision ID: 0004a
Revises: 0003

Additive only. Existing rows keep working:

* ``institutions``: one row per tenant (``UNIQUE (tenant_id)``), backfilled from the tenant row
  and ``tenants.settings.profile``. The old JSON profile is left untouched (nothing is lost).
* ``campuses``: new descriptive columns, ``institution_id`` (composite FK), ``timezone`` and a
  primary-campus flag (one active primary per institution; the oldest active campus of each
  tenant becomes primary during the backfill).
* ``departments``: optional parent department (composite self-FK), description, contacts.
* ``created_by`` / ``updated_by`` / ``version`` on the three tables.

The migration role is subject to FORCE RLS, so the backfills briefly switch FORCE off for the
affected tables and switch it back on in the same transaction.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0004a"
down_revision: str | None = "0003"
branch_labels: None = None
depends_on: None = None

INSTITUTION_TYPES = "('university', 'college', 'institute', 'school', 'other')"
CAMPUS_TYPES = "('main', 'branch', 'satellite', 'online', 'other')"


def _x(sql: str) -> None:
    op.execute(sa.text(sql))


def upgrade() -> None:
    _x(
        f"""
        CREATE TABLE institutions (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          institution_code text NOT NULL,
          display_name text NOT NULL,
          legal_name text,
          institution_type text NOT NULL DEFAULT 'university',
          website_url text,
          primary_email text,
          primary_phone text,
          address_line_1 text,
          address_line_2 text,
          city text,
          state_region text,
          postal_code text,
          country_code char(2),
          timezone text NOT NULL,
          locale text,
          logo_object_key text,
          description text,
          accreditations jsonb NOT NULL DEFAULT '[]'::jsonb,
          status text NOT NULL DEFAULT 'active',
          created_by uuid,
          updated_by uuid,
          version integer NOT NULL DEFAULT 1,
          created_at timestamptz NOT NULL DEFAULT now(),
          updated_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_institutions_tenant_id_id UNIQUE (tenant_id, id),
          CONSTRAINT uq_institutions_tenant UNIQUE (tenant_id),
          CONSTRAINT uq_institutions_tenant_code UNIQUE (tenant_id, institution_code),
          CONSTRAINT ck_institutions_status CHECK (status IN ('active', 'inactive')),
          CONSTRAINT ck_institutions_type CHECK (institution_type IN {INSTITUTION_TYPES}),
          CONSTRAINT ck_institutions_country CHECK (country_code IS NULL OR country_code ~ '^[A-Z]{{2}}$'),
          CONSTRAINT ck_institutions_accreditations CHECK (jsonb_typeof(accreditations) = 'array')
        )
        """
    )
    _x(
        "CREATE TRIGGER trg_institutions_updated_at BEFORE UPDATE ON institutions "
        "FOR EACH ROW EXECUTE FUNCTION set_updated_at()"
    )
    _x("ALTER TABLE institutions ENABLE ROW LEVEL SECURITY")
    _x("ALTER TABLE institutions FORCE ROW LEVEL SECURITY")
    _x(
        "CREATE POLICY tenant_isolation ON institutions "
        "USING (tenant_id = app_tenant_id()) WITH CHECK (tenant_id = app_tenant_id())"
    )
    _x("REVOKE ALL ON institutions FROM lms_app")
    _x("GRANT SELECT, INSERT, UPDATE ON institutions TO lms_app")

    # ---- backfill one institution per tenant (RLS off for the owner during the copy)
    _x("ALTER TABLE institutions NO FORCE ROW LEVEL SECURITY")
    _x(
        f"""
        INSERT INTO institutions (
          tenant_id, institution_code, display_name, institution_type, timezone,
          address_line_1, city, primary_phone, primary_email, website_url,
          country_code, accreditations)
        SELECT t.id,
               left(upper(regexp_replace(t.slug, '[^a-zA-Z0-9]+', '-', 'g')), 50),
               t.name,
               CASE WHEN t.type IN {INSTITUTION_TYPES} THEN t.type ELSE 'other' END,
               t.timezone,
               nullif(btrim(t.settings #>> '{{profile,address}}'), ''),
               nullif(btrim(t.settings #>> '{{profile,city}}'), ''),
               nullif(btrim(t.settings #>> '{{profile,phone}}'), ''),
               nullif(btrim(t.settings #>> '{{profile,email}}'), ''),
               nullif(btrim(t.settings #>> '{{profile,website}}'), ''),
               CASE WHEN upper(btrim(t.settings #>> '{{profile,country}}')) ~ '^[A-Z]{{2}}$'
                    THEN upper(btrim(t.settings #>> '{{profile,country}}')) END,
               CASE WHEN nullif(btrim(t.settings #>> '{{profile,accreditation}}'), '') IS NOT NULL
                    THEN jsonb_build_array(jsonb_build_object(
                           'body', btrim(t.settings #>> '{{profile,accreditation}}')))
                    ELSE '[]'::jsonb END
          FROM tenants t
        """  # noqa: S608 - constants only, no user input
    )

    # ---- campuses
    _x(
        """
        ALTER TABLE campuses
          ADD COLUMN institution_id uuid,
          ADD COLUMN campus_type text NOT NULL DEFAULT 'main',
          ADD COLUMN address_line_2 text,
          ADD COLUMN state_region text,
          ADD COLUMN postal_code text,
          ADD COLUMN country_code char(2),
          ADD COLUMN timezone text,
          ADD COLUMN contact_email text,
          ADD COLUMN contact_phone text,
          ADD COLUMN is_primary boolean NOT NULL DEFAULT false,
          ADD COLUMN created_by uuid,
          ADD COLUMN updated_by uuid,
          ADD COLUMN version integer NOT NULL DEFAULT 1
        """
    )
    _x("ALTER TABLE campuses NO FORCE ROW LEVEL SECURITY")
    _x(
        "UPDATE campuses c SET institution_id = i.id, timezone = i.timezone "
        "FROM institutions i WHERE i.tenant_id = c.tenant_id"
    )
    _x(
        "UPDATE campuses SET is_primary = true WHERE id IN ("
        "SELECT DISTINCT ON (tenant_id) id FROM campuses WHERE status = 'active' "
        "ORDER BY tenant_id, created_at, id)"
    )
    _x("ALTER TABLE campuses FORCE ROW LEVEL SECURITY")
    _x("ALTER TABLE institutions FORCE ROW LEVEL SECURITY")  # after every backfill that reads it
    _x("ALTER TABLE campuses ALTER COLUMN institution_id SET NOT NULL")
    _x("ALTER TABLE campuses ALTER COLUMN timezone SET NOT NULL")
    _x(
        "ALTER TABLE campuses ADD CONSTRAINT fk_campuses_institution "
        "FOREIGN KEY (tenant_id, institution_id) REFERENCES institutions (tenant_id, id)"
    )
    _x(
        f"ALTER TABLE campuses ADD CONSTRAINT ck_campuses_type CHECK (campus_type IN {CAMPUS_TYPES})"
    )
    _x(
        "ALTER TABLE campuses ADD CONSTRAINT ck_campuses_country "
        "CHECK (country_code IS NULL OR country_code ~ '^[A-Z]{2}$')"
    )
    _x(
        "ALTER TABLE campuses ADD CONSTRAINT ck_campuses_primary_active "
        "CHECK (NOT is_primary OR status = 'active')"
    )
    _x(
        "CREATE UNIQUE INDEX uq_campuses_one_primary ON campuses (tenant_id, institution_id) "
        "WHERE is_primary AND status = 'active'"
    )
    _x("CREATE INDEX ix_campuses_tenant_institution ON campuses (tenant_id, institution_id)")
    _x("CREATE INDEX ix_campuses_tenant_status ON campuses (tenant_id, status)")

    # ---- departments
    _x(
        """
        ALTER TABLE departments
          ADD COLUMN parent_department_id uuid,
          ADD COLUMN description text,
          ADD COLUMN contact_email text,
          ADD COLUMN contact_phone text,
          ADD COLUMN created_by uuid,
          ADD COLUMN updated_by uuid,
          ADD COLUMN version integer NOT NULL DEFAULT 1
        """
    )
    _x(
        "ALTER TABLE departments ADD CONSTRAINT fk_departments_parent "
        "FOREIGN KEY (tenant_id, parent_department_id) REFERENCES departments (tenant_id, id)"
    )
    _x(
        "ALTER TABLE departments ADD CONSTRAINT ck_departments_not_own_parent "
        "CHECK (parent_department_id IS NULL OR parent_department_id <> id)"
    )
    _x(
        "CREATE INDEX ix_departments_tenant_parent ON departments (tenant_id, parent_department_id) "
        "WHERE parent_department_id IS NOT NULL"
    )
    _x("CREATE INDEX ix_departments_tenant_status ON departments (tenant_id, status)")


def downgrade() -> None:
    for stmt in (
        "DROP INDEX IF EXISTS ix_departments_tenant_status",
        "DROP INDEX IF EXISTS ix_departments_tenant_parent",
        "ALTER TABLE departments DROP CONSTRAINT IF EXISTS ck_departments_not_own_parent",
        "ALTER TABLE departments DROP CONSTRAINT IF EXISTS fk_departments_parent",
        "ALTER TABLE departments DROP COLUMN parent_department_id, DROP COLUMN description, "
        "DROP COLUMN contact_email, DROP COLUMN contact_phone, DROP COLUMN created_by, "
        "DROP COLUMN updated_by, DROP COLUMN version",
        "DROP INDEX IF EXISTS ix_campuses_tenant_status",
        "DROP INDEX IF EXISTS ix_campuses_tenant_institution",
        "DROP INDEX IF EXISTS uq_campuses_one_primary",
        "ALTER TABLE campuses DROP CONSTRAINT IF EXISTS ck_campuses_primary_active",
        "ALTER TABLE campuses DROP CONSTRAINT IF EXISTS ck_campuses_country",
        "ALTER TABLE campuses DROP CONSTRAINT IF EXISTS ck_campuses_type",
        "ALTER TABLE campuses DROP CONSTRAINT IF EXISTS fk_campuses_institution",
        "ALTER TABLE campuses DROP COLUMN institution_id, DROP COLUMN campus_type, "
        "DROP COLUMN address_line_2, DROP COLUMN state_region, DROP COLUMN postal_code, "
        "DROP COLUMN country_code, DROP COLUMN timezone, DROP COLUMN contact_email, "
        "DROP COLUMN contact_phone, DROP COLUMN is_primary, DROP COLUMN created_by, "
        "DROP COLUMN updated_by, DROP COLUMN version",
        "DROP TABLE IF EXISTS institutions CASCADE",
    ):
        _x(stmt)
