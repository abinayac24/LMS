"""Super Admin invitation management over real HTTP: /api/v1/platform/invitations."""

import json
from typing import Any

import psycopg
import pytest
from fastapi.testclient import TestClient

from app.core.redis_client import get_redis
from app.workers import queue
from scripts import seed_test_tenants as s
from tests.auth.helpers import EMAIL_A1, EMAIL_PLATFORM, error_shape, login
from tests.invitations.conftest import (
    call,
    invitation_row,
    new_key,
    token_of,
    unique_email,
)

BASE = "/api/v1/platform/invitations"
PERMISSION_DENIED = (403, "PERMISSION_DENIED", "You do not have permission to do this")
PLATFORM_ROLE = "platform_auditor"


def platform_role_id(conn: "psycopg.Connection[Any]", code: str = PLATFORM_ROLE) -> str:
    row = conn.execute(
        "SELECT id FROM roles WHERE scope = 'platform' AND code = %s", (code,)
    ).fetchone()
    assert row is not None
    return str(row[0])


def body(scope: str = "workspace", email: str | None = None, **extra: Any) -> dict[str, Any]:
    base: dict[str, Any] = {"scope": scope, "email": email or unique_email()}
    if scope == "workspace":
        base.update(organization_id=str(s.ORG_A), workspace_id=str(s.WS_A1), role_id=str(s.ROLE_A1))
    elif scope == "organization":
        base.update(organization_id=str(s.ORG_A), role_id=str(s.ROLE_ORG_A))
    base.update(extra)
    return base


def create(api: TestClient, token: str, payload: dict[str, Any], key: str | None = None) -> Any:
    return call(api, "POST", BASE, token, json=payload, key=key or new_key())


def queued_jobs() -> list[dict[str, Any]]:
    return [json.loads(raw) for raw in get_redis().lrange(queue.READY, 0, -1)]


# ------------------------------------------------ create --------------------------------------


@pytest.mark.parametrize("scope", ["workspace", "organization"])
def test_create_issues_a_pending_invitation_and_queues_the_email(
    api: TestClient, owner_token: str, db_admin: "psycopg.Connection[Any]", scope: str
) -> None:
    payload = body(scope)
    response = create(api, owner_token, payload)
    assert response.status_code == 201, response.text
    data = response.json()["data"]
    assert data["status"] == "PENDING" and data["scope"] == scope
    assert data["email"] == payload["email"] and data["email_queued"] is True
    row = invitation_row(db_admin, data["id"])
    assert (row["status"], row["token_version"], row["resend_count"]) == ("PENDING", 1, 0)
    # The token is never part of the response, and its hash is not readable by the API roles.
    assert "token" not in response.text.lower() and "hash" not in response.text.lower()
    [job] = queued_jobs()
    assert job["job"] == "invitation.email" and job["attempt"] == 0
    assert job["payload"]["invitation_id"] == data["id"] and job["payload"]["token_version"] == 1
    # The queue holds identifiers only: no address, no token, no link.
    assert payload["email"] not in json.dumps(job)
    assert token_of(data["id"]) not in json.dumps(job)


def test_create_for_the_platform_scope(
    api: TestClient, owner_token: str, db_admin: "psycopg.Connection[Any]"
) -> None:
    payload = {"scope": "platform", "email": unique_email(), "role_id": platform_role_id(db_admin)}
    response = create(api, owner_token, payload)
    assert response.status_code == 201 and response.json()["data"]["scope"] == "platform"


def test_create_writes_an_audit_event_without_personal_data(
    api: TestClient, owner_token: str, db_admin: "psycopg.Connection[Any]"
) -> None:
    payload = body()
    invitation_id = create(api, owner_token, payload).json()["data"]["id"]
    rows = db_admin.execute(
        "SELECT action, resource_type, organization_id, workspace_id, after_values::text"
        " FROM audit_events WHERE resource_id = %s",
        (invitation_id,),
    ).fetchall()
    assert [r[0] for r in rows] == ["invitation.created"]
    assert rows[0][2:4] == (s.ORG_A, s.WS_A1)
    assert payload["email"] not in str(rows)


