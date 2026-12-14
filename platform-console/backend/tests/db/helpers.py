"""Shared helpers for the permanent tenant-isolation suite."""

import importlib.util
import os
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, cast

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo
from sqlalchemy import URL, CursorResult, Engine, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.platform import platform_session
from app.tenancy.context import TenantContext
from app.tenancy.session import tenant_session

BACKEND_DIR = Path(__file__).resolve().parents[2]

# Postgres SQLSTATEs asserted by the suite.
RLS_OR_PRIVILEGE = "42501"  # row-level security violation / permission denied
FK_VIOLATION = "23503"
UNIQUE_VIOLATION = "23505"
CHECK_VIOLATION = "23514"
RESTRICT_VIOLATION = "23001"  # our immutability / append-only triggers
INVALID_TEXT = "22P02"  # malformed uuid in a context setting

RLS_TABLES = (
    "users",
    "organizations",
    "workspaces",
    "institutions",
    "organization_memberships",
    "workspace_memberships",
    "roles",
    "role_permissions",
    "audit_events",
    # Phase 2
    "user_credentials",
    "auth_sessions",
    "refresh_tokens",
    "role_assignments",
    "role_templates",
    "role_template_permissions",
    "invitations",
    # Phase 3: Notification Management (ADR-0041)
    "email_settings",
    # Phase 4: Customer Management
    "customer_profiles",
)

# Tables only the auth role may touch (ADR-0023): the app and platform roles hold no privilege on
# them at all, so a "SELECT count(*)" as those roles is a permission error, not an empty result.
AUTH_ONLY_TABLES = ("user_credentials", "refresh_tokens")
# Tables only the platform role may touch (ADR-0041): the app and auth roles hold no privilege.
PLATFORM_ONLY_TABLES = ("email_settings", "customer_profiles")
# Tables the app role can query (and that RLS must therefore hide when no context is set).
APP_RLS_TABLES = tuple(
    t for t in RLS_TABLES if t not in AUTH_ONLY_TABLES and t not in PLATFORM_ONLY_TABLES
)

# The transaction-local keys the auth role's policies are bound to (migration 0007).
AUTH_KEYS = (
    "auth_email",
    "auth_user_id",
    "auth_invitation_id",
    "auth_invitation_token_hash",
    "auth_refresh_hash",
)


@dataclass(frozen=True)
class DbInfo:
    name: str
    admin_conninfo: str
    migrator_url: URL
    app_url: URL
    platform_url: URL
    auth_url: URL

    def migrator_conninfo(self) -> str:
        return _libpq(self.migrator_url)


def _libpq(url: URL) -> str:
    return make_conninfo(
        host=url.host or "",
        port=url.port or 5432,
        user=url.username or "",
        password=url.password or "",
        dbname=url.database or "",
    )


def required_env(name: str) -> str | None:
    value = os.environ.get(name)
    if value:
        return value
    if os.environ.get("AGNOHIRE_REQUIRE_DB_TESTS") == "1":
        pytest.fail(f"{name} is required (AGNOHIRE_REQUIRE_DB_TESTS=1)", pytrace=False)
    return None


def role_url(admin_url: str, role: str, password: str, dbname: str) -> URL:
    base = conninfo_to_dict(admin_url)
    port = base.get("port")
    return URL.create(
        "postgresql+psycopg",
        username=role,
        password=password,
        host=str(base.get("host", "localhost")),
        port=int(port) if port else None,
        database=dbname,
    )


def create_database(admin_url: str) -> DbInfo:
    """Create an empty throwaway database owned by the migrator (roles already bootstrapped)."""
    name = f"agnohire_test_{uuid.uuid4().hex[:10]}"
    with psycopg.connect(admin_url, autocommit=True) as conn:
        ident = sql.Identifier(name)
        conn.execute(sql.SQL("CREATE DATABASE {} OWNER agnohire_migrator").format(ident))
        conn.execute(sql.SQL("REVOKE ALL ON DATABASE {} FROM PUBLIC").format(ident))
        conn.execute(
            sql.SQL(
                "GRANT CONNECT ON DATABASE {} TO agnohire_migrator, agnohire_app,"
                " agnohire_platform, agnohire_auth"
            ).format(ident)
        )
    admin_conninfo = make_conninfo(admin_url, dbname=name)
    with psycopg.connect(admin_conninfo, autocommit=True) as conn:
        # Mirrors infra/db/bootstrap_roles.sh (schema-level grants).
        conn.execute("REVOKE CREATE ON SCHEMA public FROM PUBLIC")
        conn.execute("GRANT USAGE, CREATE ON SCHEMA public TO agnohire_migrator")
        conn.execute(
            "GRANT USAGE ON SCHEMA public TO agnohire_app, agnohire_platform, agnohire_auth"
        )
    passwords = {
        role: os.environ[f"AGNOHIRE_DB_{key}_PASSWORD"]
        for role, key in (
            ("agnohire_migrator", "MIGRATOR"),
            ("agnohire_app", "APP"),
            ("agnohire_platform", "PLATFORM"),
            ("agnohire_auth", "AUTH"),
        )
    }
    return DbInfo(
        name=name,
        admin_conninfo=admin_conninfo,
        migrator_url=role_url(admin_url, "agnohire_migrator", passwords["agnohire_migrator"], name),
        app_url=role_url(admin_url, "agnohire_app", passwords["agnohire_app"], name),
        platform_url=role_url(admin_url, "agnohire_platform", passwords["agnohire_platform"], name),
        auth_url=role_url(admin_url, "agnohire_auth", passwords["agnohire_auth"], name),
    )


def drop_database(admin_url: str, info: DbInfo) -> None:
    with psycopg.connect(admin_url, autocommit=True) as conn:
        conn.execute(
            sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(info.name))
        )


