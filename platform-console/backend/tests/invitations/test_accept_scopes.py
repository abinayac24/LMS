"""Accepting invitations of every scope: a new account, and an existing signed-in account.

Tokens are recomputed the way the email job does (id + version + server key); nothing stores them.
"""

import uuid
from collections.abc import Callable
from typing import Any

import psycopg
import pytest
from fastapi.testclient import TestClient
from httpx import Response

from scripts import seed_test_tenants as s
from tests.auth.helpers import EMAIL_A1, EMAIL_B1, EMAIL_PLATFORM, bearer, error_shape, login
from tests.auth.test_platform_actor import platform_token
from tests.invitations.conftest import (
    GOOD_PASSWORD,
    call,
    invitation_row,
    new_key,
    token_of,
    unique_email,
)

TokenFor = Callable[[uuid.UUID], str]
PLATFORM_BASE = "/api/v1/platform/invitations"
PREVIEW = "/api/v1/invitations/preview"
ACCEPT = "/api/v1/invitations/accept"
EXISTING = "/api/v1/invitations/accept-existing"
INVALID = (400, "INVALID_INVITATION", "This invitation link is invalid or has expired")


def invite(api: TestClient, owner_token: str, **fields: Any) -> str:
    body = {"scope": "workspace", "email": unique_email(), **fields}
    response = call(api, "POST", PLATFORM_BASE, owner_token, json=body, key=new_key())
    assert response.status_code == 201, response.text
    return str(response.json()["data"]["id"])


def workspace_fields(workspace: uuid.UUID, org: uuid.UUID, role: uuid.UUID) -> dict[str, str]:
    return {
        "organization_id": str(org),
        "workspace_id": str(workspace),
        "role_id": str(role),
    }


def post(api: TestClient, path: str, body: dict[str, Any], token: str | None = None) -> Response:
    api.cookies.clear()
    headers = bearer(token) if token else {}
    response: Response = api.post(path, json=body, headers=headers)
    return response


def accept_new(api: TestClient, token: str, name: str = "New Person") -> Response:
    return post(api, ACCEPT, {"token": token, "full_name": name, "password": GOOD_PASSWORD})


def email_of(conn: "psycopg.Connection[Any]", invitation_id: str) -> str:
    return str(invitation_row(conn, invitation_id)["email"])


# ----------------------------------------- new accounts ---------------------------------------


def test_a_workspace_invitation_can_no_longer_be_accepted_in_the_console(
    api: TestClient, owner_token: str, db_admin: "psycopg.Connection[Any]"
) -> None:
    """Customers' people are invited and onboarded in the LMS: the console refuses the link."""
    invitation_id = invite(api, owner_token, **workspace_fields(s.WS_A1, s.ORG_A, s.ROLE_A1))
    token = token_of(invitation_id)
    email = email_of(db_admin, invitation_id)

    shown = post(api, PREVIEW, {"token": token}).json()["data"]
    assert (shown["email"], shown["scope"], shown["account_exists"]) == (email, "workspace", False)

    assert error_shape(accept_new(api, token)) == INVALID
    assert db_admin.execute("SELECT count(*) FROM users WHERE email = %s", (email,)).fetchone() == (
        0,
    )
    assert invitation_row(db_admin, invitation_id)["status"] == "PENDING"


def test_an_organization_invitation_can_no_longer_be_accepted_in_the_console(
    api: TestClient, owner_token: str, db_admin: "psycopg.Connection[Any]"
) -> None:
    invitation_id = invite(
        api,
        owner_token,
        scope="organization",
        organization_id=str(s.ORG_A),
        role_id=str(s.ROLE_ORG_A),
    )
    token, email = token_of(invitation_id), email_of(db_admin, invitation_id)
    assert error_shape(accept_new(api, token)) == INVALID
    assert db_admin.execute("SELECT count(*) FROM users WHERE email = %s", (email,)).fetchone() == (
        0,
    )
    assert db_admin.execute(
        "SELECT count(*) FROM organization_memberships WHERE organization_id = %s AND user_id IN"
        " (SELECT id FROM users WHERE email = %s)",
        (s.ORG_A, email),
    ).fetchone() == (0,)
    assert invitation_row(db_admin, invitation_id)["status"] == "PENDING"


