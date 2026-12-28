"""Permanent delete of a student (Institution Admin only) and the purge of an orphan login."""

from collections.abc import Callable
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.tenant_context import bind_tenant
from tests.integration.conftest import TenantData, access_token
from tests.integration.test_institution_people import Client, admin_of, build_hierarchy

pytestmark = pytest.mark.integration


async def _student(admin: Client, h: dict[str, str], email: str, number: str) -> dict[str, Any]:
    student = await admin.ok(
        "POST",
        "/students",
        {
            "email": email,
            "fullName": "Delete Me",
            "enrollmentNo": number,
            "enrollment": {
                "programId": h["program"],
                "batchId": h["batch"],
                "sectionId": h["a"],
                "academicYearId": h["year"],
            },
        },
        status=201,
    )
    await admin.ok(
        "POST",
        f"/students/{student['id']}/documents",
        {"docType": "other", "title": "Note"},
        status=201,
    )
    return student


async def test_admin_hard_deletes_a_student_and_the_login(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    h = await build_hierarchy(admin)
    student = await _student(admin, h, "gone@del.test", "DEL-1")

    result = await admin.ok("DELETE", f"/students/{student['id']}")
    assert result["deleted"] is True and result["loginRemoved"] is True

    assert (await admin.call("GET", f"/students/{student['id']}")).status_code == 404
    assert student["id"] not in {s["id"] for s in (await admin.get("/students")).json()["data"]}
    again = await admin.call("DELETE", f"/students/{student['id']}")
    assert again.status_code == 404

    events = (
        await admin.get("/institution/audit", pageSize=50, action="people.student.deleted")
    ).json()["data"]
    assert any(e["entityId"] == student["id"] for e in events)

    # the login is gone for good: the same email and student number can be used again
    await _student(admin, h, "gone@del.test", "DEL-1")


async def test_only_institution_admin_may_delete(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    h = await build_hierarchy(admin)
    student = await _student(admin, h, "keep@del.test", "DEL-2")
    faculty = Client(api, t, await access_token(api, t, "faculty"))
    assert (await faculty.call("DELETE", f"/students/{student['id']}")).status_code == 403
    assert (await admin.call("GET", f"/students/{student['id']}")).status_code == 200


async def test_delete_is_tenant_isolated(api: AsyncClient, make_tenant: Callable[..., Any]) -> None:
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    admin_a, admin_b = await admin_of(api, a), await admin_of(api, b)
    h = await build_hierarchy(admin_a)
    student = await _student(admin_a, h, "iso@del.test", "DEL-3")
    assert (await admin_b.call("DELETE", f"/students/{student['id']}")).status_code == 404
    assert (await admin_a.call("GET", f"/students/{student['id']}")).status_code == 200


async def test_login_shared_with_another_institution_is_kept(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    admin = await admin_of(api, a)
    h = await build_hierarchy(admin)
    student = await _student(admin, h, "shared@del.test", "DEL-4")

    async with owner_sessions() as session:
        await bind_tenant(session, b.id)
        await session.execute(
            text(
                "INSERT INTO tenant_memberships (tenant_id, user_id, user_type, status) "
                "VALUES (:t, :u, 'student', 'active')"
            ),
            {"t": b.id, "u": student["userId"]},
        )
        await session.commit()

    result = await admin.ok("DELETE", f"/students/{student['id']}")
    assert result["deleted"] is True and result["loginRemoved"] is False
    assert (await admin.call("GET", f"/students/{student['id']}")).status_code == 404

    async with owner_sessions() as session:
        await bind_tenant(session, b.id)
        kept = (
            await session.execute(
                text("SELECT count(*) FROM users WHERE id = :u"), {"u": student["userId"]}
            )
        ).scalar()
        assert kept == 1
