"""Sprint 5: idempotent People creates and People CSV exports."""

import asyncio
import uuid
from collections.abc import Callable
from typing import Any

import pytest
from app.db.tenant_context import bind_tenant
from app.modules.crud import export as export_module
from httpx import AsyncClient, Response
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.integration.conftest import TenantData
from tests.integration.test_institution_people import (
    PASSWORD,
    Client,
    admin_of,
    build_hierarchy,
    make_staff,
)

pytestmark = pytest.mark.integration


async def post(admin: Client, path: str, body: dict[str, Any], key: str | None = None) -> Response:
    headers = {**admin.tenant.headers, "Authorization": f"Bearer {admin.token}"}
    if key:
        headers["Idempotency-Key"] = key
    return await admin.api.post(f"/api/v1{path}", json=body, headers=headers)


def bodies(h: dict[str, str]) -> dict[str, tuple[str, dict[str, Any], str]]:
    """path, request body and the list that must contain exactly one new record."""
    u = uuid.uuid4().hex[:8]  # emails are unique platform-wide: every call needs fresh ones
    return {
        "student": (
            "/students",
            {
                "email": f"idem-s-{u}@x.test",
                "fullName": "Idem Student",
                "enrollmentNo": "IDEM-1",
                "campusId": h["campus"],
                "enrollment": {
                    "programId": h["program"],
                    "batchId": h["batch"],
                    "sectionId": h["a"],
                    "academicYearId": h["year"],
                },
            },
            "/students",
        ),
        "staff": (
            "/users",
            {"email": f"idem-u-{u}@x.test", "fullName": "Idem Staff"},
            "/users",
        ),
        "faculty": (
            "/faculty",
            {
                "email": f"idem-f-{u}@x.test",
                "fullName": "Idem Faculty",
                "employeeNo": "IDEM-F",
                "departmentId": h["dept"],
            },
            "/faculty",
        ),
        "trainer": (
            "/trainers",
            {"email": f"idem-t-{u}@x.test", "fullName": "Idem Trainer", "employeeNo": "IDEM-T"},
            "/trainers",
        ),
    }


async def total(admin: Client, path: str, **params: Any) -> int:
    return int((await admin.get(path, **params)).json()["meta"]["total"])


