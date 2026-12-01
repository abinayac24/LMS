"""Foundation: platform, identity, sessions, audit + forced row-level security.

Revision ID: 0001
Revises:
Create Date: 2026-11-13

Design notes
------------
* Global tables (no tenant_id): tenants, tenant_domains, users, user_credentials, permissions.
* Tenant tables carry ``tenant_id`` and ``UNIQUE (tenant_id, id)`` so children can use
  composite FKs ``(tenant_id, parent_id) -> parent (tenant_id, id)``.
* RLS is ENABLED and FORCED on every tenant table, and on users / user_credentials
  (visible only to members of the current tenant). The runtime role ``lms_app`` is a
  non-owner without BYPASSRLS; ``app_tenant_id()`` reads the transaction-local GUC.
* audit_events is append-only: no UPDATE/DELETE grants, no policies for them, and
  triggers that raise even for the owner role.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TENANT_TABLES = [
    "tenant_memberships",
    "roles",
    "role_permissions",
    "user_roles",
    "sessions",
    "audit_events",
]
UPDATED_AT_TABLES = [
    "tenants",
    "tenant_domains",
    "users",
    "user_credentials",
    "permissions",
    "tenant_memberships",
    "roles",
    "user_roles",
    "sessions",
]

ZERO_UUID = "00000000-0000-0000-0000-000000000000"

DDL: list[str] = [
    "CREATE EXTENSION IF NOT EXISTS citext",
    # ---------------------------------------------------------------- helpers
    """
    CREATE FUNCTION set_updated_at() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN NEW.updated_at = now(); RETURN NEW; END $$
    """,
    # Empty string (GUC reset after a transaction) must read as NULL, never error.
    """
    CREATE FUNCTION app_tenant_id() RETURNS uuid LANGUAGE sql STABLE AS $$
      SELECT NULLIF(current_setting('app.tenant_id', true), '')::uuid $$
    """,
    """
    CREATE FUNCTION app_user_id() RETURNS uuid LANGUAGE sql STABLE AS $$
      SELECT NULLIF(current_setting('app.user_id', true), '')::uuid $$
    """,
    # ------------------------------------------------------------------ global
    """
    CREATE TABLE tenants (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
      name text NOT NULL,
      slug text NOT NULL,
      type text NOT NULL DEFAULT 'university',
      status text NOT NULL DEFAULT 'pending',
      timezone text NOT NULL DEFAULT 'UTC',
      settings jsonb NOT NULL DEFAULT '{}'::jsonb,
      branding jsonb NOT NULL DEFAULT '{}'::jsonb,
      created_at timestamptz NOT NULL DEFAULT now(),
      updated_at timestamptz NOT NULL DEFAULT now(),
      CONSTRAINT uq_tenants_slug UNIQUE (slug),
      CONSTRAINT ck_tenants_slug_format CHECK (slug ~ '^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?$'),
      CONSTRAINT ck_tenants_type
        CHECK (type IN ('university', 'college', 'institute', 'school', 'other')),
      CONSTRAINT ck_tenants_status
        CHECK (status IN ('pending', 'active', 'suspended', 'archived'))
    )
    """,
    """
    CREATE TABLE tenant_domains (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
      tenant_id uuid NOT NULL REFERENCES tenants (id),
      host text NOT NULL,
      is_primary boolean NOT NULL DEFAULT false,
      verified_at timestamptz,
      created_at timestamptz NOT NULL DEFAULT now(),
      updated_at timestamptz NOT NULL DEFAULT now(),
      CONSTRAINT uq_tenant_domains_host UNIQUE (host),
      CONSTRAINT ck_tenant_domains_host_lower CHECK (host = lower(host))
    )
    """,
    "CREATE INDEX ix_tenant_domains_tenant_id ON tenant_domains (tenant_id)",
    """
    CREATE UNIQUE INDEX uq_tenant_domains_one_primary
      ON tenant_domains (tenant_id) WHERE is_primary
    """,
    """
    CREATE TABLE users (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
      email citext NOT NULL,
      full_name text NOT NULL,
      phone text,
      status text NOT NULL DEFAULT 'active',
      last_login_at timestamptz,
      created_at timestamptz NOT NULL DEFAULT now(),
      updated_at timestamptz NOT NULL DEFAULT now(),
      CONSTRAINT uq_users_email UNIQUE (email),
      CONSTRAINT ck_users_status CHECK (status IN ('active', 'disabled'))
    )
    """,
    """
    CREATE TABLE user_credentials (
      user_id uuid PRIMARY KEY REFERENCES users (id) ON DELETE CASCADE,
      password_hash text NOT NULL,
      failed_attempts integer NOT NULL DEFAULT 0,
      locked_until timestamptz,
      password_changed_at timestamptz NOT NULL DEFAULT now(),
      created_at timestamptz NOT NULL DEFAULT now(),
      updated_at timestamptz NOT NULL DEFAULT now(),
      CONSTRAINT ck_user_credentials_attempts CHECK (failed_attempts >= 0)
    )
    """,
    """
    CREATE TABLE permissions (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
      key text NOT NULL,
      domain text NOT NULL,
      description text NOT NULL DEFAULT '',
      is_scoped boolean NOT NULL DEFAULT false,
      created_at timestamptz NOT NULL DEFAULT now(),
      updated_at timestamptz NOT NULL DEFAULT now(),
      CONSTRAINT uq_permissions_key UNIQUE (key)
    )
    """,
    # ----------------------------------------------------------------- tenant
    """
    CREATE TABLE tenant_memberships (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
      tenant_id uuid NOT NULL REFERENCES tenants (id),
      user_id uuid NOT NULL REFERENCES users (id),
      user_type text NOT NULL,
      status text NOT NULL DEFAULT 'invited',
      created_at timestamptz NOT NULL DEFAULT now(),
      updated_at timestamptz NOT NULL DEFAULT now(),
      CONSTRAINT uq_tenant_memberships_tenant_id_id UNIQUE (tenant_id, id),
      CONSTRAINT uq_tenant_memberships_tenant_user UNIQUE (tenant_id, user_id),
      CONSTRAINT ck_tenant_memberships_user_type CHECK (user_type IN ('staff', 'student')),
      CONSTRAINT ck_tenant_memberships_status
        CHECK (status IN ('invited', 'active', 'suspended', 'removed'))
    )
    """,
    "CREATE INDEX ix_tenant_memberships_user_id ON tenant_memberships (user_id)",
    "CREATE INDEX ix_tenant_memberships_tenant_status ON tenant_memberships (tenant_id, status)",
    """
    CREATE TABLE roles (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
      tenant_id uuid NOT NULL REFERENCES tenants (id),
      key text NOT NULL,
      name text NOT NULL,
      description text NOT NULL DEFAULT '',
      is_system boolean NOT NULL DEFAULT false,
      created_at timestamptz NOT NULL DEFAULT now(),
      updated_at timestamptz NOT NULL DEFAULT now(),
      CONSTRAINT uq_roles_tenant_id_id UNIQUE (tenant_id, id),
      CONSTRAINT uq_roles_tenant_key UNIQUE (tenant_id, key),
      CONSTRAINT ck_roles_key_format CHECK (key ~ '^[a-z][a-z0-9_]{1,62}$')
    )
    """,
    """
    CREATE TABLE role_permissions (
      tenant_id uuid NOT NULL REFERENCES tenants (id),
      role_id uuid NOT NULL,
      permission_id uuid NOT NULL REFERENCES permissions (id),
      created_at timestamptz NOT NULL DEFAULT now(),
      PRIMARY KEY (tenant_id, role_id, permission_id),
      CONSTRAINT fk_role_permissions_role
        FOREIGN KEY (tenant_id, role_id) REFERENCES roles (tenant_id, id) ON DELETE CASCADE
    )
    """,
    "CREATE INDEX ix_role_permissions_permission_id ON role_permissions (permission_id)",
    """
    CREATE TABLE user_roles (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
      tenant_id uuid NOT NULL REFERENCES tenants (id),
      user_id uuid NOT NULL,
      role_id uuid NOT NULL,
      scope_type text NOT NULL DEFAULT 'tenant',
      scope_id uuid,
      valid_from timestamptz NOT NULL DEFAULT now(),
      valid_to timestamptz,
      created_at timestamptz NOT NULL DEFAULT now(),
      updated_at timestamptz NOT NULL DEFAULT now(),
      CONSTRAINT uq_user_roles_tenant_id_id UNIQUE (tenant_id, id),
      CONSTRAINT fk_user_roles_membership
        FOREIGN KEY (tenant_id, user_id)
        REFERENCES tenant_memberships (tenant_id, user_id) ON DELETE CASCADE,
      CONSTRAINT fk_user_roles_role
        FOREIGN KEY (tenant_id, role_id) REFERENCES roles (tenant_id, id) ON DELETE CASCADE,
      CONSTRAINT ck_user_roles_scope_type CHECK (scope_type IN (
        'tenant', 'campus', 'department', 'program', 'batch', 'section',
        'course', 'training_program', 'placement_drive')),
      CONSTRAINT ck_user_roles_scope_consistency CHECK (
        (scope_type = 'tenant' AND scope_id IS NULL)
        OR (scope_type <> 'tenant' AND scope_id IS NOT NULL)),
      CONSTRAINT ck_user_roles_validity CHECK (valid_to IS NULL OR valid_to > valid_from)
    )
    """,
    "CREATE INDEX ix_user_roles_tenant_user ON user_roles (tenant_id, user_id)",
    "CREATE INDEX ix_user_roles_tenant_role ON user_roles (tenant_id, role_id)",
    f"""
    CREATE UNIQUE INDEX uq_user_roles_assignment ON user_roles
      (tenant_id, user_id, role_id, scope_type, COALESCE(scope_id, '{ZERO_UUID}'::uuid))
    """,
    """
    CREATE TABLE sessions (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
      tenant_id uuid NOT NULL REFERENCES tenants (id),
      user_id uuid NOT NULL,
      family_id uuid NOT NULL,
      refresh_token_hash text NOT NULL,
      ip text,
      user_agent text,
      expires_at timestamptz NOT NULL,
      last_used_at timestamptz,
      revoked_at timestamptz,
      revoked_reason text,
      created_at timestamptz NOT NULL DEFAULT now(),
      updated_at timestamptz NOT NULL DEFAULT now(),
      CONSTRAINT uq_sessions_tenant_id_id UNIQUE (tenant_id, id),
      CONSTRAINT uq_sessions_refresh_token_hash UNIQUE (refresh_token_hash),
      CONSTRAINT fk_sessions_membership
        FOREIGN KEY (tenant_id, user_id)
        REFERENCES tenant_memberships (tenant_id, user_id) ON DELETE CASCADE,
      CONSTRAINT ck_sessions_revoked_reason CHECK (
        revoked_at IS NULL OR revoked_reason IN
          ('rotated', 'logout', 'reuse_detected', 'admin', 'expired'))
    )
    """,
    "CREATE INDEX ix_sessions_tenant_user ON sessions (tenant_id, user_id)",
    "CREATE INDEX ix_sessions_tenant_family ON sessions (tenant_id, family_id)",
    "CREATE INDEX ix_sessions_active_expiry ON sessions (expires_at) WHERE revoked_at IS NULL",
    """
    CREATE TABLE audit_events (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
      tenant_id uuid NOT NULL REFERENCES tenants (id),
      actor_user_id uuid,
      action text NOT NULL,
      entity_type text,
      entity_id uuid,
      metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
      ip text,
      user_agent text,
      correlation_id text,
      occurred_at timestamptz NOT NULL DEFAULT now(),
      CONSTRAINT uq_audit_events_tenant_id_id UNIQUE (tenant_id, id)
    )
    """,
    "CREATE INDEX ix_audit_events_tenant_time ON audit_events (tenant_id, occurred_at DESC)",
    """
    CREATE INDEX ix_audit_events_tenant_actor_time
      ON audit_events (tenant_id, actor_user_id, occurred_at DESC)
    """,
    "CREATE INDEX ix_audit_events_tenant_action ON audit_events (tenant_id, action)",
    # ---------------------------------------------------- append-only auditing
    """
    CREATE FUNCTION audit_events_immutable() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
      RAISE EXCEPTION 'audit_events is append-only (% not allowed)', TG_OP
        USING ERRCODE = 'integrity_constraint_violation';
    END $$
    """,
    """
    CREATE TRIGGER trg_audit_events_no_update_delete
      BEFORE UPDATE OR DELETE ON audit_events
      FOR EACH ROW EXECUTE FUNCTION audit_events_immutable()
    """,
    """
    CREATE TRIGGER trg_audit_events_no_truncate
      BEFORE TRUNCATE ON audit_events
      FOR EACH STATEMENT EXECUTE FUNCTION audit_events_immutable()
    """,
]


def _rls_statements() -> list[str]:
    stmts: list[str] = []
    for table in TENANT_TABLES:
        stmts.append(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        stmts.append(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        if table == "audit_events":
            # Separate SELECT / INSERT policies only: UPDATE and DELETE have no policy.
            stmts.append(
                "CREATE POLICY tenant_select ON audit_events FOR SELECT "
                "USING (tenant_id = app_tenant_id())"
            )
            stmts.append(
                "CREATE POLICY tenant_insert ON audit_events FOR INSERT "
                "WITH CHECK (tenant_id = app_tenant_id())"
            )
        else:
            stmts.append(
                f"CREATE POLICY tenant_isolation ON {table} "
                "USING (tenant_id = app_tenant_id()) WITH CHECK (tenant_id = app_tenant_id())"
            )

    # users / user_credentials have no tenant_id (one person, many tenants): visible only
    # through a membership in the current tenant. INSERT needs *a* tenant context, because the
    # membership row is created after the user row.
    member_of_current = (
        "EXISTS (SELECT 1 FROM tenant_memberships m "
        "WHERE m.user_id = {col} AND m.tenant_id = app_tenant_id())"
    )
    for table, col in (("users", "users.id"), ("user_credentials", "user_credentials.user_id")):
        cond = member_of_current.format(col=col)
        stmts += [
            f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY",
            f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY",
            f"CREATE POLICY member_select ON {table} FOR SELECT USING ({cond})",
            f"CREATE POLICY member_update ON {table} FOR UPDATE USING ({cond}) WITH CHECK ({cond})",
            f"CREATE POLICY tenant_context_insert ON {table} FOR INSERT "
            "WITH CHECK (app_tenant_id() IS NOT NULL)",
        ]
    return stmts


def _grant_statements() -> list[str]:
    return [
        """
        DO $$ BEGIN
          IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'lms_app') THEN
            RAISE EXCEPTION 'Role lms_app must exist (see infra/postgres/init/01-roles.sql)';
          END IF;
          IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'lms_app'
                     AND (rolsuper OR rolbypassrls)) THEN
            RAISE EXCEPTION 'Role lms_app must not be superuser or BYPASSRLS';
          END IF;
        END $$
        """,
        "GRANT USAGE ON SCHEMA public TO lms_app",
        # Reset anything inherited from default privileges, then grant explicitly.
        "REVOKE ALL ON ALL TABLES IN SCHEMA public FROM lms_app",
        # Reference / platform data: read-only for the runtime role.
        "GRANT SELECT ON tenants, tenant_domains, permissions TO lms_app",
        # Identity: never deleted by the app (disable instead).
        "GRANT SELECT, INSERT, UPDATE ON users, user_credentials TO lms_app",
        "GRANT SELECT, INSERT, UPDATE, DELETE ON "
        "tenant_memberships, roles, role_permissions, user_roles, sessions TO lms_app",
        # Append-only.
        "GRANT SELECT, INSERT ON audit_events TO lms_app",
        "GRANT EXECUTE ON FUNCTION app_tenant_id(), app_user_id() TO lms_app",
    ]


def upgrade() -> None:
    for stmt in DDL:
        op.execute(sa.text(stmt))
    for table in UPDATED_AT_TABLES:
        op.execute(
            sa.text(
                f"CREATE TRIGGER trg_{table}_updated_at BEFORE UPDATE ON {table} "
                "FOR EACH ROW EXECUTE FUNCTION set_updated_at()"
            )
        )
    for stmt in _rls_statements():
        op.execute(sa.text(stmt))
    for stmt in _grant_statements():
        op.execute(sa.text(stmt))


def downgrade() -> None:
    for table in [
        "audit_events",
        "sessions",
        "user_roles",
        "role_permissions",
        "roles",
        "tenant_memberships",
        "permissions",
        "user_credentials",
        "users",
        "tenant_domains",
        "tenants",
    ]:
        op.execute(sa.text(f"DROP TABLE IF EXISTS {table} CASCADE"))
    for fn in (
        "audit_events_immutable()",
        "app_user_id()",
        "app_tenant_id()",
        "set_updated_at()",
    ):
        op.execute(sa.text(f"DROP FUNCTION IF EXISTS {fn} CASCADE"))
