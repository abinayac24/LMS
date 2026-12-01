"""The access-token + live-session check, `me`, and the published API description."""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import psycopg
from fastapi.testclient import TestClient

from app.auth.tokens import create_access_token
from scripts import seed_test_tenants as s
from tests.auth.helpers import (
    EMAIL_A1,
    EMAIL_B1,
    EMAIL_MULTI,
    EMAIL_ORG_A,
    EMAIL_PLATFORM,
    USER_PLATFORM,
    bearer,
    error_shape,
    get,
    login,
)

NOT_AUTHENTICATED = (401, "NOT_AUTHENTICATED", "Authentication required")
ME, PLATFORM_ME = "/api/v1/auth/me", "/api/v1/platform/auth/me"


def access_for(api: TestClient, email: str, **kwargs: Any) -> tuple[str, str]:
    data = login(api, email, **kwargs).json()["data"]
    return data["access_token"], data["session_id"]


# -------------------------------------- who is calling ----------------------------------------


def test_requests_without_a_valid_bearer_token_are_all_refused_identically(
    api: TestClient,
) -> None:
    api.cookies.clear()
    valid, _sid = access_for(api, EMAIL_A1)
    api.cookies.clear()
    attempts = [
        api.get(ME),
        api.get(ME, headers={"Authorization": "Basic YTpi"}),
        api.get(ME, headers={"Authorization": "Bearer"}),
        api.get(ME, headers={"Authorization": "Bearer garbage"}),
        api.get(ME, headers={"Authorization": "Bearer " + valid + "x"}),
        api.get(ME, headers={"Authorization": valid}),  # no scheme
    ]
    assert {error_shape(r) for r in attempts} == {NOT_AUTHENTICATED}


def test_an_expired_access_token_is_refused(api: TestClient) -> None:
    _valid, session_id = access_for(api, EMAIL_A1)
    expired, _ = create_access_token(
        user_id=s.USER_A1,
        session_id=uuid.UUID(session_id),
        audience="tenant",
        now=datetime.now(UTC) - timedelta(hours=1),
    )
    assert error_shape(get(api, ME, expired)) == NOT_AUTHENTICATED


def test_a_validly_signed_token_for_a_session_that_does_not_exist_is_refused(
    api: TestClient,
) -> None:
    token, _ = create_access_token(user_id=s.USER_A1, session_id=uuid.uuid4(), audience="tenant")
    assert error_shape(get(api, ME, token)) == NOT_AUTHENTICATED


def test_a_token_cannot_be_used_with_another_users_session(api: TestClient) -> None:
    _a1, a1_session = access_for(api, EMAIL_A1)
    forged, _ = create_access_token(
        user_id=s.USER_B1, session_id=uuid.UUID(a1_session), audience="tenant"
    )
    # B1 cannot see A1's session row (RLS), so the pairing does not resolve.
    assert error_shape(get(api, ME, forged)) == NOT_AUTHENTICATED


