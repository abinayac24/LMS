"""Slice B: a Super Admin is a platform-audience token + a live session + an ACTIVE platform role.

The actor is re-evaluated on every request, so revoking, suspending, expiring or deleting an
assignment takes effect on the very next call with the SAME access token, and restoring it
grants access again. Nothing here depends on a role's name.
"""

import re
import uuid
from typing import Any

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg import sql

from app.auth.tokens import create_access_token
from scripts import seed_test_tenants as s
from tests.auth.helpers import (
    EMAIL_A1,
    PASSWORD,
    bearer,
    error_shape,
    get,
    login,
)

PLATFORM_ME = "/api/v1/platform/auth/me"
PLATFORM_SESSIONS = "/api/v1/platform/auth/sessions"
DENIED = (403, "PLATFORM_ACCESS_DENIED", "Platform access denied")
NOT_AUTHENTICATED = (401, "NOT_AUTHENTICATED", "Authentication required")


def make_platform_user(
    conn: "psycopg.Connection[Any]", password_hash: str, *roles: str
) -> tuple[str, uuid.UUID]:
    """A fresh ACTIVE platform account, optionally holding the given platform roles."""
    user_id, email = uuid.uuid4(), f"admin-{uuid.uuid4().hex[:10]}@example.test"
    conn.execute(
        "INSERT INTO users (id, email, full_name, status, account_type)"
        " VALUES (%s, %s, 'Test Admin', 'ACTIVE', 'PLATFORM')",
        (user_id, email),
    )
    conn.execute(
        "INSERT INTO user_credentials (user_id, password_hash) VALUES (%s, %s)",
        (user_id, password_hash),
    )
    for code in roles:
        assign(conn, user_id, code)
    return email, user_id


def assign(conn: "psycopg.Connection[Any]", user_id: uuid.UUID, role_code: str) -> uuid.UUID:
    row = conn.execute(
        "INSERT INTO role_assignments (user_id, user_account_type, role_id, scope)"
        " SELECT %s, 'PLATFORM', id, 'platform' FROM roles"
        " WHERE scope = 'platform' AND code = %s RETURNING id",
        (user_id, role_code),
    ).fetchone()
    assert row is not None
    return uuid.UUID(str(row[0]))


def platform_token(api: TestClient, email: str) -> str:
    response = login(api, email, PASSWORD, platform=True)
    assert response.status_code == 200
    return str(response.json()["data"]["access_token"])


# ------------------------------------------ the actor -----------------------------------------


