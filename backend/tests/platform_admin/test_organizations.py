"""Tests for Phase 4 Super Admin organization management and CRM profile APIs."""

import uuid
from typing import Any

import psycopg
import pytest
from fastapi.testclient import TestClient

from app.workers import queue
from tests.platform_admin.conftest import RoleFactory
from tests.platform_admin.helpers import (
    audit_rows,
    call,
    data_of,
    new_key,
    owner,
    with_permissions,
)

ORGS = "/api/v1/platform/organizations"


def sample_org_payload(code: str, admin_email: str) -> dict[str, Any]:
    return {
        "name": f"Test Org {code}",
        "code": code,
        "type": "CORPORATE",
        "max_workspaces": 5,
        "billing_currency": "USD",
        "timezone": "UTC",
        "locale": "en",
        "date_format": "YYYY-MM-DD",
        "legal_name": f"Legal Corp {code}",
        "registration_number": "REG-12345",
        "tax_id": "TAX-98765",
        "country": "United States",
        "registered_address_line1": "100 Market St",
        "registered_city": "San Francisco",
        "registered_state": "CA",
        "registered_postal_code": "94105",
        "primary_contact_name": "Alice Primary",
        "primary_contact_email": "alice@example.com",
        "primary_contact_phone": "+1-555-0100",
        "billing_same_as_registered": True,
        "billing_contact_name": "Bob Billing",
        "billing_contact_email": "bob@example.com",
        "billing_contact_phone": "+1-555-0101",
        "admin_email": admin_email.lower(),
        "admin_full_name": "Admin User",
        "lead_source": "Inbound Website",
        "internal_notes": "Key enterprise customer",
    }


