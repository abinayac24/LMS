"""Logout, listing sessions, and revoking sessions (including the IDOR checks)."""

import uuid
from typing import Any

import psycopg
from fastapi.testclient import TestClient

from scripts import seed_test_tenants as s
from tests.auth.helpers import (
    EMAIL_A1,
    EMAIL_B1,
    EMAIL_PLATFORM,
    bearer,
    error_shape,
    get,
    login,
    logout,
    new_request_id,
    refresh,
    refresh_cookie_value,
)

NOT_AUTHENTICATED = (401, "NOT_AUTHENTICATED", "Authentication required")
SESSIONS = "/api/v1/auth/sessions"


def login_as(api: TestClient, email: str, **kwargs: Any) -> tuple[str, str, str]:
    """(access token, refresh cookie, session id)."""
    response = login(api, email, **kwargs)
    assert response.status_code == 200
    data = response.json()["data"]
    platform = bool(kwargs.get("platform", False))
    return data["access_token"], refresh_cookie_value(response, platform), data["session_id"]


def revoked(conn: "psycopg.Connection[Any]", session_id: str) -> tuple[bool, str | None]:
    row = conn.execute(
        "SELECT revoked_at IS NOT NULL, revoked_reason FROM auth_sessions WHERE id = %s",
        (session_id,),
    ).fetchone()
    assert row is not None
    return bool(row[0]), row[1]


# ------------------------------------------- logout -------------------------------------------


