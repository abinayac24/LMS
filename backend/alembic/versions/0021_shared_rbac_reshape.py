"""Shared RBAC, step 2: ``roles`` / ``role_permissions`` hold BOTH the 5173 and the 5172 side.

Revision ID: 0021
Revises: 0020

A role is either a tenant role (``scope = 'tenant'``, ``tenant_id`` set: exactly as before) or a
platform role (``scope = 'platform'``, ``tenant_id`` NULL: the super-admin console on 5172).

Isolation is enforced by the database, not by application code:

* CHECK matrix: platform <=> ``tenant_id IS NULL``.
* ``role_permissions`` carries the same ``scope`` and two composite FKs, ``(role_id, scope) ->
  roles(id, scope)`` and ``(permission_id, scope) -> permissions(id, audience)``. A tenant
  permission can never be attached to a platform role and a platform permission never to a tenant
  role, whatever a route does.
* RLS (ENABLE + FORCE, unchanged for ``lms_app``): tenant rows need ``app_tenant_id()``; platform
  rows need the platform flag AND no tenant bound. A tenant session never sees a platform role, and
  a platform session that has switched to a tenant (provisioning) does not see platform roles
  either, so tenant queries there return exactly what they returned before.
* Triggers: scope/tenant of a role never change; seeded (system) platform roles cannot be renamed,
  deactivated or deleted, and their permission links only change while the seeding flag
  ``app.platform_seed`` is on (set by ``sync_platform_rbac`` and tests only).

Downgrade removes every platform role/link (run 0022's downgrade first: it owns
``platform_admin_roles``) and restores the previous constraints and policy.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0021"
down_revision: str | None = "0020"
branch_labels: None = None
depends_on: None = None

_VISIBLE = (
    "(scope = 'tenant' AND tenant_id = app_tenant_id()) "
    "OR (scope = 'platform' AND app_is_platform() AND app_tenant_id() IS NULL)"
)


def _x(sql: str) -> None:
    op.execute(sa.text(sql))


def upgrade() -> None:
    # ------------------------------------------------------------------------- roles
    _x("ALTER TABLE roles ALTER COLUMN tenant_id DROP NOT NULL")
    _x(
        "ALTER TABLE roles ADD CONSTRAINT ck_roles_scope_matrix CHECK ("
        "(scope = 'tenant' AND tenant_id IS NOT NULL) "
        "OR (scope = 'platform' AND tenant_id IS NULL))"
    )
    _x("CREATE UNIQUE INDEX uq_roles_platform_key ON roles (key) WHERE scope = 'platform'")
    _x(
        "CREATE UNIQUE INDEX uq_roles_platform_name_ci ON roles (lower(name)) "
        "WHERE scope = 'platform'"
    )

    _x("DROP POLICY tenant_isolation ON roles")
    _x(f"CREATE POLICY scope_isolation ON roles USING ({_VISIBLE}) WITH CHECK ({_VISIBLE})")

    # --------------------------------------------------------------- role_permissions
    _x("ALTER TABLE role_permissions DROP CONSTRAINT role_permissions_pkey")
    _x("ALTER TABLE role_permissions ALTER COLUMN tenant_id DROP NOT NULL")
    _x("ALTER TABLE role_permissions ADD PRIMARY KEY (role_id, permission_id)")
    _x("CREATE INDEX ix_role_permissions_tenant_role ON role_permissions (tenant_id, role_id)")
    _x(
        "ALTER TABLE role_permissions ADD CONSTRAINT ck_role_permissions_scope_matrix CHECK ("
        "(scope = 'tenant' AND tenant_id IS NOT NULL) "
        "OR (scope = 'platform' AND tenant_id IS NULL))"
    )
    _x(
        "ALTER TABLE role_permissions ADD CONSTRAINT fk_role_permissions_role_scope "
        "FOREIGN KEY (role_id, scope) REFERENCES roles (id, scope) ON DELETE CASCADE"
    )
    _x(
        "ALTER TABLE role_permissions ADD CONSTRAINT fk_role_permissions_permission_audience "
        "FOREIGN KEY (permission_id, scope) REFERENCES permissions (id, audience)"
    )
    _x("DROP POLICY tenant_isolation ON role_permissions")
    _x(
        f"CREATE POLICY scope_isolation ON role_permissions USING ({_VISIBLE}) "
        f"WITH CHECK ({_VISIBLE})"
    )

    # ---------------------------------------------------------------------- triggers
    _x(
        """
        CREATE FUNCTION roles_scope_guard() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
          IF TG_OP = 'DELETE' THEN
            IF OLD.scope = 'platform' AND OLD.is_system THEN
              RAISE EXCEPTION 'system platform roles cannot be deleted'
                USING ERRCODE = 'integrity_constraint_violation';
            END IF;
            RETURN OLD;
          END IF;
          IF NEW.scope IS DISTINCT FROM OLD.scope OR NEW.tenant_id IS DISTINCT FROM OLD.tenant_id THEN
            RAISE EXCEPTION 'a role never changes its scope or tenant'
              USING ERRCODE = 'integrity_constraint_violation';
          END IF;
          IF OLD.scope = 'platform' AND OLD.is_system AND (
               NEW.key IS DISTINCT FROM OLD.key OR NEW.name IS DISTINCT FROM OLD.name
               OR NEW.is_system IS DISTINCT FROM OLD.is_system
               OR NEW.status IS DISTINCT FROM OLD.status) THEN
            RAISE EXCEPTION 'system platform roles are immutable'
              USING ERRCODE = 'integrity_constraint_violation';
          END IF;
          RETURN NEW;
        END $$
        """
    )
    _x(
        "CREATE TRIGGER trg_roles_scope_guard BEFORE UPDATE OR DELETE ON roles "
        "FOR EACH ROW EXECUTE FUNCTION roles_scope_guard()"
    )
    _x(
        """
        CREATE FUNCTION role_permissions_system_guard() RETURNS trigger LANGUAGE plpgsql AS $$
        DECLARE
          rec role_permissions;
        BEGIN
          rec := CASE WHEN TG_OP = 'DELETE' THEN OLD ELSE NEW END;
          IF rec.scope = 'platform'
             AND COALESCE(current_setting('app.platform_seed', true), '') <> 'on'
             AND EXISTS (SELECT 1 FROM roles r WHERE r.id = rec.role_id AND r.is_system) THEN
            RAISE EXCEPTION 'permissions of a system platform role cannot be changed'
              USING ERRCODE = 'integrity_constraint_violation';
          END IF;
          RETURN rec;
        END $$
        """
    )
    _x(
        "CREATE TRIGGER trg_role_permissions_system_guard "
        "BEFORE INSERT OR DELETE ON role_permissions "
        "FOR EACH ROW EXECUTE FUNCTION role_permissions_system_guard()"
    )


def downgrade() -> None:
    _x("SELECT set_config('app.platform', 'on', true)")
    _x("SELECT set_config('app.platform_seed', 'on', true)")
    _x("DROP TRIGGER IF EXISTS trg_role_permissions_system_guard ON role_permissions")
    _x("DROP FUNCTION IF EXISTS role_permissions_system_guard()")
    _x("DROP TRIGGER IF EXISTS trg_roles_scope_guard ON roles")
    _x("DROP FUNCTION IF EXISTS roles_scope_guard()")
    _x("DELETE FROM role_permissions WHERE scope = 'platform'")
    _x("DELETE FROM roles WHERE scope = 'platform'")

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
