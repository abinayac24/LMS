"""The RLS coverage check against the real schema, including a failing probe."""

from collections.abc import Iterator

import psycopg
import pytest

from scripts.check_rls_coverage import (
    fetch_roles,
    fetch_tables,
    find_role_violations,
    find_violations,
)
from tests.db.helpers import RLS_TABLES, DbInfo


def test_real_tables_pass(db: DbInfo) -> None:
    tables = fetch_tables(db.admin_conninfo)
    assert {t.table for t in tables} >= set(RLS_TABLES)
    assert find_violations(tables) == []


def test_application_and_platform_roles_pass(db: DbInfo) -> None:
    assert find_role_violations(fetch_roles(db.admin_conninfo)) == []


@pytest.fixture
def bare_tenant_table(db: DbInfo) -> Iterator[None]:
    with psycopg.connect(db.admin_conninfo, autocommit=True) as conn:
        conn.execute("CREATE TABLE rls_check_probe (id int, workspace_id uuid)")
    try:
        yield
    finally:
        with psycopg.connect(db.admin_conninfo, autocommit=True) as conn:
            conn.execute("DROP TABLE IF EXISTS rls_check_probe")


def test_check_fails_for_a_new_table_without_rls(db: DbInfo, bare_tenant_table: None) -> None:
    problems = find_violations(fetch_tables(db.admin_conninfo))
    assert [p for p in problems if "rls_check_probe" in p]
    assert len([p for p in problems if "rls_check_probe" in p]) == 3


def test_check_fails_for_a_new_table_even_without_tenant_columns(db: DbInfo) -> None:
    # New tables are covered by default (fail closed); only the exempt list is skipped.
    with psycopg.connect(db.admin_conninfo, autocommit=True) as conn:
        conn.execute("CREATE TABLE rls_check_plain (id int)")
    try:
        problems = find_violations(fetch_tables(db.admin_conninfo))
        assert [p for p in problems if "rls_check_plain" in p]
    finally:
        with psycopg.connect(db.admin_conninfo, autocommit=True) as conn:
            conn.execute("DROP TABLE IF EXISTS rls_check_plain")