def test_a_suspended_account_loses_access_immediately(
    api: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    token, _sid = access_for(api, EMAIL_A1)
    assert get(api, ME, token).status_code == 200
    db_admin.execute("UPDATE users SET status = 'SUSPENDED' WHERE id = %s", (s.USER_A1,))
    assert error_shape(get(api, ME, token)) == NOT_AUTHENTICATED


def test_a_revoked_session_loses_access_immediately(
    api: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    token, session_id = access_for(api, EMAIL_A1)
    db_admin.execute(
        "UPDATE auth_sessions SET revoked_at = now(), revoked_reason = 'admin_revoked' WHERE id = %s",
        (session_id,),
    )
    assert error_shape(get(api, ME, token)) == NOT_AUTHENTICATED


def test_tenant_and_platform_tokens_are_not_interchangeable(api: TestClient) -> None:
    tenant, _ = access_for(api, EMAIL_A1)
    platform, _ = access_for(api, EMAIL_PLATFORM, platform=True)
    assert error_shape(get(api, PLATFORM_ME, tenant)) == NOT_AUTHENTICATED
    assert error_shape(get(api, ME, platform)) == NOT_AUTHENTICATED
    assert get(api, ME, tenant).status_code == 200
    assert get(api, PLATFORM_ME, platform).status_code == 200


def test_authentication_errors_use_the_standard_error_envelope(api: TestClient) -> None:
    api.cookies.clear()
    response = api.get(ME)
    body = response.json()
    assert body["success"] is False and body["error"] == {
        "code": "NOT_AUTHENTICATED",
        "details": [],
    }
    assert body["meta"]["request_id"] == response.headers["X-Request-ID"]


# ------------------------------------------- me -----------------------------------------------


def test_me_returns_identity_and_memberships_for_a_workspace_member(api: TestClient) -> None:
    token, _ = access_for(api, EMAIL_A1)
    body = get(api, ME, token).json()
    assert body["success"] is True
    data = body["data"]
    assert data["user_id"] == str(s.USER_A1) and data["email"] == EMAIL_A1
    assert data["account_type"] == "TENANT"
    assert data["workspaces"] == [{"organization_id": str(s.ORG_A), "workspace_id": str(s.WS_A1)}]
    assert data["organizations"] == []  # organization membership is separate and not implied


def test_me_lists_every_workspace_of_a_multi_workspace_user_and_only_theirs(
    api: TestClient,
) -> None:
    token, _ = access_for(api, EMAIL_MULTI)
    workspaces = {w["workspace_id"] for w in get(api, ME, token).json()["data"]["workspaces"]}
    assert workspaces == {str(s.WS_A1), str(s.WS_A2)}
    b1_token, _ = access_for(api, EMAIL_B1)
    b1 = get(api, ME, b1_token).json()["data"]
    assert [w["workspace_id"] for w in b1["workspaces"]] == [str(s.WS_B1)]
    assert b1["organizations"] == [str(s.ORG_B)]


def test_an_organization_member_without_a_workspace_membership_sees_no_workspaces(
    api: TestClient,
) -> None:
    token, _ = access_for(api, EMAIL_ORG_A)
    data = get(api, ME, token).json()["data"]
    assert data["organizations"] == [str(s.ORG_A)] and data["workspaces"] == []


def test_a_platform_account_has_no_memberships(api: TestClient) -> None:
    token, _ = access_for(api, EMAIL_PLATFORM, platform=True)
    data = get(api, PLATFORM_ME, token).json()["data"]
    assert data["user_id"] == str(USER_PLATFORM) and data["account_type"] == "PLATFORM"
    assert data["organizations"] == [] and data["workspaces"] == []


def test_me_never_exposes_credentials(api: TestClient) -> None:
    token, _ = access_for(api, EMAIL_A1)
    text = get(api, ME, token).text.lower()
    assert "password" not in text and "argon2" not in text and "hash" not in text


def test_the_request_cannot_choose_whose_data_me_returns(api: TestClient) -> None:
    a1, _ = access_for(api, EMAIL_A1)
    api.cookies.clear()
    response = api.get(
        ME,
        params={"user_id": str(s.USER_B1), "organization_id": str(s.ORG_B)},
        headers={**bearer(a1), "X-User-Id": str(s.USER_B1), "X-Workspace-Id": str(s.WS_B1)},
    )
    assert response.json()["data"]["user_id"] == str(s.USER_A1)


# ------------------------------------------ OpenAPI -------------------------------------------


def test_every_auth_route_is_documented_with_the_right_security(api: TestClient) -> None:
    spec = api.get("/api/v1/openapi.json").json()
    for surface, scheme in (("/auth", "TenantBearer"), ("/platform/auth", "PlatformBearer")):
        for path, method in (
            ("/login", "post"),
            ("/refresh", "post"),
            ("/logout", "post"),
            ("/me", "get"),
            ("/sessions", "get"),
            ("/sessions/{session_id}", "delete"),
        ):
            operation = spec["paths"][f"/api/v1{surface}{path}"][method]
            secured = path in ("/me", "/sessions", "/sessions/{session_id}")
            assert bool(operation.get("security")) is secured, (surface, path)
            if secured:
                assert operation["security"] == [{scheme: []}]
    assert set(spec["components"]["securitySchemes"]) >= {"TenantBearer", "PlatformBearer"}
    ids = [op["operationId"] for item in spec["paths"].values() for op in item.values()]
    assert len(ids) == len(set(ids))
