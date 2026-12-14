"""Shared RBAC, step 3: the platform-only tables the 5172 console needs.

Revision ID: 0022
Revises: 0021

All three tables are platform-only (ENABLE + FORCE RLS, policy ``app_is_platform()``): a tenant
session, including an Institution Admin on 5173, can neither read nor write them.

* ``platform_admin_roles``: which platform role(s) a platform admin holds. ``user_roles`` stays
  tenant-only because it is bound by FK to ``tenant_memberships``; a platform admin is not a user.
  The composite FK ``(role_id, scope) -> roles(id, scope)`` with ``scope = 'platform'`` makes it
  impossible to hand a platform admin a tenant role.
* ``tenant_customer_profiles``: the commercial / CRM record of an organization (one row per
  tenant). Replaces the 5172 project's ``customer_profiles`` and the commercial columns of its
  ``organizations`` table; kept off ``tenants`` because ``lms_app`` can read ``tenants``.
* ``platform_admin_invitations``: SHA-256 of a single-use token for a platform user's own onboarding.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0022"
down_revision: str | None = "0021"
branch_labels: None = None
depends_on: None = None


def _x(sql: str) -> None:
    op.execute(sa.text(sql))


def _platform_rls(table: str, grants: str) -> None:
    _x(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
    _x(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
    _x(
        f"CREATE POLICY platform_only ON {table} "
        "USING (app_is_platform()) WITH CHECK (app_is_platform())"
    )
    _x(f"REVOKE ALL ON {table} FROM lms_app")
    _x(f"GRANT {grants} ON {table} TO lms_app")


def upgrade() -> None:
    _x(
        """
        CREATE TABLE platform_admin_roles (
          admin_id uuid NOT NULL REFERENCES platform_admins (id) ON DELETE CASCADE,
          role_id uuid NOT NULL,
          scope text NOT NULL DEFAULT 'platform',
          assigned_by uuid REFERENCES platform_admins (id),
          created_at timestamptz NOT NULL DEFAULT now(),
          PRIMARY KEY (admin_id, role_id),
          CONSTRAINT ck_platform_admin_roles_scope CHECK (scope = 'platform'),
          CONSTRAINT fk_platform_admin_roles_role
            FOREIGN KEY (role_id, scope) REFERENCES roles (id, scope) ON DELETE RESTRICT
        )
        """
    )
    _x("CREATE INDEX ix_platform_admin_roles_role ON platform_admin_roles (role_id)")
    _platform_rls("platform_admin_roles", "SELECT, INSERT, DELETE")

    _x(
        """
        CREATE TABLE tenant_customer_profiles (
          tenant_id uuid PRIMARY KEY REFERENCES tenants (id) ON DELETE RESTRICT,
          account_manager_id uuid REFERENCES platform_admins (id),
          lead_source text,
          internal_notes text,
          legal_name text,
          registration_number text,
          tax_id text,
          registered_address_line1 text,
          registered_address_line2 text,
          registered_city text,
          registered_state text,
          registered_postal_code text,
          country text,
          primary_contact_name text,
          primary_contact_designation text,
          primary_contact_email text,
          primary_contact_phone text,
          billing_same_as_registered boolean NOT NULL DEFAULT false,
          billing_address_line1 text,
          billing_address_line2 text,
          billing_city text,
          billing_state text,
          billing_postal_code text,
          billing_country text,
          billing_contact_name text,
          billing_contact_email text,
          billing_contact_phone text,
          billing_currency text NOT NULL DEFAULT 'USD',
          created_at timestamptz NOT NULL DEFAULT now(),
          updated_at timestamptz NOT NULL DEFAULT now(),
          version integer NOT NULL DEFAULT 1,
          CONSTRAINT ck_tcp_billing_currency CHECK (billing_currency ~ '^[A-Z]{3}$'),
          CONSTRAINT ck_tcp_lead_source CHECK (lead_source IS NULL OR btrim(lead_source) <> ''),
          CONSTRAINT ck_tcp_primary_email CHECK (
            primary_contact_email IS NULL OR position('@' in primary_contact_email) > 1)
        )
        """
    )
    _x(
        "CREATE TRIGGER trg_tenant_customer_profiles_updated_at "
        "BEFORE UPDATE ON tenant_customer_profiles "
        "FOR EACH ROW EXECUTE FUNCTION set_updated_at()"
    )
    _platform_rls("tenant_customer_profiles", "SELECT, INSERT, UPDATE")

    _x(
        """
        CREATE TABLE platform_admin_invitations (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          admin_id uuid NOT NULL REFERENCES platform_admins (id) ON DELETE CASCADE,
          token_hash text NOT NULL,
          expires_at timestamptz NOT NULL,
          accepted_at timestamptz,
          created_by uuid REFERENCES platform_admins (id),
          created_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_platform_admin_invitations_token UNIQUE (token_hash)
        )
        """
    )
    _x("CREATE INDEX ix_platform_admin_invitations_admin ON platform_admin_invitations (admin_id)")
    _platform_rls("platform_admin_invitations", "SELECT, INSERT, UPDATE")


def downgrade() -> None:
    _x("DROP TABLE IF EXISTS platform_admin_invitations")
    _x("DROP TABLE IF EXISTS tenant_customer_profiles")
    _x("DROP TABLE IF EXISTS platform_admin_roles")
