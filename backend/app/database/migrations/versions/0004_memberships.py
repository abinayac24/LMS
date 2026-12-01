"""organization_memberships, workspace_memberships, and the users read policy.

Identity (users) is separate from membership. Membership grants no data access by itself.

Revision ID: 0004
Revises: 0003
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        -- ====================== organization_memberships (organization-scoped) ===============
        CREATE TABLE organization_memberships (
            id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            organization_id uuid NOT NULL REFERENCES organizations (id),
            user_id         uuid NOT NULL REFERENCES users (id),
            status          text NOT NULL DEFAULT 'ACTIVE',
            created_at      timestamptz NOT NULL DEFAULT now(),
            updated_at      timestamptz NOT NULL DEFAULT now(),
            created_by      uuid REFERENCES users (id),
            updated_by      uuid REFERENCES users (id),
            deleted_at      timestamptz,
            version         integer NOT NULL DEFAULT 1,
            CONSTRAINT ck_organization_memberships_status
                CHECK (status IN ('INVITED', 'ACTIVE', 'SUSPENDED', 'REMOVED'))
        );
        CREATE INDEX ix_organization_memberships_organization_id
            ON organization_memberships (organization_id);
        CREATE INDEX ix_organization_memberships_user_id ON organization_memberships (user_id);
        CREATE UNIQUE INDEX uq_organization_memberships_active
            ON organization_memberships (organization_id, user_id) WHERE deleted_at IS NULL;

        CREATE TRIGGER trg_organization_memberships_touch BEFORE UPDATE ON organization_memberships
            FOR EACH ROW EXECUTE FUNCTION touch_row();
        CREATE TRIGGER trg_organization_memberships_immutable BEFORE UPDATE ON organization_memberships
            FOR EACH ROW EXECUTE FUNCTION prevent_column_change('id', 'organization_id', 'user_id');

        ALTER TABLE organization_memberships ENABLE ROW LEVEL SECURITY;
        ALTER TABLE organization_memberships FORCE ROW LEVEL SECURITY;
        GRANT SELECT, INSERT, UPDATE ON organization_memberships TO agnohire_app;
        GRANT SELECT, INSERT, UPDATE ON organization_memberships TO agnohire_platform;
        -- Organization-only context (no workspace). Workspace context never sees these rows.
        CREATE POLICY om_app_org_select ON organization_memberships FOR SELECT TO agnohire_app
            USING (organization_id = app_organization_id() AND app_workspace_id() IS NULL);
        CREATE POLICY om_app_org_insert ON organization_memberships FOR INSERT TO agnohire_app
            WITH CHECK (organization_id = app_organization_id() AND app_workspace_id() IS NULL);
        CREATE POLICY om_app_org_update ON organization_memberships FOR UPDATE TO agnohire_app
            USING (organization_id = app_organization_id() AND app_workspace_id() IS NULL)
            WITH CHECK (organization_id = app_organization_id() AND app_workspace_id() IS NULL);
        -- A user may read their OWN membership rows (lets Phase 2 resolve memberships before a
        -- workspace is chosen). Own rows only, never anyone else's.
        CREATE POLICY om_app_self_select ON organization_memberships FOR SELECT TO agnohire_app
            USING (user_id = app_user_id());
        CREATE POLICY om_platform_all ON organization_memberships FOR ALL TO agnohire_platform
            USING (true) WITH CHECK (true);

        -- ======================= workspace_memberships (workspace-scoped) ====================
        CREATE TABLE workspace_memberships (
            id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            organization_id uuid NOT NULL,
            workspace_id    uuid NOT NULL,
            user_id         uuid NOT NULL REFERENCES users (id),
            status          text NOT NULL DEFAULT 'ACTIVE',
            created_at      timestamptz NOT NULL DEFAULT now(),
            updated_at      timestamptz NOT NULL DEFAULT now(),
            created_by      uuid REFERENCES users (id),
            updated_by      uuid REFERENCES users (id),
            deleted_at      timestamptz,
            version         integer NOT NULL DEFAULT 1,
            CONSTRAINT fk_workspace_memberships_workspace_organization
                FOREIGN KEY (workspace_id, organization_id)
                REFERENCES workspaces (id, organization_id),
            CONSTRAINT ck_workspace_memberships_status
                CHECK (status IN ('INVITED', 'ACTIVE', 'SUSPENDED', 'REMOVED'))
        );
        CREATE INDEX ix_workspace_memberships_organization_id ON workspace_memberships (organization_id);
        CREATE INDEX ix_workspace_memberships_workspace_id ON workspace_memberships (workspace_id);
        CREATE INDEX ix_workspace_memberships_user_id ON workspace_memberships (user_id);
        CREATE UNIQUE INDEX uq_workspace_memberships_active
            ON workspace_memberships (workspace_id, user_id) WHERE deleted_at IS NULL;

        CREATE TRIGGER trg_workspace_memberships_touch BEFORE UPDATE ON workspace_memberships
            FOR EACH ROW EXECUTE FUNCTION touch_row();
        CREATE TRIGGER trg_workspace_memberships_immutable BEFORE UPDATE ON workspace_memberships
            FOR EACH ROW EXECUTE FUNCTION
            prevent_column_change('id', 'organization_id', 'workspace_id', 'user_id');

        ALTER TABLE workspace_memberships ENABLE ROW LEVEL SECURITY;
        ALTER TABLE workspace_memberships FORCE ROW LEVEL SECURITY;
        GRANT SELECT, INSERT, UPDATE ON workspace_memberships TO agnohire_app;
        GRANT SELECT, INSERT, UPDATE ON workspace_memberships TO agnohire_platform;
        CREATE POLICY wm_app_workspace ON workspace_memberships FOR ALL TO agnohire_app
            USING (workspace_id = app_workspace_id() AND organization_id = app_organization_id())
            WITH CHECK (workspace_id = app_workspace_id() AND organization_id = app_organization_id());
        CREATE POLICY wm_app_self_select ON workspace_memberships FOR SELECT TO agnohire_app
            USING (user_id = app_user_id());
        CREATE POLICY wm_platform_all ON workspace_memberships FOR ALL TO agnohire_platform
            USING (true) WITH CHECK (true);

        -- ============================= users: app read policy ================================
        -- A user row is visible to the app role when it is the caller, a member of the current
        -- workspace, or (organization-only context) a member of the current organization.
        -- Organization membership is NOT consulted in workspace context.
        CREATE POLICY users_app_select ON users FOR SELECT TO agnohire_app
            USING (
                id = app_user_id()
                OR EXISTS (
                    SELECT 1 FROM workspace_memberships wm
                    WHERE wm.user_id = users.id
                      AND wm.workspace_id = app_workspace_id()
                      AND wm.organization_id = app_organization_id()
                      AND wm.deleted_at IS NULL)
                OR (app_workspace_id() IS NULL AND EXISTS (
                    SELECT 1 FROM organization_memberships om
                    WHERE om.user_id = users.id
                      AND om.organization_id = app_organization_id()
                      AND om.deleted_at IS NULL))
            );
        """
    )


def downgrade() -> None:
    op.execute("DROP POLICY IF EXISTS users_app_select ON users")
    op.execute("DROP TABLE IF EXISTS workspace_memberships")
    op.execute("DROP TABLE IF EXISTS organization_memberships")
