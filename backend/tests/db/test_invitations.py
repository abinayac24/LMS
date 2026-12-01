"""Invitations: who may create/see them, and what the auth role may write while accepting one.

The auth role can create a user, credentials, a membership and a role assignment ONLY for the
pending, unexpired invitation named by its transaction-local key, and only rows that match that
invitation exactly (scope, organization, workspace, role and email). ADR-0023 / ADR-0026.
"""

import uuid
from typing import Any

import psycopg
import pytest
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session

from app.tenancy.context import TenantContext
from scripts import seed_test_tenants as s
from tests.db.helpers import (
    CHECK_VIOLATION,
    FK_VIOLATION,
    RESTRICT_VIOLATION,
    RLS_OR_PRIVILEGE,
    UNIQUE_VIOLATION,
    auth_tx,
    expect_error,
    expect_error_text,
    expect_pg_error,
    platform_tx,
    rowcount,
    rows,
    scalar,
    tenant_tx,
)

CTX_A1 = TenantContext(s.ORG_A, s.WS_A1)
CTX_A2 = TenantContext(s.ORG_A, s.WS_A2)


def keys(invitation: uuid.UUID, user_id: uuid.UUID | None = None) -> dict[str, object]:
    """The keys the Step 2 service will set after parsing the presented token."""
    return {
        "auth_invitation_id": invitation,
        "auth_invitation_token_hash": s.sha256_hex(s.INVITE_RAW_TOKEN[invitation]),
        "auth_user_id": user_id,
    }


def ids(session_rows: list[tuple[Any, ...]]) -> set[Any]:
    return {row[0] for row in session_rows}


def insert_user(session: Session, user_id: uuid.UUID, email: str, account_type: str) -> None:
    session.execute(
        text(
            "INSERT INTO users (id, email, full_name, status, account_type)"
            " VALUES (:id, :email, 'New Person', 'ACTIVE', :type)"
        ),
        {"id": user_id, "email": email, "type": account_type},
    )


INSERT_WS_MEMBERSHIP = (
    "INSERT INTO workspace_memberships (organization_id, workspace_id, user_id)"
    " VALUES (:org, :ws, :user)"
)
INSERT_WS_MEMBERSHIP_STMT = text(INSERT_WS_MEMBERSHIP)
INSERT_WS_ASSIGNMENT = (
    "INSERT INTO role_assignments (user_id, user_account_type, role_id, scope, organization_id,"
    " workspace_id) VALUES (:user, 'TENANT', :role, 'workspace', :org, :ws)"
)
MARK_ACCEPTED = (
    "UPDATE invitations SET status = 'ACCEPTED', accepted_by = :user, accepted_at = now()"
    " WHERE id = :inv"
)


# ----------------------------------- the auth role accepts ------------------------------------


def test_new_user_accepts_a_workspace_invitation_in_one_transaction(auth_engine: Engine) -> None:
    user = uuid.uuid4()
    email = s.INVITE_EMAIL[s.INV_WS_A1]
    with auth_tx(auth_engine, **keys(s.INV_WS_A1, user)) as session:
        insert_user(session, user, email, "TENANT")
        session.execute(
            text("INSERT INTO user_credentials (user_id, password_hash) VALUES (:u, 'fixture')"),
            {"u": user},
        )
        session.execute(INSERT_WS_MEMBERSHIP_STMT, {"org": s.ORG_A, "ws": s.WS_A1, "user": user})
        session.execute(
            text(INSERT_WS_ASSIGNMENT),
            {"user": user, "role": s.ROLE_A1, "org": s.ORG_A, "ws": s.WS_A1},
        )
        session.execute(
            text(
                "INSERT INTO audit_events (organization_id, workspace_id, action, resource_type,"
                " resource_id) VALUES (:org, :ws, 'invitation.accepted', 'invitation', :inv)"
            ),
            {"org": s.ORG_A, "ws": s.WS_A1, "inv": s.INV_WS_A1},
        )
        assert rowcount(session, MARK_ACCEPTED, user=user, inv=s.INV_WS_A1) == 1
        assert scalar(session, "SELECT status FROM invitations WHERE id = :i", i=s.INV_WS_A1) == (
            "ACCEPTED"
        )
        # Used once: a second completion in the same transaction matches nothing.
        assert rowcount(session, MARK_ACCEPTED, user=user, inv=s.INV_WS_A1) == 0


