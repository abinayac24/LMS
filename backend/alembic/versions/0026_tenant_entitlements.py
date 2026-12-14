"""tenant_entitlements: the plan an institution is on, as the LMS enforces it.

Revision ID: 0026
Revises: 0025

One row per tenant, written ONLY by the Super Admin console (through the signed internal API) and
read by the institution's own sessions, exactly like ``tenant_limits`` (0023):

* A tenant session can READ its own row (so 5173 and 5174 can show the plan and hide locked menus).
* Only a platform session (``app_is_platform()``) can INSERT / UPDATE it: an institution cannot
  change its own plan.
* A tenant with NO row is unrestricted (every institution that existed before plans).

``mode`` is ``report_only`` until enforcement is switched on (a later phase): the LMS then records
what it WOULD refuse and refuses nothing. This is a NEW table: no existing table or policy changes.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0026"
down_revision: str | None = "0025"
branch_labels: None = None
depends_on: None = None


def _x(sql: str) -> None:
    op.execute(sa.text(sql))


def upgrade() -> None:
    _x(
        """
        CREATE TABLE tenant_entitlements (
          tenant_id uuid PRIMARY KEY REFERENCES tenants (id) ON DELETE CASCADE,
          plan_code text NOT NULL,
          plan_name text NOT NULL,
          subscription_status text NOT NULL DEFAULT 'active',
          features jsonb NOT NULL DEFAULT '{}'::jsonb,
          limits jsonb NOT NULL DEFAULT '{}'::jsonb,
          term_end timestamptz,
          grace_seconds bigint,
          export_when_restricted boolean NOT NULL DEFAULT true,
          mode text NOT NULL DEFAULT 'report_only',
          source_version bigint NOT NULL,
          created_at timestamptz NOT NULL DEFAULT now(),
          updated_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT ck_tenant_entitlements_mode CHECK (mode IN ('report_only', 'enforce')),
          CONSTRAINT ck_tenant_entitlements_status
            CHECK (subscription_status IN ('active', 'suspended', 'cancelled')),
          CONSTRAINT ck_tenant_entitlements_grace CHECK (grace_seconds IS NULL OR grace_seconds >= 0),
          CONSTRAINT ck_tenant_entitlements_features CHECK (jsonb_typeof(features) = 'object'),
          CONSTRAINT ck_tenant_entitlements_limits CHECK (jsonb_typeof(limits) = 'object')
        )
        """
    )
    _x("ALTER TABLE tenant_entitlements ENABLE ROW LEVEL SECURITY")
    _x("ALTER TABLE tenant_entitlements FORCE ROW LEVEL SECURITY")
    _x(
        "CREATE POLICY tenant_entitlements_read ON tenant_entitlements FOR SELECT "
        "USING (tenant_id = app_tenant_id() OR app_is_platform())"
    )
    _x(
        "CREATE POLICY tenant_entitlements_platform_write ON tenant_entitlements FOR ALL "
        "USING (app_is_platform()) WITH CHECK (app_is_platform())"
    )
    _x("REVOKE ALL ON tenant_entitlements FROM lms_app")
    _x("GRANT SELECT, INSERT, UPDATE ON tenant_entitlements TO lms_app")


def downgrade() -> None:
    _x("DROP TABLE IF EXISTS tenant_entitlements")
