"""Partial unique indexes (WHERE deleted_at IS NULL): reuse after soft delete, no active duplicates."""

from typing import Any

import psycopg

from scripts import seed_test_tenants as s
from tests.db.helpers import UNIQUE_VIOLATION, expect_pg_error, run

Conn = "psycopg.Connection[Any]"


def soft_delete(
    conn: "psycopg.Connection[Any]", table: str, where: str, params: tuple[Any, ...]
) -> None:
    run(conn, f"UPDATE {table} SET deleted_at = now() WHERE {where}", params)


def test_organization_code(admin: "psycopg.Connection[Any]") -> None:
    insert = "INSERT INTO organizations (name, code, type, billing_currency) VALUES ('Reuse', 'REUSE-1', 'X', 'USD')"
    run(admin, insert)
    expect_pg_error(admin, insert, (), UNIQUE_VIOLATION)
    soft_delete(admin, "organizations", "code = %s", ("REUSE-1",))
    run(admin, insert)  # code reusable after soft delete
    expect_pg_error(admin, insert, (), UNIQUE_VIOLATION)


def test_workspace_code_is_unique_per_organization(admin: "psycopg.Connection[Any]") -> None:
    insert = "INSERT INTO workspaces (organization_id, name, code) VALUES (%s, 'W', %s)"
    # 'A1' exists in organization A; the same code in organization B is fine ...
    run(admin, insert, (s.ORG_B, "A1"))
    # ... but not twice inside one organization.
    expect_pg_error(admin, insert, (s.ORG_A, "A1"), UNIQUE_VIOLATION)
    soft_delete(admin, "workspaces", "id = %s", (s.WS_A1,))
    run(admin, insert, (s.ORG_A, "A1"))


def test_subdomain_is_globally_unique_among_active_workspaces(
    admin: "psycopg.Connection[Any]",
) -> None:
    update = "UPDATE workspaces SET subdomain = 'alpha-one' WHERE id = %s"
    run(admin, update, (s.WS_A1,))
    expect_pg_error(admin, update, (s.WS_B1,), UNIQUE_VIOLATION)
    soft_delete(admin, "workspaces", "id = %s", (s.WS_A1,))
    run(admin, update, (s.WS_B1,))


def test_institution_code_is_unique_per_workspace(admin: "psycopg.Connection[Any]") -> None:
    insert = (
        "INSERT INTO institutions (organization_id, workspace_id, name, code, institution_type)"
        " VALUES (%s, %s, 'Dup', 'MAIN', 'COLLEGE')"
    )
    expect_pg_error(admin, insert, (s.ORG_A, s.WS_A1), UNIQUE_VIOLATION)
    soft_delete(admin, "institutions", "id = %s", (s.INST_A1,))
    run(admin, insert, (s.ORG_A, s.WS_A1))


def test_user_email(admin: "psycopg.Connection[Any]") -> None:
    insert = "INSERT INTO users (email, full_name) VALUES ('a1-admin@example.test', 'Clone')"
    expect_pg_error(admin, insert, (), UNIQUE_VIOLATION)
    soft_delete(admin, "users", "id = %s", (s.USER_A1,))
    run(admin, insert)


def test_role_code_is_unique_per_workspace(admin: "psycopg.Connection[Any]") -> None:
    insert = (
        "INSERT INTO roles (scope, organization_id, workspace_id, code, name)"
        " VALUES ('workspace', %s, %s, 'teacher', 'Teacher 2')"
    )
    expect_pg_error(admin, insert, (s.ORG_A, s.WS_A1), UNIQUE_VIOLATION)
    soft_delete(admin, "roles", "id = %s", (s.ROLE_A1,))
    run(admin, insert, (s.ORG_A, s.WS_A1))


def test_membership_can_be_re_added_after_soft_delete(admin: "psycopg.Connection[Any]") -> None:
    insert = (
        "INSERT INTO workspace_memberships (organization_id, workspace_id, user_id)"
        " VALUES (%s, %s, %s)"
    )
    expect_pg_error(admin, insert, (s.ORG_A, s.WS_A1, s.USER_A1), UNIQUE_VIOLATION)
    soft_delete(
        admin, "workspace_memberships", "workspace_id = %s AND user_id = %s", (s.WS_A1, s.USER_A1)
    )
    run(admin, insert, (s.ORG_A, s.WS_A1, s.USER_A1))
