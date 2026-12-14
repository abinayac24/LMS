"""Small helpers shared by the platform-administration tests."""

import uuid
from typing import Any

import psycopg
from fastapi.testclient import TestClient
from httpx import Response

from tests.auth.helpers import bearer
from tests.auth.test_platform_actor import assign, make_platform_user, platform_token
from tests.platform_admin.conftest import RoleFactory

PERMISSION_DENIED = (403, "PERMISSION_DENIED", "You do not have permission to do this")
ESCALATION_DENIED = (403, "ESCALATION_DENIED", "This would exceed your own permissions")
USERS = "/api/v1/platform/users"
ROLES = "/api/v1/platform/roles"
ASSIGNMENTS = "/api/v1/platform/assignments"


def call(
    api: TestClient,
    method: str,
    path: str,
    token: str | None,
    *,
    json: Any = None,
    key: str | None = None,
    request_id: str | None = None,
    params: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
) -> Response:
    api.cookies.clear()
    sent = bearer(token) if token else {}
    if key:
        sent["Idempotency-Key"] = key
    if request_id:
        sent["X-Request-ID"] = request_id
    sent.update(headers or {})
    response: Response = api.request(method, path, headers=sent, json=json, params=params)
    return response


def new_key() -> str:
    return uuid.uuid4().hex


class Admin:
    """A signed-in platform account: its token, id and email."""

    def __init__(self, token: str, user_id: uuid.UUID, email: str) -> None:
        self.token = token
        self.user_id = user_id
        self.email = email


def owner(api: TestClient, conn: "psycopg.Connection[Any]", password_hash: str) -> Admin:
    email, user_id = make_platform_user(conn, password_hash, "platform_owner")
    return Admin(platform_token(api, email), user_id, email)


def with_permissions(
    api: TestClient,
    conn: "psycopg.Connection[Any]",
    password_hash: str,
    make_role: RoleFactory,
    *permissions: str,
) -> Admin:
    """An admin whose only role is a custom one carrying exactly `permissions`."""
    _, code = make_role(*permissions)
    email, user_id = make_platform_user(conn, password_hash)
    assign(conn, user_id, code)
    return Admin(platform_token(api, email), user_id, email)


def plain_user(
    conn: "psycopg.Connection[Any]", password_hash: str, *roles: str
) -> tuple[str, uuid.UUID]:
    return make_platform_user(conn, password_hash, *roles)


def status_of_user(conn: "psycopg.Connection[Any]", user_id: uuid.UUID) -> str:
    row = conn.execute("SELECT status FROM users WHERE id = %s", (user_id,)).fetchone()
    assert row is not None
    return str(row[0])


def audit_rows(conn: "psycopg.Connection[Any]", request_id: str) -> list[dict[str, Any]]:
    cursor = conn.execute(
        "SELECT action, resource_type, resource_id, actor_user_id, before_values, after_values,"
        " reason FROM audit_events WHERE request_id = %s ORDER BY occurred_at, id",
        (request_id,),
    )
    names = [column.name for column in cursor.description or []]
    return [dict(zip(names, row, strict=True)) for row in cursor.fetchall()]


def data_of(response: Response) -> Any:
    body = response.json()
    assert body["success"] is True, body
    return body["data"]
