"""role_assignments, role templates and the seeded permission catalog (ADR-0028).

Authorization data is rows, not code: these tests pin that the seed matches what the migration
declares, that assignments are scoped by RLS and composite keys, and that the app role cannot
grant a role to someone outside the workspace.
"""

from typing import Any

import psycopg
from sqlalchemy import Engine, text

from app.tenancy.context import TenantContext
from scripts import seed_test_tenants as s
from tests.db.helpers import (
    CHECK_VIOLATION,
    FK_VIOLATION,
    RESTRICT_VIOLATION,
    RLS_OR_PRIVILEGE,
    UNIQUE_VIOLATION,
    expect_error,
    expect_pg_error,
    load_migration,
    load_rbac_seed,
    platform_tx,
    rowcount,
    rows,
    run,
    scalar,
    tenant_tx,
)

CTX_A1 = TenantContext(s.ORG_A, s.WS_A1, s.USER_A1)
SEED = load_rbac_seed()
# Permissions added after 0009 and granted to every seeded platform role (0011: dashboard.view).
LATER = load_migration("0011_platform_admin.py", "NEW_PERMISSIONS")
ADDED_TO_SYSTEM_ROLES = {code for code, _description in LATER.NEW_PERMISSIONS}
assert {"dashboard.view"} == ADDED_TO_SYSTEM_ROLES, ADDED_TO_SYSTEM_ROLES
# Permissions added in 0014 for customer CRM: customer.view and customer.view_all granted to all platform roles
ADDED_TO_SYSTEM_ROLES |= {"customer.view", "customer.view_all"}
# Permissions added later still and granted to the platform owner ONLY (0012: email settings, 0014: customer create/update/manage).
OWNER_ONLY_MIGRATION = load_migration("0012_email_settings.py", "NEW_PERMISSIONS")
ADDED_TO_OWNER_ONLY = {code for code, _description in OWNER_ONLY_MIGRATION.NEW_PERMISSIONS}
assert {"notification.view_settings", "notification.update_settings"} == ADDED_TO_OWNER_ONLY
ADDED_TO_OWNER_ONLY |= {"customer.create", "customer.update", "customer.manage"}


def ids(session_rows: list[tuple[Any, ...]]) -> set[Any]:
    return {row[0] for row in session_rows}


# --------------------------------------- seeded catalog --------------------------------------


def test_every_catalog_permission_is_seeded(admin: "psycopg.Connection[Any]") -> None:
    in_db = {r[0] for r in run(admin, "SELECT code FROM permissions").fetchall()}
    assert set(SEED.CATALOG) <= in_db
    # The verbs the spec names exist for the resources that need them.
    for code in ("workspace.view_all", "invitation.create", "role_assignment.manage"):
        assert code in in_db
    assert "session.delete_all" in in_db and "audit_event.export" in in_db


def test_platform_owner_holds_every_permission(admin: "psycopg.Connection[Any]") -> None:
    row = run(
        admin,
        "SELECT count(*) FROM role_permissions rp JOIN roles r ON r.id = rp.role_id"
        " WHERE r.scope = 'platform' AND r.code = 'platform_owner'",
    ).fetchone()
    assert row is not None
    assert row[0] == len(set(SEED.CATALOG) | ADDED_TO_SYSTEM_ROLES | ADDED_TO_OWNER_ONLY)


def test_platform_roles_match_the_declared_data(admin: "psycopg.Connection[Any]") -> None:
    for code, _name, permission_codes in SEED.PLATFORM_ROLES:
        role = run(
            admin,
            "SELECT is_system, organization_id, workspace_id FROM roles"
            " WHERE scope = 'platform' AND code = %s",
            (code,),
        ).fetchone()
        assert role == (True, None, None), code
        granted = {
            r[0]
            for r in run(
                admin,
                "SELECT p.code FROM role_permissions rp JOIN roles r ON r.id = rp.role_id"
                " JOIN permissions p ON p.id = rp.permission_id"
                " WHERE r.scope = 'platform' AND r.code = %s",
                (code,),
            ).fetchall()
        }
        expected = set(permission_codes) | ADDED_TO_SYSTEM_ROLES
        if code == "platform_owner":
            expected |= ADDED_TO_OWNER_ONLY
        assert granted == expected, code


