"""Negative controls: the policies, not the data, are what hide rows from the app role."""

from collections.abc import Iterator
from typing import Any

import psycopg
import pytest
from sqlalchemy import Engine, text

from app.tenancy.context import TenantContext
from scripts import seed_test_tenants as s
from tests.db.helpers import APP_RLS_TABLES, DbInfo, run, scalar, tenant_tx


@pytest.mark.parametrize("table", APP_RLS_TABLES)
def test_privileged_role_sees_rows_but_app_role_does_not(
    admin: "psycopg.Connection[Any]", app_engine: Engine, table: str
) -> None:
    privileged = run(admin, f"SELECT count(*) FROM {table}").fetchone()
    assert privileged is not None and privileged[0] > 0, "seed data must exist"
    with app_engine.connect() as connection:
        assert connection.execute(text(f"SELECT count(*) FROM {table}")).scalar_one() == 0


@pytest.mark.parametrize(
    ("table", "expected_total", "expected_for_a1"),
    [("institutions", 3, 1), ("workspace_memberships", 5, 2), ("audit_events", 5, 1)],
)
def test_same_query_returns_fewer_rows_inside_a_workspace_context(
    admin: "psycopg.Connection[Any]",
    app_engine: Engine,
    table: str,
    expected_total: int,
    expected_for_a1: int,
) -> None:
    privileged = run(admin, f"SELECT count(*) FROM {table}").fetchone()
    assert privileged is not None and privileged[0] == expected_total
    with tenant_tx(TenantContext(s.ORG_A, s.WS_A1), app_engine) as session:
        assert scalar(session, f"SELECT count(*) FROM {table}") == expected_for_a1


@pytest.fixture
def probe_table(db: DbInfo) -> Iterator[str]:
    """A stand-in for a future tenant-data table: both roles hold SELECT, but only the app role
    has a policy. Proves the platform role is held back by RLS, not just by missing grants."""
    with psycopg.connect(db.admin_conninfo, autocommit=True) as conn:
        conn.execute(
            "CREATE TABLE probe_tenant_data (id serial PRIMARY KEY,"
            " organization_id uuid NOT NULL, workspace_id uuid NOT NULL)"
        )
        conn.execute("ALTER TABLE probe_tenant_data ENABLE ROW LEVEL SECURITY")
        conn.execute("ALTER TABLE probe_tenant_data FORCE ROW LEVEL SECURITY")
        conn.execute("GRANT SELECT ON probe_tenant_data TO agnohire_app, agnohire_platform")
        conn.execute(
            "CREATE POLICY probe_app ON probe_tenant_data FOR SELECT TO agnohire_app"
            " USING (workspace_id = app_workspace_id() AND organization_id = app_organization_id())"
        )
        conn.execute(
            "INSERT INTO probe_tenant_data (organization_id, workspace_id) VALUES (%s, %s)",
            (s.ORG_A, s.WS_A1),
        )
    try:
        yield "probe_tenant_data"
    finally:
        with psycopg.connect(db.admin_conninfo, autocommit=True) as conn:
            conn.execute("DROP TABLE IF EXISTS probe_tenant_data")


def test_platform_role_cannot_read_tenant_data_without_an_explicit_policy(
    probe_table: str, app_engine: Engine, platform_engine: Engine
) -> None:
    with tenant_tx(TenantContext(s.ORG_A, s.WS_A1), app_engine) as session:
        assert scalar(session, f"SELECT count(*) FROM {probe_table}") == 1
    with tenant_tx(TenantContext(s.ORG_A, s.WS_A2), app_engine) as session:
        assert scalar(session, f"SELECT count(*) FROM {probe_table}") == 0
    with platform_engine.connect() as connection:
        assert connection.execute(text(f"SELECT count(*) FROM {probe_table}")).scalar_one() == 0
