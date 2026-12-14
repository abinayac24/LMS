"""audit_events: append-only, enforced in the database.

No UPDATE/DELETE/TRUNCATE for any role, including owner and superuser: triggers (ENABLE ALWAYS, so
they also fire under session_replication_role = replica) plus no privileges for app/platform.
Limitation (ADR-0021): a superuser or the table owner can still disable the triggers by DDL.

Revision ID: 0006
Revises: 0005
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE audit_events (
            id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            occurred_at     timestamptz NOT NULL DEFAULT now(),
            -- Only a user id is stored (no personal data), so erasure requests can be met by
            -- pseudonymizing the user, not by editing audit rows (ADR-0021).
            actor_user_id   uuid REFERENCES users (id),
            organization_id uuid REFERENCES organizations (id),
            workspace_id    uuid,
            action          text NOT NULL,
            resource_type   text NOT NULL,
            resource_id     uuid,
            request_id      text,
            ip_address      inet,
            before_values   jsonb,
            after_values    jsonb,
            reason          text,
            CONSTRAINT fk_audit_events_workspace_organization
                FOREIGN KEY (workspace_id, organization_id)
                REFERENCES workspaces (id, organization_id),
            CONSTRAINT ck_audit_events_workspace_needs_org
                CHECK (workspace_id IS NULL OR organization_id IS NOT NULL),
            CONSTRAINT ck_audit_events_action CHECK (btrim(action) <> ''),
            CONSTRAINT ck_audit_events_resource_type CHECK (btrim(resource_type) <> '')
        );
        CREATE INDEX ix_audit_events_organization_occurred ON audit_events (organization_id, occurred_at);
        CREATE INDEX ix_audit_events_workspace_occurred ON audit_events (workspace_id, occurred_at);
        CREATE INDEX ix_audit_events_actor_user_id ON audit_events (actor_user_id);

        CREATE FUNCTION audit_events_reject_change() RETURNS trigger
        LANGUAGE plpgsql
        SET search_path = pg_catalog, pg_temp
        AS $$
        BEGIN
            RAISE EXCEPTION 'audit_events is append-only (% is not allowed)', TG_OP
                USING ERRCODE = 'restrict_violation';
        END
        $$;

        CREATE TRIGGER trg_audit_events_no_update_delete BEFORE UPDATE OR DELETE ON audit_events
            FOR EACH ROW EXECUTE FUNCTION audit_events_reject_change();
        CREATE TRIGGER trg_audit_events_no_truncate BEFORE TRUNCATE ON audit_events
            FOR EACH STATEMENT EXECUTE FUNCTION audit_events_reject_change();
        ALTER TABLE audit_events ENABLE ALWAYS TRIGGER trg_audit_events_no_update_delete;
        ALTER TABLE audit_events ENABLE ALWAYS TRIGGER trg_audit_events_no_truncate;

        ALTER TABLE audit_events ENABLE ROW LEVEL SECURITY;
        ALTER TABLE audit_events FORCE ROW LEVEL SECURITY;
        REVOKE ALL ON audit_events FROM PUBLIC;
        GRANT SELECT, INSERT ON audit_events TO agnohire_app, agnohire_platform;

        -- The app role sees/writes only events of exactly its own context: a workspace context
        -- gets that workspace's events; an organization-only context gets organization-level
        -- events (workspace_id IS NULL), never its workspaces' events.
        CREATE POLICY audit_app_select ON audit_events FOR SELECT TO agnohire_app
            USING (organization_id = app_organization_id()
                   AND workspace_id IS NOT DISTINCT FROM app_workspace_id());
        CREATE POLICY audit_app_insert ON audit_events FOR INSERT TO agnohire_app
            WITH CHECK (organization_id = app_organization_id()
                        AND workspace_id IS NOT DISTINCT FROM app_workspace_id());
        CREATE POLICY audit_platform_select ON audit_events FOR SELECT TO agnohire_platform
            USING (true);
        CREATE POLICY audit_platform_insert ON audit_events FOR INSERT TO agnohire_platform
            WITH CHECK (true);
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS audit_events")
    op.execute("DROP FUNCTION IF EXISTS audit_events_reject_change()")
