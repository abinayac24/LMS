"""License suspension and the license block, through the real API.

A suspended license makes STAFF read-only everywhere (also on routes no plan ever gates) while sign-in,
the profile and every read keep working; reactivating restores writes at once. The License KEY never
reaches the LMS: only its status and version.
"""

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

LICENSE_KEY = "AGNO-HGU-ABCD-EFGH"


@pytest.fixture
async def console() -> AsyncIterator[AsyncClient]:
    async with running_app(platform_service_key=KEY) as (_app, client):
        client.headers["Authorization"] = f"Bearer {KEY}"
        yield client


async def institution(console: AsyncClient) -> tuple[dict[str, Any], str, dict[str, str]]:
    created = await create(console, limit=5)
    org, invitation = created["organization"], created["invitation"]
    await accept(console, org["slug"], invitation["token"])
    token = await admin_token(console, org["slug"], invitation["email"])
    return org, token, {"X-Tenant-Slug": org["slug"], "Authorization": f"Bearer {token}"}


def licensed(version: int, status: str) -> dict[str, Any]:
    body = snapshot(version)
    body["mode"] = "enforce"
    body["license"] = {"status": status, "key_version": 1, "state": "active"}
    return body


async def test_the_license_block_is_stored_and_never_carries_the_key(console: AsyncClient) -> None:
    org, _token, _headers = await institution(console)
    pushed = await put(console, org["id"], licensed(1, "active"))
    assert pushed.status_code == 200, pushed.text
    assert pushed.json()["entitlements"]["license"] == {
        "status": "active",
        "key_version": 1,
        "state": "active",
    }
    assert LICENSE_KEY not in pushed.text


async def test_a_suspended_license_makes_staff_read_only_but_not_locked_out(
    console: AsyncClient,
) -> None:
    org, token, headers = await institution(console)
    await put(console, org["id"], licensed(1, "suspended"))

    # Sign-in state, the profile and every read still work.
    me = await console.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["data"]["entitlements"]["licenseSuspended"] is True
    assert (await console.get("/api/v1/campuses", headers=headers)).status_code == 200
    assert (await console.get("/api/v1/institution/settings", headers=headers)).status_code == 200

    # Every write is refused: a gated route (campuses) and an ungated one (institution settings).
    blocked = await add_campus(console, org["slug"], token, "C1")
    assert blocked.status_code == 403, blocked.text
    assert blocked.json()["error"]["code"] == "LICENSE_SUSPENDED"
    settings = await console.patch(
        "/api/v1/institution/settings", headers=headers, json={"items": []}
    )
    assert settings.status_code == 403
    assert settings.json()["error"]["code"] == "LICENSE_SUSPENDED"

    # Reactivating restores writes right away (a newer snapshot, so the cache is refreshed).
    await put(console, org["id"], licensed(2, "active"))
    allowed = await add_campus(console, org["slug"], token, "C1")
    assert allowed.status_code == 201, allowed.text
    me = await console.get("/api/v1/auth/me", headers=headers)
    assert me.json()["data"]["entitlements"]["licenseSuspended"] is False


async def test_a_suspended_license_without_enforcement_blocks_nothing(console: AsyncClient) -> None:
    org, token, _headers = await institution(console)
    soft = licensed(1, "suspended")
    soft["mode"] = "report_only"
    await put(console, org["id"], soft)
    assert (await add_campus(console, org["slug"], token, "C1")).status_code == 201


async def test_a_set_or_unlimited_campus_override_is_enforced_by_the_campus_trigger(
    console: AsyncClient,
) -> None:
    """Regression: the campus DB trigger read only tenant_limits (set at creation), so a License
    override that reached tenant_entitlements showed on My plan but creation stopped at the old limit."""
    created = await create(console, limit=1)  # tenant_limits.max_campuses = 1
    org, invitation = created["organization"], created["invitation"]
    await accept(console, org["slug"], invitation["token"])
    token = await admin_token(console, org["slug"], invitation["email"])

    body = licensed(10, "active")
    body["limits"] = {"max_campuses": 3}  # an override `set` 3 (effective limit in the snapshot)
    assert (await put(console, org["id"], body)).status_code == 200
    for code in ("C1", "C2", "C3"):
        ok = await add_campus(console, org["slug"], token, code)
        assert ok.status_code == 201, ok.text
    refused = await add_campus(console, org["slug"], token, "C4")
    assert refused.status_code in (402, 409), refused.text

    body = licensed(11, "active")
    body["limits"] = {"max_campuses": None}  # an `unlimited` override
    assert (await put(console, org["id"], body)).status_code == 200
    again = await add_campus(console, org["slug"], token, "C4")
    assert again.status_code == 201, again.text
