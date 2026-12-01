"""agnohire_auth key readers, users.account_type, and the tenant/platform account split.

The auth role serves the unauthenticated paths (login, refresh, invitation accept). Every policy it
gets is bound to ONE transaction-local key, set by the auth service after it has parsed the
credential or token it was handed. With no key set it sees nothing, so a code path that forgets to
set one fails closed, like the tenant context does (ADR-0017, ADR-0023).

`users.account_type` ('TENANT' or 'PLATFORM') is immutable. Memberships and platform role
assignments carry a constrained copy of it as a composite foreign key, so the database itself
refuses a tenant membership for a platform account and a platform role for a tenant account
(ADR-0011, ADR-0024).

Revision ID: 0007
Revises: 0006
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0007"
down_revision: str | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# (function, setting, return type)
AUTH_KEYS = (
    ("auth_email", "app.auth_email", "text"),
    ("auth_user_id", "app.auth_user_id", "uuid"),
    ("auth_invitation_id", "app.auth_invitation_id", "uuid"),
    ("auth_invitation_token_hash", "app.auth_invitation_token_hash", "text"),
    ("auth_refresh_hash", "app.auth_refresh_hash", "text"),
)


def upgrade() -> None:
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'agnohire_auth') THEN
                RAISE EXCEPTION
                    'database role agnohire_auth missing: run infra/db/bootstrap_roles.sh as the superuser first';
            END IF;
        END $$;
        """
    )

    # --- Auth key readers: unset/empty => NULL => comparisons are never true (fail closed). ----
    for fn, setting, rtype in AUTH_KEYS:
        cast = "::uuid" if rtype == "uuid" else ""
        op.execute(
            f"""
            CREATE FUNCTION {fn}() RETURNS {rtype}
            LANGUAGE sql STABLE PARALLEL SAFE
            SET search_path = pg_catalog, pg_temp
            AS $$ SELECT NULLIF(current_setting('{setting}', true), ''){cast} $$;
            """
        )
        op.execute(f"REVOKE ALL ON FUNCTION {fn}() FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION {fn}() TO agnohire_auth")

    op.execute(
        r"""
        -- ============================ users.account_type =====================================
        ALTER TABLE users
            ADD COLUMN account_type text NOT NULL DEFAULT 'TENANT',
            ADD CONSTRAINT ck_users_account_type CHECK (account_type IN ('TENANT', 'PLATFORM')),
            ADD CONSTRAINT uq_users_id_account_type UNIQUE (id, account_type);

        DROP TRIGGER trg_users_immutable ON users;
        CREATE TRIGGER trg_users_immutable BEFORE UPDATE ON users
            FOR EACH ROW EXECUTE FUNCTION prevent_column_change('id', 'account_type');

        -- The platform role may read the type but never chooses it (no INSERT/UPDATE grant):
        -- platform accounts come into existence only through an accepted platform invitation.
        GRANT SELECT (account_type) ON users TO agnohire_platform;

        -- ======== memberships: tenant accounts only, enforced by a composite foreign key =====
        ALTER TABLE organization_memberships
            ADD COLUMN user_account_type text NOT NULL DEFAULT 'TENANT',
            ADD CONSTRAINT ck_organization_memberships_tenant_user
                CHECK (user_account_type = 'TENANT'),
            ADD CONSTRAINT fk_organization_memberships_user_type
                FOREIGN KEY (user_id, user_account_type) REFERENCES users (id, account_type);

        ALTER TABLE workspace_memberships
            ADD COLUMN user_account_type text NOT NULL DEFAULT 'TENANT',
            ADD CONSTRAINT ck_workspace_memberships_tenant_user
                CHECK (user_account_type = 'TENANT'),
            ADD CONSTRAINT fk_workspace_memberships_user_type
                FOREIGN KEY (user_id, user_account_type) REFERENCES users (id, account_type);

        -- ===================== auth role: read users by ONE key only =========================
        -- Login looks a user up by the (normalized) email it was given; later steps of the same
        -- transaction use the user id. Never a scan, never the platform/app columns it needs not.
        GRANT SELECT (id, email, full_name, status, account_type, deleted_at) ON users
            TO agnohire_auth;
        CREATE POLICY users_auth_select ON users FOR SELECT TO agnohire_auth
            USING (deleted_at IS NULL AND (email = auth_email() OR id = auth_user_id()));
        """
    )


def downgrade() -> None:
    op.execute(
        """
        DROP POLICY IF EXISTS users_auth_select ON users;
        REVOKE ALL ON users FROM agnohire_auth;

        ALTER TABLE workspace_memberships
            DROP CONSTRAINT fk_workspace_memberships_user_type,
            DROP CONSTRAINT ck_workspace_memberships_tenant_user,
            DROP COLUMN user_account_type;
        ALTER TABLE organization_memberships
            DROP CONSTRAINT fk_organization_memberships_user_type,
            DROP CONSTRAINT ck_organization_memberships_tenant_user,
            DROP COLUMN user_account_type;

        REVOKE SELECT (account_type) ON users FROM agnohire_platform;
        DROP TRIGGER trg_users_immutable ON users;
        CREATE TRIGGER trg_users_immutable BEFORE UPDATE ON users
            FOR EACH ROW EXECUTE FUNCTION prevent_column_change('id');
        ALTER TABLE users
            DROP CONSTRAINT uq_users_id_account_type,
            DROP CONSTRAINT ck_users_account_type,
            DROP COLUMN account_type;
        """
    )
    for fn, _setting, _rtype in AUTH_KEYS:
        op.execute(f"DROP FUNCTION IF EXISTS {fn}()")
