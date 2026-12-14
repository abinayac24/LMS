"""Plan entitlements (Phase 1): the snapshot the console pushes, and the REPORT-ONLY gate.

Nothing is ever refused in this phase: a feature missing from the plan is only counted.
"""

from collections.abc import AsyncIterator
from typing import Any

import pytest
from app.db.tenant_context import bind_tenant
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.integration.conftest import running_app
from tests.integration.test_console_link import (
    BASE,
    KEY,
    accept,
    admin_token,
    create,
)


@pytest.fixture
async def console() -> AsyncIterator[AsyncClient]:
    async with running_app(platform_service_key=KEY) as (_app, client):
        client.headers["Authorization"] = f"Bearer {KEY}"
        yield client


def snapshot(version: int = 1, *, missing: tuple[str, ...] = ()) -> dict[str, Any]:
    names = ("core", "academic_structure", "people_management", "lms_courses", "rich_media")
    return {
        "plan_code": "starter",
        "plan_name": "Starter",
        "subscription_status": "active",
        "features": {
            n: {"included": n not in missing, "staff": "view_only", "student": "view_only"}
            for n in names
        },
        "limits": {"max_campuses": 1, "max_students": 500, "storage_gb": None},
        "term_end": "2030-01-01T00:00:00+00:00",
        "grace_seconds": 7200,
        "export_when_restricted": True,
        "mode": "report_only",
        "version": version,
    }


async def put(console: AsyncClient, org_id: str, body: dict[str, Any]) -> Any:
    return await console.put(f"{BASE}/organizations/{org_id}/entitlements", json=body)


async def test_push_then_read_the_snapshot(console: AsyncClient) -> None:
    org = (await create(console))["organization"]
    empty = await console.get(f"{BASE}/organizations/{org['id']}/entitlements")
    assert empty.status_code == 200 and empty.json()["entitlements"] is None

    pushed = await put(console, org["id"], snapshot(10))
    assert pushed.status_code == 200, pushed.text
    assert pushed.json()["applied"] is True
    stored = pushed.json()["entitlements"]
    assert stored["plan_code"] == "starter" and stored["mode"] == "report_only"
    assert stored["limits"]["max_campuses"] == 1 and stored["limits"]["storage_gb"] is None
    assert stored["grace_seconds"] == 7200 and stored["version"] == 10

    read = await console.get(f"{BASE}/organizations/{org['id']}/entitlements")
    assert read.json()["entitlements"]["plan_name"] == "Starter"


async def test_an_older_push_never_undoes_a_newer_one(console: AsyncClient) -> None:
    org = (await create(console))["organization"]
    await put(console, org["id"], snapshot(20))
    late = snapshot(5)
    late["plan_name"] = "Old name"
    result = await put(console, org["id"], late)
    assert result.status_code == 200 and result.json()["applied"] is False
    assert result.json()["entitlements"]["plan_name"] == "Starter"
    newer = snapshot(30)
    newer["plan_name"] = "Renamed"
    assert (await put(console, org["id"], newer)).json()["applied"] is True


async def test_bad_pushes_are_refused(console: AsyncClient) -> None:
    org = (await create(console))["organization"]
    enforce = snapshot()
    enforce["mode"] = "sometimes"  # only report_only and enforce exist
    assert (await put(console, org["id"], enforce)).status_code == 400
    bad_code = snapshot()
    bad_code["plan_code"] = "Bad Code!"
    assert (await put(console, org["id"], bad_code)).status_code == 400
    ghost = "00000000-0000-0000-0000-000000000000"
    assert (await put(console, ghost, snapshot())).status_code == 404
    unauthenticated = await console.put(
        f"{BASE}/organizations/{org['id']}/entitlements",
        json=snapshot(),
        headers={"Authorization": "Bearer nope"},
    )
    assert unauthenticated.status_code == 401


async def test_report_only_counts_what_a_plan_would_block_and_blocks_nothing(
    console: AsyncClient,
) -> None:
    created = await create(console, limit=2)
    org, invitation = created["organization"], created["invitation"]
    slug = org["slug"]
    await accept(console, slug, invitation["token"])
    token = await admin_token(console, slug, invitation["email"])
    headers = {"X-Tenant-Slug": slug, "Authorization": f"Bearer {token}"}

    # A plan WITHOUT academic structure and rich media.
    await put(console, org["id"], snapshot(1, missing=("academic_structure", "rich_media")))

    # Still allowed (report-only): the request succeeds even though the plan lacks the feature.
    programs = await console.get("/api/v1/programs", headers=headers)
    assert programs.status_code == 200, programs.text
    campuses = await console.get("/api/v1/campuses", headers=headers)  # core is included
    assert campuses.status_code == 200

    shadow = (await console.get(f"{BASE}/organizations/{org['id']}/entitlements")).json()["shadow"]
    assert shadow["academic_structure"]["count"] >= 1
    assert "core" not in shadow


async def test_no_plan_means_unrestricted_and_nothing_is_counted(console: AsyncClient) -> None:
    created = await create(console)
    org, invitation = created["organization"], created["invitation"]
    await accept(console, org["slug"], invitation["token"])
    token = await admin_token(console, org["slug"], invitation["email"])
    headers = {"X-Tenant-Slug": org["slug"], "Authorization": f"Bearer {token}"}
    assert (await console.get("/api/v1/programs", headers=headers)).status_code == 200
    shadow = (await console.get(f"{BASE}/organizations/{org['id']}/entitlements")).json()["shadow"]
    assert shadow == {}


async def test_me_shows_the_plan_summary(console: AsyncClient) -> None:
    created = await create(console)
    org, invitation = created["organization"], created["invitation"]
    await accept(console, org["slug"], invitation["token"])
    token = await admin_token(console, org["slug"], invitation["email"])
    headers = {"X-Tenant-Slug": org["slug"], "Authorization": f"Bearer {token}"}
    before = (await console.get("/api/v1/auth/me", headers=headers)).json()["data"]
    assert before["entitlements"] is None

    await put(console, org["id"], snapshot(1, missing=("rich_media",)))
    # the push invalidates the cache, so the very next request sees the plan
    after = (await console.get("/api/v1/auth/me", headers=headers)).json()["data"]
    summary = after["entitlements"]
    assert summary["planName"] == "Starter" and summary["mode"] == "report_only"
    assert summary["features"]["rich_media"] is False and summary["features"]["core"] is True


async def test_an_institution_session_cannot_write_its_own_entitlements(
    console: AsyncClient, app_sessions: async_sessionmaker[AsyncSession]
) -> None:
    import uuid

    org = (await create(console))["organization"]
    await put(console, org["id"], snapshot(1))
    tenant_id = uuid.UUID(org["id"])

    async with app_sessions() as session:
        await bind_tenant(session, tenant_id, None)
        visible = (
            await session.execute(text("SELECT count(*) FROM tenant_entitlements"))
        ).scalar_one()
        assert visible == 1  # it can read its own row
        changed = await session.execute(text("UPDATE tenant_entitlements SET plan_name = 'Hacked'"))
        assert changed.rowcount == 0  # but cannot change it
        await session.rollback()

    async with app_sessions() as session:
        await bind_tenant(session, tenant_id, None)
        with pytest.raises(DBAPIError):
            await session.execute(
                text(
                    "INSERT INTO tenant_entitlements (tenant_id, plan_code, plan_name, source_version)"
                    " VALUES (:t, 'x', 'x', 1) ON CONFLICT (tenant_id) DO UPDATE SET plan_name = 'x'"
                ),
                {"t": tenant_id},
            )
        await session.rollback()
