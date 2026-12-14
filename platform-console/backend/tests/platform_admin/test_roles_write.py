"""Creating, editing and deleting custom platform roles over real HTTP (slice 3).

Every endpoint: authentication, permission allowed and denied, validation, version conflicts,
idempotency, audit without personal data, and the escalation rules (hold what you grant, nobody
edits a role they hold, system roles are read-only, a role in use stays, full authority survives).
"""

import uuid
from collections.abc import Iterator
from typing import Any

import psycopg
import pytest
from fastapi.testclient import TestClient

from app.authorization.escalation import MANAGEMENT_PERMISSIONS
from tests.auth.helpers import error_shape, new_request_id
from tests.auth.test_platform_actor import assign, make_platform_user, platform_token
from tests.platform_admin.conftest import RoleFactory
from tests.platform_admin.helpers import (
    ESCALATION_DENIED,
    PERMISSION_DENIED,
    ROLES,
    Admin,
    audit_rows,
    call,
    data_of,
    new_key,
    owner,
    with_permissions,
)

NOT_AUTHENTICATED = (401, "NOT_AUTHENTICATED", "Authentication required")
DETAIL_KEYS = {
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
    "permissions",
}
PREFIX = "apit_"


@pytest.fixture(autouse=True)
def remove_api_roles(db_admin: "psycopg.Connection[Any]") -> Iterator[None]:
    """Roles made through the API are not in the factory's list; remove them after each test."""
    yield
    where = "(SELECT id FROM roles WHERE code LIKE 'apit\\_%')"
    db_admin.execute(f"DELETE FROM invitations WHERE role_id IN {where}")
    db_admin.execute(f"DELETE FROM role_assignments WHERE role_id IN {where}")
    db_admin.execute(f"DELETE FROM role_permissions WHERE role_id IN {where}")
    db_admin.execute("DELETE FROM roles WHERE code LIKE 'apit\\_%'")


def new_code() -> str:
    return f"{PREFIX}{uuid.uuid4().hex[:10]}"


def create(
    api: TestClient,
    admin: Admin,
    *permissions: str,
    code: str | None = None,
    key: str | None = None,
    request_id: str | None = None,
    **extra: Any,
) -> Any:
    body = {
        "code": code or new_code(),
        "name": "Support lead",
        "permission_codes": list(permissions),
        **extra,
    }
    return call(
        api, "POST", ROLES, admin.token, json=body, key=key or new_key(), request_id=request_id
    )


def permissions_of(conn: "psycopg.Connection[Any]", role_id: str) -> set[str]:
    rows = conn.execute(
        "SELECT p.code FROM role_permissions rp JOIN permissions p ON p.id = rp.permission_id"
        " WHERE rp.role_id = %s",
        (role_id,),
    ).fetchall()
    return {row[0] for row in rows}


def role_row(conn: "psycopg.Connection[Any]", role_id: str) -> tuple[Any, ...]:
    row = conn.execute(
        "SELECT name, description, version, deleted_at FROM roles WHERE id = %s", (role_id,)
    ).fetchone()
    assert row is not None
    return tuple(row)


def holder_of(
    conn: "psycopg.Connection[Any]", password_hash: str, role_id: uuid.UUID | str
) -> uuid.UUID:
    _, user_id = make_platform_user(conn, password_hash)
    code = conn.execute("SELECT code FROM roles WHERE id = %s", (role_id,)).fetchone()
    assert code is not None
    assign(conn, user_id, code[0])
    return user_id


# ------------------------------------------- create --------------------------------------------


def test_create_needs_authentication_and_role_create(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str, make_role: RoleFactory
) -> None:
    anonymous = call(api, "POST", ROLES, None, json={}, key=new_key())
    assert error_shape(anonymous) == NOT_AUTHENTICATED
    viewer = with_permissions(api, db_admin, password_hash, make_role, "role.view_all")
    assert error_shape(create(api, viewer, "role.view_all")) == PERMISSION_DENIED
    creator = with_permissions(
        api, db_admin, password_hash, make_role, "role.create", "role.view_all"
    )
    assert create(api, creator, "role.view_all").status_code == 201


