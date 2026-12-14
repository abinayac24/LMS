"""My plan (Phase 5): the institution admin's overview, usage, requests, and who may see them.

The console is faked: its answers are canned and the calls it receives are recorded.
"""

from collections.abc import AsyncIterator
from typing import Any

import pytest
from app.authz.permissions import P
from app.authz.system_roles import SYSTEM_ROLES
from app.modules.plan import console_client
from httpx import AsyncClient

from tests.integration.conftest import running_app
from tests.integration.test_console_link import KEY, add_campus
from tests.integration.test_entitlements import put, snapshot
from tests.integration.test_plan_enforcement import enforcing, institution

OFFER: dict[str, Any] = {
    "subscription": None,
    "plans": [
        {
            "id": "11111111-1111-1111-1111-111111111111",
            "code": "small",
            "name": "Small",
            "description": "",
            "price_minor": 0,
            "currency": "USD",
            "term_seconds": 86400,
            "export_when_restricted": True,
            "features": [
                {
                    "key": "core",
                    "name": "Core",
                    "description": "",
                    "portal": "both",
                    "status": "available",
                }
            ],
            "limits": [{"key": "max_campuses", "name": "Campuses", "unit": "count", "value": 1}],
        }
    ],
    "pending_request": None,
    "requests": [],
}


@pytest.fixture
async def console() -> AsyncIterator[AsyncClient]:
    async with running_app(platform_service_key=KEY) as (_app, client):
        client.headers["Authorization"] = f"Bearer {KEY}"
        yield client


@pytest.fixture
def fake_console(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, str, Any]]:
    calls: list[tuple[str, str, Any]] = []

    async def call(_settings: Any, _tenant: Any, method: str, path: str, body: Any = None) -> Any:
        calls.append((method, path, body))
        if method == "GET":
            return OFFER
        if path.endswith("/cancel"):
            return {"id": "r1", "status": "cancelled"}
        return {"id": "r1", "status": "pending", "kind": body["kind"], "plan_name": "Small"}

    monkeypatch.setattr(console_client, "call", call)
    return calls


async def test_overview_shows_plan_usage_and_offers_with_warnings(
    console: AsyncClient, fake_console: list[tuple[str, str, Any]]
) -> None:
    org, headers = await institution(console)
    token = headers["Authorization"].removeprefix("Bearer ")
    for name in ("C1", "C2"):
        assert (await add_campus(console, org["slug"], token, name)).status_code == 201
    await put(console, org["id"], enforcing(1))

    data = (await console.get("/api/v1/plan/overview", headers=headers)).json()["data"]
    assert (
        data["subscription"]["planName"] == "Starter" and data["subscription"]["state"] == "active"
    )
    campuses = next(u for u in data["usage"] if u["key"] == "max_campuses")
    assert campuses["used"] == 2 and campuses["limit"] == 1
    assert data["consoleAvailable"] is True
    small = data["plans"][0]
    assert small["priceMinor"] == 0  # keys are camelCase
    assert small["exceeds"][0]["key"] == "max_campuses" and small["exceeds"][0]["used"] == 2


