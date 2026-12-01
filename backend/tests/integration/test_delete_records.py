"""Permanent delete for institution records: allowed only when nothing uses the record.

(Written together with the feature; run it with the rest of the integration suite.)
"""

from collections.abc import Callable
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.integration.conftest import TenantData
from tests.integration.test_institution_people import admin_of, build_hierarchy

pytestmark = pytest.mark.integration


async def test_unused_records_can_be_deleted_and_used_ones_are_protected(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    h = await build_hierarchy(admin)

    # a record that other records use is refused, and nothing changes
    for resource, key in (("campuses", "campus"), ("programs", "program"), ("batches", "batch")):
        refused = await admin.call("DELETE", f"/{resource}/{h[key]}")
        assert refused.status_code == 409 and refused.json()["error"]["code"] == "IN_USE", resource
        assert (await admin.call("GET", f"/{resource}/{h[key]}")).status_code == 200

    # an unused record is removed for good, with an audit trail
    spare = await admin.ok(
        "POST", "/campuses", {"code": "SPARE", "name": "Spare Campus", "city": "Pune"}, status=201
    )
    assert (await admin.call("DELETE", f"/campuses/{spare['id']}")).status_code == 204
    assert (await admin.call("GET", f"/campuses/{spare['id']}")).status_code == 404
    again = await admin.call("DELETE", f"/campuses/{spare['id']}")
    assert again.status_code == 404
    events = (
        await admin.get("/institution/audit", pageSize=50, action="institution.campus.deleted")
    ).json()["data"]
    assert any(e["entityId"] == spare["id"] for e in events)

    # an unused qualification can be deleted too
    qualification = await admin.ok(
        "POST",
        "/qualifications",
        {"code": "TMP", "name": "Temp Award", "level": "diploma"},
        status=201,
    )
    assert (await admin.call("DELETE", f"/qualifications/{qualification['id']}")).status_code == 204


async def test_delete_is_tenant_isolated(api: AsyncClient, make_tenant: Callable[..., Any]) -> None:
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    admin_a, admin_b = await admin_of(api, a), await admin_of(api, b)
    campus = await admin_a.ok(
        "POST", "/campuses", {"code": "ONLYA", "name": "Only A", "city": "Pune"}, status=201
    )
    assert (await admin_b.call("DELETE", f"/campuses/{campus['id']}")).status_code == 404
    assert (await admin_a.call("GET", f"/campuses/{campus['id']}")).status_code == 200


async def test_runtime_role_can_delete_only_the_records_the_feature_deletes(
    app_sessions: async_sessionmaker[AsyncSession],
) -> None:
    """Least privilege (migration 0011a): DELETE on exactly the nine deletable institution tables
    and program_campuses; people, identity, audit and LMS-history tables stay without it."""
    deletable = {
        "campuses", "departments", "qualifications", "programs", "academic_years",
        "semesters", "batches", "sections", "calendar_events", "program_campuses",
    }  # fmt: skip
    protected = {
        "users", "user_credentials", "student_profiles",
        "student_enrollments", "faculty_profiles", "trainer_profiles", "staff_profiles",
        "audit_events", "institutions", "tenants", "outbox_events",
    }  # fmt: skip
    async with app_sessions() as session:
        for table in sorted(deletable | protected):
            has = (
                await session.execute(
                    text("SELECT has_table_privilege('lms_app', :t, 'DELETE')"), {"t": table}
                )
            ).scalar_one()
            assert has is (table in deletable), table
