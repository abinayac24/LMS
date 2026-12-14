"""Tests for migration 0013 and 0014:
- agnohire_app column-level privileges on organizations (16 granted, excluded denied)
- WorkspaceAccessDep verification under narrowed grant
- enforce_organization_max_workspaces_update trigger (fails below active workspaces, passes at/above)
- customer_profiles privileges: agnohire_platform works, agnohire_app & agnohire_auth denied
- customer_profiles account manager FK: PLATFORM account allowed, TENANT account rejected
"""

import uuid
from typing import Any

import pytest
from sqlalchemy import Engine, text
from sqlalchemy.exc import DBAPIError

from app.auth.principal import Principal
from app.tenancy.context import TenantContext
from app.tenancy.dependencies import resolve_workspace_access
from scripts import seed_test_tenants as s
from tests.db.helpers import (
    CHECK_VIOLATION,
    FK_VIOLATION,
    RLS_OR_PRIVILEGE,
    auth_tx,
    expect_error,
    platform_tx,
    scalar,
    tenant_tx,
)

INSUFFICIENT_PRIVILEGE = "42501"

GRANTED_COLUMNS = [
    "id",
    "name",
    "code",
    "type",
    "status",
    "provisioning_status",
    "timezone",
    "locale",
    "date_format",
    "website",
    "description",
    "logo_reference",
    "created_at",
    "updated_at",
    "deleted_at",
    "version",
]

EXCLUDED_COLUMNS = [
    # Entitlement & system audit columns
    "max_workspaces",
    "created_by",
    "updated_by",
    # Profile & tax
    "legal_name",
    "registration_number",
    "tax_id",
    "country",
    # Registered address
    "registered_address_line1",
    "registered_address_line2",
    "registered_city",
    "registered_state",
    "registered_postal_code",
    # Primary contact
    "primary_contact_name",
    "primary_contact_designation",
    "primary_contact_email",
    "primary_contact_phone",
    "primary_contact_alternate_phone",
    # Billing
    "billing_same_as_registered",
    "billing_address_line1",
    "billing_address_line2",
    "billing_city",
    "billing_state",
    "billing_postal_code",
    "billing_country",
    "billing_contact_name",
    "billing_contact_email",
    "billing_contact_phone",
    "billing_currency",
]


def test_app_role_reads_granted_columns_on_organizations(app_engine: Engine) -> None:
    """agnohire_app can SELECT all 16 granted columns in tenant context."""
    cols_sql = ", ".join(GRANTED_COLUMNS)
    query = f"SELECT {cols_sql} FROM organizations WHERE id = :org_id"
    ctx = TenantContext(organization_id=s.ORG_A, workspace_id=s.WS_A1, user_id=s.USER_A1)
    with tenant_tx(ctx, app_engine) as sess:
        row = sess.execute(text(query), {"org_id": s.ORG_A}).first()
        assert row is not None
        assert row.id == s.ORG_A


def test_app_role_denied_on_every_excluded_column(app_engine: Engine) -> None:
    """agnohire_app gets insufficient_privilege ('permission denied') for every excluded column.

    Runs each column query in its own transaction so one expected privilege error rolls back
    cleanly and cannot abort subsequent column checks.
    """
    ctx = TenantContext(organization_id=s.ORG_A, workspace_id=s.WS_A1, user_id=s.USER_A1)
    for col in EXCLUDED_COLUMNS:
        query = text(f"SELECT {col} FROM organizations WHERE id = :org_id")
        with pytest.raises(DBAPIError) as excinfo, tenant_tx(ctx, app_engine) as sess:
            sess.execute(query, {"org_id": s.ORG_A})
        err = excinfo.value
        assert err.orig is not None
        assert getattr(err.orig, "sqlstate", None) == INSUFFICIENT_PRIVILEGE
        err_msg = str(err.orig).lower()
        assert "permission denied" in err_msg, (
            f"Expected 'permission denied' error message for excluded column '{col}', "
            f"got: {err.orig}"
        )


def test_workspace_access_check_works_under_narrow_grant(
    monkeypatch: Any, app_engine: Engine
) -> None:
    """resolve_workspace_access succeeds for a valid member under the narrowed grant."""
    principal = Principal(
        user_id=s.USER_A1,
        session_id=s.SESSION_A1,
        audience="tenant",
        amr=("pwd",),
    )
    import app.tenancy.session as tenancy_session

    monkeypatch.setattr(tenancy_session, "get_engine", lambda: app_engine)
    access = resolve_workspace_access(principal, s.WS_A1)
    assert access.organization_id == s.ORG_A
    assert access.workspace_id == s.WS_A1


