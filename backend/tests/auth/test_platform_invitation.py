"""Platform-user invitations end to end: issue, preview, accept, then log in.

Slice scope: PLATFORM invitations, new accounts only. Everything about the other scopes, the
existing-account path, resend/revoke and email belongs to Step 5 and is listed as owed work.

Every test uses its own unique email: audit rows are append-only, so accounts created here cannot
be deleted afterwards, and a shared email would make tests depend on each other.
"""

import logging
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from typing import Any

import psycopg
import pytest
from fastapi.testclient import TestClient
from httpx import Response

from app.auth.passwords import verify_password
from app.core.exceptions import AppError
from app.invitations.service import (
    CreatedInvitation,
    InvitationConflict,
    InvitationIssuer,
    accept_platform_invitation,
    create_platform_invitation,
)
from app.invitations.tokens import derive_token, hash_invitation_token, invitation_key
from scripts import seed_test_tenants as s
from tests.auth.helpers import EMAIL_A1, error_shape, login, new_request_id

PREVIEW, ACCEPT = "/api/v1/invitations/preview", "/api/v1/invitations/accept"
INVALID = (400, "INVALID_INVITATION", "This invitation link is invalid or has expired")
STRONG = "orange giraffe ladder 1979"


def uniq(prefix: str = "invitee") -> str:
    return f"{prefix}-{uuid.uuid4().hex[:10]}@example.test"


def issue(
    email: str | None = None, role: str = "platform_owner", **kwargs: Any
) -> CreatedInvitation:
    return create_platform_invitation(
        issuer=InvitationIssuer.bootstrap(), email=email or uniq(), role_code=role, **kwargs
    )


def post(
    api: TestClient, path: str, body: dict[str, Any], request_id: str | None = None
) -> Response:
    api.cookies.clear()
    headers = {"X-Request-ID": request_id} if request_id else {}
    response: Response = api.post(path, json=body, headers=headers)
    return response


def accept(
    api: TestClient,
    token: str,
    password: str = STRONG,
    name: str = "Ada Admin",
    request_id: str | None = None,
    **extra: Any,
) -> Response:
    body = {"token": token, "full_name": name, "password": password, **extra}
    return post(api, ACCEPT, body, request_id)


def one(conn: "psycopg.Connection[Any]", sql: str, *params: Any) -> tuple[Any, ...]:
    row = conn.execute(sql, params).fetchone()
    assert row is not None
    return tuple(row)


def users_with(conn: "psycopg.Connection[Any]", email: str) -> int:
    return int(one(conn, "SELECT count(*) FROM users WHERE email = %s", email)[0])


def status_of(conn: "psycopg.Connection[Any]", invitation_id: uuid.UUID) -> str:
    return str(one(conn, "SELECT status FROM invitations WHERE id = %s", invitation_id)[0])


# ------------------------------------------- issuing ------------------------------------------


