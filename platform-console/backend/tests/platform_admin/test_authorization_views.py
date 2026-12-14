"""The permission catalog and the authorization history (read-only, slice 3)."""

import uuid
from typing import Any

import psycopg
import pytest
from fastapi.testclient import TestClient

from tests.auth.helpers import error_shape, new_request_id
from tests.platform_admin.conftest import RoleFactory
from tests.platform_admin.helpers import (
    PERMISSION_DENIED,
    ROLES,
    call,
    data_of,
    new_key,
    owner,
    with_permissions,
)

PERMISSIONS = "/api/v1/platform/permissions"
HISTORY = "/api/v1/platform/authorization-history"
NOT_AUTHENTICATED = (401, "NOT_AUTHENTICATED", "Authentication required")
PERMISSION_KEYS = {"id", "code", "description", "resource", "action"}
HISTORY_KEYS = {
    "id",
    "occurred_at",
    "action",
    "resource_type",
    "resource_id",
    "actor_user_id",
    "actor_name",
    "reason",
    "before_values",
    "after_values",
    "request_id",
}


# ---------------------------------------------- catalog ----------------------------------------


@pytest.mark.parametrize("path", [PERMISSIONS, HISTORY])
def test_both_views_need_authentication(api: TestClient, path: str) -> None:
    assert error_shape(call(api, "GET", path, None)) == NOT_AUTHENTICATED


def test_catalog_needs_role_view_all(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str, make_role: RoleFactory
) -> None:
    nobody = with_permissions(api, db_admin, password_hash, make_role, "user.view_all")
    assert error_shape(call(api, "GET", PERMISSIONS, nobody.token)) == PERMISSION_DENIED
    viewer = with_permissions(api, db_admin, password_hash, make_role, "role.view_all")
    assert call(api, "GET", PERMISSIONS, viewer.token).status_code == 200


