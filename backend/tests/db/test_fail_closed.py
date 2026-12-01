"""A missing/empty/malformed tenant context returns no rows or errors, never all rows."""

from typing import Any

import psycopg
import pytest
from sqlalchemy import Engine, text
from sqlalchemy.exc import DBAPIError

from app.tenancy.context import TenantContext
from app.tenancy.session import tenant_session
from scripts import seed_test_tenants as s
from tests.db.helpers import APP_RLS_TABLES, INVALID_TEXT, scalar, sqlstate_of, tenant_tx


@pytest.mark.parametrize("table", APP_RLS_TABLES)
def test_no_context_means_no_rows(app_engine: Engine, table: str) -> None:
    # Raw connection on purpose: this is "a code path that forgot to set the context".
    with app_engine.connect() as connection:
        assert connection.execute(text(f"SELECT count(*) FROM {table}")).scalar_one() == 0


@pytest.mark.parametrize("table", APP_RLS_TABLES)
def test_empty_context_means_no_rows(app_engine: Engine, table: str) -> None:
    with app_engine.connect() as connection, connection.begin():
        connection.execute(
            text(
                "SELECT set_config('app.organization_id', '', true),"
                " set_config('app.workspace_id', '', true), set_config('app.user_id', '', true)"
            )
        )
        assert connection.execute(text(f"SELECT count(*) FROM {table}")).scalar_one() == 0


def test_malformed_context_errors_instead_of_matching(app_engine: Engine) -> None:
    with app_engine.connect() as connection, connection.begin():
        connection.execute(text("SELECT set_config('app.workspace_id', 'not-a-uuid', true)"))
        with pytest.raises(DBAPIError) as info:
            connection.execute(text("SELECT count(*) FROM institutions"))
    assert sqlstate_of(info.value) == INVALID_TEXT


def test_tenant_session_applies_all_three_settings_in_the_transaction(app_engine: Engine) -> None:
    ctx = TenantContext(s.ORG_A, s.WS_A1, s.USER_A1)
    with tenant_tx(ctx, app_engine) as session:
        assert scalar(session, "SELECT current_setting('app.organization_id')") == str(s.ORG_A)
        assert scalar(session, "SELECT current_setting('app.workspace_id')") == str(s.WS_A1)
        assert scalar(session, "SELECT current_setting('app.user_id')") == str(s.USER_A1)
    with tenant_tx(TenantContext(organization_id=s.ORG_A), app_engine) as session:
        assert scalar(session, "SELECT current_setting('app.workspace_id')") == ""
        assert scalar(session, "SELECT current_setting('app.user_id')") == ""


def test_context_does_not_leak_through_the_connection_pool(
    single_connection_app_engine: Engine,
) -> None:
    engine = single_connection_app_engine
    with tenant_session(TenantContext(s.ORG_A, s.WS_A1), engine) as session:
        assert scalar(session, "SELECT count(*) FROM institutions") == 1
        first_pid = scalar(session, "SELECT pg_backend_pid()")
    # Same (only) pooled connection, next transaction, no context applied.
    with engine.connect() as connection:
        assert connection.execute(text("SELECT pg_backend_pid()")).scalar_one() == first_pid
        assert connection.execute(
            text("SELECT current_setting('app.workspace_id', true)")
        ).scalar_one() in (
            None,
            "",
        )
        assert connection.execute(text("SELECT count(*) FROM institutions")).scalar_one() == 0


def test_tenant_session_rolls_back_on_error_and_commits_nothing(
    app_engine: Engine, admin: "psycopg.Connection[Any]"
) -> None:
    class Boom(Exception):  # noqa: N818
        pass

    with (
        pytest.raises(Boom),
        tenant_session(TenantContext(s.ORG_A, s.WS_A1), app_engine) as session,
    ):
        session.execute(
            text(
                "INSERT INTO institutions (organization_id, workspace_id, name, code, institution_type)"
                " VALUES (:org, :ws, 'Temp', 'TEMP', 'COLLEGE')"
            ),
            {"org": s.ORG_A, "ws": s.WS_A1},
        )
        raise Boom
    row = admin.execute("SELECT count(*) FROM institutions WHERE code = 'TEMP'").fetchone()
    assert row is not None and row[0] == 0