def test_create_organization_atomic_success(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    adm = owner(api, db_admin, password_hash)
    code = f"ACME_{uuid.uuid4().hex[:6].upper()}"
    email = f"admin_{code.lower()}@example.test"
    payload = sample_org_payload(code, email)

    resp = call(api, "POST", ORGS, adm.token, json=payload, key=new_key())
    assert resp.status_code == 201
    data = data_of(resp)

    # 1. Structure check
    assert data["code"] == code
    assert data["status"] == "ACTIVE"
    assert data["max_workspaces"] == 5
    assert data["billing_currency"] == "USD"
    assert data["email_queued"] is True
    assert "admin_invitation_id" in data

    # 2. Privacy & Security: NEVER return invitation token or link
    resp_text = resp.text.lower()
    assert "token" not in data
    assert "invitation_token" not in data
    assert "token_hash" not in resp_text
    assert "link" not in data

    # 3. Database verification
    org_id = data["id"]
    row = db_admin.execute(
        "SELECT name, status, billing_currency FROM organizations WHERE id = %s", (org_id,)
    ).fetchone()
    assert row is not None
    assert row[1] == "ACTIVE"
    assert row[2] == "USD"

    # Customer profile created
    cp = db_admin.execute(
        "SELECT lead_source, internal_notes FROM customer_profiles WHERE organization_id = %s",
        (org_id,),
    ).fetchone()
    assert cp is not None
    assert cp[0] == "Inbound Website"

    # Role instantiated from role_templates
    role = db_admin.execute(
        "SELECT code, name FROM roles WHERE organization_id = %s AND scope = 'organization'",
        (org_id,),
    ).fetchone()
    assert role is not None
    assert role[0] == "organization_admin"

    # Invitation created
    inv = db_admin.execute(
        "SELECT email, status, scope FROM invitations WHERE id = %s",
        (data["admin_invitation_id"],),
    ).fetchone()
    assert inv is not None
    assert inv[0] == email
    assert inv[1] == "PENDING"
    assert inv[2] == "organization"


def test_idempotency_replay_identical_body(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    adm = owner(api, db_admin, password_hash)
    code = f"IDEM_{uuid.uuid4().hex[:6].upper()}"
    email = f"admin_{code.lower()}@example.test"
    payload = sample_org_payload(code, email)
    key = new_key()

    # First call
    resp1 = call(api, "POST", ORGS, adm.token, json=payload, key=key)
    assert resp1.status_code == 201
    data1 = data_of(resp1)

    # Replay with identical body & key
    resp2 = call(api, "POST", ORGS, adm.token, json=payload, key=key)
    assert resp2.status_code == 201
    data2 = data_of(resp2)

    assert data1["id"] == data2["id"]
    assert data1["admin_invitation_id"] == data2["admin_invitation_id"]

    # Exactly ONE organization and invitation created in database
    row = db_admin.execute("SELECT count(*) FROM organizations WHERE code = %s", (code,)).fetchone()
    assert row is not None
    assert row[0] == 1


def test_idempotency_different_body_refused(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    adm = owner(api, db_admin, password_hash)
    key = new_key()
    code1 = f"IDEM1_{uuid.uuid4().hex[:6].upper()}"
    code2 = f"IDEM2_{uuid.uuid4().hex[:6].upper()}"

    p1 = sample_org_payload(code1, f"adm_{code1}@example.test")
    p2 = sample_org_payload(code2, f"adm_{code2}@example.test")

    resp1 = call(api, "POST", ORGS, adm.token, json=p1, key=key)
    assert resp1.status_code == 201

    resp2 = call(api, "POST", ORGS, adm.token, json=p2, key=key)
    assert resp2.status_code == 422
    err = resp2.json()["error"]
    assert err["code"] == "IDEMPOTENCY_KEY_REUSED"


def test_idempotency_missing_key_refused(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    adm = owner(api, db_admin, password_hash)
    payload = sample_org_payload("NOKEY", "nokey@example.test")

    resp = call(api, "POST", ORGS, adm.token, json=payload)
    assert resp.status_code == 400
    assert resp.json()["error"]["code"] == "IDEMPOTENCY_KEY_REQUIRED"


def test_reject_unknown_extra_fields(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    adm = owner(api, db_admin, password_hash)
    code = f"EXTRA_{uuid.uuid4().hex[:6].upper()}"
    p = sample_org_payload(code, f"adm_{code}@example.test")
    resp = call(api, "POST", ORGS, adm.token, json=p, key=new_key())
    org_id = data_of(resp)["id"]

    # Attempting to PATCH with code (which is immutable) or extra fields
    patch_resp = call(
        api,
        "PATCH",
        f"{ORGS}/{org_id}/profile",
        adm.token,
        json={"version": 1, "code": "NEWCODE", "unknown_field": "bad"},
    )
    assert patch_resp.status_code == 422
    assert "extra_forbidden" in patch_resp.text


def test_suspension_reason_length_validation(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    adm = owner(api, db_admin, password_hash)
    code = f"SUSP_{uuid.uuid4().hex[:6].upper()}"
    p = sample_org_payload(code, f"adm_{code}@example.test")
    resp = call(api, "POST", ORGS, adm.token, json=p, key=new_key())
    org_id = data_of(resp)["id"]

    # 1. Reason too short (< 5 chars) -> 422
    r_short = call(api, "POST", f"{ORGS}/{org_id}/suspend", adm.token, json={"reason": "bad"})
    assert r_short.status_code == 422

    # 2. Reason too long (> 500 chars) -> 422
    r_long = call(api, "POST", f"{ORGS}/{org_id}/suspend", adm.token, json={"reason": "x" * 501})
    assert r_long.status_code == 422

    # 3. Valid reason -> 200
    r_valid = call(
        api,
        "POST",
        f"{ORGS}/{org_id}/suspend",
        adm.token,
        json={"reason": "Billing overdue for 60 days"},
    )
    assert r_valid.status_code == 200
    assert data_of(r_valid)["status"] == "SUSPENDED"


def test_suspension_and_activation_conflict(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    adm = owner(api, db_admin, password_hash)
    code = f"CONF_{uuid.uuid4().hex[:6].upper()}"
    p = sample_org_payload(code, f"adm_{code}@example.test")
    resp = call(api, "POST", ORGS, adm.token, json=p, key=new_key())
    org_id = data_of(resp)["id"]

    # Activating an already ACTIVE org -> 409
    act_resp = call(
        api, "POST", f"{ORGS}/{org_id}/activate", adm.token, json={"reason": "Already active"}
    )
    assert act_resp.status_code == 409
    assert act_resp.json()["error"]["code"] == "ORGANIZATION_ALREADY_ACTIVE"

    # Suspend
    call(api, "POST", f"{ORGS}/{org_id}/suspend", adm.token, json={"reason": "Policy hold"})

    # Suspending an already SUSPENDED org -> 409
    susp_resp = call(
        api, "POST", f"{ORGS}/{org_id}/suspend", adm.token, json={"reason": "Repeat hold"}
    )
    assert susp_resp.status_code == 409
    assert susp_resp.json()["error"]["code"] == "ORGANIZATION_ALREADY_SUSPENDED"


def test_stale_version_conflict(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    adm = owner(api, db_admin, password_hash)
    code = f"VER_{uuid.uuid4().hex[:6].upper()}"
    p = sample_org_payload(code, f"adm_{code}@example.test")
    resp = call(api, "POST", ORGS, adm.token, json=p, key=new_key())
    org_id = data_of(resp)["id"]

    # Initial version is 1. Send stale version 99.
    patch_resp = call(
        api,
        "PATCH",
        f"{ORGS}/{org_id}/profile",
        adm.token,
        json={"version": 99, "name": "Changed Name"},
    )
    assert patch_resp.status_code == 409
    err = patch_resp.json()["error"]
    assert err["code"] == "VERSION_CONFLICT"
    assert err["details"][0]["field"] == "version"
    assert err["details"][0]["current_version"] == 1


def test_tenant_account_manager_rejected(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    adm = owner(api, db_admin, password_hash)
    # Insert a TENANT user
    tenant_uid = uuid.uuid4()
    db_admin.execute(
        "INSERT INTO users (id, email, full_name, account_type)"
        " VALUES (%s, 'tenant_mgr@example.test', 'Tenant Mgr', 'TENANT')",
        (tenant_uid,),
    )
    db_admin.commit()

    code = f"MGR_{uuid.uuid4().hex[:6].upper()}"
    p = sample_org_payload(code, f"adm_{code}@example.test")
    p["account_manager_id"] = str(tenant_uid)

    try:
        resp = call(api, "POST", ORGS, adm.token, json=p, key=new_key())
        assert resp.status_code == 422
        err = resp.json()["error"]
        assert err["code"] == "INVALID_ACCOUNT_MANAGER"
    finally:
        db_admin.execute("DELETE FROM users WHERE id = %s", (tenant_uid,))
        db_admin.commit()


def test_duplicate_code_returns_409(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    adm = owner(api, db_admin, password_hash)
    code = f"DUP_{uuid.uuid4().hex[:6].upper()}"
    p1 = sample_org_payload(code, f"adm1_{code}@example.test")
    p2 = sample_org_payload(code, f"adm2_{code}@example.test")

    r1 = call(api, "POST", ORGS, adm.token, json=p1, key=new_key())
    assert r1.status_code == 201

    r2 = call(api, "POST", ORGS, adm.token, json=p2, key=new_key())
    assert r2.status_code == 409
    assert r2.json()["error"]["code"] == "ORGANIZATION_CODE_EXISTS"


def test_concurrent_create_same_code_different_keys(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    adm = owner(api, db_admin, password_hash)
    code = f"CONCUR_{uuid.uuid4().hex[:6].upper()}"
    p1 = sample_org_payload(code, f"a1_{code}@example.test")
    p2 = sample_org_payload(code, f"a2_{code}@example.test")

    key1 = new_key()
    key2 = new_key()

    r1 = call(api, "POST", ORGS, adm.token, json=p1, key=key1)
    r2 = call(api, "POST", ORGS, adm.token, json=p2, key=key2)

    statuses = [r1.status_code, r2.status_code]
    assert 201 in statuses
    assert 409 in statuses


def test_max_workspaces_schema_validation(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    adm = owner(api, db_admin, password_hash)
    code = f"MWVAL_{uuid.uuid4().hex[:6].upper()}"
    p = sample_org_payload(code, f"adm_{code}@example.test")

    # < 1 rejected
    p["max_workspaces"] = 0
    r_zero = call(api, "POST", ORGS, adm.token, json=p, key=new_key())
    assert r_zero.status_code == 422

    # > 1000 rejected
    p["max_workspaces"] = 1001
    r_thousand = call(api, "POST", ORGS, adm.token, json=p, key=new_key())
    assert r_thousand.status_code == 422


def test_max_workspaces_reduce_below_active_returns_409(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    adm = owner(api, db_admin, password_hash)
    code = f"MWR_{uuid.uuid4().hex[:6].upper()}"
    p = sample_org_payload(code, f"adm_{code}@example.test")
    p["max_workspaces"] = 3
    resp = call(api, "POST", ORGS, adm.token, json=p, key=new_key())
    org_id = data_of(resp)["id"]

    # Insert 2 active workspaces directly into database
    ws1_id, ws2_id = uuid.uuid4(), uuid.uuid4()
    db_admin.execute(
        "INSERT INTO workspaces (id, organization_id, name, code)"
        " VALUES (%s, %s, 'WS 1', 'WS-1'), (%s, %s, 'WS 2', 'WS-2')",
        (ws1_id, org_id, ws2_id, org_id),
    )
    db_admin.commit()

    try:
        # Attempt to reduce max_workspaces to 1 (below 2 active)
        patch_resp = call(
            api,
            "PATCH",
            f"{ORGS}/{org_id}/profile",
            adm.token,
            json={"version": 1, "max_workspaces": 1},
        )
        assert patch_resp.status_code == 409
        err = patch_resp.json()["error"]
        assert err["code"] == "WORKSPACE_LIMIT_BELOW_ACTIVE"
        assert err["details"][0]["current_active_workspaces"] == 2
    finally:
        db_admin.execute("DELETE FROM workspaces WHERE organization_id = %s", (org_id,))
        db_admin.commit()


def test_audit_privacy_no_personal_data(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    adm = owner(api, db_admin, password_hash)
    req_id = f"req-{uuid.uuid4().hex[:8]}"
    code = f"AUD_{uuid.uuid4().hex[:6].upper()}"
    p = sample_org_payload(code, f"adm_{code}@example.test")

    resp = call(api, "POST", ORGS, adm.token, json=p, key=new_key(), request_id=req_id)
    assert resp.status_code == 201

    events = audit_rows(db_admin, req_id)
    assert len(events) >= 1

    # Verify no personal contacts or billing values are audited
    forbidden_terms = {
        "alice primary",
        "alice@example.com",
        "+1-555-0100",
        "bob billing",
        "bob@example.com",
        "+1-555-0101",
        "100 market st",
        "94105",
        "tax-98765",
        "reg-12345",
    }
    for ev in events:
        text_repr = str(ev).lower()
        for term in forbidden_terms:
            assert term not in text_repr, f"Personal data '{term}' found in audit event: {ev}"


def test_allow_listed_sort_and_filter(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    adm = owner(api, db_admin, password_hash)

    # 1. Invalid sort field -> 422
    resp_bad = call(api, "GET", ORGS, adm.token, params={"sort_by": "unlisted_column"})
    assert resp_bad.status_code == 422
    assert resp_bad.json()["error"]["code"] == "INVALID_SORT_FIELD"

    # 2. Valid sort fields
    for col in ("name", "code", "created_at", "status", "max_workspaces"):
        resp = call(api, "GET", ORGS, adm.token, params={"sort_by": col, "sort_order": "asc"})
        assert resp.status_code == 200

    # 3. Filter by status
    resp_filt = call(api, "GET", ORGS, adm.token, params={"status": "ACTIVE"})
    assert resp_filt.status_code == 200


def test_redis_unavailable_outbox_failure(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    adm = owner(api, db_admin, password_hash)
    code = f"REDIS_{uuid.uuid4().hex[:6].upper()}"
    p = sample_org_payload(code, f"adm_{code}@example.test")

    # Simulate queue failure
    def mock_enqueue(*args: Any, **kwargs: Any) -> None:
        raise queue.QueueUnavailableError("redis down")

    monkeypatch.setattr(queue, "enqueue", mock_enqueue)

    resp = call(api, "POST", ORGS, adm.token, json=p, key=new_key())
    assert resp.status_code == 201
    data = data_of(resp)

    # Creation succeeded, but email_queued is False
    assert data["email_queued"] is False

    # Audited as invitation.delivery_failed
    fail_event = db_admin.execute(
        "SELECT action, after_values FROM audit_events WHERE action = 'invitation.delivery_failed'"
        " AND resource_id = %s",
        (data["admin_invitation_id"],),
    ).fetchone()
    assert fail_event is not None
    assert fail_event[1]["reason"] == "redis_unavailable"


def test_platform_permissions_gate(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    make_role: RoleFactory,
) -> None:
    # Admin with only customer.view_all cannot create organizations
    adm = with_permissions(api, db_admin, password_hash, make_role, "customer.view_all")
    p = sample_org_payload("NOPERM", "noperm@example.test")

    resp = call(api, "POST", ORGS, adm.token, json=p, key=new_key())
    assert resp.status_code == 403
    assert resp.json()["error"]["code"] == "PERMISSION_DENIED"


def test_delete_organization_soft_deletes(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
) -> None:
    adm = owner(api, db_admin, password_hash)
    code = f"DEL_{uuid.uuid4().hex[:6]}".upper()
    admin_email = f"adm_{code.lower()}@deltest.com"
    payload = sample_org_payload(code, admin_email)
    payload["lead_source"] = "To Be Deleted"

    create_resp = call(api, "POST", ORGS, adm.token, json=payload, key=new_key())
    assert create_resp.status_code == 201
    org_id = data_of(create_resp)["id"]

    # Verify rows exist
    row_orgs = db_admin.execute(
        "SELECT count(*) FROM organizations WHERE id = %s", (org_id,)
    ).fetchone()
    assert row_orgs is not None and row_orgs[0] == 1

    row_crm = db_admin.execute(
        "SELECT count(*) FROM customer_profiles WHERE organization_id = %s", (org_id,)
    ).fetchone()
    assert row_crm is not None and row_crm[0] == 1

    row_inv = db_admin.execute(
        "SELECT count(*) FROM invitations WHERE organization_id = %s", (org_id,)
    ).fetchone()
    assert row_inv is not None and row_inv[0] == 1

    # Perform DELETE
    del_resp = call(api, "DELETE", f"{ORGS}/{org_id}", adm.token)
    assert del_resp.status_code == 200
    assert data_of(del_resp)["deleted"] is True

    # Soft deleted: rows are kept, the organization is marked deleted and inactive
    row_org = db_admin.execute(
        "SELECT status, deleted_at IS NOT NULL FROM organizations WHERE id = %s", (org_id,)
    ).fetchone()
    assert row_org is not None and row_org[0] == "INACTIVE" and row_org[1] is True

    row_crm_after = db_admin.execute(
        "SELECT count(*) FROM customer_profiles WHERE organization_id = %s", (org_id,)
    ).fetchone()
    assert row_crm_after is not None and row_crm_after[0] == 1

    # Pending invitations are revoked so they can no longer be accepted
    row_inv_after = db_admin.execute(
        "SELECT status FROM invitations WHERE organization_id = %s", (org_id,)
    ).fetchone()
    assert row_inv_after is not None and row_inv_after[0] == "REVOKED"

    # It no longer resolves and cannot be deleted twice
    assert call(api, "GET", f"{ORGS}/{org_id}", adm.token).status_code == 404
    assert call(api, "DELETE", f"{ORGS}/{org_id}", adm.token).status_code == 404


def test_zoneinfo_database_is_populated_in_runtime_environment() -> None:
    """Guarantees tzdata / system zoneinfo is populated so timezones validate correctly."""
    import zoneinfo

    zones = zoneinfo.available_timezones()
    assert len(zones) > 400, f"zoneinfo is incomplete: found {len(zones)} zones"
    assert "UTC" in zones
    assert "America/New_York" in zones
    assert "Europe/London" in zones


def test_create_organization_type_enum_validation(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    adm = owner(api, db_admin, password_hash)

    # 1. Unknown type is rejected with 422
    p_bad = sample_org_payload(f"BAD_{uuid.uuid4().hex[:6]}", "adm@bad.test")
    p_bad["type"] = "INVALID_TYPE_VALUE"
    r_bad = call(api, "POST", ORGS, adm.token, json=p_bad, key=new_key())
    assert r_bad.status_code == 422

    # 2. Approved organization types are accepted
    for org_type in (
        "EDUCATION_GROUP",
        "UNIVERSITY",
        "SINGLE_INSTITUTION",
        "CORPORATE",
        "TRAINING_PROVIDER",
    ):
        code = f"T_{org_type[:3]}_{uuid.uuid4().hex[:4]}".upper()
        p = sample_org_payload(code, f"adm_{code.lower()}@example.test")
        p["type"] = org_type
        r = call(api, "POST", ORGS, adm.token, json=p, key=new_key())
        assert r.status_code == 201
        assert data_of(r)["type"] == org_type


def test_timezone_and_date_format_validation(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    adm = owner(api, db_admin, password_hash)

    # Invalid timezone -> 422 INVALID_TIMEZONE
    p1 = sample_org_payload(f"TZ_{uuid.uuid4().hex[:6]}", "adm@tz.test")
    p1["timezone"] = "Mars/Olympus_Mons"
    r1 = call(api, "POST", ORGS, adm.token, json=p1, key=new_key())
    assert r1.status_code == 422
    assert r1.json()["error"]["code"] == "INVALID_TIMEZONE"

    # Invalid date format -> 422
    p2 = sample_org_payload(f"DF_{uuid.uuid4().hex[:6]}", "adm@df.test")
    p2["date_format"] = "INVALID_FORMAT"
    r2 = call(api, "POST", ORGS, adm.token, json=p2, key=new_key())
    assert r2.status_code == 422

    # Valid timezone and date format -> 201
    p3 = sample_org_payload(f"OK_{uuid.uuid4().hex[:6]}".upper(), "adm@ok.test")
    p3["timezone"] = "America/New_York"
    p3["date_format"] = "DD/MM/YYYY"
    r3 = call(api, "POST", ORGS, adm.token, json=p3, key=new_key())
    assert r3.status_code == 201


def test_billing_same_as_registered_copies_and_conflicts(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    adm = owner(api, db_admin, password_hash)

    # 1. Supplying billing_same_as_registered: true alongside custom billing address -> 422
    p_conflict = sample_org_payload(f"CONF_{uuid.uuid4().hex[:6]}".upper(), "adm@conf.test")
    p_conflict["billing_same_as_registered"] = True
    p_conflict["billing_address_line1"] = "Conflicting Custom Address"
    r_conflict = call(api, "POST", ORGS, adm.token, json=p_conflict, key=new_key())
    assert r_conflict.status_code == 422
    assert r_conflict.json()["error"]["code"] == "INVALID_BILLING_ADDRESS"

    # 2. Supplying billing_same_as_registered: true copies registered address to billing
    code = f"SAME_{uuid.uuid4().hex[:6]}".upper()
    p_same = sample_org_payload(code, f"adm_{code.lower()}@same.test")
    p_same["billing_same_as_registered"] = True
    p_same["registered_address_line1"] = "500 Howard St"
    p_same["registered_city"] = "San Francisco"
    p_same["registered_state"] = "CA"
    p_same["registered_postal_code"] = "94105"
    p_same["country"] = "United States"

    r_same = call(api, "POST", ORGS, adm.token, json=p_same, key=new_key())
    assert r_same.status_code == 201
    org_id = data_of(r_same)["id"]

    row = db_admin.execute(
        "SELECT billing_same_as_registered, billing_address_line1, billing_city, country"
        " FROM organizations WHERE id = %s",
        (org_id,),
    ).fetchone()
    assert row is not None
    assert row[0] is True
    assert row[1] == "500 Howard St"
    assert row[2] == "San Francisco"
    assert row[3] == "United States"


def test_patch_billing_same_as_registered_rules(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    adm = owner(api, db_admin, password_hash)
    code = f"PB_{uuid.uuid4().hex[:6]}".upper()
    p = sample_org_payload(code, f"adm_{code.lower()}@pb.test")
    p["billing_same_as_registered"] = True
    p["registered_address_line1"] = "100 Pine St"
    resp = call(api, "POST", ORGS, adm.token, json=p, key=new_key())
    org_id = data_of(resp)["id"]

    # 1. PATCH with billing_same_as_registered: true AND custom billing address -> 422
    r_bad = call(
        api,
        "PATCH",
        f"{ORGS}/{org_id}/profile",
        adm.token,
        json={
            "version": 1,
            "billing_same_as_registered": True,
            "billing_address_line1": "Conflict",
        },
    )
    assert r_bad.status_code == 422
    assert r_bad.json()["error"]["code"] == "INVALID_BILLING_ADDRESS"

    # 2. Org has billing_same_as_registered: true; PATCH changes registered address without sending
    # flag -> 422 INVALID_BILLING_ADDRESS asking for explicit decision
    r_no_flag = call(
        api,
        "PATCH",
        f"{ORGS}/{org_id}/profile",
        adm.token,
        json={"version": 1, "registered_address_line1": "200 Pine St"},
    )
    assert r_no_flag.status_code == 422
    assert r_no_flag.json()["error"]["code"] == "INVALID_BILLING_ADDRESS"

    # 3. PATCH changes registered address AND passes billing_same_as_registered: true -> re-syncs
    req_id = f"req-resync-{uuid.uuid4().hex[:8]}"
    r_resync = call(
        api,
        "PATCH",
        f"{ORGS}/{org_id}/profile",
        adm.token,
        json={
            "version": 1,
            "registered_address_line1": "300 Pine St",
            "billing_same_as_registered": True,
        },
        request_id=req_id,
    )
    assert r_resync.status_code == 200

    row = db_admin.execute(
        "SELECT billing_address_line1, registered_address_line1 FROM organizations WHERE id = %s",
        (org_id,),
    ).fetchone()
    assert row is not None
    assert row[0] == "300 Pine St"
    assert row[1] == "300 Pine St"

    # Audit event records method: billing_synced marker
    ev = audit_rows(db_admin, req_id)[-1]
    assert ev["action"] == "organization.update"
    assert ev["after_values"].get("method") == "billing_synced"


def test_create_organization_crm_fields_requires_customer_create(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    make_role: RoleFactory,
) -> None:
    # Admin with organization.create but WITHOUT customer.create
    adm = with_permissions(api, db_admin, password_hash, make_role, "organization.create")
    req_id = f"req-crm-{uuid.uuid4().hex[:8]}"
    idem_key = new_key()
    code = f"NOCRM_{uuid.uuid4().hex[:6]}".upper()
    p = sample_org_payload(code, f"adm_{code.lower()}@nocrm.test")
    p["lead_source"] = "Outbound Enterprise"

    # Attempt create with CRM field -> 403 uniform denial
    resp = call(api, "POST", ORGS, adm.token, json=p, key=idem_key, request_id=req_id)
    assert resp.status_code == 403
    body = resp.json()
    assert body["message"] == "You do not have permission to do this"
    assert body["error"]["code"] == "PERMISSION_DENIED"
    # Never leaks permission code to caller
    assert "customer.create" not in resp.text
    assert "customer" not in resp.text.lower()

    # Access denied audit event written through record_access_denied
    denial_ev = db_admin.execute(
        "SELECT action, resource_type, after_values FROM audit_events"
        " WHERE action = 'auth.access_denied' AND request_id = %s",
        (req_id,),
    ).fetchone()
    assert denial_ev is not None
    assert denial_ev[0] == "auth.access_denied"
    assert denial_ev[1] == "customer"
    assert denial_ev[2].get("reason") == "no_permission"

    # Assert NO organization row, NO customer profile, NO invitation
    org_row = db_admin.execute(
        "SELECT count(*) FROM organizations WHERE code = %s", (code,)
    ).fetchone()
    assert org_row is not None and org_row[0] == 0

    crm_row = db_admin.execute(
        "SELECT count(*) FROM customer_profiles WHERE lead_source = %s", (p["lead_source"],)
    ).fetchone()
    assert crm_row is not None and crm_row[0] == 0

    inv_row = db_admin.execute(
        "SELECT count(*) FROM invitations WHERE email = %s", (p["admin_email"],)
    ).fetchone()
    assert inv_row is not None and inv_row[0] == 0

    # Redis assertion: assert exact idempotency slot was never created in Redis
    from app.core.redis_client import get_redis

    r_client = get_redis()
    slot_key = f"idem:platform:actor:{adm.user_id}:{idem_key}"
    assert r_client.exists(slot_key) == 0

    # Same key with permitted admin works cleanly
    adm_permitted = owner(api, db_admin, password_hash)
    resp_retry = call(api, "POST", ORGS, adm_permitted.token, json=p, key=idem_key)
    assert resp_retry.status_code == 201


def test_customer_manage_does_not_satisfy_customer_create(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    make_role: RoleFactory,
) -> None:
    # customer.manage implies no other verb: does not satisfy customer.create
    adm = with_permissions(
        api, db_admin, password_hash, make_role, "organization.create", "customer.manage"
    )
    code = f"NOMAN_{uuid.uuid4().hex[:6]}".upper()
    p = sample_org_payload(code, f"adm_{code.lower()}@noman.test")
    p["lead_source"] = "Conference Lead"

    resp = call(api, "POST", ORGS, adm.token, json=p, key=new_key())
    assert resp.status_code == 403
    assert resp.json()["error"]["code"] == "PERMISSION_DENIED"


def test_update_organization_admin_email_immediate_revoke(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
) -> None:
    adm = owner(api, db_admin, password_hash)
    code = f"REV_{uuid.uuid4().hex[:6]}".upper()
    admin_email = f"adm_{code.lower()}@revtest.com"
    payload = sample_org_payload(code, admin_email)

    create_resp = call(api, "POST", ORGS, adm.token, json=payload, key=new_key())
    assert create_resp.status_code == 201
    org = data_of(create_resp)
    org_id = org["id"]

    # Fake that the initial invitation was accepted by user_id
    user_id = str(uuid.uuid4())
    db_admin.execute(
        "INSERT INTO users (id, email, full_name, status, account_type)"
        " VALUES (%s, %s, %s, 'ACTIVE', 'TENANT')",
        (user_id, admin_email, "Old Admin"),
    )
    db_admin.execute(
        "INSERT INTO organization_memberships (organization_id, user_id) VALUES (%s, %s)",
        (org_id, user_id),
    )
    db_admin.execute(
        "UPDATE invitations SET status = 'ACCEPTED', accepted_by = %s, accepted_at = now()"
        " WHERE organization_id = %s",
        (user_id, org_id),
    )
    # Give role assignment
    admin_role_row = db_admin.execute(
        "SELECT id FROM roles WHERE organization_id = %s AND scope = 'organization' LIMIT 1",
        (org_id,),
    ).fetchone()
    assert admin_role_row is not None
    admin_role_id = admin_role_row[0]
    db_admin.execute(
        "INSERT INTO role_assignments"
        " (user_id, user_account_type, role_id, scope, organization_id)"
        " VALUES (%s, 'TENANT', %s, 'organization', %s)",
        (user_id, admin_role_id, org_id),
    )

    # Verify old admin is active member
    row_active_mem = db_admin.execute(
        "SELECT count(*) FROM organization_memberships"
        " WHERE organization_id = %s AND user_id = %s AND deleted_at IS NULL",
        (org_id, user_id),
    ).fetchone()
    assert row_active_mem is not None and row_active_mem[0] == 1

    row_active_roles = db_admin.execute(
        "SELECT count(*) FROM role_assignments"
        " WHERE organization_id = %s AND user_id = %s AND deleted_at IS NULL",
        (org_id, user_id),
    ).fetchone()
    assert row_active_roles is not None and row_active_roles[0] == 1

    # Update admin email with revoke_previous_admin = True
    new_admin_email = f"new_adm_{code.lower()}@revtest.com"
    update_payload = {
        "version": org["version"],
        "admin_email": new_admin_email,
        "resend_admin_invitation": True,
        "revoke_previous_admin": True,
    }
    update_resp = call(api, "PATCH", f"{ORGS}/{org_id}/profile", adm.token, json=update_payload)
    assert update_resp.status_code == 200

    # Verify old admin was deprovisioned (deleted_at is set)
    row_deprov_mem = db_admin.execute(
        "SELECT count(*) FROM organization_memberships"
        " WHERE organization_id = %s AND user_id = %s AND deleted_at IS NULL",
        (org_id, user_id),
    ).fetchone()
    assert row_deprov_mem is not None and row_deprov_mem[0] == 0

    row_deprov_roles = db_admin.execute(
        "SELECT count(*) FROM role_assignments"
        " WHERE organization_id = %s AND user_id = %s AND deleted_at IS NULL",
        (org_id, user_id),
    ).fetchone()
    assert row_deprov_roles is not None and row_deprov_roles[0] == 0
