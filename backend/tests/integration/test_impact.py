"""Dependency/impact previews and the backend guards that share their calculation."""

import asyncio
import uuid
from collections.abc import Callable
from typing import Any

import pytest
from httpx import AsyncClient

from tests.integration.conftest import TenantData
from tests.integration.test_institution_people import Client, admin_of, build_hierarchy

pytestmark = pytest.mark.integration


def by_label(deps: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {i["label"]: i for i in deps["items"]}


async def denied(
    admin: Client, entity_type: str, entity_id: str, action: str
) -> list[dict[str, Any]]:
    events = (
        await admin.get(
            "/institution/audit", entityType=entity_type, entityId=entity_id, pageSize=50
        )
    ).json()["data"]
    return [e for e in events if e["action"] == f"institution.{entity_type}.{action}_denied"]


async def enroll(
    admin: Client, h: dict[str, str], tag: str, semester_id: str | None = None
) -> None:
    email = f"{tag}.{uuid.uuid4().hex[:8]}@impact.test"  # user emails are unique across tenants
    enrollment: dict[str, Any] = {
        "programId": h["program"],
        "batchId": h["batch"],
        "academicYearId": h["year"],
    }
    if semester_id:
        enrollment["semesterId"] = semester_id
    await admin.ok(
        "POST",
        "/students",
        {
            "email": email,
            "fullName": "Impact Student",
            "enrollmentNo": tag + uuid.uuid4().hex[:6],
            "enrollment": enrollment,
        },
        status=201,
    )


# ------------------------------------------------------------------- campus
async def test_campus_deactivation_counts_programs_offered_there_and_never_edits_them(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    h = await build_hierarchy(admin)  # primary campus with department, program, batch
    other = await admin.ok("POST", "/campuses", {"code": "REMOTE", "name": "Remote"}, status=201)
    btech = next(
        q
        for q in (await admin.get("/qualifications", pageSize=200)).json()["data"]
        if q["code"] == "BTECH"
    )
    # a program whose department is on the first campus but which is also offered at REMOTE
    shared = await admin.ok(
        "POST",
        "/programs",
        {
            "departmentId": h["dept"],
            "code": "SHARED",
            "name": "Shared",
            "qualificationId": btech["id"],
            "campusIds": [h["campus"], other["id"]],
            "defaultCampusId": other["id"],
        },
        status=201,
    )
    await admin.ok(
        "POST",
        "/calendar-events",
        {
            "title": "Remote open day",
            "startDate": "2030-01-01",
            "endDate": "2030-01-01",
            "campusId": other["id"],
        },
        status=201,
    )

    deps = await admin.ok("GET", f"/campuses/{other['id']}/dependents")
    rows = by_label(deps)
    assert (
        rows["active programs"]["count"] == 1 and rows["active programs"]["severity"] == "blocker"
    )
    assert rows["active calendar events for this campus"]["severity"] == "warning"
    assert rows["active departments"]["count"] == 0
    assert deps["blockingTotal"] == 1 and deps["total"] == 2

    refused = await admin.call("POST", f"/campuses/{other['id']}/deactivate")
    assert refused.status_code == 409 and refused.json()["error"]["code"] == "HAS_ACTIVE_DEPENDENTS"
    assert "1 active programs" in refused.json()["error"]["message"]

    # nothing was changed: still active, still offered, still the default campus
    assert (await admin.ok("GET", f"/campuses/{other['id']}"))["status"] == "active"
    offered = await admin.ok("GET", f"/programs/{shared['id']}/campuses")
    assert {r["campusId"]: r["status"] for r in offered}[other["id"]] == "active"
    assert (await admin.ok("GET", f"/programs/{shared['id']}"))["defaultCampusId"] == other["id"]

    # the refusal is audited with actor, record, reason and blockers
    (event,) = await denied(admin, "campus", other["id"], "deactivate")
    assert event["actorName"].startswith("Admin") and event["entityId"] == other["id"]
    assert event["metadata"]["code"] == "HAS_ACTIVE_DEPENDENTS"
    assert event["metadata"]["blockers"] == [{"label": "active programs", "count": 1}]

    # once the program no longer uses the campus, only the warning remains and it does not block
    await admin.ok(
        "PUT",
        f"/programs/{shared['id']}/campuses",
        {"campusIds": [h["campus"]], "defaultCampusId": h["campus"]},
    )
    done = await admin.ok("POST", f"/campuses/{other['id']}/deactivate")
    assert done["status"] == "inactive"
    events = (await admin.get("/calendar-events", campusId=other["id"])).json()["data"]
    assert [e["status"] for e in events] == ["active"]  # dependents are never touched


async def test_department_and_program_previews_match_their_guards(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    h = await build_hierarchy(admin)

    # program: the preview and the guard agree (batches and enrollments both block)
    await enroll(admin, h, "p1")
    deps = await admin.ok("GET", f"/programs/{h['program']}/dependents")
    rows = by_label(deps)
    assert (
        rows["active batches"]["severity"]
        == rows["active student enrollments"]["severity"]
        == "blocker"
    )
    assert (
        deps["blockingTotal"] == 2 and deps["blockingTotal"] == rows["active batches"]["count"] + 1
    )
    refused = await admin.call("POST", f"/programs/{h['program']}/deactivate")
    assert (
        refused.status_code == 409
        and "active student enrollments" in refused.json()["error"]["message"]
    )
    assert len(await denied(admin, "program", h["program"], "deactivate")) == 1

    # department: blockers refuse; a calendar event is only a warning
    deps = await admin.ok("GET", f"/departments/{h['dept']}/dependents")
    rows = by_label(deps)
    assert rows["active programs"]["severity"] == "blocker"
    assert rows["active calendar events for this department"]["severity"] == "warning"
    assert (await admin.call("POST", f"/departments/{h['dept']}/deactivate")).status_code == 409
    empty = await admin.ok(
        "POST",
        "/departments",
        {"campusId": h["campus"], "code": "EMPTY", "name": "Empty Dept"},
        status=201,
    )
    await admin.ok(
        "POST",
        "/calendar-events",
        {
            "title": "Dept day",
            "startDate": "2030-02-01",
            "endDate": "2030-02-01",
            "departmentId": empty["id"],
        },
        status=201,
    )
    assert (await admin.ok("GET", f"/departments/{empty['id']}/dependents"))["blockingTotal"] == 0
    assert (await admin.ok("POST", f"/departments/{empty['id']}/deactivate"))[
        "status"
    ] == "inactive"


# ------------------------------------------------------------- qualification
async def test_qualification_preview_blocks_and_is_audited(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    h = await build_hierarchy(admin)
    program = await admin.ok("GET", f"/programs/{h['program']}")
    deps = await admin.ok("GET", f"/qualifications/{program['qualificationId']}/dependents")
    assert by_label(deps)["active programs"] == {
        "label": "active programs",
        "count": 1,
        "severity": "blocker",
        "note": None,
    }
    refused = await admin.call("POST", f"/qualifications/{program['qualificationId']}/deactivate")
    assert refused.status_code == 409
    assert len(await denied(admin, "qualification", program["qualificationId"], "deactivate")) == 1


# ------------------------------------------------------------ academic year
async def test_year_close_blocks_on_open_semesters_and_only_warns_about_the_rest(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    h = await build_hierarchy(admin)  # draft year with an active batch
    await admin.ok("POST", f"/academic-years/{h['year']}/schedule")
    await admin.ok("POST", f"/academic-years/{h['year']}/activate")
    sem = await admin.ok(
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
    await enroll(admin, h, "y1", sem["id"])

    deps = await admin.ok("GET", f"/academic-years/{h['year']}/dependents")
    rows = by_label(deps)
    assert rows["open semesters"] == {
        "label": "open semesters",
        "count": 1,
        "severity": "blocker",
        "note": None,
    }
    assert (
        rows["active batches"]["severity"]
        == rows["active student enrollments"]["severity"]
        == "warning"
    )
    assert deps["blockingTotal"] == 1

    refused = await admin.call("POST", f"/academic-years/{h['year']}/close")
    assert refused.status_code == 409 and refused.json()["error"]["code"] == "HAS_OPEN_DEPENDENTS"
    (event,) = await denied(admin, "academic_year", h["year"], "close")
    assert event["metadata"]["blockers"] == [{"label": "open semesters", "count": 1}]
    assert (await admin.ok("GET", f"/academic-years/{h['year']}"))["status"] == "active"

    # invalid moves are audited as refusals too
    assert (await admin.call("POST", f"/academic-years/{h['year']}/schedule")).status_code == 409
    assert len(await denied(admin, "academic_year", h["year"], "schedule")) == 1

    # with the semester closed the year closes; batches and enrollments are left exactly as they were
    await admin.ok("POST", f"/semesters/{sem['id']}/close")
    deps = await admin.ok("GET", f"/academic-years/{h['year']}/dependents")
    assert deps["blockingTotal"] == 0 and deps["total"] >= 2
    assert (await admin.ok("POST", f"/academic-years/{h['year']}/close"))["status"] == "closed"
    batches = (await admin.get("/batches")).json()["data"]
    assert [b["status"] for b in batches] == ["active"]
    assert (await admin.get("/students")).json()["meta"]["total"] == 1


# ----------------------------------------------------------------- semester
async def test_semester_date_change_previews_enrollments_before_confirmation(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    h = await build_hierarchy(admin)
    sem = await admin.ok(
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
    empty = await admin.ok("GET", f"/semesters/{sem['id']}/dependents")
    assert empty["requiresConfirmation"] is False and empty["blockingTotal"] == 0

    await enroll(admin, h, "s1", sem["id"])
    deps = await admin.ok("GET", f"/semesters/{sem['id']}/dependents")
    assert deps["items"][0]["severity"] == "confirm" and deps["items"][0]["count"] == 1
    assert deps["requiresConfirmation"] is True and deps["blockingTotal"] == 0

    refused = await admin.call("PATCH", f"/semesters/{sem['id']}", {"endDate": "2025-11-20"})
    assert (
        refused.status_code == 409
        and refused.json()["error"]["code"] == "IMPACT_CONFIRMATION_REQUIRED"
    )
    assert (await admin.ok("GET", f"/semesters/{sem['id']}"))[
        "endDate"
    ] == "2025-11-30"  # unchanged
    ok = await admin.ok(
        "PATCH", f"/semesters/{sem['id']}", {"endDate": "2025-11-20", "confirmImpact": True}
    )
    assert ok["endDate"] == "2025-11-20"
    assert (await admin.get("/students")).json()["meta"]["total"] == 1  # enrollments untouched


# ----------------------------------------------------- program-campus removal
async def test_program_campus_removal_preview_guard_and_explicit_default(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    h = await build_hierarchy(admin)
    second = await admin.ok("POST", "/campuses", {"code": "C2", "name": "Campus 2"}, status=201)
    url = f"/programs/{h['program']}/campuses"
    both = {"campusIds": [h["campus"], second["id"]], "defaultCampusId": h["campus"]}
    await admin.ok("PUT", url, both)

    # nothing removed -> nothing to report
    preview = await admin.ok("POST", f"{url}/preview", both)
    assert preview["blockingTotal"] == 0 and preview["removed"] == []

    # removing the default campus needs an explicit replacement
    drop_default = {"campusIds": [second["id"]]}
    preview = await admin.ok("POST", f"{url}/preview", drop_default)
    assert preview["removed"] == [h["campus"]]
    assert by_label(preview)["default campus"]["count"] == 1
    refused = await admin.call("PUT", url, drop_default)
    assert (
        refused.status_code == 409
        and "default campus" in refused.json()["error"]["message"].lower()
    )
    rows = await admin.ok("GET", url)
    assert {r["campusId"]: r["status"] for r in rows} == {
        h["campus"]: "active",
        second["id"]: "active",
    }
    assert (
        next(r for r in rows if r["isDefault"])["campusId"] == h["campus"]
    )  # nothing moved silently
    # the program's batch runs at that campus, so it is closed first (reopened afterwards)
    blocked = await admin.call("PUT", url, {**drop_default, "defaultCampusId": second["id"]})
    assert blocked.status_code == 409 and blocked.json()["error"]["code"] == "HAS_ACTIVE_DEPENDENTS"
    await admin.ok("POST", f"/batches/{h['batch']}/close")
    chosen = await admin.ok("PUT", url, {**drop_default, "defaultCampusId": second["id"]})
    assert next(r for r in chosen if r["isDefault"])["campusId"] == second["id"]
    await admin.ok(
        "PUT", url, {"campusIds": [h["campus"], second["id"]], "defaultCampusId": second["id"]}
    )
    await admin.ok("POST", f"/batches/{h['batch']}/reopen", {"reason": "test"})

    # an active batch at the removed campus (and the students in it) blocks removing that campus
    await enroll(admin, h, "r1")
    removal = {"campusIds": [second["id"]], "defaultCampusId": second["id"]}
    preview = await admin.ok("POST", f"{url}/preview", removal)
    batches_row = by_label(preview)["active batches of this program at the removed campuses"]
    row = by_label(preview)["active student enrollments in those batches"]
    assert batches_row["count"] == 1 and batches_row["severity"] == "blocker"
    assert row["count"] == 1 and row["severity"] == "blocker" and preview["blockingTotal"] == 2
    refused = await admin.call("PUT", url, removal)
    assert refused.status_code == 409 and refused.json()["error"]["code"] == "HAS_ACTIVE_DEPENDENTS"
    events = await denied(admin, "program", h["program"], "campuses_update")
    assert len(events) == 3  # missing default, the batch at the campus, then this one
    event = events[0]  # newest first
    assert event["metadata"]["blockers"] == [
        {"label": "active batches of this program at the removed campuses", "count": 1},
        {"label": "active student enrollments in those batches", "count": 1},
    ]
    assert {r["status"] for r in await admin.ok("GET", url)} == {"active"}  # unchanged

    # adding campuses is never blocked
    third = await admin.ok("POST", "/campuses", {"code": "C3", "name": "Campus 3"}, status=201)
    assert (
        await admin.call(
            "PUT",
            url,
            {
                "campusIds": [h["campus"], second["id"], third["id"]],
                "defaultCampusId": second["id"],
            },
        )
    ).status_code == 200


# --------------------------------------------------------------- concurrency
async def test_concurrent_child_creation_and_campus_deactivation_never_leave_orphans(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    await admin.ok(
        "POST", "/campuses", {"code": "KEEP", "name": "Keep"}, status=201
    )  # stays primary
    for i in range(6):
        campus = await admin.ok(
            "POST", "/campuses", {"code": f"R{i}", "name": f"Race {i}"}, status=201
        )
        create, deactivate = await asyncio.gather(
            admin.call(
                "POST",
                "/departments",
                {"campusId": campus["id"], "code": f"RD{i}", "name": f"Race Dept {i}"},
            ),
            admin.call("POST", f"/campuses/{campus['id']}/deactivate"),
        )
        assert create.status_code in (201, 409) and deactivate.status_code in (200, 409)
        status = (await admin.ok("GET", f"/campuses/{campus['id']}"))["status"]
        depts = (await admin.get("/departments", campusId=campus["id"], status="active")).json()[
            "data"
        ]
        assert not (status == "inactive" and depts), (i, create.status_code, deactivate.status_code)


async def test_denied_attempt_leaves_no_partial_change(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    h = await build_hierarchy(admin)
    before = await admin.ok("GET", f"/campuses/{h['campus']}")
    assert (await admin.call("POST", f"/campuses/{h['campus']}/deactivate")).status_code == 409
    after = await admin.ok("GET", f"/campuses/{h['campus']}")
    assert after == before  # version, flags and timestamps unchanged


async def test_denial_entries_are_filterable_isolated_and_permissioned(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    from tests.integration.conftest import access_token
    from tests.integration.test_institution_people import make_staff

    t: TenantData = await make_tenant()
    other: TenantData = await make_tenant()
    admin, other_admin = await admin_of(api, t), await admin_of(api, other)
    h = await build_hierarchy(admin)
    await build_hierarchy(other_admin)
    assert (await admin.call("POST", f"/campuses/{h['campus']}/deactivate")).status_code == 409
    assert (await admin.call("POST", f"/departments/{h['dept']}/deactivate")).status_code == 409

    rows = (
        await admin.get("/institution/audit", action="institution.campus.deactivate_denied")
    ).json()["data"]
    assert len(rows) == 1
    event = rows[0]
    assert event["entityType"] == "campus" and event["entityId"] == h["campus"]
    assert event["occurredAt"] and event["correlationId"] and event["actorName"]
    assert event["metadata"]["reason"] and event["metadata"]["code"] == "HAS_ACTIVE_DEPENDENTS"
    assert {b["label"] for b in event["metadata"]["blockers"]} >= {"active departments"}
    # the refused request changed nothing besides the audit row
    campus = await admin.ok("GET", f"/campuses/{h['campus']}")
    assert campus["status"] == "active" and campus["version"] == 1

    # another institution never sees these entries; auditors can; faculty cannot
    assert (
        await other_admin.get("/institution/audit", action="institution.campus.deactivate_denied")
    ).json()["meta"]["total"] == 0
    auditor = await make_staff(admin, "auditor")
    assert (await auditor.get("/institution/audit", action="institution.")).json()["meta"][
        "total"
    ] >= 2
    faculty = Client(api, t, await access_token(api, t, "faculty"))
    assert (await faculty.get("/institution/audit")).status_code == 403
