"""Platform user administration over real HTTP: list, detail, suspend, reactivate, assignments.

Every endpoint: authentication, permission allowed and denied, validation, pagination, filtering,
sorting, idempotency where required, audit events, no personal data in audit values, and the
escalation rules (the rate limit is covered for all platform routes in test_platform_rate_limit).
"""

import uuid
from typing import Any

import psycopg
import pytest
from fastapi.testclient import TestClient
from httpx import Response

from tests.auth.helpers import error_shape, new_request_id
from tests.auth.test_platform_actor import assign, make_platform_user, platform_token
from tests.platform_admin.conftest import RoleFactory
from tests.platform_admin.helpers import (
    ASSIGNMENTS,
    ESCALATION_DENIED,
    PERMISSION_DENIED,
    USERS,
    Admin,
    audit_rows,
    call,
    data_of,
    new_key,
    owner,
    status_of_user,
    with_permissions,
)

USER_KEYS = {"id", "email", "full_name", "status", "created_at", "roles"}
ROLE_KEYS = {"assignment_id", "role_id", "code", "name", "status", "expires_at"}
NOT_AUTHENTICATED = (401, "NOT_AUTHENTICATED", "Authentication required")


def role_id_of(conn: "psycopg.Connection[Any]", code: str) -> uuid.UUID:
    row = conn.execute(
        "SELECT id FROM roles WHERE scope = 'platform' AND code = %s", (code,)
    ).fetchone()
    assert row is not None
    return uuid.UUID(str(row[0]))


def named(
    conn: "psycopg.Connection[Any]", password_hash: str, name: str, *roles: str
) -> tuple[str, uuid.UUID]:
    email, user_id = make_platform_user(conn, password_hash, *roles)
    conn.execute("UPDATE users SET full_name = %s WHERE id = %s", (name, user_id))
    return email, user_id


# ----------------------------------------- authentication --------------------------------------


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", USERS),
        ("GET", f"{USERS}/{uuid.uuid4()}"),
        ("POST", f"{USERS}/{uuid.uuid4()}/suspend"),
        ("POST", f"{USERS}/{uuid.uuid4()}/reactivate"),
        ("POST", f"{USERS}/{uuid.uuid4()}/assignments"),
        ("POST", f"{ASSIGNMENTS}/{uuid.uuid4()}/suspend"),
        ("POST", f"{ASSIGNMENTS}/{uuid.uuid4()}/restore"),
        ("POST", f"{ASSIGNMENTS}/{uuid.uuid4()}/revoke"),
    ],
)
def test_every_route_needs_a_token_and_a_tenant_token_is_not_one(
    api: TestClient, method: str, path: str
) -> None:
    from tests.auth.helpers import EMAIL_A1, login

    assert error_shape(call(api, method, path, None)) == NOT_AUTHENTICATED
    tenant = str(login(api, EMAIL_A1).json()["data"]["access_token"])
    assert error_shape(call(api, method, path, tenant)) == NOT_AUTHENTICATED


# --------------------------------------------- list --------------------------------------------


def test_listing_needs_user_view_all_and_returns_only_platform_accounts(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    make_role: RoleFactory,
) -> None:
    denied = with_permissions(api, db_admin, password_hash, make_role, "role.view_all")
    assert error_shape(call(api, "GET", USERS, denied.token)) == PERMISSION_DENIED

    admin = with_permissions(api, db_admin, password_hash, make_role, "user.view_all")
    response = call(api, "GET", USERS, admin.token, params={"page_size": 100})
    assert response.status_code == 200
    items = data_of(response)
    emails = {item["email"] for item in items}
    assert admin.email in emails
    assert "a1-admin@example.test" not in emails  # tenant accounts never appear
    for item in items:
        assert set(item) == USER_KEYS
        for role in item["roles"]:
            assert set(role) == ROLE_KEYS
    counted = db_admin.execute(
        "SELECT count(*) FROM users WHERE account_type = 'PLATFORM' AND deleted_at IS NULL"
    ).fetchone()
    assert counted is not None
    assert response.json()["meta"]["total"] == counted[0]