def test_role_templates_match_the_declared_data(admin: "psycopg.Connection[Any]") -> None:
    for scope, code, _name, _description, permission_codes in SEED.ROLE_TEMPLATES:
        granted = {
            r[0]
            for r in run(
                admin,
                "SELECT p.code FROM role_templates t"
                " JOIN role_template_permissions tp ON tp.template_id = t.id"
                " JOIN permissions p ON p.id = tp.permission_id"
                " WHERE t.scope = %s AND t.code = %s",
                (scope, code),
            ).fetchall()
        }
        assert granted == set(permission_codes), code


def test_organization_template_grants_no_workspace_administration() -> None:
    """Organization membership never carries workspace data access (spec 3.2, ADR-0002)."""
    org_template = next(t for t in SEED.ROLE_TEMPLATES if t[0] == "organization")
    forbidden = {
        "workspace.update",
        "workspace.configure",
        "workspace.manage",
        "institution.create",
        "institution.update_all",
        "institution.configure",
    }
    assert forbidden.isdisjoint(org_template[4])


def test_seeded_role_permission_conditions_default_to_empty(
    admin: "psycopg.Connection[Any]",
) -> None:
    row = run(admin, "SELECT count(*) FROM role_permissions WHERE conditions <> '{}'::jsonb")
    assert row.fetchone() == (0,)
    expect_pg_error(
        admin,
        "INSERT INTO role_permissions (role_id, permission_id, conditions) VALUES (%s, %s, '[]'::jsonb)",
        (s.ROLE_B1, s.PERM_EDIT),
        CHECK_VIOLATION,
    )


# -------------------------------------- template visibility ----------------------------------


def test_templates_need_a_real_context_and_cannot_be_written(
    app_engine: Engine, platform_engine: Engine
) -> None:
    with app_engine.connect() as connection:
        assert not connection.exec_driver_sql("SELECT count(*) FROM role_templates").scalar_one()
    with tenant_tx(TenantContext(organization_id=s.ORG_A), app_engine) as session:
        assert scalar(session, "SELECT count(*) FROM role_templates") == len(SEED.ROLE_TEMPLATES)
        assert scalar(session, "SELECT count(*) FROM role_template_permissions") > 0
        expect_error(
            session,
            "INSERT INTO role_templates (scope, code, name) VALUES ('workspace', 'evil', 'Evil')",
            RLS_OR_PRIVILEGE,
        )
        expect_error(session, "DELETE FROM role_templates", RLS_OR_PRIVILEGE)
    with platform_tx(platform_engine) as session:
        assert scalar(session, "SELECT count(*) FROM role_templates") == len(SEED.ROLE_TEMPLATES)
        expect_error(
            session,
            "INSERT INTO role_templates (scope, code, name) VALUES ('workspace', 'evil', 'Evil')",
            RLS_OR_PRIVILEGE,
        )


# ------------------------------------- role_assignments RLS ----------------------------------


def test_workspace_context_sees_only_that_workspaces_assignments(app_engine: Engine) -> None:
    with tenant_tx(TenantContext(s.ORG_A, s.WS_A1), app_engine) as session:
        assert ids(rows(session, "SELECT id FROM role_assignments")) == {
            s.ASSIGN_A1,
            s.ASSIGN_MULTI_A1,
        }
    with tenant_tx(TenantContext(s.ORG_A, s.WS_A2), app_engine) as session:
        assert ids(rows(session, "SELECT id FROM role_assignments")) == {
            s.ASSIGN_A2,
            s.ASSIGN_MULTI_A2,
        }
    with tenant_tx(TenantContext(s.ORG_B, s.WS_B1), app_engine) as session:
        assert ids(rows(session, "SELECT id FROM role_assignments")) == {s.ASSIGN_B1}


def test_organization_only_context_sees_no_assignments(app_engine: Engine) -> None:
    # Organization-scope assignments are read through the user's own context, never through an
    # organization-only context (no organization branch exists until Phase 5, ADR-0027).
    with tenant_tx(TenantContext(organization_id=s.ORG_A), app_engine) as session:
        assert scalar(session, "SELECT count(*) FROM role_assignments") == 0


def test_user_only_context_reads_their_own_assignments_across_scopes(app_engine: Engine) -> None:
    with tenant_tx(TenantContext(user_id=s.USER_ORG_A), app_engine) as session:
        assert ids(rows(session, "SELECT id FROM role_assignments")) == {s.ASSIGN_ORG_A}
    with tenant_tx(TenantContext(user_id=s.USER_MULTI), app_engine) as session:
        assert ids(rows(session, "SELECT id FROM role_assignments")) == {
            s.ASSIGN_MULTI_A1,
            s.ASSIGN_MULTI_A2,
        }
        # The self-read branch is SELECT only: no UPDATE policy applies in a user-only context,
        # so an edit matches no rows.
        assert (
            rowcount(
                session,
                "UPDATE role_assignments SET status = 'REVOKED' WHERE user_id = :me",
                me=s.USER_MULTI,
            )
            == 0
        )