def test_existing_user_accepts_and_gains_a_membership_without_a_second_account(
    auth_engine: Engine,
) -> None:
    # USER_ORG_A already exists; the invitation is addressed to that user's email.
    with auth_tx(auth_engine, **keys(s.INV_WS_A1_EXISTING, s.USER_ORG_A)) as session:
        session.execute(
            INSERT_WS_MEMBERSHIP_STMT, {"org": s.ORG_A, "ws": s.WS_A1, "user": s.USER_ORG_A}
        )
        session.execute(
            text(INSERT_WS_ASSIGNMENT),
            {"user": s.USER_ORG_A, "role": s.ROLE_A1, "org": s.ORG_A, "ws": s.WS_A1},
        )
        assert rowcount(session, MARK_ACCEPTED, user=s.USER_ORG_A, inv=s.INV_WS_A1_EXISTING) == 1
        assert scalar(session, "SELECT count(*) FROM users") == 1  # no second account was made
        # (A second account for that email is refused by two independent defenses, each proven
        # on its own in the "each defense alone" tests below.)


def test_organization_invitation_creates_an_organization_membership_only(
    auth_engine: Engine,
) -> None:
    user = uuid.uuid4()
    with auth_tx(auth_engine, **keys(s.INV_ORG_A, user)) as session:
        insert_user(session, user, s.INVITE_EMAIL[s.INV_ORG_A], "TENANT")
        session.execute(
            text(
                "INSERT INTO organization_memberships (organization_id, user_id)"
                " VALUES (:org, :user)"
            ),
            {"org": s.ORG_A, "user": user},
        )
        session.execute(
            text(
                "INSERT INTO role_assignments (user_id, user_account_type, role_id, scope,"
                " organization_id) VALUES (:user, 'TENANT', :role, 'organization', :org)"
            ),
            {"user": user, "role": s.ROLE_ORG_A, "org": s.ORG_A},
        )
        # Organization membership grants no workspace access: no workspace membership either.
        expect_error(
            session,
            INSERT_WS_MEMBERSHIP,
            RLS_OR_PRIVILEGE,
            org=s.ORG_A,
            ws=s.WS_A1,
            user=user,
        )


def test_platform_invitation_creates_a_platform_account(auth_engine: Engine) -> None:
    user = uuid.uuid4()
    email = s.INVITE_EMAIL[s.INV_PLATFORM]
    with auth_tx(auth_engine, **keys(s.INV_PLATFORM, user)) as session:
        # A platform invitation can only create a PLATFORM account...
        expect_error(
            session,
            "INSERT INTO users (id, email, full_name, status, account_type)"
            " VALUES (:id, :email, 'P', 'ACTIVE', 'TENANT')",
            RLS_OR_PRIVILEGE,
            id=user,
            email=email,
        )
        insert_user(session, user, email, "PLATFORM")
        session.execute(
            text(
                "INSERT INTO role_assignments (user_id, user_account_type, role_id, scope)"
                " VALUES (:user, 'PLATFORM', :role, 'platform')"
            ),
            {"user": user, "role": s.ROLE_PLATFORM},
        )
        # ...and never a tenant membership.
        expect_error(
            session,
            INSERT_WS_MEMBERSHIP,
            RLS_OR_PRIVILEGE,
            org=s.ORG_A,
            ws=s.WS_A1,
            user=user,
        )


# ------------------------------------- the auth role is refused -------------------------------


def test_nothing_can_be_written_without_an_invitation_key(auth_engine: Engine) -> None:
    with auth_tx(auth_engine, auth_user_id=s.USER_ORG_A) as session:
        expect_error(
            session,
            INSERT_WS_MEMBERSHIP,
            RLS_OR_PRIVILEGE,
            org=s.ORG_A,
            ws=s.WS_A1,
            user=s.USER_ORG_A,
        )
        expect_error(
            session,
            INSERT_WS_ASSIGNMENT,
            RLS_OR_PRIVILEGE,
            user=s.USER_ORG_A,
            role=s.ROLE_A1,
            org=s.ORG_A,
            ws=s.WS_A1,
        )
        expect_error(
            session,
            "INSERT INTO user_credentials (user_id, password_hash) VALUES (:u, 'x')",
            RLS_OR_PRIVILEGE,
            u=s.USER_ORG_A,
        )


