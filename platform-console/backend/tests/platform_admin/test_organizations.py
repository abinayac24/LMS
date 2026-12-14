"""Super Admin organization APIs: the rules the console itself applies.

Organizations are LMS tenants: creating, reading, suspending and deleting one is a call to the LMS
(`lms_client`), and the commercial and CRM data lives in the console's `platform` schema. The
console's test database has no LMS and no `platform` schema, so these tests cover what the console
decides BEFORE any of that is touched: permission gates, input validation, idempotency-key rules and
the audit of refusals. What happens after (create, suspend, delete, profile edits against a real
LMS) is covered by `scripts/smoke_five_modules.py` against a scratch stack.
"""

import uuid
import zoneinfo
from typing import Any

import psycopg
from fastapi.testclient import TestClient

from app.core.redis_client import get_redis
from tests.platform_admin.conftest import RoleFactory
from tests.platform_admin.helpers import call, new_key, owner, with_permissions

ORGS = "/api/v1/platform/organizations"
SOME_ORG = uuid.uuid4()


def sample_org_payload(code: str, admin_email: str) -> dict[str, Any]:
    return {
        "name": f"Test Org {code}",
        "code": code,
        "type": "CORPORATE",
        "max_campuses": 5,
        "billing_currency": "USD",
        "timezone": "UTC",
        "locale": "en",
        "date_format": "YYYY-MM-DD",
        "legal_name": f"Legal Corp {code}",
        "country": "United States",
        "registered_address_line1": "100 Market St",
        "registered_city": "San Francisco",
        "primary_contact_name": "Alice Primary",
        "primary_contact_email": "alice@example.com",
        "billing_same_as_registered": True,
        "admin_email": admin_email.lower(),
        "admin_full_name": "Admin User",
    }


def refused(
    api: TestClient, token: str, payload: dict[str, Any], status: int, code: str | None = None
) -> dict[str, Any]:
    response = call(api, "POST", ORGS, token, json=payload, key=new_key())
    assert response.status_code == status, response.text
    body: dict[str, Any] = response.json()
    if code is not None:
        assert body["error"]["code"] == code
    return body


