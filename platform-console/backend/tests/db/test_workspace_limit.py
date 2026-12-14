"""organizations.max_workspaces is enforced atomically by a database trigger."""

from typing import Any

from sqlalchemy import Engine, text
from sqlalchemy.orm import Session

from tests.db.helpers import CHECK_VIOLATION, expect_error, platform_tx, scalar

INSERT_WS = "INSERT INTO workspaces (organization_id, name, code) VALUES (:org, 'W', :code)"


def new_org(session: Session, limit: int) -> Any:
    return scalar(
        session,
        "INSERT INTO organizations (name, code, type, max_workspaces, billing_currency)"
        " VALUES ('Limit Org', 'LIMIT-ORG', 'X', :limit, 'USD') RETURNING id",
        limit=limit,
    )


def test_limit_is_enforced_and_soft_deleted_workspaces_free_a_slot(platform_engine: Engine) -> None:
    with platform_tx(platform_engine) as session:
        org = new_org(session, 2)
        session.execute(text(INSERT_WS), {"org": org, "code": "W1"})
        session.execute(text(INSERT_WS), {"org": org, "code": "W2"})
        expect_error(session, INSERT_WS, CHECK_VIOLATION, org=org, code="W3")
        session.execute(
            text(
                "UPDATE workspaces SET deleted_at = now()"
                " WHERE organization_id = :org AND code = 'W1'"
            ),
            {"org": org},
        )
        session.execute(text(INSERT_WS), {"org": org, "code": "W3"})
        expect_error(session, INSERT_WS, CHECK_VIOLATION, org=org, code="W4")


def test_limit_zero_blocks_every_workspace(platform_engine: Engine) -> None:
    with platform_tx(platform_engine) as session:
        org = new_org(session, 0)
        expect_error(session, INSERT_WS, CHECK_VIOLATION, org=org, code="W1")


def test_no_workspace_in_a_deleted_organization(platform_engine: Engine) -> None:
    with platform_tx(platform_engine) as session:
        org = new_org(session, 5)
        session.execute(
            text("UPDATE organizations SET deleted_at = now() WHERE id = :org"), {"org": org}
        )
        expect_error(session, INSERT_WS, CHECK_VIOLATION, org=org, code="W1")
