"""Sprint 1: institution profile, campuses and departments against the specification."""

import uuid
from collections.abc import Callable
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.integration.conftest import TenantData, access_token
from tests.integration.test_institution_people import (
    Client,
    admin_of,
    build_hierarchy,
    make_staff,
)

pytestmark = pytest.mark.integration


# ------------------------------------------------------------------ profile
async def test_profile_is_a_separate_institution_entity(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    profile = await admin.ok("GET", "/institution/profile")
    assert profile["slug"] == t.slug and profile["institutionCode"] == t.slug.upper()
    assert profile["version"] == 1 and profile["status"] == "active"

    saved = await admin.ok(
        "PATCH",
        "/institution/profile",
        {
            "name": "Springfield University",
            "legalName": "Springfield Education Trust",
            "institutionType": "university",
            "timezone": "Asia/Kolkata",
            "locale": "en-IN",
            "website": "https://www.springfield.edu",
            "email": "Admissions@Springfield.edu",
            "phone": "+91 44 1234 5678",
            "addressLine1": "1 College Road",
            "stateRegion": "Tamil Nadu",
            "postalCode": "600001",
            "countryCode": "in",
            "accreditations": [
                {"body": "NAAC", "identifier": "A++", "validUntil": "2030-03-31"},
                {"body": "NBA"},
            ],
        },
    )
    assert saved["version"] == 2 and saved["countryCode"] == "IN"
    assert saved["email"] == "admissions@springfield.edu"
    assert [a["body"] for a in saved["accreditations"]] == ["NAAC", "NBA"]
    assert saved["accreditations"][0]["validUntil"] == "2030-03-31"

    # the platform-facing tenant row follows the institution's name/timezone
    info = (await api.get("/api/v1/auth/tenant-info", headers=t.headers)).json()["data"]
    assert info["name"] == "Springfield University"

    # legal identity changes are flagged in the audit trail with before/after values
    events = (await admin.get("/institution/audit", entityType="institution")).json()["data"]
    update = next(e for e in events if e["action"] == "institution.profile.updated")
    assert update["metadata"]["legalIdentityChanged"] is True
    assert update["metadata"]["changes"]["legal_name"][1] == "Springfield Education Trust"

    # a row removed from the table is recreated on demand (idempotent provisioning)
    async with owner_sessions() as session:
        await session.execute(
            text("SELECT set_config('app.tenant_id', :t, true)"), {"t": str(t.id)}
        )
        await session.execute(text("DELETE FROM institutions"))
        await session.commit()
    again = await admin.ok("GET", "/institution/profile")
    assert again["institutionCode"] == t.slug.upper() and again["version"] == 1


async def test_profile_validation_concurrency_and_tenant_boundaries(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    other: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    for body, field in (
        ({"website": "http://insecure.example.com"}, "website"),
        ({"timezone": "Mars/Olympus"}, "timezone"),
        ({"timezone": "../etc/passwd"}, "timezone"),
        ({"phone": "abc"}, "phone"),
        ({"email": "not-an-email"}, "email"),
        ({"countryCode": "IND"}, "countryCode"),
        ({"name": None}, "name"),
    ):
        r = await admin.call("PATCH", "/institution/profile", body)
        assert r.status_code == 400, (body, r.text)
        assert any(field in str(d) for d in r.json()["error"]["details"]), (field, r.text)

    # platform-owned identifiers and tenant ids cannot be written
    for forbidden in ({"slug": "hijack"}, {"tenantId": str(other.id)}, {"status": "inactive"}):
        assert (await admin.call("PATCH", "/institution/profile", forbidden)).status_code == 400

    # optimistic concurrency: a stale version is rejected, nothing changes
    first = await admin.ok("PATCH", "/institution/profile", {"city": "Chennai", "version": 1})
    stale = await admin.call("PATCH", "/institution/profile", {"city": "Madurai", "version": 1})
    assert stale.status_code == 409 and stale.json()["error"]["code"] == "STALE_VERSION"
    assert (await admin.ok("GET", "/institution/profile"))["city"] == first["city"] == "Chennai"

    # the other institution is untouched
    other_admin = await admin_of(api, other)
    assert (await other_admin.ok("GET", "/institution/profile"))["city"] is None

    # permissions: students cannot read or write; faculty can read nothing here either
    for role in ("student", "faculty"):
        c = Client(api, t, await access_token(api, t, role))
        assert (await c.call("PATCH", "/institution/profile", {"city": "X"})).status_code == 403


# ------------------------------------------------------------------- campus
async def test_campus_primary_rules_and_validation(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    first = await admin.ok(
        "POST",
        "/campuses",
        {
            "code": "chn",
            "name": "Chennai",
            "campusType": "main",
            "timezone": "Asia/Kolkata",
            "countryCode": "in",
            "contactEmail": "Chennai@College.edu",
            "contactPhone": "+91 44 1234 5678",
        },
        status=201,
    )
    assert first["isPrimary"] is True and first["timezone"] == "Asia/Kolkata"
    assert first["countryCode"] == "IN" and first["contactEmail"] == "chennai@college.edu"
    second = await admin.ok("POST", "/campuses", {"code": "pun", "name": "Pune"}, status=201)
    assert second["isPrimary"] is False and second["timezone"] == "UTC"  # institution default

    for body in (
        {"code": "x1", "name": "X", "timezone": "Nowhere/Land"},
        {"code": "x2", "name": "X", "campusType": "castle"},
        {"code": "x3", "name": "X", "contactPhone": "12"},
        {"code": "x4", "name": "X", "institutionId": str(uuid.uuid4())},  # server-owned
        {"code": "x5", "name": "X", "isPrimary": True},
    ):
        assert (await admin.call("POST", "/campuses", body)).status_code == 400, body

    # switching primary keeps exactly one
    switched = await admin.ok("POST", f"/campuses/{second['id']}/set-primary")
    assert switched["isPrimary"] is True
    listed = (await admin.get("/campuses")).json()["data"]
    assert [c["code"] for c in listed if c["isPrimary"]] == ["PUN"]
    assert [c["code"] for c in (await admin.get("/campuses", isPrimary="true")).json()["data"]] == [
        "PUN"
    ]

    # the primary campus cannot be deactivated while others are active
    blocked = await admin.call("POST", f"/campuses/{second['id']}/deactivate")
    assert blocked.status_code == 409 and "primary" in blocked.json()["error"]["message"]
    off = await admin.ok("POST", f"/campuses/{first['id']}/deactivate")
    assert off["status"] == "inactive" and off["isPrimary"] is False
    # an inactive campus cannot be made primary
    assert (await admin.call("POST", f"/campuses/{first['id']}/set-primary")).status_code == 409

    # optimistic concurrency + city filter + audit of the primary change
    v = (await admin.ok("GET", f"/campuses/{second['id']}"))["version"]
    await admin.ok("PATCH", f"/campuses/{second['id']}", {"city": "Pune", "version": v})
    stale = await admin.call("PATCH", f"/campuses/{second['id']}", {"city": "X", "version": v})
    assert stale.status_code == 409
    assert (
        await admin.call("PATCH", f"/campuses/{second['id']}", {"timezone": None})
    ).status_code == 400
    assert [c["code"] for c in (await admin.get("/campuses", city="Pune")).json()["data"]] == [
        "PUN"
    ]
    actions = {
        e["action"]
        for e in (await admin.get("/institution/audit", entityType="campus")).json()["data"]
    }
    assert {"institution.campus.created", "institution.campus.primary_changed"} <= actions
    # the campus that lost the primary flag has its own history entry for that change
    released = (
        await admin.get("/institution/audit", entityType="campus", entityId=first["id"])
    ).json()["data"]
    assert "institution.campus.primary_released" in {e["action"] for e in released}


async def test_campus_dependents_and_scoped_roles(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    h = await build_hierarchy(admin)
    extra = await admin.ok("POST", "/campuses", {"code": "SPARE", "name": "Spare"}, status=201)

    deps = await admin.ok("GET", f"/campuses/{h['campus']}/dependents")
    counts = {i["label"]: i["count"] for i in deps["items"]}
    assert counts["active departments"] == 1 and counts["active programs"] == 1
    assert counts["active batches"] == 1 and deps["total"] >= 3

    # deactivate is refused and names what depends on the campus; primary rule comes first
    await admin.ok("POST", f"/campuses/{extra['id']}/set-primary")
    refused = await admin.call("POST", f"/campuses/{h['campus']}/deactivate")
    assert refused.status_code == 409 and refused.json()["error"]["code"] == "HAS_ACTIVE_DEPENDENTS"
    assert "1 active departments" in refused.json()["error"]["message"]
    campus = (await admin.get("/campuses", q="Campus 1")).json()["data"][0]
    assert campus["departmentCount"] == 1

    # a campus admin sees/edits only the assigned campus and cannot choose the primary one
    campus_admin = await make_staff(admin, "campus_admin", "campus", h["campus"])
    assert (await campus_admin.call("GET", f"/campuses/{extra['id']}")).status_code == 404
    assert (
        await campus_admin.call("GET", f"/campuses/{extra['id']}/dependents")
    ).status_code == 404
    edited = await campus_admin.ok("PATCH", f"/campuses/{h['campus']}", {"city": "Mumbai"})
    assert edited["city"] == "Mumbai"
    assert (
        await campus_admin.call("POST", f"/campuses/{h['campus']}/set-primary")
    ).status_code == 403
    assert (
        await campus_admin.call("PATCH", f"/campuses/{extra['id']}", {"city": "X"})
    ).status_code == 404
    assert (
        await campus_admin.call("POST", "/campuses", {"code": "N", "name": "New"})
    ).status_code == 403

    # an auditor can read but not change
    auditor = await make_staff(admin, "auditor")
    assert (await auditor.get("/campuses")).status_code == 200
    assert (await auditor.call("POST", f"/campuses/{extra['id']}/set-primary")).status_code == 403
    assert (
        await auditor.call("PATCH", f"/campuses/{extra['id']}", {"city": "X"})
    ).status_code == 403


# --------------------------------------------------------------- department
async def test_department_hierarchy_rules(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    other: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    other_admin = await admin_of(api, other)
    h = await build_hierarchy(admin)
    campus2 = await admin.ok("POST", "/campuses", {"code": "C2", "name": "Campus 2"}, status=201)
    foreign = await build_hierarchy(other_admin)

    root = h["dept"]
    child = await admin.ok(
        "POST",
        "/departments",
        {
            "campusId": h["campus"],
            "parentDepartmentId": root,
            "code": "d-child",
            "name": "Child Dept",
            "description": "Sub department",
            "contactEmail": "child@college.edu",
            "contactPhone": "+91 98765 43210",
        },
        status=201,
    )
    assert child["parentDepartmentId"] == root and child["parentDepartmentName"] == "Dept 1"
    assert child["version"] == 1 and child["code"] == "D-CHILD"
    grandchild = await admin.ok(
        "POST",
        "/departments",
        {"campusId": h["campus"], "parentDepartmentId": child["id"], "code": "GC", "name": "Grand"},
        status=201,
    )

    def patch(item: str, body: dict[str, Any]) -> Any:
        return admin.call("PATCH", f"/departments/{item}", body)

    assert (await patch(root, {"parentDepartmentId": root})).status_code == 400  # self-parent
    cycle = await patch(root, {"parentDepartmentId": grandchild["id"]})
    assert cycle.status_code == 400 and "loop" in cycle.json()["error"]["message"]
    other_campus = await admin.ok(
        "POST",
        "/departments",
        {"campusId": campus2["id"], "code": "ELSE", "name": "Elsewhere"},
        status=201,
    )
    assert (await patch(child["id"], {"parentDepartmentId": other_campus["id"]})).status_code == 400
    # a parent from another institution does not exist for us (RLS) - never linkable
    cross = await patch(child["id"], {"parentDepartmentId": foreign["dept"]})
    assert cross.status_code == 400
    assert (
        await admin.call(
            "POST",
            "/departments",
            {
                "campusId": h["campus"],
                "parentDepartmentId": foreign["dept"],
                "code": "ZZ",
                "name": "Zz",
            },
        )
    ).status_code == 400

    moved = await patch(grandchild["id"], {"parentDepartmentId": None})  # flat again is allowed
    assert moved.status_code == 200 and moved.json()["data"]["parentDepartmentId"] is None

    # counts, dependents and the deactivate guard
    dept = (await admin.get("/departments", campusId=h["campus"], q="Dept 1")).json()["data"][0]
    assert dept["programCount"] == 1
    deps = await admin.ok("GET", f"/departments/{root}/dependents")
    counts = {i["label"]: i["count"] for i in deps["items"]}
    assert counts["active programs"] == 1 and counts["active sub-departments"] == 1
    refused = await admin.call("POST", f"/departments/{root}/deactivate")
    assert refused.status_code == 409 and "sub-departments" in refused.json()["error"]["message"]
    leaf = await admin.ok("POST", f"/departments/{grandchild['id']}/deactivate")
    assert leaf["status"] == "inactive"
    assert (
        await admin.call(
            "POST",
            "/departments",
            {
                "campusId": h["campus"],
                "parentDepartmentId": grandchild["id"],
                "code": "Q",
                "name": "Qq",
            },
        )
    ).status_code == 409  # inactive parent

    # a department head works inside the assigned department only
    head = await make_staff(admin, "department_head", "department", root)
    edited = await head.ok("PATCH", f"/departments/{root}", {"description": "Core engineering"})
    assert edited["description"] == "Core engineering" and edited["version"] == 2
    assert (
        await head.call("PATCH", f"/departments/{other_campus['id']}", {"description": "x"})
    ).status_code == 404
    assert (await head.call("POST", "/campuses", {"code": "H", "name": "Hh"})).status_code == 403


# -------------------------------------------------------------------- audit
async def test_audit_history_api_is_permissioned_and_tenant_scoped(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    other: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    other_admin = await admin_of(api, other)
    campus = await admin.ok("POST", "/campuses", {"code": "A1", "name": "Audited"}, status=201)
    await admin.ok("PATCH", f"/campuses/{campus['id']}", {"city": "Delhi"})
    await other_admin.ok("POST", "/campuses", {"code": "B1", "name": "Theirs"}, status=201)

    history = await admin.get("/institution/audit", entityType="campus", entityId=campus["id"])
    body = history.json()
    assert body["meta"]["total"] == 2
    newest = body["data"][0]
    assert newest["action"] == "institution.campus.updated"  # newest first
    assert newest["metadata"]["changes"]["city"] == [None, "Delhi"]
    assert newest["actorName"].startswith("Admin") and newest["entityId"] == campus["id"]
    assert "ip" not in newest and "userAgent" not in newest

    by_prefix = (await admin.get("/institution/audit", action="institution.campus.cre")).json()
    assert [e["action"] for e in by_prefix["data"]] == ["institution.campus.created"]
    assert (await admin.get("/institution/audit", **{"from": "2999-01-01"})).json()["meta"][
        "total"
    ] == 0
    assert (await admin.get("/institution/audit", entityId="nope")).status_code == 400
    assert (await admin.get("/institution/audit", sort="metadata")).status_code == 400

    # never leaks the other institution's events
    theirs = (await other_admin.get("/institution/audit", entityType="campus")).json()["data"]
    assert all(e["entityId"] != campus["id"] for e in theirs)
    assert (await other_admin.get("/institution/audit", entityId=campus["id"])).json()["meta"][
        "total"
    ] == 0

    # auditors may read; faculty and students may not
    auditor = await make_staff(admin, "auditor")
    assert (await auditor.get("/institution/audit")).status_code == 200
    for role in ("faculty", "student"):
        c = Client(api, t, await access_token(api, t, role))
        assert (await c.get("/institution/audit")).status_code == 403


async def test_emptied_optional_fields_clear_and_required_fields_cannot_be_blanked(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    """Forms send "" for an emptied input: optional values are cleared, required ones refused."""
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    campus = await admin.ok(
        "POST",
        "/campuses",
        {
            "code": "BL",
            "name": "Blank",
            "contactEmail": "x@y.edu",
            "contactPhone": "+91 44 1234 5678",
        },
        status=201,
    )
    cleared = await admin.ok(
        "PATCH", f"/campuses/{campus['id']}", {"contactEmail": "", "contactPhone": "", "city": ""}
    )
    assert cleared["contactEmail"] is None and cleared["contactPhone"] is None
    for field in ("name", "timezone", "campusType"):
        r = await admin.call("PATCH", f"/campuses/{campus['id']}", {field: ""})
        assert r.status_code == 400, field
    dept = await admin.ok(
        "POST",
        "/departments",
        {"campusId": campus["id"], "code": "BD", "name": "Blank Dept", "contactEmail": ""},
        status=201,
    )
    assert dept["contactEmail"] is None
