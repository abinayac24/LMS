"""Phase 3: institution administration + people management, end to end through the API."""

import uuid
from collections.abc import Callable
from typing import Any

import pytest
from app.db.tenant_context import bind_tenant
from httpx import AsyncClient, Response
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.integration.conftest import TenantData, access_token
from tests.integration.invitation_helpers import drain_invitations, temporary_password

pytestmark = pytest.mark.integration

PASSWORD = "Str0ng!Passw0rd"


class Client:
    """Tiny helper bound to one tenant + one bearer token."""

    def __init__(self, api: AsyncClient, tenant: TenantData, token: str) -> None:
        self.api, self.tenant, self.token = api, tenant, token

    async def call(self, method: str, path: str, json: Any = None, params: Any = None) -> Response:
        if method == "POST" and path == "/students" and isinstance(json, dict) and "campusId" not in json:
            # A campus is mandatory for a new student. Legacy tests do not care which one, so they get the
            # institution's first active campus; tests of the rule itself send "campusId" explicitly.
            first = await self.api.request(
                "GET", "/api/v1/campuses", params={"status": "active", "pageSize": 1, "sort": "name"},
                headers={**self.tenant.headers, "Authorization": f"Bearer {self.token}"},
            )
            if first.status_code == 200 and first.json()["data"]:
                json = {**json, "campusId": first.json()["data"][0]["id"]}
        return await self.api.request(
            method,
            f"/api/v1{path}",
            json=json,
            params=params,
            headers={**self.tenant.headers, "Authorization": f"Bearer {self.token}"},
        )

    async def ok(
        self, method: str, path: str, json: Any = None, params: Any = None, status: int = 200
    ) -> Any:
        r = await self.call(method, path, json, params)
        assert r.status_code == status, f"{method} {path} -> {r.status_code} {r.text}"
        return r.json()["data"] if r.status_code != 204 else None

    async def get(self, path: str, **params: Any) -> Response:
        return await self.call("GET", path, params=params or None)


NEW_PASSWORD = "Rotated!Passw0rd9"


async def settle(api: AsyncClient, tenant: TenantData, token: str, current: str = PASSWORD) -> None:
    """Admin-created accounts must replace their initial password before using the API."""
    r = await api.post(
        "/api/v1/auth/change-password",
        headers={**tenant.headers, "Authorization": f"Bearer {token}"},
        json={"currentPassword": current, "newPassword": NEW_PASSWORD},
    )
    assert r.status_code == 204, r.text


async def admin_of(api: AsyncClient, tenant: TenantData) -> Client:
    return Client(api, tenant, await access_token(api, tenant, "admin"))


async def build_hierarchy(admin: Client, suffix: str = "1") -> dict[str, str]:
    campus = await admin.ok(
        "POST",
        "/campuses",
        {"code": f"C{suffix}", "name": f"Campus {suffix}", "city": "Pune"},
        status=201,
    )
    dept = await admin.ok(
        "POST",
        "/departments",
        {"campusId": campus["id"], "code": f"D{suffix}", "name": f"Dept {suffix}"},
        status=201,
    )
    program = await admin.ok(
        "POST",
        "/programs",
        {
            "departmentId": dept["id"],
            "code": f"P{suffix}",
            "name": f"Program {suffix}",
            "durationSemesters": 8,
        },
        status=201,
    )
    years = await admin.ok("GET", "/academic-years")
    year = (
        years[0]
        if years
        else await admin.ok(
            "POST",
            "/academic-years",
            {"label": "2025-26", "startDate": "2025-06-01", "endDate": "2026-05-31"},
            status=201,
        )
    )
    batch = await admin.ok(
        "POST",
        "/batches",
        {"programId": program["id"], "academicYearId": year["id"], "name": f"B{suffix}"},
        status=201,
    )
    sec_a = await admin.ok(
        "POST", "/sections", {"batchId": batch["id"], "name": "A", "capacity": 2}, status=201
    )
    sec_b = await admin.ok("POST", "/sections", {"batchId": batch["id"], "name": "B"}, status=201)
    return {
        "campus": campus["id"],
        "dept": dept["id"],
        "program": program["id"],
        "year": year["id"],
        "batch": batch["id"],
        "a": sec_a["id"],
        "b": sec_b["id"],
    }


async def role_id(admin: Client, key: str) -> str:
    roles = await admin.ok("GET", "/roles", params={"includeSystem": "true"})
    return next(r["id"] for r in roles if r["key"] == key)


async def make_staff(
    admin: Client,
    role_key: str,
    scope_type: str = "tenant",
    scope_id: str | None = None,
    name: str = "Staff Person",
) -> Client:
    email = f"{uuid.uuid4().hex[:10]}@staff.test"
    await admin.ok(
        "POST", "/users", {"email": email, "fullName": name, "password": PASSWORD}, status=201
    )
    user = (await admin.get("/users", q=email)).json()["data"][0]
    body: dict[str, Any] = {
        "userId": user["id"],
        "roleId": await role_id(admin, role_key),
        "scopeType": scope_type,
    }
    if scope_id:
        body["scopeId"] = scope_id
    await admin.ok("POST", "/role-assignments", body, status=201)
    login = await admin.api.post(
        "/api/v1/auth/login",
        headers=admin.tenant.headers,
        json={"email": email, "password": PASSWORD},
    )
    assert login.status_code == 200, login.text
    await settle(admin.api, admin.tenant, login.json()["data"]["accessToken"])
    return Client(admin.api, admin.tenant, login.json()["data"]["accessToken"])


