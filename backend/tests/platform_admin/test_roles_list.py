"""The platform role catalog (read side): GET /api/v1/platform/roles."""

import uuid
from typing import Any

import psycopg
from fastapi.testclient import TestClient

from tests.auth.helpers import error_shape
from tests.auth.test_platform_actor import assign, make_platform_user
from tests.platform_admin.conftest import RoleFactory
from tests.platform_admin.helpers import (
    PERMISSION_DENIED,
    ROLES,
    call,
    data_of,
    owner,
    with_permissions,
)

ROLE_KEYS = {
    "id",
    "code",
    "name",
    "description",
    "is_system",
    "permission_count",
    "active_assignment_count",
    "created_at",
    "updated_at",
    "version",
}


def test_listing_needs_role_view_all(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str, make_role: RoleFactory
) -> None:
    assert error_shape(call(api, "GET", ROLES, None))[1] == "NOT_AUTHENTICATED"
    nobody = with_permissions(api, db_admin, password_hash, make_role, "user.view_all")
    assert error_shape(call(api, "GET", ROLES, nobody.token)) == PERMISSION_DENIED
    viewer = with_permissions(api, db_admin, password_hash, make_role, "role.view_all")
    assert call(api, "GET", ROLES, viewer.token).status_code == 200


def test_lists_system_and_custom_roles_with_counts(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str, make_role: RoleFactory
) -> None:
    boss = owner(api, db_admin, password_hash)
    role_id, code = make_role("user.view_all", "role.view_all")
    _, holder = make_platform_user(db_admin, password_hash)
    assignment = assign(db_admin, holder, code)
    _, expired = make_platform_user(db_admin, password_hash)
    db_admin.execute(
        "UPDATE role_assignments SET expires_at = now() - interval '1 minute' WHERE id = %s",
        (assign(db_admin, expired, code),),
    )

    response = call(api, "GET", ROLES, boss.token, params={"page_size": 100})
    items = {item["code"]: item for item in data_of(response)}
    for item in items.values():
        assert set(item) == ROLE_KEYS
    assert {"platform_owner", "platform_security_admin", "platform_auditor", code} <= set(items)
    custom = items[code]
    assert custom["id"] == str(role_id) and custom["is_system"] is False
    assert custom["permission_count"] == 2
    assert custom["active_assignment_count"] == 1  # the expired assignment is not counted
    assert custom["description"] is None
    assert items["platform_owner"]["is_system"] is True
    assert items["platform_owner"]["permission_count"] >= 69
    assert assignment  # (the live one)


def test_deleted_roles_are_not_listed(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str, make_role: RoleFactory
) -> None:
    boss = owner(api, db_admin, password_hash)
    role_id, code = make_role("user.view_all")
    db_admin.execute("UPDATE roles SET deleted_at = now() WHERE id = %s", (role_id,))
    codes = {
        i["code"] for i in data_of(call(api, "GET", ROLES, boss.token, params={"page_size": 100}))
    }
    assert code not in codes


def test_filtering_searching_and_sorting(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str, make_role: RoleFactory
) -> None:
    boss = owner(api, db_admin, password_hash)
    _, code = make_role("user.view_all")
    page = {"page_size": 100}

    custom_only = data_of(
        call(api, "GET", ROLES, boss.token, params={**page, "is_system": "false"})
    )
    assert code in {i["code"] for i in custom_only} and not any(i["is_system"] for i in custom_only)
    system_only = data_of(call(api, "GET", ROLES, boss.token, params={**page, "is_system": "true"}))
    assert all(i["is_system"] for i in system_only)

    found = data_of(call(api, "GET", ROLES, boss.token, params={**page, "q": code[:12]}))
    assert code in {i["code"] for i in found}
    assert data_of(call(api, "GET", ROLES, boss.token, params={**page, "q": "%%"})) == []
    assert (
        data_of(
            call(api, "GET", ROLES, boss.token, params={**page, "q": f"no-such-{uuid.uuid4().hex}"})
        )
        == []
    )

    ascending = [
        i["name"]
        for i in data_of(
            call(
                api,
                "GET",
                ROLES,
                boss.token,
                params={**page, "sort_by": "name", "sort_order": "asc"},
            )
        )
    ]
    descending = [
        i["name"]
        for i in data_of(
            call(
                api,
                "GET",
                ROLES,
                boss.token,
                params={**page, "sort_by": "name", "sort_order": "desc"},
            )
        )
    ]
    assert ascending == list(reversed(descending))


def test_pagination_meta_and_validation(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    first = call(api, "GET", ROLES, boss.token, params={"page": 1, "page_size": 2})
    assert len(data_of(first)) == 2
    meta = first.json()["meta"]
    assert meta["page"] == 1 and meta["page_size"] == 2 and meta["total"] >= 3
    for params, code in (
        ({"sort_by": "permission_count"}, "INVALID_SORT_FIELD"),
        ({"sort_order": "up"}, "INVALID_SORT_ORDER"),
        ({"is_system": "maybe"}, "INVALID_FILTER_VALUE"),
        ({"q": "a"}, "INVALID_FILTER_VALUE"),
        ({"page_size": 5000}, "VALIDATION_ERROR"),
    ):
        assert error_shape(call(api, "GET", ROLES, boss.token, params=params))[1] == code, params
