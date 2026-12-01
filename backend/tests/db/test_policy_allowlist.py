"""Organization-context branches are an explicit allow-list (ADR-0018).

A policy for the app role on a workspace-scoped table that does NOT mention the workspace context
is an "organization-only" or "self" branch. Only the branches below are approved. Adding one to a
future table (for example academic-structure tables) fails this test until it is a deliberate,
reviewed decision.
"""

from typing import Any

import psycopg

APPROVED_NON_WORKSPACE_APP_POLICIES = {
    # Org Admins read their workspaces' institution PROFILES (SELECT only).
    ("institutions", "institutions_app_org_select", "SELECT"),
    # A user reads their own membership rows (resolves memberships before choosing a workspace).
    ("workspace_memberships", "wm_app_self_select", "SELECT"),
    # A user reads their own role assignments (resolves which organizations/workspaces/platform
    # roles to look at before a context is chosen). Own rows only; assignment metadata, not data.
    ("role_assignments", "ra_app_self_select", "SELECT"),
}

QUERY = """
SELECT p.tablename, p.policyname, p.cmd, coalesce(p.qual, '') || coalesce(p.with_check, '')
FROM pg_policies p
WHERE p.schemaname = 'public'
  AND 'agnohire_app' = ANY (p.roles)
  AND EXISTS (SELECT 1 FROM information_schema.columns c
              WHERE c.table_schema = 'public' AND c.table_name = p.tablename
                AND c.column_name = 'workspace_id')
"""


def test_only_approved_app_policies_skip_the_workspace_context(
    admin: "psycopg.Connection[Any]",
) -> None:
    found = admin.execute(QUERY).fetchall()
    assert found, "expected app policies on workspace-scoped tables"
    unapproved = [
        (table, policy, cmd)
        for table, policy, cmd, definition in found
        if "app_workspace_id" not in definition
        and (table, policy, cmd) not in APPROVED_NON_WORKSPACE_APP_POLICIES
    ]
    assert unapproved == []


def test_approved_exceptions_still_exist_and_are_read_only(
    admin: "psycopg.Connection[Any]",
) -> None:
    found = {(t, p, c) for t, p, c, _ in admin.execute(QUERY).fetchall()}
    assert found >= APPROVED_NON_WORKSPACE_APP_POLICIES