ASSIGN = (
    "INSERT INTO role_assignments (user_id, user_account_type, role_id, scope, organization_id,"
    " workspace_id) VALUES (:user, 'TENANT', :role, :scope, :org, :ws)"
)


def test_app_role_grants_roles_only_to_active_members_of_its_own_workspace(
    app_engine: Engine,
) -> None:
    with tenant_tx(CTX_A1, app_engine) as session:
        role = scalar(
            session,
            "INSERT INTO roles (scope, organization_id, workspace_id, code, name)"
            " VALUES ('workspace', :org, :ws, 'assistant', 'Assistant') RETURNING id",
            org=s.ORG_A,
            ws=s.WS_A1,
        )
        params = {"role": role, "scope": "workspace", "org": s.ORG_A, "ws": s.WS_A1}
        # A member of A1: allowed.
        session.execute(text(ASSIGN), {**params, "user": s.USER_MULTI})
        # Not a member of A1 (member of the sibling A2, or of another organization): refused.
        for outsider in (s.USER_A2, s.USER_B1):
            expect_error(session, ASSIGN, RLS_OR_PRIVILEGE, **params, user=outsider)
        # Wrong scope for a workspace context, or another workspace entirely: refused.
        expect_error(
            session,
            ASSIGN,
            RLS_OR_PRIVILEGE,
            user=s.USER_MULTI,
            role=s.ROLE_ORG_A,
            scope="organization",
            org=s.ORG_A,
            ws=None,
        )
        expect_error(
            session,
            ASSIGN,
            RLS_OR_PRIVILEGE,
            user=s.USER_MULTI,
            role=s.ROLE_A2,
            scope="workspace",
            org=s.ORG_A,
            ws=s.WS_A2,
        )
        expect_error(session, "DELETE FROM role_assignments", RLS_OR_PRIVILEGE)


# ---------------------------------- role_assignments constraints ------------------------------


def test_role_must_have_the_assignments_scope_organization_and_workspace(
    admin: "psycopg.Connection[Any]",
) -> None:
    insert = (
        "INSERT INTO role_assignments (user_id, user_account_type, role_id, scope,"
        " organization_id, workspace_id) VALUES (%s, 'TENANT', %s, %s, %s, %s)"
    )
    # USER_B1 holds no assignment of ROLE_A1/ROLE_A2, so the unique index cannot fire first and
    # each case proves the foreign key on its own.
    # Another workspace's role.
    expect_pg_error(
        admin, insert, (s.USER_B1, s.ROLE_A2, "workspace", s.ORG_A, s.WS_A1), FK_VIOLATION
    )
    # A workspace role used at organization scope.
    expect_pg_error(
        admin, insert, (s.USER_B1, s.ROLE_A1, "organization", s.ORG_A, None), FK_VIOLATION
    )
    # A workspace that does not belong to the stated organization.
    expect_pg_error(
        admin, insert, (s.USER_B1, s.ROLE_A1, "workspace", s.ORG_B, s.WS_A1), FK_VIOLATION
    )


def test_assignment_shape_uniqueness_and_immutability(admin: "psycopg.Connection[Any]") -> None:
    expect_pg_error(
        admin,
        "INSERT INTO role_assignments (user_id, user_account_type, role_id, scope, organization_id,"
        " workspace_id) VALUES (%s, 'TENANT', %s, 'workspace', %s, %s)",
        (s.USER_A1, s.ROLE_A1, s.ORG_A, s.WS_A1),
        UNIQUE_VIOLATION,
    )
    expect_pg_error(
        admin,
        "INSERT INTO role_assignments (user_id, user_account_type, role_id, scope, organization_id,"
        " workspace_id, resource_ids) VALUES (%s, 'TENANT', %s, 'workspace', %s, %s, '[]'::jsonb)",
        (s.USER_A2, s.ROLE_A1, s.ORG_A, s.WS_A1),
        CHECK_VIOLATION,
    )
    expect_pg_error(
        admin,
        "UPDATE role_assignments SET role_id = %s WHERE id = %s",
        (s.ROLE_A2, s.ASSIGN_A1),
        RESTRICT_VIOLATION,
    )