def test_logout_ends_the_session_everywhere(
    api: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    access, cookie, session_id = login_as(api, EMAIL_A1)
    request_id = new_request_id("logout")
    response = logout(api, cookie, request_id=request_id)
    assert response.status_code == 200
    assert response.json()["data"] == {"status": "logged_out"}
    assert revoked(db_admin, session_id) == (True, "logout")
    # Refresh and the (still unexpired) access token both stop working immediately.
    assert error_shape(refresh(api, cookie))[:2] == (401, "INVALID_REFRESH_TOKEN")
    assert error_shape(get(api, "/api/v1/auth/me", access)) == NOT_AUTHENTICATED
    row = db_admin.execute(
        "SELECT action, actor_user_id, row_to_json(a)::text FROM audit_events a WHERE request_id = %s",
        (request_id,),
    ).fetchall()
    assert [(r[0], r[1]) for r in row] == [("auth.logout", s.USER_A1)]
    assert "@" not in row[0][2]


def test_logout_clears_the_cookie_at_the_same_path(api: TestClient) -> None:
    _access, cookie, _sid = login_as(api, EMAIL_A1)
    header = logout(api, cookie).headers.get_list("set-cookie")[0].lower()
    assert header.startswith("agnohire_refresh=")
    assert "max-age=0" in header and "path=/api/v1/auth" in header


def test_logout_is_idempotent_and_silent_about_bad_tokens(api: TestClient) -> None:
    _access, cookie, _sid = login_as(api, EMAIL_A1)
    for token in (cookie, cookie, None, "garbage", str(uuid.uuid4())):
        response = logout(api, token)
        assert response.status_code == 200
        assert response.json()["data"] == {"status": "logged_out"}


def test_logout_only_affects_the_session_behind_the_presented_token(
    api: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    _a1, cookie_a1, sid_a1 = login_as(api, EMAIL_A1)
    _b1, _cookie_b1, sid_b1 = login_as(api, EMAIL_B1)
    other_a1, _cookie2, sid_other = login_as(api, EMAIL_A1)  # a second device
    logout(api, cookie_a1)
    assert revoked(db_admin, sid_a1)[0] is True
    assert revoked(db_admin, sid_b1)[0] is False
    assert revoked(db_admin, sid_other)[0] is False
    assert get(api, "/api/v1/auth/me", other_a1).status_code == 200


def test_a_platform_cookie_cannot_log_out_a_tenant_session(
    api: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    _access, cookie, session_id = login_as(api, EMAIL_A1)
    logout(api, cookie, platform=True)  # presented to the wrong surface
    assert revoked(db_admin, session_id)[0] is False


# ------------------------------------------ list sessions -------------------------------------


def test_a_user_lists_only_their_own_sessions_and_the_current_one_is_marked(
    api: TestClient,
) -> None:
    first, _c1, sid1 = login_as(api, EMAIL_A1)
    _second, _c2, sid2 = login_as(api, EMAIL_A1)
    login_as(api, EMAIL_B1)  # somebody else's session must never appear

    response = get(api, SESSIONS, first)
    assert response.status_code == 200
    body = response.json()
    assert body["meta"]["total"] == 2 and body["meta"]["page"] == 1
    listed = {item["id"]: item for item in body["data"]}
    assert set(listed) == {sid1, sid2}
    assert listed[sid1]["current"] is True and listed[sid2]["current"] is False
    for item in body["data"]:
        assert "token" not in " ".join(item) and "hash" not in " ".join(item)


def test_session_list_is_paginated_sorted_and_filterable(api: TestClient) -> None:
    sessions = [login_as(api, EMAIL_A1) for _ in range(3)]
    token, ids = sessions[-1][0], [entry[2] for entry in sessions]

    page = get(api, SESSIONS, token, page_size=2, sort_by="created_at", sort_order="asc")
    assert [i["id"] for i in page.json()["data"]] == ids[:2]
    assert page.json()["meta"] == {
        "request_id": page.headers["X-Request-ID"],
        "page": 1,
        "page_size": 2,
        "total": 3,
        "total_pages": 2,
    }
    second = get(api, SESSIONS, token, page=2, page_size=2, sort_by="created_at", sort_order="asc")
    assert [i["id"] for i in second.json()["data"]] == ids[2:]
    newest_first = get(api, SESSIONS, token)  # default: newest first
    assert [i["id"] for i in newest_first.json()["data"]] == list(reversed(ids))

    assert get(api, SESSIONS, token, status="active").json()["meta"]["total"] == 3
    assert get(api, SESSIONS, token, status="ended").json()["meta"]["total"] == 0


def test_session_list_rejects_unknown_sort_filter_and_page_size(api: TestClient) -> None:
    token = login_as(api, EMAIL_A1)[0]
    assert (
        error_shape(get(api, SESSIONS, token, sort_by="password_hash"))[1] == "INVALID_SORT_FIELD"
    )
    assert error_shape(get(api, SESSIONS, token, sort_order="sideways"))[1] == "INVALID_SORT_ORDER"
    assert error_shape(get(api, SESSIONS, token, status="bogus"))[1] == "INVALID_FILTER_VALUE"
    assert error_shape(get(api, SESSIONS, token, page_size=100000))[1] == "VALIDATION_ERROR"
    assert error_shape(get(api, SESSIONS, token, page=0))[1] == "VALIDATION_ERROR"


def test_ended_sessions_show_up_under_the_ended_filter(api: TestClient) -> None:
    token, _cookie, sid = login_as(api, EMAIL_A1)
    other_token, other_cookie, other_sid = login_as(api, EMAIL_A1)
    logout(api, other_cookie)
    # The ended session's own token is dead, so look at it from the live session.
    ended = get(api, SESSIONS, token, status="ended").json()
    assert [i["id"] for i in ended["data"]] == [other_sid]
    assert ended["data"][0]["revoked_at"] is not None
    assert get(api, SESSIONS, other_token).status_code == 401
    assert sid != other_sid


# ------------------------------------------ revoke session ------------------------------------


def test_a_user_can_end_another_of_their_own_sessions(
    api: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    keeper, _c, _sid = login_as(api, EMAIL_A1)
    victim_token, victim_cookie, victim_sid = login_as(api, EMAIL_A1)
    request_id = new_request_id("revoke")
    api.cookies.clear()
    response = api.delete(
        f"{SESSIONS}/{victim_sid}", headers={**bearer(keeper), "X-Request-ID": request_id}
    )
    assert response.status_code == 200 and response.json()["data"] == {"status": "revoked"}
    assert revoked(db_admin, victim_sid) == (True, "user_revoked")
    assert error_shape(get(api, "/api/v1/auth/me", victim_token)) == NOT_AUTHENTICATED
    assert error_shape(refresh(api, victim_cookie))[1] == "INVALID_REFRESH_TOKEN"
    assert get(api, "/api/v1/auth/me", keeper).status_code == 200
    actions = db_admin.execute(
        "SELECT action, actor_user_id FROM audit_events WHERE request_id = %s", (request_id,)
    ).fetchall()
    assert [tuple(a) for a in actions] == [("auth.session_revoked", s.USER_A1)]


def test_a_user_can_end_their_current_session(api: TestClient) -> None:
    token, _cookie, sid = login_as(api, EMAIL_A1)
    api.cookies.clear()
    assert api.delete(f"{SESSIONS}/{sid}", headers=bearer(token)).status_code == 200
    assert error_shape(get(api, "/api/v1/auth/me", token)) == NOT_AUTHENTICATED


def test_ending_someone_elses_session_is_not_possible_and_looks_like_not_found(
    api: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    attacker, _c, _sid = login_as(api, EMAIL_A1)
    _victim, _vc, victim_sid = login_as(api, EMAIL_B1)
    api.cookies.clear()
    real_but_not_yours = api.delete(f"{SESSIONS}/{victim_sid}", headers=bearer(attacker))
    never_existed = api.delete(f"{SESSIONS}/{uuid.uuid4()}", headers=bearer(attacker))
    assert (
        error_shape(real_but_not_yours)
        == error_shape(never_existed)
        == (
            404,
            "SESSION_NOT_FOUND",
            "Session not found",
        )
    )
    assert revoked(db_admin, victim_sid)[0] is False  # untouched


def test_an_already_ended_session_cannot_be_ended_again(api: TestClient) -> None:
    keeper, _c, _sid = login_as(api, EMAIL_A1)
    _t, _cookie, victim_sid = login_as(api, EMAIL_A1)
    api.cookies.clear()
    assert api.delete(f"{SESSIONS}/{victim_sid}", headers=bearer(keeper)).status_code == 200
    assert api.delete(f"{SESSIONS}/{victim_sid}", headers=bearer(keeper)).status_code == 404


def test_a_malformed_session_id_is_a_validation_error(api: TestClient) -> None:
    token = login_as(api, EMAIL_A1)[0]
    api.cookies.clear()
    response = api.delete(f"{SESSIONS}/not-a-uuid", headers=bearer(token))
    assert error_shape(response)[1] == "VALIDATION_ERROR"


def test_session_endpoints_require_authentication(api: TestClient) -> None:
    api.cookies.clear()
    assert error_shape(api.get(SESSIONS)) == NOT_AUTHENTICATED
    assert error_shape(api.delete(f"{SESSIONS}/{uuid.uuid4()}")) == NOT_AUTHENTICATED


def test_the_two_surfaces_do_not_share_sessions_or_tokens(api: TestClient) -> None:
    tenant_token, _tc, tenant_sid = login_as(api, EMAIL_A1)
    platform_token, _pc, platform_sid = login_as(api, EMAIL_PLATFORM, platform=True)
    platform_sessions = "/api/v1/platform/auth/sessions"

    assert error_shape(get(api, platform_sessions, tenant_token)) == NOT_AUTHENTICATED
    assert error_shape(get(api, SESSIONS, platform_token)) == NOT_AUTHENTICATED
    mine = get(api, platform_sessions, platform_token)
    assert [i["id"] for i in mine.json()["data"]] == [platform_sid]
    api.cookies.clear()
    cross = api.delete(f"{SESSIONS}/{platform_sid}", headers=bearer(tenant_token))
    assert cross.status_code == 404
    assert tenant_sid != platform_sid


def test_errors_carry_the_request_id(api: TestClient) -> None:
    request_id = new_request_id("rid")
    api.cookies.clear()
    response = api.get(SESSIONS, headers={"X-Request-ID": request_id})
    assert response.status_code == 401
    assert response.headers["X-Request-ID"] == request_id
    assert response.json()["meta"] == {"request_id": request_id}
