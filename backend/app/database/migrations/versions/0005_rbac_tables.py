"""roles, permissions, role_permissions (tables only; the RBAC/ABAC engine is Phase 2+).

role_permissions has no tenant columns: it inherits its scope from its role, and its RLS policies
test the role through an EXISTS on `roles` (which is itself under RLS). See ADR-0019.

Revision ID: 0005
Revises: 0004
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Roles the app role may create/modify: non-system organization/workspace roles of the current
# context. `{a}` is the table alias.
WRITABLE = """(
    {a}.is_system = false
    AND {a}.organization_id = app_organization_id()
    AND (
        ({a}.scope = 'workspace' AND {a}.workspace_id = app_workspace_id())
        OR ({a}.scope = 'organization' AND {a}.workspace_id IS NULL AND app_workspace_id() IS NULL)
    )
)"""


def upgrade() -> None:
    roles_writable = WRITABLE.format(a="roles")
    r_writable = WRITABLE.format(a="r")
    op.execute(
        f"""
        -- ======================= permissions (global catalog, no tenant data) ================
        CREATE TABLE permissions (
            id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            code        text NOT NULL,
            description text NOT NULL DEFAULT '',
            created_at  timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_permissions_code UNIQUE (code),
            CONSTRAINT ck_permissions_code CHECK (code ~ '^[a-z][a-z0-9_]*(\\.[a-z][a-z0-9_]*)+$')
        );
        GRANT SELECT ON permissions TO agnohire_app;
        GRANT SELECT, INSERT, UPDATE ON permissions TO agnohire_platform;

        -- ================================ roles (scoped) =====================================
        CREATE TABLE roles (
            id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            scope           text NOT NULL,
            organization_id uuid REFERENCES organizations (id),
            workspace_id    uuid,
            code            text NOT NULL,
            name            text NOT NULL,
            is_system       boolean NOT NULL DEFAULT false,
            created_at      timestamptz NOT NULL DEFAULT now(),
            updated_at      timestamptz NOT NULL DEFAULT now(),
            created_by      uuid REFERENCES users (id),
            updated_by      uuid REFERENCES users (id),
            deleted_at      timestamptz,
            version         integer NOT NULL DEFAULT 1,
            -- MATCH SIMPLE: not checked for platform/organization roles (workspace_id NULL);
            -- the scope matrix below makes that safe.
            CONSTRAINT fk_roles_workspace_organization
                FOREIGN KEY (workspace_id, organization_id)
                REFERENCES workspaces (id, organization_id),
            CONSTRAINT ck_roles_scope_matrix CHECK (
                (scope = 'platform' AND organization_id IS NULL AND workspace_id IS NULL)
                OR (scope = 'organization' AND organization_id IS NOT NULL AND workspace_id IS NULL)
                OR (scope = 'workspace' AND organization_id IS NOT NULL AND workspace_id IS NOT NULL)),
            CONSTRAINT ck_roles_code CHECK (code ~ '^[a-z][a-z0-9_]{{1,63}}$'),
            CONSTRAINT ck_roles_name CHECK (btrim(name) <> '')
        );
        CREATE INDEX ix_roles_organization_id ON roles (organization_id);
        CREATE INDEX ix_roles_workspace_id ON roles (workspace_id);
        CREATE UNIQUE INDEX uq_roles_platform_code_active ON roles (code)
            WHERE scope = 'platform' AND deleted_at IS NULL;
        CREATE UNIQUE INDEX uq_roles_organization_code_active ON roles (organization_id, code)
            WHERE scope = 'organization' AND deleted_at IS NULL;
        CREATE UNIQUE INDEX uq_roles_workspace_code_active ON roles (workspace_id, code)
            WHERE scope = 'workspace' AND deleted_at IS NULL;

        CREATE TRIGGER trg_roles_touch BEFORE UPDATE ON roles
            FOR EACH ROW EXECUTE FUNCTION touch_row();
        CREATE TRIGGER trg_roles_immutable BEFORE UPDATE ON roles
            FOR EACH ROW EXECUTE FUNCTION
            prevent_column_change('id', 'scope', 'organization_id', 'workspace_id');

        ALTER TABLE roles ENABLE ROW LEVEL SECURITY;
        ALTER TABLE roles FORCE ROW LEVEL SECURITY;
        GRANT SELECT, INSERT, UPDATE ON roles TO agnohire_app;
        GRANT SELECT, INSERT, UPDATE ON roles TO agnohire_platform;
        -- Visible: platform roles (system definitions), the current organization's roles
        -- (configuration inherits downward), and the current workspace's roles.
        -- Platform roles need SOME context too: with no context at all nothing is visible.
        CREATE POLICY roles_app_select ON roles FOR SELECT TO agnohire_app
            USING (
                (scope = 'platform'
                    AND (app_organization_id() IS NOT NULL OR app_user_id() IS NOT NULL))
                OR (scope = 'organization' AND organization_id = app_organization_id())
                OR (scope = 'workspace' AND workspace_id = app_workspace_id()
                    AND organization_id = app_organization_id())
            );
        CREATE POLICY roles_app_insert ON roles FOR INSERT TO agnohire_app
            WITH CHECK {roles_writable};
        CREATE POLICY roles_app_update ON roles FOR UPDATE TO agnohire_app
            USING {roles_writable} WITH CHECK {roles_writable};
        CREATE POLICY roles_platform_all ON roles FOR ALL TO agnohire_platform
            USING (true) WITH CHECK (true);

        -- ===================== role_permissions (scope inherited from role) ==================
        CREATE TABLE role_permissions (
            role_id       uuid NOT NULL REFERENCES roles (id),
            permission_id uuid NOT NULL REFERENCES permissions (id),
            created_at    timestamptz NOT NULL DEFAULT now(),
            created_by    uuid REFERENCES users (id),
            PRIMARY KEY (role_id, permission_id)
        );
        CREATE INDEX ix_role_permissions_permission_id ON role_permissions (permission_id);
        CREATE TRIGGER trg_role_permissions_immutable BEFORE UPDATE ON role_permissions
            FOR EACH ROW EXECUTE FUNCTION prevent_column_change('role_id', 'permission_id');

        ALTER TABLE role_permissions ENABLE ROW LEVEL SECURITY;
        ALTER TABLE role_permissions FORCE ROW LEVEL SECURITY;
        -- Pure join rows: removal is a hard DELETE (audited), the only app DELETE grant in Phase 1.
        GRANT SELECT, INSERT, DELETE ON role_permissions TO agnohire_app;
        GRANT SELECT, INSERT, DELETE ON role_permissions TO agnohire_platform;
        -- The subquery on roles runs under the caller's RLS, so visibility follows the role's.
        CREATE POLICY rp_app_select ON role_permissions FOR SELECT TO agnohire_app
            USING (EXISTS (SELECT 1 FROM roles r WHERE r.id = role_permissions.role_id));
        CREATE POLICY rp_app_insert ON role_permissions FOR INSERT TO agnohire_app
            WITH CHECK (EXISTS (
                SELECT 1 FROM roles r WHERE r.id = role_permissions.role_id AND {r_writable}));
        CREATE POLICY rp_app_delete ON role_permissions FOR DELETE TO agnohire_app
            USING (EXISTS (
                SELECT 1 FROM roles r WHERE r.id = role_permissions.role_id AND {r_writable}));
        CREATE POLICY rp_platform_all ON role_permissions FOR ALL TO agnohire_platform
            USING (true) WITH CHECK (true);
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS role_permissions")
    op.execute("DROP TABLE IF EXISTS roles")
    op.execute("DROP TABLE IF EXISTS permissions")