def test_create_returns_the_role_and_audits_without_personal_data(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    request_id = new_request_id("role")
    response = create(
        api,
        boss,
        "user.view_all",
        "role.view_all",
        description="Reads accounts",
        request_id=request_id,
    )
    assert response.status_code == 201
    role = data_of(response)
    assert set(role) == DETAIL_KEYS
    assert role["permissions"] == ["role.view_all", "user.view_all"]
    assert role["permission_count"] == 2 and role["active_assignment_count"] == 0
    assert role["is_system"] is False and role["version"] == 1
    assert role["description"] == "Reads accounts" and role["name"] == "Support lead"
    assert permissions_of(db_admin, role["id"]) == {"role.view_all", "user.view_all"}

    events = audit_rows(db_admin, request_id)
    assert [e["action"] for e in events] == ["role.created"]
    event = events[0]
    assert str(event["resource_id"]) == role["id"] and event["actor_user_id"] == boss.user_id
    assert event["after_values"] == {"scope": "platform", "count": 2}
    assert event["before_values"] is None and event["reason"] is None
    assert "@" not in str(event) and "Support lead" not in str(event)


def test_create_allows_a_role_with_no_permissions(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    role = data_of(create(api, boss))
    assert role["permissions"] == [] and role["permission_count"] == 0


def test_create_validates_the_body(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    bad_bodies: list[dict[str, Any]] = [
        {"code": "Bad Code", "name": "x", "permission_codes": []},
        {"code": "x", "name": "x", "permission_codes": []},
        {"code": new_code(), "name": "   ", "permission_codes": []},
        {"code": new_code(), "name": "n" * 101, "permission_codes": []},
        {"code": new_code(), "name": "n", "description": "d" * 501, "permission_codes": []},
        {"code": new_code(), "name": "n", "permission_codes": ["NOT A CODE"]},
        {"code": new_code(), "name": "n", "permission_codes": ["user.view_all", "user.view_all"]},
        {"code": new_code(), "name": "n", "permission_codes": [], "is_system": True},
        {"code": new_code(), "name": "n"},
    ]
    for body in bad_bodies:
        response = call(api, "POST", ROLES, boss.token, json=body, key=new_key())
        assert error_shape(response)[:2] == (422, "VALIDATION_ERROR"), body


def test_create_refuses_unknown_permissions_and_a_taken_code(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    unknown = create(api, boss, "user.view_all", "nothing.exists")
    assert error_shape(unknown)[:2] == (422, "UNKNOWN_PERMISSION")
    assert unknown.json()["error"]["details"] == [
        {"field": "permission_codes", "codes": ["nothing.exists"]}
    ]
    code = new_code()
    assert create(api, boss, code=code).status_code == 201
    taken = create(api, boss, code=code)
    assert error_shape(taken)[:2] == (409, "ROLE_CODE_TAKEN")
    # A system role's code is taken too.
    assert error_shape(create(api, boss, code="platform_owner"))[:2] == (409, "ROLE_CODE_TAKEN")


def test_create_is_idempotent_and_refuses_a_reused_key(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    key, code = new_key(), new_code()
    first = create(api, boss, "user.view_all", code=code, key=key)
    again = create(api, boss, "user.view_all", code=code, key=key)
    assert first.status_code == 201 and again.status_code == 201
    assert data_of(first)["id"] == data_of(again)["id"]
    assert db_admin.execute("SELECT count(*) FROM roles WHERE code = %s", (code,)).fetchone() == (
        1,
    )
    reused = create(api, boss, "user.view_all", code=new_code(), key=key)
    assert error_shape(reused)[1] == "IDEMPOTENCY_KEY_REUSED"


def test_create_requires_a_valid_idempotency_key(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    body = {"code": new_code(), "name": "n", "permission_codes": []}
    for key in (None, "short", "has spaces in it!"):
        response = call(api, "POST", ROLES, boss.token, json=body, key=key)
        assert error_shape(response)[1] == "IDEMPOTENCY_KEY_REQUIRED", key


def test_create_requires_holding_every_permission_it_hands_out(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str, make_role: RoleFactory
) -> None:
    creator = with_permissions(
        api, db_admin, password_hash, make_role, "role.create", "user.view_all"
    )
    refused = create(api, creator, "user.view_all", "session.delete_all")
    assert error_shape(refused) == ESCALATION_DENIED
    assert "session.delete_all" not in refused.text  # the denial never names the permission
    assert db_admin.execute("SELECT count(*) FROM roles WHERE code LIKE 'apit\\_%'").fetchone() == (
        0,
    )
    assert create(api, creator, "user.view_all").status_code == 201


def test_a_conditional_grant_cannot_be_amplified(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str, make_role: RoleFactory
) -> None:
    role_id, code = make_role("role.create", "user.view_all")
    db_admin.execute(
        "UPDATE role_permissions SET conditions = '{\"x\": 1}'::jsonb WHERE role_id = %s AND"
        " permission_id = (SELECT id FROM permissions WHERE code = 'user.view_all')",
        (role_id,),
    )
    email, user_id = make_platform_user(db_admin, password_hash)
    assign(db_admin, user_id, code)

    limited = Admin(platform_token(api, email), user_id, email)
    assert error_shape(create(api, limited, "user.view_all")) == ESCALATION_DENIED


# --------------------------------------------- read --------------------------------------------


def test_get_role_returns_detail_and_handles_missing_and_malformed_ids(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str, make_role: RoleFactory
) -> None:
    boss = owner(api, db_admin, password_hash)
    role = data_of(create(api, boss, "user.view_all"))
    got = call(api, "GET", f"{ROLES}/{role['id']}", boss.token)
    assert data_of(got) == role
    system = db_admin.execute("SELECT id FROM roles WHERE code = 'platform_auditor'").fetchone()
    assert system is not None
    shown = data_of(call(api, "GET", f"{ROLES}/{system[0]}", boss.token))
    assert shown["is_system"] is True and "dashboard.view" in shown["permissions"]
    missing = call(api, "GET", f"{ROLES}/{uuid.uuid4()}", boss.token)
    assert error_shape(missing)[:2] == (404, "ROLE_NOT_FOUND")
    assert error_shape(call(api, "GET", f"{ROLES}/not-a-uuid", boss.token))[1] == (
        "VALIDATION_ERROR"
    )
    assert error_shape(call(api, "GET", f"{ROLES}/{role['id']}", None)) == NOT_AUTHENTICATED
    nobody = with_permissions(api, db_admin, password_hash, make_role, "user.view_all")
    assert error_shape(call(api, "GET", f"{ROLES}/{role['id']}", nobody.token)) == PERMISSION_DENIED


# --------------------------------------------- update ------------------------------------------


def test_update_changes_name_and_description_and_bumps_the_version(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    role = data_of(create(api, boss, "user.view_all", description="old"))
    url = f"{ROLES}/{role['id']}"
    request_id = new_request_id("role")
    response = call(
        api,
        "PATCH",
        url,
        boss.token,
        json={"name": "Renamed", "description": "new text", "version": 1},
        request_id=request_id,
    )
    updated = data_of(response)
    assert (updated["name"], updated["description"], updated["version"]) == (
        "Renamed",
        "new text",
        2,
    )
    assert updated["permissions"] == ["user.view_all"]

    events = audit_rows(db_admin, request_id)
    assert [e["action"] for e in events] == ["role.updated"]
    assert events[0]["after_values"] == {"scope": "platform"}
    assert "Renamed" not in str(events[0]) and "new text" not in str(events[0])

    # A description can be cleared; an omitted one stays.
    cleared = data_of(call(api, "PATCH", url, boss.token, json={"description": None, "version": 2}))
    assert cleared["description"] is None and cleared["name"] == "Renamed"
    kept = data_of(call(api, "PATCH", url, boss.token, json={"name": "Again", "version": 3}))
    assert kept["name"] == "Again" and kept["version"] == 4


def test_update_refuses_a_stale_version_and_changes_nothing(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    role = data_of(create(api, boss, "user.view_all"))
    url = f"{ROLES}/{role['id']}"
    assert (
        call(api, "PATCH", url, boss.token, json={"name": "First", "version": 1}).status_code == 200
    )
    stale = call(api, "PATCH", url, boss.token, json={"name": "Second", "version": 1})
    assert error_shape(stale)[:2] == (409, "VERSION_CONFLICT")
    assert role_row(db_admin, role["id"])[:3] == ("First", None, 2)


def test_update_validates_the_body(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    role = data_of(create(api, boss))
    url = f"{ROLES}/{role['id']}"
    for body in (
        {"version": 1},  # nothing to change
        {"name": "x"},  # no version
        {"name": "   ", "version": 1},
        {"name": "x", "version": 0},
        {"name": "x", "version": 1, "is_system": True},
        {"name": "x", "version": 1, "code": "other_code"},
    ):
        assert error_shape(call(api, "PATCH", url, boss.token, json=body))[:2] == (
            422,
            "VALIDATION_ERROR",
        ), body
    assert role_row(db_admin, role["id"])[2] == 1


def test_update_needs_authentication_and_role_update(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str, make_role: RoleFactory
) -> None:
    boss = owner(api, db_admin, password_hash)
    role = data_of(create(api, boss))
    url = f"{ROLES}/{role['id']}"
    body = {"name": "x", "version": 1}
    assert error_shape(call(api, "PATCH", url, None, json=body)) == NOT_AUTHENTICATED
    viewer = with_permissions(api, db_admin, password_hash, make_role, "role.view_all")
    assert error_shape(call(api, "PATCH", url, viewer.token, json=body)) == PERMISSION_DENIED
    editor = with_permissions(api, db_admin, password_hash, make_role, "role.update")
    assert call(api, "PATCH", url, editor.token, json=body).status_code == 200
    missing = call(api, "PATCH", f"{ROLES}/{uuid.uuid4()}", editor.token, json=body)
    assert error_shape(missing)[:2] == (404, "ROLE_NOT_FOUND")


# ---------------------------------------- permissions ------------------------------------------


def test_set_permissions_applies_a_diff_and_audits_each_change(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    role = data_of(create(api, boss, "user.view_all", "role.view_all"))
    request_id = new_request_id("role")
    response = call(
        api,
        "PUT",
        f"{ROLES}/{role['id']}/permissions",
        boss.token,
        json={
            "permission_codes": ["role.view_all", "session.view_all", "dashboard.view"],
            "version": 1,
        },
        request_id=request_id,
    )
    updated = data_of(response)
    assert updated["permissions"] == ["dashboard.view", "role.view_all", "session.view_all"]
    assert updated["version"] == 2 and updated["permission_count"] == 3
    assert permissions_of(db_admin, role["id"]) == set(updated["permissions"])

    events = audit_rows(db_admin, request_id)
    assert sorted((e["action"], e["after_values"]["permission"]) for e in events) == [
        ("role.permission_added", "dashboard.view"),
        ("role.permission_added", "session.view_all"),
        ("role.permission_removed", "user.view_all"),
    ]
    assert all(str(e["resource_id"]) == role["id"] for e in events)
    assert all(e["after_values"]["scope"] == "platform" for e in events)


def test_set_permissions_with_no_change_does_not_touch_the_role(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    role = data_of(create(api, boss, "user.view_all"))
    request_id = new_request_id("role")
    same = call(
        api,
        "PUT",
        f"{ROLES}/{role['id']}/permissions",
        boss.token,
        json={"permission_codes": ["user.view_all"], "version": 1},
        request_id=request_id,
    )
    assert data_of(same)["version"] == 1
    assert audit_rows(db_admin, request_id) == []


def test_set_permissions_can_empty_a_role(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    role = data_of(create(api, boss, "user.view_all"))
    emptied = call(
        api,
        "PUT",
        f"{ROLES}/{role['id']}/permissions",
        boss.token,
        json={"permission_codes": [], "version": 1},
    )
    assert data_of(emptied)["permissions"] == []
    assert permissions_of(db_admin, role["id"]) == set()


def test_set_permissions_validation_unknown_codes_and_stale_version(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    role = data_of(create(api, boss, "user.view_all"))
    url = f"{ROLES}/{role['id']}/permissions"
    for body in (
        {"permission_codes": ["user.view_all"]},
        {"version": 1},
        {"permission_codes": ["BAD"], "version": 1},
        {"permission_codes": ["a.b", "a.b"], "version": 1},
        {"permission_codes": [], "version": 1, "extra": 1},
    ):
        assert error_shape(call(api, "PUT", url, boss.token, json=body))[:2] == (
            422,
            "VALIDATION_ERROR",
        ), body
    unknown = call(
        api, "PUT", url, boss.token, json={"permission_codes": ["nope.nothing"], "version": 1}
    )
    assert error_shape(unknown)[:2] == (422, "UNKNOWN_PERMISSION")
    stale = call(api, "PUT", url, boss.token, json={"permission_codes": [], "version": 7})
    assert error_shape(stale)[:2] == (409, "VERSION_CONFLICT")
    assert permissions_of(db_admin, role["id"]) == {"user.view_all"}


def test_set_permissions_needs_authentication_and_role_update(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str, make_role: RoleFactory
) -> None:
    boss = owner(api, db_admin, password_hash)
    role = data_of(create(api, boss, "user.view_all"))
    url = f"{ROLES}/{role['id']}/permissions"
    body = {"permission_codes": [], "version": 1}
    assert error_shape(call(api, "PUT", url, None, json=body)) == NOT_AUTHENTICATED
    viewer = with_permissions(api, db_admin, password_hash, make_role, "role.view_all")
    assert error_shape(call(api, "PUT", url, viewer.token, json=body)) == PERMISSION_DENIED
    missing = call(api, "PUT", f"{ROLES}/{uuid.uuid4()}/permissions", boss.token, json=body)
    assert error_shape(missing)[:2] == (404, "ROLE_NOT_FOUND")


def test_set_permissions_requires_holding_everything_added_or_removed(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str, make_role: RoleFactory
) -> None:
    boss = owner(api, db_admin, password_hash)
    role = data_of(create(api, boss, "user.view_all", "session.delete_all"))
    url = f"{ROLES}/{role['id']}/permissions"
    editor = with_permissions(
        api, db_admin, password_hash, make_role, "role.update", "user.view_all", "role.view_all"
    )
    # Adding something the editor lacks.
    add = call(
        api,
        "PUT",
        url,
        editor.token,
        json={
            "permission_codes": ["user.view_all", "session.delete_all", "user.update"],
            "version": 1,
        },
    )
    assert error_shape(add) == ESCALATION_DENIED
    # Removing something the editor lacks.
    remove = call(
        api, "PUT", url, editor.token, json={"permission_codes": ["user.view_all"], "version": 1}
    )
    assert error_shape(remove) == ESCALATION_DENIED
    assert permissions_of(db_admin, role["id"]) == {"user.view_all", "session.delete_all"}
    # Adding what the editor holds works, even though the role also carries a permission the
    # editor lacks: unchanged permissions are not "involved".
    ok = call(
        api,
        "PUT",
        url,
        editor.token,
        json={
            "permission_codes": ["user.view_all", "session.delete_all", "role.view_all"],
            "version": 1,
        },
    )
    assert data_of(ok)["permissions"] == ["role.view_all", "session.delete_all", "user.view_all"]


# --------------------------------------- self-change and system roles -------------------------


def test_nobody_edits_a_role_they_hold(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str, make_role: RoleFactory
) -> None:
    role_id, code = make_role("role.update", "role.delete", "role.view_all", "user.view_all")
    email, user_id = make_platform_user(db_admin, password_hash)
    assign(db_admin, user_id, code)

    me = Admin(platform_token(api, email), user_id, email)
    url = f"{ROLES}/{role_id}"
    for method, path, body in (
        ("PATCH", url, {"name": "Mine", "version": 1}),
        ("PUT", f"{url}/permissions", {"permission_codes": [], "version": 1}),
        ("DELETE", url, None),
    ):
        response = call(api, method, path, me.token, json=body)
        assert error_shape(response)[:2] == (409, "CANNOT_CHANGE_OWN_ROLE"), method
    assert permissions_of(db_admin, str(role_id)) == {
        "role.update",
        "role.delete",
        "role.view_all",
        "user.view_all",
    }


def test_system_roles_are_read_only_through_every_route(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    row = db_admin.execute(
        "SELECT id, version FROM roles WHERE code = 'platform_auditor'"
    ).fetchone()
    assert row is not None
    system_id, version = row
    before = permissions_of(db_admin, str(system_id))
    url = f"{ROLES}/{system_id}"
    for method, path, body in (
        ("PATCH", url, {"name": "Hacked", "version": version}),
        ("PUT", f"{url}/permissions", {"permission_codes": [], "version": version}),
        ("DELETE", url, None),
    ):
        response = call(api, method, path, boss.token, json=body)
        assert error_shape(response)[:2] == (409, "SYSTEM_ROLE_READ_ONLY"), method
    assert permissions_of(db_admin, str(system_id)) == before
    after = db_admin.execute(
        "SELECT name, version, deleted_at FROM roles WHERE id = %s", (system_id,)
    ).fetchone()
    assert after is not None and after[0] != "Hacked" and after[1] == version and after[2] is None


# ------------------------------------------- delete --------------------------------------------


def test_delete_soft_deletes_an_unused_role_and_frees_its_code(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    code = new_code()
    role = data_of(create(api, boss, "user.view_all", code=code))
    request_id = new_request_id("role")
    response = call(api, "DELETE", f"{ROLES}/{role['id']}", boss.token, request_id=request_id)
    assert response.status_code == 200 and response.json()["data"] is None
    assert role_row(db_admin, role["id"])[3] is not None  # soft delete: the row stays
    assert error_shape(call(api, "GET", f"{ROLES}/{role['id']}", boss.token))[1] == "ROLE_NOT_FOUND"
    listed = data_of(call(api, "GET", ROLES, boss.token, params={"page_size": 100}))
    assert code not in {item["code"] for item in listed}
    events = audit_rows(db_admin, request_id)
    assert [e["action"] for e in events] == ["role.deleted"]
    assert events[0]["after_values"] == {"scope": "platform"}
    # The code can be used again.
    assert create(api, boss, code=code).status_code == 201
    # A second delete finds nothing.
    again = call(api, "DELETE", f"{ROLES}/{role['id']}", boss.token)
    assert error_shape(again)[:2] == (404, "ROLE_NOT_FOUND")


def test_delete_needs_authentication_and_role_delete(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str, make_role: RoleFactory
) -> None:
    boss = owner(api, db_admin, password_hash)
    role = data_of(create(api, boss))
    url = f"{ROLES}/{role['id']}"
    assert error_shape(call(api, "DELETE", url, None)) == NOT_AUTHENTICATED
    viewer = with_permissions(
        api, db_admin, password_hash, make_role, "role.update", "role.view_all"
    )
    assert error_shape(call(api, "DELETE", url, viewer.token)) == PERMISSION_DENIED
    assert role_row(db_admin, role["id"])[3] is None
    deleter = with_permissions(api, db_admin, password_hash, make_role, "role.delete")
    assert call(api, "DELETE", url, deleter.token).status_code == 200


def test_a_role_in_use_cannot_be_deleted(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    role = data_of(create(api, boss, "user.view_all"))
    holder = holder_of(db_admin, password_hash, role["id"])
    refused = call(api, "DELETE", f"{ROLES}/{role['id']}", boss.token)
    assert error_shape(refused)[:2] == (409, "ROLE_IN_USE")
    assert role_row(db_admin, role["id"])[3] is None
    # A suspended assignment still counts; a revoked one does not.
    db_admin.execute(
        "UPDATE role_assignments SET status = 'SUSPENDED' WHERE user_id = %s", (holder,)
    )
    assert error_shape(call(api, "DELETE", f"{ROLES}/{role['id']}", boss.token))[1] == "ROLE_IN_USE"
    db_admin.execute("UPDATE role_assignments SET status = 'REVOKED' WHERE user_id = %s", (holder,))
    assert call(api, "DELETE", f"{ROLES}/{role['id']}", boss.token).status_code == 200


def test_a_role_with_a_pending_invitation_cannot_be_deleted(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    role = data_of(create(api, boss, "role.view_all"))
    invited = call(
        api,
        "POST",
        "/api/v1/platform/invitations",
        boss.token,
        json={
            "scope": "platform",
            "email": f"invitee-{uuid.uuid4().hex[:8]}@example.test",
            "role_id": role["id"],
        },
        key=new_key(),
    )
    assert invited.status_code == 201, invited.text
    refused = call(api, "DELETE", f"{ROLES}/{role['id']}", boss.token)
    assert error_shape(refused)[:2] == (409, "ROLE_IN_USE")
    invitation_id = data_of(invited)["id"]
    revoked = call(api, "POST", f"/api/v1/platform/invitations/{invitation_id}/revoke", boss.token)
    assert revoked.status_code == 200, revoked.text
    assert call(api, "DELETE", f"{ROLES}/{role['id']}", boss.token).status_code == 200


# ------------------------------------------ full authority -------------------------------------


def test_removing_a_permission_cannot_leave_the_platform_without_full_authority(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str, make_role: RoleFactory
) -> None:

    full_id, _ = make_role(*sorted(MANAGEMENT_PERMISSIONS))
    sole = holder_of(db_admin, password_hash, full_id)
    editor = with_permissions(
        api, db_admin, password_hash, make_role, "role.update", "invitation.delete"
    )
    db_admin.execute(
        "UPDATE users SET status = 'SUSPENDED' WHERE account_type = 'PLATFORM'"
        " AND NOT (id = ANY(%s))",
        ([sole, editor.user_id],),
    )
    remaining = sorted(MANAGEMENT_PERMISSIONS - {"invitation.delete"})
    url = f"{ROLES}/{full_id}/permissions"
    refused = call(
        api, "PUT", url, editor.token, json={"permission_codes": remaining, "version": 1}
    )
    assert error_shape(refused)[:2] == (409, "LAST_FULL_AUTHORITY")
    assert "invitation.delete" in permissions_of(db_admin, str(full_id))
    assert role_row(db_admin, str(full_id))[2] == 1  # rolled back, version untouched


def test_removing_a_permission_is_fine_while_another_account_keeps_full_authority(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str, make_role: RoleFactory
) -> None:

    full_id, _ = make_role(*sorted(MANAGEMENT_PERMISSIONS))
    holder_of(db_admin, password_hash, full_id)
    boss = owner(api, db_admin, password_hash)  # a second full-authority account
    remaining = sorted(MANAGEMENT_PERMISSIONS - {"invitation.delete"})
    response = call(
        api,
        "PUT",
        f"{ROLES}/{full_id}/permissions",
        boss.token,
        json={"permission_codes": remaining, "version": 1},
    )
    assert response.status_code == 200
    assert "invitation.delete" not in permissions_of(db_admin, str(full_id))


# -------------------------------------------- created roles work ------------------------------


def test_a_created_role_can_be_assigned_and_works(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    role = data_of(create(api, boss, "user.view_all"))
    email, user_id = make_platform_user(db_admin, password_hash)
    assigned = call(
        api,
        "POST",
        f"/api/v1/platform/users/{user_id}/assignments",
        boss.token,
        json={"role_id": role["id"]},
        key=new_key(),
    )
    assert assigned.status_code == 201, assigned.text

    worker = Admin(platform_token(api, email), user_id, email)
    assert call(api, "GET", "/api/v1/platform/users", worker.token).status_code == 200
    # Tenants never see it (ADR-0037) and the role list counts the holder.
    listed = data_of(call(api, "GET", ROLES, boss.token, params={"page_size": 100}))
    mine = next(item for item in listed if item["id"] == role["id"])
    assert mine["active_assignment_count"] == 1
