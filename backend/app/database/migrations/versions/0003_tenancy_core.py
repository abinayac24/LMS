"""organizations, workspaces, institutions (core columns only; profile fields come later).

Revision ID: 0003
Revises: 0002
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        r"""
        -- ======================= organizations (platform-wide registry) ======================
        CREATE TABLE organizations (
            id                  uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            name                text NOT NULL,
            code                text NOT NULL,
            type                text NOT NULL,
            status              text NOT NULL DEFAULT 'ACTIVE',
            provisioning_status text NOT NULL DEFAULT 'PENDING',
            timezone            text NOT NULL DEFAULT 'UTC',
            locale              text NOT NULL DEFAULT 'en',
            max_workspaces      integer NOT NULL DEFAULT 1,
            created_at          timestamptz NOT NULL DEFAULT now(),
            updated_at          timestamptz NOT NULL DEFAULT now(),
            created_by          uuid REFERENCES users (id),
            updated_by          uuid REFERENCES users (id),
            deleted_at          timestamptz,
            version             integer NOT NULL DEFAULT 1,
            CONSTRAINT ck_organizations_name CHECK (btrim(name) <> ''),
            CONSTRAINT ck_organizations_code CHECK (code ~ '^[A-Z0-9][A-Z0-9_-]{1,31}$'),
            CONSTRAINT ck_organizations_type CHECK (btrim(type) <> ''),
            CONSTRAINT ck_organizations_status CHECK (status IN ('ACTIVE', 'SUSPENDED', 'INACTIVE')),
            CONSTRAINT ck_organizations_provisioning_status
                CHECK (provisioning_status IN ('PENDING', 'PROVISIONING', 'READY', 'FAILED')),
            CONSTRAINT ck_organizations_timezone CHECK (btrim(timezone) <> ''),
            CONSTRAINT ck_organizations_locale CHECK (btrim(locale) <> ''),
            CONSTRAINT ck_organizations_max_workspaces CHECK (max_workspaces >= 0)
        );
        CREATE UNIQUE INDEX uq_organizations_code_active ON organizations (code)
            WHERE deleted_at IS NULL;

        CREATE TRIGGER trg_organizations_touch BEFORE UPDATE ON organizations
            FOR EACH ROW EXECUTE FUNCTION touch_row();
        CREATE TRIGGER trg_organizations_immutable BEFORE UPDATE ON organizations
            FOR EACH ROW EXECUTE FUNCTION prevent_column_change('id', 'code');

        ALTER TABLE organizations ENABLE ROW LEVEL SECURITY;
        ALTER TABLE organizations FORCE ROW LEVEL SECURITY;
        GRANT SELECT ON organizations TO agnohire_app;
        GRANT SELECT, INSERT, UPDATE ON organizations TO agnohire_platform;
        CREATE POLICY organizations_app_select ON organizations FOR SELECT TO agnohire_app
            USING (id = app_organization_id());
        CREATE POLICY organizations_platform_all ON organizations FOR ALL TO agnohire_platform
            USING (true) WITH CHECK (true);

        -- ===================== workspaces (security boundary; registry rows) =================
        CREATE TABLE workspaces (
            id                  uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            organization_id     uuid NOT NULL REFERENCES organizations (id),
            name                text NOT NULL,
            code                text NOT NULL,
            status              text NOT NULL DEFAULT 'ACTIVE',
            provisioning_status text NOT NULL DEFAULT 'PENDING',
            timezone            text NOT NULL DEFAULT 'UTC',
            locale              text NOT NULL DEFAULT 'en',
            subdomain           text,
            created_at          timestamptz NOT NULL DEFAULT now(),
            updated_at          timestamptz NOT NULL DEFAULT now(),
            created_by          uuid REFERENCES users (id),
            updated_by          uuid REFERENCES users (id),
            deleted_at          timestamptz,
            version             integer NOT NULL DEFAULT 1,
            -- Target of composite FKs: a tenant row's (workspace_id, organization_id) must be a
            -- real workspace of that organization.
            CONSTRAINT uq_workspaces_id_organization UNIQUE (id, organization_id),
            CONSTRAINT ck_workspaces_name CHECK (btrim(name) <> ''),
            CONSTRAINT ck_workspaces_code CHECK (code ~ '^[A-Z0-9][A-Z0-9_-]{1,31}$'),
            CONSTRAINT ck_workspaces_status CHECK (status IN ('ACTIVE', 'SUSPENDED', 'INACTIVE')),
            CONSTRAINT ck_workspaces_provisioning_status
                CHECK (provisioning_status IN ('PENDING', 'PROVISIONING', 'READY', 'FAILED')),
            CONSTRAINT ck_workspaces_timezone CHECK (btrim(timezone) <> ''),
            CONSTRAINT ck_workspaces_locale CHECK (btrim(locale) <> ''),
            CONSTRAINT ck_workspaces_subdomain
                CHECK (subdomain IS NULL OR subdomain ~ '^[a-z0-9][a-z0-9-]{1,61}[a-z0-9]$')
        );
        CREATE INDEX ix_workspaces_organization_id ON workspaces (organization_id);
        -- Workspace code is unique within its organization; subdomain is unique platform-wide.
        CREATE UNIQUE INDEX uq_workspaces_org_code_active ON workspaces (organization_id, code)
            WHERE deleted_at IS NULL;
        CREATE UNIQUE INDEX uq_workspaces_subdomain_active ON workspaces (subdomain)
            WHERE deleted_at IS NULL AND subdomain IS NOT NULL;

        -- Per-organization workspace limit (organizations.max_workspaces), race-free: the
        -- organization row is locked while counting. Soft-deleted workspaces do not count.
        CREATE FUNCTION enforce_workspace_limit() RETURNS trigger
        LANGUAGE plpgsql
        SET search_path = pg_catalog, pg_temp
        AS $$
        DECLARE
            org_limit integer;
            org_deleted timestamptz;
            current_count integer;
        BEGIN
            IF NEW.deleted_at IS NOT NULL THEN
                RETURN NEW;
            END IF;
            SELECT o.max_workspaces, o.deleted_at INTO org_limit, org_deleted
            FROM public.organizations o WHERE o.id = NEW.organization_id FOR UPDATE;
            IF NOT FOUND THEN
                RETURN NEW;  -- the foreign key reports the missing organization
            END IF;
            IF org_deleted IS NOT NULL THEN
                RAISE EXCEPTION 'cannot create a workspace in a deleted organization'
                    USING ERRCODE = 'check_violation';
            END IF;
            SELECT count(*) INTO current_count FROM public.workspaces w
            WHERE w.organization_id = NEW.organization_id AND w.deleted_at IS NULL;
            IF current_count >= org_limit THEN
                RAISE EXCEPTION 'workspace limit (%) reached for organization', org_limit
                    USING ERRCODE = 'check_violation';
            END IF;
            RETURN NEW;
        END
        $$;

        CREATE TRIGGER trg_workspaces_limit BEFORE INSERT ON workspaces
            FOR EACH ROW EXECUTE FUNCTION enforce_workspace_limit();
        CREATE TRIGGER trg_workspaces_touch BEFORE UPDATE ON workspaces
            FOR EACH ROW EXECUTE FUNCTION touch_row();
        CREATE TRIGGER trg_workspaces_immutable BEFORE UPDATE ON workspaces
            FOR EACH ROW EXECUTE FUNCTION prevent_column_change('id', 'organization_id', 'code');

        ALTER TABLE workspaces ENABLE ROW LEVEL SECURITY;
        ALTER TABLE workspaces FORCE ROW LEVEL SECURITY;
        GRANT SELECT ON workspaces TO agnohire_app;
        GRANT SELECT, INSERT, UPDATE ON workspaces TO agnohire_platform;
        -- Workspace context sees only its own row; organization-only context sees the
        -- organization's workspace registry rows (profile, not workspace data).
        CREATE POLICY workspaces_app_select ON workspaces FOR SELECT TO agnohire_app
            USING (organization_id = app_organization_id()
                   AND (app_workspace_id() IS NULL OR id = app_workspace_id()));
        CREATE POLICY workspaces_platform_all ON workspaces FOR ALL TO agnohire_platform
            USING (true) WITH CHECK (true);

        -- ===================== institutions (workspace-scoped, profile only) =================
        CREATE TABLE institutions (
            id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            organization_id  uuid NOT NULL,
            workspace_id     uuid NOT NULL,
            name             text NOT NULL,
            code             text NOT NULL,
            institution_type text NOT NULL,
            status           text NOT NULL DEFAULT 'ACTIVE',
            -- Plain column: the application enforces one primary institution per workspace at
            -- launch; the schema deliberately allows several (ADR-0002).
            is_primary       boolean NOT NULL DEFAULT false,
            created_at       timestamptz NOT NULL DEFAULT now(),
            updated_at       timestamptz NOT NULL DEFAULT now(),
            created_by       uuid REFERENCES users (id),
            updated_by       uuid REFERENCES users (id),
            deleted_at       timestamptz,
            version          integer NOT NULL DEFAULT 1,
            CONSTRAINT fk_institutions_workspace_organization
                FOREIGN KEY (workspace_id, organization_id)
                REFERENCES workspaces (id, organization_id),
            -- Target of composite FKs from later tenant tables (same pattern everywhere).
            CONSTRAINT uq_institutions_id_workspace_organization
                UNIQUE (id, workspace_id, organization_id),
            CONSTRAINT ck_institutions_name CHECK (btrim(name) <> ''),
            CONSTRAINT ck_institutions_code CHECK (code ~ '^[A-Z0-9][A-Z0-9_-]{1,31}$'),
            CONSTRAINT ck_institutions_type CHECK (btrim(institution_type) <> ''),
            CONSTRAINT ck_institutions_status CHECK (status IN ('ACTIVE', 'SUSPENDED', 'INACTIVE'))
        );
        CREATE INDEX ix_institutions_organization_id ON institutions (organization_id);
        CREATE INDEX ix_institutions_workspace_id ON institutions (workspace_id);
        CREATE UNIQUE INDEX uq_institutions_workspace_code_active ON institutions (workspace_id, code)
            WHERE deleted_at IS NULL;

        CREATE TRIGGER trg_institutions_touch BEFORE UPDATE ON institutions
            FOR EACH ROW EXECUTE FUNCTION touch_row();
        CREATE TRIGGER trg_institutions_immutable BEFORE UPDATE ON institutions
            FOR EACH ROW EXECUTE FUNCTION prevent_column_change('id', 'organization_id', 'workspace_id');

        ALTER TABLE institutions ENABLE ROW LEVEL SECURITY;
        ALTER TABLE institutions FORCE ROW LEVEL SECURITY;
        GRANT SELECT, INSERT, UPDATE ON institutions TO agnohire_app;
        GRANT SELECT, INSERT, UPDATE ON institutions TO agnohire_platform;
        CREATE POLICY institutions_app_workspace ON institutions FOR ALL TO agnohire_app
            USING (workspace_id = app_workspace_id() AND organization_id = app_organization_id())
            WITH CHECK (workspace_id = app_workspace_id() AND organization_id = app_organization_id());
        -- Organization-context READ branch so Org Admins can see their workspaces' institution
        -- PROFILES. SELECT only, and it must not be copied to academic-structure tables
        -- (guarded by tests/db/test_policy_allowlist.py; ADR-0018).
        CREATE POLICY institutions_app_org_select ON institutions FOR SELECT TO agnohire_app
            USING (organization_id = app_organization_id() AND app_workspace_id() IS NULL);
        CREATE POLICY institutions_platform_all ON institutions FOR ALL TO agnohire_platform
            USING (true) WITH CHECK (true);
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS institutions")
    op.execute("DROP TABLE IF EXISTS workspaces")
    op.execute("DROP FUNCTION IF EXISTS enforce_workspace_limit()")
    op.execute("DROP TABLE IF EXISTS organizations")
