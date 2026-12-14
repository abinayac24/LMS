"""The platform role: provisioning path with explicit, limited reach (ADR-0018)."""

from typing import Any

import psycopg
import pytest
from sqlalchemy import Engine, text
from sqlalchemy.exc import DBAPIError

from app.database.platform import platform_session
from app.tenancy.context import TenantContext
from scripts import seed_test_tenants as s
from tests.db.helpers import RLS_OR_PRIVILEGE, expect_error, platform_tx, rows, scalar, tenant_tx


def test_platform_provisions_workspace_and_institution_in_one_transaction(
    platform_engine: Engine,
) -> None:
    with platform_tx(platform_engine) as session:
        ws = scalar(
            session,
            "INSERT INTO workspaces (organization_id, name, code) VALUES (:o, 'New', 'NEW1')"
            " RETURNING id",
            o=s.ORG_B,
        )
        session.execute(
            text(
                "INSERT INTO institutions (organization_id, workspace_id, name, code,"
                " institution_type, is_primary) VALUES (:o, :w, 'New Inst', 'MAIN', 'COLLEGE', true)"
            ),
            {"o": s.ORG_B, "w": ws},
        )
        assert (
            scalar(session, "SELECT count(*) FROM institutions WHERE workspace_id = :w", w=ws) == 1
        )


def test_failed_provisioning_leaves_nothing_behind(
    platform_engine: Engine, admin: "psycopg.Connection[Any]"
) -> None:
    with pytest.raises(DBAPIError), platform_session(platform_engine) as session:
        ws = scalar(
            session,
            "INSERT INTO workspaces (organization_id, name, code) VALUES (:o, 'Atomic', 'ATOMIC')"
            " RETURNING id",
            o=s.ORG_B,
        )
        # Institution points at the wrong organization: composite FK fails -> everything rolls back.
        session.execute(
            text(
                "INSERT INTO institutions (organization_id, workspace_id, name, code,"
                " institution_type) VALUES (:o, :w, 'Bad', 'BAD', 'COLLEGE')"
            ),
            {"o": s.ORG_A, "w": ws},
        )
    leftover = admin.execute("SELECT count(*) FROM workspaces WHERE code = 'ATOMIC'").fetchone()
    assert leftover is not None and leftover[0] == 0


def test_platform_sees_all_registry_and_membership_metadata(platform_engine: Engine) -> None:
    with platform_tx(platform_engine) as session:
        assert scalar(session, "SELECT count(*) FROM organizations") == 2
        assert scalar(session, "SELECT count(*) FROM workspaces") == 3
        assert scalar(session, "SELECT count(*) FROM institutions") == 3
        assert scalar(session, "SELECT count(*) FROM workspace_memberships") == 5
        assert len(rows(session, "SELECT email FROM users")) == 5


@pytest.mark.parametrize(
    "statement",
    [
        "DELETE FROM institutions",
        "DELETE FROM workspaces",
        "UPDATE users SET email = 'x@example.test'",  # column not granted
        "ALTER TABLE institutions DISABLE ROW LEVEL SECURITY",
        "CREATE TABLE evil (id int)",
        "SET ROLE agnohire_migrator",
    ],
)
def test_platform_role_limits(platform_engine: Engine, statement: str) -> None:
    with platform_tx(platform_engine) as session:
        expect_error(session, statement, RLS_OR_PRIVILEGE)


def test_platform_can_create_users_with_limited_columns(platform_engine: Engine) -> None:
    with platform_tx(platform_engine) as session:
        assert scalar(
            session,
            "INSERT INTO users (email, full_name, status) VALUES ('new@example.test', 'New', 'INVITED')"
            " RETURNING id",
        )


def test_app_role_cannot_create_organizations_or_workspaces(app_engine: Engine) -> None:
    with tenant_tx(TenantContext(s.ORG_A, s.WS_A1), app_engine) as session:
        expect_error(
            session,
            "INSERT INTO workspaces (organization_id, name, code) VALUES (:o, 'X', 'XX')",
            RLS_OR_PRIVILEGE,
            o=s.ORG_A,
        )
        expect_error(
            session,
            "INSERT INTO organizations (name, code, type) VALUES ('X', 'XX', 'X')",
            RLS_OR_PRIVILEGE,
        )
