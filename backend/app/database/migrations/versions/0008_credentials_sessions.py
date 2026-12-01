"""user_credentials, auth_sessions, refresh_tokens.

Credentials and refresh tokens are readable ONLY by the auth role, and only through one key each
(auth_user_id / auth_refresh_hash). The app role may read and revoke the caller's OWN sessions
(user-only tenant context), which powers "list my sessions", "revoke a session" and the per-request
"is this session still active" check. No role may DELETE: sessions and refresh tokens are kept so
reuse of a rotated token can still be recognized and the whole family revoked (ADR-0025).

The refresh_tokens policies do not reference auth_sessions (the denormalized user_id makes that
unnecessary); only the auth_sessions policies look at refresh_tokens, so there is no policy
recursion.

Revision ID: 0008
Revises: 0007
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0008"
down_revision: str | None = "0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# The session of the presented refresh token (how rotation/reuse detection find the family).
_SESSION_OF_PRESENTED_TOKEN = (
    "id IN (SELECT session_id FROM refresh_tokens WHERE token_hash = auth_refresh_hash())"
)


def upgrade() -> None:
    op.execute(
        r"""
        -- ============================ user_credentials =======================================
        CREATE TABLE user_credentials (
            user_id             uuid PRIMARY KEY REFERENCES users (id),
            password_hash       text NOT NULL,
            password_changed_at timestamptz NOT NULL DEFAULT now(),
            failed_attempts     integer NOT NULL DEFAULT 0,
            last_failed_at      timestamptz,
            locked_until        timestamptz,
            created_at          timestamptz NOT NULL DEFAULT now(),
            updated_at          timestamptz NOT NULL DEFAULT now(),
            version             integer NOT NULL DEFAULT 1,
            CONSTRAINT ck_user_credentials_hash CHECK (btrim(password_hash) <> ''),
            CONSTRAINT ck_user_credentials_failed_attempts CHECK (failed_attempts >= 0)
        );
        CREATE TRIGGER trg_user_credentials_touch BEFORE UPDATE ON user_credentials
            FOR EACH ROW EXECUTE FUNCTION touch_row();
        CREATE TRIGGER trg_user_credentials_immutable BEFORE UPDATE ON user_credentials
            FOR EACH ROW EXECUTE FUNCTION prevent_column_change('user_id');

        ALTER TABLE user_credentials ENABLE ROW LEVEL SECURITY;
        ALTER TABLE user_credentials FORCE ROW LEVEL SECURITY;
        -- Only the auth role. The app and platform roles have no privilege at all, so the hash
        -- cannot be read by any tenant or platform code path. (INSERT policy: migration 0010.)
        GRANT SELECT, INSERT, UPDATE ON user_credentials TO agnohire_auth;
        CREATE POLICY uc_auth_select ON user_credentials FOR SELECT TO agnohire_auth
            USING (user_id = auth_user_id());
        CREATE POLICY uc_auth_update ON user_credentials FOR UPDATE TO agnohire_auth
            USING (user_id = auth_user_id()) WITH CHECK (user_id = auth_user_id());

        -- ============================== auth_sessions ========================================
        CREATE TABLE auth_sessions (
            id             uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            user_id        uuid NOT NULL REFERENCES users (id),
            audience       text NOT NULL,
            -- Authentication methods used (RFC 8176 style). MFA arrives later without a schema
            -- change: a second factor appends to this array.
            amr            text[] NOT NULL DEFAULT ARRAY['pwd']::text[],
            created_at     timestamptz NOT NULL DEFAULT now(),
            last_used_at   timestamptz NOT NULL DEFAULT now(),
            expires_at     timestamptz NOT NULL,
            revoked_at     timestamptz,
            revoked_reason text,
            ip_address     inet,
            user_agent     text,
            -- Target of the composite FK from refresh_tokens (token and session share a user).
            CONSTRAINT uq_auth_sessions_id_user UNIQUE (id, user_id),
            CONSTRAINT ck_auth_sessions_audience CHECK (audience IN ('tenant', 'platform')),
            CONSTRAINT ck_auth_sessions_revoked
                CHECK ((revoked_at IS NULL) = (revoked_reason IS NULL)),
            CONSTRAINT ck_auth_sessions_reason CHECK (
                revoked_reason IS NULL OR revoked_reason IN
                ('logout', 'user_revoked', 'reuse_detected', 'admin_revoked',
                 'password_changed', 'expired')),
            CONSTRAINT ck_auth_sessions_user_agent CHECK (length(user_agent) <= 255)
        );
        CREATE INDEX ix_auth_sessions_user_id ON auth_sessions (user_id);

        CREATE TRIGGER trg_auth_sessions_immutable BEFORE UPDATE ON auth_sessions
            FOR EACH ROW EXECUTE FUNCTION
            prevent_column_change('id', 'user_id', 'audience', 'created_at', 'expires_at');

        -- A revoked session can never be revived, whoever asks (including a superuser).
        CREATE FUNCTION auth_sessions_no_unrevoke() RETURNS trigger
        LANGUAGE plpgsql
        SET search_path = pg_catalog, pg_temp
        AS $$
        BEGIN
            IF OLD.revoked_at IS NOT NULL
               AND (NEW.revoked_at IS DISTINCT FROM OLD.revoked_at
                    OR NEW.revoked_reason IS DISTINCT FROM OLD.revoked_reason) THEN
                RAISE EXCEPTION 'a revoked session cannot be changed'
                    USING ERRCODE = 'restrict_violation';
            END IF;
            RETURN NEW;
        END
        $$;
        CREATE TRIGGER trg_auth_sessions_no_unrevoke BEFORE UPDATE ON auth_sessions
            FOR EACH ROW EXECUTE FUNCTION auth_sessions_no_unrevoke();

        ALTER TABLE auth_sessions ENABLE ROW LEVEL SECURITY;
        ALTER TABLE auth_sessions FORCE ROW LEVEL SECURITY;

        -- ============================== refresh_tokens =======================================
        CREATE TABLE refresh_tokens (
            id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            session_id  uuid NOT NULL,
            -- Denormalized so policies need not look at auth_sessions (no recursion).
            user_id     uuid NOT NULL,
            token_hash  text NOT NULL,
            issued_at   timestamptz NOT NULL DEFAULT now(),
            expires_at  timestamptz NOT NULL,
            used_at     timestamptz,
            replaced_by uuid REFERENCES refresh_tokens (id),
            CONSTRAINT fk_refresh_tokens_session_user
                FOREIGN KEY (session_id, user_id) REFERENCES auth_sessions (id, user_id),
            CONSTRAINT uq_refresh_tokens_hash UNIQUE (token_hash),
            CONSTRAINT ck_refresh_tokens_hash CHECK (token_hash ~ '^[0-9a-f]{64}$')
        );
        CREATE INDEX ix_refresh_tokens_session_id ON refresh_tokens (session_id);
        CREATE INDEX ix_refresh_tokens_user_id ON refresh_tokens (user_id);

        CREATE TRIGGER trg_refresh_tokens_immutable BEFORE UPDATE ON refresh_tokens
            FOR EACH ROW EXECUTE FUNCTION prevent_column_change(
                'id', 'session_id', 'user_id', 'token_hash', 'issued_at', 'expires_at');

        ALTER TABLE refresh_tokens ENABLE ROW LEVEL SECURITY;
        ALTER TABLE refresh_tokens FORCE ROW LEVEL SECURITY;
        GRANT SELECT, INSERT, UPDATE ON refresh_tokens TO agnohire_auth;
        CREATE POLICY rt_auth_select ON refresh_tokens FOR SELECT TO agnohire_auth
            USING (token_hash = auth_refresh_hash() OR user_id = auth_user_id());
        CREATE POLICY rt_auth_insert ON refresh_tokens FOR INSERT TO agnohire_auth
            WITH CHECK (user_id = auth_user_id());
        CREATE POLICY rt_auth_update ON refresh_tokens FOR UPDATE TO agnohire_auth
            USING (token_hash = auth_refresh_hash() OR user_id = auth_user_id())
            WITH CHECK (token_hash = auth_refresh_hash() OR user_id = auth_user_id());
        """
    )

    # auth_sessions policies come last: they look at refresh_tokens, which must exist first.
    op.execute(
        f"""
        -- App role (user-only tenant context): own rows only; may revoke, never create or edit.
        GRANT SELECT ON auth_sessions TO agnohire_app;
        GRANT UPDATE (revoked_at, revoked_reason) ON auth_sessions TO agnohire_app;
        CREATE POLICY as_app_self_select ON auth_sessions FOR SELECT TO agnohire_app
            USING (user_id = app_user_id());
        CREATE POLICY as_app_self_revoke ON auth_sessions FOR UPDATE TO agnohire_app
            USING (user_id = app_user_id() AND revoked_at IS NULL)
            WITH CHECK (user_id = app_user_id() AND revoked_reason = 'user_revoked');

        -- Auth role: the caller's sessions (by user key) or the session of the presented refresh
        -- token (by token key).
        GRANT SELECT, INSERT, UPDATE ON auth_sessions TO agnohire_auth;
        CREATE POLICY as_auth_select ON auth_sessions FOR SELECT TO agnohire_auth
            USING (user_id = auth_user_id() OR {_SESSION_OF_PRESENTED_TOKEN});
        CREATE POLICY as_auth_insert ON auth_sessions FOR INSERT TO agnohire_auth
            WITH CHECK (user_id = auth_user_id());
        CREATE POLICY as_auth_update ON auth_sessions FOR UPDATE TO agnohire_auth
            USING (user_id = auth_user_id() OR {_SESSION_OF_PRESENTED_TOKEN})
            WITH CHECK (user_id = auth_user_id() OR {_SESSION_OF_PRESENTED_TOKEN});
        """
    )


def downgrade() -> None:
    # The auth_sessions policies reference refresh_tokens, so they go first.
    op.execute(
        "DROP POLICY IF EXISTS as_auth_update ON auth_sessions;"
        " DROP POLICY IF EXISTS as_auth_select ON auth_sessions"
    )
    op.execute("DROP TABLE IF EXISTS refresh_tokens")
    op.execute("DROP TABLE IF EXISTS auth_sessions")
    op.execute("DROP FUNCTION IF EXISTS auth_sessions_no_unrevoke()")
    op.execute("DROP TABLE IF EXISTS user_credentials")