def run_alembic(info: DbInfo, direction: str, revision: str) -> None:
    """Run Alembic as the migrator role against `info` (the way a deploy pipeline would)."""
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "app" / "database" / "migrations"))
    previous = os.environ.get("AGNOHIRE_MIGRATION_DATABASE_URL")
    os.environ["AGNOHIRE_MIGRATION_DATABASE_URL"] = info.migrator_url.render_as_string(
        hide_password=False
    )
    get_settings.cache_clear()
    try:
        if direction == "upgrade":
            command.upgrade(config, revision)
        else:
            command.downgrade(config, revision)
    finally:
        if previous is None:
            os.environ.pop("AGNOHIRE_MIGRATION_DATABASE_URL", None)
        else:
            os.environ["AGNOHIRE_MIGRATION_DATABASE_URL"] = previous
        get_settings.cache_clear()


def sqlstate_of(error: BaseException) -> str | None:
    original = getattr(error, "orig", error)
    state = getattr(original, "sqlstate", None)
    return state if isinstance(state, str) else None


class _ForceRollback(Exception):  # noqa: N818 - control-flow signal, not an error
    pass


@contextmanager
def tenant_tx(context: TenantContext, engine: Engine) -> Iterator[Session]:
    """A real tenant_session whose transaction is always rolled back (tests never persist)."""
    try:
        with tenant_session(context, engine) as session:
            yield session
            raise _ForceRollback
    except _ForceRollback:
        pass


@contextmanager
def platform_tx(engine: Engine) -> Iterator[Session]:
    """A real platform_session whose transaction is always rolled back."""
    try:
        with platform_session(engine) as session:
            yield session
            raise _ForceRollback
    except _ForceRollback:
        pass


@contextmanager
def auth_tx(engine: Engine, **keys: object) -> Iterator[Session]:
    """A transaction on the auth role with the given transaction-local keys, always rolled back.

    Keys not given are written as empty strings, exactly like tenant_session does, so a test only
    ever sees what the keys it names allow (the Step 2 auth service will do the same).
    """
    unknown = set(keys) - set(AUTH_KEYS)
    assert not unknown, f"unknown auth keys {unknown}"
    try:
        with Session(engine, expire_on_commit=False) as session, session.begin():
            for key in AUTH_KEYS:
                session.execute(
                    text("SELECT set_config(:name, :value, true)"),
                    {"name": f"app.{key}", "value": str(keys.get(key) or "")},
                )
            yield session
            raise _ForceRollback
    except _ForceRollback:
        pass


def scalar(session: Session, statement: str, **params: Any) -> Any:
    return session.execute(text(statement), params).scalar_one()


def rows(session: Session, statement: str, **params: Any) -> list[tuple[Any, ...]]:
    return [tuple(row) for row in session.execute(text(statement), params).all()]


def rowcount(session: Session, statement: str, **params: Any) -> int:
    """Run an INSERT/UPDATE/DELETE and return how many rows it affected."""
    result = cast("CursorResult[Any]", session.execute(text(statement), params))
    return result.rowcount


def load_migration(filename: str, *required: str) -> ModuleType:
    """Import one migration file as data (the migration stays the single source of its seed).

    Fails loudly if the file is missing or lacks any `required` attribute, so a renamed file or
    list can never turn a comparison into an empty, silently passing one.
    """
    path = BACKEND_DIR / "app" / "database" / "migrations" / "versions" / filename
    if not path.is_file():
        raise AssertionError(f"migration file not found: {filename}")
    spec = importlib.util.spec_from_file_location(f"migration_{path.stem}", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for name in required:
        value = getattr(module, name, None)
        if not value:
            raise AssertionError(f"{filename} has no non-empty {name}")
    return module


def load_rbac_seed() -> ModuleType:
    """The data declared by migration 0009 (catalog, platform roles, templates)."""
    return load_migration(
        "0009_rbac_assignments_catalog.py", "CATALOG", "PLATFORM_ROLES", "ROLE_TEMPLATES"
    )


def expect_error_text(
    session: Session, statement: str, sqlstate: str, contains: str, **params: Any
) -> None:
    """Like expect_error for ONE sqlstate, and the message must contain `contains`.

    SQLSTATE 42501 covers both "permission denied" (a privilege) and "violates row-level security
    policy" (an RLS policy); checking the text proves WHICH defense stopped the statement.
    """
    with pytest.raises(DBAPIError) as info, session.begin_nested():
        session.execute(text(statement), params)
    assert sqlstate_of(info.value) == sqlstate, f"got {sqlstate_of(info.value)}: {info.value}"
    assert contains in str(info.value.orig), f"expected {contains!r} in: {info.value.orig}"


def expect_error(session: Session, statement: str, *sqlstates: str, **params: Any) -> None:
    """Run `statement`; assert it fails with one of `sqlstates`. Uses a savepoint, so the
    surrounding transaction stays usable."""
    with pytest.raises(DBAPIError) as info, session.begin_nested():
        session.execute(text(statement), params)
    assert sqlstate_of(info.value) in sqlstates, f"got {sqlstate_of(info.value)}: {info.value}"


def run(
    conn: "psycopg.Connection[Any]", statement: str, params: tuple[Any, ...] = ()
) -> "psycopg.Cursor[Any]":
    """conn.execute() for statements built from test constants (psycopg wants LiteralString)."""
    return conn.execute(statement, params)


def expect_pg_error(
    conn: "psycopg.Connection[Any]", statement: str, params: tuple[Any, ...], *sqlstates: str
) -> None:
    with pytest.raises(psycopg.Error) as info, conn.transaction():
        run(conn, statement, params)
    assert info.value.sqlstate in sqlstates, f"got {info.value.sqlstate}: {info.value}"
