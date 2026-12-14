"""Step 4 over real HTTP, as the restricted roles: who may act in which workspace.

Seeded world: users A1, A2, B1 each belong to their own workspace (A1 and A2 share organization A,
B1 is in organization B), `multi` belongs to A1 and A2, and `org_a` is an ORGANIZATION member of A
with no workspace membership at all.
"""

import uuid
from collections.abc import Callable
from typing import Any

import psycopg
import pytest
from fastapi.testclient import TestClient
from httpx import Response
from sqlalchemy import event

from app.database.session import get_engine
from scripts import seed_test_tenants as s
from tests.auth.helpers import EMAIL_PLATFORM, bearer, error_shape
from tests.auth.test_platform_actor import platform_token
from tests.tenancy.conftest import (
    ACCESS,
    DENIED,
    ORG_OF,
    PING,
)

TokenFor = Callable[[uuid.UUID], str]

MEMBERS: dict[uuid.UUID, set[uuid.UUID]] = {
    s.USER_A1: {s.WS_A1},
    s.USER_A2: {s.WS_A2},
    s.USER_B1: {s.WS_B1},
    s.USER_MULTI: {s.WS_A1, s.WS_A2},
    s.USER_ORG_A: set(),
}
NAMES = {
    s.USER_A1: "A1",
    s.USER_A2: "A2",
    s.USER_B1: "B1",
    s.USER_MULTI: "multi",
    s.USER_ORG_A: "org-a",
}
WS_NAMES = {s.WS_A1: "ws-A1", s.WS_A2: "ws-A2", s.WS_B1: "ws-B1"}
MATRIX = [
    pytest.param(user, ws, id=f"{NAMES[user]}-on-{WS_NAMES[ws]}")
    for user in MEMBERS
    for ws in (s.WS_A1, s.WS_A2, s.WS_B1)
]


def call(api: TestClient, token: str | None, path: str, **kwargs: Any) -> Response:
    api.cookies.clear()
    headers = bearer(token) if token else {}
    response: Response = api.get(path, headers=headers, **kwargs)
    return response


# ------------------------------------------ the matrix ----------------------------------------


@pytest.mark.parametrize(("user", "workspace"), MATRIX)
def test_the_membership_matrix(
    tenant_api: TestClient, token_for: TokenFor, user: uuid.UUID, workspace: uuid.UUID
) -> None:
    response = call(tenant_api, token_for(user), ACCESS.format(workspace))
    if workspace in MEMBERS[user]:
        assert response.status_code == 200, response.text
        data = response.json()["data"]
        assert data["workspace_id"] == str(workspace)
        # The organization comes from the database row, whatever the client believes.
        assert data["organization_id"] == str(ORG_OF[workspace])
        assert data["permissions"] == ["courses.view"]
    else:
        assert error_shape(response) == DENIED


def test_a_workspace_that_does_not_exist_is_denied(
    tenant_api: TestClient, token_for: TokenFor
) -> None:
    response = call(tenant_api, token_for(s.USER_A1), ACCESS.format(uuid.uuid4()))
    assert error_shape(response) == DENIED


def test_a_malformed_workspace_id_is_a_validation_error_not_a_tenant_hint(
    tenant_api: TestClient, token_for: TokenFor
) -> None:
    response = call(tenant_api, token_for(s.USER_A1), "/api/v1/workspaces/not-a-uuid/access")
    assert response.status_code == 422


def test_organization_only_membership_opens_no_workspace_of_its_organization(
    tenant_api: TestClient, token_for: TokenFor, db_admin: "psycopg.Connection[Any]"
) -> None:
    token = token_for(s.USER_ORG_A)
    row = db_admin.execute(
        "SELECT status FROM organization_memberships WHERE user_id = %s AND organization_id = %s",
        (s.USER_ORG_A, s.ORG_A),
    ).fetchone()
    assert row == ("ACTIVE",)  # a real, active organization membership...
    for workspace in (s.WS_A1, s.WS_A2):  # ...that opens nothing
        assert error_shape(call(tenant_api, token, ACCESS.format(workspace))) == DENIED


