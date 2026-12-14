"""The auth role sees nothing unless a transaction-local key names exactly what it may see.

ADR-0023: every auth-role policy is bound to ONE key, so the role cannot scan any table; the
tenant tables it has no business with carry no privilege at all.
"""

import pytest
from sqlalchemy import Engine, text

from app.tenancy.context import TenantContext
from scripts import seed_test_tenants as s
from tests.db.helpers import (
    RLS_OR_PRIVILEGE,
    auth_tx,
    expect_error,
    platform_tx,
    rows,
    scalar,
    tenant_tx,
)

EMAIL_A1 = "a1-admin@example.test"

# Tables the auth role reads, only through its keys.
KEYED_TABLES = (
    "users",
    "user_credentials",
    "auth_sessions",
    "refresh_tokens",
    "invitations",
    "organizations",
    "workspaces",
)
# Tables on which the auth role holds no privilege at all.
FORBIDDEN_TABLES = (
    "institutions",
    "organization_memberships",
    "workspace_memberships",
    "roles",
    "role_permissions",
    "permissions",
    "role_assignments",
    "role_templates",
    "role_template_permissions",
    "audit_events",
    "email_settings",
)


def ids(session_rows: list[tuple[object, ...]]) -> set[object]:
    return {row[0] for row in session_rows}


@pytest.mark.parametrize("table", KEYED_TABLES)
def test_no_key_means_no_rows(auth_engine: Engine, table: str) -> None:
    with auth_tx(auth_engine) as session:
        assert scalar(session, f"SELECT count(*) FROM {table}") == 0


@pytest.mark.parametrize("table", FORBIDDEN_TABLES)
def test_auth_role_has_no_privilege_on_tenant_tables(auth_engine: Engine, table: str) -> None:
    with auth_tx(auth_engine, auth_user_id=s.USER_A1, auth_email=EMAIL_A1) as session:
        expect_error(session, f"SELECT count(*) FROM {table}", RLS_OR_PRIVILEGE)


def test_email_key_finds_exactly_one_user_and_no_credentials(auth_engine: Engine) -> None:
    with auth_tx(auth_engine, auth_email=EMAIL_A1) as session:
        assert ids(rows(session, "SELECT id FROM users")) == {s.USER_A1}
        # Knowing the email is not enough to read credentials: that needs the user key.
        assert scalar(session, "SELECT count(*) FROM user_credentials") == 0


def test_user_key_unlocks_only_that_users_credentials_and_sessions(auth_engine: Engine) -> None:
    with auth_tx(auth_engine, auth_user_id=s.USER_A1) as session:
        assert ids(rows(session, "SELECT user_id FROM user_credentials")) == {s.USER_A1}
        assert ids(rows(session, "SELECT id FROM auth_sessions")) == {
            s.SESSION_A1,
            s.SESSION_A1_REVOKED,
        }
        assert ids(rows(session, "SELECT id FROM refresh_tokens")) == {
            s.REFRESH_A1_CURRENT_ID,
            s.REFRESH_A1_USED_ID,
        }
        assert ids(rows(session, "SELECT id FROM users")) == {s.USER_A1}


def test_presented_refresh_token_unlocks_its_own_session_only(auth_engine: Engine) -> None:
    presented = s.sha256_hex(s.REFRESH_RAW["a1_current"])
    with auth_tx(auth_engine, auth_refresh_hash=presented) as session:
        assert ids(rows(session, "SELECT id FROM refresh_tokens")) == {s.REFRESH_A1_CURRENT_ID}
        assert ids(rows(session, "SELECT id FROM auth_sessions")) == {s.SESSION_A1}
    with auth_tx(auth_engine, auth_refresh_hash=s.sha256_hex("not-a-real-token")) as session:
        assert scalar(session, "SELECT count(*) FROM refresh_tokens") == 0
        assert scalar(session, "SELECT count(*) FROM auth_sessions") == 0