def test_membership_must_match_the_invitations_workspace(auth_engine: Engine) -> None:
    with auth_tx(auth_engine, **keys(s.INV_WS_A1_EXISTING, s.USER_ORG_A)) as session:
        expect_error(  # sibling workspace of the same organization
            session,
            INSERT_WS_MEMBERSHIP,
            RLS_OR_PRIVILEGE,
            org=s.ORG_A,
            ws=s.WS_A2,
            user=s.USER_ORG_A,
        )
        expect_error(  # a role that is not the invited one
            session,
            INSERT_WS_ASSIGNMENT,
            RLS_OR_PRIVILEGE,
            user=s.USER_ORG_A,
            role=s.ROLE_A2,
            org=s.ORG_A,
            ws=s.WS_A2,
        )


def test_email_is_locked_to_the_invitation(auth_engine: Engine) -> None:
    user = uuid.uuid4()
    with auth_tx(auth_engine, **keys(s.INV_WS_A1, user)) as session:
        expect_error(
            session,
            "INSERT INTO users (id, email, full_name, status, account_type)"
            " VALUES (:id, 'someone-else@example.test', 'X', 'ACTIVE', 'TENANT')",
            RLS_OR_PRIVILEGE,
            id=user,
        )
    # An existing user whose email is NOT the invitation's cannot be attached to it.
    with auth_tx(auth_engine, **keys(s.INV_WS_A1, s.USER_A2)) as session:
        expect_error(
            session,
            INSERT_WS_MEMBERSHIP,
            RLS_OR_PRIVILEGE,
            org=s.ORG_A,
            ws=s.WS_A1,
            user=s.USER_A2,
        )


def test_credentials_only_for_the_user_named_by_the_key(auth_engine: Engine) -> None:
    user = uuid.uuid4()
    with auth_tx(auth_engine, **keys(s.INV_WS_A1, user)) as session:
        insert_user(session, user, s.INVITE_EMAIL[s.INV_WS_A1], "TENANT")
        expect_error(
            session,
            "INSERT INTO user_credentials (user_id, password_hash) VALUES (:u, 'x')",
            RLS_OR_PRIVILEGE,
            u=s.USER_A1,
        )


def test_expired_revoked_and_accepted_invitations_cannot_be_used(auth_engine: Engine) -> None:
    new_user = uuid.uuid4()
    for invitation in (s.INV_WS_A1_EXPIRED, s.INV_WS_A2_REVOKED):
        with auth_tx(auth_engine, **keys(invitation, new_user)) as session:
            expect_error(
                session,
                "INSERT INTO users (id, email, full_name, status, account_type)"
                " VALUES (:id, :email, 'X', 'ACTIVE', 'TENANT')",
                RLS_OR_PRIVILEGE,
                id=new_user,
                email=s.INVITE_EMAIL[invitation],
            )
            assert rowcount(session, MARK_ACCEPTED, user=new_user, inv=invitation) == 0
    # Accepted already: the existing assignee cannot be attached a second time.
    with auth_tx(auth_engine, **keys(s.INV_WS_A2_ACCEPTED, s.USER_A2)) as session:
        expect_error(
            session,
            INSERT_WS_MEMBERSHIP,
            RLS_OR_PRIVILEGE,
            org=s.ORG_A,
            ws=s.WS_A2,
            user=s.USER_A2,
        )
        assert rowcount(session, MARK_ACCEPTED, user=s.USER_A2, inv=s.INV_WS_A2_ACCEPTED) == 0


# --------------------------- app and platform roles manage invitations -----------------------


