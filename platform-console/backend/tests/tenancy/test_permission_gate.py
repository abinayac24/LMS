"""The tenant permission gate: Step 3's engine on top of the verified workspace context.

`courses.view` is held by every seeded workspace role; `courses.edit` by none (the seed catalog is
tiny on purpose). Grants are loaded on every request, so each change below takes effect on the next
request with the SAME token.
"""

import uuid
from collections.abc import Callable
from typing import Any

import psycopg
import pytest
from fastapi.testclient import TestClient
from httpx import Response

from app.authorization.policy import Resource
from scripts import seed_test_tenants as s
from tests.auth.helpers import bearer, error_shape
from tests.tenancy.conftest import (
    DENIED,
    GATE_EDIT,
    GATE_VIEW,
    RECORD,
    RECORDS,
)

TokenFor = Callable[[uuid.UUID], str]
PERMISSION_DENIED = (403, "PERMISSION_DENIED", "You do not have permission to do this")


def get(api: TestClient, token: str, path: str) -> Response:
    api.cookies.clear()
    response: Response = api.get(path, headers=bearer(token))
    return response


def test_a_held_permission_passes_and_a_missing_one_is_one_uniform_403(
    tenant_api: TestClient, token_for: TokenFor
) -> None:
    token = token_for(s.USER_A1)
    assert get(tenant_api, token, GATE_VIEW.format(s.WS_A1)).status_code == 200
    denied = get(tenant_api, token, GATE_EDIT.format(s.WS_A1))
    assert error_shape(denied) == PERMISSION_DENIED
    assert "courses" not in denied.text  # never names the missing permission


def test_the_workspace_check_comes_before_the_permission_check(
    tenant_api: TestClient, token_for: TokenFor
) -> None:
    # A1 lacks courses.edit, but on B1's workspace the answer is the workspace refusal, not a
    # permission one: nothing about another tenant is learnt from the gate.
    assert error_shape(get(tenant_api, token_for(s.USER_A1), GATE_EDIT.format(s.WS_B1))) == DENIED


def test_a_permission_change_applies_on_the_next_request_with_the_same_token(
    tenant_api: TestClient, token_for: TokenFor, db_admin: "psycopg.Connection[Any]"
) -> None:
    token = token_for(s.USER_A1)
    path = GATE_EDIT.format(s.WS_A1)
    assert error_shape(get(tenant_api, token, path)) == PERMISSION_DENIED
    db_admin.execute(
        "INSERT INTO role_permissions (role_id, permission_id) VALUES (%s, %s)",
        (s.ROLE_A1, s.PERM_EDIT),
    )
    assert get(tenant_api, token, path).status_code == 200
    db_admin.execute(
        "DELETE FROM role_permissions WHERE role_id = %s AND permission_id = %s",
        (s.ROLE_A1, s.PERM_EDIT),
    )
    assert error_shape(get(tenant_api, token, path)) == PERMISSION_DENIED


def test_a_grant_in_one_workspace_is_worthless_in_another(
    tenant_api: TestClient, token_for: TokenFor, db_admin: "psycopg.Connection[Any]"
) -> None:
    # multi may edit in A2 (its role there gains the permission) but not in A1.
    db_admin.execute(
        "INSERT INTO role_permissions (role_id, permission_id) VALUES (%s, %s)",
        (s.ROLE_A2, s.PERM_EDIT),
    )
    token = token_for(s.USER_MULTI)
    assert get(tenant_api, token, GATE_EDIT.format(s.WS_A2)).status_code == 200
    assert error_shape(get(tenant_api, token, GATE_EDIT.format(s.WS_A1))) == PERMISSION_DENIED


@pytest.mark.parametrize(
    "change",
    [
        "UPDATE role_assignments SET status = 'REVOKED' WHERE id = %s",
        "UPDATE role_assignments SET status = 'SUSPENDED' WHERE id = %s",
        "UPDATE role_assignments SET expires_at = now() - interval '1 minute' WHERE id = %s",
        "UPDATE role_assignments SET deleted_at = now() WHERE id = %s",
    ],
)
def test_a_revoked_suspended_expired_or_deleted_assignment_grants_nothing(
    tenant_api: TestClient, token_for: TokenFor, db_admin: "psycopg.Connection[Any]", change: str
) -> None:
    token = token_for(s.USER_A1)
    path = GATE_VIEW.format(s.WS_A1)
    assert get(tenant_api, token, path).status_code == 200
    db_admin.execute(change, (s.ASSIGN_A1,))
    # Still a member of an active workspace (the context opens), but holding nothing.
    assert error_shape(get(tenant_api, token, path)) == PERMISSION_DENIED
    access = get(tenant_api, token, f"/api/v1/workspaces/{s.WS_A1}/access")
    assert access.status_code == 200
    assert access.json()["data"]["permissions"] == []


