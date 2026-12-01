"""Login over real HTTP, as the restricted roles, against a real database.

Covers: success shape, cookie flags, uniform failures (no email enumeration), timing parity,
lockout, CSRF/Origin guard, rehash on login, platform/tenant separation, audit rows.
"""

from typing import Any

import jwt
import psycopg
import pytest
from argon2 import PasswordHasher
from fastapi.testclient import TestClient

from app.auth import passwords
from app.auth.tokens import InvalidAccessToken, decode_access_token
from scripts import seed_test_tenants as s
from tests.auth.helpers import (
    ALLOWED_ORIGIN,
    EMAIL_A1,
    EMAIL_B1,
    EMAIL_PLATFORM,
    EMAIL_SUSPENDED,
    PASSWORD,
    USER_PLATFORM,
    browser_headers,
    error_shape,
    login,
    new_request_id,
    refresh_cookie_value,
)


def audit_rows(conn: "psycopg.Connection[Any]", request_id: str) -> list[tuple[Any, ...]]:
    found = conn.execute(
        "SELECT action, actor_user_id, after_values, row_to_json(a)::text"
        " FROM audit_events a WHERE request_id = %s",
        (request_id,),
    ).fetchall()
    return [tuple(row) for row in found]


def credentials(conn: "psycopg.Connection[Any]", user_id: Any) -> tuple[Any, ...]:
    row = conn.execute(
        "SELECT failed_attempts, locked_until, password_hash FROM user_credentials"
        " WHERE user_id = %s",
        (user_id,),
    ).fetchone()
    assert row is not None
    return tuple(row)


# ------------------------------------------- success ------------------------------------------


def test_success_returns_the_standard_envelope_and_a_token(api: TestClient) -> None:
    request_id = new_request_id("login-ok")
    response = login(api, EMAIL_A1, request_id=request_id)
    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == request_id
    body = response.json()
    assert body["success"] is True and body["message"] == "Logged in"
    assert body["meta"] == {"request_id": request_id}
    data = body["data"]
    assert data["token_type"] == "bearer" and data["next_step"] == "none"
    assert data["expires_in"] == 15 * 60
    claims = decode_access_token(data["access_token"], "tenant")
    assert str(claims.user_id) == str(s.USER_A1) and str(claims.session_id) == data["session_id"]


def test_the_token_names_no_workspace_and_the_refresh_token_is_never_in_the_body(
    api: TestClient,
) -> None:
    response = login(api, EMAIL_A1)
    payload = jwt.decode(
        response.json()["data"]["access_token"], options={"verify_signature": False}
    )
    assert set(payload) == {"iss", "aud", "sub", "sid", "jti", "amr", "iat", "exp"}
    assert payload["aud"] == "tenant" and payload["amr"] == ["pwd"]
    assert refresh_cookie_value(response) not in response.text


def test_refresh_cookie_is_httponly_secure_samesite_strict_and_path_scoped(
    api: TestClient,
) -> None:
    response = login(api, EMAIL_A1)
    cookies = response.headers.get_list("set-cookie")
    assert len(cookies) == 1
    header = cookies[0].lower()
    assert header.startswith("agnohire_refresh=")
    for attribute in ("httponly", "secure", "samesite=strict", "path=/api/v1/auth"):
        assert attribute in header, header
    assert "domain=" not in header
    assert f"max-age={14 * 24 * 3600}" in header


def test_email_is_matched_case_and_whitespace_insensitively(api: TestClient) -> None:
    assert login(api, "  A1-Admin@EXAMPLE.test ").status_code == 200


