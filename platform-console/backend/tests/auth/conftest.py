"""Fixtures for the HTTP-level auth tests.

They get their OWN migrated and seeded database (not the shared Phase 1 one) because they commit
real sessions, credentials and extra users, and Phase 1 tests assert exact row counts. The app
runs against that database through the real restricted roles (app, auth, platform), exactly as in
production; only the superuser connection used to inspect and reset state bypasses RLS.
"""

from collections.abc import Iterator
from typing import Any

import psycopg
import pytest
from fastapi.testclient import TestClient

from app.auth.passwords import hash_password
from app.core.config import get_settings
from app.core.redis_client import get_blocking_redis, get_redis
from app.database.auth import get_auth_engine
from app.database.platform import get_platform_engine
from app.database.session import get_engine
from app.main import create_app
from scripts.seed_test_tenants import seed
from tests.auth.helpers import (
    EMAIL_PLATFORM,
    EMAIL_SUSPENDED,
    PASSWORD,
    USER_PLATFORM,
    USER_SUSPENDED,
)
from tests.db.helpers import (
    DbInfo,
    create_database,
    drop_database,
    required_env,
    run_alembic,
)


@pytest.fixture(scope="session")
def test_redis_url() -> str:
    """A Redis database the tests may flush (never the dev one)."""
    url = required_env("AGNOHIRE_TEST_REDIS_URL")
    if url is None:
        pytest.skip("AGNOHIRE_TEST_REDIS_URL not set (auth suite needs Redis)")
    assert not url.rstrip("/").endswith("/0"), "refusing to flush Redis database 0"
    return url


@pytest.fixture(scope="session")
def password_hash() -> str:
    return hash_password(PASSWORD)


@pytest.fixture(scope="session")
def auth_admin_url() -> str:
    """Superuser URL for creating the throwaway database (same rules as the DB suite)."""
    url = required_env("AGNOHIRE_TEST_ADMIN_DATABASE_URL")
    if url is None:
        pytest.skip("AGNOHIRE_TEST_ADMIN_DATABASE_URL not set (auth suite needs PostgreSQL)")
    for key in ("MIGRATOR", "APP", "PLATFORM", "AUTH"):
        if required_env(f"AGNOHIRE_DB_{key}_PASSWORD") is None:
            pytest.skip(f"AGNOHIRE_DB_{key}_PASSWORD not set")
    return url


@pytest.fixture(scope="session")
def auth_db(auth_admin_url: str, password_hash: str) -> Iterator[DbInfo]:
    info = create_database(auth_admin_url)
    try:
        run_alembic(info, "upgrade", "head")
        with psycopg.connect(info.admin_conninfo) as conn:
            seed(conn)
            conn.execute(
                "INSERT INTO users (id, email, full_name, status, account_type) VALUES"
                " (%s, %s, 'Platform Person', 'ACTIVE', 'PLATFORM'),"
                " (%s, %s, 'Suspended Person', 'SUSPENDED', 'TENANT')",
                (USER_PLATFORM, EMAIL_PLATFORM, USER_SUSPENDED, EMAIL_SUSPENDED),
            )
            conn.execute(
                "INSERT INTO user_credentials (user_id, password_hash) VALUES (%s, 'x'), (%s, 'x')",
                (USER_PLATFORM, USER_SUSPENDED),
            )
            conn.execute("UPDATE user_credentials SET password_hash = %s", (password_hash,))
            # The seeded platform user is a Super Admin (an ACTIVE platform-scope assignment);
            # tests that need an account WITHOUT one create their own (tests/auth/test_platform_actor.py).
            conn.execute(
                "INSERT INTO role_assignments (user_id, user_account_type, role_id, scope)"
                " SELECT %s, 'PLATFORM', id, 'platform' FROM roles"
                " WHERE scope = 'platform' AND code = 'platform_owner'",
                (USER_PLATFORM,),
            )
        yield info
    finally:
        drop_database(auth_admin_url, info)


@pytest.fixture(autouse=True)
def reset_auth_state(auth_db: DbInfo, password_hash: str) -> None:
    """Every test starts with no sessions, clean credentials and the original user statuses."""
    with psycopg.connect(auth_db.admin_conninfo, autocommit=True) as conn:
        conn.execute("DELETE FROM refresh_tokens")
        conn.execute("DELETE FROM auth_sessions")
        conn.execute(
            "UPDATE user_credentials SET password_hash = %s, failed_attempts = 0,"
            " locked_until = NULL, last_failed_at = NULL",
            (password_hash,),
        )
        conn.execute("UPDATE users SET status = 'ACTIVE' WHERE id <> %s", (USER_SUSPENDED,))
        # A test that soft-deletes a seeded platform role restores it itself; this is the safety
        # net so a crash can never leave the seeded roles broken for the next test.
        conn.execute("UPDATE roles SET deleted_at = NULL WHERE scope = 'platform'")


@pytest.fixture
def api(
    auth_db: DbInfo, test_redis_url: str, monkeypatch: pytest.MonkeyPatch
) -> Iterator[TestClient]:
    """The real app over https (so Secure cookies are honoured), wired to the test database."""
    for name, url in (
        ("AGNOHIRE_DATABASE_URL", auth_db.app_url),
        ("AGNOHIRE_AUTH_DATABASE_URL", auth_db.auth_url),
        ("AGNOHIRE_PLATFORM_DATABASE_URL", auth_db.platform_url),
    ):
        monkeypatch.setenv(name, url.render_as_string(hide_password=False))
    monkeypatch.setenv("AGNOHIRE_REDIS_URL", test_redis_url)
    get_settings.cache_clear()
    get_redis.cache_clear()
    get_blocking_redis.cache_clear()
    get_redis().flushdb()  # rate-limit, idempotency and audit-flood keys start empty
    for factory in (get_engine, get_auth_engine, get_platform_engine):
        factory.cache_clear()
    application = create_app()
    # The console does not mount the workspace routes (customer people use the LMS), but their code
    # and its tenant-isolation rules still exist, so the tenancy and invitation suites mount them
    # here to keep testing them.
    from app.api.v1 import workspace_invitations, workspaces
    from app.api.v1.router import API_V1_PREFIX

    for module in (workspaces, workspace_invitations):
        application.include_router(module.router, prefix=API_V1_PREFIX)
    with TestClient(
        application, base_url="https://testserver", raise_server_exceptions=False
    ) as client:
        yield client
    for factory in (get_engine, get_auth_engine, get_platform_engine):
        factory().dispose()
        factory.cache_clear()
    get_redis().close()
    get_redis.cache_clear()
    get_blocking_redis.cache_clear()
    get_settings.cache_clear()


@pytest.fixture
def db_admin(auth_db: DbInfo) -> Iterator["psycopg.Connection[Any]"]:
    """Superuser connection to the auth test database, for inspecting and arranging state."""
    conn = psycopg.connect(auth_db.admin_conninfo, autocommit=True)
    try:
        yield conn
    finally:
        conn.close()
