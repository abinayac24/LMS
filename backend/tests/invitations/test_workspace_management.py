"""Workspace admin invitation management: /api/v1/workspaces/{workspace_id}/invitations.

User A1 administers workspace A1 once its role holds the invitation permissions (`invitation_perms`).
"""

import json
import uuid
from collections.abc import Callable
from typing import Any

import psycopg
import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.redis_client import get_redis
from app.invitations import management
from app.workers import queue
from scripts import seed_test_tenants as s
from tests.auth.helpers import error_shape
from tests.invitations.conftest import call, invitation_row, new_key, unique_email

TokenFor = Callable[[uuid.UUID], str]
PERMISSION_DENIED = (403, "PERMISSION_DENIED", "You do not have permission to do this")
WORKSPACE_DENIED = (403, "WORKSPACE_ACCESS_DENIED", "Workspace access denied")


def base(workspace: uuid.UUID) -> str:
    return f"/api/v1/workspaces/{workspace}/invitations"


def payload(email: str | None = None, role: uuid.UUID = s.ROLE_A1, **extra: Any) -> dict[str, Any]:
    return {"email": email or unique_email(), "role_id": str(role), **extra}


def queued() -> list[dict[str, Any]]:
    return [json.loads(raw) for raw in get_redis().lrange(queue.READY, 0, -1)]


def create(
    api: TestClient, token: str, workspace: uuid.UUID, body: dict[str, Any], key: str | None = None
) -> Any:
    return call(api, "POST", base(workspace), token, json=body, key=key or new_key())


# --------------------------------------------- create -----------------------------------------


@pytest.mark.usefixtures("invitation_perms")
def test_a_workspace_admin_invites_into_their_own_workspace(
    api: TestClient, token_for: TokenFor, db_admin: "psycopg.Connection[Any]"
) -> None:
    body = payload()
    response = create(api, token_for(s.USER_A1), s.WS_A1, body)
    assert response.status_code == 201, response.text
    data = response.json()["data"]
    # The organization and workspace come from the proven context, not from the request.
    assert (data["scope"], data["organization_id"], data["workspace_id"]) == (
        "workspace",
        str(s.ORG_A),
        str(s.WS_A1),
    )
    assert data["email_queued"] is True and "token" not in response.text.lower()
    row = invitation_row(db_admin, data["id"])
    assert row["status"] == "PENDING" and row["role_id"] == s.ROLE_A1
    [job] = queued()
    assert job["payload"]["workspace_id"] == str(s.WS_A1) and body["email"] not in json.dumps(job)
    events = db_admin.execute(
        "SELECT action, organization_id, workspace_id, actor_user_id FROM audit_events"
        " WHERE resource_id = %s",
        (data["id"],),
    ).fetchall()
    assert events == [("invitation.created", s.ORG_A, s.WS_A1, s.USER_A1)]


def test_without_the_permission_nothing_is_created(
    api: TestClient, token_for: TokenFor, db_admin: "psycopg.Connection[Any]"
) -> None:
    before = db_admin.execute("SELECT count(*) FROM invitations").fetchone()
    response = create(api, token_for(s.USER_A1), s.WS_A1, payload())  # teacher: courses.view only
    assert error_shape(response) == PERMISSION_DENIED
    assert db_admin.execute("SELECT count(*) FROM invitations").fetchone() == before
    assert queued() == []


@pytest.mark.usefixtures("invitation_perms")
def test_the_body_cannot_name_a_workspace_organization_or_status(
    api: TestClient, token_for: TokenFor
) -> None:
    token = token_for(s.USER_A1)
    for extra in (
        {"workspace_id": str(s.WS_A2)},
        {"organization_id": str(s.ORG_B)},
        {"scope": "organization"},
        {"status": "ACCEPTED"},
        {"invited_by": str(s.USER_B1)},
    ):
        assert create(api, token, s.WS_A1, {**payload(), **extra}).status_code == 422
    assert queued() == []


@pytest.mark.usefixtures("invitation_perms")
def test_a_role_of_another_workspace_or_an_organization_role_is_refused(
    api: TestClient, token_for: TokenFor
) -> None:
    token = token_for(s.USER_A1)
    for role in (s.ROLE_A2, s.ROLE_B1, s.ROLE_ORG_A, s.ROLE_PLATFORM, uuid.uuid4()):
        response = create(api, token, s.WS_A1, payload(role=role))
        assert error_shape(response)[:2] == (422, "INVALID_ROLE"), role
    assert queued() == []


@pytest.mark.usefixtures("invitation_perms")
def test_a_workspace_admin_cannot_act_in_workspaces_they_do_not_belong_to(
    api: TestClient, token_for: TokenFor, db_admin: "psycopg.Connection[Any]"
) -> None:
    token = token_for(s.USER_A1)
    before = db_admin.execute("SELECT count(*) FROM invitations").fetchone()
    for workspace, role in ((s.WS_A2, s.ROLE_A2), (s.WS_B1, s.ROLE_B1), (uuid.uuid4(), s.ROLE_A1)):
        response = create(api, token, workspace, payload(role=role))
        assert error_shape(response) == WORKSPACE_DENIED
    assert db_admin.execute("SELECT count(*) FROM invitations").fetchone() == before