def test_workspace_context_sees_only_its_own_workspaces_invitations(app_engine: Engine) -> None:
    with tenant_tx(CTX_A1, app_engine) as session:
        assert ids(rows(session, "SELECT id FROM invitations")) == {
            s.INV_WS_A1,
            s.INV_WS_A1_EXISTING,
            s.INV_WS_A1_EXPIRED,
        }
    with tenant_tx(CTX_A2, app_engine) as session:
        assert ids(rows(session, "SELECT id FROM invitations")) == {
            s.INV_WS_A2_REVOKED,
            s.INV_WS_A2_ACCEPTED,
        }
    with tenant_tx(TenantContext(s.ORG_B, s.WS_B1), app_engine) as session:
        assert scalar(session, "SELECT count(*) FROM invitations") == 0
    # Organization-only context: no organization-level invitation branch exists yet (ADR-0027).
    with tenant_tx(TenantContext(organization_id=s.ORG_A), app_engine) as session:
        assert scalar(session, "SELECT count(*) FROM invitations") == 0


def test_token_hash_is_write_only_for_app_and_platform(
    app_engine: Engine, platform_engine: Engine
) -> None:
    with tenant_tx(CTX_A1, app_engine) as session:
        expect_error(session, "SELECT token_hash FROM invitations", RLS_OR_PRIVILEGE)
        assert scalar(session, "SELECT count(id) FROM invitations") == 3
    with platform_tx(platform_engine) as session:
        expect_error(session, "SELECT token_hash FROM invitations", RLS_OR_PRIVILEGE)
        assert scalar(session, "SELECT count(id) FROM invitations") == 7


NEW_INVITATION = (
    "INSERT INTO invitations (id, scope, organization_id, workspace_id, email, role_id,"
    " token_hash, expires_at, invited_by)"
    " VALUES (:id, 'workspace', :org, :ws, :email, :role, repeat('c', 64),"
    " now() + interval '72 hours', :by)"
)


def test_workspace_admin_context_can_create_renew_and_revoke_only_in_its_workspace(
    app_engine: Engine,
) -> None:
    new_id = uuid.uuid4()
    with tenant_tx(CTX_A1, app_engine) as session:
        session.execute(
            text(NEW_INVITATION),
            {
                "id": new_id,
                "org": s.ORG_A,
                "ws": s.WS_A1,
                "email": "fresh@example.test",
                "role": s.ROLE_A1,
                "by": s.USER_A1,
            },
        )
        # Resend: new token material, still PENDING.
        assert (
            rowcount(
                session,
                "UPDATE invitations SET token_hash = repeat('d', 64), token_version = token_version + 1,"
                " resend_count = resend_count + 1 WHERE id = :id",
                id=new_id,
            )
            == 1
        )
        assert (
            rowcount(
                session,
                "UPDATE invitations SET status = 'REVOKED', revoked_at = now() WHERE id = :id",
                id=new_id,
            )
            == 1
        )
        # (Marking one accepted is refused by separate defenses, each proven alone below.)
        # The workspace admin cannot create one in a sibling workspace, another organization, or at another scope.
        for org, ws, role in ((s.ORG_A, s.WS_A2, s.ROLE_A2), (s.ORG_B, s.WS_B1, s.ROLE_B1)):
            expect_error(
                session,
                NEW_INVITATION,
                RLS_OR_PRIVILEGE,
                id=uuid.uuid4(),
                org=org,
                ws=ws,
                email="x@example.test",
                role=role,
                by=s.USER_A1,
            )
        expect_error(
            session,
            "INSERT INTO invitations (id, scope, organization_id, email, role_id, token_hash,"
            " expires_at) VALUES (:id, 'organization', :org, 'x@example.test', :role,"
            " repeat('e', 64), now() + interval '1 day')",
            RLS_OR_PRIVILEGE,
            id=uuid.uuid4(),
            org=s.ORG_A,
            role=s.ROLE_ORG_A,
        )


def test_an_accepted_invitation_is_frozen_even_for_its_own_workspace(app_engine: Engine) -> None:
    with tenant_tx(CTX_A2, app_engine) as session:
        expect_error(
            session,
            "UPDATE invitations SET status = 'REVOKED', revoked_at = now() WHERE id = :id",
            RESTRICT_VIOLATION,
            id=s.INV_WS_A2_ACCEPTED,
        )
        expect_error(  # a resend cannot revive a revoked one either
            session,
            "UPDATE invitations SET token_hash = repeat('f', 64), expires_at = now() + interval '1 day'"
            " WHERE id = :id",
            RESTRICT_VIOLATION,
            id=s.INV_WS_A2_REVOKED,
        )


