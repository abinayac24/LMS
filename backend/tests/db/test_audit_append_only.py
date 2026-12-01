"""audit_events is append-only for every role, enforced by the database."""

from typing import Any

import psycopg
import pytest
from sqlalchemy import Engine, text

from app.tenancy.context import TenantContext
from scripts import seed_test_tenants as s
from tests.db.helpers import (
    RESTRICT_VIOLATION,
    RLS_OR_PRIVILEGE,
    expect_error,
    expect_pg_error,
    platform_tx,
    rows,
    scalar,
    tenant_tx,
)

CTX_A1 = TenantContext(s.ORG_A, s.WS_A1)
MUTATIONS = [
    "UPDATE audit_events SET reason = 'tampered'",
    "DELETE FROM audit_events",
    "TRUNCATE audit_events",
]


@pytest.mark.parametrize("statement", MUTATIONS)
def test_app_role_cannot_modify_audit_events(app_engine: Engine, statement: str) -> None:
    with tenant_tx(CTX_A1, app_engine) as session:
        expect_error(session, statement, RLS_OR_PRIVILEGE)


@pytest.mark.parametrize("statement", MUTATIONS)
def test_platform_role_cannot_modify_audit_events(platform_engine: Engine, statement: str) -> None:
    with platform_tx(platform_engine) as session:
        expect_error(session, statement, RLS_OR_PRIVILEGE)


@pytest.mark.parametrize("statement", MUTATIONS)
def test_even_a_superuser_is_stopped_by_the_trigger(
    admin: "psycopg.Connection[Any]", statement: str
) -> None:
    expect_pg_error(admin, statement, (), RESTRICT_VIOLATION)


def test_trigger_still_fires_when_replication_role_disables_normal_triggers(
    admin: "psycopg.Connection[Any]",
) -> None:
    admin.execute("SET LOCAL session_replication_role = replica")
    expect_pg_error(admin, "UPDATE audit_events SET reason = 'tampered'", (), RESTRICT_VIOLATION)


def test_table_owner_cannot_truncate(db_migrator: "psycopg.Connection[Any]") -> None:
    expect_pg_error(db_migrator, "TRUNCATE audit_events", (), RESTRICT_VIOLATION)


def test_app_can_append_only_inside_its_own_context(app_engine: Engine) -> None:
    insert = (
        "INSERT INTO audit_events (organization_id, workspace_id, action, resource_type)"
        " VALUES (:org, :ws, 'test.event', 'test')"
    )
    with tenant_tx(CTX_A1, app_engine) as session:
        before = scalar(session, "SELECT count(*) FROM audit_events")
        session.execute(text(insert), {"org": s.ORG_A, "ws": s.WS_A1})
        assert scalar(session, "SELECT count(*) FROM audit_events") == before + 1
        expect_error(session, insert, RLS_OR_PRIVILEGE, org=s.ORG_A, ws=s.WS_A2)
        expect_error(session, insert, RLS_OR_PRIVILEGE, org=s.ORG_B, ws=s.WS_B1)
    with tenant_tx(TenantContext(organization_id=s.ORG_A), app_engine) as session:
        # Organization-level events have no workspace; an org context cannot write workspace events.
        expect_error(session, insert, RLS_OR_PRIVILEGE, org=s.ORG_A, ws=s.WS_A1)


def test_platform_can_append_and_read_all_audit_events(platform_engine: Engine) -> None:
    with platform_tx(platform_engine) as session:
        session.execute(
            text(
                "INSERT INTO audit_events (action, resource_type) VALUES ('platform.test', 'platform')"
            )
        )
        events = rows(session, "SELECT DISTINCT workspace_id FROM audit_events")
        assert len(events) >= 4  # three workspaces, organization-level/platform events (NULL)
