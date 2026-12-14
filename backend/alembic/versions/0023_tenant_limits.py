"""tenant_limits: per-organization limits set by the Super Admin console (5172).

Revision ID: 0023
Revises: 0022

One row per tenant. Today it holds ``max_campuses`` (the 5172 create-organization form's former
"max workspaces" limit, now the campus limit of the institution on 5173). It is a NEW table: no
existing table or policy changes.

* A tenant session can READ its own row (so 5173 can show "2 of 5 campuses used").
* Only a platform session (``app_is_platform()``) can INSERT / UPDATE it: the institution admin
  cannot raise their own limit.
* A tenant with NO row has no limit (every institution that existed before this migration).
The enforcement (refusing campus N+1) is added with the 5172 provisioning endpoint, not here.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0023"
down_revision: str | None = "0022"
branch_labels: None = None
depends_on: None = None


def _x(sql: str) -> None:
    op.execute(sa.text(sql))


def upgrade() -> None:
    _x(
        """
        CREATE TABLE tenant_limits (
          tenant_id uuid PRIMARY KEY REFERENCES tenants (id) ON DELETE CASCADE,
          max_campuses integer NOT NULL DEFAULT 1,
          version integer NOT NULL DEFAULT 1,
          created_at timestamptz NOT NULL DEFAULT now(),
          updated_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT ck_tenant_limits_max_campuses CHECK (max_campuses >= 0 AND max_campuses <= 1000)
        )
        """
    )
    _x("ALTER TABLE tenant_limits ENABLE ROW LEVEL SECURITY")
    _x("ALTER TABLE tenant_limits FORCE ROW LEVEL SECURITY")
    _x(
        "CREATE POLICY tenant_limits_read ON tenant_limits FOR SELECT "
        "USING (tenant_id = app_tenant_id() OR app_is_platform())"
    )
    _x(
        "CREATE POLICY tenant_limits_platform_write ON tenant_limits FOR ALL "
        "USING (app_is_platform()) WITH CHECK (app_is_platform())"
    )
    _x("REVOKE ALL ON tenant_limits FROM lms_app")
    _x("GRANT SELECT, INSERT, UPDATE ON tenant_limits TO lms_app")


def downgrade() -> None:
    _x("DROP TABLE IF EXISTS tenant_limits")