def test_invitation_is_found_by_token_hash_or_id_only(auth_engine: Engine) -> None:
    token_hash = s.sha256_hex(s.INVITE_RAW_TOKEN[s.INV_WS_A1])
    with auth_tx(auth_engine, auth_invitation_token_hash=token_hash) as session:
        assert ids(rows(session, "SELECT id FROM invitations")) == {s.INV_WS_A1}
        # The token alone does not reveal the organization/workspace registry rows.
        assert scalar(session, "SELECT count(*) FROM organizations") == 0
        assert scalar(session, "SELECT count(*) FROM workspaces") == 0
    with auth_tx(auth_engine, auth_invitation_id=s.INV_WS_A1) as session:
        assert ids(rows(session, "SELECT id FROM invitations")) == {s.INV_WS_A1}
        assert ids(rows(session, "SELECT id FROM organizations")) == {s.ORG_A}
        assert ids(rows(session, "SELECT id FROM workspaces")) == {s.WS_A1}


def test_platform_invitation_exposes_no_organization_or_workspace(auth_engine: Engine) -> None:
    with auth_tx(auth_engine, auth_invitation_id=s.INV_PLATFORM) as session:
        assert ids(rows(session, "SELECT id FROM invitations")) == {s.INV_PLATFORM}
        assert scalar(session, "SELECT count(*) FROM organizations") == 0
        assert scalar(session, "SELECT count(*) FROM workspaces") == 0


def test_auth_role_may_append_only_listed_audit_actions_and_cannot_read_them(
    auth_engine: Engine,
) -> None:
    insert = "INSERT INTO audit_events (action, resource_type) VALUES (:action, 'session')"
    with auth_tx(auth_engine) as session:
        session.execute(text(insert), {"action": "auth.login_failed"})
        expect_error(session, insert, RLS_OR_PRIVILEGE, action="institution.update")
        expect_error(session, insert, RLS_OR_PRIVILEGE, action="auth.made_up_action")
        expect_error(session, "SELECT count(*) FROM audit_events", RLS_OR_PRIVILEGE)
        expect_error(session, "UPDATE audit_events SET reason = 'x'", RLS_OR_PRIVILEGE)
        expect_error(session, "DELETE FROM audit_events", RLS_OR_PRIVILEGE)


@pytest.mark.parametrize(
    "statement",
    [
        "UPDATE users SET status = 'SUSPENDED'",
        "DELETE FROM users",
        "INSERT INTO organizations (name, code, type) VALUES ('X', 'XX', 'T')",
        "UPDATE organizations SET status = 'SUSPENDED'",
        "UPDATE workspaces SET status = 'SUSPENDED'",
        "DELETE FROM auth_sessions",
        "DELETE FROM refresh_tokens",
        "DELETE FROM user_credentials",
        "DELETE FROM invitations",
        "UPDATE invitations SET token_hash = repeat('a', 64)",
        "CREATE TABLE evil (id int)",
        "SET ROLE agnohire_migrator",
    ],
)
def test_auth_role_cannot_write_outside_its_remit(auth_engine: Engine, statement: str) -> None:
    with auth_tx(
        auth_engine, auth_user_id=s.USER_A1, auth_invitation_id=s.INV_WS_A1, auth_email=EMAIL_A1
    ) as session:
        expect_error(session, statement, RLS_OR_PRIVILEGE)


def test_password_hash_is_unreadable_by_app_and_platform_roles(
    app_engine: Engine, platform_engine: Engine
) -> None:
    with tenant_tx(TenantContext(s.ORG_A, s.WS_A1, s.USER_A1), app_engine) as session:
        expect_error(session, "SELECT password_hash FROM user_credentials", RLS_OR_PRIVILEGE)
        expect_error(session, "SELECT count(*) FROM refresh_tokens", RLS_OR_PRIVILEGE)
    with platform_tx(platform_engine) as session:
        expect_error(session, "SELECT password_hash FROM user_credentials", RLS_OR_PRIVILEGE)
        expect_error(session, "SELECT count(*) FROM refresh_tokens", RLS_OR_PRIVILEGE)
        # Migration 0011 (ADR-0036): platform sessions only, never the IP or amr.
        expect_error(session, "SELECT ip_address FROM auth_sessions", RLS_OR_PRIVILEGE)
        expect_error(session, "SELECT amr FROM auth_sessions", RLS_OR_PRIVILEGE)
        assert scalar(session, "SELECT count(*) FROM auth_sessions WHERE audience = 'tenant'") == 0
        assert (
            scalar(session, "SELECT count(*) FROM auth_sessions WHERE id = :id", id=s.SESSION_A1)
            == 0
        )