def test_platform_role_can_issue_invitations_but_not_accept_them(platform_engine: Engine) -> None:
    with platform_tx(platform_engine) as session:
        session.execute(
            text(
                "INSERT INTO invitations (id, scope, email, role_id, token_hash, expires_at)"
                " VALUES (:id, 'platform', 'new-platform@example.test', :role, repeat('a', 64),"
                " now() + interval '72 hours')"
            ),
            {"id": uuid.uuid4(), "role": s.ROLE_PLATFORM},
        )
        # (Marking one accepted is refused by separate defenses, each proven alone below.)


# ------------------- each defense alone: exact SQLSTATE and the defense's own message ---------
# 42501 is raised both for a missing privilege ("permission denied") and for an RLS policy
# ("new row violates row-level security policy"), so these tests also match the message text.
# Each statement is built so that ONLY the defense under test can stop it.

ACCEPTED_ONLY = "UPDATE invitations SET status = 'ACCEPTED' WHERE id = :id"
ACCEPTANCE_COLUMNS = (
    "UPDATE invitations SET accepted_by = :user, accepted_at = now() WHERE id = :id"
)


def test_privilege_alone_app_role_cannot_write_the_acceptance_columns(app_engine: Engine) -> None:
    with tenant_tx(CTX_A1, app_engine) as session:
        expect_error_text(
            session,
            ACCEPTANCE_COLUMNS,
            RLS_OR_PRIVILEGE,
            "permission denied",
            user=s.USER_A1,
            id=s.INV_WS_A1,
        )


def test_privilege_alone_platform_role_cannot_write_the_acceptance_columns(
    platform_engine: Engine,
) -> None:
    with platform_tx(platform_engine) as session:
        expect_error_text(
            session,
            ACCEPTANCE_COLUMNS,
            RLS_OR_PRIVILEGE,
            "permission denied",
            user=s.USER_A1,
            id=s.INV_PLATFORM,
        )


def test_privilege_alone_app_and_platform_cannot_insert_a_non_pending_status(
    app_engine: Engine, platform_engine: Engine
) -> None:
    # `status` is not an INSERT column for these roles, so a new row is always PENDING.
    insert = (
        "INSERT INTO invitations (id, scope, organization_id, workspace_id, email, role_id,"
        " token_hash, expires_at, status)"
        " VALUES (:id, 'workspace', :org, :ws, 'p2@example.test', :role, repeat('b', 64),"
        " now() + interval '1 day', 'ACCEPTED')"
    )
    params = {"org": s.ORG_A, "ws": s.WS_A1, "role": s.ROLE_A1}
    with tenant_tx(CTX_A1, app_engine) as session:
        expect_error_text(
            session, insert, RLS_OR_PRIVILEGE, "permission denied", id=uuid.uuid4(), **params
        )
    with platform_tx(platform_engine) as session:
        expect_error_text(
            session, insert, RLS_OR_PRIVILEGE, "permission denied", id=uuid.uuid4(), **params
        )


def test_rls_alone_app_role_cannot_set_status_accepted(app_engine: Engine) -> None:
    with tenant_tx(CTX_A1, app_engine) as session:
        expect_error_text(
            session, ACCEPTED_ONLY, RLS_OR_PRIVILEGE, "row-level security", id=s.INV_WS_A1
        )


def test_rls_alone_platform_role_cannot_set_status_accepted(platform_engine: Engine) -> None:
    with platform_tx(platform_engine) as session:
        expect_error_text(
            session, ACCEPTED_ONLY, RLS_OR_PRIVILEGE, "row-level security", id=s.INV_PLATFORM
        )


def test_check_constraint_alone_rejects_accepted_without_acceptor(
    admin: "psycopg.Connection[Any]",
) -> None:
    # A superuser bypasses RLS and privileges, so only the CHECK constraint can stop this.
    with pytest.raises(psycopg.Error) as info, admin.transaction():
        admin.execute("UPDATE invitations SET status = 'ACCEPTED' WHERE id = %s", (s.INV_WS_A1,))
    assert info.value.sqlstate == CHECK_VIOLATION
    assert "ck_invitations_accepted" in str(info.value)


