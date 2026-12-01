"""Fixtures: throwaway database, real migrations, seeded tenants, non-superuser engines."""

from collections.abc import Iterator
from typing import Any

import psycopg
import pytest
from sqlalchemy import Engine, create_engine

from scripts.seed_test_tenants import seed
from tests.db.helpers import (
    DbInfo,
    create_database,
    drop_database,
    required_env,
    run_alembic,
)


@pytest.fixture(scope="session")
def admin_url() -> str:
    url = required_env("AGNOHIRE_TEST_ADMIN_DATABASE_URL")
    if url is None:
        pytest.skip("AGNOHIRE_TEST_ADMIN_DATABASE_URL not set (DB suite needs PostgreSQL)")
    for key in ("MIGRATOR", "APP", "PLATFORM", "AUTH"):
        if required_env(f"AGNOHIRE_DB_{key}_PASSWORD") is None:
            pytest.skip(f"AGNOHIRE_DB_{key}_PASSWORD not set")
    return url


@pytest.fixture(scope="session")
def db(admin_url: str) -> Iterator[DbInfo]:
    """Empty database -> all migrations as the migrator -> seeded tenants A1, A2, B1."""
    info = create_database(admin_url)
    try:
        run_alembic(info, "upgrade", "head")
        with psycopg.connect(info.admin_conninfo) as conn:  # superuser: seeding bypasses RLS
            seed(conn)
        yield info
    finally:
        drop_database(admin_url, info)


@pytest.fixture(scope="session")
def app_engine(db: DbInfo) -> Iterator[Engine]:
    engine = create_engine(db.app_url, pool_pre_ping=True)
    yield engine
    engine.dispose()


@pytest.fixture(scope="session")
def platform_engine(db: DbInfo) -> Iterator[Engine]:
    engine = create_engine(db.platform_url, pool_pre_ping=True)
    yield engine
    engine.dispose()


@pytest.fixture(scope="session")
def auth_engine(db: DbInfo) -> Iterator[Engine]:
    engine = create_engine(db.auth_url, pool_pre_ping=True)
    yield engine
    engine.dispose()


@pytest.fixture
def single_connection_app_engine(db: DbInfo) -> Iterator[Engine]:
    """One pooled connection only, so consecutive transactions provably reuse it."""
    engine = create_engine(db.app_url, pool_size=1, max_overflow=0)
    yield engine
    engine.dispose()


@pytest.fixture
def db_migrator(db: DbInfo) -> Iterator["psycopg.Connection[Any]"]:
    """Connection as the table owner (agnohire_migrator). Always rolled back."""
    conn = psycopg.connect(db.migrator_conninfo())
    try:
        yield conn
    finally:
        conn.rollback()
        conn.close()


@pytest.fixture
def admin(db: DbInfo) -> Iterator["psycopg.Connection[Any]"]:
    """Superuser connection (bypasses RLS, not constraints/triggers). Always rolled back."""
    conn = psycopg.connect(db.admin_conninfo)
    try:
        yield conn
    finally:
        conn.rollback()
        conn.close()
