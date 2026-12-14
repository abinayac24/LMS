"""License block on the entitlement snapshot, and a database backstop for people limits.

Revision ID: 0027
Revises: 0026

* ``tenant_entitlements.license`` (jsonb, default ``{}``): what the console pushes about the
  organization's License (status ``active`` / ``suspended``, key version, state, overrides applied).
  The License KEY itself is never sent here. Additive: existing rows read as "no license".
* ``trg_tenant_memberships_limit``: like ``trg_campuses_limit`` (0024), for people. A membership may
  become ACTIVE only while the number of active students (or active non-student members) stays within
  the plan's ``max_students`` (``max_staff``), and only for tenants whose entitlement is in ``enforce``
  mode. The application already checks before creating an account (``limits.ensure_capacity``); this
  closes the race between two simultaneous requests and covers re-activating a member. An advisory
  lock per tenant serialises them. The error carries ``constraint "tenant_plan_limit"``.
* Existing data is never touched: a tenant already over a limit keeps its members and cannot add more.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0027"
down_revision: str | None = "0026"
branch_labels: None = None
depends_on: None = None


def _x(sql: str) -> None:
    op.execute(sa.text(sql))


def upgrade() -> None:
    _x(
        "ALTER TABLE tenant_entitlements ADD COLUMN license jsonb NOT NULL DEFAULT '{}'::jsonb, "
        "ADD CONSTRAINT ck_tenant_entitlements_license CHECK (jsonb_typeof(license) = 'object')"
    )
    _x(
        """
        CREATE FUNCTION enforce_membership_limit() RETURNS trigger
        LANGUAGE plpgsql
        SET search_path = public, pg_temp
        AS $$
        DECLARE
          v_key text;
          v_max bigint;
          v_used bigint;
        BEGIN
          IF NEW.status <> 'active' THEN
            RETURN NEW;
          END IF;
          IF TG_OP = 'UPDATE' AND OLD.status = 'active'
             AND (OLD.user_type = 'student') = (NEW.user_type = 'student') THEN
            RETURN NEW;  -- already counted in the same bucket
          END IF;
          v_key := CASE WHEN NEW.user_type = 'student' THEN 'max_students' ELSE 'max_staff' END;
          SELECT (limits ->> v_key)::bigint INTO v_max
            FROM tenant_entitlements
           WHERE tenant_id = NEW.tenant_id AND mode = 'enforce';
          IF v_max IS NULL THEN
            RETURN NEW;  -- no entitlement, not enforcing, or unlimited
          END IF;
          PERFORM pg_advisory_xact_lock(hashtext('member-limit:' || NEW.tenant_id::text));
          SELECT count(*) INTO v_used FROM tenant_memberships
           WHERE tenant_id = NEW.tenant_id AND status = 'active' AND id <> NEW.id
             AND ((user_type = 'student') = (NEW.user_type = 'student'));
          IF v_used + 1 > v_max THEN
            RAISE EXCEPTION 'plan limit reached (% of %): new row violates check constraint "tenant_plan_limit"',
              v_used, v_max USING ERRCODE = 'check_violation';
          END IF;
          RETURN NEW;
        END
        $$
        """
    )
    _x(
        "CREATE TRIGGER trg_tenant_memberships_limit BEFORE INSERT OR UPDATE OF status, user_type "
        "ON tenant_memberships FOR EACH ROW EXECUTE FUNCTION enforce_membership_limit()"
    )


def downgrade() -> None:
    _x("DROP TRIGGER IF EXISTS trg_tenant_memberships_limit ON tenant_memberships")
    _x("DROP FUNCTION IF EXISTS enforce_membership_limit()")
    _x(
        "ALTER TABLE tenant_entitlements DROP CONSTRAINT ck_tenant_entitlements_license, "
        "DROP COLUMN license"
    )