# ------------------------------------------------------------------- CRUD
async def test_campus_crud_lifecycle_with_search_sort_and_pagination(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    created = await admin.ok(
        "POST", "/campuses", {"code": "north", "name": "North Campus", "city": "Delhi"}, status=201
    )
    assert created["code"] == "NORTH" and created["status"] == "active"  # code normalised

    dup = await admin.call("POST", "/campuses", {"code": "NORTH", "name": "Another"})
    assert dup.status_code == 409 and dup.json()["error"]["code"] == "DUPLICATE"

    extra_ids = []
    for i in range(4):
        extra = await admin.ok(
            "POST", "/campuses", {"code": f"X{i}", "name": f"Extra {i}"}, status=201
        )
        extra_ids.append(extra["id"])

    page = await admin.get("/campuses", pageSize=2, page=2, sort="name")
    body = page.json()
    assert body["meta"] == {"total": 5, "page": 2, "pageSize": 2} and len(body["data"]) == 2
    found = (await admin.get("/campuses", q="north")).json()["data"]
    assert [c["code"] for c in found] == ["NORTH"]
    desc = (await admin.get("/campuses", sort="-name")).json()["data"]
    assert [c["name"] for c in desc] == sorted((c["name"] for c in desc), reverse=True)
    assert (await admin.get("/campuses", sort="password")).status_code == 400  # sort is whitelisted
    assert (await admin.get("/campuses", pageSize=1000)).status_code == 400

    updated = await admin.ok("PATCH", f"/campuses/{created['id']}", {"name": "North Campus 2"})
    assert updated["name"] == "North Campus 2"
    assert (
        await admin.call("PATCH", f"/campuses/{created['id']}", {"code": "HACK"})
    ).status_code == 400  # immutable

    assert created["isPrimary"] is True  # the first campus is primary
    await admin.ok("POST", f"/campuses/{extra_ids[0]}/set-primary")  # primary cannot be removed
    off = await admin.ok("POST", f"/campuses/{created['id']}/deactivate")
    assert off["status"] == "inactive"
    assert [
        c["code"] for c in (await admin.get("/campuses", status="inactive")).json()["data"]
    ] == ["NORTH"]
    on = await admin.ok("POST", f"/campuses/{created['id']}/activate")
    assert on["status"] == "active"
    assert (await admin.call("GET", f"/campuses/{uuid.uuid4()}")).status_code == 404


async def test_hierarchy_validation_guards_and_academic_years(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    h = await build_hierarchy(admin)

    # parent -> child guards: cannot deactivate a parent with active children
    for path in (
        f"/campuses/{h['campus']}",
        f"/departments/{h['dept']}",
        f"/programs/{h['program']}",
    ):  # (batches are closed, not deactivated: see test_institution_sprint3)
        r = await admin.call("POST", f"{path}/deactivate")
        assert r.status_code == 409 and r.json()["error"]["code"] == "HAS_ACTIVE_DEPENDENTS", path

    # children cannot be created under inactive/unknown parents
    ghost = await admin.call(
        "POST", "/departments", {"campusId": str(uuid.uuid4()), "code": "Z", "name": "Ghost"}
    )
    assert ghost.status_code == 400 and ghost.json()["error"]["details"][0]["field"] == "campus_id"

    # tenant id is never accepted from the client
    spoof = await admin.call(
        "POST", "/campuses", {"code": "SP", "name": "Spoof", "tenantId": str(t.id)}
    )
    assert (
        spoof.status_code == 400
        and spoof.json()["error"]["details"][0]["type"] == "extra_forbidden"
    )

    # semester must sit inside its academic year; duplicate numbers rejected
    bad = await admin.call(
        "POST",
        "/semesters",
        {
            "academicYearId": h["year"],
            "number": 1,
            "name": "S1",
            "startDate": "2024-01-01",
            "endDate": "2024-06-01",
        },
    )
    assert bad.status_code == 400
    ok_sem = await admin.ok(
        "POST",
        "/semesters",
        {
            "academicYearId": h["year"],
            "number": 1,
            "name": "S1",
            "startDate": "2025-06-01",
            "endDate": "2025-11-30",
        },
        status=201,
    )
    assert ok_sem["academicYearLabel"] == "2025-26"
    assert (
        await admin.call(
            "POST",
            "/semesters",
            {
                "academicYearId": h["year"],
                "number": 1,
                "name": "again",
                "startDate": "2025-06-01",
                "endDate": "2025-11-30",
            },
        )
    ).status_code == 409
    assert (
        await admin.call(
            "POST",
            "/academic-years",
            {"label": "bad", "startDate": "2026-01-01", "endDate": "2025-01-01"},
        )
    ).status_code == 400

    # only one current year
    year2 = await admin.ok(
        "POST",
        "/academic-years",
        {
            "label": "2026-27",
            "startDate": "2026-06-01",
            "endDate": "2027-05-31",
            "status": "active",
        },
        status=201,
    )
    assert (
        await admin.call("POST", f"/academic-years/{h['year']}/set-current")
    ).status_code == 409  # still a draft
    await admin.ok("POST", f"/academic-years/{h['year']}/schedule")
    await admin.ok("POST", f"/academic-years/{h['year']}/activate")
    await admin.ok("POST", f"/academic-years/{h['year']}/set-current")
    await admin.ok("POST", f"/academic-years/{year2['id']}/set-current")
    years = await admin.ok("GET", "/academic-years")
    assert [y["label"] for y in years if y["isCurrent"]] == ["2026-27"]
    # a year with an open semester cannot be closed; the generic deactivate route is gone
    blocked = await admin.call("POST", f"/academic-years/{h['year']}/close")
    assert blocked.status_code == 409 and blocked.json()["error"]["code"] == "HAS_OPEN_DEPENDENTS"
    assert (await admin.call("POST", f"/academic-years/{year2['id']}/deactivate")).status_code in (
        404,
        405,
    )

    # calendar
    event = await admin.ok(
        "POST",
        "/calendar-events",
        {
            "title": "Holiday",
            "eventType": "holiday",
            "startDate": "2025-08-15",
            "endDate": "2025-08-15",
            "campusId": h["campus"],
        },
        status=201,
    )
    assert event["campusName"] == "Campus 1"
    window = (
        await admin.get("/calendar-events", **{"from": "2025-08-01", "to": "2025-08-31"})
    ).json()["data"]
    assert len(window) == 1
    assert (await admin.get("/calendar-events", **{"from": "2025-09-01"})).json()["meta"][
        "total"
    ] == 0


async def test_institution_profile_update_reflects_in_tenant_info(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    profile = await admin.ok(
        "PATCH",
        "/institution/profile",
        {
            "name": "Renamed Univ",
            "city": "Pune",
            "primaryColor": "#112233",
            "phone": "+91 44 1234 5678",
        },
    )
    assert (
        profile["name"] == "Renamed Univ"
        and profile["city"] == "Pune"
        and profile["primaryColor"] == "#112233"
    )
    assert (
        await admin.call("PATCH", "/institution/profile", {"primaryColor": "red"})
    ).status_code == 400
    info = (await api.get("/api/v1/auth/tenant-info", headers=t.headers)).json()["data"]
    assert info["name"] == "Renamed Univ" and info["branding"]["primaryColor"] == "#112233"
    student = Client(api, t, await access_token(api, t, "student"))
    assert (
        await student.call("PATCH", "/institution/profile", {"name": "Hacked"})
    ).status_code == 403


# ------------------------------------------------------ tenant isolation
async def test_other_tenants_cannot_see_or_touch_data(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    admin_a, admin_b = await admin_of(api, a), await admin_of(api, b)
    ha = await build_hierarchy(admin_a)
    student = await admin_a.ok(
        "POST",
        "/students",
        {
            "email": "iso@a.test",
            "fullName": "Iso Student",
            "enrollmentNo": "A-1",
            "password": PASSWORD,
            "enrollment": {
                "programId": ha["program"],
                "batchId": ha["batch"],
                "sectionId": ha["a"],
                "academicYearId": ha["year"],
            },
        },
        status=201,
    )

    for path in (
        "/campuses",
        "/departments",
        "/programs",
        "/batches",
        "/sections",
        "/students",
        "/faculty",
    ):
        listing = (await admin_b.get(path)).json()
        assert listing["meta"]["total"] == 0, path
    for path in (
        f"/campuses/{ha['campus']}",
        f"/departments/{ha['dept']}",
        f"/students/{student['id']}",
        f"/sections/{ha['a']}",
    ):
        assert (await admin_b.call("GET", path)).status_code == 404, path
        assert (await admin_b.call("PATCH", path, {"name": "x"})).status_code in (400, 404), path
    assert (await admin_b.call("POST", f"/campuses/{ha['campus']}/deactivate")).status_code == 404
    # cannot attach a child to another tenant's parent (RLS hides it -> unknown parent)
    cross = await admin_b.call(
        "POST", "/departments", {"campusId": ha["campus"], "code": "D9", "name": "Cross"}
    )
    assert cross.status_code == 400
    # cannot enroll into / assign across tenants
    campus_b = await admin_b.ok("POST", "/campuses", {"code": "CB", "name": "Campus B", "city": "Pune"}, status=201)
    other_student = await admin_b.ok(
        "POST",
        "/students",
        {"email": "b1@b.test", "fullName": "B One", "enrollmentNo": "B-1", "password": PASSWORD, "campusId": campus_b["id"]},
        status=201,
    )
    cross_enroll = await admin_b.call(
        "POST",
        f"/students/{other_student['id']}/enrollments",
        {"programId": ha["program"], "batchId": ha["batch"], "academicYearId": ha["year"]},
    )
    assert cross_enroll.status_code in (400, 404)
    # tenant-scoped uniqueness: same codes/numbers are fine in another tenant
    await admin_b.ok("POST", "/campuses", {"code": "C1", "name": "B's own C1"}, status=201)
    await admin_b.ok(
        "POST",
        "/students",
        {"email": "b2@b.test", "fullName": "B Two", "enrollmentNo": "A-1", "password": PASSWORD},
        status=201,
    )
    # users (staff), roles and assignments are tenant-local too
    assert {u["email"] for u in (await admin_b.get("/users")).json()["data"]}.isdisjoint(
        {a.email("admin")}
    )
    assert (await admin_b.get("/role-assignments")).json()["meta"]["total"] > 0
    assert all(
        a.email("admin") != x["userEmail"]
        for x in (await admin_b.get("/role-assignments")).json()["data"]
    )


# ------------------------------------------------------- scoped access (ABAC)
async def test_campus_admin_is_limited_to_the_assigned_campus(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    h1, h2 = await build_hierarchy(admin, "1"), await build_hierarchy(admin, "2")
    campus_admin = await make_staff(admin, "campus_admin", "campus", h1["campus"])

    assert [c["id"] for c in (await campus_admin.get("/campuses")).json()["data"]] == [h1["campus"]]
    assert [d["id"] for d in (await campus_admin.get("/departments")).json()["data"]] == [
        h1["dept"]
    ]
    assert {s["id"] for s in (await campus_admin.get("/sections")).json()["data"]} == {
        h1["a"],
        h1["b"],
    }
    assert (await campus_admin.call("GET", f"/campuses/{h2['campus']}")).status_code == 404
    assert (await campus_admin.call("GET", f"/departments/{h2['dept']}")).status_code == 404
    assert (
        await campus_admin.call("PATCH", f"/sections/{h2['a']}", {"name": "Z"})
    ).status_code == 404

    # manage inside the campus, nothing outside it, no tenant-wide actions
    new_dept = await campus_admin.ok(
        "POST", "/departments", {"campusId": h1["campus"], "code": "ME", "name": "Mech"}, status=201
    )
    assert new_dept["campusName"] == "Campus 1"
    assert (
        await campus_admin.call(
            "POST", "/departments", {"campusId": h2["campus"], "code": "MX", "name": "Nope"}
        )
    ).status_code == 404
    assert (
        await campus_admin.call("POST", "/campuses", {"code": "NEW", "name": "New"})
    ).status_code == 403
    assert (
        await campus_admin.call(
            "POST",
            "/academic-years",
            {"label": "2030", "startDate": "2030-01-01", "endDate": "2030-12-31"},
        )
    ).status_code == 403
    assert (await campus_admin.call("GET", "/users")).status_code == 403
    assert (await campus_admin.call("GET", "/roles")).status_code == 403
    assert (
        await campus_admin.call(
            "POST", "/role-assignments", {"userId": str(uuid.uuid4()), "roleId": str(uuid.uuid4())}
        )
    ).status_code == 403

    # students are scoped the same way, including creation
    s1 = await admin.ok(
        "POST",
        "/students",
        {
            "email": "s1@x.test",
            "fullName": "In Campus",
            "enrollmentNo": "N1",
            "password": PASSWORD,
            "enrollment": {
                "programId": h1["program"],
                "batchId": h1["batch"],
                "sectionId": h1["a"],
                "academicYearId": h1["year"],
            },
        },
        status=201,
    )
    s2 = await admin.ok(
        "POST",
        "/students",
        {
            "email": "s2@x.test",
            "fullName": "Other Campus",
            "enrollmentNo": "N2",
            "password": PASSWORD,
            "enrollment": {
                "programId": h2["program"],
                "batchId": h2["batch"],
                "sectionId": h2["a"],
                "academicYearId": h2["year"],
            },
        },
        status=201,
    )
    visible = {s["id"] for s in (await campus_admin.get("/students")).json()["data"]}
    assert visible == {s1["id"]} and s2["id"] not in visible
    assert (await campus_admin.call("GET", f"/students/{s2['id']}")).status_code == 404
    mine = await campus_admin.ok(
        "POST",
        "/students",
        {
            "email": "s3@x.test",
            "fullName": "New In Campus",
            "enrollmentNo": "N3",
            "password": PASSWORD,
            "enrollment": {
                "programId": h1["program"],
                "batchId": h1["batch"],
                "sectionId": h1["b"],
                "academicYearId": h1["year"],
            },
        },
        status=201,
    )
    assert mine["sectionName"] == "B"
    outside = await campus_admin.call(
        "POST",
        "/students",
        {
            "email": "s4@x.test",
            "fullName": "Outside",
            "enrollmentNo": "N4",
            "password": PASSWORD,
            "enrollment": {
                "programId": h2["program"],
                "batchId": h2["batch"],
                "sectionId": h2["a"],
                "academicYearId": h2["year"],
            },
        },
    )
    assert outside.status_code == 404
    unenrolled = await campus_admin.call(
        "POST",
        "/students",
        {
            "email": "s5@x.test",
            "fullName": "No Section",
            "enrollmentNo": "N5",
            "password": PASSWORD,
        },
    )
    assert unenrolled.status_code == 403  # scoped admins must place students inside their scope


async def test_faculty_only_reaches_assigned_sections_and_assignment_changes_apply_immediately(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    h = await build_hierarchy(admin)
    dept_head = await make_staff(admin, "department_head", "department", h["dept"])
    sa = await admin.ok(
        "POST",
        "/students",
        {
            "email": "fa@x.test",
            "fullName": "Student A",
            "enrollmentNo": "FA",
            "password": PASSWORD,
            "enrollment": {
                "programId": h["program"],
                "batchId": h["batch"],
                "sectionId": h["a"],
                "academicYearId": h["year"],
            },
        },
        status=201,
    )
    sb = await admin.ok(
        "POST",
        "/students",
        {
            "email": "fb@x.test",
            "fullName": "Student B",
            "enrollmentNo": "FB",
            "password": PASSWORD,
            "enrollment": {
                "programId": h["program"],
                "batchId": h["batch"],
                "sectionId": h["b"],
                "academicYearId": h["year"],
            },
        },
        status=201,
    )

    # a department head can create faculty in their department only
    created = await dept_head.ok(
        "POST",
        "/faculty",
        {
            "email": "teach@x.test",
            "fullName": "Teach Er",
            "employeeNo": "T1",
            "departmentId": h["dept"],
            "password": PASSWORD,
        },
        status=201,
    )
    login = await api.post(
        "/api/v1/auth/login",
        headers=t.headers,
        json={"email": "teach@x.test", "password": PASSWORD},
    )
    await settle(api, t, login.json()["data"]["accessToken"])
    faculty = Client(api, t, login.json()["data"]["accessToken"])

    # no assignment yet -> only the baseline staff role: no student/section/course data at all
    assert (await faculty.get("/students")).status_code == 403
    assert (await faculty.get("/sections")).status_code == 403
    assert (await faculty.call("GET", f"/students/{sa['id']}")).status_code == 403

    await dept_head.ok(
        "POST",
        f"/faculty/{created['id']}/assignments",
        {"sectionId": h["a"], "subjectLabel": "Algorithms"},
        status=201,
    )
    assert {s["id"] for s in (await faculty.get("/students")).json()["data"]} == {
        sa["id"]
    }  # cache invalidated at once
    assert {s["id"] for s in (await faculty.get("/sections")).json()["data"]} == {h["a"]}
    assert (await faculty.call("GET", f"/students/{sa['id']}")).status_code == 200
    assert (await faculty.call("GET", f"/students/{sb['id']}")).status_code == 404
    assert (
        await faculty.call("PATCH", f"/students/{sa['id']}", {"phone": "1"})
    ).status_code == 403  # read-only role
    assert (await faculty.call("POST", "/campuses", {"code": "F", "name": "F"})).status_code == 403
    assert (
        await faculty.call("GET", "/faculty")
    ).status_code == 403  # no faculty-directory permission

    # assignment to a second section extends access; removal revokes it again
    await dept_head.ok(
        "POST",
        f"/faculty/{created['id']}/assignments",
        {"sectionId": h["b"], "subjectLabel": "Databases"},
        status=201,
    )
    assert (await faculty.get("/students")).json()["meta"]["total"] == 2
    assignments = await dept_head.ok("GET", f"/faculty/{created['id']}/assignments")
    to_remove = next(a for a in assignments if a["sectionId"] == h["b"])
    await dept_head.ok("DELETE", f"/faculty-assignments/{to_remove['id']}", status=204)
    assert {s["id"] for s in (await faculty.get("/students")).json()["data"]} == {sa["id"]}
    dup = await dept_head.call(
        "POST",
        f"/faculty/{created['id']}/assignments",
        {"sectionId": h["a"], "subjectLabel": "Algorithms"},
    )
    assert dup.status_code == 409

    # the department head cannot reach faculty/sections of another department
    other = await build_hierarchy(admin, "9")
    assert (
        await dept_head.call(
            "POST",
            "/faculty",
            {
                "email": "t2@x.test",
                "fullName": "Other",
                "employeeNo": "T2",
                "departmentId": other["dept"],
                "password": PASSWORD,
            },
        )
    ).status_code == 404
    assert (
        await dept_head.call(
            "POST", f"/faculty/{created['id']}/assignments", {"sectionId": other["a"]}
        )
    ).status_code == 404


async def test_auditor_is_strictly_read_only(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    h = await build_hierarchy(admin)
    student = await admin.ok(
        "POST",
        "/students",
        {
            "email": "au@x.test",
            "fullName": "Audited",
            "enrollmentNo": "AU1",
            "password": PASSWORD,
            "enrollment": {
                "programId": h["program"],
                "batchId": h["batch"],
                "sectionId": h["a"],
                "academicYearId": h["year"],
            },
        },
        status=201,
    )
    auditor = await make_staff(admin, "auditor")

    for path in (
        "/campuses",
        "/departments",
        "/programs",
        "/batches",
        "/sections",
        "/students",
        "/users",
        "/roles",
        "/role-assignments",
        "/institution/profile",
        "/calendar-events",
    ):
        assert (await auditor.get(path)).status_code == 200, path
    mutations = [
        ("POST", "/campuses", {"code": "A1", "name": "Nope"}),
        ("PATCH", f"/campuses/{h['campus']}", {"name": "Nope"}),
        ("POST", f"/campuses/{h['campus']}/deactivate", None),
        (
            "POST",
            "/students",
            {"email": "x@x.test", "fullName": "X Y", "enrollmentNo": "Q", "password": PASSWORD},
        ),
        ("PATCH", f"/students/{student['id']}", {"phone": "1"}),
        ("POST", f"/students/{student['id']}/status", {"status": "dropped"}),
        (
            "POST",
            f"/students/{student['id']}/enrollments",
            {"programId": h["program"], "batchId": h["batch"], "academicYearId": h["year"]},
        ),
        ("POST", "/users", {"email": "u@x.test", "fullName": "U V", "password": PASSWORD}),
        ("POST", "/roles", {"key": "evil_role", "name": "Evil", "permissions": ["dashboard.view"]}),
        ("POST", "/imports/students", {"csv": "email\nx", "dryRun": True}),
        ("PATCH", "/institution/profile", {"name": "Nope"}),
        (
            "POST",
            "/calendar-events",
            {"title": "No", "startDate": "2025-01-01", "endDate": "2025-01-01"},
        ),
    ]
    for method, path, body in mutations:
        r = await auditor.call(method, path, body)
        assert r.status_code == 403, f"{method} {path} -> {r.status_code}"


# ---------------------------------------------------------------- students
async def test_student_lifecycle_enrollment_rules_and_documents(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
    app_sessions: async_sessionmaker[AsyncSession],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    h = await build_hierarchy(admin)
    enroll = {
        "programId": h["program"],
        "batchId": h["batch"],
        "sectionId": h["a"],
        "academicYearId": h["year"],
    }

    created = await admin.ok(
        "POST",
        "/students",
        {
            "email": "gen@x.test",
            "fullName": "Generated Pw",
            "enrollmentNo": "G1",
            "enrollment": enroll,
        },
        status=201,
    )
    # The API never returns the password: the worker emails it.
    assert created["invitationStatus"] == "queued" and "temporaryPassword" not in created
    mails = await drain_invitations(app_sessions, t.id, monkeypatch)
    password = temporary_password(next(m for m in mails if m.to == "gen@x.test"))
    assert password and created["programName"] == "Program 1" and created["sectionName"] == "A"
    ok_login = await api.post(
        "/api/v1/auth/login", headers=t.headers, json={"email": "gen@x.test", "password": password}
    )
    assert ok_login.status_code == 200 and ok_login.json()["data"]["roles"][0]["key"] == "student"
    assert ok_login.json()["data"]["mustChangePassword"] is True
    await settle(api, t, ok_login.json()["data"]["accessToken"], password)
    student_client = Client(api, t, ok_login.json()["data"]["accessToken"])
    me = await student_client.ok("GET", "/me/student")
    assert me["enrollmentNo"] == "G1" and len(me["enrollments"]) == 1

    assert (
        await admin.call(
            "POST",
            "/students",
            {
                "email": "gen@x.test",
                "fullName": "Dup Email",
                "enrollmentNo": "G2",
                "password": PASSWORD,
            },
        )
    ).status_code == 409
    assert (
        await admin.call(
            "POST",
            "/students",
            {
                "email": "g3@x.test",
                "fullName": "Dup No",
                "enrollmentNo": "G1",
                "password": PASSWORD,
            },
        )
    ).status_code == 409
    # section capacity (A has capacity 2): the second fits, the third does not
    await admin.ok(
        "POST",
        "/students",
        {
            "email": "g5@x.test",
            "fullName": "Second",
            "enrollmentNo": "G5",
            "password": PASSWORD,
            "enrollment": enroll,
        },
        status=201,
    )
    full = await admin.call(
        "POST",
        "/students",
        {
            "email": "g6@x.test",
            "fullName": "Third",
            "enrollmentNo": "G6",
            "password": PASSWORD,
            "enrollment": enroll,
        },
    )
    assert full.status_code == 422 and "full" in full.json()["error"]["message"]
    assert (
        await admin.call("PATCH", f"/sections/{h['a']}", {"capacity": 1})
    ).status_code == 400  # below current load
    assert (
        await admin.call("POST", f"/sections/{h['a']}/deactivate")
    ).status_code == 409  # has enrollments

    # mismatched hierarchy is rejected before it reaches the database
    other = await build_hierarchy(admin, "2")
    mismatch = await admin.call(
        "POST",
        f"/students/{created['id']}/enrollments",
        {**enroll, "batchId": other["batch"], "sectionId": None},
    )
    assert mismatch.status_code == 400
    wrong_section = await admin.call(
        "POST",
        "/students",
        {
            "email": "g7@x.test",
            "fullName": "Wrong Sec",
            "enrollmentNo": "G7",
            "password": PASSWORD,
            "enrollment": {**enroll, "sectionId": other["a"]},
        },
    )
    assert wrong_section.status_code == 400

    # one active enrollment at a time; transfer closes the old one
    again = await admin.call(
        "POST", f"/students/{created['id']}/enrollments", {**enroll, "sectionId": h["b"]}
    )
    assert again.status_code == 409
    moved = await admin.ok(
        "POST", f"/students/{created['id']}/transfer", {**enroll, "sectionId": h["b"]}
    )
    assert sorted(e["status"] for e in moved) == ["active", "completed"]
    detail = await admin.ok("GET", f"/students/{created['id']}")
    assert detail["sectionName"] == "B" and len(detail["enrollments"]) == 2
    active = next(e for e in moved if e["status"] == "active")
    withdrawn = await admin.ok(
        "POST", f"/enrollments/{active['id']}/transition", {"action": "withdraw"}
    )
    assert any(e["status"] == "withdrawn" for e in withdrawn)
    assert (
        await admin.call("POST", f"/enrollments/{active['id']}/transition", {"action": "complete"})
    ).status_code == 409

    # documents
    doc = await admin.ok(
        "POST",
        f"/students/{created['id']}/documents",
        {"docType": "id_proof", "title": "Passport", "reference": "scan-123"},
        status=201,
    )
    assert doc["status"] == "pending"
    reviewed = await admin.ok("PATCH", f"/student-documents/{doc['id']}", {"status": "verified"})
    assert reviewed["status"] == "verified"

    # status change: dropped blocks login immediately; reinstating restores it
    await admin.ok("POST", f"/students/{created['id']}/status", {"status": "dropped"})
    assert (await student_client.call("GET", "/me/student")).status_code == 403
    assert (
        await api.post(
            "/api/v1/auth/login",
            headers=t.headers,
            json={"email": "gen@x.test", "password": NEW_PASSWORD},
        )
    ).status_code == 401
    await admin.ok("POST", f"/students/{created['id']}/status", {"status": "active"})
    assert (
        await api.post(
            "/api/v1/auth/login",
            headers=t.headers,
            json={"email": "gen@x.test", "password": NEW_PASSWORD},
        )
    ).status_code == 200

    # filters
    by_section = (await admin.get("/students", sectionId=h["a"])).json()["meta"]["total"]
    assert by_section == 1
    assert (await admin.get("/students", q="Second")).json()["meta"]["total"] == 1

    # audit trail written for the sensitive operations
    async with owner_sessions() as o:
        await bind_tenant(o, t.id)
        actions = {
            r[0] for r in (await o.execute(text("SELECT DISTINCT action FROM audit_events"))).all()
        }
    assert {
        "people.student.created",
        "people.enrollment.transferred",
        "people.student.status_changed",
        "people.account.created",
    } <= actions


# --------------------------------------------------------- roles and access
async def test_role_management_safeguards(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    h = await build_hierarchy(admin)

    # Predefined roles are internal: the default list shows only custom roles and Institution Admin.
    visible = await admin.ok("GET", "/roles")
    assert {r["key"] for r in visible if r["isSystem"]} == {"institution_admin"}
    roles = await admin.ok("GET", "/roles", params={"includeSystem": "true"})
    assert {r["key"] for r in roles} >= {
        "institution_admin",
        "academic_admin",
        "campus_admin",
        "department_head",
        "faculty",
        "trainer",
        "training_head",
        "assessment_admin",
        "placement_officer",
        "placement_coordinator",
        "student_coordinator",
        "auditor",
        "student",
    }
    auditor_role = next(r for r in roles if r["key"] == "auditor")
    assert all(
        p.endswith((".read", ".view")) or p == "dashboard.view" for p in auditor_role["permissions"]
    )
    assert next(r for r in roles if r["key"] == "faculty")["allowedScopeTypes"] == [
        "section",
        "course",
    ]

    # system roles are immutable; custom roles work
    system = next(r for r in roles if r["key"] == "faculty")
    assert (
        await admin.call("PATCH", f"/roles/{system['id']}", {"name": "Renamed role"})
    ).status_code == 422
    assert (await admin.call("DELETE", f"/roles/{system['id']}")).status_code == 422
    assert (
        await admin.call(
            "POST", "/roles", {"key": "faculty", "name": "Clash", "permissions": ["dashboard.view"]}
        )
    ).status_code == 409
    assert (
        await admin.call(
            "POST", "/roles", {"key": "bad_perms", "name": "Bad", "permissions": ["nope.nope"]}
        )
    ).status_code == 400
    custom = await admin.ok(
        "POST",
        "/roles",
        {
            "key": "role_manager",
            "name": "Role Manager",
            "permissions": [
                "dashboard.view",
                "access.role.read",
                "access.role.manage",
                "people.user.read",
            ],
        },
        status=201,
    )
    assert custom["isSystem"] is False

    # assigned-type roles can never be tenant-wide; scope must exist
    user = await admin.ok(
        "POST",
        "/users",
        {"email": "scope@x.test", "fullName": "Scope Test", "password": PASSWORD},
        status=201,
    )
    faculty_role = await role_id(admin, "faculty")
    tenant_wide = await admin.call(
        "POST",
        "/role-assignments",
        {"userId": user["id"], "roleId": faculty_role, "scopeType": "tenant"},
    )
    assert tenant_wide.status_code == 422 and tenant_wide.json()["error"]["code"] == "INVALID_SCOPE"
    ghost = await admin.call(
        "POST",
        "/role-assignments",
        {
            "userId": user["id"],
            "roleId": faculty_role,
            "scopeType": "section",
            "scopeId": str(uuid.uuid4()),
        },
    )
    assert ghost.status_code == 400
    assert (
        await admin.call(
            "POST",
            "/role-assignments",
            {"userId": user["id"], "roleId": faculty_role, "scopeType": "section"},
        )
    ).status_code == 400
    good = await admin.ok(
        "POST",
        "/role-assignments",
        {"userId": user["id"], "roleId": faculty_role, "scopeType": "section", "scopeId": h["a"]},
        status=201,
    )
    assert good["scopeName"] == "A" and good["roleKey"] == "faculty"
    assert (
        await admin.call(
            "POST",
            "/role-assignments",
            {
                "userId": user["id"],
                "roleId": faculty_role,
                "scopeType": "section",
                "scopeId": h["a"],
            },
        )
    ).status_code in (200, 201)  # idempotent

    # student accounts only hold the student role, staff never do
    student = await admin.ok(
        "POST",
        "/students",
        {"email": "ss@x.test", "fullName": "Stu Dent", "enrollmentNo": "SS1", "password": PASSWORD},
        status=201,
    )
    student_user = student["userId"]
    assert (
        await admin.call(
            "POST",
            "/role-assignments",
            {
                "userId": student_user,
                "roleId": faculty_role,
                "scopeType": "section",
                "scopeId": h["a"],
            },
        )
    ).status_code == 422
    assert (
        await admin.call(
            "POST",
            "/role-assignments",
            {"userId": user["id"], "roleId": await role_id(admin, "student")},
        )
    ).status_code == 422

    # no privilege escalation: a delegated role manager cannot mint stronger roles/assignments
    manager = await make_staff(admin, "role_manager")
    esc = await manager.call(
        "POST", "/roles", {"key": "super", "name": "Super", "permissions": ["people.user.manage"]}
    )
    assert esc.status_code == 422 and esc.json()["error"]["code"] == "PRIVILEGE_ESCALATION"
    admin_role = await role_id(admin, "institution_admin")
    esc2 = await manager.call(
        "POST",
        "/role-assignments",
        {"userId": user["id"], "roleId": admin_role, "scopeType": "tenant"},
    )
    assert esc2.status_code == 422 and esc2.json()["error"]["code"] == "PRIVILEGE_ESCALATION"
    assert (
        await manager.call(
            "POST", "/users", {"email": "n@x.test", "fullName": "No Way", "password": PASSWORD}
        )
    ).status_code == 403

    # custom role: in-use roles cannot be deleted; unused ones can
    assert (await admin.call("DELETE", f"/roles/{custom['id']}")).status_code == 409
    unused = await admin.ok(
        "POST",
        "/roles",
        {"key": "temp_role", "name": "Temp", "permissions": ["dashboard.view"]},
        status=201,
    )
    await admin.ok("DELETE", f"/roles/{unused['id']}", status=204)

    # the last institution admin can be neither revoked nor deactivated
    admins = [
        a
        for a in (await admin.get("/role-assignments", q="Admin")).json()["data"]
        if a["roleKey"] == "institution_admin"
    ]
    assert len(admins) == 1
    assert (await admin.call("DELETE", f"/role-assignments/{admins[0]['id']}")).status_code == 422
    me_user = admins[0]["userId"]
    assert (await admin.call("POST", f"/users/{me_user}/deactivate")).status_code == 422

    # revoking takes effect immediately (permission cache invalidation)
    login = await api.post(
        "/api/v1/auth/login",
        headers=t.headers,
        json={"email": "scope@x.test", "password": PASSWORD},
    )
    await settle(api, t, login.json()["data"]["accessToken"])
    scoped = Client(api, t, login.json()["data"]["accessToken"])
    assert (await scoped.get("/sections")).json()["meta"]["total"] == 1
    await admin.ok("DELETE", f"/role-assignments/{good['id']}", status=204)
    assert (await scoped.get("/sections")).status_code == 403 or (
        await scoped.get("/sections")
    ).json()["meta"]["total"] == 0


async def test_department_head_placement_officer_and_trainer_workflows(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    h = await build_hierarchy(admin)
    user = await admin.ok(
        "POST",
        "/users",
        {
            "email": "head@x.test",
            "fullName": "Head Person",
            "designation": "Professor",
            "departmentId": h["dept"],
            "password": PASSWORD,
        },
        status=201,
    )
    assert user["departmentName"] == "Dept 1" and user["roles"][0]["roleKey"] == "staff"

    heads = await admin.ok(
        "POST", "/department-heads", {"userId": user["id"], "departmentId": h["dept"]}, status=201
    )
    assert heads[0]["scopeName"] == "Dept 1"
    login = await api.post(
        "/api/v1/auth/login", headers=t.headers, json={"email": "head@x.test", "password": PASSWORD}
    )
    await settle(api, t, login.json()["data"]["accessToken"])
    head = Client(api, t, login.json()["data"]["accessToken"])
    assert [d["id"] for d in (await head.get("/departments")).json()["data"]] == [h["dept"]]
    await admin.ok("DELETE", f"/department-heads/{heads[0]['id']}", status=204)
    assert (await head.get("/departments")).status_code == 403  # back to the baseline staff role

    officers = await admin.ok("POST", "/placement-officers", {"userId": user["id"]}, status=201)
    assert officers[0]["roleKey"] == "placement_officer"
    await admin.ok("DELETE", f"/placement-officers/{user['id']}", status=204)
    assert await admin.ok("GET", "/placement-officers") == []

    trainer = await admin.ok(
        "POST",
        "/trainers",
        {
            "email": "train@x.test",
            "fullName": "Train Er",
            "employeeNo": "TR1",
            "specialization": "Aptitude",
            "password": PASSWORD,
        },
        status=201,
    )
    assert (
        await admin.call("POST", f"/trainers/{trainer['id']}/assignments", {})
    ).status_code == 400  # needs a target
    assert (
        await admin.call(
            "POST",
            f"/trainers/{trainer['id']}/assignments",
            {"batchId": h["batch"], "sectionId": h["a"]},
        )
    ).status_code == 400
    await admin.ok(
        "POST",
        f"/trainers/{trainer['id']}/assignments",
        {"batchId": h["batch"], "focusLabel": "Quant"},
        status=201,
    )
    login = await api.post(
        "/api/v1/auth/login",
        headers=t.headers,
        json={"email": "train@x.test", "password": PASSWORD},
    )
    await settle(api, t, login.json()["data"]["accessToken"])
    trainer_client = Client(api, t, login.json()["data"]["accessToken"])
    assert [b["id"] for b in (await trainer_client.get("/batches")).json()["data"]] == [h["batch"]]
    assert (await trainer_client.get("/campuses")).json()["meta"]["total"] == 0
    assert (
        await trainer_client.call(
            "POST",
            "/trainers",
            {"email": "z@z.test", "fullName": "Zed Zed", "employeeNo": "Z", "password": PASSWORD},
        )
    ).status_code == 403
    listed = await admin.ok("GET", f"/trainers/{trainer['id']}/assignments")
    await admin.ok("DELETE", f"/trainer-assignments/{listed[0]['id']}", status=204)
    assert (
        await trainer_client.get("/batches")
    ).status_code == 403  # grant removed with the assignment


# ------------------------------------------------------------------ import
async def test_bulk_import_dry_run_partial_commit_and_skips(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    h = await build_hierarchy(admin)
    header = "email,full_name,enrollment_no,campus,program_code,batch_name,section_name,academic_year\n"
    good = (
        header
        + "i1@x.test,Imp One,I-1,C1,P1,B1,A,2025-26\n"
        + "i2@x.test,Imp Two,I-2,C1,P1,B1,B,2025-26\n"
    )

    template = await admin.ok("GET", "/imports/students/template")
    assert "email" in template["required"]

    dry = await admin.ok("POST", "/imports/students", {"csv": good, "dryRun": True})
    assert (dry["status"], dry["validRows"], dry["errorRows"]) == ("validated", 2, 0) and dry[
        "created"
    ] is None
    assert (await admin.get("/students")).json()["meta"]["total"] == 0  # a dry run changes nothing

    bad_csv = (
        header
        + "ok@x.test,Fine Row,I-9,C1,P1,B1,A,2025-26\n"
        + "bad,X,I-10,C1,NOPE,B1,A,2025-26\n"
        + "ok@x.test,Dupe,I-9,C1,P1,B1,A,2025-26\n"
    )
    # Students: the valid row is imported, the bad row fails, the repeated row is skipped.
    partial = await admin.ok("POST", "/imports/students", {"csv": bad_csv, "dryRun": False})
    assert partial["status"] == "committed" and partial["accountsCreated"] == 1
    assert (partial["errorRows"], partial["skippedRows"], partial["failedRows"]) == (1, 1, 1)
    assert (await admin.get("/students")).json()["meta"]["total"] == 1

    done = await admin.ok("POST", "/imports/students", {"csv": good, "dryRun": False})
    assert done["status"] == "committed" and len(done["created"]) == 2
    assert (await admin.get("/students")).json()["meta"]["total"] == 3
    assert all(c["temporaryPassword"] is None for c in done["created"])  # never returned
    status = await admin.ok("GET", f"/imports/{done['jobId']}")
    assert status["deliveries"]["pending"] == 2 and status["summary"]["created"] == 2
    again = await admin.ok("POST", "/imports/students", {"csv": good, "dryRun": True})
    assert again["errorRows"] == 0 and again["skippedRows"] == 2  # now duplicates: skipped

    assert (
        await admin.call(
            "POST", "/imports/students", {"csv": "email,full_name\na@b.c,X", "dryRun": True}
        )
    ).status_code == 400  # missing columns
    assert (
        await admin.call(
            "POST",
            "/imports/students",
            {"csv": header + "a@b.c,X,1,P1,B1,A,2025-26,extra", "dryRun": True},
        )
    ).status_code in (200, 400)
    assert (
        await admin.call(
            "POST", "/imports/students", {"csv": "email,evil_col\na,b", "dryRun": True}
        )
    ).status_code == 400

    faculty = await admin.ok(
        "POST",
        "/imports/faculty",
        {
            "csv": "email,full_name,employee_no,department_code\nf1@x.test,Fac One,F-1,D1\n",
            "dryRun": False,
        },
    )
    assert faculty["status"] == "committed"
    assert (await admin.get("/faculty")).json()["meta"]["total"] == 1

    # scoped administrators cannot bulk import
    campus_admin = await make_staff(admin, "campus_admin", "campus", h["campus"])
    assert (
        await campus_admin.call("POST", "/imports/students", {"csv": good, "dryRun": True})
    ).status_code == 403
    history = await admin.ok("GET", "/imports")
    assert len(history) >= 3