def test_rls_alone_stops_a_user_whose_id_is_not_the_authenticated_one(
    auth_engine: Engine,
) -> None:
    # The email is new, so no unique constraint is involved; only the policy can refuse.
    with auth_tx(auth_engine, **keys(s.INV_WS_A1_EXISTING, s.USER_ORG_A)) as session:
        expect_error_text(
            session,
            "INSERT INTO users (id, email, full_name, status, account_type)"
            " VALUES (:id, 'unique-new@example.test', 'X', 'ACTIVE', 'TENANT')",
            RLS_OR_PRIVILEGE,
            "row-level security",
            id=uuid.uuid4(),
        )


def test_unique_constraint_alone_stops_a_second_account_for_an_existing_email(
    auth_engine: Engine,
) -> None:
    new_id = uuid.uuid4()
    # Everything the policy checks is satisfied (right invitation, right email, right type,
    # id equals the key), so only the platform-wide unique email index can refuse.
    with auth_tx(auth_engine, **keys(s.INV_WS_A1_EXISTING, new_id)) as session:
        expect_error_text(
            session,
            "INSERT INTO users (id, email, full_name, status, account_type)"
            " VALUES (:id, :email, 'Dup', 'ACTIVE', 'TENANT')",
            UNIQUE_VIOLATION,
            "uq_users_email_active",
            id=new_id,
            email=s.EMAIL_USER_ORG_A,
        )


# ------------------------------------ database constraints ----------------------------------


def test_one_pending_invitation_per_target_and_email(admin: "psycopg.Connection[Any]") -> None:
    with_dup = (
        "INSERT INTO invitations (scope, organization_id, workspace_id, email, role_id,"
        " token_hash, expires_at) VALUES ('workspace', %s, %s, %s, %s, %s,"
        " now() + interval '1 day')"
    )
    expect_pg_error(
        admin,
        with_dup,
        (s.ORG_A, s.WS_A1, s.INVITE_EMAIL[s.INV_WS_A1], s.ROLE_A1, "8" * 64),
        UNIQUE_VIOLATION,
    )


def test_role_must_belong_to_the_invitations_scope_and_workspace(
    admin: "psycopg.Connection[Any]",
) -> None:
    statement = (
        "INSERT INTO invitations (scope, organization_id, workspace_id, email, role_id,"
        " token_hash, expires_at) VALUES (%s, %s, %s, 'z@example.test', %s, %s,"
        " now() + interval '1 day')"
    )
    # A platform role on a workspace invitation, and another workspace's role on this one.
    expect_pg_error(
        admin, statement, ("workspace", s.ORG_A, s.WS_A1, s.ROLE_PLATFORM, "7" * 64), FK_VIOLATION
    )
    expect_pg_error(
        admin, statement, ("workspace", s.ORG_A, s.WS_A1, s.ROLE_A2, "7" * 64), FK_VIOLATION
    )


def test_scope_matrix_and_token_hash_format_are_enforced(admin: "psycopg.Connection[Any]") -> None:
    statement = (
        "INSERT INTO invitations (scope, organization_id, workspace_id, email, role_id,"
        " token_hash, expires_at) VALUES (%s, %s, %s, 'y@example.test', %s, %s,"
        " now() + interval '1 day')"
    )
    expect_pg_error(
        admin,
        statement,
        ("organization", s.ORG_A, s.WS_A1, s.ROLE_ORG_A, "6" * 64),
        CHECK_VIOLATION,
    )
    expect_pg_error(
        admin, statement, ("platform", s.ORG_A, None, s.ROLE_PLATFORM, "6" * 64), CHECK_VIOLATION
    )
    expect_pg_error(
        admin, statement, ("workspace", s.ORG_A, s.WS_A1, s.ROLE_A1, "not-a-hash"), CHECK_VIOLATION
    )


def test_terminal_invitations_cannot_change_even_for_a_superuser(
    admin: "psycopg.Connection[Any]",
) -> None:
    for invitation in (s.INV_WS_A2_ACCEPTED, s.INV_WS_A2_REVOKED):
        expect_pg_error(
            admin,
            "UPDATE invitations SET expires_at = now() + interval '10 days' WHERE id = %s",
            (invitation,),
            RESTRICT_VIOLATION,
        )
