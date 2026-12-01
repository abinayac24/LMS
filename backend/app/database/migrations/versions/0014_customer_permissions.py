"""catalog permissions for customer CRM and grant to platform roles.

Revision ID: 0014
Revises: 0013
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0014"
down_revision: str | None = "0013"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # 1. Seed customer.* permissions into catalog using a single VALUES insert
    op.execute(
        r"""
        INSERT INTO permissions (code, description)
        VALUES
            ('customer.view', 'View customer CRM summary'),
            ('customer.view_all', 'View all customer CRM records'),
            ('customer.create', 'Create customer CRM profile'),
            ('customer.update', 'Update customer CRM details and notes'),
            ('customer.manage', 'Full management of customer CRM records')
        ON CONFLICT (code) DO NOTHING;
        """
    )

    # 2. Grant to platform roles.
    # Note: roles and role_permissions have forced RLS and triggers protecting system roles.
    # Migrator disables FORCE RLS for this transaction to link seeded permissions.
    # Note on schema: role_permissions links (role_id, permission_id) where permission_id references permissions(id).
    op.execute(
        r"""
        ALTER TABLE role_permissions NO FORCE ROW LEVEL SECURITY;
        ALTER TABLE roles NO FORCE ROW LEVEL SECURITY;

        -- platform_owner gets all customer.* permissions
        INSERT INTO role_permissions (role_id, permission_id)
        SELECT r.id, p.id
        FROM roles r
        CROSS JOIN permissions p
        WHERE r.code = 'platform_owner' AND r.scope = 'platform' AND r.is_system = true
          AND p.code IN (
              'customer.view',
              'customer.view_all',
              'customer.create',
              'customer.update',
              'customer.manage'
          )
        ON CONFLICT DO NOTHING;

        -- platform_security_admin and platform_auditor get read-only customer permissions
        INSERT INTO role_permissions (role_id, permission_id)
        SELECT r.id, p.id
        FROM roles r
        CROSS JOIN permissions p
        WHERE r.code IN ('platform_security_admin', 'platform_auditor')
          AND r.scope = 'platform' AND r.is_system = true
          AND p.code IN (
              'customer.view',
              'customer.view_all'
          )
        ON CONFLICT DO NOTHING;

        ALTER TABLE role_permissions FORCE ROW LEVEL SECURITY;
        ALTER TABLE roles FORCE ROW LEVEL SECURITY;
        """
    )


def downgrade() -> None:
    # On downgrade, clear role_permissions for both system roles and any custom roles that hold
    # customer.* permissions before dropping the catalog permissions, satisfying fk_role_permissions_permission.
    op.execute(
        r"""
        ALTER TABLE role_permissions NO FORCE ROW LEVEL SECURITY;
        ALTER TABLE roles NO FORCE ROW LEVEL SECURITY;

        -- Delete links from all roles (system roles and custom roles) before dropping catalog permissions
        DELETE FROM role_permissions
        WHERE permission_id IN (
            SELECT id FROM permissions WHERE code LIKE 'customer.%'
        );

        ALTER TABLE role_permissions FORCE ROW LEVEL SECURITY;
        ALTER TABLE roles FORCE ROW LEVEL SECURITY;

        DELETE FROM permissions
        WHERE code LIKE 'customer.%';
        """
    )