async def test_overview_still_works_when_the_console_is_down(
    console: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    org, headers = await institution(console)
    await put(console, org["id"], snapshot(1))

    async def down(*_a: Any, **_k: Any) -> Any:
        raise console_client.ConsoleUnavailable("unreachable")

    monkeypatch.setattr(console_client, "call", down)
    response = await console.get("/api/v1/plan/overview", headers=headers)
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["consoleAvailable"] is False and data["subscription"]["planName"] == "Starter"
    sent = await console.post("/api/v1/plan/requests", headers=headers, json={"kind": "renew"})
    assert sent.status_code == 503 and sent.json()["error"]["code"] == "CONSOLE_UNAVAILABLE"


async def test_a_request_carries_who_asked_and_is_audited(
    console: AsyncClient, fake_console: list[tuple[str, str, Any]]
) -> None:
    org, headers = await institution(console)
    await put(console, org["id"], snapshot(1))
    sent = await console.post(
        "/api/v1/plan/requests",
        headers=headers,
        json={"kind": "change", "planId": OFFER["plans"][0]["id"], "note": "  more room  "},
    )
    assert sent.status_code == 201, sent.text
    method, path, body = fake_console[-1]
    assert (method, path) == ("POST", "/requests")
    assert body["kind"] == "change" and body["plan_id"] == OFFER["plans"][0]["id"]
    assert body["note"] == "more room" and body["requester_email"].endswith("@example.test")
    cancelled = await console.post(
        "/api/v1/plan/requests/" + "00000000-0000-0000-0000-000000000001/cancel", headers=headers
    )
    assert cancelled.status_code == 200
    for action in ("plan.request_created", "plan.request_cancelled"):
        audit = await console.get(
            "/api/v1/institution/audit", headers=headers, params={"action": action}
        )
        assert audit.status_code == 200 and len(audit.json()["data"]) == 1, action


async def test_a_bad_request_body_is_refused_before_the_console(
    console: AsyncClient, fake_console: list[tuple[str, str, Any]]
) -> None:
    org, headers = await institution(console)
    for body in (
        {"kind": "upgrade"},
        {"kind": "renew", "tenantId": "x"},
        {"kind": "renew", "note": "x" * 1001},
    ):
        response = await console.post("/api/v1/plan/requests", headers=headers, json=body)
        assert response.status_code == 400, body
    assert fake_console == []


def test_only_the_institution_admin_holds_the_plan_permissions() -> None:
    holders = {
        role.key
        for role in SYSTEM_ROLES
        if any(p in role.permissions for p in (P.PLAN_VIEW, P.PLAN_REQUEST, P.PLAN_PURCHASE))
    }
    assert holders == {"institution_admin"}, holders


async def test_online_payment_routes_forward_to_the_console_and_are_audited(
    console: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    org, headers = await institution(console)
    await put(console, org["id"], snapshot(1))
    calls: list[tuple[str, str, Any]] = []

    async def call(_s: Any, _t: Any, method: str, path: str, body: Any = None, **_extra: Any) -> Any:
        calls.append((method, path, body))
        return {"order_id": "order_X12345", "state": "paid"}

    monkeypatch.setattr(console_client, "call", call)
    invoice = "00000000-0000-0000-0000-000000000009"
    started = await console.post(f"/api/v1/plan/invoices/{invoice}/pay", headers=headers)
    assert started.status_code == 200, started.text
    assert started.json()["data"]["orderId"] == "order_X12345"  # camelCase
    assert calls[-1][1] == f"/invoices/{invoice}/pay"
    assert calls[-1][2]["requester_email"].endswith(
        "@example.test"
    )  # the signed-in admin, not input

    good = {"orderId": "order_X12345", "paymentId": "pay_ABCDEF", "signature": "a" * 64}
    done = await console.post("/api/v1/plan/payments/verify", headers=headers, json=good)
    assert done.status_code == 200, done.text
    assert calls[-1][1] == "/payments/verify" and calls[-1][2]["payment_id"] == "pay_ABCDEF"
    assert (
        await console.get("/api/v1/plan/payments/order_X12345", headers=headers)
    ).status_code == 200

    count = len(calls)
    for body in ({**good, "tenantId": "x"}, {"orderId": "o"}):
        refused = await console.post("/api/v1/plan/payments/verify", headers=headers, json=body)
        assert refused.status_code == 400, body
    odd = await console.get("/api/v1/plan/payments/..%2F..%2Fx", headers=headers)
    assert odd.status_code in (404, 400)
    assert len(calls) == count  # refused before the console

    for action in ("plan.payment_started", "plan.payment_confirmed"):
        audit = await console.get(
            "/api/v1/institution/audit", headers=headers, params={"action": action}
        )
        assert audit.status_code == 200 and len(audit.json()["data"]) == 1, action


async def test_buy_now_routes_send_live_usage_and_the_signed_in_admin(
    console: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    org, headers = await institution(console)
    await put(console, org["id"], snapshot(1))
    calls: list[tuple[str, str, Any]] = []

    async def call(_s: Any, _t: Any, method: str, path: str, body: Any = None, **_extra: Any) -> Any:
        calls.append((method, path, body))
        return {"order_id": "order_X12345", "can_pay": True}

    monkeypatch.setattr(console_client, "call", call)
    plan = "00000000-0000-0000-0000-000000000007"
    summary = await console.post(
        "/api/v1/plan/purchases/summary", headers=headers, json={"kind": "change", "planId": plan}
    )
    assert summary.status_code == 200, summary.text
    assert calls[-1][1] == "/purchases/summary"
    sent = calls[-1][2]
    assert sent["plan_id"] == plan and set(sent["usage"]) >= {"max_students", "max_campuses"}
    assert all(
        isinstance(v, int) for v in sent["usage"].values()
    )  # measured here, never by the browser

    bought = await console.post("/api/v1/plan/purchases", headers=headers, json={"kind": "renew"})
    assert bought.status_code == 200, bought.text
    assert calls[-1][1] == "/purchases" and calls[-1][2]["requester_email"].endswith(
        "@example.test"
    )

    count = len(calls)
    for body in ({"kind": "change", "usage": {"max_students": 0}}, {"kind": "x"}):
        refused = await console.post("/api/v1/plan/purchases", headers=headers, json=body)
        assert refused.status_code == 400, body  # a browser cannot send its own usage
    assert len(calls) == count
    audit = await console.get(
        "/api/v1/institution/audit", headers=headers, params={"action": "plan.purchase_started"}
    )
    assert audit.status_code == 200 and len(audit.json()["data"]) == 1