def test_an_allow_list_and_a_condition_are_honoured_end_to_end(
    tenant_api: TestClient, token_for: TokenFor, db_admin: "psycopg.Connection[Any]"
) -> None:
    token = token_for(s.USER_A1)
    allowed_id, other_id = uuid.uuid4(), uuid.uuid4()
    for rid in (allowed_id, other_id):
        RECORDS[rid] = Resource(
            type="courses",
            id=rid,
            organization_id=s.ORG_A,
            workspace_id=s.WS_A1,
            status="PUBLISHED",
        )
    db_admin.execute(
        "UPDATE role_assignments SET resource_ids = %s::jsonb WHERE id = %s",
        (f'{{"courses": ["{allowed_id}"]}}', s.ASSIGN_A1),
    )
    assert get(tenant_api, token, RECORD.format(s.WS_A1, allowed_id)).status_code == 200
    assert error_shape(get(tenant_api, token, RECORD.format(s.WS_A1, other_id))) == (
        PERMISSION_DENIED
    )
    # A restricted grant cannot prove a collection-level request, so the plain gate refuses it.
    assert error_shape(get(tenant_api, token, GATE_VIEW.format(s.WS_A1))) == PERMISSION_DENIED

    db_admin.execute(
        "UPDATE role_assignments SET resource_ids = '{}'::jsonb WHERE id = %s", (s.ASSIGN_A1,)
    )
    db_admin.execute(
        'UPDATE role_permissions SET conditions = \'{"status_in": ["DRAFT"]}\'::jsonb'
        " WHERE role_id = %s AND permission_id = %s",
        (s.ROLE_A1, s.PERM_VIEW),
    )
    assert error_shape(get(tenant_api, token, RECORD.format(s.WS_A1, allowed_id))) == (
        PERMISSION_DENIED
    )


def test_a_record_of_a_sibling_workspace_is_out_of_reach_even_with_a_grant_there(
    tenant_api: TestClient, token_for: TokenFor
) -> None:
    """multi holds courses.view in BOTH A1 and A2, but a request acts in one workspace only."""
    sibling, own = uuid.uuid4(), uuid.uuid4()
    RECORDS[sibling] = Resource(
        type="courses", id=sibling, organization_id=s.ORG_A, workspace_id=s.WS_A2
    )
    RECORDS[own] = Resource(type="courses", id=own, organization_id=s.ORG_A, workspace_id=s.WS_A1)
    token = token_for(s.USER_MULTI)
    assert get(tenant_api, token, RECORD.format(s.WS_A1, own)).status_code == 200
    assert error_shape(get(tenant_api, token, RECORD.format(s.WS_A1, sibling))) == (
        PERMISSION_DENIED
    )
    assert get(tenant_api, token, RECORD.format(s.WS_A2, sibling)).status_code == 200


def test_a_record_of_another_organization_or_without_ids_is_refused(
    tenant_api: TestClient, token_for: TokenFor
) -> None:
    foreign, unscoped, org_level = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    RECORDS[foreign] = Resource(
        type="courses", id=foreign, organization_id=s.ORG_B, workspace_id=s.WS_B1
    )
    RECORDS[unscoped] = Resource(type="courses", id=unscoped)
    RECORDS[org_level] = Resource(type="courses", id=org_level, organization_id=s.ORG_A)
    token = token_for(s.USER_A1)
    for rid in (foreign, unscoped, org_level):
        assert error_shape(get(tenant_api, token, RECORD.format(s.WS_A1, rid))) == (
            PERMISSION_DENIED
        )


def test_a_record_of_the_wrong_type_is_refused(tenant_api: TestClient, token_for: TokenFor) -> None:
    rid = uuid.uuid4()
    RECORDS[rid] = Resource(
        type="institution", id=rid, organization_id=s.ORG_A, workspace_id=s.WS_A1
    )
    assert error_shape(get(tenant_api, token_for(s.USER_A1), RECORD.format(s.WS_A1, rid))) == (
        PERMISSION_DENIED
    )