def test_a_platform_invitation_still_creates_a_platform_account(
    api: TestClient, owner_token: str, db_admin: "psycopg.Connection[Any]"
) -> None:
    role = db_admin.execute(
        "SELECT id FROM roles WHERE scope = 'platform' AND code = 'platform_auditor'"
    ).fetchone()[0]  # type: ignore[index]
    invitation_id = invite(api, owner_token, scope="platform", role_id=str(role))
    token, email = token_of(invitation_id), email_of(db_admin, invitation_id)
    accepted = accept_new(api, token)
    assert accepted.status_code == 200, accepted.text
    assert login(api, email, GOOD_PASSWORD, platform=True).status_code == 200
    assert login(api, email, GOOD_PASSWORD).status_code == 401  # never on the tenant surface


def test_weak_passwords_and_bad_tokens_are_refused_for_every_scope(
    api: TestClient, owner_token: str, db_admin: "psycopg.Connection[Any]"
) -> None:
    invitation_id = invite(api, owner_token, **workspace_fields(s.WS_A1, s.ORG_A, s.ROLE_A1))
    token, email = token_of(invitation_id), email_of(db_admin, invitation_id)
    weak = post(api, ACCEPT, {"token": token, "full_name": "X", "password": "short"})
    assert weak.status_code == 422 and weak.json()["error"]["code"] == "WEAK_PASSWORD"
    tampered = token[:-1] + ("A" if token[-1] != "A" else "B")
    assert error_shape(accept_new(api, tampered)) == INVALID
    assert error_shape(accept_new(api, token_of(invitation_id, 2))) == INVALID  # wrong version
    assert db_admin.execute("SELECT count(*) FROM users WHERE email = %s", (email,)).fetchone() == (
        0,
    )


@pytest.mark.parametrize("state", ["revoked", "expired", "accepted"])
def test_a_dead_invitation_is_refused_like_any_invalid_link(
    api: TestClient, owner_token: str, db_admin: "psycopg.Connection[Any]", state: str
) -> None:
    invitation_id = invite(api, owner_token, **workspace_fields(s.WS_A1, s.ORG_A, s.ROLE_A1))
    token, email = token_of(invitation_id), email_of(db_admin, invitation_id)
    if state == "revoked":
        call(api, "POST", f"{PLATFORM_BASE}/{invitation_id}/revoke", owner_token)
    elif state == "expired":
        db_admin.execute(
            "UPDATE invitations SET expires_at = now() - interval '1 minute' WHERE id = %s",
            (invitation_id,),
        )
    else:
        db_admin.execute(
            "UPDATE invitations SET status = 'ACCEPTED', accepted_by = %s, accepted_at = now()"
            " WHERE id = %s",
            (s.USER_A1, invitation_id),
        )
    assert error_shape(post(api, PREVIEW, {"token": token})) == INVALID
    assert error_shape(accept_new(api, token, "Second Try")) == INVALID
    users = db_admin.execute("SELECT count(*) FROM users WHERE email = %s", (email,)).fetchone()
    assert users == (0,)