def test_grants_do_not_bleed_between_a_users_workspaces(
    tenant_api: TestClient, token_for: TokenFor, db_admin: "psycopg.Connection[Any]"
) -> None:
    db_admin.execute(
        "INSERT INTO role_permissions (role_id, permission_id) VALUES (%s, %s)",
        (s.ROLE_A2, s.PERM_EDIT),
    )
    token = token_for(s.USER_MULTI)
    in_a1 = call(tenant_api, token, ACCESS.format(s.WS_A1)).json()["data"]["permissions"]
    in_a2 = call(tenant_api, token, ACCESS.format(s.WS_A2)).json()["data"]["permissions"]
    assert in_a1 == ["courses.view"]
    assert in_a2 == ["courses.edit", "courses.view"]


# --------------------------------- state: suspended and removed -------------------------------


@pytest.mark.parametrize("status", ["SUSPENDED", "INACTIVE"])
def test_a_workspace_that_is_not_active_is_denied_even_to_its_members(
    tenant_api: TestClient, token_for: TokenFor, db_admin: "psycopg.Connection[Any]", status: str
) -> None:
    token = token_for(s.USER_A1)
    assert call(tenant_api, token, ACCESS.format(s.WS_A1)).status_code == 200
    db_admin.execute("UPDATE workspaces SET status = %s WHERE id = %s", (status, s.WS_A1))
    assert error_shape(call(tenant_api, token, ACCESS.format(s.WS_A1))) == DENIED
    # The sibling workspace of the same organization is unaffected.
    assert call(tenant_api, token_for(s.USER_A2), ACCESS.format(s.WS_A2)).status_code == 200


@pytest.mark.parametrize("status", ["SUSPENDED", "INACTIVE"])
def test_an_organization_that_is_not_active_denies_all_of_its_workspaces(
    tenant_api: TestClient, token_for: TokenFor, db_admin: "psycopg.Connection[Any]", status: str
) -> None:
    db_admin.execute("UPDATE organizations SET status = %s WHERE id = %s", (status, s.ORG_A))
    for user, workspace in ((s.USER_A1, s.WS_A1), (s.USER_A2, s.WS_A2), (s.USER_MULTI, s.WS_A1)):
        assert error_shape(call(tenant_api, token_for(user), ACCESS.format(workspace))) == DENIED
    # Organization B is a different tenant and keeps working.
    assert call(tenant_api, token_for(s.USER_B1), ACCESS.format(s.WS_B1)).status_code == 200


def test_a_deleted_workspace_or_organization_is_denied(
    tenant_api: TestClient, token_for: TokenFor, db_admin: "psycopg.Connection[Any]"
) -> None:
    token = token_for(s.USER_A1)
    db_admin.execute("UPDATE workspaces SET deleted_at = now() WHERE id = %s", (s.WS_A1,))
    assert error_shape(call(tenant_api, token, ACCESS.format(s.WS_A1))) == DENIED
    db_admin.execute("UPDATE workspaces SET deleted_at = NULL WHERE id = %s", (s.WS_A1,))
    assert call(tenant_api, token, ACCESS.format(s.WS_A1)).status_code == 200
    db_admin.execute("UPDATE organizations SET deleted_at = now() WHERE id = %s", (s.ORG_A,))
    assert error_shape(call(tenant_api, token, ACCESS.format(s.WS_A1))) == DENIED


@pytest.mark.parametrize("status", ["INVITED", "SUSPENDED", "REMOVED"])
def test_a_membership_that_is_not_active_grants_nothing_on_the_next_request(
    tenant_api: TestClient, token_for: TokenFor, db_admin: "psycopg.Connection[Any]", status: str
) -> None:
    token = token_for(s.USER_A1)
    assert call(tenant_api, token, ACCESS.format(s.WS_A1)).status_code == 200
    db_admin.execute(
        "UPDATE workspace_memberships SET status = %s WHERE user_id = %s AND workspace_id = %s",
        (status, s.USER_A1, s.WS_A1),
    )
    assert error_shape(call(tenant_api, token, ACCESS.format(s.WS_A1))) == DENIED


