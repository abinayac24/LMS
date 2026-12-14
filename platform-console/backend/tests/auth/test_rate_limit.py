"""Rate limiting on the unauthenticated endpoints, over real HTTP and a real Redis.

Budgets are shrunk per test through the environment so each limit is reached in a few calls. The
key claims: the limit bites BEFORE any password work, an account that does not exist is limited
exactly like one that does, and a dead Redis refuses (503) instead of removing the limit.
"""

import time
from typing import Any

import pytest
from fastapi.testclient import TestClient
from httpx import Response

from app.auth import service
from app.core.config import get_settings
from app.core.redis_client import get_redis
from tests.auth.helpers import (
    EMAIL_A1,
    PASSWORD,
    browser_headers,
    error_shape,
    login,
    refresh,
)

LIMITED = (429, "RATE_LIMITED", "Too many requests. Try again later.")
UNAVAILABLE = (503, "SERVICE_UNAVAILABLE", "Service temporarily unavailable")
PREVIEW = "/api/v1/invitations/preview"
ACCEPT = "/api/v1/invitations/accept"
TOKEN = "0b1d7a54-2b8c-4a35-9a43-3f2e5c3c8a11.QUJDREVGR0hJSktMTU5PUFFSU1RVVldYWVowMTIzNDU"


def set_limits(monkeypatch: pytest.MonkeyPatch, **values: int) -> None:
    for name, value in values.items():
        monkeypatch.setenv(f"AGNOHIRE_{name.upper()}", str(value))
    get_settings.cache_clear()


def kill_redis(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AGNOHIRE_REDIS_URL", "redis://localhost:1/0")
    get_settings.cache_clear()
    get_redis.cache_clear()


def post_json(api: TestClient, path: str, body: dict[str, Any]) -> Response:
    api.cookies.clear()
    response: Response = api.post(path, json=body)
    return response


def test_login_is_limited_per_ip_and_the_limit_bites_before_any_password_work(
    api: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    set_limits(monkeypatch, rate_limit_login_ip=3, rate_limit_login_account=100)
    for i in range(3):
        assert login(api, f"nobody{i}@example.test", "wrong password!").status_code == 401

    def boom(*args: object, **kwargs: object) -> None:
        raise AssertionError("password hashing ran for a rate-limited request")

    monkeypatch.setattr(service, "verify_password", boom)
    monkeypatch.setattr(service, "verify_against_dummy", boom)
    monkeypatch.setattr(service, "hash_password", boom)
    blocked = login(api, "nobody9@example.test", "wrong password!")
    assert error_shape(blocked) == LIMITED
    assert int(blocked.headers["retry-after"]) >= 1


def test_a_real_account_and_a_missing_one_are_limited_identically(
    api: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    set_limits(monkeypatch, rate_limit_login_ip=100, rate_limit_login_account=2)
    results = {}
    for label, email in (("real", EMAIL_A1), ("missing", "ghost@example.test")):
        for _ in range(2):
            assert login(api, email, "wrong password!").status_code == 401
        results[label] = error_shape(login(api, email, "wrong password!"))
    assert results["real"] == results["missing"] == LIMITED
    # A different account is untouched.
    assert login(api, "someone-else@example.test", "wrong password!").status_code == 401


def test_the_account_bucket_ignores_case_and_whitespace(
    api: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    set_limits(monkeypatch, rate_limit_login_ip=100, rate_limit_login_account=2)
    for variant in ("Ghost@Example.test", "GHOST@EXAMPLE.TEST"):
        assert login(api, variant, "wrong password!").status_code == 401
    assert error_shape(login(api, "ghost@example.test", "wrong password!")) == LIMITED


def test_the_limit_applies_to_correct_credentials_too(
    api: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    set_limits(monkeypatch, rate_limit_login_ip=2, rate_limit_login_account=100)
    assert login(api, EMAIL_A1, PASSWORD).status_code == 200
    assert login(api, EMAIL_A1, PASSWORD).status_code == 200
    assert error_shape(login(api, EMAIL_A1, PASSWORD)) == LIMITED


def test_the_budget_comes_back_when_the_window_ends(
    api: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    set_limits(
        monkeypatch,
        rate_limit_login_ip=1,
        rate_limit_login_account=100,
        rate_limit_window_seconds=6,  # a sign-in itself can take about a second on a busy machine
    )
    assert login(api, EMAIL_A1, PASSWORD).status_code == 200
    assert login(api, EMAIL_A1, PASSWORD).status_code == 429
    time.sleep(6.5)
    assert login(api, EMAIL_A1, PASSWORD).status_code == 200


def test_refresh_and_logout_are_limited_per_ip_and_separately(
    api: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    set_limits(monkeypatch, rate_limit_cookie_ip=2)
    for _ in range(2):
        assert refresh(api, "not-a-real-token").status_code == 401
    assert error_shape(refresh(api, "not-a-real-token")) == LIMITED
    # Logout has its own bucket, so it is still available.
    api.cookies.clear()
    assert api.post("/api/v1/auth/logout", headers=browser_headers()).status_code == 200


def test_invitation_preview_and_accept_are_limited_per_ip_and_separately(
    api: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    set_limits(monkeypatch, rate_limit_invitation_ip=2)
    for _ in range(2):
        assert post_json(api, PREVIEW, {"token": TOKEN}).status_code == 400
    assert error_shape(post_json(api, PREVIEW, {"token": TOKEN})) == LIMITED
    body = {"token": TOKEN, "full_name": "Ada", "password": "orange giraffe ladder 1979"}
    assert post_json(api, ACCEPT, body).status_code == 400  # accept has its own bucket
    assert post_json(api, ACCEPT, body).status_code == 400
    assert error_shape(post_json(api, ACCEPT, body)) == LIMITED


def test_a_limited_response_does_not_leak_what_was_limited(
    api: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    set_limits(monkeypatch, rate_limit_login_ip=1, rate_limit_login_account=100)
    login(api, "ghost@example.test", "wrong password!")
    blocked = login(api, "ghost@example.test", "wrong password!")
    assert "ghost" not in blocked.text and "rl:" not in blocked.text


# ------------------------------------------- redis down ---------------------------------------


@pytest.mark.parametrize(
    "send",
    [
        lambda api: login(api, EMAIL_A1, PASSWORD),
        lambda api: refresh(api, "not-a-real-token"),
        lambda api: post_json(api, PREVIEW, {"token": TOKEN}),
        lambda api: post_json(
            api,
            ACCEPT,
            {"token": TOKEN, "full_name": "A", "password": "orange giraffe ladder 1979"},
        ),
    ],
    ids=["login", "refresh", "preview", "accept"],
)
def test_the_auth_endpoints_fail_closed_when_redis_is_down(
    api: TestClient, monkeypatch: pytest.MonkeyPatch, send: Any
) -> None:
    kill_redis(monkeypatch)
    assert error_shape(send(api)) == UNAVAILABLE


def test_a_correct_login_is_refused_not_waved_through_when_redis_is_down(
    api: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    kill_redis(monkeypatch)
    response = login(api, EMAIL_A1, PASSWORD)
    assert response.status_code == 503
    assert "access_token" not in response.text
