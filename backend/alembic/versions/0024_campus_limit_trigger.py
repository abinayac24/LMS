"""Enforce tenant_limits.max_campuses on the campuses table.

Revision ID: 0024
Revises: 0023

A BEFORE INSERT / UPDATE trigger: a campus may become ACTIVE only while the tenant's number of
active campuses stays within ``tenant_limits.max_campuses``. A tenant with no ``tenant_limits`` row
has no limit (every institution that existed before 0023), so nothing changes for them.

* Done in the database so every path is covered: the create endpoint, re-activating a campus, and
  any import. An advisory lock per tenant serialises two simultaneous creates.
* The error carries ``constraint "tenant_campus_limit"``, which the CRUD layer turns into a friendly
  409 ``CAMPUS_LIMIT_REACHED``.
* Existing data is never touched: a tenant already above a new limit simply cannot add more (the
  console refuses to set a limit below current usage in the first place).
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0024"
down_revision: str | None = "0023"
branch_labels: None = None
depends_on: None = None


def _x(sql: str) -> None:
    op.execute(sa.text(sql))


def upgrade() -> None:
    _x(
        """
        CREATE FUNCTION enforce_campus_limit() RETURNS trigger
        LANGUAGE plpgsql
        SET search_path = public, pg_temp
        AS $$
        DECLARE
          v_max integer;
          v_active integer;
        BEGIN
          IF NEW.status <> 'active' THEN
            RETURN NEW;
          END IF;
          IF TG_OP = 'UPDATE' AND OLD.status = 'active' THEN
            RETURN NEW;  -- already counted
          END IF;
          SELECT max_campuses INTO v_max FROM tenant_limits WHERE tenant_id = NEW.tenant_id;
          IF v_max IS NULL THEN
            RETURN NEW;  -- no limit set for this tenant
          END IF;
          PERFORM pg_advisory_xact_lock(hashtext('campus-limit:' || NEW.tenant_id::text));
          SELECT count(*) INTO v_active FROM campuses
           WHERE tenant_id = NEW.tenant_id AND status = 'active' AND id <> NEW.id;
          IF v_active + 1 > v_max THEN
            RAISE EXCEPTION 'campus limit reached (% of %): new row violates check constraint "tenant_campus_limit"',
              v_active, v_max USING ERRCODE = 'check_violation';
          END IF;
          RETURN NEW;
        END
        $$
        """
    )
    _x(
        "CREATE TRIGGER trg_campuses_limit BEFORE INSERT OR UPDATE OF status ON campuses "
        "FOR EACH ROW EXECUTE FUNCTION enforce_campus_limit()"
    )


def downgrade() -> None:
    _x("DROP TRIGGER IF EXISTS trg_campuses_limit ON campuses")
    _x("DROP FUNCTION IF EXISTS enforce_campus_limit()")
