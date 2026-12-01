"""Sprint 2: qualifications, programs (+campus availability), academic years and semesters."""

from collections.abc import Callable
from typing import Any

import pytest
from httpx import AsyncClient

from tests.integration.conftest import TenantData
from tests.integration.test_institution_people import (
    Client,
    admin_of,
    build_hierarchy,
    make_staff,
)

pytestmark = pytest.mark.integration


async def qualification(admin: Client, code: str) -> dict[str, Any]:
    items = (await admin.get("/qualifications", pageSize=200)).json()["data"]
    return next(q for q in items if q["code"] == code)


# ------------------------------------------------------------ qualifications
async def test_qualification_catalogue_defaults_custom_entries_and_isolation(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    other: TenantData = await make_tenant()
    admin, other_admin = await admin_of(api, t), await admin_of(api, other)

    listed = (await admin.get("/qualifications", pageSize=200)).json()["data"]
    assert len(listed) >= 19 and not any("isDefault" in q for q in listed)
    assert {"B.Tech", "MBA", "MCA", "Ph.D."} <= {q["name"] for q in listed}

    custom = await admin.ok(
        "POST",
        "/qualifications",
        {"code": "bpt", "name": "B.P.T.", "level": "undergraduate"},
        status=201,
    )
    assert (
        custom["code"] == "BPT" and "isDefault" not in custom
    )  # no "default" qualifications exist any more
    assert (
        await admin.call(
            "POST", "/qualifications", {"code": "BPT", "name": "Other", "level": "diploma"}
        )
    ).status_code == 409
    assert (
        await admin.call(
            "POST", "/qualifications", {"code": "X9", "name": "B.Tech", "level": "diploma"}
        )
    ).status_code == 409  # names are unique too
    renamed = await admin.ok(
        "PATCH", f"/qualifications/{custom['id']}", {"name": "Bachelor of Physio"}
    )
    assert renamed["name"] == "Bachelor of Physio" and renamed["version"] == 2

    # the catalogue is per institution
    assert "BPT" not in {
        q["code"] for q in (await other_admin.get("/qualifications", pageSize=200)).json()["data"]
    }
    assert (await other_admin.call("GET", f"/qualifications/{custom['id']}")).status_code == 404

    # a qualification in use cannot be deactivated
    h = await build_hierarchy(admin)
    await admin.ok(
        "POST",
        "/programs",
        {
            "departmentId": h["dept"],
            "code": "PHY",
            "name": "Physio",
            "qualificationId": custom["id"],
        },
        status=201,
    )
    refused = await admin.call("POST", f"/qualifications/{custom['id']}/deactivate")
    assert refused.status_code == 409 and refused.json()["error"]["code"] == "HAS_ACTIVE_DEPENDENTS"

    # only institution-wide admins manage the catalogue; staff may read it
    campus_admin = await make_staff(admin, "campus_admin", "campus", h["campus"])
    assert (await campus_admin.get("/qualifications")).status_code == 200
    assert (
        await campus_admin.call(
            "POST", "/qualifications", {"code": "ZZ", "name": "Zed", "level": "diploma"}
        )
    ).status_code == 403


# ------------------------------------------------------------------ programs
async def test_program_fields_validation_and_campus_availability(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    other: TenantData = await make_tenant()
    admin, other_admin = await admin_of(api, t), await admin_of(api, other)
    h = await build_hierarchy(admin)
    campus2 = await admin.ok("POST", "/campuses", {"code": "C2", "name": "Campus 2"}, status=201)
    foreign = await build_hierarchy(other_admin)
    btech = await qualification(admin, "BTECH")
    mba = await qualification(admin, "MBA")

    created = await admin.ok(
        "POST",
        "/programs",
        {
            "departmentId": h["dept"],
            "code": "cse",
            "name": "Computer Science",
            "qualificationId": btech["id"],
            "durationValue": 4,
            "durationUnit": "years",
            "durationSemesters": 8,
            "deliveryMode": "hybrid",
            "description": "Core CS",
            "effectiveStartDate": "2025-06-01",
            "effectiveEndDate": "2035-05-31",
            "campusIds": [h["campus"], campus2["id"]],
            "defaultCampusId": campus2["id"],
        },
        status=201,
    )
    assert created["qualificationName"] == "B.Tech" and created["degreeLevel"] == "undergraduate"
    assert created["deliveryMode"] == "hybrid" and created["durationValue"] == 4.0
    assert created["campusCount"] == 2 and created["defaultCampusId"] == campus2["id"]
    assert created["version"] == 1 and "Campus 2" in created["campusNames"]

    bad_bodies = [
        {
            "qualificationId": btech["id"],
            "effectiveStartDate": "2025-06-01",
            "effectiveEndDate": "2025-06-01",
        },
        {"qualificationId": btech["id"], "durationValue": 4},  # unit missing
        {"qualificationId": btech["id"], "durationValue": 0, "durationUnit": "years"},
        {"qualificationId": btech["id"], "durationUnit": "decades", "durationValue": 1},
        {"qualificationId": btech["id"], "deliveryMode": "telepathy"},
        {"qualificationId": foreign["program"]},  # another institution's id: unknown here
        {"qualificationId": btech["id"], "campusIds": [foreign["campus"]]},  # cross-tenant campus
        {"qualificationId": btech["id"], "defaultCampusId": foreign["campus"]},
        {"qualificationId": btech["id"], "tenantId": str(other.id)},
    ]
    for i, extra in enumerate(bad_bodies):
        r = await admin.call(
            "POST",
            "/programs",
            {"departmentId": h["dept"], "code": f"B{i}", "name": f"Bad {i}", **extra},
        )
        assert r.status_code == 400, (extra, r.text)

    # omitted qualification: generic award of the degree level (older clients keep working)
    legacy = await admin.ok(
        "POST",
        "/programs",
        {"departmentId": h["dept"], "code": "OLD", "name": "Legacy", "degreeLevel": "postgraduate"},
        status=201,
    )
    assert legacy["qualificationName"] == "Master's degree"
    assert legacy["campusCount"] == 1 and legacy["defaultCampusId"] == h["campus"]  # dept campus

    # edit: qualification change moves the level; default campus must already be offered
    edited = await admin.ok(
        "PATCH",
        f"/programs/{created['id']}",
        {"qualificationId": mba["id"], "deliveryMode": "online", "version": 1},
    )
    assert edited["qualificationName"] == "MBA" and edited["degreeLevel"] == "postgraduate"
    assert edited["version"] == 2
    stale = await admin.call(
        "PATCH", f"/programs/{created['id']}", {"description": "x", "version": 1}
    )
    assert stale.status_code == 409 and stale.json()["error"]["code"] == "STALE_VERSION"
    assert (
        await admin.call("PATCH", f"/programs/{legacy['id']}", {"defaultCampusId": campus2["id"]})
    ).status_code == 400
    assert (
        await admin.call("PATCH", f"/programs/{created['id']}", {"qualificationId": None})
    ).status_code == 400
    assert (
        await admin.call("PATCH", f"/programs/{created['id']}", {"departmentId": h["dept"]})
    ).status_code == 400  # transfers are not a plain edit

    # availability endpoints
    rows = await admin.ok("GET", f"/programs/{legacy['id']}/campuses")
    assert [r["campusId"] for r in rows] == [h["campus"]] and rows[0]["isDefault"] is True
    both = await admin.ok(
        "PUT",
        f"/programs/{legacy['id']}/campuses",
        {"campusIds": [h["campus"], campus2["id"]], "defaultCampusId": campus2["id"]},
    )
    assert {r["campusId"] for r in both if r["status"] == "active"} == {h["campus"], campus2["id"]}
    assert next(r for r in both if r["isDefault"])["campusId"] == campus2["id"]
    only2 = await admin.ok(
        "PUT", f"/programs/{legacy['id']}/campuses", {"campusIds": [campus2["id"]]}
    )
    assert [r["status"] for r in only2 if r["campusId"] == h["campus"]] == ["inactive"]
    for body in (
        {"campusIds": []},
        {"campusIds": [campus2["id"]], "defaultCampusId": h["campus"]},  # default not selected
        {"campusIds": [foreign["campus"]]},
    ):
        assert (
            await admin.call("PUT", f"/programs/{legacy['id']}/campuses", body)
        ).status_code == 400, body
    # re-adding revives the same row instead of duplicating it
    again = await admin.ok(
        "PUT", f"/programs/{legacy['id']}/campuses", {"campusIds": [campus2["id"], h["campus"]]}
    )
    assert len(again) == 2 and all(r["status"] == "active" for r in again)

    # list filters: campus availability, qualification, delivery mode
    at_c2 = (await admin.get("/programs", campusId=campus2["id"])).json()["data"]
    assert {p["code"] for p in at_c2} == {"CSE", "OLD"}
    assert [
        p["code"] for p in (await admin.get("/programs", qualificationId=mba["id"])).json()["data"]
    ] == ["CSE"]
    assert [
        p["code"] for p in (await admin.get("/programs", deliveryMode="online")).json()["data"]
    ] == ["CSE"]
    assert (await admin.get("/programs", campusId="nope")).status_code == 400

    actions = {
        e["action"]
        for e in (await admin.get("/institution/audit", entityType="program", pageSize=50)).json()[
            "data"
        ]
    }
    assert {
        "institution.program.created",
        "institution.program.updated",
        "institution.program.campuses_updated",
    } <= actions


async def test_program_permissions_and_scope(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    h1, h2 = await build_hierarchy(admin, "1"), await build_hierarchy(admin, "2")
    btech = await qualification(admin, "BTECH")
    body = {"code": "NEWP", "name": "New Program", "qualificationId": btech["id"]}

    head = await make_staff(admin, "department_head", "department", h1["dept"])
    made = await head.ok("POST", "/programs", {"departmentId": h1["dept"], **body}, status=201)
    assert (
        await head.call("POST", "/programs", {"departmentId": h2["dept"], **{**body, "code": "N2"}})
    ).status_code == 404
    # compatibility alias: the coarse structure.manage key the role still holds implies it
    assert (await head.call("POST", f"/programs/{made['id']}/deactivate")).status_code == 200
    await admin.ok("POST", f"/programs/{made['id']}/activate")
    # may not widen availability to a campus outside the assignment
    r = await head.call(
        "PUT", f"/programs/{made['id']}/campuses", {"campusIds": [h1["campus"], h2["campus"]]}
    )
    assert r.status_code == 404
    # nor touch another department's program, nor administer years or the catalogue
    other_prog = (await admin.get("/programs", departmentId=h2["dept"])).json()["data"][0]
    assert (
        await head.call(
            "PUT", f"/programs/{other_prog['id']}/campuses", {"campusIds": [h1["campus"]]}
        )
    ).status_code == 404
    year = {"label": "2040", "startDate": "2040-01-01", "endDate": "2040-12-31"}
    assert (await head.call("POST", "/academic-years", year)).status_code == 403

    campus_admin = await make_staff(admin, "campus_admin", "campus", h1["campus"])
    assert (
        await campus_admin.call("POST", f"/programs/{made['id']}/deactivate")
    ).status_code == 200

    auditor = await make_staff(admin, "auditor")
    assert (await auditor.get("/programs")).status_code == 200
    assert (await auditor.get(f"/programs/{made['id']}/campuses")).status_code == 200
    assert (
        await auditor.call("PUT", f"/programs/{made['id']}/campuses", {"campusIds": [h1["campus"]]})
    ).status_code == 403
    assert (
        await auditor.call("PATCH", f"/programs/{made['id']}", {"name": "Nope"})
    ).status_code == 403


# ------------------------------------------------------------- academic years
def year_body(label: str, start: str, end: str, **extra: Any) -> dict[str, Any]:
    return {"label": label, "startDate": start, "endDate": end, **extra}


async def test_academic_year_overlap_lifecycle_and_audit(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    other: TenantData = await make_tenant()
    admin, other_admin = await admin_of(api, t), await admin_of(api, other)

    y1 = await admin.ok(
        "POST", "/academic-years", year_body("2026-27", "2026-06-01", "2027-05-31"), status=201
    )
    assert y1["status"] == "draft" and y1["code"] == "2026-27" and y1["isCurrent"] is False
    assert y1["semesterCount"] == 0 and y1["version"] == 1

    # overlaps are rejected (create and edit); touching ranges are fine
    for start, end in (
        ("2026-01-01", "2026-06-01"),
        ("2027-05-31", "2028-01-01"),
        ("2026-07-01", "2026-08-01"),
    ):
        r = await admin.call("POST", "/academic-years", year_body(f"x{start}", start, end))
        assert r.status_code == 409 and r.json()["error"]["code"] == "ACADEMIC_YEAR_OVERLAP", (
            start,
            r.text,
        )
    y2 = await admin.ok(
        "POST", "/academic-years", year_body("2027-28", "2027-06-01", "2028-05-31"), status=201
    )
    clash = await admin.call("PATCH", f"/academic-years/{y2['id']}", {"startDate": "2027-05-01"})
    assert clash.status_code == 409 and clash.json()["error"]["code"] == "ACADEMIC_YEAR_OVERLAP"
    # another institution may use the same dates
    await other_admin.ok(
        "POST", "/academic-years", year_body("2026-27", "2026-06-01", "2027-05-31"), status=201
    )

    # validation
    for body in (
        year_body("bad", "2026-01-01", "2025-01-01"),
        year_body("same", "2030-01-01", "2030-01-01"),
        year_body("closed", "2031-01-01", "2031-12-31", status="closed"),
        year_body("x", "2031-01-01", "2031-12-31", code="has space"),
        year_body("tenant", "2031-01-01", "2031-12-31", tenantId=str(other.id)),
    ):
        assert (await admin.call("POST", "/academic-years", body)).status_code == 400, body
    dup = await admin.call(
        "POST", "/academic-years", year_body("Other", "2035-01-01", "2035-12-31", code="2026-27")
    )
    assert dup.status_code == 409 and dup.json()["error"]["code"] == "DUPLICATE"

    # lifecycle: draft -> scheduled -> active -> closed; invalid jumps are 409
    yid = y1["id"]
    invalid = await admin.call("POST", f"/academic-years/{yid}/activate")
    assert invalid.status_code == 409 and invalid.json()["error"]["code"] == "INVALID_TRANSITION"
    assert (
        await admin.call("POST", f"/academic-years/{yid}/set-current")
    ).status_code == 409  # not active
    assert (await admin.ok("POST", f"/academic-years/{yid}/schedule"))["status"] == "scheduled"
    assert (await admin.ok("POST", f"/academic-years/{yid}/draft"))["status"] == "draft"
    await admin.ok("POST", f"/academic-years/{yid}/schedule")
    assert (await admin.ok("POST", f"/academic-years/{yid}/activate"))["status"] == "active"
    current = await admin.ok("POST", f"/academic-years/{yid}/set-current")
    assert current["isCurrent"] is True
    assert (await admin.call("POST", f"/academic-years/{yid}/draft")).status_code == 409

    # open semesters block closing; closing clears the current flag and freezes the year
    sem = await admin.ok(
        "POST",
        "/semesters",
        {
            "academicYearId": yid,
            "number": 1,
            "name": "Sem 1",
            "startDate": "2026-06-01",
            "endDate": "2026-11-30",
        },
        status=201,
    )
    blocked = await admin.call("POST", f"/academic-years/{yid}/close")
    assert blocked.status_code == 409 and blocked.json()["error"]["code"] == "HAS_OPEN_DEPENDENTS"
    assert (await admin.ok("GET", f"/academic-years/{yid}"))["semesterCount"] == 1
    await admin.ok("POST", f"/semesters/{sem['id']}/close")
    closed = await admin.ok("POST", f"/academic-years/{yid}/close", {"reason": "Year finished"})
    assert closed["status"] == "closed" and closed["isCurrent"] is False
    assert (
        await admin.call("PATCH", f"/academic-years/{yid}", {"label": "renamed"})
    ).status_code == 409
    assert (
        await admin.call("POST", f"/academic-years/{yid}/schedule")
    ).status_code == 409  # no silent reopen
    assert (await admin.call("POST", f"/academic-years/{yid}/set-current")).status_code == 409

    # reopening needs a reason and is audited
    assert (await admin.call("POST", f"/academic-years/{yid}/reopen", {})).status_code == 400
    reopened = await admin.ok(
        "POST", f"/academic-years/{yid}/reopen", {"reason": "Late corrections"}
    )
    assert reopened["status"] == "active" and reopened["version"] > closed["version"]
    events = (
        await admin.get("/institution/audit", entityType="academic_year", entityId=yid, pageSize=50)
    ).json()["data"]
    reopen = next(e for e in events if e["action"] == "institution.academic_year.reopened")
    assert reopen["metadata"] == {"from": "closed", "to": "active", "reason": "Late corrections"}
    assert {"institution.academic_year.closed", "institution.academic_year.activated"} <= {
        e["action"] for e in events
    }

    # filters, retired generic deactivate route, tenant isolation
    assert [
        y["code"] for y in (await admin.get("/academic-years", status="draft")).json()["data"]
    ] == ["2027-28"]
    assert (await admin.get("/academic-years", status="inactive")).status_code == 400
    assert (await admin.call("POST", f"/academic-years/{yid}/deactivate")).status_code in (404, 405)
    assert (await other_admin.call("GET", f"/academic-years/{yid}")).status_code == 404
    assert (await other_admin.call("POST", f"/academic-years/{yid}/close")).status_code == 404


async def test_academic_year_permissions(api: AsyncClient, make_tenant: Callable[..., Any]) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    year = await admin.ok(
        "POST", "/academic-years", year_body("2026", "2026-01-01", "2026-12-31"), status=201
    )
    academic_admin = await make_staff(admin, "academic_admin")
    assert (await academic_admin.ok("POST", f"/academic-years/{year['id']}/schedule"))[
        "status"
    ] == "scheduled"
    auditor = await make_staff(admin, "auditor")
    assert (await auditor.get("/academic-years")).status_code == 200
    for action in ("activate", "close", "schedule"):
        assert (
            await auditor.call("POST", f"/academic-years/{year['id']}/{action}")
        ).status_code == 403
    h = await build_hierarchy(admin)
    faculty = await make_staff(admin, "department_head", "department", h["dept"])
    assert (await faculty.call("POST", f"/academic-years/{year['id']}/close")).status_code == 403


# ------------------------------------------------------------------ semesters
async def test_semester_windows_overlap_lifecycle_and_impact(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    year = await admin.ok(
        "POST", "/academic-years", year_body("2026-27", "2026-06-01", "2027-05-31"), status=201
    )

    def semester(number: int, start: str, end: str, **extra: Any) -> dict[str, Any]:
        return {
            "academicYearId": year["id"],
            "number": number,
            "name": f"Sem {number}",
            "startDate": start,
            "endDate": end,
            **extra,
        }

    s1 = await admin.ok(
        "POST",
        "/semesters",
        semester(
            1,
            "2026-06-15",
            "2026-11-30",
            registrationStartDate="2026-06-01",
            registrationEndDate="2026-06-14",
            examinationStartDate="2026-11-10",
            examinationEndDate="2026-11-28",
        ),
        status=201,
    )
    assert (
        s1["code"] == "S1"
        and s1["status"] == "draft"
        and s1["registrationStartDate"] == "2026-06-01"
    )
    assert s1["examinationEndDate"] == "2026-11-28" and s1["version"] == 1

    # boundaries, overlap, windows, uniqueness
    cases = [
        (semester(2, "2026-05-01", "2026-09-01"), 400),  # starts before the year
        (semester(2, "2026-12-01", "2027-06-30"), 400),  # ends after the year
        (semester(2, "2026-11-30", "2027-04-30"), 409),  # overlaps Sem 1 (shared day)
        (
            semester(2, "2026-12-01", "2027-04-30", registrationStartDate="2026-11-01"),
            400,
        ),  # half a window
        (
            semester(
                2,
                "2026-12-01",
                "2027-04-30",
                examinationStartDate="2027-04-20",
                examinationEndDate="2027-04-10",
            ),
            400,
        ),
        (
            semester(
                2,
                "2026-12-01",
                "2027-04-30",
                registrationStartDate="2026-01-01",
                registrationEndDate="2026-01-10",
            ),
            400,
        ),
        (semester(1, "2026-12-01", "2027-04-30"), 409),  # sequence number taken
        (semester(2, "2026-12-01", "2027-04-30", code="S1"), 409),  # code taken
        (semester(2, "2027-01-01", "2026-12-01"), 400),
    ]
    for body, expected in cases:
        r = await admin.call("POST", "/semesters", body)
        assert r.status_code == expected, (body, r.status_code, r.text)
    s2 = await admin.ok("POST", "/semesters", semester(2, "2026-12-01", "2027-04-30"), status=201)
    clash = await admin.call("PATCH", f"/semesters/{s2['id']}", {"startDate": "2026-11-15"})
    assert clash.status_code == 409 and clash.json()["error"]["code"] == "SEMESTER_OVERLAP"
    # year dates cannot shrink under existing semesters
    assert (
        await admin.call("PATCH", f"/academic-years/{year['id']}", {"endDate": "2027-03-31"})
    ).status_code == 400

    # lifecycle needs an active year; nothing under a closed year
    assert (
        await admin.call("POST", f"/semesters/{s2['id']}/activate")
    ).status_code == 409  # draft->active
    await admin.ok("POST", f"/semesters/{s2['id']}/schedule")
    refused = await admin.call("POST", f"/semesters/{s2['id']}/activate")
    assert refused.status_code == 409 and "academic year" in refused.json()["error"]["message"]
    await admin.ok("POST", f"/academic-years/{year['id']}/schedule")
    await admin.ok("POST", f"/academic-years/{year['id']}/activate")
    assert (await admin.ok("POST", f"/semesters/{s2['id']}/activate"))["status"] == "active"

    # editing a semester that students are enrolled in needs explicit confirmation
    h = await build_hierarchy(admin)
    await admin.ok(
        "POST",
        "/students",
        {
            "email": "enrolled@x.test",
            "fullName": "Enrolled Student",
            "enrollmentNo": "E1",
            "enrollment": {
                "programId": h["program"],
                "batchId": h["batch"],
                "academicYearId": year["id"],
                "semesterId": s2["id"],
            },
        },
        status=201,
    )
    deps = await admin.ok("GET", f"/semesters/{s2['id']}/dependents")
    assert deps["items"][0]["count"] == 1
    needs = await admin.call("PATCH", f"/semesters/{s2['id']}", {"endDate": "2027-04-20"})
    assert (
        needs.status_code == 409 and needs.json()["error"]["code"] == "IMPACT_CONFIRMATION_REQUIRED"
    )
    moved = await admin.ok(
        "PATCH", f"/semesters/{s2['id']}", {"endDate": "2027-04-20", "confirmImpact": True}
    )
    assert moved["endDate"] == "2027-04-20"
    assert (await admin.ok("PATCH", f"/semesters/{s2['id']}", {"name": "Spring"}))[
        "name"
    ] == "Spring"  # no dates

    # closed semesters are frozen; reopening needs a reason; closed years take no new semesters
    await admin.ok("POST", f"/semesters/{s2['id']}/close")
    assert (
        await admin.call("PATCH", f"/semesters/{s2['id']}", {"name": "Late"})
    ).status_code == 409
    assert (await admin.call("POST", f"/semesters/{s2['id']}/reopen", {})).status_code == 400
    assert (await admin.ok("POST", f"/semesters/{s2['id']}/reopen", {"reason": "Fix"}))[
        "status"
    ] == "active"
    await admin.ok("POST", f"/semesters/{s2['id']}/close")
    await admin.ok("POST", f"/semesters/{s1['id']}/close")
    await admin.ok("POST", f"/academic-years/{year['id']}/close")
    late = await admin.call("POST", "/semesters", semester(3, "2027-05-01", "2027-05-20"))
    assert late.status_code == 409
    assert (
        await admin.call("POST", f"/semesters/{s1['id']}/reopen", {"reason": "x"})
    ).status_code == 409
    assert (await admin.get("/semesters", status="active")).json()["meta"]["total"] == 0
    assert (await admin.get("/semesters", status="draft")).json()["meta"]["total"] == 0
