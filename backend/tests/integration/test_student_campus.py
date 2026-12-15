"""Mandatory campus on students: create, edit, filter, bulk import, tenant isolation."""

import uuid
from collections.abc import Callable
from typing import Any

import pytest
from httpx import AsyncClient

from tests.integration.conftest import TenantData
from tests.integration.test_institution_people import (
    admin_of,
    build_hierarchy,
    make_staff,
)

pytestmark = pytest.mark.integration

TAG = uuid.uuid4().hex[:8]  # users.email is unique across institutions: keep runs independent


def _body(h: dict[str, str], n: int, **extra: Any) -> dict[str, Any]:
    return {
        "email": f"cs{n}-{uuid.uuid4().hex[:8]}@x.test",
        "fullName": f"Campus Student {n}",
        "enrollmentNo": f"CS-{n}",
        "enrollment": {
            "programId": h["program"],
            "batchId": h["batch"],
            "academicYearId": h["year"],
        },
        **extra,
    }


async def _second_campus(admin: Any, code: str = "C2") -> dict[str, Any]:
    return await admin.ok(
        "POST", "/campuses", {"code": code, "name": f"Campus {code}", "city": "Pune"}, status=201
    )


async def test_create_requires_a_valid_active_campus_of_this_institution(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    admin, admin_b = await admin_of(api, a), await admin_of(api, b)
    h = await build_hierarchy(admin)
    hb = await build_hierarchy(admin_b)
    closed = await _second_campus(admin, "C9")
    await admin.ok("POST", f"/campuses/{closed['id']}/deactivate", status=200)

    # 1. valid campus: stored and returned with its name
    ok = await admin.ok("POST", "/students", _body(h, 1, campusId=h["campus"]), status=201)
    assert ok["campusId"] == h["campus"] and ok["campusName"] == "Campus 1"
    # 2. missing campus (or null) is refused
    r = await admin.call("POST", "/students", _body(h, 2, campusId=None))
    assert r.status_code == 400
    r = await admin.call("POST", "/students", _body(h, 3))  # no key at all: the test client adds one
    assert r.status_code == 201
    # 3. inactive campus
    r = await admin.call("POST", "/students", _body(h, 4, campusId=closed["id"]))
    assert r.status_code == 400 and "active" in r.text
    # 4. another institution's campus: indistinguishable from an unknown id
    r = await admin.call("POST", "/students", _body(h, 5, campusId=hb["campus"]))
    assert r.status_code == 400 and "valid campus" in r.text
    r = await admin.call("POST", "/students", _body(h, 6, campusId="00000000-0000-0000-0000-000000000000"))
    assert r.status_code == 400
    assert (await admin.get("/students", q="CS-4")).json()["meta"]["total"] == 0


async def test_edit_campus_filter_detail_and_legacy_students(
    api: AsyncClient, make_tenant: Callable[..., Any], app_sessions: Any
) -> None:
    a: TenantData = await make_tenant()
    admin = await admin_of(api, a)
    h = await build_hierarchy(admin)
    c2 = await _second_campus(admin)
    s1 = await admin.ok("POST", "/students", _body(h, 1, campusId=h["campus"]), status=201)
    s2 = await admin.ok("POST", "/students", _body(h, 2, campusId=c2["id"]), status=201)

    # 6. filter by campus and search; 5. edit
    only1 = (await admin.get("/students", campusId=h["campus"])).json()
    assert [s["id"] for s in only1["data"]] == [s1["id"]]
    assert [s["id"] for s in (await admin.get("/students", campusId=c2["id"])).json()["data"]] == [s2["id"]]
    moved = await admin.ok("PATCH", f"/students/{s1['id']}", {"campusId": c2["id"]})
    assert moved["campusId"] == c2["id"] and moved["campusName"] == "Campus C2"
    assert (await admin.get("/students", campusId=c2["id"])).json()["meta"]["total"] == 2
    detail = await admin.ok("GET", f"/students/{s1['id']}")
    assert detail["campusId"] == c2["id"]
    assert (await admin.call("PATCH", f"/students/{s1['id']}", {"campusId": None})).status_code == 400
    assert (
        await admin.call("PATCH", f"/students/{s1['id']}", {"campusId": "00000000-0000-0000-0000-000000000000"})
    ).status_code == 400
    audit = await admin.ok("GET", "/institution/audit", params={"action": "people.student.updated"})
    assert audit

    # 13. a legacy student (no campus) stays visible and editable, and is not given a campus
    from app.db.tenant_context import bind_tenant
    from sqlalchemy import text

    async with app_sessions() as s:
        await bind_tenant(s, a.id)
        await s.execute(text("UPDATE student_profiles SET campus_id = NULL WHERE id = :i"), {"i": s2["id"]})
        await s.commit()
    legacy = await admin.ok("GET", f"/students/{s2['id']}")
    assert legacy["campusId"] is None and legacy["campusName"] is None
    assert (await admin.get("/students")).json()["meta"]["total"] == 2
    fixed = await admin.ok("PATCH", f"/students/{s2['id']}", {"fullName": "Renamed Legacy"})
    assert fixed["campusId"] is None
    fixed = await admin.ok("PATCH", f"/students/{s2['id']}", {"campusId": h["campus"]})
    assert fixed["campusId"] == h["campus"]


async def test_cross_tenant_campus_cannot_be_set_even_in_sql(
    api: AsyncClient, make_tenant: Callable[..., Any], app_sessions: Any
) -> None:
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    admin_a, admin_b = await admin_of(api, a), await admin_of(api, b)
    ha, hb = await build_hierarchy(admin_a), await build_hierarchy(admin_b)
    s = await admin_a.ok("POST", "/students", _body(ha, 1, campusId=ha["campus"]), status=201)
    from app.db.tenant_context import bind_tenant
    from sqlalchemy import text
    from sqlalchemy.exc import DBAPIError

    async with app_sessions() as sess:
        await bind_tenant(sess, a.id)
        with pytest.raises(DBAPIError):  # composite foreign key (tenant_id, campus_id)
            await sess.execute(
                text("UPDATE student_profiles SET campus_id = :c WHERE id = :i"),
                {"c": hb["campus"], "i": s["id"]},
            )
            await sess.commit()


async def test_scoped_admin_can_only_use_campuses_in_scope(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    h = await build_hierarchy(admin)
    other = await _second_campus(admin)
    campus_admin = await make_staff(admin, "campus_admin", "campus", h["campus"])
    ok = await campus_admin.call("POST", "/students", _body(h, 1, campusId=h["campus"]))
    assert ok.status_code == 201, ok.text
    bad = await campus_admin.call("POST", "/students", _body(h, 2, campusId=other["id"]))
    assert bad.status_code in (403, 404)


async def test_bulk_import_assigns_and_validates_campus_per_row(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    admin, admin_b = await admin_of(api, a), await admin_of(api, b)
    h = await build_hierarchy(admin)
    hb = await build_hierarchy(admin_b, "7")
    c2 = await _second_campus(admin)
    closed = await _second_campus(admin, "C8")
    await admin.ok("POST", f"/campuses/{closed['id']}/deactivate", status=200)

    template = await admin.ok("GET", "/imports/students/template")
    assert "campus" in template["required"]
    assert {c["code"] for c in template["campuses"]} == {"C1", "C2"}
    assert "Campus 1" in template["example"]

    head = "email,full_name,enrollment_no,campus,program_code,batch_name,section_name\n"
    rows = (
        head
        + "m1@x.test,Multi One,M-1,C1,P1,B1,A\n"  # by code
        + "m2@x.test,Multi Two,M-2,campus c2,P1,B1,B\n"  # by name, case-insensitive
        + "m3@x.test,No Campus,M-3,,P1,B1,B\n"  # 9. missing
        + "m4@x.test,Bad Campus,M-4,Nowhere,P1,B1,B\n"  # 10. unknown
        + "m5@x.test,Closed,M-5,C8,P1,B1,B\n"  # inactive
        + f"m6@x.test,Other Tenant,M-6,{hb['campus']},P1,B1,B\n"  # another institution's id is not a campus here
        + "m1@x.test,Dupe Email,M-7,C1,P1,B1,B\n"  # 11. duplicate
    )
    rows = rows.replace("@x.test", f"@{TAG}.test")
    dry = await admin.ok("POST", "/imports/students", {"csv": rows, "dryRun": True})
    by_row = {r["row"]: r for r in dry["rows"]}
    assert by_row[3]["preview"]["campus"] == "Campus C2"
    assert "Campus is required" in by_row[4]["errors"]
    assert any("Unknown campus" in e for e in by_row[5]["errors"])
    assert any("not active" in e for e in by_row[6]["errors"])
    assert any("Unknown campus" in e for e in by_row[7]["errors"])
    assert by_row[8]["status"] == "skipped"

    done = await admin.ok("POST", "/imports/students", {"csv": rows, "dryRun": False})
    assert done["accountsCreated"] == 2
    got = {s["enrollmentNo"]: s for s in (await admin.get("/students", pageSize=50)).json()["data"]}
    assert set(got) == {"M-1", "M-2"}
    assert got["M-1"]["campusId"] == h["campus"] and got["M-2"]["campusId"] == c2["id"]
    # 7. one campus only
    one = head + f"m9@{TAG}.test,Solo,M-9,C2,P1,B1,A\n"
    assert (await admin.ok("POST", "/imports/students", {"csv": one, "dryRun": False}))["accountsCreated"] == 1
    assert (await admin.get("/students", campusId=c2["id"])).json()["meta"]["total"] == 2
    # a file without the campus column is rejected as a whole
    r = await admin.call(
        "POST", "/imports/students",
        {"csv": f"email,full_name,enrollment_no,program_code,batch_name\nz@{TAG}.test,Z,Z-1,P1,B1\n", "dryRun": True},
    )
    assert r.status_code == 400 and "campus" in r.text
    # 12. tenant B sees none of it
    assert (await admin_b.get("/students")).json()["meta"]["total"] == 0
