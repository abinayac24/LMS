"""Campus limit trigger follows the plan snapshot (tenant_entitlements), not only tenant_limits.

Revision ID: 0035
Revises: 0034

`trg_campuses_limit` (0024) read ONLY `tenant_limits.max_campuses`, which the Super Admin console writes
when an organization is created or its "limits" form is saved. A License override (limit `set` / `add` /
`unlimited`) and a plan change only reach `tenant_entitlements.limits`, so My plan showed the new
number while the trigger still refused at the old one.

Now, exactly like `enforce_membership_limit()` (0027):

* the tenant has a `tenant_entitlements` row in `enforce` mode -> its `limits.max_campuses` decides;
  a JSON null / missing key means UNLIMITED (an `unlimited` override or a plan without a cap);
* otherwise (no entitlement row, or `report_only`) -> `tenant_limits.max_campuses` as before
  (no row = no limit).

Existing data is never touched. Only the function body changes (the trigger stays as it is).
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0035"
down_revision: str | None = "0034"
branch_labels: None = None
depends_on: None = None


def _x(sql: str) -> None:
    op.execute(sa.text(sql))


_NEW = """
CREATE OR REPLACE FUNCTION enforce_campus_limit() RETURNS trigger
LANGUAGE plpgsql
SET search_path = public, pg_temp
AS $$
DECLARE
  v_max integer;
  v_active integer;
  v_enforced boolean;
BEGIN
  IF NEW.status <> 'active' THEN
    RETURN NEW;
  END IF;
  IF TG_OP = 'UPDATE' AND OLD.status = 'active' THEN
    RETURN NEW;  -- already counted
  END IF;
  -- The plan snapshot (what My plan shows, incl. license overrides) wins when it is enforcing.
  SELECT true, (limits ->> 'max_campuses')::integer INTO v_enforced, v_max
    FROM tenant_entitlements
   WHERE tenant_id = NEW.tenant_id AND mode = 'enforce';
  IF NOT COALESCE(v_enforced, false) THEN
    SELECT max_campuses INTO v_max FROM tenant_limits WHERE tenant_id = NEW.tenant_id;
  END IF;
  IF v_max IS NULL THEN
    RETURN NEW;  -- unlimited / no limit set for this tenant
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

_OLD = """
CREATE OR REPLACE FUNCTION enforce_campus_limit() RETURNS trigger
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


def upgrade() -> None:
    _x(_NEW)


def downgrade() -> None:
    _x(_OLD)
