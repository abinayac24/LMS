"""A request cannot choose its own database context.

The context (`app.user_id`, `app.organization_id`, `app.workspace_id`) is built from the verified
token and the database's own membership row. The routes under test DECLARE parameters named
`user_id` / `organization_id` and a body with all three ids, so the attack surface is real; each
probe sends another tenant's ids through every channel and the context must not move.
"""

import uuid
from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient

from scripts import seed_test_tenants as s
from tests.auth.helpers import bearer
from tests.tenancy.conftest import ECHO, OTHER

TokenFor = Callable[[uuid.UUID], str]

FOREIGN = {
    "user_id": str(s.USER_B1),
    "organization_id": str(s.ORG_B),
    "workspace_id": str(s.WS_B1),
}
FOREIGN_HEADERS = {
    "X-User-Id": str(s.USER_B1),
    "X-Organization-Id": str(s.ORG_B),
    "X-Workspace-Id": str(s.WS_B1),
    "X-Tenant-Id": str(s.ORG_B),
    "X-Forwarded-User": str(s.USER_B1),
}


def expect_a1(data: dict[str, Any]) -> None:
    """The context is user A1, organization A, workspace A1; only A1's rows are visible."""
    assert data["user_id"] == str(s.USER_A1)
    assert data["organization_id"] == str(s.ORG_A)
    assert data["workspace_id"] == str(s.WS_A1)
    assert data["institutions"] == ["Institution A1"]


def data_of(response: Any) -> dict[str, Any]:
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    return body


def test_the_baseline_context_is_the_tokens_user_and_the_proven_workspace(
    tenant_api: TestClient, token_for: TokenFor
) -> None:
    tenant_api.cookies.clear()
    response = tenant_api.get(ECHO.format(s.WS_A1), headers=bearer(token_for(s.USER_A1)))
    expect_a1(data_of(response))


def test_headers_cannot_override_the_context(tenant_api: TestClient, token_for: TokenFor) -> None:
    tenant_api.cookies.clear()
    headers = {**bearer(token_for(s.USER_A1)), **FOREIGN_HEADERS}
    expect_a1(data_of(tenant_api.get(ECHO.format(s.WS_A1), headers=headers)))


def test_the_query_string_cannot_override_the_context(
    tenant_api: TestClient, token_for: TokenFor
) -> None:
    tenant_api.cookies.clear()
    response = tenant_api.get(
        ECHO.format(s.WS_A1), headers=bearer(token_for(s.USER_A1)), params=FOREIGN
    )
    expect_a1(data_of(response))


def test_the_json_body_cannot_override_the_context(
    tenant_api: TestClient, token_for: TokenFor
) -> None:
    tenant_api.cookies.clear()
    response = tenant_api.post(
        ECHO.format(s.WS_A1), headers=bearer(token_for(s.USER_A1)), json=FOREIGN
    )
    expect_a1(data_of(response))


def test_another_path_segment_cannot_override_the_context(
    tenant_api: TestClient, token_for: TokenFor
) -> None:
    tenant_api.cookies.clear()
    response = tenant_api.get(OTHER.format(s.WS_A1, s.WS_B1), headers=bearer(token_for(s.USER_A1)))
    expect_a1(data_of(response))


def test_every_channel_at_once_still_changes_nothing(
    tenant_api: TestClient, token_for: TokenFor
) -> None:
    tenant_api.cookies.clear()
    headers = {**bearer(token_for(s.USER_A1)), **FOREIGN_HEADERS}
    expect_a1(data_of(tenant_api.get(ECHO.format(s.WS_A1), headers=headers, params=FOREIGN)))
    expect_a1(data_of(tenant_api.post(ECHO.format(s.WS_A1), headers=headers, json=FOREIGN)))


@pytest.mark.parametrize("channel", ["headers", "query", "body"])
def test_foreign_ids_never_open_a_foreign_workspace(
    tenant_api: TestClient, token_for: TokenFor, channel: str
) -> None:
    """Aiming the PATH at B1 while claiming to be B1's user elsewhere is still just A1 on B1."""
    tenant_api.cookies.clear()
    headers = bearer(token_for(s.USER_A1))
    path = ECHO.format(s.WS_B1)
    if channel == "headers":
        response = tenant_api.get(path, headers={**headers, **FOREIGN_HEADERS})
    elif channel == "query":
        response = tenant_api.get(path, headers=headers, params=FOREIGN)
    else:
        response = tenant_api.post(path, headers=headers, json=FOREIGN)
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "WORKSPACE_ACCESS_DENIED"
    assert "Institution B1" not in response.text


def test_the_users_context_comes_from_the_token_for_each_user(
    tenant_api: TestClient, token_for: TokenFor
) -> None:
    for user, workspace, org, institution in (
        (s.USER_A2, s.WS_A2, s.ORG_A, "Institution A2"),
        (s.USER_B1, s.WS_B1, s.ORG_B, "Institution B1"),
    ):
        tenant_api.cookies.clear()
        response = tenant_api.get(
            ECHO.format(workspace), headers={**bearer(token_for(user)), **FOREIGN_HEADERS}
        )
        data = data_of(response)
        assert data["user_id"] == str(user)
        assert data["organization_id"] == str(org)
        assert data["workspace_id"] == str(workspace)
        assert data["institutions"] == [institution]