# ----------------------------------------------------------------- idempotency
async def test_people_creates_replay_conflict_and_never_store_the_temporary_password(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    h = await build_hierarchy(admin)

    for kind, (path, body, listing) in bodies(h).items():
        before = await total(admin, listing)
        key = f"people-{kind}"
        first = await post(admin, path, body, key)
        assert first.status_code == 201, f"{kind}: {first.text}"
        assert "idempotent-replayed" not in first.headers
        original = first.json()["data"]
        secret = original.get("temporaryPassword")
        if kind == "student":
            # students get no password back at all: the worker emails it (credential_deliveries)
            assert not secret
        else:
            assert secret  # SMTP is off in tests: shown once to the admin

        again = await post(admin, path, body, key)
        assert again.status_code == 201 and again.headers["idempotent-replayed"] == "true"
        replayed = again.json()["data"]
        assert replayed["id"] == original["id"], kind
        assert replayed.get("temporaryPassword") is None  # never stored, never replayed
        if secret:
            assert secret not in again.text
        assert await total(admin, listing) == before + 1, f"{kind} was created twice"

        # same key, different body -> 409; same key on another endpoint -> 409
        other = {**body, "fullName": "Somebody Else"}
        reused = await post(admin, path, other, key)
        assert reused.status_code == 409, kind
        assert reused.json()["error"]["code"] == "IDEMPOTENCY_KEY_REUSED"
        assert (
            await post(admin, "/campuses", {"code": "ZZ", "name": "Zed"}, key)
        ).status_code == 409

        # a different key is a new request (and hits the normal duplicate-email rule)
        assert (await post(admin, path, body, f"{key}-2")).status_code == 409
        # a malformed key is rejected, not ignored
        assert (await post(admin, path, body, "bad key!")).status_code == 400

    # the stored responses carry no temporary password
    async with app_sessions() as session:
        await bind_tenant(session, t.id)
        stored = (
            await session.execute(text("SELECT response::text FROM idempotency_keys"))
        ).scalars()
        assert not any(
            '"temporaryPassword": "' in s or '"temporaryPassword":"' in s for s in stored
        )


async def test_concurrent_retries_create_one_record(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    h = await build_hierarchy(admin)
    for kind, (path, body, listing) in bodies(h).items():
        before = await total(admin, listing)
        results = await asyncio.gather(*[post(admin, path, body, f"race-{kind}") for _ in range(4)])
        assert [r.status_code for r in results] == [201] * 4, [r.text for r in results]
        assert len({r.json()["data"]["id"] for r in results}) == 1, kind
        assert sum("idempotent-replayed" in r.headers for r in results) == 3
        assert await total(admin, listing) == before + 1, f"{kind}: duplicate created"


async def test_people_idempotency_is_scoped_to_tenant_and_user(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    admin_a, admin_b = await admin_of(api, a), await admin_of(api, b)
    ha, hb = await build_hierarchy(admin_a), await build_hierarchy(admin_b)
    path, body, _ = bodies(ha)["trainer"]
    first = await post(admin_a, path, body, "shared-key")
    assert first.status_code == 201

    # another institution: an independent first use (and never Alpha's stored response)
    other_body = {**body, "email": f"b-{uuid.uuid4().hex[:8]}@x.test"}  # emails are global
    other_tenant = await post(admin_b, path, other_body, "shared-key")
    assert other_tenant.status_code == 201 and "idempotent-replayed" not in other_tenant.headers
    assert other_tenant.json()["data"]["id"] != first.json()["data"]["id"]
    # even with a different body the other institution never sees a 409 caused by Alpha's key
    assert (
        await post(admin_b, path, {**body, "email": "z@x.test", "employeeNo": "Z"}, "k2")
    ).status_code == 201

    # another user of the same institution: independent too
    other_user = await make_staff(admin_a, "institution_admin")
    second = await post(
        other_user, path, {**body, "email": "n@x.test", "employeeNo": "N"}, "shared-key"
    )
    assert second.status_code == 201 and "idempotent-replayed" not in second.headers
    assert hb  # (hierarchy only needed so both tenants are fully set up)


async def test_failed_creates_leave_no_key_behind(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    body = {"email": "dup@x.test", "fullName": "First", "employeeNo": "D1"}
    assert (await post(admin, "/trainers", body)).status_code == 201
    clash = {"email": "dup2@x.test", "fullName": "Second", "employeeNo": "D1"}  # duplicate number
    assert (await post(admin, "/trainers", clash, "fail-1")).status_code == 409
    # fixing the request under the same key now works: the failed attempt stored nothing
    fixed = await post(admin, "/trainers", {**clash, "employeeNo": "D2"}, "fail-1")
    assert fixed.status_code == 201 and "idempotent-replayed" not in fixed.headers


# ----------------------------------------------------------------------- export
async def test_people_exports_filter_audit_and_guard_formulas(
    api: AsyncClient, make_tenant: Callable[..., Any], monkeypatch: pytest.MonkeyPatch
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
    await admin.ok(
        "POST",
        "/students",
        {
            "email": "csv1@x.test",
            "fullName": '=HYPERLINK("http://evil")',
            "enrollmentNo": "CSV-1",
            "password": PASSWORD,
            "enrollment": enroll,
        },
        status=201,
    )
    await admin.ok(
        "POST",
        "/students",
        {
            "email": "csv2@x.test",
            "fullName": "Plain, Name",
            "enrollmentNo": "CSV-2",
            "password": PASSWORD,
        },
        status=201,
    )
    await admin.ok(
        "POST",
        "/faculty",
        {
            "email": "cf@x.test",
            "fullName": "+Faculty Plus",
            "employeeNo": "CF1",
            "departmentId": h["dept"],
        },
        status=201,
    )
    await admin.ok(
        "POST",
        "/trainers",
        {"email": "ct@x.test", "fullName": "@Trainer At", "employeeNo": "CT1"},
        status=201,
    )

    students = await admin.call("GET", "/students/export")
    assert students.status_code == 200 and students.headers["content-type"].startswith("text/csv")
    assert 'filename="students.csv"' in students.headers["content-disposition"]
    lines = students.text.lstrip("﻿").splitlines()
    assert len(lines) == 3 and {"id", "email", "enrollmentNo", "programName"} <= set(
        lines[0].split(",")
    )
    assert "'=HYPERLINK" in students.text  # formula injection guard
    assert '"Plain, Name"' in students.text
    assert "temporaryPassword" not in students.text and "emailSent" not in students.text

    # same filters as the list
    one = await admin.call("GET", "/students/export", params={"q": "csv2"})
    assert len(one.text.lstrip("﻿").splitlines()) == 2
    by_section = await admin.call("GET", "/students/export", params={"sectionId": h["a"]})
    assert len(by_section.text.lstrip("﻿").splitlines()) == 2 and "csv1@x.test" in by_section.text
    assert (
        await admin.call("GET", "/students/export", params={"sectionId": "nope"})
    ).status_code == 400

    assert "'+Faculty Plus" in (await admin.call("GET", "/faculty/export")).text
    assert "'@Trainer At" in (await admin.call("GET", "/trainers/export")).text
    staff = await admin.call("GET", "/users/export")
    assert staff.status_code == 200 and "roles" in staff.text.splitlines()[0]
    assert (
        "Institution Admin" in staff.text
        or "institution_admin" in staff.text.lower()
        or "(" in staff.text
    )

    # every export is audited, with the row count and filters
    for action, rows in (
        ("people.student.exported", {1, 2}),
        ("people.faculty.exported", {1}),
        ("people.trainer.exported", {1}),
        ("people.user.exported", None),
    ):
        events = (await admin.get("/institution/audit", action=action)).json()
        assert events["meta"]["total"] >= 1, action
        if rows is not None:
            assert {e["metadata"]["rows"] for e in events["data"]} <= rows

    # the 5,000-row cap (lowered here) truncates and says so
    monkeypatch.setattr(export_module, "MAX_EXPORT_ROWS", 1)
    capped = await admin.call("GET", "/students/export")
    assert capped.headers["x-export-truncated"] == "true"
    assert len(capped.text.lstrip("﻿").splitlines()) == 2


async def test_people_exports_need_data_export_and_the_list_permission(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    h = await build_hierarchy(admin)

    auditor = await make_staff(admin, "auditor")  # reads everything, may not export
    registrar = await make_staff(admin, "academic_admin")  # holds data.export
    faculty = await make_staff(admin, "faculty", "section", h["a"])  # reads students, no export
    head = await make_staff(admin, "training_head")  # reads trainers, no export

    for path in ("/students/export", "/faculty/export", "/trainers/export", "/users/export"):
        assert (await auditor.call("GET", path)).status_code == 403, path
        assert (await faculty.call("GET", path)).status_code == 403, path
        assert (await head.call("GET", path)).status_code == 403, path
    assert (await auditor.get("/students")).status_code == 200  # reading alone is not enough
    assert (await registrar.call("GET", "/students/export")).status_code == 200
    assert (await registrar.call("GET", "/faculty/export")).status_code == 200
    # an unauthenticated caller gets nothing
    anonymous = await api.get("/api/v1/students/export", headers=t.headers)
    assert anonymous.status_code == 401
    # "export" is a route of its own, never read as an id
    assert (await admin.call("GET", "/students/export")).status_code == 200
