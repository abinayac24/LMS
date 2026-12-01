"""Organization membership/context alone never opens workspace data (ADR-0002, ADR-0017)."""

from typing import Any

import psycopg
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from app.tenancy.context import TenantContext
from scripts import seed_test_tenants as s
from tests.db.helpers import RLS_OR_PRIVILEGE, expect_error, rowcount, rows, run, scalar, tenant_tx

ORG_ONLY_A = TenantContext(organization_id=s.ORG_A)


def ids(session: Session, statement: str) -> set[Any]:
    return {r[0] for r in rows(session, statement)}


def test_org_context_sees_no_workspace_data(app_engine: Engine) -> None:
    with tenant_tx(ORG_ONLY_A, app_engine) as session:
        assert scalar(session, "SELECT count(*) FROM workspace_memberships") == 0
        assert scalar(session, "SELECT count(*) FROM roles WHERE scope = 'workspace'") == 0
        assert (
            scalar(
                session,
                "SELECT count(*) FROM role_permissions rp "
                "JOIN roles r ON r.id = rp.role_id WHERE r.scope = 'workspace'",
            )
            == 0
        )
        # Only organization-level audit events (workspace_id IS NULL), never workspace events.
        assert (
            scalar(session, "SELECT count(*) FROM audit_events WHERE workspace_id IS NOT NULL") == 0
        )
        assert scalar(session, "SELECT count(*) FROM audit_events") == 1


def test_org_context_sees_registry_and_institution_profiles_only(app_engine: Engine) -> None:
    with tenant_tx(ORG_ONLY_A, app_engine) as session:
        assert ids(session, "SELECT id FROM organizations") == {s.ORG_A}
        assert ids(session, "SELECT id FROM workspaces") == {s.WS_A1, s.WS_A2}
        # Institution PROFILES are readable (approved branch) ...
        assert ids(session, "SELECT id FROM institutions") == {s.INST_A1, s.INST_A2}
        # ... but read-only: no writes through the org-context branch.
        expect_error(
            session,
            "INSERT INTO institutions (organization_id, workspace_id, name, code, institution_type)"
            " VALUES (:org, :ws, 'X', 'XX', 'COLLEGE')",
            RLS_OR_PRIVILEGE,
            org=s.ORG_A,
            ws=s.WS_A1,
        )
        assert (
            rowcount(session, "UPDATE institutions SET name = 'x' WHERE id = :id", id=s.INST_A1)
            == 0
        )


def test_org_context_cannot_cross_organizations(app_engine: Engine) -> None:
    with tenant_tx(ORG_ONLY_A, app_engine) as session:
        assert (
            scalar(session, "SELECT count(*) FROM workspaces WHERE organization_id = :o", o=s.ORG_B)
            == 0
        )
        assert (
            scalar(
                session, "SELECT count(*) FROM institutions WHERE organization_id = :o", o=s.ORG_B
            )
            == 0
        )
        assert (
            scalar(
                session,
                "SELECT count(*) FROM organization_memberships WHERE organization_id = :o",
                o=s.ORG_B,
            )
            == 0
        )


def test_org_context_user_visibility_is_org_members_only(app_engine: Engine) -> None:
    with tenant_tx(ORG_ONLY_A, app_engine) as session:
        assert ids(session, "SELECT id FROM users") == {s.USER_ORG_A}
        assert ids(session, "SELECT user_id FROM organization_memberships") == {s.USER_ORG_A}


def test_workspace_context_does_not_see_organization_level_rows(app_engine: Engine) -> None:
    with tenant_tx(TenantContext(s.ORG_A, s.WS_A1), app_engine) as session:
        assert scalar(session, "SELECT count(*) FROM organization_memberships") == 0
        # Workspace admins see workspace members, not the organization's other members.
        assert ids(session, "SELECT id FROM users") == {s.USER_A1, s.USER_MULTI}


def test_user_only_context_sees_only_own_memberships(
    app_engine: Engine, admin: "psycopg.Connection[Any]"
) -> None:
    # Ground truth from the database itself (superuser, RLS bypassed): how many platform roles exist.
    row = run(admin, "SELECT count(*) FROM roles WHERE scope = 'platform'").fetchone()
    assert row is not None and row[0] > 0
    platform_roles = row[0]
    with tenant_tx(TenantContext(user_id=s.USER_MULTI), app_engine) as session:
        assert ids(session, "SELECT workspace_id FROM workspace_memberships") == {s.WS_A1, s.WS_A2}
        assert ids(session, "SELECT id FROM users") == {s.USER_MULTI}
        for table in ("institutions", "workspaces", "organizations", "audit_events"):
            assert scalar(session, f"SELECT count(*) FROM {table}") == 0, table
        # Only platform system role definitions are visible (all of them, and nothing else):
        # never an organization or workspace role (ADR-0029).
        assert scalar(session, "SELECT count(*) FROM roles WHERE scope <> 'platform'") == 0
        assert scalar(session, "SELECT count(*) FROM roles") == platform_roles
    with tenant_tx(TenantContext(user_id=s.USER_ORG_A), app_engine) as session:
        assert ids(session, "SELECT organization_id FROM organization_memberships") == {s.ORG_A}
        assert scalar(session, "SELECT count(*) FROM workspace_memberships") == 0
