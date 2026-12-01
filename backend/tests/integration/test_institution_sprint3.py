"""Sprint 3: batches (campus, codes, closing), sections (codes) and calendar events (times,
audience), end to end through the API."""

import uuid
from collections.abc import Callable
from typing import Any

import pytest
from httpx import AsyncClient

from tests.integration.conftest import TenantData, access_token
from tests.integration.test_impact import by_label, denied, enroll
from tests.integration.test_institution_people import (
    Client,
    admin_of,
    build_hierarchy,
    make_staff,
)

pytestmark = pytest.mark.integration


# ------------------------------------------------------------------ batches
async def test_batch_defaults_campus_code_and_rules(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    h = await build_hierarchy(admin)
    batch = await admin.ok("GET", f"/batches/{h['batch']}")
    # defaults: the program's campus, a code from program + name, the year's starting year
    assert batch["campusId"] == h["campus"] and batch["campusName"] == "Campus 1"
    assert batch["batchCode"].startswith("P1-") and batch["admissionYear"] == 2025
    assert batch["departmentId"] == h["dept"] and batch["status"] == "active"

    # a campus where the program is not offered is refused, in the API
    second = await admin.ok("POST", "/campuses", {"code": "C2", "name": "Campus 2"}, status=201)
    body = {"programId": h["program"], "academicYearId": h["year"], "name": "2026"}
    refused = await admin.call("POST", "/batches", {**body, "campusId": second["id"]})
    assert (
        refused.status_code == 400 and refused.json()["error"]["details"][0]["field"] == "campusId"
    )
    await admin.ok(
        "PUT",
        f"/programs/{h['program']}/campuses",
        {"campusIds": [h["campus"], second["id"]], "defaultCampusId": h["campus"]},
    )
    at_second = await admin.ok(
        "POST",
        "/batches",
        {**body, "campusId": second["id"], "batchCode": "p1-c2-26", "expectedGraduationYear": 2030},
        status=201,
    )
    assert at_second["campusId"] == second["id"] and at_second["batchCode"] == "P1-C2-26"
    filtered = (await admin.get("/batches", campusId=second["id"])).json()
    assert [b["id"] for b in filtered["data"]] == [at_second["id"]]
    assert (await admin.get("/batches", graduationYear="2030")).json()["meta"]["total"] == 1

    # codes are unique per tenant; the year range and dates are validated
    dup = await admin.call("POST", "/batches", {**body, "name": "2027", "batchCode": "P1-C2-26"})
    assert dup.status_code == 409
    bad_years = await admin.call(
        "POST",
        "/batches",
        {**body, "name": "2028", "admissionYear": 2028, "expectedGraduationYear": 2026},
    )
    assert bad_years.status_code == 400
    bad_dates = await admin.call(
        "POST",
        "/batches",
        {**body, "name": "2029", "startDate": "2029-06-01", "expectedEndDate": "2029-01-01"},
    )
    assert bad_dates.status_code == 400

    # program and campus are fixed after creation; the version guards concurrent edits
    assert (
        await admin.call("PATCH", f"/batches/{h['batch']}", {"campusId": second["id"]})
    ).status_code == 400
    edited = await admin.ok(
        "PATCH", f"/batches/{h['batch']}", {"expectedGraduationYear": 2029, "version": 1}
    )
    assert edited["version"] == 2
    stale = await admin.call("PATCH", f"/batches/{h['batch']}", {"name": "X", "version": 1})
    assert stale.status_code == 409 and stale.json()["error"]["code"] == "STALE_VERSION"


async def test_batch_close_and_reopen_preserve_sections_and_enrollments(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    h = await build_hierarchy(admin)
    await enroll(admin, h, "b1")

    # there is no deactivate for batches; the preview only warns
    assert (await admin.call("POST", f"/batches/{h['batch']}/deactivate")).status_code in (404, 405)
    deps = await admin.ok("GET", f"/batches/{h['batch']}/dependents")
    assert deps["blockingTotal"] == 0
    assert by_label(deps)["active sections"]["count"] == 2
    assert by_label(deps)["active student enrollments"]["count"] == 1

    closed = await admin.ok("POST", f"/batches/{h['batch']}/close")
    assert closed["status"] == "closed" and closed["sectionCount"] == 2
    assert closed["studentCount"] == 1  # nothing was removed or changed
    sections = (await admin.get("/sections", batchId=h["batch"])).json()["data"]
    assert {s["status"] for s in sections} == {"active"}
    assert (await admin.get("/students")).json()["meta"]["total"] == 1

    # a closed batch is frozen: no edits, no new sections, no new enrollments
    assert (await admin.call("PATCH", f"/batches/{h['batch']}", {"name": "Z"})).status_code == 409
    new_section = await admin.call("POST", "/sections", {"batchId": h["batch"], "name": "C"})
    assert new_section.status_code == 409
    assert (await admin.call("PATCH", f"/sections/{h['a']}", {"capacity": 10})).status_code == 409
    refused = await admin.call(
        "POST",
        "/students",
        {
            "email": f"cl.{uuid.uuid4().hex[:8]}@s3.test",
            "fullName": "Late Student",
            "enrollmentNo": "CL" + uuid.uuid4().hex[:6],
            "enrollment": {
                "programId": h["program"],
                "batchId": h["batch"],
                "academicYearId": h["year"],
            },
        },
    )
    assert refused.status_code == 409
    again = await admin.call("POST", f"/batches/{h['batch']}/close")
    assert again.status_code == 409 and again.json()["error"]["code"] == "INVALID_TRANSITION"
    assert len(await denied(admin, "batch", h["batch"], "close")) == 1

    # reopening needs a reason
    assert (await admin.call("POST", f"/batches/{h['batch']}/reopen")).status_code == 400
    reopened = await admin.ok(
        "POST", f"/batches/{h['batch']}/reopen", {"reason": "Late admissions"}
    )
    assert reopened["status"] == "active"
    actions = {
        e["action"]
        for e in (
            await admin.get("/institution/audit", entityType="batch", entityId=h["batch"])
        ).json()["data"]
    }
    assert {"institution.batch.closed", "institution.batch.reopened"} <= actions


async def test_campus_scoped_admin_closes_only_their_campus_batches(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    h = await build_hierarchy(admin)
    other = await build_hierarchy(admin, "2")
    campus_admin = await make_staff(admin, "campus_admin", "campus", h["campus"])
    assert (
        await campus_admin.call("POST", f"/batches/{other['batch']}/close")
    ).status_code == 404  # outside the assigned campus
    assert (await campus_admin.ok("POST", f"/batches/{h['batch']}/close"))["status"] == "closed"


# ----------------------------------------------------------------- sections
async def test_section_codes_default_and_are_unique_per_batch(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    h = await build_hierarchy(admin)
    sections = (await admin.get("/sections", batchId=h["batch"])).json()["data"]
    assert {s["code"] for s in sections} == {"A", "B"}
    assert sections[0]["batchCode"] and sections[0]["campusId"] == h["campus"]

    made = await admin.ok(
        "POST", "/sections", {"batchId": h["batch"], "name": "Lab 1", "code": "lab-1"}, status=201
    )
    assert made["code"] == "LAB-1" and made["version"] == 1
    dup = await admin.call(
        "POST", "/sections", {"batchId": h["batch"], "name": "Other", "code": "A"}
    )
    assert dup.status_code == 409
    renamed = await admin.ok("PATCH", f"/sections/{made['id']}", {"code": "L1", "version": 1})
    assert renamed["code"] == "L1" and renamed["version"] == 2
    assert (await admin.get("/sections", campusId=h["campus"])).json()["meta"]["total"] == 3


# ----------------------------------------------------------------- calendar
async def test_calendar_timed_events_and_student_audience(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    base = {"title": "Faculty meeting", "eventType": "meeting", "startDate": "2025-09-01"}

    all_day = await admin.ok(
        "POST", "/calendar-events", {**base, "endDate": "2025-09-02"}, status=201
    )
    assert all_day["isAllDay"] is True and all_day["startTime"] is None
    timed = await admin.ok(
        "POST",
        "/calendar-events",
        {
            **base,
            "endDate": "2025-09-01",
            "startTime": "10:00:00",
            "endTime": "11:30:00",
            "visibility": "staff",
        },
        status=201,
    )
    assert timed["isAllDay"] is False and timed["timezone"]  # defaults to the institution's
    assert timed["visibility"] == "staff" and timed["version"] == 1

    # one time without the other, or an end before the start on a one-day event, is refused
    for times in ({"startTime": "10:00:00"}, {"startTime": "11:00:00", "endTime": "10:00:00"}):
        r = await admin.call("POST", "/calendar-events", {**base, "endDate": "2025-09-01", **times})
        assert r.status_code == 400, times
    bad_zone = await admin.call(
        "POST",
        "/calendar-events",
        {
            **base,
            "endDate": "2025-09-01",
            "startTime": "09:00:00",
            "endTime": "10:00:00",
            "timezone": "Nope/Zone",
        },
    )
    assert bad_zone.status_code == 400

    # editing between all-day and timed keeps the record consistent
    edited = await admin.ok(
        "PATCH",
        f"/calendar-events/{all_day['id']}",
        {"startTime": "09:00:00", "endTime": "17:00:00"},
    )
    assert edited["isAllDay"] is False and edited["timezone"]
    back = await admin.ok(
        "PATCH", f"/calendar-events/{all_day['id']}", {"startTime": None, "endTime": None}
    )
    assert back["isAllDay"] is True and back["startTime"] is None

    # students never see staff-only events (lists, filters or direct access)
    student = Client(api, t, await access_token(api, t, "student"))
    seen = {e["id"] for e in (await student.get("/calendar-events")).json()["data"]}
    assert all_day["id"] in seen and timed["id"] not in seen
    assert (await student.get(f"/calendar-events/{timed['id']}")).status_code == 404
    assert (await student.get(f"/calendar-events/{all_day['id']}")).status_code == 200
    staff_only = (await admin.get("/calendar-events", visibility="staff")).json()["data"]
    assert [e["id"] for e in staff_only] == [timed["id"]]
