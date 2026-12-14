"""Refresh: single-use rotation, reuse detection, and the ways a refresh token can be invalid."""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import psycopg
from fastapi.testclient import TestClient

from app.auth.tokens import hash_token, new_refresh_token
from scripts import seed_test_tenants as s
from tests.auth.helpers import (
    EMAIL_A1,
    PLATFORM_COOKIE,
    TENANT_COOKIE,
    error_shape,
    get,
    login,
    logout,
    new_request_id,
    refresh,
    refresh_cookie_value,
)

INVALID = (401, "INVALID_REFRESH_TOKEN", "Invalid or expired refresh token")


def session_row(conn: "psycopg.Connection[Any]", session_id: str) -> tuple[Any, ...]:
    row = conn.execute(
        "SELECT revoked_at IS NOT NULL, revoked_reason, last_used_at FROM auth_sessions WHERE id = %s",
        (session_id,),
    ).fetchone()
    assert row is not None
    return tuple(row)


def token_rows(conn: "psycopg.Connection[Any]", session_id: str) -> list[tuple[Any, ...]]:
    found = conn.execute(
        "SELECT token_hash, used_at IS NOT NULL, replaced_by FROM refresh_tokens"
        " WHERE session_id = %s ORDER BY issued_at, id",
        (session_id,),
    ).fetchall()
    return [tuple(row) for row in found]


