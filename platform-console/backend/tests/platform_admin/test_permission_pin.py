"""Every platform route needs a SPECIFIC permission, not just an active platform role.

`tests/auth/test_platform_actor.py` proves a role-less platform account is refused everywhere.
This pin proves the next layer by behaviour: an account with an ACTIVE assignment of a role that
carries NO permissions passes the actor check, so every route outside the reviewed list must still
answer with the permission refusal. A route added with only the actor dependency (or none) would
return something else and fail here. The permission dependency is also what spends the Super
Admin's rate-limit budget (`test_platform_rate_limit.py`), so this keeps both honest.
"""

import re
import uuid
from typing import Any

import psycopg
from fastapi.testclient import TestClient

from tests.auth.helpers import bearer, error_shape
from tests.auth.test_platform_actor import assign, make_platform_user, platform_token
from tests.platform_admin.conftest import RoleFactory

PERMISSION_DENIED = (403, "PERMISSION_DENIED", "You do not have permission to do this")
HTTP_METHODS = {"get", "post", "put", "patch", "delete"}

# Reviewed exceptions, each with its own protection:
#  - the auth endpoints use the platform PRINCIPAL (a live session), not a role, and are limited
#    per IP or per account (`limit_login`, `limit_cookie_endpoint`, `limit_account`);
#  - `/me` needs an active platform role (the actor) and is limited with `limit_account`.
REVIEWED = {
    ("POST", "/api/v1/platform/auth/login"),
    ("POST", "/api/v1/platform/auth/refresh"),
    ("POST", "/api/v1/platform/auth/logout"),
    ("POST", "/api/v1/platform/auth/password-reset/request-otp"),
    ("POST", "/api/v1/platform/auth/password-reset/verify"),
    ("GET", "/api/v1/platform/auth/sessions"),
    ("DELETE", "/api/v1/platform/auth/sessions/{session_id}"),
    ("GET", "/api/v1/platform/auth/me"),
}


def test_every_platform_route_outside_the_reviewed_list_requires_a_permission(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    make_role: RoleFactory,
) -> None:
    spec = api.get("/api/v1/openapi.json").json()
    routes = {
        (method.upper(), path)
        for path, item in spec["paths"].items()
        if path.startswith("/api/v1/platform/")
        for method in item
        if method in HTTP_METHODS
    }
    assert routes >= REVIEWED  # the allow-list must not go stale and hide a route
    gated = sorted(routes - REVIEWED)
    # Not vacuous: the existing invitation routes are among those checked.
    assert ("POST", "/api/v1/platform/invitations") in gated
    assert ("GET", "/api/v1/platform/invitations") in gated

    _, empty_role = make_role()  # a real, ACTIVE role that grants nothing
    email, user_id = make_platform_user(db_admin, password_hash)
    assign(db_admin, user_id, empty_role)
    token = platform_token(api, email)
    for method, path in gated:
        url = re.sub(r"\{[^}]+\}", str(uuid.uuid4()), path)
        api.cookies.clear()
        response = api.request(
            method, url, headers=bearer(token), json=None if method == "GET" else {}
        )
        assert error_shape(response) == PERMISSION_DENIED, (method, path)
