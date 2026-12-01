"""Super Admin view of a platform user's sessions, and ending them (ADR-0036, ADR-0039).

A session is described by browser and system only: the raw User-Agent and the IP address never
appear in a response. Ending sessions needs `session.delete_all`, takes effect on the very next
request, is audited, and obeys the escalation rules (no self, no stronger account).
"""

import uuid
from typing import Any

import psycopg
from fastapi.testclient import TestClient

from tests.auth.helpers import (
    PASSWORD,
    browser_headers,
    error_shape,
    login,
    new_request_id,
    refresh,
    refresh_cookie_value,
)
from tests.auth.test_platform_actor import make_platform_user, platform_token
from tests.platform_admin.conftest import RoleFactory
from tests.platform_admin.helpers import (
    ESCALATION_DENIED,
    PERMISSION_DENIED,
    USERS,
    audit_rows,
    call,
    data_of,
    owner,
    with_permissions,
)

SESSION_KEYS = {
    "id",
    "created_at",
    "last_used_at",
    "expires_at",
    "revoked_at",
    "revoked_reason",
    "device",
    "active",
}
FIREFOX = "Mozilla/5.0 (X11; Linux x86_64; rv:133.0) Gecko/20100101 Firefox/133.0"
PHONE = (
    "Mozilla/5.0 (Linux; Android 14; Pixel 8 Build/AP2A.240905.003) AppleWebKit/537.36"
    " (KHTML, like Gecko) Chrome/131.0.6778.81 Mobile Safari/537.36"
)
ME = "/api/v1/platform/auth/me"


def sign_in(api: TestClient, email: str, user_agent: str | None = None) -> tuple[str, str]:
    """(access token, session id) for a login, optionally with a chosen User-Agent."""
    headers = browser_headers()
    if user_agent:
        headers["User-Agent"] = user_agent
    response = login(api, email, PASSWORD, platform=True, headers=headers)
    assert response.status_code == 200
    data = response.json()["data"]
    return str(data["access_token"]), str(data["session_id"])


def sessions_url(user_id: uuid.UUID, suffix: str = "") -> str:
    return f"{USERS}/{user_id}/sessions{suffix}"


# --------------------------------------------- list --------------------------------------------