@pytest.mark.usefixtures("invitation_perms")
def test_email_is_normalized_and_a_duplicate_pending_invitation_is_refused(
    api: TestClient, token_for: TokenFor
) -> None:
    token, email = token_for(s.USER_A1), unique_email("case")
    first = create(api, token, s.WS_A1, payload(email=email.upper()))
    assert first.status_code == 201 and first.json()["data"]["email"] == email
    again = create(api, token, s.WS_A1, payload(email=email))
    assert error_shape(again)[:2] == (409, "INVITATION_ALREADY_PENDING")
    assert create(api, token, s.WS_A1, payload(email="not-an-email")).status_code == 422


@pytest.mark.usefixtures("invitation_perms")
def test_idempotency_is_scoped_to_the_actor_and_the_workspace(
    api: TestClient, token_for: TokenFor
) -> None:
    key = new_key()
    body_a1 = payload()
    first = create(api, token_for(s.USER_A1), s.WS_A1, body_a1, key)
    replay = create(api, token_for(s.USER_A1), s.WS_A1, body_a1, key)
    assert first.json()["data"]["id"] == replay.json()["data"]["id"]
    # Another user (multi) with the same client-chosen key is a different slot: a real create.
    other = create(api, token_for(s.USER_MULTI), s.WS_A1, payload(), key)
    assert other.status_code == 201 and other.json()["data"]["id"] != first.json()["data"]["id"]
    # The same user in another workspace is a different slot too.
    third = create(api, token_for(s.USER_MULTI), s.WS_A2, payload(role=s.ROLE_A2), key)
    assert third.status_code == 201
    assert len(queued()) == 3


# ------------------------------------------ read / list / IDOR --------------------------------


@pytest.mark.usefixtures("invitation_perms")
def test_a_workspace_admin_sees_only_their_workspaces_invitations(
    api: TestClient, token_for: TokenFor, db_admin: "psycopg.Connection[Any]"
) -> None:
    mine = create(api, token_for(s.USER_A1), s.WS_A1, payload()).json()["data"]["id"]
    theirs = create(api, token_for(s.USER_A2), s.WS_A2, payload(role=s.ROLE_A2)).json()["data"][
        "id"
    ]

    listing = call(api, "GET", base(s.WS_A1), token_for(s.USER_A1), params={"page_size": 100})
    ids = {row["id"] for row in listing.json()["data"]}
    assert mine in ids and theirs not in ids
    assert {row["workspace_id"] for row in listing.json()["data"]} == {str(s.WS_A1)}
    # The seeded A2 invitations are invisible too, and total counts only A1's rows.
    assert str(s.INV_WS_A2_REVOKED) not in ids
    own = db_admin.execute(
        "SELECT count(*) FROM invitations WHERE workspace_id = %s", (s.WS_A1,)
    ).fetchone()
    assert listing.json()["meta"]["total"] == own[0]  # type: ignore[index]

    # Direct reads of another workspace's invitation: not found through the own path...
    assert call(api, "GET", f"{base(s.WS_A1)}/{theirs}", token_for(s.USER_A1)).status_code == 404
    # ...and refused outright through the other workspace's path (not a member there).
    assert (
        error_shape(call(api, "GET", f"{base(s.WS_A2)}/{theirs}", token_for(s.USER_A1)))
        == WORKSPACE_DENIED
    )
    # A same-organization sibling admin cannot see A1's either.
    assert call(api, "GET", f"{base(s.WS_A2)}/{mine}", token_for(s.USER_A2)).status_code == 404


@pytest.mark.usefixtures("invitation_perms")
def test_resend_and_revoke_cannot_reach_another_workspaces_invitation(
    api: TestClient, token_for: TokenFor, db_admin: "psycopg.Connection[Any]"
) -> None:
    theirs = create(api, token_for(s.USER_A2), s.WS_A2, payload(role=s.ROLE_A2)).json()["data"][
        "id"
    ]
    token = token_for(s.USER_A1)
    resend = call(api, "POST", f"{base(s.WS_A1)}/{theirs}/resend", token, key=new_key())
    assert error_shape(resend)[:2] == (404, "INVITATION_NOT_FOUND")
    revoke = call(api, "POST", f"{base(s.WS_A1)}/{theirs}/revoke", token)
    assert error_shape(revoke)[:2] == (404, "INVITATION_NOT_FOUND")
    row = invitation_row(db_admin, theirs)
    assert (row["status"], row["token_version"]) == ("PENDING", 1)


@pytest.mark.usefixtures("invitation_perms")
def test_the_organization_scope_invitation_is_not_reachable_from_a_workspace(
    api: TestClient, token_for: TokenFor
) -> None:
    # The seeded organization-level invitation exists in the same organization.
    path = f"{base(s.WS_A1)}/{s.INV_ORG_A}"
    assert call(api, "GET", path, token_for(s.USER_A1)).status_code == 404
    assert call(api, "POST", f"{path}/revoke", token_for(s.USER_A1)).status_code == 404


