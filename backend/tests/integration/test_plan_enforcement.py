"""Plan enforcement (Phase 4) through the real API: refusals, limits and the always-open routes."""

from collections.abc import AsyncIterator
from typing import Any

import pytest
from httpx import AsyncClient

from tests.integration.conftest import running_app
from tests.integration.test_console_link import (
    BASE,
    KEY,
    accept,
    add_campus,
    admin_token,
    create,
)
from tests.integration.test_entitlements import put, snapshot


@pytest.fixture
async def console() -> AsyncIterator[AsyncClient]:
    async with running_app(platform_service_key=KEY) as (_app, client):
        client.headers["Authorization"] = f"Bearer {KEY}"
        yield client


async def institution(console: AsyncClient) -> tuple[dict[str, Any], dict[str, str]]:
    created = await create(console, limit=5)
    org, invitation = created["organization"], created["invitation"]
    await accept(console, org["slug"], invitation["token"])
    token = await admin_token(console, org["slug"], invitation["email"])
    return org, {"X-Tenant-Slug": org["slug"], "Authorization": f"Bearer {token}"}


def enforcing(version: int, **over: Any) -> dict[str, Any]:
    body = snapshot(version, missing=("rich_media",))
    body["mode"] = "enforce"
    body.update(over)
    return body


async def test_enforce_mode_is_accepted_and_an_unknown_mode_is_not(console: AsyncClient) -> None:
    org, _headers = await institution(console)
    assert (await put(console, org["id"], enforcing(1))).status_code == 200
    stored = (await console.get(f"{BASE}/organizations/{org['id']}/entitlements")).json()
    assert stored["entitlements"]["mode"] == "enforce"
    bad = enforcing(2)
    bad["mode"] = "sometimes"
    assert (await put(console, org["id"], bad)).status_code == 400


async def test_a_feature_not_in_the_plan_is_hidden_and_included_ones_work(
    console: AsyncClient,
) -> None:
    org, headers = await institution(console)
    await put(console, org["id"], enforcing(1))
    assert (await console.get("/api/v1/campuses", headers=headers)).status_code == 200
    assert (await console.get("/api/v1/programs", headers=headers)).status_code == 200
    me = (await console.get("/api/v1/auth/me", headers=headers)).json()["data"]
    assert me["entitlements"]["featureAccess"] == {"rich_media": "hidden"}


async def test_restricted_makes_features_read_only_or_hidden_but_keeps_sign_in_and_core(
    console: AsyncClient,
) -> None:
    org, headers = await institution(console)
    snap = enforcing(1, term_end="2020-01-01T00:00:00+00:00", grace_seconds=0)
    snap["features"]["academic_structure"]["staff"] = "view_only"
    snap["features"]["people_management"]["staff"] = "hidden"
    snap["features"]["core"]["staff"] = "hidden"  # core can never be hidden
    await put(console, org["id"], snap)

    assert (await console.get("/api/v1/programs", headers=headers)).status_code == 200
    write = await console.post("/api/v1/programs", headers=headers, json={})
    assert write.status_code == 403 and write.json()["error"]["code"] == "PLAN_READ_ONLY"
    hidden = await console.get("/api/v1/students", headers=headers)
    assert hidden.status_code == 403
    assert hidden.json()["error"]["code"] == "PLAN_FEATURE_UNAVAILABLE"
    assert "plan" in hidden.json()["error"]["message"].lower()  # staff are told why
    assert (await console.get("/api/v1/campuses", headers=headers)).status_code == 200
    me = await console.get("/api/v1/auth/me", headers=headers)  # never blocked
    assert me.status_code == 200
    assert me.json()["data"]["entitlements"]["state"] == "restricted"


async def test_enforcement_off_blocks_nothing_even_when_restricted(console: AsyncClient) -> None:
    org, headers = await institution(console)
    snap = enforcing(1, term_end="2020-01-01T00:00:00+00:00", grace_seconds=0)
    snap["mode"] = "report_only"
    await put(console, org["id"], snap)
    assert (await console.get("/api/v1/students", headers=headers)).status_code == 200
    me = (await console.get("/api/v1/auth/me", headers=headers)).json()["data"]
    assert me["entitlements"]["featureAccess"] == {}


async def test_campus_limit_blocks_only_new_campuses(console: AsyncClient) -> None:
    org, headers = await institution(console)
    token = headers["Authorization"].removeprefix("Bearer ")
    snap = enforcing(1)
    snap["limits"] = {"max_campuses": 1}
    await put(console, org["id"], snap)
    first = await add_campus(console, org["slug"], token, "C1")
    assert first.status_code == 201, first.text
    second = await add_campus(console, org["slug"], token, "C2")
    assert second.status_code == 402, second.text
    assert second.json()["error"]["code"] == "PLAN_LIMIT_REACHED"
    # the existing campus is untouched and still readable
    assert (await console.get("/api/v1/campuses", headers=headers)).status_code == 200
    # without enforcement the same limit blocks nothing
    off = enforcing(2)
    off["mode"] = "report_only"
    off["limits"] = {"max_campuses": 1}
    await put(console, org["id"], off)
    assert (await add_campus(console, org["slug"], token, "C3")).status_code == 201