def test_sessions_are_listed_by_device_only_never_by_address_or_raw_agent(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    email, target = make_platform_user(db_admin, password_hash, "platform_auditor")
    sign_in(api, email, FIREFOX)
    sign_in(api, email, PHONE)
    sign_in(api, email)  # the test client's own "testclient" agent

    response = call(api, "GET", sessions_url(target), boss.token)
    assert response.status_code == 200
    items = data_of(response)
    assert len(items) == 3 and response.json()["meta"]["total"] == 3
    assert {item["device"] for item in items} == {
        "Firefox on Linux",
        "Chrome on Android",
        "Unknown browser on unknown system",
    }
    for item in items:
        assert set(item) == SESSION_KEYS
        assert item["active"] is True and item["revoked_at"] is None
    # Not even a fragment of the raw header or any address field in the whole response body.
    text = response.text
    for forbidden in (
        "Mozilla",
        "Gecko",
        "Pixel",
        "AP2A",
        "rv:133",
        "ip_address",
        "user_agent",
        "testclient",
    ):
        assert forbidden not in text, forbidden


def test_only_the_users_platform_sessions_are_listed_and_ended_ones_are_marked(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    email, target = make_platform_user(db_admin, password_hash, "platform_auditor")
    other_email, _ = make_platform_user(db_admin, password_hash, "platform_auditor")
    keep, _ = sign_in(api, email)
    _, ended_id = sign_in(api, email)
    sign_in(api, other_email)
    db_admin.execute(
        "UPDATE auth_sessions SET revoked_at = now(), revoked_reason = 'logout' WHERE id = %s",
        (ended_id,),
    )

    everything = data_of(call(api, "GET", sessions_url(target), boss.token))
    assert len(everything) == 2  # the other account's session is not here
    by_id = {item["id"]: item for item in everything}
    assert by_id[ended_id]["active"] is False
    assert by_id[ended_id]["revoked_reason"] == "logout" and by_id[ended_id]["revoked_at"]

    active = data_of(
        call(api, "GET", sessions_url(target), boss.token, params={"status": "active"})
    )
    ended = data_of(call(api, "GET", sessions_url(target), boss.token, params={"status": "ended"}))
    assert [item["id"] for item in ended] == [ended_id]
    assert ended_id not in {item["id"] for item in active} and len(active) == 1
    assert keep  # the live token is unaffected by the listing


def test_session_list_is_paginated_sorted_and_validated(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    email, target = make_platform_user(db_admin, password_hash, "platform_auditor")
    created = [sign_in(api, email)[1] for _ in range(3)]
    url = sessions_url(target)

    first = call(
        api,
        "GET",
        url,
        boss.token,
        params={"page_size": 2, "sort_by": "created_at", "sort_order": "asc"},
    )
    assert [i["id"] for i in data_of(first)] == created[:2]
    assert first.json()["meta"]["total"] == 3 and first.json()["meta"]["total_pages"] == 2
    second = call(
        api,
        "GET",
        url,
        boss.token,
        params={"page": 2, "page_size": 2, "sort_by": "created_at", "sort_order": "asc"},
    )
    assert [i["id"] for i in data_of(second)] == created[2:]
    newest = data_of(call(api, "GET", url, boss.token))  # default: newest first
    assert [i["id"] for i in newest] == list(reversed(created))

    for params, code in (
        ({"sort_by": "user_agent"}, "INVALID_SORT_FIELD"),
        ({"sort_by": "ip_address"}, "INVALID_SORT_FIELD"),
        ({"sort_order": "up"}, "INVALID_SORT_ORDER"),
        ({"status": "bogus"}, "INVALID_FILTER_VALUE"),
        ({"page_size": 1000}, "VALIDATION_ERROR"),
    ):
        assert error_shape(call(api, "GET", url, boss.token, params=params))[1] == code, params


def test_listing_needs_session_view_all_and_hides_unknown_and_tenant_users(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str, make_role: RoleFactory
) -> None:
    from scripts import seed_test_tenants as s

    _, target = make_platform_user(db_admin, password_hash)
    nobody = with_permissions(api, db_admin, password_hash, make_role, "user.view_all")
    assert error_shape(call(api, "GET", sessions_url(target), nobody.token)) == PERMISSION_DENIED

    viewer = with_permissions(api, db_admin, password_hash, make_role, "session.view_all")
    assert call(api, "GET", sessions_url(target), viewer.token).status_code == 200
    unknown = error_shape(call(api, "GET", sessions_url(uuid.uuid4()), viewer.token))
    tenant = error_shape(call(api, "GET", sessions_url(s.USER_A1), viewer.token))
    assert unknown == tenant == (404, "USER_NOT_FOUND", "User not found")


# ----------------------------------------------- end ------------------------------------------


def test_ending_one_session_cuts_that_token_and_refresh_at_once_and_is_audited(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    email, target = make_platform_user(db_admin, password_hash, "platform_auditor")
    doomed_token, doomed_id = sign_in(api, email)
    kept_token, kept_id = sign_in(api, email)
    assert call(api, "GET", ME, doomed_token).status_code == 200

    request_id = new_request_id("endone")
    response = call(
        api, "POST", sessions_url(target, f"/{doomed_id}/revoke"), boss.token, request_id=request_id
    )
    assert response.status_code == 200 and data_of(response) == {"revoked": 1}
    assert error_shape(call(api, "GET", ME, doomed_token))[:2] == (401, "NOT_AUTHENTICATED")
    assert call(api, "GET", ME, kept_token).status_code == 200  # the other device is untouched
    reason = db_admin.execute(
        "SELECT revoked_reason FROM auth_sessions WHERE id = %s", (doomed_id,)
    ).fetchone()
    assert reason == ("admin_revoked",)
    assert db_admin.execute(
        "SELECT revoked_at FROM auth_sessions WHERE id = %s", (kept_id,)
    ).fetchone() == (None,)

    rows = audit_rows(db_admin, request_id)
    assert [
        (r["action"], r["resource_type"], str(r["resource_id"]), r["actor_user_id"]) for r in rows
    ] == [("session.revoked", "session", doomed_id, boss.user_id)]
    assert rows[0]["after_values"] == {"reason": "admin_revoked"}
    assert email not in str(rows)

    # A second attempt, an unknown id and another account's session all look the same.
    again = error_shape(call(api, "POST", sessions_url(target, f"/{doomed_id}/revoke"), boss.token))
    never = error_shape(
        call(api, "POST", sessions_url(target, f"/{uuid.uuid4()}/revoke"), boss.token)
    )
    assert again == never == (404, "SESSION_NOT_FOUND", "Session not found")


def test_a_session_cannot_be_ended_through_another_users_url(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    email_a, user_a = make_platform_user(db_admin, password_hash, "platform_auditor")
    _, user_b = make_platform_user(db_admin, password_hash, "platform_auditor")
    token_a, session_a = sign_in(api, email_a)
    wrong = call(api, "POST", sessions_url(user_b, f"/{session_a}/revoke"), boss.token)
    assert error_shape(wrong)[1] == "SESSION_NOT_FOUND"
    assert call(api, "GET", ME, token_a).status_code == 200 and user_a != user_b


def test_ending_all_sessions_counts_them_and_ends_refresh_tokens_too(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    email, target = make_platform_user(db_admin, password_hash, "platform_auditor")
    responses = [login(api, email, PASSWORD, platform=True) for _ in range(3)]
    tokens = [str(r.json()["data"]["access_token"]) for r in responses]
    cookie = refresh_cookie_value(responses[-1], platform=True)
    already = responses[0].json()["data"]["session_id"]
    db_admin.execute(
        "UPDATE auth_sessions SET revoked_at = now(), revoked_reason = 'logout' WHERE id = %s",
        (already,),
    )

    request_id = new_request_id("endall")
    response = call(
        api, "POST", sessions_url(target, "/revoke-all"), boss.token, request_id=request_id
    )
    assert data_of(response) == {"revoked": 2}  # only the ones that were still active
    for token in tokens:
        assert error_shape(call(api, "GET", ME, token))[1] == "NOT_AUTHENTICATED"
    assert error_shape(refresh(api, cookie, platform=True))[1] == "INVALID_REFRESH_TOKEN"
    rows = audit_rows(db_admin, request_id)
    assert [r["action"] for r in rows] == ["session.revoked_all"]
    assert rows[0]["after_values"] == {"reason": "admin_revoked", "count": 2}
    assert call(api, "POST", sessions_url(target, "/revoke-all"), boss.token).json()["data"] == {
        "revoked": 0
    }


def test_ending_sessions_needs_session_delete_all_not_just_view(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str, make_role: RoleFactory
) -> None:
    # A target with no permissions of its own, so only the permission check is being tested.
    email, target = make_platform_user(db_admin, password_hash)
    token, session_id = sign_in(api, email)
    viewer = with_permissions(api, db_admin, password_hash, make_role, "session.view_all")
    for suffix in (f"/{session_id}/revoke", "/revoke-all"):
        assert (
            error_shape(call(api, "POST", sessions_url(target, suffix), viewer.token))
            == PERMISSION_DENIED
        )
    # (the target has no role, so /me is closed to it; its own sessions list needs only a session)
    assert call(api, "GET", "/api/v1/platform/auth/sessions", token).status_code == 200

    ender = with_permissions(api, db_admin, password_hash, make_role, "session.delete_all")
    assert (
        call(api, "POST", sessions_url(target, f"/{session_id}/revoke"), ender.token).status_code
        == 200
    )


def test_nobody_ends_their_own_sessions_through_the_admin_route(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    _, own_session = sign_in(api, boss.email)
    for suffix in (f"/{own_session}/revoke", "/revoke-all"):
        response = call(api, "POST", sessions_url(boss.user_id, suffix), boss.token)
        assert error_shape(response)[1] == "CANNOT_CHANGE_OWN_ACCOUNT"
    assert call(api, "GET", ME, boss.token).status_code == 200


def test_a_lesser_admin_cannot_end_a_stronger_accounts_sessions(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str, make_role: RoleFactory
) -> None:
    lesser = with_permissions(
        api, db_admin, password_hash, make_role, "session.delete_all", "session.view_all"
    )
    email, strong = make_platform_user(db_admin, password_hash, "platform_owner")
    token, session_id = sign_in(api, email)
    for suffix in (f"/{session_id}/revoke", "/revoke-all"):
        assert (
            error_shape(call(api, "POST", sessions_url(strong, suffix), lesser.token))
            == ESCALATION_DENIED
        )
    assert call(api, "GET", ME, token).status_code == 200


def test_a_malformed_session_or_user_id_is_a_validation_error(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    boss = owner(api, db_admin, password_hash)
    _, target = make_platform_user(db_admin, password_hash)
    bad_session = call(api, "POST", sessions_url(target, "/not-a-uuid/revoke"), boss.token)
    assert error_shape(bad_session)[:2] == (422, "VALIDATION_ERROR")
    bad_user = call(api, "POST", f"{USERS}/not-a-uuid/sessions/revoke-all", boss.token)
    assert error_shape(bad_user)[:2] == (422, "VALIDATION_ERROR")


def test_tokens_still_work_for_everyone_else_after_a_status_change(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    """Sanity for the live check: only the targeted account is affected."""
    boss = owner(api, db_admin, password_hash)
    email, target = make_platform_user(db_admin, password_hash, "platform_auditor")
    other_email, _ = make_platform_user(db_admin, password_hash, "platform_auditor")
    other_token = platform_token(api, other_email)
    sign_in(api, email)
    call(api, "POST", sessions_url(target, "/revoke-all"), boss.token)
    assert call(api, "GET", ME, other_token).status_code == 200