def test_a_user_row_lists_its_live_roles_and_hides_revoked_ones(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    _, target = make_platform_user(db_admin, password_hash)
    live = assign(db_admin, target, "platform_auditor")
    gone = assign(db_admin, target, "platform_security_admin")
    db_admin.execute("UPDATE role_assignments SET status = 'REVOKED' WHERE id = %s", (gone,))
    items = data_of(call(api, "GET", USERS, boss.token, params={"page_size": 100}))
    row = next(item for item in items if item["id"] == str(target))
    assert [role["assignment_id"] for role in row["roles"]] == [str(live)]
    assert row["roles"][0]["status"] == "ACTIVE"


def test_pagination_sorting_and_meta(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    first, _ = named(db_admin, password_hash, "Sorting Test")
    second, _ = named(db_admin, password_hash, "Sorting Test")
    db_admin.execute(
        "UPDATE users SET email = %s WHERE email = %s",
        (f"aa-sort-{uuid.uuid4().hex}@example.test", first),
    )
    db_admin.execute(
        "UPDATE users SET email = %s WHERE email = %s",
        (f"zz-sort-{uuid.uuid4().hex}@example.test", second),
    )

    page = call(api, "GET", USERS, boss.token, params={"page": 1, "page_size": 2})
    assert len(data_of(page)) == 2
    meta = page.json()["meta"]
    assert meta["page"] == 1 and meta["page_size"] == 2 and meta["total_pages"] >= 2
    assert meta["request_id"] == page.headers["X-Request-ID"]
    second_page = call(api, "GET", USERS, boss.token, params={"page": 2, "page_size": 2})
    assert {i["id"] for i in data_of(page)}.isdisjoint({i["id"] for i in data_of(second_page)})

    # Scoped to the two accounts made here: the suite never deletes accounts, so the total grows
    # with every test and a fixed-size page cannot be relied on to contain them.
    def sorted_emails(order: str) -> list[str]:
        params = {"q": "Sorting Test", "page_size": 100, "sort_by": "email", "sort_order": order}
        return [i["email"] for i in data_of(call(api, "GET", USERS, boss.token, params=params))]

    ascending = sorted_emails("asc")
    assert len(ascending) == 2
    assert ascending[0].startswith("aa-sort-") and ascending[1].startswith("zz-sort-")
    assert sorted_emails("desc") == list(reversed(ascending))


def test_list_rejects_unknown_sort_filter_and_page_size(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    cases: list[tuple[dict[str, Any], str]] = [
        ({"sort_by": "password_hash"}, "INVALID_SORT_FIELD"),
        ({"sort_order": "sideways"}, "INVALID_SORT_ORDER"),
        ({"status": "BOGUS"}, "INVALID_FILTER_VALUE"),
        ({"q": "a"}, "INVALID_FILTER_VALUE"),
        ({"page_size": 100000}, "VALIDATION_ERROR"),
        ({"page": 0}, "VALIDATION_ERROR"),
        ({"role_id": "not-a-uuid"}, "VALIDATION_ERROR"),
    ]
    for params, code in cases:
        assert error_shape(call(api, "GET", USERS, boss.token, params=params))[1] == code, params


def test_search_filters_by_name_or_email_and_treats_wildcards_literally(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    token = uuid.uuid4().hex[:10]
    _, by_name = named(db_admin, password_hash, f"Zelda {token} Findable")
    email, by_email = named(db_admin, password_hash, "Someone Else")

    def ids(**params: Any) -> set[str]:
        response = call(api, "GET", USERS, boss.token, params={"page_size": 100, **params})
        return {item["id"] for item in data_of(response)}

    assert ids(q=f"zelda {token}") == {str(by_name)}  # case-insensitive, by name
    assert str(by_email) in ids(q=email[:14])  # by email
    assert ids(q="%%") == set()  # a wildcard is a character, not a pattern
    assert ids(q="__") == set()
    assert ids(q=f"{token}-no-such-person") == set()


def test_filter_by_status_and_by_role(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str, make_role: RoleFactory
) -> None:
    boss = owner(api, db_admin, password_hash)
    _, holder = make_platform_user(db_admin, password_hash)
    role_id, code = make_role("user.view_all")
    assign(db_admin, holder, code)
    _, suspended = make_platform_user(db_admin, password_hash)
    db_admin.execute("UPDATE users SET status = 'SUSPENDED' WHERE id = %s", (suspended,))

    by_role = data_of(call(api, "GET", USERS, boss.token, params={"role_id": str(role_id)}))
    assert [item["id"] for item in by_role] == [str(holder)]
    by_status = data_of(
        call(api, "GET", USERS, boss.token, params={"status": "SUSPENDED", "page_size": 100})
    )
    assert str(suspended) in {item["id"] for item in by_status}
    assert {item["status"] for item in by_status} == {"SUSPENDED"}


# -------------------------------------------- detail -------------------------------------------


def test_detail_shows_effective_permissions_only_to_those_who_may_see_assignments(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str, make_role: RoleFactory
) -> None:
    boss = owner(api, db_admin, password_hash)
    _, target = make_platform_user(db_admin, password_hash, "platform_auditor")
    full = data_of(call(api, "GET", f"{USERS}/{target}", boss.token))
    assert set(full) == USER_KEYS | {"effective_permissions"}
    assert "audit_event.view_all" in full["effective_permissions"]
    assert full["effective_permissions"] == sorted(full["effective_permissions"])

    narrow = with_permissions(api, db_admin, password_hash, make_role, "user.view_all")
    limited = data_of(call(api, "GET", f"{USERS}/{target}", narrow.token))
    assert limited["effective_permissions"] is None  # present, and null: "not allowed to see"
    assert limited["email"] == full["email"]


def test_detail_denies_without_permission_and_hides_unknown_and_tenant_users(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str, make_role: RoleFactory
) -> None:
    from scripts import seed_test_tenants as s

    nobody = with_permissions(api, db_admin, password_hash, make_role, "role.view_all")
    assert (
        error_shape(call(api, "GET", f"{USERS}/{uuid.uuid4()}", nobody.token)) == PERMISSION_DENIED
    )
    boss = owner(api, db_admin, password_hash)
    unknown = error_shape(call(api, "GET", f"{USERS}/{uuid.uuid4()}", boss.token))
    tenant = error_shape(call(api, "GET", f"{USERS}/{s.USER_A1}", boss.token))
    assert unknown == tenant == (404, "USER_NOT_FOUND", "User not found")  # no existence oracle
    assert error_shape(call(api, "GET", f"{USERS}/not-a-uuid", boss.token))[1] == "VALIDATION_ERROR"


# -------------------------------------- suspend and reactivate ---------------------------------


def test_suspending_ends_access_at_once_and_is_audited_without_personal_data(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    email, target = make_platform_user(db_admin, password_hash, "platform_auditor")
    first_token = platform_token(api, email)
    platform_token(api, email)  # a second device
    me = "/api/v1/platform/auth/me"
    assert call(api, "GET", me, first_token).status_code == 200

    request_id = new_request_id("suspend")
    response = call(
        api,
        "POST",
        f"{USERS}/{target}/suspend",
        boss.token,
        json={"reason_code": "security_concern"},
        request_id=request_id,
    )
    assert response.status_code == 200
    assert data_of(response)["status"] == "SUSPENDED"
    assert status_of_user(db_admin, target) == "SUSPENDED"

    # The very next request with the SAME token is refused, and so is signing in again.
    assert error_shape(call(api, "GET", me, first_token)) == NOT_AUTHENTICATED
    from tests.auth.helpers import PASSWORD, login

    assert login(api, email, PASSWORD, platform=True).status_code == 401
    ended = db_admin.execute(
        "SELECT count(*) FILTER (WHERE revoked_reason = 'admin_revoked'), count(*)"
        " FROM auth_sessions WHERE user_id = %s",
        (target,),
    ).fetchone()
    assert ended == (2, 2)

    rows = audit_rows(db_admin, request_id)
    assert [
        (r["action"], r["resource_type"], r["resource_id"], r["actor_user_id"]) for r in rows
    ] == [("user.suspended", "user", target, boss.user_id)]
    assert rows[0]["before_values"] == {"status": "ACTIVE"}
    assert rows[0]["after_values"] == {"status": "SUSPENDED", "count": 2}
    assert rows[0]["reason"] == "security_concern"
    assert email not in str(rows) and "@" not in str(rows)


def test_reactivating_lets_the_account_sign_in_again(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    email, target = make_platform_user(db_admin, password_hash, "platform_auditor")
    call(api, "POST", f"{USERS}/{target}/suspend", boss.token, json={"reason_code": "other"})
    request_id = new_request_id("react")
    response = call(
        api,
        "POST",
        f"{USERS}/{target}/reactivate",
        boss.token,
        json={"reason_code": "other"},
        request_id=request_id,
    )
    assert response.status_code == 200 and data_of(response)["status"] == "ACTIVE"
    assert (
        call(api, "GET", "/api/v1/platform/auth/me", platform_token(api, email)).status_code == 200
    )
    rows = audit_rows(db_admin, request_id)
    assert [r["action"] for r in rows] == ["user.reactivated"]
    assert rows[0]["before_values"] == {"status": "SUSPENDED"}
    assert rows[0]["after_values"] == {"status": "ACTIVE"}


def test_status_changes_validate_state_reason_and_body(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    _, target = make_platform_user(db_admin, password_hash)
    body = {"reason_code": "other"}
    # Reactivating an ACTIVE account, suspending a SUSPENDED one.
    assert (
        error_shape(call(api, "POST", f"{USERS}/{target}/reactivate", boss.token, json=body))[1]
        == "INVALID_ACCOUNT_STATE"
    )
    call(api, "POST", f"{USERS}/{target}/suspend", boss.token, json=body)
    assert (
        error_shape(call(api, "POST", f"{USERS}/{target}/suspend", boss.token, json=body))[1]
        == "INVALID_ACCOUNT_STATE"
    )
    for bad in (
        {"reason_code": "because"},
        {},
        {"reason_code": "other", "status": "ACTIVE"},
        {"reason_code": "x@y.z"},
    ):
        assert (
            error_shape(call(api, "POST", f"{USERS}/{target}/suspend", boss.token, json=bad))[1]
            == "VALIDATION_ERROR"
        ), bad
    assert (
        error_shape(call(api, "POST", f"{USERS}/{uuid.uuid4()}/suspend", boss.token, json=body))[1]
        == "USER_NOT_FOUND"
    )


def test_nobody_changes_their_own_status(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    for action in ("suspend", "reactivate"):
        response = call(
            api,
            "POST",
            f"{USERS}/{boss.user_id}/{action}",
            boss.token,
            json={"reason_code": "other"},
        )
        assert error_shape(response)[1] == "CANNOT_CHANGE_OWN_ACCOUNT"
    assert status_of_user(db_admin, boss.user_id) == "ACTIVE"


def test_a_lesser_admin_cannot_suspend_or_reactivate_a_stronger_account(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str, make_role: RoleFactory
) -> None:
    lesser = with_permissions(api, db_admin, password_hash, make_role, "user.update")
    _, strong = make_platform_user(db_admin, password_hash, "platform_owner")
    body = {"reason_code": "other"}
    assert (
        error_shape(call(api, "POST", f"{USERS}/{strong}/suspend", lesser.token, json=body))
        == ESCALATION_DENIED
    )
    assert status_of_user(db_admin, strong) == "ACTIVE"
    db_admin.execute("UPDATE users SET status = 'SUSPENDED' WHERE id = %s", (strong,))
    assert (
        error_shape(call(api, "POST", f"{USERS}/{strong}/reactivate", lesser.token, json=body))
        == ESCALATION_DENIED
    )
    assert status_of_user(db_admin, strong) == "SUSPENDED"


def test_suspend_needs_user_update(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str, make_role: RoleFactory
) -> None:
    viewer = with_permissions(api, db_admin, password_hash, make_role, "user.view_all")
    _, target = make_platform_user(db_admin, password_hash)
    response = call(
        api, "POST", f"{USERS}/{target}/suspend", viewer.token, json={"reason_code": "other"}
    )
    assert error_shape(response) == PERMISSION_DENIED
    assert status_of_user(db_admin, target) == "ACTIVE"


# ------------------------------------------ assignments ----------------------------------------


def assign_role(
    api: TestClient, actor: Admin, user_id: uuid.UUID, role_id: uuid.UUID, **extra: Any
) -> Response:
    key = extra.pop("key", new_key())
    return call(
        api,
        "POST",
        f"{USERS}/{user_id}/assignments",
        actor.token,
        json={"role_id": str(role_id), **extra},
        key=key,
    )


def test_assigning_a_role_returns_201_and_is_audited(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    _, target = make_platform_user(db_admin, password_hash)
    auditor = role_id_of(db_admin, "platform_auditor")
    request_id = new_request_id("assign")
    response = call(
        api,
        "POST",
        f"{USERS}/{target}/assignments",
        boss.token,
        json={"role_id": str(auditor), "expires_at": "2099-06-30T23:59:59Z"},
        key=new_key(),
        request_id=request_id,
    )
    assert response.status_code == 201
    data = data_of(response)
    assert set(data) == ROLE_KEYS
    assert (data["code"], data["status"]) == ("platform_auditor", "ACTIVE")
    assert data["expires_at"].startswith("2099-06-30T23:59:59")
    rows = audit_rows(db_admin, request_id)
    assert [(r["action"], r["actor_user_id"]) for r in rows] == [
        ("role_assignment.created", boss.user_id)
    ]
    assert rows[0]["after_values"] == {"scope": "platform", "status": "ACTIVE"}
    # Effective at once: the target can now use the Super Admin surface.
    email = db_admin.execute("SELECT email FROM users WHERE id = %s", (target,)).fetchone()
    assert email is not None
    assert (
        call(api, "GET", "/api/v1/platform/auth/me", platform_token(api, email[0])).status_code
        == 200
    )


def test_assigning_is_idempotent_and_refuses_a_reused_key_for_another_request(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    _, target = make_platform_user(db_admin, password_hash)
    _, other = make_platform_user(db_admin, password_hash)
    auditor = role_id_of(db_admin, "platform_auditor")
    key = new_key()
    first = assign_role(api, boss, target, auditor, key=key)
    again = assign_role(api, boss, target, auditor, key=key)
    assert first.status_code == 201 and again.status_code == 201
    assert data_of(first)["assignment_id"] == data_of(again)["assignment_id"]
    count = db_admin.execute(
        "SELECT count(*) FROM role_assignments WHERE user_id = %s", (target,)
    ).fetchone()
    assert count == (1,)
    # Same key, different target: refused, and nothing is created for the other account.
    reused = assign_role(api, boss, other, auditor, key=key)
    assert error_shape(reused)[1] == "IDEMPOTENCY_KEY_REUSED"
    assert db_admin.execute(
        "SELECT count(*) FROM role_assignments WHERE user_id = %s", (other,)
    ).fetchone() == (0,)


def test_assigning_requires_a_valid_idempotency_key(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    _, target = make_platform_user(db_admin, password_hash)
    body = {"role_id": str(role_id_of(db_admin, "platform_auditor"))}
    for key in (None, "short", "has spaces in it!"):
        response = call(
            api, "POST", f"{USERS}/{target}/assignments", boss.token, json=body, key=key
        )
        assert error_shape(response)[1] == "IDEMPOTENCY_KEY_REQUIRED", key


def test_assigning_validates_the_body_the_ids_and_duplicates(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    _, target = make_platform_user(db_admin, password_hash)
    auditor = role_id_of(db_admin, "platform_auditor")
    url = f"{USERS}/{target}/assignments"
    for bad in (
        {},
        {"role_id": "nope"},
        {"role_id": str(auditor), "status": "ACTIVE"},
        {"role_id": str(auditor), "expires_at": "2001-01-01T00:00:00Z"},  # in the past
        {"role_id": str(auditor), "expires_at": "2099-01-01T00:00:00"},  # no timezone
    ):
        assert (
            error_shape(call(api, "POST", url, boss.token, json=bad, key=new_key()))[1]
            == "VALIDATION_ERROR"
        ), bad
    assert error_shape(assign_role(api, boss, target, uuid.uuid4()))[1] == "ROLE_NOT_FOUND"
    assert error_shape(assign_role(api, boss, uuid.uuid4(), auditor))[1] == "USER_NOT_FOUND"
    assert assign_role(api, boss, target, auditor).status_code == 201
    assert error_shape(assign_role(api, boss, target, auditor))[1] == "ROLE_ALREADY_ASSIGNED"


def test_assigning_enforces_permission_self_change_and_escalation(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str, make_role: RoleFactory
) -> None:
    _, target = make_platform_user(db_admin, password_hash)
    owner_role = role_id_of(db_admin, "platform_owner")
    cannot = with_permissions(api, db_admin, password_hash, make_role, "user.view_all")
    assert error_shape(assign_role(api, cannot, target, owner_role)) == PERMISSION_DENIED

    assigner = with_permissions(api, db_admin, password_hash, make_role, "role_assignment.create")
    assert error_shape(assign_role(api, assigner, target, owner_role)) == ESCALATION_DENIED
    own = error_shape(
        assign_role(api, assigner, assigner.user_id, role_id_of(db_admin, "platform_auditor"))
    )
    assert own[1] == "CANNOT_CHANGE_OWN_ASSIGNMENT"
    assert db_admin.execute(
        "SELECT count(*) FROM role_assignments WHERE user_id = %s", (target,)
    ).fetchone() == (0,)


@pytest.mark.parametrize(
    ("action", "status", "audit_action"),
    [
        ("suspend", "SUSPENDED", "role_assignment.suspended"),
        ("revoke", "REVOKED", "role_assignment.revoked"),
    ],
)
def test_changing_an_assignment_over_http_cuts_access_and_is_audited(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    action: str,
    status: str,
    audit_action: str,
) -> None:
    boss = owner(api, db_admin, password_hash)
    email, target = make_platform_user(db_admin, password_hash)
    assignment = assign(db_admin, target, "platform_auditor")
    token = platform_token(api, email)
    me = "/api/v1/platform/auth/me"
    assert call(api, "GET", me, token).status_code == 200

    request_id = new_request_id(action)
    response = call(
        api, "POST", f"{ASSIGNMENTS}/{assignment}/{action}", boss.token, request_id=request_id
    )
    assert response.status_code == 200 and data_of(response)["status"] == status
    assert error_shape(call(api, "GET", me, token))[1] == "PLATFORM_ACCESS_DENIED"
    rows = audit_rows(db_admin, request_id)
    assert [r["action"] for r in rows] == [audit_action]
    assert rows[0]["after_values"] == {"scope": "platform", "status": status}


def test_a_suspended_assignment_can_be_restored_but_a_revoked_one_cannot(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    _, target = make_platform_user(db_admin, password_hash)
    assignment = assign(db_admin, target, "platform_auditor")
    url = f"{ASSIGNMENTS}/{assignment}"
    assert call(api, "POST", f"{url}/suspend", boss.token).status_code == 200
    restored = call(api, "POST", f"{url}/restore", boss.token)
    assert restored.status_code == 200 and data_of(restored)["status"] == "ACTIVE"
    assert call(api, "POST", f"{url}/revoke", boss.token).status_code == 200
    for action in ("restore", "suspend", "revoke"):
        assert (
            error_shape(call(api, "POST", f"{url}/{action}", boss.token))[1] == "ASSIGNMENT_REVOKED"
        )


def test_assignment_changes_use_separate_permissions_and_refuse_unknown_or_tenant_ids(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str, make_role: RoleFactory
) -> None:
    from scripts import seed_test_tenants as s

    # The target's role carries no more than the updater holds, so escalation is not in play.
    _, weak_role = make_role("role_assignment.update")
    _, target = make_platform_user(db_admin, password_hash)
    assignment = assign(db_admin, target, weak_role)
    updater = with_permissions(api, db_admin, password_hash, make_role, "role_assignment.update")
    # update may suspend and restore but NOT revoke (that needs role_assignment.delete).
    assert (
        call(api, "POST", f"{ASSIGNMENTS}/{assignment}/suspend", updater.token).status_code == 200
    )
    assert (
        call(api, "POST", f"{ASSIGNMENTS}/{assignment}/restore", updater.token).status_code == 200
    )
    assert (
        error_shape(call(api, "POST", f"{ASSIGNMENTS}/{assignment}/revoke", updater.token))
        == PERMISSION_DENIED
    )

    boss = owner(api, db_admin, password_hash)
    for target_id in (uuid.uuid4(), s.ASSIGN_A1):  # unknown, and a TENANT assignment
        shape = error_shape(call(api, "POST", f"{ASSIGNMENTS}/{target_id}/revoke", boss.token))
        assert shape == (404, "ROLE_ASSIGNMENT_NOT_FOUND", "Role assignment not found")
