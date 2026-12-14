"""Platform and tenant accounts are separate, enforced by the database (ADR-0011, ADR-0024).

A platform account can never hold a tenant membership, a tenant account can never hold a platform
role, and `users.account_type` can neither be chosen by the platform role nor changed afterwards.
"""

import uuid
from typing import Any

import psycopg
from sqlalchemy import Engine, text

from app.tenancy.context import TenantContext
from scripts import seed_test_tenants as s
from tests.db.helpers import (
    CHECK_VIOLATION,
    FK_VIOLATION,
    RESTRICT_VIOLATION,
    RLS_OR_PRIVILEGE,
    expect_error,
    expect_pg_error,
    platform_tx,
    run,
    scalar,
    tenant_tx,
)

PLATFORM_USER = uuid.uuid4()


def make_platform_user(admin: "psycopg.Connection[Any]") -> uuid.UUID:
    run(
        admin,
        "INSERT INTO users (id, email, full_name, account_type)"
        " VALUES (%s, 'platform-person@example.test', 'Platform Person', 'PLATFORM')",
        (PLATFORM_USER,),
    )
    return PLATFORM_USER


def test_platform_account_cannot_become_a_tenant_member(admin: "psycopg.Connection[Any]") -> None:
    user = make_platform_user(admin)
    expect_pg_error(
        admin,
        "INSERT INTO workspace_memberships (organization_id, workspace_id, user_id)"
        " VALUES (%s, %s, %s)",
        (s.ORG_A, s.WS_A1, user),
        FK_VIOLATION,
    )
    expect_pg_error(
        admin,
        "INSERT INTO organization_memberships (organization_id, user_id) VALUES (%s, %s)",
        (s.ORG_A, user),
        FK_VIOLATION,
    )


def test_tenant_membership_cannot_claim_a_platform_account_type(
    admin: "psycopg.Connection[Any]",
) -> None:
    user = make_platform_user(admin)
    expect_pg_error(
        admin,
        "INSERT INTO workspace_memberships (organization_id, workspace_id, user_id,"
        " user_account_type) VALUES (%s, %s, %s, 'PLATFORM')",
        (s.ORG_A, s.WS_A1, user),
        CHECK_VIOLATION,
    )


def test_platform_role_goes_only_to_platform_accounts(admin: "psycopg.Connection[Any]") -> None:
    user = make_platform_user(admin)
    insert = (
        "INSERT INTO role_assignments (user_id, user_account_type, role_id, scope)"
        " VALUES (%s, %s, %s, 'platform')"
    )
    run(admin, insert, (user, "PLATFORM", s.ROLE_PLATFORM))  # allowed
    # A tenant user: claiming PLATFORM contradicts users.account_type; claiming TENANT
    # contradicts the scope.
    expect_pg_error(admin, insert, (s.USER_A1, "PLATFORM", s.ROLE_PLATFORM), FK_VIOLATION)
    expect_pg_error(admin, insert, (s.USER_A1, "TENANT", s.ROLE_PLATFORM), CHECK_VIOLATION)


def test_platform_account_cannot_hold_a_workspace_role(admin: "psycopg.Connection[Any]") -> None:
    user = make_platform_user(admin)
    expect_pg_error(
        admin,
        "INSERT INTO role_assignments (user_id, user_account_type, role_id, scope, organization_id,"
        " workspace_id) VALUES (%s, 'PLATFORM', %s, 'workspace', %s, %s)",
        (user, s.ROLE_A1, s.ORG_A, s.WS_A1),
        CHECK_VIOLATION,
    )


def test_account_type_is_immutable(admin: "psycopg.Connection[Any]") -> None:
    expect_pg_error(
        admin,
        "UPDATE users SET account_type = 'PLATFORM' WHERE id = %s",
        (s.USER_A1,),
        RESTRICT_VIOLATION,
    )


def test_platform_role_cannot_choose_the_account_type(platform_engine: Engine) -> None:
    with platform_tx(platform_engine) as session:
        expect_error(
            session,
            "INSERT INTO users (email, full_name, account_type)"
            " VALUES ('sneaky@example.test', 'Sneaky', 'PLATFORM')",
            RLS_OR_PRIVILEGE,
        )
        # It can still read the type, and ordinary (tenant) provisioning is unchanged.
        assert scalar(session, "SELECT count(*) FROM users WHERE account_type = 'TENANT'") == 5
        session.execute(
            text("INSERT INTO users (email, full_name) VALUES ('t@example.test', 'Tenant User')")
        )


def test_app_role_can_read_the_account_type(app_engine: Engine) -> None:
    ctx = TenantContext(s.ORG_A, s.WS_A1, s.USER_A1)
    with tenant_tx(ctx, app_engine) as session:
        assert (
            scalar(session, "SELECT account_type FROM users WHERE id = :id", id=s.USER_A1)
            == "TENANT"
        )
