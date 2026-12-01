"""Platform administration: platform identity, platform audit log, tenant provisioning, invitations.

Revision ID: 0005
Revises: 0004d

Additive only.

* ``app_is_platform()``: true only when the transaction-local setting ``app.platform`` is ``on``.
  Only the platform API (``modules/platform``) and the bootstrap script ever set it, after
  authenticating a platform administrator. Tenant requests never do.
* ``platform_admins``: the platform identity. NOT a tenant user: no membership, no tenant_id, no
  link to ``users``. Readable/writable only while ``app_is_platform()`` (ENABLE + FORCE RLS).
* ``platform_audit_events``: append-only platform audit trail, kept apart from tenant
  ``audit_events``. Same ``app_is_platform()`` gate; no UPDATE/DELETE/TRUNCATE for anyone.
* ``platform_create_tenant`` / ``platform_set_tenant_status``: SECURITY DEFINER functions (owned
  by ``lms_owner``, which bypasses the non-forced RLS on ``tenants``). The runtime role keeps
  SELECT-only on ``tenants``; it can create or suspend a tenant ONLY through these functions and
  only while ``app_is_platform()``. No table grant on ``tenants`` was widened.
* ``user_invitations``: tenant-scoped (ENABLE + FORCE RLS). Holds only a SHA-256 of the invitation
  token; the token itself exists only in the email.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0005"
down_revision: str | None = "0004d"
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
        "CREATE FUNCTION app_is_platform() RETURNS boolean LANGUAGE sql STABLE AS "
        "$$ SELECT COALESCE(current_setting('app.platform', true), '') = 'on' $$"
    )
    _x("GRANT EXECUTE ON FUNCTION app_is_platform() TO lms_app")

    # ------------------------------------------------------------- platform_admins
    _x(
        """
        CREATE TABLE platform_admins (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          email text NOT NULL,
          full_name text NOT NULL,
          password_hash text NOT NULL,
          status text NOT NULL DEFAULT 'active',
          failed_attempts integer NOT NULL DEFAULT 0,
          locked_until timestamptz,
          last_login_at timestamptz,
          created_at timestamptz NOT NULL DEFAULT now(),
          updated_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_platform_admins_email UNIQUE (email),
          CONSTRAINT ck_platform_admins_email_lower CHECK (email = lower(email)),
          CONSTRAINT ck_platform_admins_status CHECK (status IN ('active', 'disabled'))
        )
        """
    )
    _x(
        "CREATE TRIGGER trg_platform_admins_updated_at BEFORE UPDATE ON platform_admins "
        "FOR EACH ROW EXECUTE FUNCTION set_updated_at()"
    )
    _platform_rls("platform_admins", "SELECT, INSERT, UPDATE")

    # ------------------------------------------------------- platform_audit_events
    _x(
        """
        CREATE TABLE platform_audit_events (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          occurred_at timestamptz NOT NULL DEFAULT now(),
          actor_admin_id uuid REFERENCES platform_admins (id),
          action text NOT NULL,
          entity_type text,
          entity_id uuid,
          tenant_id uuid REFERENCES tenants (id),
          metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
          outcome text NOT NULL DEFAULT 'success',
          ip text,
          user_agent text,
          correlation_id text,
          CONSTRAINT ck_platform_audit_outcome CHECK (outcome IN ('success', 'failed', 'denied'))
        )
        """
    )
    _x("CREATE INDEX ix_platform_audit_occurred ON platform_audit_events (occurred_at DESC)")
    _x(
        "CREATE INDEX ix_platform_audit_tenant ON platform_audit_events (tenant_id, occurred_at DESC)"
    )
    _x(
        "CREATE TRIGGER trg_platform_audit_no_update_delete "
        "BEFORE UPDATE OR DELETE ON platform_audit_events "
        "FOR EACH ROW EXECUTE FUNCTION audit_events_immutable()"
    )
    _x(
        "CREATE TRIGGER trg_platform_audit_no_truncate BEFORE TRUNCATE ON platform_audit_events "
        "FOR EACH STATEMENT EXECUTE FUNCTION audit_events_immutable()"
    )
    _platform_rls("platform_audit_events", "SELECT, INSERT")

    # ------------------------------------------------------------ user_invitations
    _x(
        """
        CREATE TABLE user_invitations (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          user_id uuid NOT NULL REFERENCES users (id),
          token_hash text NOT NULL,
          expires_at timestamptz NOT NULL,
          accepted_at timestamptz,
          created_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_user_invitations_tenant_id_id UNIQUE (tenant_id, id),
          CONSTRAINT uq_user_invitations_token_hash UNIQUE (token_hash)
        )
        """
    )
    _x("CREATE INDEX ix_user_invitations_user ON user_invitations (tenant_id, user_id)")
    _x("ALTER TABLE user_invitations ENABLE ROW LEVEL SECURITY")
    _x("ALTER TABLE user_invitations FORCE ROW LEVEL SECURITY")
    _x(
        "CREATE POLICY tenant_isolation ON user_invitations "
        "USING (tenant_id = app_tenant_id()) WITH CHECK (tenant_id = app_tenant_id())"
    )
    _x("REVOKE ALL ON user_invitations FROM lms_app")
    _x("GRANT SELECT, INSERT, UPDATE ON user_invitations TO lms_app")

    # ------------------------------------------------- tenant create / status (definer)
    _x(
        """
        CREATE FUNCTION platform_create_tenant(
          p_name text, p_slug text, p_type text, p_timezone text
        ) RETURNS uuid
        LANGUAGE plpgsql SECURITY DEFINER SET search_path = public, pg_temp AS $$
        DECLARE v_id uuid;
        BEGIN
          IF NOT app_is_platform() THEN
            RAISE EXCEPTION 'platform context required' USING ERRCODE = '42501';
          END IF;
          INSERT INTO tenants (name, slug, type, status, timezone)
          VALUES (p_name, p_slug, p_type, 'active', p_timezone)
          RETURNING id INTO v_id;
          RETURN v_id;
        END $$
        """
    )
    _x(
        """
        CREATE FUNCTION platform_set_tenant_status(p_id uuid, p_status text) RETURNS void
        LANGUAGE plpgsql SECURITY DEFINER SET search_path = public, pg_temp AS $$
        BEGIN
          IF NOT app_is_platform() THEN
            RAISE EXCEPTION 'platform context required' USING ERRCODE = '42501';
          END IF;
          IF p_status NOT IN ('active', 'suspended') THEN
            RAISE EXCEPTION 'unsupported status %', p_status;
          END IF;
          UPDATE tenants SET status = p_status, updated_at = now() WHERE id = p_id;
        END $$
        """
    )
    for fn in (
        "platform_create_tenant(text, text, text, text)",
        "platform_set_tenant_status(uuid, text)",
    ):
        _x(f"REVOKE ALL ON FUNCTION {fn} FROM PUBLIC")
        _x(f"GRANT EXECUTE ON FUNCTION {fn} TO lms_app")


def downgrade() -> None:
    for stmt in (
        "DROP FUNCTION IF EXISTS platform_set_tenant_status(uuid, text)",
        "DROP FUNCTION IF EXISTS platform_create_tenant(text, text, text, text)",
        "DROP TABLE IF EXISTS user_invitations",
        "DROP TABLE IF EXISTS platform_audit_events",
        "DROP TABLE IF EXISTS platform_admins",
        "DROP FUNCTION IF EXISTS app_is_platform()",
    ):
        _x(stmt)
