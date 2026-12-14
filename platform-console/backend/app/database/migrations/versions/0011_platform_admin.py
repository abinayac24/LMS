"""Platform administration (Phase 3): dashboard permission, role descriptions, system-role
protection, tenant-invisible custom platform roles, and platform-audience session administration.

1. `dashboard.view` joins the catalog and is granted to the three seeded system platform roles.
2. `roles.description` (optional, at most 500 characters).
3. Custom platform roles are invisible to tenant contexts: `roles_app_select` keeps SYSTEM
   platform roles, plus a custom platform role only for a user who holds an assignment of it
   (the platform actor and grant loader resolve a Super Admin through the app role, user-only
   context). Before this, every tenant context could read every platform role, which was
   harmless while only seeded roles existed but would leak a name a Super Admin typed. Tenant
   accounts can never hold platform roles (ck_role_assignments_account_scope), so tenants never
   see one. role_permissions follows automatically (its policy looks through roles).
4. System roles are immutable for every runtime role, in the database, not only in app code:
   `agnohire_platform` has USING (true) on roles and role_permissions, so without this trigger a
   bug in a platform route could edit a seeded role. Only the migrator (seeding) and superusers
   (who can disable triggers anyway; test fixtures run as one) pass.
5. `agnohire_platform` may read and revoke PLATFORM-audience sessions of PLATFORM accounts, on
   listed columns only (never ip_address or amr), and only ever with reason 'admin_revoked'. Tenant sessions stay invisible
   to it (ADR-0011: metadata only). Revoking the session row is enough: refresh refuses a revoked
   session (auth/service.py), so refresh_tokens needs no new grant.

Revision ID: 0011
Revises: 0010
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0011"
down_revision: str | None = "0010"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NEW_PERMISSIONS: list[tuple[str, str]] = [("dashboard.view", "View dashboard")]
SYSTEM_PLATFORM_ROLES = (
    "platform_owner",
    "platform_security_admin",
    "platform_auditor",
)

_PLATFORM_SESSION = (
    "audience = 'platform' AND EXISTS (SELECT 1 FROM users u"
    " WHERE u.id = auth_sessions.user_id AND u.account_type = 'PLATFORM')"
)


def _run(sql: str, **params: object):  # type: ignore[no-untyped-def]
    return op.get_bind().execute(sa.text(sql), params)


def upgrade() -> None:
    # ------------------------------ 1. dashboard.view (seed, as the migrator) -----------------
    # Like 0009: FORCE RLS binds the owner too and the migrator has no policies, so both tables
    # the seed reads or writes are NO FORCE for this transaction only (the ALTERs hold an
    # exclusive lock until commit, so nothing can observe the window).
    op.execute(
        "ALTER TABLE roles NO FORCE ROW LEVEL SECURITY;"
        " ALTER TABLE role_permissions NO FORCE ROW LEVEL SECURITY"
    )
    for code, description in NEW_PERMISSIONS:
        _run(
            "INSERT INTO permissions (code, description) VALUES (:code, :d)",
            code=code,
            d=description,
        )
        result = _run(
            "INSERT INTO role_permissions (role_id, permission_id)"
            " SELECT r.id, p.id FROM roles r, permissions p"
            " WHERE r.scope = 'platform' AND r.is_system AND r.deleted_at IS NULL"
            " AND r.code IN ('platform_owner', 'platform_security_admin', 'platform_auditor')"
            " AND p.code = :code",
            code=code,
        )
        if result.rowcount != len(SYSTEM_PLATFORM_ROLES):
            raise RuntimeError(
                f"seed mismatch for {code}: linked {result.rowcount} roles"
            )
    op.execute(
        "ALTER TABLE roles FORCE ROW LEVEL SECURITY;"
        " ALTER TABLE role_permissions FORCE ROW LEVEL SECURITY"
    )

    op.execute(
        r"""
        -- ------------------------------ 2. role descriptions ---------------------------------
        ALTER TABLE roles
            ADD COLUMN description text,
            ADD CONSTRAINT ck_roles_description CHECK (char_length(description) <= 500);

        -- ------------------- 3. custom platform roles invisible to tenants -------------------
        -- A custom platform role stays readable by the ONE kind of caller that needs it: a user
        -- who holds an assignment of it (the platform actor and grant loader resolve a Super
        -- Admin through the app role in a user-only context, ADR-0018/0029). The EXISTS runs
        -- under ra_app_self_select (own rows only), and tenant accounts can never hold a
        -- platform assignment, so tenants never see one. No recursion: role_assignments'
        -- policies do not read roles.
        DROP POLICY roles_app_select ON roles;
        CREATE POLICY roles_app_select ON roles FOR SELECT TO agnohire_app
            USING (
                (scope = 'platform'
                    AND (app_organization_id() IS NOT NULL OR app_user_id() IS NOT NULL)
                    AND (is_system OR EXISTS (
                        SELECT 1 FROM role_assignments ra
                        WHERE ra.role_id = roles.id AND ra.user_id = app_user_id())))
                OR (scope = 'organization' AND organization_id = app_organization_id())
                OR (scope = 'workspace' AND workspace_id = app_workspace_id()
                    AND organization_id = app_organization_id())
            );

        -- ---------------------------- 4. system roles are immutable --------------------------
        CREATE FUNCTION may_change_system_roles() RETURNS boolean
        LANGUAGE sql STABLE
        SET search_path = pg_catalog, pg_temp
        AS $$
            SELECT current_user = 'agnohire_migrator'
                OR COALESCE((SELECT rolsuper FROM pg_roles WHERE rolname = current_user), false)
        $$;

        CREATE FUNCTION protect_system_roles() RETURNS trigger
        LANGUAGE plpgsql
        SET search_path = pg_catalog, pg_temp
        AS $$
        BEGIN
            IF public.may_change_system_roles() THEN
                RETURN COALESCE(NEW, OLD);
            END IF;
            IF TG_OP IN ('UPDATE', 'DELETE') AND OLD.is_system THEN
                RAISE EXCEPTION 'system roles are read-only' USING ERRCODE = 'restrict_violation';
            END IF;
            IF TG_OP IN ('INSERT', 'UPDATE') AND NEW.is_system THEN
                RAISE EXCEPTION 'system roles are read-only' USING ERRCODE = 'restrict_violation';
            END IF;
            RETURN COALESCE(NEW, OLD);
        END
        $$;
        CREATE TRIGGER trg_roles_protect_system BEFORE INSERT OR UPDATE OR DELETE ON roles
            FOR EACH ROW EXECUTE FUNCTION protect_system_roles();

        CREATE FUNCTION protect_system_role_permissions() RETURNS trigger
        LANGUAGE plpgsql
        SET search_path = pg_catalog, pg_temp
        AS $$
        BEGIN
            IF public.may_change_system_roles() THEN
                RETURN COALESCE(NEW, OLD);
            END IF;
            -- role_id is immutable (trg_role_permissions_immutable), so one id covers every op.
            -- Read under the caller's RLS. A role the caller cannot see cannot be linked anyway
            -- (the runtime roles' own role_permissions policies look through roles too).
            IF EXISTS (SELECT 1 FROM public.roles r
                       WHERE r.is_system AND r.id = COALESCE(NEW.role_id, OLD.role_id)) THEN
                RAISE EXCEPTION 'system roles are read-only' USING ERRCODE = 'restrict_violation';
            END IF;
            RETURN COALESCE(NEW, OLD);
        END
        $$;
        CREATE TRIGGER trg_role_permissions_protect_system
            BEFORE INSERT OR UPDATE OR DELETE ON role_permissions
            FOR EACH ROW EXECUTE FUNCTION protect_system_role_permissions();
        """
    )

    # --------------------------- 5. platform-audience session administration -------------------
    op.execute(
        f"""
        -- No ip_address, no amr (ADR-0036). user_agent is readable only so the server can reduce
        -- it to "browser on operating system" (app/auth/user_agent.py); the raw string is never
        -- returned by any platform endpoint.
        GRANT SELECT (id, user_id, audience, created_at, last_used_at, expires_at, revoked_at,
                      revoked_reason, user_agent)
            ON auth_sessions TO agnohire_platform;
        GRANT UPDATE (revoked_at, revoked_reason) ON auth_sessions TO agnohire_platform;
        CREATE POLICY as_platform_select ON auth_sessions FOR SELECT TO agnohire_platform
            USING ({_PLATFORM_SESSION});
        CREATE POLICY as_platform_revoke ON auth_sessions FOR UPDATE TO agnohire_platform
            USING ({_PLATFORM_SESSION} AND revoked_at IS NULL)
            WITH CHECK ({_PLATFORM_SESSION} AND revoked_reason = 'admin_revoked');
        """
    )


def downgrade() -> None:
    op.execute(
        """
        DROP POLICY IF EXISTS as_platform_revoke ON auth_sessions;
        DROP POLICY IF EXISTS as_platform_select ON auth_sessions;
        REVOKE UPDATE (revoked_at, revoked_reason) ON auth_sessions FROM agnohire_platform;
        REVOKE SELECT (id, user_id, audience, created_at, last_used_at, expires_at, revoked_at,
                       revoked_reason, user_agent)
            ON auth_sessions FROM agnohire_platform;

        DROP TRIGGER IF EXISTS trg_role_permissions_protect_system ON role_permissions;
        DROP TRIGGER IF EXISTS trg_roles_protect_system ON roles;
        DROP FUNCTION IF EXISTS protect_system_role_permissions();
        DROP FUNCTION IF EXISTS protect_system_roles();
        DROP FUNCTION IF EXISTS may_change_system_roles();

        DROP POLICY roles_app_select ON roles;
        CREATE POLICY roles_app_select ON roles FOR SELECT TO agnohire_app
            USING (
                (scope = 'platform'
                    AND (app_organization_id() IS NOT NULL OR app_user_id() IS NOT NULL))
                OR (scope = 'organization' AND organization_id = app_organization_id())
                OR (scope = 'workspace' AND workspace_id = app_workspace_id()
                    AND organization_id = app_organization_id())
            );

        ALTER TABLE roles DROP CONSTRAINT ck_roles_description, DROP COLUMN description;
        """
    )
    op.execute("ALTER TABLE role_permissions NO FORCE ROW LEVEL SECURITY")
    for code, _description in NEW_PERMISSIONS:
        _run(
            "DELETE FROM role_permissions WHERE permission_id IN"
            " (SELECT id FROM permissions WHERE code = :code)",
            code=code,
        )
        _run("DELETE FROM permissions WHERE code = :code", code=code)
    op.execute("ALTER TABLE role_permissions FORCE ROW LEVEL SECURITY")