def test_login_creates_a_session_and_stores_only_a_hash_of_the_refresh_token(
    api: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    response = login(api, EMAIL_A1)
    raw = refresh_cookie_value(response)
    session_id = response.json()["data"]["session_id"]
    row = db_admin.execute(
        "SELECT user_id, audience, revoked_at, expires_at > now() FROM auth_sessions WHERE id = %s",
        (session_id,),
    ).fetchone()
    assert row == (s.USER_A1, "tenant", None, True)
    stored = db_admin.execute(
        "SELECT token_hash FROM refresh_tokens WHERE session_id = %s", (session_id,)
    ).fetchall()
    assert len(stored) == 1 and stored[0][0] != raw and len(stored[0][0]) == 64
    assert db_admin.execute(
        "SELECT count(*) FROM refresh_tokens WHERE token_hash = %s", (raw,)
    ).fetchone() == (0,)


# --------------------------------- uniform failures, no enumeration ---------------------------


def failing_logins(api: TestClient, db_admin: "psycopg.Connection[Any]") -> dict[str, Any]:
    db_admin.execute(
        "UPDATE user_credentials SET locked_until = now() + interval '1 hour' WHERE user_id = %s",
        (s.USER_B1,),
    )
    return {
        "unknown email": login(api, "nobody@example.test"),
        "wrong password": login(api, EMAIL_A1, "not the password at all"),
        "suspended account": login(api, EMAIL_SUSPENDED),
        "platform account on the tenant surface": login(api, EMAIL_PLATFORM),
        "tenant account on the platform surface": login(api, EMAIL_A1, platform=True),
        "locked account": login(api, EMAIL_B1),
    }


def test_every_failure_looks_identical_to_the_client(
    api: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    responses = failing_logins(api, db_admin)
    shapes = {name: error_shape(response) for name, response in responses.items()}
    assert set(shapes.values()) == {(401, "INVALID_CREDENTIALS", "Invalid email or password")}, (
        shapes
    )
    for name, response in responses.items():
        assert "set-cookie" not in response.headers, name
        assert response.json()["error"]["details"] == [], name


def test_failures_do_not_create_sessions(
    api: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    failing_logins(api, db_admin)
    assert db_admin.execute("SELECT count(*) FROM auth_sessions").fetchone() == (0,)


def test_a_password_is_always_verified_even_for_accounts_that_cannot_log_in(
    api: TestClient, db_admin: "psycopg.Connection[Any]", monkeypatch: pytest.MonkeyPatch
) -> None:
    """Timing parity: unknown/ineligible/locked accounts spend a dummy verification instead."""
    calls = {"real": 0, "dummy": 0}
    real_verify, real_dummy = passwords.verify_password, passwords.verify_against_dummy

    def counting_verify(stored: str, password: str) -> bool:
        calls["real"] += 1
        return real_verify(stored, password)

    def counting_dummy(password: str) -> None:
        calls["dummy"] += 1
        real_dummy(password)

    # service.py imported both names, so patch them where the service looks them up.
    monkeypatch.setattr("app.auth.service.verify_password", counting_verify)
    monkeypatch.setattr("app.auth.service.verify_against_dummy", counting_dummy)
    db_admin.execute(
        "UPDATE user_credentials SET locked_until = now() + interval '1 hour' WHERE user_id = %s",
        (s.USER_B1,),
    )

    def run(email: str, platform: bool = False) -> tuple[int, int]:
        before = dict(calls)
        login(api, email, platform=platform)
        return calls["real"] - before["real"], calls["dummy"] - before["dummy"]

    assert run("nobody@example.test") == (0, 1)
    assert run(EMAIL_SUSPENDED) == (0, 1)
    assert run(EMAIL_PLATFORM) == (0, 1)
    assert run(EMAIL_A1, platform=True) == (0, 1)
    assert run(EMAIL_B1) == (0, 1)  # locked
    assert run(EMAIL_A1) == (1, 0)  # a real account with a real verification


def test_unknown_fields_in_the_body_are_rejected(api: TestClient) -> None:
    api.cookies.clear()
    response = api.post(
        "/api/v1/auth/login",
        json={"email": EMAIL_A1, "password": PASSWORD, "organization_id": str(s.ORG_B)},
        headers=browser_headers(),
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"email": EMAIL_A1},
        {"password": PASSWORD},
        {"email": "no-at-sign", "password": "x"},
        {"email": EMAIL_A1, "password": ""},
    ],
)
def test_malformed_bodies_get_the_standard_validation_envelope(
    api: TestClient, payload: dict[str, Any]
) -> None:
    api.cookies.clear()
    response = api.post("/api/v1/auth/login", json=payload, headers=browser_headers())
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert response.json()["meta"]["request_id"] == response.headers["X-Request-ID"]


# ------------------------------------------- lockout ------------------------------------------


def test_repeated_failures_lock_the_account_even_against_the_right_password(
    api: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    for _ in range(5):
        assert login(api, EMAIL_A1, "wrong password number one").status_code == 401
    attempts, locked_until, _hash = credentials(db_admin, s.USER_A1)
    assert locked_until is not None and attempts == 0
    # Locked: the correct password fails too, with the same generic error.
    locked = login(api, EMAIL_A1)
    assert error_shape(locked) == (401, "INVALID_CREDENTIALS", "Invalid email or password")
    assert db_admin.execute("SELECT count(*) FROM auth_sessions").fetchone() == (0,)
    # Once the lock has passed the account works again.
    db_admin.execute(
        "UPDATE user_credentials SET locked_until = now() - interval '1 second' WHERE user_id = %s",
        (s.USER_A1,),
    )
    assert login(api, EMAIL_A1).status_code == 200
    assert credentials(db_admin, s.USER_A1)[:2] == (0, None)


def test_a_success_resets_the_failure_counter(
    api: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    for _ in range(3):
        login(api, EMAIL_A1, "wrong password number one")
    assert credentials(db_admin, s.USER_A1)[0] == 3
    assert login(api, EMAIL_A1).status_code == 200
    assert credentials(db_admin, s.USER_A1)[0] == 0


def test_failures_for_one_account_never_lock_another(
    api: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    for _ in range(5):
        login(api, EMAIL_A1, "wrong password number one")
    assert login(api, EMAIL_B1).status_code == 200


# ----------------------------------------- CSRF / Origin --------------------------------------


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Origin": ALLOWED_ORIGIN},
        {"X-Requested-With": "agnohire"},
        {"Origin": "https://evil.example", "X-Requested-With": "agnohire"},
        {"Origin": ALLOWED_ORIGIN, "X-Requested-With": "XMLHttpRequest"},
        {"Origin": "http://localhost:5172.evil.example", "X-Requested-With": "agnohire"},
    ],
)
@pytest.mark.parametrize("path", ["login", "refresh", "logout"])
def test_cookie_endpoints_reject_missing_or_foreign_origin_and_header(
    api: TestClient, db_admin: "psycopg.Connection[Any]", path: str, headers: dict[str, str]
) -> None:
    api.cookies.clear()
    response = api.post(
        f"/api/v1/auth/{path}", json={"email": EMAIL_A1, "password": PASSWORD}, headers=headers
    )
    assert error_shape(response) == (403, "CSRF_REJECTED", "Request origin was rejected")
    assert db_admin.execute("SELECT count(*) FROM auth_sessions").fetchone() == (0,)


def test_a_trailing_slash_on_the_origin_is_tolerated(api: TestClient) -> None:
    api.cookies.clear()
    headers = {"Origin": ALLOWED_ORIGIN + "/", "X-Requested-With": "agnohire"}
    response = api.post(
        "/api/v1/auth/login", json={"email": EMAIL_A1, "password": PASSWORD}, headers=headers
    )
    assert response.status_code == 200


# ------------------------------------------- rehash -------------------------------------------


def test_a_hash_with_weaker_parameters_is_upgraded_on_the_next_login(
    api: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    weak = PasswordHasher(time_cost=1, memory_cost=8, parallelism=1).hash(PASSWORD)
    db_admin.execute(
        "UPDATE user_credentials SET password_hash = %s WHERE user_id = %s", (weak, s.USER_A1)
    )
    assert login(api, EMAIL_A1).status_code == 200
    upgraded = credentials(db_admin, s.USER_A1)[2]
    assert upgraded != weak and upgraded.startswith("$argon2id$")
    assert PasswordHasher().check_needs_rehash(upgraded) is False
    assert login(api, EMAIL_A1).status_code == 200  # and it still verifies


# ------------------------------------- platform separation ------------------------------------


def test_platform_login_issues_a_platform_audience_token_and_cookie(api: TestClient) -> None:
    response = login(api, EMAIL_PLATFORM, platform=True)
    assert response.status_code == 200
    token = response.json()["data"]["access_token"]
    assert decode_access_token(token, "platform").user_id == USER_PLATFORM
    header = response.headers.get_list("set-cookie")[0].lower()
    assert header.startswith("agnohire_platform_refresh=")
    assert "path=/api/v1/platform/auth" in header
    with pytest.raises(InvalidAccessToken):  # a platform token is useless on the tenant surface
        decode_access_token(token, "tenant")


# --------------------------------------------- audit ------------------------------------------


def test_success_and_failures_are_audited_without_personal_data(
    api: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    ok, unknown, wrong = (new_request_id(label) for label in ("a-ok", "a-unk", "a-bad"))
    login(api, EMAIL_A1, request_id=ok)
    login(api, "nobody@example.test", request_id=unknown)
    login(api, EMAIL_A1, "wrong password number one", request_id=wrong)

    [(action, actor, after, _)] = audit_rows(db_admin, ok)
    assert (action, actor) == ("auth.login_succeeded", s.USER_A1)
    assert after == {"audience": "tenant", "method": "password"}

    [(action, actor, after, _)] = audit_rows(db_admin, unknown)
    assert (action, actor) == ("auth.login_failed", None)
    assert after == {"audience": "tenant", "reason": "unknown_or_ineligible_account"}

    [(action, actor, after, _)] = audit_rows(db_admin, wrong)
    assert (action, actor) == ("auth.login_failed", s.USER_A1)
    assert after == {"audience": "tenant", "reason": "bad_password"}

    for request_id in (ok, unknown, wrong):
        for row in audit_rows(db_admin, request_id):
            assert "@" not in row[3] and "example.test" not in row[3] and "nobody" not in row[3]


def test_locking_an_account_is_audited(
    api: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    request_id = new_request_id("a-lock")
    for _ in range(4):
        login(api, EMAIL_A1, "wrong password number one")
    login(api, EMAIL_A1, "wrong password number one", request_id=request_id)
    # Both rows are written in one transaction (same timestamp), so compare by action, not order.
    by_action = {row[0]: row for row in audit_rows(db_admin, request_id)}
    assert set(by_action) == {"auth.account_locked", "auth.login_failed"}
    assert by_action["auth.account_locked"][2] == {"audience": "tenant", "attempts": 5}
    assert by_action["auth.account_locked"][1] == s.USER_A1
