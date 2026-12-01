"""Shared helpers for the HTTP-level auth tests.

Cookies are sent as explicit `Cookie` headers (not through the client's jar) so a test controls
exactly which refresh token a request presents, which is what rotation and reuse tests need.
"""

import uuid
from typing import Any

from fastapi.testclient import TestClient
from httpx import Response

from scripts import seed_test_tenants as s

PASSWORD = "correct horse battery staple 42"
EMAIL_A1 = "a1-admin@example.test"
EMAIL_B1 = "b1-admin@example.test"
EMAIL_MULTI = "multi@example.test"
EMAIL_ORG_A = s.EMAIL_USER_ORG_A
EMAIL_PLATFORM = "platform-admin@example.test"
EMAIL_SUSPENDED = "suspended@example.test"

USER_PLATFORM = s.seed_id("user-platform")
USER_SUSPENDED = s.seed_id("user-suspended")

TENANT_PREFIX = "/api/v1/auth"
PLATFORM_PREFIX = "/api/v1/platform/auth"
TENANT_COOKIE = "agnohire_refresh"
PLATFORM_COOKIE = "agnohire_platform_refresh"

ALLOWED_ORIGIN = "http://localhost:5172"


def prefix(platform: bool) -> str:
    return PLATFORM_PREFIX if platform else TENANT_PREFIX


def cookie_name(platform: bool) -> str:
    return PLATFORM_COOKIE if platform else TENANT_COOKIE


def new_request_id(label: str) -> str:
    """A valid inbound X-Request-ID (8-64 chars of A-Za-z0-9-), unique per call."""
    return f"{label}-{uuid.uuid4().hex[:12]}"


def browser_headers(request_id: str | None = None) -> dict[str, str]:
    headers = {"Origin": ALLOWED_ORIGIN, "X-Requested-With": "agnohire"}
    if request_id:
        headers["X-Request-ID"] = request_id
    return headers


def bearer(access_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {access_token}"}


def login(
    api: TestClient,
    email: str,
    password: str = PASSWORD,
    *,
    platform: bool = False,
    request_id: str | None = None,
    headers: dict[str, str] | None = None,
) -> Response:
    api.cookies.clear()
    response: Response = api.post(
        f"{prefix(platform)}/login",
        json={"email": email, "password": password},
        headers=headers if headers is not None else browser_headers(request_id),
    )
    return response


def refresh_cookie_value(response: Response, platform: bool = False) -> str:
    """The refresh token set by `response` (read from Set-Cookie, never from the body)."""
    wanted = f"{cookie_name(platform)}="
    for header in response.headers.get_list("set-cookie"):
        if header.startswith(wanted):
            return header[len(wanted) :].split(";", 1)[0]
    raise AssertionError("response did not set a refresh cookie")


def refresh(
    api: TestClient,
    raw_token: str | None,
    *,
    platform: bool = False,
    request_id: str | None = None,
    cookie: str | None = None,
) -> Response:
    api.cookies.clear()
    headers = browser_headers(request_id)
    name = cookie or cookie_name(platform)
    if raw_token is not None:
        headers["Cookie"] = f"{name}={raw_token}"
    response: Response = api.post(f"{prefix(platform)}/refresh", headers=headers)
    return response


def logout(
    api: TestClient,
    raw_token: str | None,
    *,
    platform: bool = False,
    request_id: str | None = None,
) -> Response:
    api.cookies.clear()
    headers = browser_headers(request_id)
    if raw_token is not None:
        headers["Cookie"] = f"{cookie_name(platform)}={raw_token}"
    response: Response = api.post(f"{prefix(platform)}/logout", headers=headers)
    return response


def get(api: TestClient, path: str, access_token: str | None = None, **params: Any) -> Response:
    api.cookies.clear()
    headers = bearer(access_token) if access_token else {}
    response: Response = api.get(path, headers=headers, params=params or None)
    return response


def error_shape(response: Response) -> tuple[int, str, str]:
    """(status, code, message): what a client can observe, ignoring the per-request id."""
    body = response.json()
    assert body["success"] is False
    return response.status_code, body["error"]["code"], body["message"]