def test_issuing_returns_a_token_and_stores_only_its_hash(
    api: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    created = issue()
    scope, email, status, version, by, token_hash, expires_in = one(
        db_admin,
        "SELECT scope, email, status, token_version, invited_by, token_hash,"
        " expires_at - now() FROM invitations WHERE id = %s",
        created.invitation_id,
    )
    assert (scope, email, status, version, by) == ("platform", created.email, "PENDING", 1, None)
    assert token_hash == hash_invitation_token(created.token) and created.token not in token_hash
    assert timedelta(hours=71, minutes=59) < expires_in <= timedelta(hours=72)
    assert created.token == derive_token(created.invitation_id, 1, invitation_key())
    role_code = one(
        db_admin,
        "SELECT r.code FROM invitations i JOIN roles r ON r.id = i.role_id WHERE i.id = %s",
        created.invitation_id,
    )[0]
    assert role_code == "platform_owner"
    # The plaintext token is nowhere in the table.
    stored = one(db_admin, "SELECT count(*) FROM invitations WHERE token_hash = %s", created.token)
    assert stored == (0,)


def test_issuing_normalizes_the_email_and_honours_a_custom_lifetime(api: TestClient) -> None:
    raw = f"  Mixed.Case-{uuid.uuid4().hex[:8]}@Example.TEST "
    created = issue(raw, ttl_hours=5)
    assert created.email == raw.strip().lower()
    remaining = created.expires_at - datetime.now(UTC)
    assert timedelta(hours=4, minutes=59) < remaining <= timedelta(hours=5)


def test_issuing_is_refused_for_a_duplicate_pending_invitation_and_an_existing_account(
    api: TestClient,
) -> None:
    email = uniq()
    issue(email)
    with pytest.raises(InvitationConflict, match="pending invitation"):
        issue(email)
    with pytest.raises(InvitationConflict, match="already exists"):
        issue(EMAIL_A1)


def test_issuing_rejects_an_unknown_role_and_a_malformed_email(api: TestClient) -> None:
    with pytest.raises(LookupError):
        issue(role="no_such_role")
    with pytest.raises(ValueError, match="valid email"):
        issue("not-an-email")


# ------------------------------------------- preview ------------------------------------------


def test_preview_shows_only_the_email_scope_and_expiry_and_does_not_consume_the_token(
    api: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    created = issue()
    request_id = new_request_id("preview")
    for _ in range(2):
        response = post(api, PREVIEW, {"token": created.token}, request_id)
        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True and body["meta"] == {"request_id": request_id}
        assert set(body["data"]) == {"email", "scope", "expires_at", "account_exists"}
        assert body["data"]["email"] == created.email and body["data"]["scope"] == "platform"
        assert body["data"]["account_exists"] is False
    assert status_of(db_admin, created.invitation_id) == "PENDING"


def bad_tokens(api: TestClient, db_admin: "psycopg.Connection[Any]") -> dict[str, str]:
    """A token for every way an invitation can be unusable (creates one account: 'already used')."""
    good = issue().token
    other = issue()
    expired, revoked, used = issue(), issue(), issue()
    db_admin.execute(
        "UPDATE invitations SET expires_at = now() - interval '1 minute' WHERE id = %s",
        (expired.invitation_id,),
    )
    db_admin.execute(
        "UPDATE invitations SET status = 'REVOKED', revoked_at = now() WHERE id = %s",
        (revoked.invitation_id,),
    )
    assert accept(api, used.token).status_code == 200
    # A WORKSPACE invitation with a perfectly valid token, addressed to a PLATFORM account: such an
    # account can never join a tenant scope (ADR-0024), so the token is unusable however valid it is.
    platform_email = uniq("platform-acct")
    db_admin.execute(
        "INSERT INTO users (email, full_name, status, account_type)"
        " VALUES (%s, 'Platform Account', 'ACTIVE', 'PLATFORM')",
        (platform_email,),
    )
    workspace_id = uuid.uuid4()
    workspace_token = derive_token(workspace_id, 1, invitation_key())
    db_admin.execute(
        "INSERT INTO invitations (id, scope, organization_id, workspace_id, email, role_id,"
        " token_hash, expires_at) VALUES (%s, 'workspace', %s, %s, %s, %s, %s,"
        " now() + interval '1 day')",
        (
            workspace_id,
            s.ORG_A,
            s.WS_A1,
            platform_email,
            s.ROLE_A1,
            hash_invitation_token(workspace_token),
        ),
    )
    head, secret = good.split(".")
    return {
        "garbage": "garbage",
        "no id": "." + secret,
        "right id wrong secret": f"{head}.{'A' * 43}",
        "last character changed": good[:-1] + ("A" if good[-1] != "A" else "B"),
        "another invitations id with this secret": f"{other.invitation_id}.{secret}",
        "unknown id": f"{uuid.uuid4()}.{secret}",
        "expired": expired.token,
        "revoked": revoked.token,
        "already used": used.token,
        "workspace scope, platform account": workspace_token,
        "sql-looking": "x' OR '1'='1",
        "very long": "a" * 400,
    }


def test_every_unusable_token_gets_the_same_preview_answer(
    api: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    shapes = {
        name: error_shape(post(api, PREVIEW, {"token": token}))
        for name, token in bad_tokens(api, db_admin).items()
    }
    assert set(shapes.values()) == {INVALID}, shapes


def test_preview_rejects_unknown_fields_and_empty_tokens(api: TestClient) -> None:
    assert post(api, PREVIEW, {"token": "x", "email": "a@b.test"}).status_code == 422
    assert post(api, PREVIEW, {"token": ""}).status_code == 422
    assert post(api, PREVIEW, {}).status_code == 422


# ------------------------------------------- accept -------------------------------------------


def test_accepting_creates_the_platform_account_sets_the_password_and_ends_the_token(
    api: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    created = issue()
    response = accept(api, created.token)
    assert response.status_code == 200
    body = response.json()
    assert body["data"] == {"status": "accepted"} and body["message"] == "Invitation accepted"
    # Accepting is not logging in: no tokens, no cookies.
    assert "set-cookie" not in response.headers and "access_token" not in response.text

    user_id, email, name, user_status, account_type = one(
        db_admin,
        "SELECT id, email, full_name, status, account_type FROM users WHERE email = %s",
        created.email,
    )
    assert (email, name, user_status, account_type) == (
        created.email,
        "Ada Admin",
        "ACTIVE",
        "PLATFORM",
    )
    stored = one(
        db_admin, "SELECT password_hash FROM user_credentials WHERE user_id = %s", user_id
    )[0]
    assert stored.startswith("$argon2id$") and STRONG not in stored
    assert verify_password(stored, STRONG)
    assignment = one(
        db_admin,
        "SELECT r.code, ra.scope, ra.status, ra.user_account_type FROM role_assignments ra"
        " JOIN roles r ON r.id = ra.role_id WHERE ra.user_id = %s",
        user_id,
    )
    assert assignment == ("platform_owner", "platform", "ACTIVE", "PLATFORM")
    accepted_by, accepted_at, status = one(
        db_admin,
        "SELECT accepted_by, accepted_at, status FROM invitations WHERE id = %s",
        created.invitation_id,
    )
    assert accepted_by == user_id and accepted_at is not None and status == "ACCEPTED"
    # No tenant membership of any kind (ADR-0024).
    for table in ("workspace_memberships", "organization_memberships"):
        count = one(db_admin, f"SELECT count(*) FROM {table} WHERE user_id = %s", user_id)
        assert count == (0,)


def test_the_new_account_can_log_in_on_the_platform_surface_only(api: TestClient) -> None:
    created = issue()
    accept(api, created.token)
    assert login(api, created.email, STRONG, platform=True).status_code == 200
    assert error_shape(login(api, created.email, STRONG))[1] == "INVALID_CREDENTIALS"
    wrong = login(api, created.email, "not the password", platform=True)
    assert error_shape(wrong)[1] == "INVALID_CREDENTIALS"


def test_a_token_works_exactly_once(api: TestClient, db_admin: "psycopg.Connection[Any]") -> None:
    created = issue()
    assert accept(api, created.token).status_code == 200
    again = accept(api, created.token, password="a different strong passphrase 55")
    assert error_shape(again) == INVALID
    assert error_shape(post(api, PREVIEW, {"token": created.token})) == INVALID
    assert users_with(db_admin, created.email) == 1
    # The first password is the one that stuck.
    assert login(api, created.email, STRONG, platform=True).status_code == 200


def test_accept_takes_the_name_from_the_request_but_everything_else_from_the_invitation(
    api: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    created = issue(role="platform_auditor")
    accept(api, created.token, name="  Someone Else  ")
    email, name, role = one(
        db_admin,
        "SELECT u.email, u.full_name, r.code FROM users u JOIN role_assignments ra"
        " ON ra.user_id = u.id JOIN roles r ON r.id = ra.role_id WHERE u.email = %s",
        created.email,
    )
    assert (email, name, role) == (created.email, "Someone Else", "platform_auditor")


@pytest.mark.parametrize(
    "extra",
    [
        {"email": "attacker@example.test"},
        {"role_id": str(uuid.uuid4())},
        {"role": "platform_owner"},
        {"scope": "platform"},
        {"account_type": "TENANT"},
        {"organization_id": str(s.ORG_A)},
        {"workspace_id": str(s.WS_A1)},
        {"status": "ACTIVE"},
    ],
)
def test_the_client_cannot_choose_the_email_role_or_scope(
    api: TestClient, db_admin: "psycopg.Connection[Any]", extra: dict[str, Any]
) -> None:
    created = issue()
    response = accept(api, created.token, **extra)
    assert error_shape(response)[:2] == (422, "VALIDATION_ERROR")
    assert users_with(db_admin, created.email) == 0
    assert status_of(db_admin, created.invitation_id) == "PENDING"


@pytest.mark.parametrize(
    ("password", "expected_code"),
    [
        ("short", "too_short"),
        ("password1234", "too_common"),
        ("aaaaaaaaaaaaaaaa", "too_common"),
    ],
)
def test_a_weak_password_is_refused_and_the_invitation_stays_usable(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password: str, expected_code: str
) -> None:
    created = issue()
    response = accept(api, created.token, password=password)
    assert error_shape(response)[:2] == (422, "WEAK_PASSWORD")
    assert expected_code in {d["code"] for d in response.json()["error"]["details"]}
    assert users_with(db_admin, created.email) == 0
    assert status_of(db_admin, created.invitation_id) == "PENDING"
    assert accept(api, created.token).status_code == 200  # a stronger retry works


def test_a_password_built_from_the_invitation_email_or_the_chosen_name_is_refused(
    api: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    created = issue(uniq("sriramkumar"))
    local_part = created.email.split("@")[0]
    by_email = accept(api, created.token, password=f"my {local_part} login 2026")
    by_name = accept(api, created.token, password="lovelace forever 2026", name="Ada Lovelace")
    for response in (by_email, by_name):
        assert error_shape(response)[:2] == (422, "WEAK_PASSWORD")
        assert "contains_personal_info" in {d["code"] for d in response.json()["error"]["details"]}
    assert users_with(db_admin, created.email) == 0


def test_a_weak_password_gets_the_same_answer_whether_or_not_the_token_is_valid(
    api: TestClient,
) -> None:
    answers = set()
    for token in (issue().token, "garbage", f"{uuid.uuid4()}.{'A' * 43}"):
        response = accept(api, token, password="short")
        answers.add((response.status_code, response.json()["error"]["code"]))
    assert answers == {(422, "WEAK_PASSWORD")}


def test_every_unusable_token_gets_the_same_accept_answer_and_creates_nothing(
    api: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    before = int(one(db_admin, "SELECT count(*) FROM users")[0])
    # This call itself adds two accounts: it accepts "already used", and it creates the platform
    # account that the "workspace scope, platform account" token is addressed to.
    tokens = bad_tokens(api, db_admin)
    shapes = {name: error_shape(accept(api, token)) for name, token in tokens.items()}
    assert set(shapes.values()) == {INVALID}, shapes
    assert int(one(db_admin, "SELECT count(*) FROM users")[0]) == before + 2


def test_an_email_that_became_an_account_meanwhile_is_refused_without_a_second_account(
    api: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    created = issue()
    db_admin.execute(
        "INSERT INTO users (email, full_name, account_type) VALUES (%s, 'Raced', 'TENANT')",
        (created.email,),
    )
    assert error_shape(accept(api, created.token)) == INVALID
    assert users_with(db_admin, created.email) == 1  # only the pre-existing account
    assert status_of(db_admin, created.invitation_id) == "PENDING"  # not consumed by a failure


def test_two_simultaneous_accepts_create_exactly_one_account(
    api: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    created = issue()
    barrier = threading.Barrier(2)

    def attempt(password: str) -> str:
        barrier.wait()
        try:
            accept_platform_invitation(
                token=created.token, full_name="Racer", password=password, ip=None, request_id=None
            )
        except AppError as exc:
            return exc.code
        return "accepted"

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(attempt, ["violet anchor bicycle 77", "scarlet window kettle 88"]))
    assert sorted(results) == ["INVALID_INVITATION", "accepted"]
    assert users_with(db_admin, created.email) == 1
    assert status_of(db_admin, created.invitation_id) == "ACCEPTED"


# ------------------------------------- audit and secrets --------------------------------------


def test_accepting_is_audited_without_personal_data(
    api: TestClient, db_admin: "psycopg.Connection[Any]"
) -> None:
    created = issue()
    request_id = new_request_id("audit")
    assert accept(api, created.token, request_id=request_id).status_code == 200
    user_id = one(db_admin, "SELECT id FROM users WHERE email = %s", created.email)[0]
    rows = db_admin.execute(
        "SELECT action, actor_user_id, resource_type, resource_id, after_values,"
        " row_to_json(a)::text FROM audit_events a WHERE request_id = %s",
        (request_id,),
    ).fetchall()
    assert len(rows) == 1
    action, actor, resource_type, resource_id, after, as_json = rows[0]
    assert (action, actor, resource_type, resource_id) == (
        "invitation.accepted",
        user_id,
        "invitation",
        created.invitation_id,
    )
    assert after == {"scope": "platform", "method": "new_account"}
    for secret in ("@", "example.test", "Ada", STRONG, created.token):
        assert secret not in as_json


def test_neither_the_token_nor_the_password_reaches_the_logs(
    api: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    created = issue()
    caplog.set_level(logging.DEBUG)
    post(api, PREVIEW, {"token": created.token})
    accept(api, created.token)
    accept(api, created.token)  # the refused retry is logged too
    assert "request completed" in caplog.text  # the capture is really working
    secrets = (
        created.token,
        created.token.split(".")[1],
        STRONG,
        hash_invitation_token(created.token),
    )
    for secret in secrets:
        assert secret not in caplog.text


def test_responses_never_echo_the_token_or_the_password(api: TestClient) -> None:
    created = issue()
    for response in (
        post(api, PREVIEW, {"token": created.token}),
        accept(api, created.token),
        accept(api, created.token),
        accept(api, created.token, password="short"),
    ):
        assert created.token not in response.text and STRONG not in response.text