@pytest.mark.usefixtures("invitation_perms")
def test_resend_and_revoke_work_inside_the_own_workspace(
    api: TestClient, token_for: TokenFor, db_admin: "psycopg.Connection[Any]"
) -> None:
    token = token_for(s.USER_A1)
    created = create(api, token, s.WS_A1, payload()).json()["data"]["id"]
    resent = call(api, "POST", f"{base(s.WS_A1)}/{created}/resend", token, key=new_key())
    assert resent.status_code == 200 and resent.json()["data"]["resend_count"] == 1
    assert invitation_row(db_admin, created)["token_version"] == 2
    revoked = call(api, "POST", f"{base(s.WS_A1)}/{created}/revoke", token)
    assert revoked.status_code == 200 and revoked.json()["data"]["status"] == "REVOKED"
    actions = db_admin.execute(
        "SELECT action FROM audit_events WHERE resource_id = %s ORDER BY occurred_at", (created,)
    ).fetchall()
    assert [a[0] for a in actions] == [
        "invitation.created",
        "invitation.resent",
        "invitation.revoked",
    ]


@pytest.mark.usefixtures("invitation_perms")
def test_each_route_checks_its_own_permission(
    api: TestClient, token_for: TokenFor, db_admin: "psycopg.Connection[Any]"
) -> None:
    created = create(api, token_for(s.USER_A1), s.WS_A1, payload()).json()["data"]["id"]
    db_admin.execute(
        "DELETE FROM role_permissions WHERE role_id = %s AND permission_id IN"
        " (SELECT id FROM permissions WHERE code IN ('invitation.update', 'invitation.delete'))",
        (s.ROLE_A1,),
    )
    token = token_for(s.USER_A1)
    assert call(api, "GET", base(s.WS_A1), token).status_code == 200  # view_all still held
    resend = call(api, "POST", f"{base(s.WS_A1)}/{created}/resend", token, key=new_key())
    assert error_shape(resend) == PERMISSION_DENIED
    assert (
        error_shape(call(api, "POST", f"{base(s.WS_A1)}/{created}/revoke", token))
        == PERMISSION_DENIED
    )


# --------------------------------- email after commit, failures --------------------------------


@pytest.mark.usefixtures("invitation_perms")
def test_the_email_is_queued_only_after_the_invitation_is_committed(
    api: TestClient,
    token_for: TokenFor,
    db_admin: "psycopg.Connection[Any]",
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: list[bool] = []
    real = queue.enqueue

    def spy(job: str, job_payload: dict[str, Any]) -> None:
        # A DIFFERENT connection must already see the committed row when the job is queued.
        found = db_admin.execute(
            "SELECT status FROM invitations WHERE id = %s", (job_payload["invitation_id"],)
        ).fetchone()
        seen.append(found == ("PENDING",))
        real(job, job_payload)

    monkeypatch.setattr(queue, "enqueue", spy)
    assert create(api, token_for(s.USER_A1), s.WS_A1, payload()).status_code == 201
    assert seen == [True]


@pytest.mark.usefixtures("invitation_perms")
def test_a_rolled_back_create_sends_nothing(
    api: TestClient,
    token_for: TokenFor,
    db_admin: "psycopg.Connection[Any]",
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def boom(*args: object, **kwargs: object) -> None:
        raise RuntimeError("audit failed after the insert")

    monkeypatch.setattr(management, "write_audit_event", boom)
    body = payload()
    assert create(api, token_for(s.USER_A1), s.WS_A1, body).status_code == 500
    gone = db_admin.execute(
        "SELECT count(*) FROM invitations WHERE email = %s", (body["email"],)
    ).fetchone()
    assert gone == (0,)
    assert queued() == []


@pytest.mark.usefixtures("invitation_perms")
def test_a_queue_outage_after_the_commit_keeps_the_invitation_and_says_so(
    api: TestClient,
    token_for: TokenFor,
    db_admin: "psycopg.Connection[Any]",
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def down(job: str, job_payload: dict[str, Any]) -> None:
        raise queue.QueueUnavailableError

    monkeypatch.setattr(queue, "enqueue", down)
    response = create(api, token_for(s.USER_A1), s.WS_A1, payload())
    assert response.status_code == 201 and response.json()["data"]["email_queued"] is False
    assert invitation_row(db_admin, response.json()["data"]["id"])["status"] == "PENDING"


@pytest.mark.usefixtures("invitation_perms")
def test_create_fails_closed_without_redis_and_creates_nothing(
    api: TestClient,
    token_for: TokenFor,
    db_admin: "psycopg.Connection[Any]",
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    token = token_for(s.USER_A1)
    monkeypatch.setenv("AGNOHIRE_REDIS_URL", "redis://localhost:1/0")
    get_settings.cache_clear()
    get_redis.cache_clear()
    body = payload()
    response = create(api, token, s.WS_A1, body)
    assert error_shape(response)[:2] == (503, "SERVICE_UNAVAILABLE")
    gone = db_admin.execute(
        "SELECT count(*) FROM invitations WHERE email = %s", (body["email"],)
    ).fetchone()
    assert gone == (0,)