def test_an_active_platform_assignment_makes_a_super_admin(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    email, user_id = make_platform_user(db_admin, password_hash, "platform_owner")
    response = get(api, PLATFORM_ME, platform_token(api, email))
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["user_id"] == str(user_id)
    assert body["data"]["account_type"] == "PLATFORM"
    assert body["data"]["platform_roles"] == ["platform_owner"]
    assert body["data"]["organizations"] == [] and body["data"]["workspaces"] == []


def test_a_platform_account_without_an_assignment_is_not_a_super_admin(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    email, _ = make_platform_user(db_admin, password_hash)  # no role at all
    token = platform_token(api, email)  # logging in still works...
    assert error_shape(get(api, PLATFORM_ME, token)) == DENIED  # ...but nothing else does
    # Its own sessions need only a principal, so it can still see and end them.
    assert get(api, PLATFORM_SESSIONS, token).status_code == 200


def test_one_admins_assignment_never_counts_for_another_account(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    make_platform_user(db_admin, password_hash, "platform_owner")
    other, _ = make_platform_user(db_admin, password_hash)
    assert error_shape(get(api, PLATFORM_ME, platform_token(api, other))) == DENIED


# (name, SQL that takes the access away, SQL that gives it back)
CASES = [
    (
        "revoked",
        sql.SQL("UPDATE role_assignments SET status = 'REVOKED' WHERE id = %s"),
        sql.SQL("UPDATE role_assignments SET status = 'ACTIVE' WHERE id = %s"),
    ),
    (
        "suspended",
        sql.SQL("UPDATE role_assignments SET status = 'SUSPENDED' WHERE id = %s"),
        sql.SQL("UPDATE role_assignments SET status = 'ACTIVE' WHERE id = %s"),
    ),
    (
        "soft deleted",
        sql.SQL("UPDATE role_assignments SET deleted_at = now() WHERE id = %s"),
        sql.SQL("UPDATE role_assignments SET deleted_at = NULL WHERE id = %s"),
    ),
    (
        "expired",
        sql.SQL(
            "UPDATE role_assignments SET expires_at = now() - interval '1 minute' WHERE id = %s"
        ),
        sql.SQL("UPDATE role_assignments SET expires_at = NULL WHERE id = %s"),
    ),
]


@pytest.mark.parametrize(("name", "take_away", "give_back"), CASES, ids=[c[0] for c in CASES])
def test_a_revoked_suspended_deleted_or_expired_assignment_grants_nothing_immediately(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    name: str,
    take_away: sql.SQL,
    give_back: sql.SQL,
) -> None:
    email, user_id = make_platform_user(db_admin, password_hash)
    assignment_id = assign(db_admin, user_id, "platform_owner")
    token = platform_token(api, email)
    assert get(api, PLATFORM_ME, token).status_code == 200  # works while the role is active

    db_admin.execute(take_away, (assignment_id,))
    assert error_shape(get(api, PLATFORM_ME, token)) == DENIED  # same token, next request

    db_admin.execute(give_back, (assignment_id,))
    assert get(api, PLATFORM_ME, token).status_code == 200  # and it is not sticky either


def test_an_assignment_that_expires_in_the_future_still_grants(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    email, user_id = make_platform_user(db_admin, password_hash)
    assignment_id = assign(db_admin, user_id, "platform_owner")
    db_admin.execute(
        "UPDATE role_assignments SET expires_at = now() + interval '1 hour' WHERE id = %s",
        (assignment_id,),
    )
    assert get(api, PLATFORM_ME, platform_token(api, email)).status_code == 200


def test_a_deleted_role_grants_nothing(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    email, user_id = make_platform_user(db_admin, password_hash)
    assign(db_admin, user_id, "platform_auditor")
    token = platform_token(api, email)
    assert get(api, PLATFORM_ME, token).status_code == 200
    toggle = "UPDATE roles SET deleted_at = {value} WHERE scope = 'platform' AND code = %s"
    try:
        db_admin.execute(toggle.format(value="now()"), ("platform_auditor",))
        assert error_shape(get(api, PLATFORM_ME, token)) == DENIED
    finally:  # other tests rely on this seeded role
        db_admin.execute(toggle.format(value="NULL"), ("platform_auditor",))
    assert get(api, PLATFORM_ME, token).status_code == 200


def test_only_the_active_assignments_are_reported(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    email, user_id = make_platform_user(db_admin, password_hash)
    revoked = assign(db_admin, user_id, "platform_owner")
    assign(db_admin, user_id, "platform_auditor")
    db_admin.execute("UPDATE role_assignments SET status = 'REVOKED' WHERE id = %s", (revoked,))
    response = get(api, PLATFORM_ME, platform_token(api, email))
    assert response.json()["data"]["platform_roles"] == ["platform_auditor"]


def test_a_revoked_session_stops_a_super_admin_before_the_role_is_even_checked(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    email, _ = make_platform_user(db_admin, password_hash, "platform_owner")
    response = login(api, email, PASSWORD, platform=True)
    token, session_id = (
        response.json()["data"]["access_token"],
        response.json()["data"]["session_id"],
    )
    assert get(api, PLATFORM_ME, token).status_code == 200
    db_admin.execute(
        "UPDATE auth_sessions SET revoked_at = now(), revoked_reason = 'admin_revoked'"
        " WHERE id = %s",
        (session_id,),
    )
    assert error_shape(get(api, PLATFORM_ME, token)) == NOT_AUTHENTICATED


def test_a_suspended_account_is_not_a_super_admin_even_with_an_active_role(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    email, user_id = make_platform_user(db_admin, password_hash, "platform_owner")
    token = platform_token(api, email)
    db_admin.execute("UPDATE users SET status = 'SUSPENDED' WHERE id = %s", (user_id,))
    assert error_shape(get(api, PLATFORM_ME, token)) == NOT_AUTHENTICATED


# --------------------------------------- audience separation ----------------------------------


def test_a_tenant_token_is_rejected_on_platform_routes(api: TestClient) -> None:
    tenant = str(login(api, EMAIL_A1).json()["data"]["access_token"])
    for path in (PLATFORM_ME, PLATFORM_SESSIONS):
        assert error_shape(get(api, path, tenant)) == NOT_AUTHENTICATED, path


def test_a_platform_token_is_rejected_on_tenant_routes(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    email, _ = make_platform_user(db_admin, password_hash, "platform_owner")
    token = platform_token(api, email)
    for path in ("/api/v1/auth/me", "/api/v1/auth/sessions"):
        assert error_shape(get(api, path, token)) == NOT_AUTHENTICATED, path


def test_a_platform_token_cannot_be_minted_from_a_tenant_session(api: TestClient) -> None:
    """Even a correctly SIGNED platform-audience token fails when its session is a tenant one."""
    session_id = uuid.UUID(login(api, EMAIL_A1).json()["data"]["session_id"])
    forged, _ = create_access_token(user_id=s.USER_A1, session_id=session_id, audience="platform")
    assert error_shape(get(api, PLATFORM_ME, forged)) == NOT_AUTHENTICATED
    api.cookies.clear()
    assert api.get(PLATFORM_ME, headers=bearer(forged)).status_code == 401


# Routes reviewed as needing only a platform PRINCIPAL (a live platform session), not an active
# platform role: logging in, rotating or ending one's own session, listing one's own sessions.
PRINCIPAL_ONLY = {
    ("POST", "/api/v1/platform/auth/login"),
    ("POST", "/api/v1/platform/auth/refresh"),
    ("POST", "/api/v1/platform/auth/logout"),
    ("POST", "/api/v1/platform/auth/password-reset/request-otp"),
    ("POST", "/api/v1/platform/auth/password-reset/verify"),
    ("GET", "/api/v1/platform/auth/sessions"),
    ("DELETE", "/api/v1/platform/auth/sessions/{session_id}"),
}
HTTP_METHODS = {"get", "post", "put", "patch", "delete"}


def test_every_platform_route_requires_an_active_platform_role_unless_reviewed(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    """Add a route under /api/v1/platform/ and forget the actor dependency, and this fails.

    It works on behavior, not on FastAPI internals: the route list comes from the OpenAPI
    document, and every route outside the reviewed list is called with a valid platform token
    whose owner holds NO platform role. Each must answer with the generic 403.
    """
    spec = api.get("/api/v1/openapi.json").json()
    routes = {
        (method.upper(), path)
        for path, item in spec["paths"].items()
        if path.startswith("/api/v1/platform/")
        for method in item
        if method in HTTP_METHODS
    }
    assert routes >= PRINCIPAL_ONLY  # the allow-list must not go stale and hide a route
    guarded = sorted(routes - PRINCIPAL_ONLY)
    assert ("GET", "/api/v1/platform/auth/me") in guarded  # the check is not vacuous

    email, _ = make_platform_user(db_admin, password_hash)  # a platform account with no role
    token = platform_token(api, email)
    for method, path in guarded:
        url = re.sub(r"\{[^}]+\}", str(uuid.uuid4()), path)
        api.cookies.clear()
        with_role_missing = api.request(
            method, url, headers=bearer(token), json=None if method == "GET" else {}
        )
        assert error_shape(with_role_missing) == DENIED, (method, path)
        no_token = api.request(method, url, json=None if method == "GET" else {})
        assert error_shape(no_token) == NOT_AUTHENTICATED, (method, path)


def test_a_tenant_account_with_tenant_roles_is_not_a_super_admin(api: TestClient) -> None:
    # USER_A1 holds a workspace-scope assignment; tenant roles never count as platform access.
    assert error_shape(login(api, EMAIL_A1, platform=True))[1] == "INVALID_CREDENTIALS"
