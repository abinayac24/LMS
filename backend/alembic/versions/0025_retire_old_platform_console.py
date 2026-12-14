"""Retire the first Super Admin implementation (shared RBAC + platform_admins).

Revision ID: 0025
Revises: 0024

The Super Admin console is now its own app (``platform-console``, port 5172) with its own accounts,
roles and audit trail in the ``platform`` schema. What this migration removes from ``public`` was the
earlier attempt to host that console inside the institution tables:

* 0022 tables: platform_admin_roles, tenant_customer_profiles, platform_admin_invitations;
* 0021: platform roles / grants and the scope-isolation machinery on roles / role_permissions
  (their tenant_id is NOT NULL again, the tenant_isolation policies are back);
* 0020: the ``scope`` / ``audience`` columns and ``tenants.provisioning_status``;
* the original (0005/0006) platform_admins, platform_audit_events and platform_settings tables.

Kept: ``platform_create_tenant`` / ``platform_set_tenant_status`` and ``app_is_platform()`` (the
console link uses them), ``tenant_limits`` (0023) and the campus-limit trigger (0024).

One way only: this deletes the old console's accounts and audit rows. Take a backup first
(``pg_dump``); there is no downgrade.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0025"
down_revision: str | None = "0024"
branch_labels: None = None
depends_on: None = None


def _x(sql: str) -> None:
    op.execute(sa.text(sql))


def upgrade() -> None:
    # The 0021 guards refuse writes outside the platform / seed context: open both for this transaction.
    _x("SELECT set_config('app.platform', 'on', true)")
    _x("SELECT set_config('app.platform_seed', 'on', true)")

    # ---- 0022 tables
    _x("DROP TABLE IF EXISTS platform_admin_invitations")
    _x("DROP TABLE IF EXISTS tenant_customer_profiles")
    _x("DROP TABLE IF EXISTS platform_admin_roles")

    # ---- 0021: platform rows out, tenant-only isolation back
    _x("DROP TRIGGER IF EXISTS trg_role_permissions_system_guard ON role_permissions")
    _x("DROP FUNCTION IF EXISTS role_permissions_system_guard()")
    _x("DROP TRIGGER IF EXISTS trg_roles_scope_guard ON roles")
    _x("DROP FUNCTION IF EXISTS roles_scope_guard()")
    _x("DELETE FROM role_permissions WHERE scope = 'platform'")
    _x("DELETE FROM roles WHERE scope = 'platform'")
    _x("DELETE FROM permissions WHERE audience = 'platform'")

    _x("DROP POLICY scope_isolation ON role_permissions")
    _x(
        "CREATE POLICY tenant_isolation ON role_permissions "
        "USING (tenant_id = app_tenant_id()) WITH CHECK (tenant_id = app_tenant_id())"
    )
    _x("ALTER TABLE role_permissions DROP CONSTRAINT fk_role_permissions_permission_audience")
    _x("ALTER TABLE role_permissions DROP CONSTRAINT fk_role_permissions_role_scope")
    _x("ALTER TABLE role_permissions DROP CONSTRAINT ck_role_permissions_scope_matrix")
    _x("DROP INDEX IF EXISTS ix_role_permissions_tenant_role")
    _x("ALTER TABLE role_permissions DROP CONSTRAINT role_permissions_pkey")
    _x("ALTER TABLE role_permissions ALTER COLUMN tenant_id SET NOT NULL")
    _x("ALTER TABLE role_permissions ADD PRIMARY KEY (tenant_id, role_id, permission_id)")

    _x("DROP POLICY scope_isolation ON roles")
    _x(
        "CREATE POLICY tenant_isolation ON roles "
        "USING (tenant_id = app_tenant_id()) WITH CHECK (tenant_id = app_tenant_id())"
    )
    _x("DROP INDEX IF EXISTS uq_roles_platform_name_ci")
    _x("DROP INDEX IF EXISTS uq_roles_platform_key")
    _x("ALTER TABLE roles DROP CONSTRAINT ck_roles_scope_matrix")
    _x("ALTER TABLE roles ALTER COLUMN tenant_id SET NOT NULL")

    # ---- 0020: the shared columns
    _x("ALTER TABLE tenants DROP CONSTRAINT IF EXISTS ck_tenants_provisioning_status")
    _x("ALTER TABLE tenants DROP COLUMN IF EXISTS provisioning_status")
    _x("ALTER TABLE role_permissions DROP CONSTRAINT IF EXISTS ck_role_permissions_scope")
    _x("ALTER TABLE role_permissions DROP COLUMN IF EXISTS scope")
    _x("ALTER TABLE roles DROP CONSTRAINT IF EXISTS uq_roles_id_scope")
    _x("ALTER TABLE roles DROP CONSTRAINT IF EXISTS ck_roles_scope")
    _x("ALTER TABLE roles DROP COLUMN IF EXISTS scope")
    _x("ALTER TABLE permissions DROP CONSTRAINT IF EXISTS uq_permissions_id_audience")
    _x("ALTER TABLE permissions DROP CONSTRAINT IF EXISTS ck_permissions_audience")
    _x("ALTER TABLE permissions DROP COLUMN IF EXISTS audience")

    # ---- the original platform tables (accounts, audit, settings of the first console)
    _x("DROP TABLE IF EXISTS platform_audit_events")
    _x("DROP TABLE IF EXISTS platform_settings")
    _x("DROP TABLE IF EXISTS platform_admins")


def downgrade() -> None:
    raise NotImplementedError(
        "0025 deletes the first Super Admin console's data; restore from a pg_dump backup instead."
    )