def test_a_soft_deleted_membership_grants_nothing(
    tenant_api: TestClient, token_for: TokenFor, db_admin: "psycopg.Connection[Any]"
) -> None:
    token = token_for(s.USER_A1)
    db_admin.execute(
        "UPDATE workspace_memberships SET deleted_at = now() WHERE user_id = %s", (s.USER_A1,)
    )
    assert error_shape(call(tenant_api, token, ACCESS.format(s.WS_A1))) == DENIED


def test_an_access_token_with_a_suspended_account_is_refused_before_any_workspace_check(
    tenant_api: TestClient, token_for: TokenFor, db_admin: "psycopg.Connection[Any]"
) -> None:
    token = token_for(s.USER_A1)
    db_admin.execute("UPDATE users SET status = 'SUSPENDED' WHERE id = %s", (s.USER_A1,))
    assert error_shape(call(tenant_api, token, ACCESS.format(s.WS_A1))) == (
        401,
        "NOT_AUTHENTICATED",
        "Authentication required",
    )


# -------------------------------- no oracle: identical responses ------------------------------


def observable(response: Response) -> tuple[int, dict[str, Any], dict[str, str]]:
    """Everything a client can see, minus the per-request id."""
    body = response.json()
    body["meta"].pop("request_id", None)
    headers = {k: v for k, v in response.headers.items() if k not in {"x-request-id", "date"}}
    return response.status_code, body, headers


def test_every_refusal_looks_exactly_the_same(
    tenant_api: TestClient, token_for: TokenFor, db_admin: "psycopg.Connection[Any]"
) -> None:
    token = token_for(s.USER_A1)
    seen = {
        "not a member (real workspace)": observable(
            call(tenant_api, token, ACCESS.format(s.WS_B1))
        ),
        "sibling workspace": observable(call(tenant_api, token, ACCESS.format(s.WS_A2))),
        "nonexistent workspace": observable(call(tenant_api, token, ACCESS.format(uuid.uuid4()))),
        "org-only member": observable(
            call(tenant_api, token_for(s.USER_ORG_A), ACCESS.format(s.WS_A1))
        ),
    }
    db_admin.execute("UPDATE workspaces SET status = 'SUSPENDED' WHERE id = %s", (s.WS_A1,))
    seen["suspended workspace (own)"] = observable(call(tenant_api, token, ACCESS.format(s.WS_A1)))
    db_admin.execute("UPDATE workspaces SET status = 'ACTIVE' WHERE id = %s", (s.WS_A1,))
    db_admin.execute("UPDATE organizations SET status = 'SUSPENDED' WHERE id = %s", (s.ORG_A,))
    seen["suspended organization (own)"] = observable(
        call(tenant_api, token, ACCESS.format(s.WS_A1))
    )
    assert len({repr(v) for v in seen.values()}) == 1, seen
    only = next(iter(seen.values()))
    assert only[0] == 403
    assert only[1]["error"]["code"] == "WORKSPACE_ACCESS_DENIED"


class Statements:
    """Records every statement (and its parameters) the app role runs while a request is served."""

    def __init__(self) -> None:
        self.rows: list[tuple[str, Any]] = []

    def __call__(self, conn: Any, cursor: Any, statement: str, params: Any, *_: Any) -> None:
        self.rows.append((statement, params))

    @property
    def shapes(self) -> list[str]:
        return [statement for statement, _ in self.rows]


def record(api: TestClient, token: str, path: str) -> tuple[int, Statements]:
    engine = get_engine()
    recorder = Statements()
    event.listen(engine, "before_cursor_execute", recorder)
    try:
        status = call(api, token, path).status_code
    finally:
        event.remove(engine, "before_cursor_execute", recorder)
    return status, recorder


