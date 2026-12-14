"""invitations, and the narrow write policies that let the auth role accept one.

Accepting an invitation creates a user (or reuses one), credentials, a membership and a role
assignment, then marks the invitation ACCEPTED, all in one transaction run by the auth role. The
auth role is allowed to write those rows ONLY while the transaction names, through the
transaction-local key app.auth_invitation_id, an invitation that is PENDING and unexpired, and only
rows that match that invitation exactly: its scope, organization, workspace, role and email. A
compromised or buggy caller therefore cannot add itself to any workspace without a live invitation
for that workspace (ADR-0023, ADR-0026).

Invitation rows carry token_hash only; the app/platform roles can write it (create/resend) but
never read it back (column privileges). The token itself is derived from a server key and the
invitation id/version, so it is never stored (ADR-0026).

Org-level invitation management by organization admins has NO app policy yet: it arrives with the
organization routes in Phase 5 (ADR-0027).

Revision ID: 0010
Revises: 0009
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0010"
down_revision: str | None = "0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# "the invitation this transaction is accepting, and it is still usable"
_PENDING = (
    "i.id = auth_invitation_id() AND i.status = 'PENDING' AND i.expires_at > now()"
)


def _email_locked(user_ref: str) -> str:
    """The user row (visible to the auth role by auth_user_id) has the invitation's email."""
    return (
        f"EXISTS (SELECT 1 FROM users u WHERE u.id = {user_ref}"
        " AND u.email = i.email AND u.deleted_at IS NULL)"
    )


AUTH_AUDIT_ACTIONS = (
    "auth.login_succeeded",
    "auth.login_failed",
    "auth.logout",
    "auth.refresh",
    "auth.refresh_reuse_detected",
    "auth.session_revoked",
    "auth.account_locked",
    "auth.access_denied",
    "invitation.accepted",
    "invitation.accept_failed",
)