def test_permissions_gate_every_route(
    api: TestClient, owner_token: str, auditor_token: str
) -> None:
    invitation_id = create(api, owner_token, body()).json()["data"]["id"]
    for method, path, kwargs in (
        ("POST", BASE, {"json": body(), "key": new_key()}),
        ("GET", BASE, {}),
        ("GET", f"{BASE}/{invitation_id}", {}),
        ("POST", f"{BASE}/{invitation_id}/resend", {"key": new_key()}),
        ("POST", f"{BASE}/{invitation_id}/revoke", {}),
    ):
        # The auditor is a real Super Admin but its role holds no invitation permission...
        assert error_shape(call(api, method, path, auditor_token, **kwargs)) == PERMISSION_DENIED
        # ...and without a token there is no identity at all.
        assert call(api, method, path, None, **kwargs).status_code == 401


def test_a_tenant_token_never_reaches_the_platform_routes(api: TestClient) -> None:
    token = str(login(api, EMAIL_A1).json()["data"]["access_token"])
    assert call(api, "GET", BASE, token).status_code == 401


def test_a_platform_account_without_a_role_is_refused(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    from tests.auth.test_platform_actor import make_platform_user, platform_token

    email, _ = make_platform_user(db_admin, password_hash)
    response = call(api, "GET", BASE, platform_token(api, email))
    assert error_shape(response) == (403, "PLATFORM_ACCESS_DENIED", "Platform access denied")


# ------------------------------------------ validation ----------------------------------------


@pytest.mark.parametrize(
    "mutate",
    [
        {"scope": "platform"},  # platform scope must carry no organization/workspace
        {"organization_id": None},  # workspace scope needs both
        {"workspace_id": None},
        {"status": "ACCEPTED"},  # unknown fields are refused, never trusted
        {"token_hash": "a" * 64},
        {"invited_by": "00000000-0000-0000-0000-000000000001"},
        {"email": "not-an-email"},
        {"role_id": "not-a-uuid"},
    ],
)
def test_malformed_requests_are_rejected_before_any_work(
    api: TestClient, owner_token: str, db_admin: "psycopg.Connection[Any]", mutate: dict[str, Any]
) -> None:
    payload = body()
    payload.update(mutate)
    if mutate.get("scope") == "platform":
        payload["role_id"] = platform_role_id(db_admin)
    before = db_admin.execute("SELECT count(*) FROM invitations").fetchone()
    assert create(api, owner_token, payload).status_code == 422
    assert db_admin.execute("SELECT count(*) FROM invitations").fetchone() == before
    assert queued_jobs() == []


def test_the_database_refuses_inconsistent_targets_and_roles(
    api: TestClient, owner_token: str, db_admin: "psycopg.Connection[Any]"
) -> None:
    mismatched = body(organization_id=str(s.ORG_B))  # workspace A1 does not belong to org B
    assert error_shape(create(api, owner_token, mismatched))[1] == "INVALID_INVITATION_TARGET"
    unknown_org = body("organization", organization_id="11111111-1111-1111-1111-111111111111")
    assert error_shape(create(api, owner_token, unknown_org))[1] == "INVALID_INVITATION_TARGET"
    wrong_scope_role = body(role_id=platform_role_id(db_admin))
    assert error_shape(create(api, owner_token, wrong_scope_role))[1] == "INVALID_ROLE"
    other_workspace_role = body(role_id=str(s.ROLE_A2))  # a role of workspace A2 used on A1
    assert error_shape(create(api, owner_token, other_workspace_role))[1] == "INVALID_ROLE"
    other_org_role = body("organization", role_id=str(s.ROLE_B1))
    assert error_shape(create(api, owner_token, other_org_role))[1] == "INVALID_ROLE"
    assert queued_jobs() == []


def test_the_account_type_rule(
    api: TestClient, owner_token: str, db_admin: "psycopg.Connection[Any]"
) -> None:
    not_possible = (
        409,
        "INVITATION_NOT_POSSIBLE",
        "An invitation cannot be created for this email address",
    )
    platform_payload = {"scope": "platform", "role_id": platform_role_id(db_admin)}
    # A platform invitation needs an email with no account at all.
    assert (
        error_shape(create(api, owner_token, {**platform_payload, "email": EMAIL_A1}))
        == not_possible
    )
    assert (
        error_shape(create(api, owner_token, {**platform_payload, "email": EMAIL_PLATFORM}))
        == not_possible
    )
    # A tenant invitation is fine for a tenant account (the existing-account path)...
    assert (
        create(
            api,
            owner_token,
            body(email=EMAIL_A1, workspace_id=str(s.WS_A2), role_id=str(s.ROLE_A2)),
        ).status_code
        == 201
    )
    # ...but never for a platform account (they need a second email, ADR-0024).
    assert error_shape(create(api, owner_token, body(email=EMAIL_PLATFORM))) == not_possible


def test_one_pending_invitation_per_target_and_email(api: TestClient, owner_token: str) -> None:
    payload = body()
    assert create(api, owner_token, payload).status_code == 201
    again = create(api, owner_token, {**payload, "email": payload["email"].upper()})
    assert error_shape(again)[:2] == (409, "INVITATION_ALREADY_PENDING")


# ---------------------------------------------- idempotency -----------------------------------


def test_create_requires_a_valid_idempotency_key(api: TestClient, owner_token: str) -> None:
    for key in (None, "short", "has space in it"):
        response = call(api, "POST", BASE, owner_token, json=body(), key=key)
        assert error_shape(response)[1] == "IDEMPOTENCY_KEY_REQUIRED"
    assert queued_jobs() == []


def test_the_same_key_and_request_creates_one_invitation_and_one_email(
    api: TestClient, owner_token: str, db_admin: "psycopg.Connection[Any]"
) -> None:
    payload, key = body(), new_key()
    first = create(api, owner_token, payload, key)
    second = create(api, owner_token, payload, key)
    assert first.status_code == second.status_code == 201
    assert first.json()["data"]["id"] == second.json()["data"]["id"]
    assert second.json()["data"].get("email_queued") is None  # nothing was queued by the replay
    assert len(queued_jobs()) == 1
    count = db_admin.execute(
        "SELECT count(*) FROM invitations WHERE email = %s", (payload["email"],)
    ).fetchone()
    assert count == (1,)


def test_the_same_key_for_a_different_request_is_refused(api: TestClient, owner_token: str) -> None:
    key = new_key()
    assert create(api, owner_token, body(), key).status_code == 201
    response = create(api, owner_token, body(), key)  # different email, same key
    assert error_shape(response)[:2] == (422, "IDEMPOTENCY_KEY_REUSED")


def test_a_failed_create_releases_the_key_for_a_corrected_retry(
    api: TestClient, owner_token: str
) -> None:
    key = new_key()
    bad = body(role_id=str(s.ROLE_A2))
    assert error_shape(create(api, owner_token, bad, key))[1] == "INVALID_ROLE"
    fixed = {**bad, "role_id": str(s.ROLE_A1)}
    assert create(api, owner_token, fixed, key).status_code == 201


# ------------------------------------------- read / list --------------------------------------


def test_get_and_list_never_expose_the_token_or_its_hash(api: TestClient, owner_token: str) -> None:
    created = create(api, owner_token, body()).json()["data"]
    one = call(api, "GET", f"{BASE}/{created['id']}", owner_token)
    assert one.status_code == 200 and one.json()["data"]["id"] == created["id"]
    listing = call(api, "GET", BASE, owner_token)
    assert listing.status_code == 200
    for text in (one.text, listing.text):
        assert "token" not in text.lower() and "hash" not in text.lower()
    assert (
        call(api, "GET", f"{BASE}/00000000-0000-0000-0000-000000000042", owner_token).status_code
        == 404
    )


def test_list_paginates_sorts_and_filters(api: TestClient, owner_token: str) -> None:
    emails = [unique_email("zz-list") for _ in range(3)]
    for email in emails:
        assert create(api, owner_token, body(email=email)).status_code == 201
    page = call(
        api,
        "GET",
        BASE,
        owner_token,
        params={"page_size": 2, "sort_by": "email", "sort_order": "asc"},
    )
    meta = page.json()["meta"]
    assert page.status_code == 200 and len(page.json()["data"]) == 2
    assert meta["page_size"] == 2 and meta["total"] >= 3
    by_email = call(api, "GET", BASE, owner_token, params={"email": emails[1].upper()})
    assert [row["email"] for row in by_email.json()["data"]] == [emails[1]]
    assert call(api, "GET", BASE, owner_token, params={"status": "PENDING"}).status_code == 200
    only_workspace = call(
        api, "GET", BASE, owner_token, params={"scope": "workspace", "page_size": 100}
    )
    assert {row["scope"] for row in only_workspace.json()["data"]} == {"workspace"}


@pytest.mark.parametrize(
    "params",
    [
        {"sort_by": "token_hash"},  # sort fields are an allow-list
        {"sort_by": "email; DROP TABLE invitations"},
        {"status": "DELETED"},
        {"scope": "galaxy"},
    ],
)
def test_list_rejects_unsupported_sort_and_filter_values(
    api: TestClient, owner_token: str, params: dict[str, str]
) -> None:
    assert call(api, "GET", BASE, owner_token, params=params).status_code == 422


# --------------------------------------- resend and revoke ------------------------------------


def preview(api: TestClient, token: str) -> Any:
    api.cookies.clear()
    return api.post("/api/v1/invitations/preview", json={"token": token})


def test_resend_rotates_the_token_and_the_old_link_stops_working(
    api: TestClient, owner_token: str, db_admin: "psycopg.Connection[Any]"
) -> None:
    created = create(api, owner_token, body()).json()["data"]
    old, new = token_of(created["id"], 1), token_of(created["id"], 2)
    assert preview(api, old).status_code == 200
    queue_before = len(queued_jobs())

    response = call(api, "POST", f"{BASE}/{created['id']}/resend", owner_token, key=new_key())
    assert response.status_code == 200, response.text
    assert (
        response.json()["data"]["resend_count"] == 1
        and response.json()["data"]["email_queued"] is True
    )
    row = invitation_row(db_admin, created["id"])
    assert (row["token_version"], row["resend_count"]) == (2, 1)
    assert preview(api, old).status_code == 400  # the old link is dead
    assert preview(api, new).status_code == 200
    assert len(queued_jobs()) == queue_before + 1
    assert queued_jobs()[-1]["payload"]["token_version"] == 2


def test_resend_is_idempotent_per_key(api: TestClient, owner_token: str) -> None:
    created = create(api, owner_token, body()).json()["data"]
    key = new_key()
    path = f"{BASE}/{created['id']}/resend"
    assert call(api, "POST", path, owner_token, key=key).status_code == 200
    jobs = len(queued_jobs())
    again = call(api, "POST", path, owner_token, key=key)
    assert again.status_code == 200 and again.json()["data"]["resend_count"] == 1
    assert len(queued_jobs()) == jobs  # no second email, no second rotation


def test_resend_needs_a_key_and_a_pending_invitation(api: TestClient, owner_token: str) -> None:
    created = create(api, owner_token, body()).json()["data"]
    path = f"{BASE}/{created['id']}/resend"
    assert error_shape(call(api, "POST", path, owner_token))[1] == "IDEMPOTENCY_KEY_REQUIRED"
    unknown = f"{BASE}/00000000-0000-0000-0000-000000000042/resend"
    assert (
        error_shape(call(api, "POST", unknown, owner_token, key=new_key()))[1]
        == "INVITATION_NOT_FOUND"
    )
    call(api, "POST", f"{BASE}/{created['id']}/revoke", owner_token)
    revoked = call(api, "POST", path, owner_token, key=new_key())
    assert error_shape(revoked)[:2] == (409, "INVITATION_NOT_PENDING")


def test_revoke_kills_the_token_and_is_audited(
    api: TestClient, owner_token: str, db_admin: "psycopg.Connection[Any]"
) -> None:
    created = create(api, owner_token, body()).json()["data"]
    response = call(api, "POST", f"{BASE}/{created['id']}/revoke", owner_token)
    assert response.status_code == 200 and response.json()["data"]["status"] == "REVOKED"
    assert preview(api, token_of(created["id"])).status_code == 400
    actions = db_admin.execute(
        "SELECT action FROM audit_events WHERE resource_id = %s ORDER BY occurred_at",
        (created["id"],),
    ).fetchall()
    assert [a[0] for a in actions] == ["invitation.created", "invitation.revoked"]
    # Revoking again, or an unknown id, is a clear error.
    again = call(api, "POST", f"{BASE}/{created['id']}/revoke", owner_token)
    assert error_shape(again)[:2] == (409, "INVITATION_NOT_PENDING")
    unknown = f"{BASE}/00000000-0000-0000-0000-000000000042/revoke"
    assert call(api, "POST", unknown, owner_token).status_code == 404


def test_an_accepted_invitation_cannot_be_revoked_or_resent(
    api: TestClient, owner_token: str
) -> None:
    accepted = f"{BASE}/{s.INV_WS_A2_ACCEPTED}"
    assert (
        error_shape(call(api, "POST", f"{accepted}/revoke", owner_token))[1]
        == "INVITATION_NOT_PENDING"
    )
    resend = call(api, "POST", f"{accepted}/resend", owner_token, key=new_key())
    assert error_shape(resend)[1] == "INVITATION_NOT_PENDING"
