"""No API response carries an IP address or a raw User-Agent (ADR-0036).

Covers the existing own-sessions routes of BOTH surfaces (exact key sets, so a new field cannot
slip in) and a sweep over the admin routes that can show sessions or accounts. A User-Agent with a
unique marker is used at sign-in, so a leak of any part of it is detected.
"""

import re
from typing import Any

import psycopg
from fastapi.testclient import TestClient
from httpx import Response

from tests.auth.helpers import EMAIL_A1, PASSWORD, browser_headers, login
from tests.auth.test_platform_actor import make_platform_user
from tests.platform_admin.helpers import ROLES, USERS, call, data_of, owner

MARKER = "secret-device-77"
RAW_AGENT = f"Mozilla/5.0 (X11; Linux x86_64; rv:133.0) Gecko/20100101 Firefox/133.0 {MARKER}"
TENANT_SESSIONS = "/api/v1/auth/sessions"
PLATFORM_SESSIONS = "/api/v1/platform/auth/sessions"

# Exactly what an own-sessions row may contain (None fields are omitted by the route).
OWN_KEYS = {"id", "created_at", "last_used_at", "expires_at", "device", "current"}
OWN_KEYS_ENDED = OWN_KEYS | {"revoked_at"}
FORBIDDEN_FRAGMENTS = (
    MARKER,
    "Mozilla",
    "Gecko",
    "rv:133",
    "x86_64",
    "ip_address",
    "user_agent",
    "testclient",
)
IPV4 = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b")


def sign_in(api: TestClient, email: str, *, platform: bool) -> tuple[str, str]:
    headers = browser_headers()
    headers["User-Agent"] = RAW_AGENT
    response = login(api, email, PASSWORD, platform=platform, headers=headers)
    assert response.status_code == 200
    data = response.json()["data"]
    return str(data["access_token"]), str(data["session_id"])


def assert_clean(response: Response, where: str) -> None:
    assert response.status_code == 200, (where, response.text)
    for fragment in FORBIDDEN_FRAGMENTS:
        assert fragment not in response.text, (where, fragment)
    assert not IPV4.search(response.text), where


def test_own_sessions_on_the_tenant_surface_are_exact_and_clean(api: TestClient) -> None:
    token, session_id = sign_in(api, EMAIL_A1, platform=False)
    response = call(api, "GET", TENANT_SESSIONS, token)
    assert_clean(response, "tenant own sessions")
    items = data_of(response)
    mine = next(item for item in items if item["id"] == session_id)
    assert set(mine) == OWN_KEYS
    assert mine["device"] == "Firefox on Linux" and mine["current"] is True


def test_own_sessions_on_the_platform_surface_are_exact_and_clean(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    email, user_id = make_platform_user(db_admin, password_hash, "platform_auditor")
    token, session_id = sign_in(api, email, platform=True)
    _, ended_id = sign_in(api, email, platform=True)
    db_admin.execute(
        "UPDATE auth_sessions SET revoked_at = now(), revoked_reason = 'logout' WHERE id = %s",
        (ended_id,),
    )
    response = call(api, "GET", PLATFORM_SESSIONS, token)
    assert_clean(response, "platform own sessions")
    by_id = {item["id"]: item for item in data_of(response)}
    assert set(by_id[session_id]) == OWN_KEYS
    assert set(by_id[ended_id]) == OWN_KEYS_ENDED
    assert by_id[session_id]["device"] == "Firefox on Linux"
    assert user_id  # (the account those sessions belong to)


def test_a_session_with_no_user_agent_has_no_device_field_at_all(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    email, _ = make_platform_user(db_admin, password_hash, "platform_auditor")
    token, session_id = sign_in(api, email, platform=True)
    db_admin.execute("UPDATE auth_sessions SET user_agent = NULL WHERE id = %s", (session_id,))
    item = data_of(call(api, "GET", PLATFORM_SESSIONS, token))[0]
    assert set(item) == OWN_KEYS - {"device"}


def test_the_admin_routes_that_show_accounts_or_sessions_never_leak_either(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    email, target = make_platform_user(db_admin, password_hash, "platform_auditor")
    sign_in(api, email, platform=True)
    sign_in(api, email, platform=True)

    for path, params in (
        (f"{USERS}/{target}/sessions", None),
        (f"{USERS}/{target}/sessions", {"status": "active"}),
        (f"{USERS}/{target}", None),
        (USERS, {"page_size": 100}),
        (ROLES, {"page_size": 100}),
        ("/api/v1/platform/auth/me", None),
        (PLATFORM_SESSIONS, None),
    ):
        # The boss's own sessions list is fetched with the boss token as well.
        assert_clean(call(api, "GET", path, boss.token, params=params), path)


def test_the_response_to_ending_sessions_and_to_errors_leaks_nothing_either(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    email, target = make_platform_user(db_admin, password_hash, "platform_auditor")
    _, session_id = sign_in(api, email, platform=True)
    for suffix in (f"/{session_id}/revoke", f"/{session_id}/revoke", "/revoke-all"):
        response = call(api, "POST", f"{USERS}/{target}/sessions{suffix}", boss.token)
        for fragment in FORBIDDEN_FRAGMENTS:
            assert fragment not in response.text, (suffix, fragment)