def test_max_workspaces_reduce_trigger(platform_engine: Engine) -> None:
    """Cannot reduce max_workspaces below the number of active workspaces."""
    with platform_tx(platform_engine) as sess:
        # Create an org with max_workspaces = 3
        org_id = scalar(
            sess,
            "INSERT INTO organizations (name, code, type, max_workspaces, billing_currency)"
            " VALUES ('Test Org MW', 'TEST-ORG-MW', 'EDUCATION_GROUP', 3, 'USD') RETURNING id",
        )
        # Insert 2 workspaces
        sess.execute(
            text(
                "INSERT INTO workspaces (id, organization_id, name, code)"
                " VALUES (gen_random_uuid(), :org_id, 'WS 1', 'WS-1'),"
                "        (gen_random_uuid(), :org_id, 'WS 2', 'WS-2')"
            ),
            {"org_id": org_id},
        )

        # Reducing to 2 (equal to count) succeeds
        sess.execute(
            text("UPDATE organizations SET max_workspaces = 2 WHERE id = :org_id"),
            {"org_id": org_id},
        )

        # Reducing to 1 (less than active count of 2) fails with CHECK_VIOLATION
        expect_error(
            sess,
            "UPDATE organizations SET max_workspaces = 1 WHERE id = :org_id",
            CHECK_VIOLATION,
            org_id=org_id,
        )


def test_customer_profiles_privileges(
    platform_engine: Engine, app_engine: Engine, auth_engine: Engine
) -> None:
    """customer_profiles is readable/writable by agnohire_platform, denied to app and auth."""
    # 1. Platform can insert and read
    with platform_tx(platform_engine) as sess:
        sess.execute(
            text(
                "INSERT INTO customer_profiles (organization_id, lead_source, internal_notes)"
                " VALUES (:org_id, 'Inbound', 'High value') ON CONFLICT (organization_id) DO UPDATE"
                " SET internal_notes = 'Updated'"
            ),
            {"org_id": s.ORG_A},
        )
        row = sess.execute(
            text(
                "SELECT lead_source, internal_notes FROM customer_profiles WHERE organization_id = :org_id"
            ),
            {"org_id": s.ORG_A},
        ).first()
        assert row is not None
        assert row.lead_source == "Inbound"

    # 2. agnohire_app cannot SELECT customer_profiles
    ctx = TenantContext(organization_id=s.ORG_A, workspace_id=s.WS_A1, user_id=s.USER_A1)
    with tenant_tx(ctx, app_engine) as sess:
        expect_error(
            sess,
            "SELECT * FROM customer_profiles WHERE organization_id = :org_id",
            RLS_OR_PRIVILEGE,
            org_id=s.ORG_A,
        )

    # 3. agnohire_auth cannot SELECT customer_profiles
    with auth_tx(auth_engine) as sess:
        expect_error(
            sess,
            "SELECT * FROM customer_profiles WHERE organization_id = :org_id",
            RLS_OR_PRIVILEGE,
            org_id=s.ORG_A,
        )


def test_customer_profiles_account_manager_account_type(
    admin: Any, platform_engine: Engine
) -> None:
    """account_manager_id must reference a PLATFORM user, rejected for a TENANT user."""
    # Insert users as superuser admin (agnohire_platform does not have users INSERT privilege)
    platform_user_id = uuid.uuid4()
    tenant_user_id = uuid.uuid4()
    try:
        admin.execute(
            "INSERT INTO users (id, email, full_name, account_type)"
            " VALUES (%s, 'mgr-platform@example.test', 'Platform Mgr', 'PLATFORM')",
            (platform_user_id,),
        )
        admin.execute(
            "INSERT INTO users (id, email, full_name, account_type)"
            " VALUES (%s, 'mgr-tenant@example.test', 'Tenant User', 'TENANT')",
            (tenant_user_id,),
        )
        admin.commit()

        with platform_tx(platform_engine) as sess:
            # Valid: assigning platform user as account manager
            sess.execute(
                text(
                    "INSERT INTO customer_profiles (organization_id, account_manager_id)"
                    " VALUES (:org_id, :mgr_id) ON CONFLICT (organization_id) DO UPDATE"
                    " SET account_manager_id = :mgr_id"
                ),
                {"org_id": s.ORG_B, "mgr_id": platform_user_id},
            )

            # Invalid: assigning tenant user as account manager fails foreign key check
            expect_error(
                sess,
                "UPDATE customer_profiles SET account_manager_id = :tenant_id"
                " WHERE organization_id = :org_id",
                FK_VIOLATION,
                tenant_id=tenant_user_id,
                org_id=s.ORG_B,
            )
    finally:
        admin.execute(
            "DELETE FROM customer_profiles WHERE organization_id = %s",
            (str(s.ORG_B),),
        )
        admin.execute(
            "DELETE FROM users WHERE id IN (%s, %s)",
            (platform_user_id, tenant_user_id),
        )
        admin.commit()
