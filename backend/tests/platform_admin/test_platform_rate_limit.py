"""Platform routes are rate limited per Super Admin (closes the owed 'platform routes' item).

Reads and writes have separate budgets; a refused request never spends one; writes fail CLOSED when
Redis is down (they change state) and reads fail OPEN (administrators can still look).
"""

import uuid
from typing import Any

import psycopg
import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.redis_client import get_redis
from tests.auth.helpers import bearer, error_shape, get
from tests.auth.test_platform_actor import make_platform_user, platform_token
from tests.platform_admin.conftest import READ_ROUTE, WRITE_ROUTE

LIMITED = (429, "RATE_LIMITED", "Too many requests. Try again later.")
UNAVAILABLE = (503, "SERVICE_UNAVAILABLE", "Service temporarily unavailable")
ME = "/api/v1/platform/auth/me"
SESSIONS = "/api/v1/platform/auth/sessions"
INVITATIONS = "/api/v1/platform/invitations"


def set_env(monkeypatch: pytest.MonkeyPatch, **values: int) -> None:
    for name, value in values.items():
        monkeypatch.setenv(f"AGNOHIRE_{name.upper()}", str(value))
    get_settings.cache_clear()


def post(api: TestClient, path: str, token: str) -> Any:
    api.cookies.clear()
    return api.post(path, headers=bearer(token))


def delete(api: TestClient, path: str, token: str) -> Any:
    api.cookies.clear()
    return api.delete(path, headers=bearer(token))


def break_redis(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AGNOHIRE_REDIS_URL", "redis://localhost:1/0")
    get_settings.cache_clear()
    get_redis.cache_clear()


def test_reads_and_writes_have_separate_budgets(
    gated_api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    email, user_id = make_platform_user(db_admin, password_hash, "platform_owner")
    token = platform_token(gated_api, email)
    set_env(monkeypatch, rate_limit_platform_read=2, rate_limit_platform_write=1)

    assert get(gated_api, READ_ROUTE, token).status_code == 200
    assert get(gated_api, READ_ROUTE, token).status_code == 200
    blocked = get(gated_api, READ_ROUTE, token)
    assert error_shape(blocked) == LIMITED
    assert int(blocked.headers["retry-after"]) >= 1

    # The write budget is untouched by the reads.
    assert post(gated_api, WRITE_ROUTE, token).status_code == 200
    assert error_shape(post(gated_api, WRITE_ROUTE, token)) == LIMITED

    assert sorted(get_redis().keys("rl:platform:*")) == [
        f"rl:platform:user:{user_id}:read",
        f"rl:platform:user:{user_id}:write",
    ]


def test_each_admin_has_their_own_budget(
    gated_api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    first, _ = make_platform_user(db_admin, password_hash, "platform_owner")
    second, _ = make_platform_user(db_admin, password_hash, "platform_owner")
    tokens = [platform_token(gated_api, email) for email in (first, second)]
    set_env(monkeypatch, rate_limit_platform_read=1)
    assert get(gated_api, READ_ROUTE, tokens[0]).status_code == 200
    assert error_shape(get(gated_api, READ_ROUTE, tokens[0])) == LIMITED
    assert get(gated_api, READ_ROUTE, tokens[1]).status_code == 200


def test_a_refused_request_never_spends_the_budget(
    gated_api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # The auditor lacks both codes: every attempt is a 403 and costs nothing.
    email, _ = make_platform_user(db_admin, password_hash, "platform_auditor")
    token = platform_token(gated_api, email)
    set_env(monkeypatch, rate_limit_platform_read=1, rate_limit_platform_write=1)
    for _ in range(5):
        assert get(gated_api, READ_ROUTE, token).status_code == 403
        assert post(gated_api, WRITE_ROUTE, token).status_code == 403
    assert get_redis().keys("rl:platform:*") == []


def test_the_existing_invitation_routes_are_limited_too(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    email, _ = make_platform_user(db_admin, password_hash, "platform_owner")
    token = platform_token(api, email)
    set_env(monkeypatch, rate_limit_platform_read=2)
    assert get(api, INVITATIONS, token).status_code == 200
    assert get(api, INVITATIONS, token).status_code == 200
    assert error_shape(get(api, INVITATIONS, token)) == LIMITED


def test_writes_fail_closed_and_reads_fail_open_when_redis_is_down(
    gated_api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    email, _ = make_platform_user(db_admin, password_hash, "platform_owner")
    token = platform_token(gated_api, email)  # signed in while Redis is up
    break_redis(monkeypatch)
    assert error_shape(post(gated_api, WRITE_ROUTE, token)) == UNAVAILABLE
    assert get(gated_api, READ_ROUTE, token).status_code == 200


# ---------------------------------- an account's own routes -----------------------------------


def test_the_profile_route_is_limited_per_user(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    email, user_id = make_platform_user(db_admin, password_hash, "platform_owner")
    token = platform_token(api, email)
    set_env(monkeypatch, rate_limit_platform_read=2)
    assert get(api, ME, token).status_code == 200
    assert get(api, ME, token).status_code == 200
    assert error_shape(get(api, ME, token)) == LIMITED
    assert get_redis().keys("rl:account:*") == [f"rl:account:{user_id}:me"]


def test_own_session_routes_are_limited_and_never_block_ending_a_session_when_redis_is_down(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Even an account with NO role has its own sessions, so they are limited by principal.
    email, _ = make_platform_user(db_admin, password_hash)
    token = platform_token(api, email)
    set_env(monkeypatch, rate_limit_platform_read=1, rate_limit_platform_write=1)
    assert get(api, SESSIONS, token).status_code == 200
    assert error_shape(get(api, SESSIONS, token)) == LIMITED

    unknown = f"{SESSIONS}/{uuid.uuid4()}"
    assert delete(api, unknown, token).status_code == 404  # spent the one write
    assert error_shape(delete(api, unknown, token)) == LIMITED  # limited BEFORE any lookup

    break_redis(monkeypatch)
    assert delete(api, unknown, token).status_code == 404  # fails open: not a 503
