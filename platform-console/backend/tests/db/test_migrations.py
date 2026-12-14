"""Migrations apply cleanly from an empty database, downgrade, and re-apply."""

from collections.abc import Iterator

import psycopg
import pytest

from scripts.check_rls_coverage import (
    fetch_roles,
    fetch_tables,
    find_role_violations,
    find_violations,
)
from tests.db.helpers import RLS_TABLES, DbInfo, create_database, drop_database, run_alembic


@pytest.fixture
def empty_db(admin_url: str) -> Iterator[DbInfo]:
    info = create_database(admin_url)
    try:
        yield info
    finally:
        drop_database(admin_url, info)


def table_names(info: DbInfo) -> set[str]:
    with psycopg.connect(info.admin_conninfo) as conn:
        return {
            r[0]
            for r in conn.execute(
                "SELECT tablename FROM pg_tables WHERE schemaname = 'public'"
            ).fetchall()
        }


def function_count(info: DbInfo) -> int:
    with psycopg.connect(info.admin_conninfo) as conn:
        row = conn.execute(
            "SELECT count(*) FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace"
            " WHERE n.nspname = 'public'"
        ).fetchone()
    assert row is not None
    return int(row[0])


def test_upgrade_downgrade_upgrade(empty_db: DbInfo) -> None:
    run_alembic(empty_db, "upgrade", "head")
    expected = set(RLS_TABLES) | {"permissions", "alembic_version"}
    assert table_names(empty_db) == expected

    run_alembic(empty_db, "downgrade", "base")
    assert table_names(empty_db) == {"alembic_version"}
    assert function_count(empty_db) == 0

    run_alembic(empty_db, "upgrade", "head")
    assert table_names(empty_db) == expected


def test_migrated_schema_passes_the_rls_coverage_check(empty_db: DbInfo) -> None:
    run_alembic(empty_db, "upgrade", "head")
    tables = fetch_tables(empty_db.admin_conninfo)
    assert {t.table for t in tables} >= set(RLS_TABLES)
    assert find_violations(tables) == []
    assert find_role_violations(fetch_roles(empty_db.admin_conninfo)) == []


def test_each_migration_step_downgrades_cleanly(empty_db: DbInfo) -> None:
    run_alembic(empty_db, "upgrade", "head")
    steps = (
        "0011",
        "0010",
        "0009",
        "0008",
        "0007",
        "0006",
        "0005",
        "0004",
        "0003",
        "0002",
        "0001",
        "base",
    )
    for revision in steps:
        run_alembic(empty_db, "downgrade", revision)
    assert table_names(empty_db) == {"alembic_version"}


def _platform_admin_state(info: DbInfo) -> tuple[bool, bool, int, bool, int]:
    """What migration 0011 adds: description column, platform session grant, trigger count,
    dashboard.view, and its role links."""
    with psycopg.connect(info.admin_conninfo) as conn:
        row = conn.execute(
            "SELECT"
            " EXISTS (SELECT 1 FROM information_schema.columns"
            "   WHERE table_name = 'roles' AND column_name = 'description'),"
            " has_column_privilege('agnohire_platform', 'auth_sessions', 'revoked_reason',"
            "   'UPDATE'),"
            " (SELECT count(*) FROM pg_trigger WHERE tgname IN"
            "   ('trg_roles_protect_system', 'trg_role_permissions_protect_system'))::int,"
            " EXISTS (SELECT 1 FROM permissions WHERE code = 'dashboard.view'),"
            " (SELECT count(*) FROM role_permissions rp JOIN permissions p"
            "   ON p.id = rp.permission_id WHERE p.code = 'dashboard.view')::int"
        ).fetchone()
    assert row is not None
    return (bool(row[0]), bool(row[1]), int(row[2]), bool(row[3]), int(row[4]))


def test_migration_0011_downgrades_and_reapplies(empty_db: DbInfo) -> None:
    run_alembic(empty_db, "upgrade", "head")
    assert _platform_admin_state(empty_db) == (True, True, 2, True, 3)
    run_alembic(empty_db, "downgrade", "0010")
    assert _platform_admin_state(empty_db) == (False, False, 0, False, 0)
    run_alembic(empty_db, "upgrade", "head")
    assert _platform_admin_state(empty_db) == (True, True, 2, True, 3)


def _email_settings_state(info: DbInfo) -> tuple[bool, int, bool]:
    """What migration 0012 adds: the table, the permissions' role links, and the permission."""
    with psycopg.connect(info.admin_conninfo) as conn:
        row = conn.execute(
            "SELECT to_regclass('public.email_settings') IS NOT NULL,"
            " (SELECT count(*) FROM role_permissions rp JOIN permissions p"
            "   ON p.id = rp.permission_id WHERE p.code LIKE 'notification.%_settings')::int,"
            " EXISTS (SELECT 1 FROM permissions WHERE code = 'notification.update_settings')"
        ).fetchone()
    assert row is not None
    return (bool(row[0]), int(row[1]), bool(row[2]))


def test_migration_0012_downgrades_and_reapplies(empty_db: DbInfo) -> None:
    run_alembic(empty_db, "upgrade", "head")
    assert _email_settings_state(empty_db) == (True, 2, True)  # two permissions, owner only
    run_alembic(empty_db, "downgrade", "0011")
    assert _email_settings_state(empty_db) == (False, 0, False)
    run_alembic(empty_db, "upgrade", "head")
    assert _email_settings_state(empty_db) == (True, 2, True)