def upgrade() -> None:
    op.execute(
        r"""
        -- ================================ invitations ========================================
        CREATE TABLE invitations (
            id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            scope           text NOT NULL,
            organization_id uuid REFERENCES organizations (id),
            workspace_id    uuid,
            email           text NOT NULL,
            role_id         uuid NOT NULL,
            token_hash      text NOT NULL,
            token_version   integer NOT NULL DEFAULT 1,
            status          text NOT NULL DEFAULT 'PENDING',
            expires_at      timestamptz NOT NULL,
            invited_by      uuid REFERENCES users (id),
            accepted_by     uuid REFERENCES users (id),
            accepted_at     timestamptz,
            revoked_at      timestamptz,
            last_sent_at    timestamptz,
            resend_count    integer NOT NULL DEFAULT 0,
            created_at      timestamptz NOT NULL DEFAULT now(),
            updated_at      timestamptz NOT NULL DEFAULT now(),
            updated_by      uuid REFERENCES users (id),
            version         integer NOT NULL DEFAULT 1,
            CONSTRAINT uq_invitations_token_hash UNIQUE (token_hash),
            CONSTRAINT fk_invitations_workspace_organization
                FOREIGN KEY (workspace_id, organization_id)
                REFERENCES workspaces (id, organization_id),
            -- The invited role must have the same scope, organization and workspace.
            CONSTRAINT fk_invitations_role_scope
                FOREIGN KEY (role_id, scope) REFERENCES roles (id, scope),
            CONSTRAINT fk_invitations_role_organization
                FOREIGN KEY (role_id, organization_id) REFERENCES roles (id, organization_id),
            CONSTRAINT fk_invitations_role_workspace
                FOREIGN KEY (role_id, workspace_id) REFERENCES roles (id, workspace_id),
            CONSTRAINT ck_invitations_scope_matrix CHECK (
                (scope = 'platform' AND organization_id IS NULL AND workspace_id IS NULL)
                OR (scope = 'organization' AND organization_id IS NOT NULL AND workspace_id IS NULL)
                OR (scope = 'workspace' AND organization_id IS NOT NULL AND workspace_id IS NOT NULL)),
            CONSTRAINT ck_invitations_email
                CHECK (email = lower(btrim(email)) AND email ~ '^[^@\s]+@[^@\s]+$'),
            CONSTRAINT ck_invitations_token_hash CHECK (token_hash ~ '^[0-9a-f]{64}$'),
            CONSTRAINT ck_invitations_status CHECK (status IN ('PENDING', 'ACCEPTED', 'REVOKED')),
            CONSTRAINT ck_invitations_accepted CHECK (
                (status = 'ACCEPTED') = (accepted_by IS NOT NULL AND accepted_at IS NOT NULL)),
            CONSTRAINT ck_invitations_revoked CHECK ((status = 'REVOKED') = (revoked_at IS NOT NULL)),
            CONSTRAINT ck_invitations_counters CHECK (token_version >= 1 AND resend_count >= 0)
        );
        CREATE INDEX ix_invitations_organization_id ON invitations (organization_id);
        CREATE INDEX ix_invitations_workspace_id ON invitations (workspace_id);
        CREATE INDEX ix_invitations_email ON invitations (email);
        -- One pending invitation per target and email. An expired-but-pending one is renewed with
        -- "resend" (which rotates the token), not duplicated.
        CREATE UNIQUE INDEX uq_invitations_pending ON invitations (
            scope,
            COALESCE(organization_id, '00000000-0000-0000-0000-000000000000'::uuid),
            COALESCE(workspace_id, '00000000-0000-0000-0000-000000000000'::uuid),
            email) WHERE status = 'PENDING';

        -- Accepted and revoked invitations are frozen: a used token can never be revived by a
        -- resend, whichever role (or superuser) tries.
        CREATE FUNCTION invitations_guard() RETURNS trigger
        LANGUAGE plpgsql
        SET search_path = pg_catalog, pg_temp
        AS $$
        BEGIN
            IF OLD.status <> 'PENDING' THEN
                RAISE EXCEPTION 'invitation is %, it cannot be changed', OLD.status
                    USING ERRCODE = 'restrict_violation';
            END IF;
            RETURN NEW;
        END
        $$;
        CREATE TRIGGER trg_invitations_guard BEFORE UPDATE ON invitations
            FOR EACH ROW EXECUTE FUNCTION invitations_guard();
        CREATE TRIGGER trg_invitations_touch BEFORE UPDATE ON invitations
            FOR EACH ROW EXECUTE FUNCTION touch_row();
        CREATE TRIGGER trg_invitations_immutable BEFORE UPDATE ON invitations
            FOR EACH ROW EXECUTE FUNCTION prevent_column_change(
                'id', 'scope', 'organization_id', 'workspace_id', 'email', 'role_id',
                'invited_by', 'created_at');

        ALTER TABLE invitations ENABLE ROW LEVEL SECURITY;
        ALTER TABLE invitations FORCE ROW LEVEL SECURITY;

        -- App and platform roles: everything except token_hash is readable; token_hash is
        -- write-only (create sets it, resend rotates it).
        GRANT SELECT (id, scope, organization_id, workspace_id, email, role_id, token_version,
                      status, expires_at, invited_by, accepted_by, accepted_at, revoked_at,
                      last_sent_at, resend_count, created_at, updated_at, updated_by, version)
            ON invitations TO agnohire_app, agnohire_platform;
        GRANT INSERT (id, scope, organization_id, workspace_id, email, role_id, token_hash,
                      expires_at, invited_by, last_sent_at)
            ON invitations TO agnohire_app, agnohire_platform;
        GRANT UPDATE (token_hash, token_version, status, expires_at, revoked_at, last_sent_at,
                      resend_count, updated_by)
            ON invitations TO agnohire_app, agnohire_platform;

        -- Workspace admins manage their own workspace's invitations. They may create, renew
        -- (PENDING) or revoke (REVOKED); only the auth role can mark one ACCEPTED.
        CREATE POLICY inv_app_workspace ON invitations FOR ALL TO agnohire_app
            USING (scope = 'workspace' AND workspace_id = app_workspace_id()
                   AND organization_id = app_organization_id())
            WITH CHECK (scope = 'workspace' AND workspace_id = app_workspace_id()
                        AND organization_id = app_organization_id()
                        AND status IN ('PENDING', 'REVOKED'));
        -- Platform admins issue platform, organization and workspace invitations (metadata).
        CREATE POLICY inv_platform_all ON invitations FOR ALL TO agnohire_platform
            USING (true) WITH CHECK (status IN ('PENDING', 'REVOKED'));

        -- Auth role: sees at most the one invitation named by the presented token (by hash) or
        -- already chosen for this transaction (by id); can only complete a usable one.
        GRANT SELECT ON invitations TO agnohire_auth;
        GRANT UPDATE (status, accepted_by, accepted_at) ON invitations TO agnohire_auth;
        CREATE POLICY inv_auth_select ON invitations FOR SELECT TO agnohire_auth
            USING (token_hash = auth_invitation_token_hash() OR id = auth_invitation_id());
        CREATE POLICY inv_auth_update ON invitations FOR UPDATE TO agnohire_auth
            USING (id = auth_invitation_id() AND status = 'PENDING' AND expires_at > now())
            WITH CHECK (id = auth_invitation_id() AND status = 'ACCEPTED');
        """
    )

    op.execute(
        f"""
        -- ===== auth role: registry status of the invited organization / workspace only ========
        GRANT SELECT (id, status, deleted_at) ON organizations TO agnohire_auth;
        GRANT SELECT (id, organization_id, status, deleted_at) ON workspaces TO agnohire_auth;
        CREATE POLICY organizations_auth_select ON organizations FOR SELECT TO agnohire_auth
            USING (EXISTS (SELECT 1 FROM invitations i
                           WHERE i.id = auth_invitation_id() AND i.organization_id = organizations.id));
        CREATE POLICY workspaces_auth_select ON workspaces FOR SELECT TO agnohire_auth
            USING (EXISTS (SELECT 1 FROM invitations i
                           WHERE i.id = auth_invitation_id() AND i.workspace_id = workspaces.id));

        -- ===== auth role: write exactly what accepting THIS invitation entails ================
        GRANT INSERT (id, email, full_name, status, account_type) ON users TO agnohire_auth;
        CREATE POLICY users_auth_insert ON users FOR INSERT TO agnohire_auth
            WITH CHECK (
                status = 'ACTIVE' AND id = auth_user_id()
                AND EXISTS (
                    SELECT 1 FROM invitations i
                    WHERE {_PENDING} AND i.email = users.email
                      AND users.account_type =
                          CASE WHEN i.scope = 'platform' THEN 'PLATFORM' ELSE 'TENANT' END));

        CREATE POLICY uc_auth_insert ON user_credentials FOR INSERT TO agnohire_auth
            WITH CHECK (
                user_id = auth_user_id()
                AND EXISTS (SELECT 1 FROM invitations i
                            WHERE {_PENDING} AND {_email_locked("user_credentials.user_id")}));

        GRANT INSERT ON organization_memberships TO agnohire_auth;
        CREATE POLICY om_auth_insert ON organization_memberships FOR INSERT TO agnohire_auth
            WITH CHECK (
                status = 'ACTIVE' AND user_id = auth_user_id()
                AND EXISTS (
                    SELECT 1 FROM invitations i
                    WHERE {_PENDING} AND i.scope = 'organization'
                      AND i.organization_id = organization_memberships.organization_id
                      AND {_email_locked("organization_memberships.user_id")}
                      AND EXISTS (SELECT 1 FROM organizations o
                                  WHERE o.id = i.organization_id AND o.status = 'ACTIVE'
                                    AND o.deleted_at IS NULL)));

        GRANT INSERT ON workspace_memberships TO agnohire_auth;
        CREATE POLICY wm_auth_insert ON workspace_memberships FOR INSERT TO agnohire_auth
            WITH CHECK (
                status = 'ACTIVE' AND user_id = auth_user_id()
                AND EXISTS (
                    SELECT 1 FROM invitations i
                    WHERE {_PENDING} AND i.scope = 'workspace'
                      AND i.workspace_id = workspace_memberships.workspace_id
                      AND i.organization_id = workspace_memberships.organization_id
                      AND {_email_locked("workspace_memberships.user_id")}
                      AND EXISTS (SELECT 1 FROM workspaces w
                                  WHERE w.id = i.workspace_id AND w.status = 'ACTIVE'
                                    AND w.deleted_at IS NULL)
                      AND EXISTS (SELECT 1 FROM organizations o
                                  WHERE o.id = i.organization_id AND o.status = 'ACTIVE'
                                    AND o.deleted_at IS NULL)));

        GRANT INSERT ON role_assignments TO agnohire_auth;
        CREATE POLICY ra_auth_insert ON role_assignments FOR INSERT TO agnohire_auth
            WITH CHECK (
                status = 'ACTIVE' AND user_id = auth_user_id()
                AND expires_at IS NULL AND resource_ids = '{{}}'::jsonb
                AND EXISTS (
                    SELECT 1 FROM invitations i
                    WHERE {_PENDING}
                      AND i.role_id = role_assignments.role_id
                      AND i.scope = role_assignments.scope
                      AND i.organization_id IS NOT DISTINCT FROM role_assignments.organization_id
                      AND i.workspace_id IS NOT DISTINCT FROM role_assignments.workspace_id
                      AND {_email_locked("role_assignments.user_id")}));

        -- Unauthenticated events (failed login, refresh reuse, accepted invitation) have no
        -- tenant context, so the app role cannot write them. The auth role may append ONLY these
        -- actions; adding one is a migration, deliberately. It cannot read the table back.
        GRANT INSERT ON audit_events TO agnohire_auth;
        CREATE POLICY audit_auth_insert ON audit_events FOR INSERT TO agnohire_auth
            WITH CHECK (action IN ({", ".join(f"'{a}'" for a in AUTH_AUDIT_ACTIONS)}));
        """
    )


def downgrade() -> None:
    op.execute(
        """
        DROP POLICY IF EXISTS audit_auth_insert ON audit_events;
        DROP POLICY IF EXISTS ra_auth_insert ON role_assignments;
        DROP POLICY IF EXISTS wm_auth_insert ON workspace_memberships;
        DROP POLICY IF EXISTS om_auth_insert ON organization_memberships;
        DROP POLICY IF EXISTS uc_auth_insert ON user_credentials;
        DROP POLICY IF EXISTS users_auth_insert ON users;
        DROP POLICY IF EXISTS workspaces_auth_select ON workspaces;
        DROP POLICY IF EXISTS organizations_auth_select ON organizations;

        REVOKE ALL ON audit_events, role_assignments, workspace_memberships,
            organization_memberships, organizations, workspaces FROM agnohire_auth;
        REVOKE INSERT (id, email, full_name, status, account_type) ON users FROM agnohire_auth;

        DROP TABLE IF EXISTS invitations;
        DROP FUNCTION IF EXISTS invitations_guard();
        """
    )