def test_every_outcome_runs_the_same_sequence_of_statements(
    tenant_api: TestClient, token_for: TokenFor, db_admin: "psycopg.Connection[Any]"
) -> None:
    """The shape of the work does not depend on the outcome, so work done reveals nothing.

    (Wall-clock time is deliberately not asserted: it would be flaky. This pins the statements.)
    """
    token = token_for(s.USER_A1)
    outcomes: dict[str, tuple[int, Statements]] = {
        "member": record(tenant_api, token, PING.format(s.WS_A1)),
        "not a member": record(tenant_api, token, PING.format(s.WS_B1)),
        "sibling": record(tenant_api, token, PING.format(s.WS_A2)),
        "nonexistent": record(tenant_api, token, PING.format(uuid.uuid4())),
        "org only": record(tenant_api, token_for(s.USER_ORG_A), PING.format(s.WS_A1)),
    }
    db_admin.execute("UPDATE workspaces SET status = 'SUSPENDED' WHERE id = %s", (s.WS_A1,))
    outcomes["suspended workspace"] = record(tenant_api, token, PING.format(s.WS_A1))
    db_admin.execute("UPDATE workspaces SET status = 'ACTIVE' WHERE id = %s", (s.WS_A1,))
    db_admin.execute("UPDATE organizations SET status = 'SUSPENDED' WHERE id = %s", (s.ORG_A,))
    outcomes["suspended organization"] = record(tenant_api, token, PING.format(s.WS_A1))

    assert outcomes["member"][0] == 200
    assert all(status == 403 for name, (status, _) in outcomes.items() if name != "member")
    reference = outcomes["member"][1].shapes
    assert len(reference) >= 6  # authentication (2) + membership (2) + state (2)
    for name, (_, recorded) in outcomes.items():
        assert recorded.shapes == reference, name


# ------------------------------------- the path id is a claim ---------------------------------


def test_the_path_id_never_selects_the_database_context(
    tenant_api: TestClient, token_for: TokenFor
) -> None:
    status, recorded = record(tenant_api, token_for(s.USER_A1), PING.format(s.WS_B1))
    assert status == 403
    for statement, params in recorded.rows:
        flat = repr(params)
        # Organization B's id never appears in anything the database was asked...
        assert str(s.ORG_B) not in flat, statement
        # ...and no context was ever set with a workspace.
        if "set_config" in statement:
            assert params["workspace_id"] == "", statement
            assert params["organization_id"] == "", statement


def test_the_organization_is_derived_from_the_database_not_from_the_request(
    tenant_api: TestClient, token_for: TokenFor
) -> None:
    status, recorded = record(tenant_api, token_for(s.USER_A1), PING.format(s.WS_A1))
    assert status == 200
    contexts = [p for stmt, p in recorded.rows if "set_config" in stmt and p["workspace_id"]]
    assert contexts == [
        {
            "organization_id": str(s.ORG_A),
            "workspace_id": str(s.WS_A1),
            "user_id": str(s.USER_A1),
        }
    ]


# ------------------------------------------- tokens -------------------------------------------


def test_no_token_or_a_bad_token_is_unauthenticated(tenant_api: TestClient) -> None:
    unauthenticated = (401, "NOT_AUTHENTICATED", "Authentication required")
    assert error_shape(call(tenant_api, None, ACCESS.format(s.WS_A1))) == unauthenticated
    assert error_shape(call(tenant_api, "garbage", ACCESS.format(s.WS_A1))) == unauthenticated


def test_a_platform_token_is_rejected_on_tenant_routes(tenant_api: TestClient) -> None:
    token = platform_token(tenant_api, EMAIL_PLATFORM)
    expected = (401, "NOT_AUTHENTICATED", "Authentication required")
    assert error_shape(call(tenant_api, token, ACCESS.format(s.WS_A1))) == expected
    assert error_shape(call(tenant_api, token, PING.format(s.WS_A1))) == expected


def test_a_tenant_token_is_still_refused_by_the_platform_surface(
    tenant_api: TestClient, token_for: TokenFor
) -> None:
    response = call(tenant_api, token_for(s.USER_A1), "/api/v1/platform/auth/me")
    assert response.status_code == 401