def test_refresh_rotates_the_token_and_issues_a_new_access_token(
    api: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    first = login(api, EMAIL_A1)
    old_cookie, old_access = refresh_cookie_value(first), first.json()["data"]["access_token"]
    session_id = first.json()["data"]["session_id"]

    second = refresh(api, old_cookie)
    assert second.status_code == 200
    assert second.json()["message"] == "Session refreshed"
    new_cookie = refresh_cookie_value(second)
    assert new_cookie != old_cookie
    assert second.json()["data"]["access_token"] != old_access
    assert second.json()["data"]["session_id"] == session_id  # same session family

    # The old token is marked used and points at its replacement; only hashes are stored.
    old_row, new_row = token_rows(db_admin, session_id)
    assert old_row[0] == hash_token(old_cookie) and old_row[1] is True
    assert new_row[0] == hash_token(new_cookie) and new_row[1] is False
    assert old_row[2] is not None

    # The new access token works.
    me = get(api, "/api/v1/auth/me", second.json()["data"]["access_token"])
    assert me.status_code == 200 and me.json()["data"]["email"] == EMAIL_A1


def test_each_refresh_token_works_exactly_once(api: TestClient) -> None:
    cookie = refresh_cookie_value(login(api, EMAIL_A1))
    chain = [cookie]
    for _ in range(3):
        response = refresh(api, chain[-1])
        assert response.status_code == 200
        chain.append(refresh_cookie_value(response))
    assert len(set(chain)) == 4


def test_reusing_a_rotated_token_revokes_the_whole_session(
    api: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    first = login(api, EMAIL_A1)
    stolen = refresh_cookie_value(first)
    session_id = first.json()["data"]["session_id"]
    legit = refresh(api, stolen)  # the real user rotates...
    current_cookie = refresh_cookie_value(legit)
    current_access = legit.json()["data"]["access_token"]

    request_id = new_request_id("reuse")
    replay = refresh(api, stolen, request_id=request_id)  # ...and a thief replays the old one
    assert error_shape(replay) == INVALID

    # The family is dead: the legitimate newest token and its access token stop working too.
    assert error_shape(refresh(api, current_cookie)) == INVALID
    assert get(api, "/api/v1/auth/me", current_access).status_code == 401
    revoked, reason, _ = session_row(db_admin, session_id)
    assert (revoked, reason) == (True, "reuse_detected")

    # ...and the reuse was audited against the owner, with no personal data.
    row = db_admin.execute(
        "SELECT action, actor_user_id, row_to_json(a)::text FROM audit_events a WHERE request_id = %s",
        (request_id,),
    ).fetchall()
    assert [(r[0], r[1]) for r in row] == [("auth.refresh_reuse_detected", s.USER_A1)]
    assert "@" not in row[0][2]


def test_a_token_from_a_revoked_session_is_just_invalid(
    api: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    first = login(api, EMAIL_A1)
    cookie = refresh_cookie_value(first)
    logout(api, cookie)
    request_id = new_request_id("ended")
    assert error_shape(refresh(api, cookie, request_id=request_id)) == INVALID
    # No reuse alarm for an already-ended session (audit rows are append-only, so look only at
    # this request's rows rather than counting the whole table).
    assert db_admin.execute(
        "SELECT count(*) FROM audit_events WHERE request_id = %s", (request_id,)
    ).fetchone() == (0,)


def test_missing_garbage_and_unknown_tokens_all_fail_the_same_way(api: TestClient) -> None:
    shapes = {
        error_shape(refresh(api, None)),
        error_shape(refresh(api, "")),
        error_shape(refresh(api, "garbage")),
        error_shape(refresh(api, new_refresh_token())),
        error_shape(refresh(api, "a" * 5000)),
    }
    assert shapes == {INVALID}


def test_a_tenant_token_presented_to_the_platform_surface_is_invalid_and_harmless(
    api: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    first = login(api, EMAIL_A1)
    cookie = refresh_cookie_value(first)
    # The platform endpoint only reads its own cookie name; even with the token placed under it,
    # the session's audience does not match.
    assert error_shape(refresh(api, cookie, platform=True)) == INVALID
    assert error_shape(refresh(api, cookie, platform=True, cookie=PLATFORM_COOKIE)) == INVALID
    # A cookie of the wrong NAME is ignored entirely on the tenant endpoint too.
    assert error_shape(refresh(api, cookie, cookie=PLATFORM_COOKIE)) == INVALID
    # None of that harmed the real session.
    assert refresh(api, cookie, cookie=TENANT_COOKIE).status_code == 200
    assert session_row(db_admin, first.json()["data"]["session_id"])[0] is False


def test_refresh_fails_and_ends_the_session_when_the_account_is_no_longer_active(
    api: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    first = login(api, EMAIL_A1)
    cookie = refresh_cookie_value(first)
    db_admin.execute("UPDATE users SET status = 'SUSPENDED' WHERE id = %s", (s.USER_A1,))
    assert error_shape(refresh(api, cookie)) == INVALID
    revoked, reason, _ = session_row(db_admin, first.json()["data"]["session_id"])
    assert (revoked, reason) == (True, "admin_revoked")


def test_an_expired_refresh_token_is_rejected_without_ending_the_session(
    api: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    first = login(api, EMAIL_A1)
    session_id = first.json()["data"]["session_id"]
    expired_raw = new_refresh_token()
    db_admin.execute(
        "INSERT INTO refresh_tokens (session_id, user_id, token_hash, expires_at)"
        " VALUES (%s, %s, %s, now() - interval '1 minute')",
        (session_id, s.USER_A1, hash_token(expired_raw)),
    )
    assert error_shape(refresh(api, expired_raw)) == INVALID
    assert session_row(db_admin, session_id)[0] is False  # the live token still works
    assert refresh(api, refresh_cookie_value(first)).status_code == 200


def test_an_expired_session_cannot_be_refreshed(
    api: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    session_id, raw = uuid.uuid4(), new_refresh_token()
    db_admin.execute(
        "INSERT INTO auth_sessions (id, user_id, audience, expires_at)"
        " VALUES (%s, %s, 'tenant', now() - interval '1 minute')",
        (session_id, s.USER_A1),
    )
    db_admin.execute(
        "INSERT INTO refresh_tokens (session_id, user_id, token_hash, expires_at)"
        " VALUES (%s, %s, %s, now() + interval '1 day')",
        (session_id, s.USER_A1, hash_token(raw)),
    )
    assert error_shape(refresh(api, raw)) == INVALID


def test_a_refreshed_token_never_outlives_the_sessions_absolute_limit(
    api: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    first = login(api, EMAIL_A1)
    session_id = first.json()["data"]["session_id"]
    second = refresh(api, refresh_cookie_value(first))
    row = db_admin.execute(
        "SELECT t.expires_at, s.expires_at FROM refresh_tokens t JOIN auth_sessions s"
        " ON s.id = t.session_id WHERE t.session_id = %s AND t.used_at IS NULL",
        (session_id,),
    ).fetchone()
    assert second.status_code == 200 and row is not None
    token_expires, session_expires = row
    assert token_expires <= session_expires
    assert session_expires - datetime.now(UTC) <= timedelta(days=30, minutes=1)
