"""`invitation.accept_failed`: a bad token is audited once per window, without the token."""

from typing import Any

import psycopg
from fastapi.testclient import TestClient

from tests.auth.helpers import error_shape, new_request_id

ACCEPT = "/api/v1/invitations/accept"
TOKEN = "0b1d7a54-2b8c-4a35-9a43-3f2e5c3c8a11.QUJDREVGR0hJSktMTU5PUFFSU1RVVldYWVowMTIzNDU"
BODY = {"token": TOKEN, "full_name": "Ada", "password": "orange giraffe ladder 1979"}
INVALID = (400, "INVALID_INVITATION", "This invitation link is invalid or has expired")


def rows(conn: "psycopg.Connection[Any]", request_id: str) -> list[tuple[Any, ...]]:
    return conn.execute(
        "SELECT action, resource_type, resource_id, actor_user_id, after_values::text"
        " FROM audit_events WHERE request_id = %s",
        (request_id,),
    ).fetchall()


def test_a_failed_accept_is_audited_once_and_never_contains_the_token(
    api: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    first = new_request_id("acc-1")
    api.cookies.clear()
    response = api.post(ACCEPT, json=BODY, headers={"X-Request-ID": first})
    assert error_shape(response) == INVALID
    [row] = rows(db_admin, first)
    assert row[0] == "invitation.accept_failed"
    assert row[1] == "invitation" and row[2] is None and row[3] is None
    assert "invalid_token" in row[4]
    assert TOKEN not in str(row) and "password" not in str(row).lower()

    # More failures from the same address inside the window add nothing.
    for i in range(5):
        again = new_request_id(f"acc-x{i}")
        api.post(ACCEPT, json=BODY, headers={"X-Request-ID": again})
        assert rows(db_admin, again) == []


def test_a_validation_error_is_not_an_accept_failure(
    api: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    rid = new_request_id("acc-422")
    response = api.post(ACCEPT, json={"token": TOKEN}, headers={"X-Request-ID": rid})
    assert response.status_code == 422
    assert rows(db_admin, rid) == []
