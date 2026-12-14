# ruff: noqa: F811
# (pytest injects a fixture by parameter name, so re-imported fixtures look "redefined" to ruff.)
"""Shared fixtures and helpers for the invitation-management suite.

Runs against the auth suite's throwaway database through the restricted roles. Invitations and
accounts created here are never deleted (they are append-only history), so every test uses a fresh
email; anything that changes the SEEDED tenancy (memberships, role permissions) is put back.
"""

import uuid
from collections.abc import Iterator
from typing import Any
from uuid import UUID

import psycopg
import pytest
from fastapi.testclient import TestClient
from httpx import Response

from app.invitations.tokens import derive_token, invitation_key
from scripts import seed_test_tenants as s
from tests.auth.conftest import (  # noqa: F401 - fixtures used by this suite
    api,
    auth_admin_url,
    auth_db,
    db_admin,
    password_hash,
    reset_auth_state,
    test_redis_url,
)
from tests.auth.helpers import bearer
from tests.auth.test_platform_actor import make_platform_user, platform_token
from tests.tenancy.conftest import token_for  # noqa: F401 - fixture

CODES = ("invitation.create", "invitation.view_all", "invitation.update", "invitation.delete")
GOOD_PASSWORD = "orange giraffe ladder 1979"


@pytest.fixture(autouse=True, scope="session")
def tenant_scope_invitations_for_these_tests() -> Iterator[None]:
    """The console API now issues only platform invitations (customer people are invited from the
    LMS). The service, the accept flow and the email job still handle organization and workspace
    scopes, and these tests cover that, so for this suite the request model accepts them again."""
    from typing import Literal

    from app.api.v1.platform_invitations import CreateInvitationRequest

    field = CreateInvitationRequest.model_fields["scope"]
    original = field.annotation
    field.annotation = Literal["platform", "organization", "workspace"]
    CreateInvitationRequest.model_rebuild(force=True)
    yield
    field.annotation = original
    CreateInvitationRequest.model_rebuild(force=True)


def unique_email(label: str = "invitee") -> str:
    return f"{label}-{uuid.uuid4().hex[:10]}@example.test"


def call(
    api: TestClient,
    method: str,
    path: str,
    token: str | None = None,
    *,
    json: Any = None,
    key: str | None = None,
    params: dict[str, Any] | None = None,
) -> Response:
    api.cookies.clear()
    headers = bearer(token) if token else {}
    if key is not None:
        headers["Idempotency-Key"] = key
    response: Response = api.request(method, path, headers=headers, json=json, params=params)
    return response


def new_key() -> str:
    return f"key-{uuid.uuid4().hex}"


def token_of(invitation_id: str | UUID, version: int = 1) -> str:
    """The invitation token, recomputed the way the email job does (never stored anywhere)."""
    return derive_token(UUID(str(invitation_id)), version, invitation_key())


@pytest.fixture
def owner_token(api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str) -> str:
    """A Super Admin (platform_owner holds every invitation permission)."""
    email, _ = make_platform_user(db_admin, password_hash, "platform_owner")
    return platform_token(api, email)


@pytest.fixture
def auditor_token(api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str) -> str:
    """A Super Admin whose role holds NO invitation permission."""
    email, _ = make_platform_user(db_admin, password_hash, "platform_auditor")
    return platform_token(api, email)


@pytest.fixture
def invitation_perms(db_admin: "psycopg.Connection[Any]") -> Iterator[None]:
    """Give the seeded workspace roles of A1, A2 and B1 the real invitation permissions."""
    roles = [s.ROLE_A1, s.ROLE_A2, s.ROLE_B1]
    db_admin.execute(
        "INSERT INTO role_permissions (role_id, permission_id)"
        " SELECT r, p.id FROM unnest(%s::uuid[]) AS r, permissions p WHERE p.code = ANY(%s)",
        (roles, list(CODES)),
    )
    try:
        yield
    finally:
        db_admin.execute(
            "DELETE FROM role_permissions WHERE role_id = ANY(%s) AND permission_id IN"
            " (SELECT id FROM permissions WHERE code = ANY(%s))",
            (roles, list(CODES)),
        )


@pytest.fixture
def clean_extra_membership(db_admin: "psycopg.Connection[Any]") -> Iterator[None]:
    """Remove the membership that tests give the SEEDED user A1 in workspace A2."""
    yield
    db_admin.execute(
        "DELETE FROM role_assignments WHERE user_id = %s AND workspace_id = %s",
        (s.USER_A1, s.WS_A2),
    )
    db_admin.execute(
        "DELETE FROM workspace_memberships WHERE user_id = %s AND workspace_id = %s",
        (s.USER_A1, s.WS_A2),
    )


def invitation_row(conn: "psycopg.Connection[Any]", invitation_id: str | UUID) -> dict[str, Any]:
    cur = conn.execute(
        "SELECT id, scope, organization_id, workspace_id, email, role_id, status, token_version,"
        " resend_count, expires_at, accepted_by FROM invitations WHERE id = %s",
        (str(invitation_id),),
    )
    columns = [c.name for c in cur.description or []]
    row = cur.fetchone()
    assert row is not None
    return dict(zip(columns, row, strict=True))


@pytest.fixture(autouse=True)
def clean_test_invitations(db_admin: "psycopg.Connection[Any]") -> Iterator[None]:
    """Invitations that tests address to SEEDED users would collide (one pending per target and
    email), so those created through the API (inviter set; seeded rows have none) are removed."""
    sql = (
        "DELETE FROM invitations WHERE invited_by IS NOT NULL AND email = ANY(%s)"
        " AND workspace_id IN (%s, %s)"
    )
    emails = ["a1-admin@example.test", "b1-admin@example.test", "platform-admin@example.test"]
    db_admin.execute(sql, (emails, s.WS_A1, s.WS_A2))
    yield
    db_admin.execute(sql, (emails, s.WS_A1, s.WS_A2))