def test_a_platform_account_can_never_be_attached_to_a_tenant_invitation(
    api: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    # Issuing refuses this, so craft the row directly: even then, accepting must fail uniformly.
    invitation_id = uuid.uuid4()
    from app.invitations.tokens import hash_invitation_token

    db_admin.execute(
        "INSERT INTO invitations (id, scope, organization_id, workspace_id, email, role_id,"
        " token_hash, expires_at) VALUES (%s, 'workspace', %s, %s, %s, %s, %s,"
        " now() + interval '1 day')",
        (
            invitation_id,
            s.ORG_A,
            s.WS_A1,
            EMAIL_PLATFORM,
            s.ROLE_A1,
            hash_invitation_token(token_of(invitation_id)),
        ),
    )
    token = token_of(invitation_id)
    assert error_shape(post(api, PREVIEW, {"token": token})) == INVALID
    assert error_shape(accept_new(api, token)) == INVALID
    members = db_admin.execute(
        "SELECT count(*) FROM workspace_memberships wm JOIN users u ON u.id = wm.user_id"
        " WHERE u.email = %s",
        (EMAIL_PLATFORM,),
    ).fetchone()
    assert members == (0,)


# --------------------------------------- existing accounts ------------------------------------


def test_an_existing_account_cannot_join_a_workspace_through_the_console_either(
    api: TestClient,
    owner_token: str,
    token_for: TokenFor,
    db_admin: "psycopg.Connection[Any]",
) -> None:
    invitation_id = invite(
        api, owner_token, email=EMAIL_A1, **workspace_fields(s.WS_A2, s.ORG_A, s.ROLE_A2)
    )
    token = token_of(invitation_id)
    shown = post(api, PREVIEW, {"token": token}).json()["data"]
    assert (shown["account_exists"], shown["scope"]) == (True, "workspace")
    # Choosing a password would create a second account: refused, uniformly.
    assert error_shape(accept_new(api, token)) == INVALID
    assert db_admin.execute(
        "SELECT count(*) FROM users WHERE email = %s", (EMAIL_A1,)
    ).fetchone() == (1,)

    a1 = token_for(s.USER_A1)
    assert error_shape(post(api, EXISTING, {"token": token}, a1)) == INVALID
    assert invitation_row(db_admin, invitation_id)["status"] == "PENDING"
    assert call(api, "GET", f"/api/v1/workspaces/{s.WS_A2}/access", a1).status_code == 403


def test_only_the_invited_account_can_use_the_signed_in_path(
    api: TestClient,
    owner_token: str,
    token_for: TokenFor,
    db_admin: "psycopg.Connection[Any]",
) -> None:
    invitation_id = invite(
        api, owner_token, email=EMAIL_A1, **workspace_fields(s.WS_A2, s.ORG_A, s.ROLE_A2)
    )
    token = token_of(invitation_id)
    # B1 holds the link but is not the person it was sent to.
    assert error_shape(post(api, EXISTING, {"token": token}, token_for(s.USER_B1))) == INVALID
    assert invitation_row(db_admin, invitation_id)["status"] == "PENDING"
    assert db_admin.execute(
        "SELECT count(*) FROM workspace_memberships WHERE user_id = %s AND workspace_id = %s",
        (s.USER_B1, s.WS_A2),
    ).fetchone() == (0,)
    assert login(api, EMAIL_B1).status_code == 200  # nothing about B1 changed


def test_the_signed_in_path_needs_a_tenant_session(
    api: TestClient, owner_token: str, db_admin: "psycopg.Connection[Any]"
) -> None:
    invitation_id = invite(
        api, owner_token, email=EMAIL_A1, **workspace_fields(s.WS_A2, s.ORG_A, s.ROLE_A2)
    )
    token = token_of(invitation_id)
    assert post(api, EXISTING, {"token": token}).status_code == 401
    assert (
        post(api, EXISTING, {"token": token}, platform_token(api, EMAIL_PLATFORM)).status_code
        == 401
    )
    assert post(api, EXISTING, {"token": token}, "garbage").status_code == 401
    assert invitation_row(db_admin, invitation_id)["status"] == "PENDING"


def test_an_existing_member_cannot_accept_an_invitation_to_a_place_they_already_belong_to(
    api: TestClient,
    owner_token: str,
    token_for: TokenFor,
    db_admin: "psycopg.Connection[Any]",
) -> None:
    invitation_id = invite(
        api, owner_token, email=EMAIL_A1, **workspace_fields(s.WS_A1, s.ORG_A, s.ROLE_A1)
    )
    token = token_of(invitation_id)
    assert error_shape(post(api, EXISTING, {"token": token}, token_for(s.USER_A1))) == INVALID
    assert invitation_row(db_admin, invitation_id)["status"] == "PENDING"
    count = db_admin.execute(
        "SELECT count(*) FROM workspace_memberships WHERE user_id = %s AND workspace_id = %s",
        (s.USER_A1, s.WS_A1),
    ).fetchone()
    assert count == (1,)


def test_a_platform_invitation_cannot_be_accepted_on_the_signed_in_path(
    api: TestClient,
    owner_token: str,
    token_for: TokenFor,
    db_admin: "psycopg.Connection[Any]",
) -> None:
    role = db_admin.execute(
        "SELECT id FROM roles WHERE scope = 'platform' AND code = 'platform_auditor'"
    ).fetchone()[0]  # type: ignore[index]
    invitation_id = invite(api, owner_token, scope="platform", role_id=str(role))
    token = token_of(invitation_id)
    assert error_shape(post(api, EXISTING, {"token": token}, token_for(s.USER_A1))) == INVALID
    assert invitation_row(db_admin, invitation_id)["status"] == "PENDING"


def test_failed_accepts_are_rate_limited_together(
    api: TestClient, token_for: TokenFor, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.core.config import get_settings

    monkeypatch.setenv("AGNOHIRE_RATE_LIMIT_INVITATION_IP", "2")
    get_settings.cache_clear()
    a1 = token_for(s.USER_A1)
    bogus = token_of(uuid.uuid4())
    for _ in range(2):
        assert post(api, EXISTING, {"token": bogus}, a1).status_code == 400
    assert error_shape(post(api, EXISTING, {"token": bogus}, a1))[1] == "RATE_LIMITED"