def test_creating_requires_an_idempotency_key(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    adm = owner(api, db_admin, password_hash)
    resp = call(api, "POST", ORGS, adm.token, json=sample_org_payload("NOKEY", "k@example.test"))
    assert resp.status_code == 400
    assert resp.json()["error"]["code"] == "IDEMPOTENCY_KEY_REQUIRED"


def test_unknown_fields_are_rejected_on_create_and_update(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    adm = owner(api, db_admin, password_hash)
    payload = sample_org_payload("EXTRA1", "x@example.test") | {"unknown_field": "bad"}
    refused(api, adm.token, payload, 422)
    patch = call(
        api,
        "PATCH",
        f"{ORGS}/{SOME_ORG}/profile",
        adm.token,
        json={"version": 1, "code": "NEWCODE", "unknown_field": "bad"},
    )
    assert patch.status_code == 422
    assert "extra_forbidden" in patch.text


def test_the_old_workspace_limit_field_is_gone(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    adm = owner(api, db_admin, password_hash)
    payload = sample_org_payload("OLDFLD", "o@example.test") | {"max_workspaces": 5}
    refused(api, adm.token, payload, 422)


def test_the_campus_limit_must_be_between_1_and_1000(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    adm = owner(api, db_admin, password_hash)
    for bad in (0, 1001, -3):
        refused(
            api,
            adm.token,
            sample_org_payload("LIM1", "l@example.test") | {"max_campuses": bad},
            422,
        )


def test_type_timezone_date_format_and_code_are_validated(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    adm = owner(api, db_admin, password_hash)
    base = sample_org_payload("VAL1", "v@example.test")
    refused(api, adm.token, base | {"type": "INVALID_TYPE_VALUE"}, 422)
    refused(api, adm.token, base | {"timezone": "Mars/Olympus_Mons"}, 422, "INVALID_TIMEZONE")
    refused(api, adm.token, base | {"date_format": "INVALID_FORMAT"}, 422)
    refused(api, adm.token, base | {"code": "bad code!"}, 422, "INVALID_ORGANIZATION_CODE")
    refused(api, adm.token, base | {"billing_currency": "usd"}, 422, "INVALID_CURRENCY")


def test_billing_same_as_registered_refuses_a_custom_billing_address(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    adm = owner(api, db_admin, password_hash)
    payload = sample_org_payload("BILL1", "b@example.test") | {
        "billing_same_as_registered": True,
        "billing_address_line1": "Conflicting Custom Address",
    }
    refused(api, adm.token, payload, 422, "INVALID_BILLING_ADDRESS")


def test_suspension_reason_length_is_validated(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    adm = owner(api, db_admin, password_hash)
    for reason in ("bad", "x" * 501):
        resp = call(api, "POST", f"{ORGS}/{SOME_ORG}/suspend", adm.token, json={"reason": reason})
        assert resp.status_code == 422


def test_sort_and_status_filters_are_allow_listed(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    adm = owner(api, db_admin, password_hash)
    bad_sort = call(api, "GET", ORGS, adm.token, params={"sort_by": "unlisted_column"})
    assert bad_sort.status_code == 422
    assert bad_sort.json()["error"]["code"] == "INVALID_SORT_FIELD"
    bad_status = call(api, "GET", ORGS, adm.token, params={"status": "NOPE"})
    assert bad_status.status_code == 422
    assert bad_status.json()["error"]["code"] == "INVALID_STATUS_FILTER"


def test_platform_permissions_gate(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    make_role: RoleFactory,
) -> None:
    adm = with_permissions(api, db_admin, password_hash, make_role, "customer.view_all")
    refused(
        api,
        adm.token,
        sample_org_payload("NOPERM", "noperm@example.test"),
        403,
        "PERMISSION_DENIED",
    )


def test_crm_fields_need_customer_create_and_the_refusal_is_audited_and_leaves_no_slot(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    make_role: RoleFactory,
) -> None:
    adm = with_permissions(api, db_admin, password_hash, make_role, "organization.create")
    req_id = f"req-crm-{uuid.uuid4().hex[:8]}"
    idem_key = new_key()
    code = f"NOCRM_{uuid.uuid4().hex[:6]}".upper()
    payload = sample_org_payload(code, f"adm_{code.lower()}@nocrm.test") | {
        "lead_source": "Outbound Enterprise"
    }

    resp = call(api, "POST", ORGS, adm.token, json=payload, key=idem_key, request_id=req_id)
    assert resp.status_code == 403
    body = resp.json()
    assert body["message"] == "You do not have permission to do this"
    assert body["error"]["code"] == "PERMISSION_DENIED"
    assert "customer" not in resp.text.lower()  # the missing permission is never named

    denial = db_admin.execute(
        "SELECT resource_type, after_values FROM audit_events"
        " WHERE action = 'auth.access_denied' AND request_id = %s",
        (req_id,),
    ).fetchone()
    assert denial is not None
    assert denial[0] == "customer"
    assert denial[1].get("reason") == "no_permission"

    # The refusal happens before the idempotency slot is claimed, so the key stays reusable.
    assert get_redis().exists(f"idem:platform:actor:{adm.user_id}:{idem_key}") == 0


def test_customer_manage_does_not_satisfy_customer_create(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    make_role: RoleFactory,
) -> None:
    adm = with_permissions(
        api, db_admin, password_hash, make_role, "organization.create", "customer.manage"
    )
    payload = sample_org_payload("NOMAN1", "noman@example.test") | {
        "lead_source": "Conference Lead"
    }
    refused(api, adm.token, payload, 403, "PERMISSION_DENIED")


def test_zoneinfo_database_is_populated_in_runtime_environment() -> None:
    """Guarantees tzdata / system zoneinfo is populated so timezones validate correctly."""
    zones = zoneinfo.available_timezones()
    assert len(zones) > 400, f"zoneinfo is incomplete: found {len(zones)} zones"
    assert {"UTC", "America/New_York", "Europe/London"} <= zones