def test_catalog_lists_codes_split_into_resource_and_action(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    response = call(api, "GET", PERMISSIONS, boss.token, params={"page_size": 100})
    items = data_of(response)
    assert all(set(item) == PERMISSION_KEYS for item in items)
    by_code = {item["code"]: item for item in items}
    assert by_code["role.view_all"]["resource"] == "role"
    assert by_code["role.view_all"]["action"] == "view_all"
    assert by_code["role_assignment.create"]["resource"] == "role_assignment"
    assert "dashboard.view" in by_code
    total = db_admin.execute("SELECT count(*) FROM permissions").fetchone()
    assert total is not None and response.json()["meta"]["total"] == total[0]
    # Ordered by the database's own collation for codes (not Python's byte order).
    in_db_order = [r[0] for r in db_admin.execute("SELECT code FROM permissions ORDER BY code")]
    assert [item["code"] for item in items] == in_db_order


def test_catalog_filters_sorts_and_paginates(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    only_roles = data_of(
        call(api, "GET", PERMISSIONS, boss.token, params={"resource": "role", "page_size": 100})
    )
    assert only_roles and {item["resource"] for item in only_roles} == {"role"}
    none = call(api, "GET", PERMISSIONS, boss.token, params={"resource": "no_such_resource"})
    assert data_of(none) == []
    descending = data_of(
        call(api, "GET", PERMISSIONS, boss.token, params={"sort_order": "desc", "page_size": 100})
    )
    in_db_order_desc = [
        r[0] for r in db_admin.execute("SELECT code FROM permissions ORDER BY code DESC")
    ]
    assert [item["code"] for item in descending] == in_db_order_desc
    by_resource = data_of(
        call(api, "GET", PERMISSIONS, boss.token, params={"sort_by": "resource", "page_size": 100})
    )
    resources = [item["resource"] for item in by_resource]
    assert resources == sorted(resources)
    first = call(api, "GET", PERMISSIONS, boss.token, params={"page": 1, "page_size": 5})
    second = call(api, "GET", PERMISSIONS, boss.token, params={"page": 2, "page_size": 5})
    assert len(data_of(first)) == 5 and first.json()["meta"]["page_size"] == 5
    assert {i["code"] for i in data_of(first)}.isdisjoint({i["code"] for i in data_of(second)})
    for params, code in (
        ({"sort_by": "description"}, "INVALID_SORT_FIELD"),
        ({"sort_order": "up"}, "INVALID_SORT_ORDER"),
        ({"page_size": 5000}, "VALIDATION_ERROR"),
        ({"page": 0}, "VALIDATION_ERROR"),
    ):
        assert error_shape(call(api, "GET", PERMISSIONS, boss.token, params=params))[1] == code


def test_catalog_search_wildcards_are_not_special(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    for resource in ("%", "_", "role%", "' OR 1=1 --"):
        response = call(api, "GET", PERMISSIONS, boss.token, params={"resource": resource})
        assert data_of(response) == [], resource


# --------------------------------------------- history -----------------------------------------


def make_events(api: TestClient, boss: Any) -> tuple[str, str]:
    """Create and delete a role: two audited requests. Returns (role id, delete request id)."""
    created = call(
        api,
        "POST",
        ROLES,
        boss.token,
        json={"code": f"apit_{uuid.uuid4().hex[:10]}", "name": "History", "permission_codes": []},
        key=new_key(),
        request_id=new_request_id("hcreate"),
    )
    role_id = data_of(created)["id"]
    delete_id = new_request_id("hdelete")
    deleted = call(api, "DELETE", f"{ROLES}/{role_id}", boss.token, request_id=delete_id)
    assert deleted.status_code == 200
    return role_id, delete_id


def test_history_needs_audit_event_view_all(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str, make_role: RoleFactory
) -> None:
    nobody = with_permissions(api, db_admin, password_hash, make_role, "role.view_all")
    assert error_shape(call(api, "GET", HISTORY, nobody.token)) == PERMISSION_DENIED
    auditor = with_permissions(api, db_admin, password_hash, make_role, "audit_event.view_all")
    assert call(api, "GET", HISTORY, auditor.token).status_code == 200


def test_history_shows_authorization_events_with_the_actor_name_only_from_the_account(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    db_admin.execute("UPDATE users SET full_name = 'Avery Admin' WHERE id = %s", (boss.user_id,))
    role_id, delete_request = make_events(api, boss)
    response = call(api, "GET", HISTORY, boss.token, params={"resource_id": role_id})
    items = data_of(response)
    assert [item["action"] for item in items] == ["role.deleted", "role.created"]  # newest first
    assert all(set(item) == HISTORY_KEYS for item in items)
    deleted = items[0]
    assert deleted["actor_user_id"] == str(boss.user_id)
    assert deleted["actor_name"] == "Avery Admin"
    assert deleted["request_id"] == delete_request and deleted["resource_type"] == "role"
    assert deleted["after_values"] == {"scope": "platform"}
    # The name is joined at read time; the stored audit rows carry no personal data.
    stored = db_admin.execute(
        "SELECT coalesce(before_values::text, '') || coalesce(after_values::text, '')"
        " || coalesce(reason, '')"
        " FROM audit_events WHERE resource_id = %s",
        (role_id,),
    ).fetchall()
    assert stored and all("Avery" not in row[0] and "@" not in row[0] for row in stored)
    assert "ip_address" not in response.text


def test_history_never_returns_other_kinds_of_events(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    org = db_admin.execute(
        "INSERT INTO organizations (name, code, type, billing_currency) VALUES ('History', %s, 'T', 'USD') RETURNING id",
        (f"H-{uuid.uuid4().hex[:10].upper()}",),
    ).fetchone()
    assert org is not None
    resource = uuid.uuid4()
    insert = (
        "INSERT INTO audit_events (action, resource_type, resource_id, organization_id)"
        " VALUES (%s, 'thing', %s, %s)"
    )
    db_admin.execute(insert, ("role.created", resource, None))  # platform event: listed
    db_admin.execute(insert, ("role.created", resource, org[0]))  # tenant event: never listed
    db_admin.execute(insert, ("login.succeeded", resource, None))  # not an authorization action
    db_admin.execute(insert, ("workspace.created", resource, None))  # likewise

    listed = data_of(call(api, "GET", HISTORY, boss.token, params={"resource_id": str(resource)}))
    assert [item["action"] for item in listed] == ["role.created"]
    assert (
        call(api, "GET", HISTORY, boss.token, params={"resource_id": str(resource)}).json()["meta"][
            "total"
        ]
        == 1
    )


def test_history_filters(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    role_id, _ = make_events(api, boss)
    by_action = data_of(
        call(
            api,
            "GET",
            HISTORY,
            boss.token,
            params={"action": "role.created", "resource_id": role_id},
        )
    )
    assert [item["action"] for item in by_action] == ["role.created"]
    by_actor = data_of(
        call(
            api,
            "GET",
            HISTORY,
            boss.token,
            params={"actor_user_id": str(boss.user_id), "page_size": 100},
        )
    )
    assert by_actor and {item["actor_user_id"] for item in by_actor} == {str(boss.user_id)}
    stranger = call(api, "GET", HISTORY, boss.token, params={"actor_user_id": str(uuid.uuid4())})
    assert data_of(stranger) == []
    future = call(api, "GET", HISTORY, boss.token, params={"occurred_from": "2999-01-01T00:00:00Z"})
    assert data_of(future) == []
    past = call(api, "GET", HISTORY, boss.token, params={"occurred_to": "2000-01-01T00:00:00Z"})
    assert data_of(past) == []
    window = call(
        api,
        "GET",
        HISTORY,
        boss.token,
        params={
            "resource_id": role_id,
            "occurred_from": "2000-01-01T00:00:00Z",
            "occurred_to": "2999-01-01T00:00:00Z",
        },
    )
    assert len(data_of(window)) == 2


def test_history_sorts_and_paginates(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    role_id, _ = make_events(api, boss)
    params: dict[str, Any] = {"resource_id": role_id}
    ascending = data_of(
        call(api, "GET", HISTORY, boss.token, params={**params, "sort_order": "asc"})
    )
    assert [i["action"] for i in ascending] == ["role.created", "role.deleted"]
    first = call(api, "GET", HISTORY, boss.token, params={**params, "page_size": 1})
    assert len(data_of(first)) == 1
    meta = first.json()["meta"]
    assert meta["total"] == 2 and meta["total_pages"] == 2


def test_history_validation(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    for params, code in (
        ({"action": "user.login"}, "INVALID_FILTER_VALUE"),  # only authorization actions
        ({"action": "workspace.created"}, "INVALID_FILTER_VALUE"),
        ({"sort_by": "action"}, "INVALID_SORT_FIELD"),
        ({"sort_order": "up"}, "INVALID_SORT_ORDER"),
        ({"actor_user_id": "nope"}, "VALIDATION_ERROR"),
        ({"resource_id": "nope"}, "VALIDATION_ERROR"),
        ({"occurred_from": "yesterday"}, "VALIDATION_ERROR"),
        (
            {"occurred_from": "2030-01-01T00:00:00Z", "occurred_to": "2020-01-01T00:00:00Z"},
            "INVALID_FILTER_VALUE",
        ),
        ({"page_size": 5000}, "VALIDATION_ERROR"),
    ):
        assert error_shape(call(api, "GET", HISTORY, boss.token, params=params))[1] == code, params
