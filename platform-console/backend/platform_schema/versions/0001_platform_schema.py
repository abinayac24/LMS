# ruff: noqa: E501
"""The 12 reference tables the five built modules use, in schema `platform`.

Revision ID: p0001

Generated from the reference app's real final schema (pg_dump of its 0001-0014 chain), then trimmed:

* KEPT: users, user_credentials, auth_sessions, refresh_tokens, roles, permissions,
  role_permissions, role_assignments, invitations, audit_events, email_settings, customer_profiles,
  with their indexes, triggers, RLS policies, grants and the 16 helper functions they need.
* DROPPED (Soon modules, or replaced by the LMS `tenants` table): organizations, workspaces,
  institutions, organization_memberships, workspace_memberships, role_templates,
  role_template_permissions, and every constraint / policy / grant that referred to them.
* `customer_profiles.organization_id` now references `public.tenants(id)`: an organization IS a
  tenant. The other `organization_id` columns stay as plain uuids (platform-scope rows leave them
  NULL; audit rows may carry a tenant id without blocking on it).
* Seed: the permission catalogue (76 codes, unchanged, so every sidebar item still resolves) and the
  three platform system roles with their grants.
"""

from pathlib import Path

import sqlalchemy as sa
from alembic import op

revision: str = "p0001"
down_revision: str | None = None
branch_labels: None = None
depends_on: None = None

HERE = Path(__file__).parent


def _split(sql: str) -> list[str]:
    """Split on statement ends, keeping $$ bodies whole."""
    out: list[str] = []
    buf: list[str] = []
    in_body = False
    for line in sql.split("\n"):
        buf.append(line)
        if line.count("$$") % 2 == 1:
            in_body = not in_body
        if not in_body and line.rstrip().endswith(";"):
            stmt = "\n".join(buf).strip()
            if stmt:
                out.append(stmt)
            buf = []
    tail = "\n".join(buf).strip()
    if tail:
        out.append(tail)
    return out


def upgrade() -> None:
    bind = op.get_bind()
    # Safety net: the migrator is the only role allowed to build this schema.
    if bind.execute(sa.text("SELECT current_user")).scalar() != "agnohire_migrator":
        raise RuntimeError("run this chain as agnohire_migrator (see bootstrap_roles.sql)")
    op.execute(sa.text("SET LOCAL check_function_bodies = false"))
    for stmt in _split((HERE / "0001_platform_schema.sql").read_text(encoding="utf8")):
        op.execute(sa.text(stmt))
    # customer_profiles -> tenants (an organization is a tenant). Needs REFERENCES on tenants.
    op.execute(
        sa.text(
            "ALTER TABLE platform.customer_profiles ADD CONSTRAINT customer_profiles_tenant_fkey "
            "FOREIGN KEY (organization_id) REFERENCES public.tenants (id) ON DELETE RESTRICT"
        )
    )
    # Seed as the migrator: roles / role_permissions are FORCE RLS; relax for this transaction only.
    op.execute(
        sa.text(
            "ALTER TABLE platform.roles NO FORCE ROW LEVEL SECURITY;"
            " ALTER TABLE platform.role_permissions NO FORCE ROW LEVEL SECURITY"
        )
    )
    for stmt in _split((HERE / "0001_platform_seed.sql").read_text(encoding="utf8")):
        op.execute(sa.text(stmt))
    op.execute(
        sa.text(
            "ALTER TABLE platform.roles FORCE ROW LEVEL SECURITY;"
            " ALTER TABLE platform.role_permissions FORCE ROW LEVEL SECURITY"
        )
    )


def downgrade() -> None:
    # Remove what this revision built (tables, then functions); keep the schema and its version table.
    op.execute(
        sa.text(
            """
            DO $$
            DECLARE r record;
            BEGIN
              FOR r IN SELECT c.relname FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
                       WHERE n.nspname = 'platform' AND c.relkind = 'r' AND c.relname <> 'alembic_version'
              LOOP EXECUTE format('DROP TABLE IF EXISTS platform.%I CASCADE', r.relname); END LOOP;
              FOR r IN SELECT p.oid::regprocedure AS sig FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
                       WHERE n.nspname = 'platform'
              LOOP EXECUTE format('DROP FUNCTION IF EXISTS %s CASCADE', r.sig); END LOOP;
            END $$
            """
        )
    )
