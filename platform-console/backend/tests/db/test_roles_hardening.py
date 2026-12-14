"""The database roles cannot weaken or bypass RLS (ADR-0016)."""

from typing import Any

import psycopg
import pytest
from sqlalchemy import Engine, text

from app.tenancy.context import TenantContext
from scripts.seed_test_tenants import ORG_A, WS_A1
from tests.db.helpers import RLS_OR_PRIVILEGE, RLS_TABLES, expect_error, tenant_tx

CTX_A1 = TenantContext(ORG_A, WS_A1)


@pytest.mark.parametrize(
    "role", ["agnohire_app", "agnohire_platform", "agnohire_migrator", "agnohire_auth"]
)
def test_roles_are_not_privileged(admin: "psycopg.Connection[Any]", role: str) -> None:
    row = admin.execute(
        "SELECT rolsuper, rolbypassrls, rolcreaterole, rolcreatedb, rolreplication"
        " FROM pg_roles WHERE rolname = %s",
        (role,),
    ).fetchone()
    assert row == (False, False, False, False, False)


def test_every_tenant_table_has_forced_rls_and_policies(admin: "psycopg.Connection[Any]") -> None:
    found = admin.execute(
        "SELECT c.relname, c.relrowsecurity, c.relforcerowsecurity,"
        " (SELECT count(*) FROM pg_policy p WHERE p.polrelid = c.oid)"
        " FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace"
        " WHERE n.nspname = 'public' AND c.relkind = 'r' AND c.relrowsecurity"
    ).fetchall()
    assert {name for name, *_ in found} == set(RLS_TABLES)
    for name, enabled, forced, policies in found:
        assert enabled and forced and policies >= 1, name


def test_tables_are_owned_by_the_migrator_not_the_app(admin: "psycopg.Connection[Any]") -> None:
    owners = admin.execute(
        "SELECT DISTINCT tableowner FROM pg_tables WHERE schemaname = 'public'"
    ).fetchall()
    assert owners == [("agnohire_migrator",)]


@pytest.mark.parametrize(
    "statement",
    [
        "ALTER TABLE institutions DISABLE ROW LEVEL SECURITY",
        "ALTER TABLE institutions NO FORCE ROW LEVEL SECURITY",
        "DROP POLICY institutions_app_workspace ON institutions",
        "CREATE TABLE evil (id int)",
        "ALTER TABLE audit_events DISABLE TRIGGER ALL",
        "SET ROLE agnohire_migrator",
        "SET session_replication_role = replica",
        "ALTER ROLE agnohire_app BYPASSRLS",
    ],
)
def test_app_role_cannot_change_schema_or_escalate(app_engine: Engine, statement: str) -> None:
    with tenant_tx(CTX_A1, app_engine) as session:
        expect_error(session, statement, RLS_OR_PRIVILEGE)


def test_app_role_cannot_turn_row_security_off(app_engine: Engine) -> None:
    # Non-superusers cannot bypass RLS with row_security = off: queries error out instead.
    with tenant_tx(CTX_A1, app_engine) as session:
        session.execute(text("SET LOCAL row_security = off"))
        expect_error(session, "SELECT count(*) FROM institutions", RLS_OR_PRIVILEGE)
