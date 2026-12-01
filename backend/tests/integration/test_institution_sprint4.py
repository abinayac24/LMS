"""Sprint 4: settings, permission-denial auditing, idempotent creates, CSV export, write rate
limits, and the outbox + worker (explicit tenant context)."""

import uuid
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

import pytest
from app.authz.permissions import P
from app.db.tenant_context import bind_tenant
from app.modules.outbox.models import OutboxEvent
from app.workers import handlers as handlers_module
from app.workers import outbox as outbox_module
from app.workers.outbox import MAX_ATTEMPTS, dispatch_all, dispatch_tenant
from httpx import AsyncClient, Response
from sqlalchemy import select, text, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.integration.conftest import TenantData, access_token, make_settings, running_app
from tests.integration.test_institution_people import (
    Client,
    admin_of,
    build_hierarchy,
    make_staff,
)

pytestmark = pytest.mark.integration

SETTINGS = "/institution/settings"
KEYS = {
    "academics.nested_departments",
    "academics.require_batch_academic_year",
    "calendar.default_event_visibility",
    "notifications.lifecycle_emails",
}


async def set_value(admin: Client, key: str, value: Any) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = await admin.ok(
        "PATCH", SETTINGS, {"items": [{"key": key, "value": value}]}
    )
    return result


async def post(admin: Client, path: str, body: dict[str, Any], key: str | None = None) -> Response:
    headers = {**admin.tenant.headers, "Authorization": f"Bearer {admin.token}"}
    if key:
        headers["Idempotency-Key"] = key
    return await admin.api.post(f"/api/v1{path}", json=body, headers=headers)


# ----------------------------------------------------------------- settings
async def test_settings_validation_effects_audit_and_tenant_isolation(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    other: TenantData = await make_tenant()
    admin, other_admin = await admin_of(api, t), await admin_of(api, other)

    items = await admin.ok("GET", SETTINGS)
    assert {i["key"] for i in items} == KEYS and all(i["isDefault"] for i in items)

    for bad in (
        {"key": "nope.key", "value": True},
        {"key": "academics.nested_departments", "value": "yes"},
        {"key": "calendar.default_event_visibility", "value": "everyone"},
    ):
        assert (await admin.call("PATCH", SETTINGS, {"items": [bad]})).status_code == 400, bad

    # nested departments: allowed by default, refused once the institution turns it off
    h = await build_hierarchy(admin)
    child = {
        "campusId": h["campus"],
        "code": "SUB1",
        "name": "Sub",
        "parentDepartmentId": h["dept"],
    }
    await admin.ok("POST", "/departments", child, status=201)
    await set_value(admin, "academics.nested_departments", False)
    refused = await admin.call("POST", "/departments", {**child, "code": "SUB2"})
    assert refused.status_code == 400
    assert refused.json()["error"]["details"][0]["field"] == "parentDepartmentId"

    # an academic year can be made mandatory for new batches
    await set_value(admin, "academics.require_batch_academic_year", True)
    body = {"programId": h["program"], "name": "NoYear"}
    missing = await admin.call("POST", "/batches", body)
    assert missing.status_code == 400
    await admin.ok("POST", "/batches", {**body, "academicYearId": h["year"]}, status=201)

    # the default audience for new events
    await set_value(admin, "calendar.default_event_visibility", "staff")
    event = {"title": "Default audience", "startDate": "2026-01-10", "endDate": "2026-01-10"}
    assert (await admin.ok("POST", "/calendar-events", event, status=201))["visibility"] == "staff"
    explicit = {**event, "title": "Explicit", "visibility": "all"}
    assert (await admin.ok("POST", "/calendar-events", explicit, status=201))["visibility"] == "all"

    # versions guard concurrent edits; sending the current value changes nothing
    by_key = {i["key"]: i for i in await admin.ok("GET", SETTINGS)}
    nested = by_key["academics.nested_departments"]
    assert nested["value"] is False and nested["isDefault"] is False and nested["version"] == 1
    stale = await admin.call(
        "PATCH",
        SETTINGS,
        {"items": [{"key": nested["key"], "value": True, "version": nested["version"] + 5}]},
    )
    assert stale.status_code == 409 and stale.json()["error"]["code"] == "STALE_VERSION"
    again = {i["key"]: i for i in await set_value(admin, nested["key"], False)}
    assert again[nested["key"]]["version"] == 1

    # changes are audited with before/after
    audit = (await admin.get("/institution/audit", entityType="institution_settings")).json()[
        "data"
    ]
    change = next(e for e in audit if e["afterState"] == {"academics.nested_departments": False})
    assert change["action"] == "institution.settings.updated"
    assert change["beforeState"] == {"academics.nested_departments": True}

    # another institution still sees defaults
    assert all(i["isDefault"] for i in await other_admin.ok("GET", SETTINGS))

    # viewing needs settings.view, changing needs settings.update
    auditor = await make_staff(admin, "auditor")
    assert (await auditor.get(SETTINGS)).status_code == 200
    denied = await auditor.call(
        "PATCH", SETTINGS, {"items": [{"key": "academics.nested_departments", "value": True}]}
    )
    assert denied.status_code == 403


# -------------------------------------------------------------------- audit
async def test_permission_denials_are_audited_and_filterable(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    officer = await make_staff(admin, "placement_officer")  # no campus.create
    refused = await officer.call("POST", "/campuses", {"code": "NOPE", "name": "Not allowed"})
    assert refused.status_code == 403
    assert (await admin.get("/campuses")).json()["meta"]["total"] == 0  # nothing was created

    rows = (await admin.get("/institution/audit", outcome="denied")).json()["data"]
    row = next(e for e in rows if e["action"] == "auth.permission_denied")
    assert row["outcome"] == "denied" and row["metadata"]["permission"] == P.CAMPUS_CREATE
    assert row["reason"] and "POST" in row["metadata"]["request"]
    assert row["actorName"] == "Staff Person"

    # `refused=true` is shorthand; the success filter excludes refusals
    shorthand = (await admin.get("/institution/audit", refused="true")).json()["data"]
    assert {e["id"] for e in shorthand} == {e["id"] for e in rows}
    ok_rows = (await admin.get("/institution/audit", outcome="success")).json()["data"]
    assert all(e["outcome"] == "success" for e in ok_rows)
    assert (await admin.get("/institution/audit", outcome="maybe")).status_code == 400

    # rule refusals (impact guard) are "denied" too, with their reason
    h = await build_hierarchy(admin)
    assert (await admin.call("POST", f"/departments/{h['dept']}/deactivate")).status_code == 409
    refusals = (await admin.get("/institution/audit", outcome="denied")).json()["data"]
    guard = next(e for e in refusals if e["action"].endswith("_denied"))
    assert guard["outcome"] == "denied" and guard["reason"]


# -------------------------------------------------------------- idempotency
async def test_idempotency_key_replays_and_is_scoped_per_tenant_and_user(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    other: TenantData = await make_tenant()
    admin, other_admin = await admin_of(api, t), await admin_of(api, other)
    body = {"code": "IDM", "name": "Idem Campus"}

    first = await post(admin, "/campuses", body, key="retry-1")
    again = await post(admin, "/campuses", body, key="retry-1")
    assert first.status_code == again.status_code == 201
    assert again.headers["idempotent-replayed"] == "true"
    assert "idempotent-replayed" not in first.headers
    assert again.json()["data"]["id"] == first.json()["data"]["id"]
    assert (await admin.get("/campuses")).json()["meta"]["total"] == 1  # created once

    reused = await post(admin, "/campuses", {**body, "name": "Different"}, key="retry-1")
    assert reused.status_code == 409 and reused.json()["error"]["code"] == "IDEMPOTENCY_KEY_REUSED"
    assert (await post(admin, "/campuses", body, key="bad key!")).status_code == 400
    # without a key the normal duplicate rule applies
    assert (await post(admin, "/campuses", body)).status_code == 409

    # the same key in another institution is an independent first use
    elsewhere = await post(other_admin, "/campuses", body, key="retry-1")
    assert elsewhere.status_code == 201 and "idempotent-replayed" not in elsewhere.headers


# ------------------------------------------------------------------- export
async def test_csv_export_is_scoped_audited_and_safe(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    await admin.ok("POST", "/campuses", {"code": "E1", "name": "=SUM(A1:A9)"}, status=201)
    await admin.ok("POST", "/campuses", {"code": "E2", "name": "Plain, with comma"}, status=201)

    response = await admin.call("GET", "/campuses/export")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert 'filename="campuses.csv"' in response.headers["content-disposition"]
    lines = response.text.lstrip("﻿").splitlines()
    header = lines[0].split(",")
    assert {"id", "code", "name", "isPrimary", "status"} <= set(header) and len(lines) == 3
    assert "'=SUM(A1:A9)" in response.text  # formula-injection guard
    assert '"Plain, with comma"' in response.text

    only = await admin.call("GET", "/campuses/export", params={"q": "E2"})
    assert len(only.text.lstrip("﻿").splitlines()) == 2  # same filters as the list

    events = await admin.get("/institution/audit", action="institution.campus.exported")
    assert events.json()["meta"]["total"] == 2
    assert events.json()["data"][0]["metadata"]["rows"] == 1

    # needs data.export on top of the list's own permission
    auditor = await make_staff(admin, "auditor")  # can read, cannot export
    assert (await auditor.get("/campuses")).status_code == 200
    assert (await auditor.call("GET", "/campuses/export")).status_code == 403
    academic = await make_staff(admin, "academic_admin")
    assert (await academic.call("GET", "/campuses/export")).status_code == 200


# --------------------------------------------------------------- rate limit
async def test_write_requests_are_rate_limited_per_user(
    make_tenant: Callable[..., Any],
) -> None:
    async with running_app(rate_limit_write_per_min=3) as (_app, client):
        t: TenantData = await make_tenant()
        admin = await admin_of(client, t)
        codes = [
            (
                await admin.call("POST", "/campuses", {"code": f"R{i}", "name": f"Rate {i}"})
            ).status_code
            for i in range(5)
        ]
        assert codes[:3] == [201, 201, 201] and codes[3:] == [429, 429]
        limited = await admin.call("POST", "/campuses", {"code": "R9", "name": "Rate 9"})
        assert limited.headers["retry-after"].isdigit()
        assert (await admin.get("/campuses")).status_code == 200  # reads are not limited


# ------------------------------------------------------------ validation text
async def test_cross_field_validation_says_what_is_wrong(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    h = await build_hierarchy(admin)
    r = await admin.call(
        "POST",
        "/batches",
        {
            "programId": h["program"],
            "name": "Years",
            "admissionYear": 2030,
            "expectedGraduationYear": 2028,
        },
    )
    assert r.status_code == 400
    assert (
        r.json()["error"]["message"]
        == "Expected graduation year cannot be before the admission year"
    )
    # several independent problems keep the generic text, each with its own detail
    many = await admin.call("POST", "/campuses", {"code": "", "name": ""})
    assert many.json()["error"]["message"] == "Request validation failed"


async def test_students_do_not_see_inactive_events(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    event = await admin.ok(
        "POST",
        "/calendar-events",
        {"title": "Soon gone", "startDate": "2026-02-01", "endDate": "2026-02-01"},
        status=201,
    )
    student = Client(api, t, await access_token(api, t, "student"))
    assert event["id"] in {e["id"] for e in (await student.get("/calendar-events")).json()["data"]}
    await admin.ok("POST", f"/calendar-events/{event['id']}/deactivate")
    assert event["id"] not in {
        e["id"] for e in (await student.get("/calendar-events")).json()["data"]
    }
    assert (await student.get(f"/calendar-events/{event['id']}")).status_code == 404
    staff_view = (await admin.get("/calendar-events", status="inactive")).json()["data"]
    assert [e["id"] for e in staff_view] == [event["id"]]  # staff still see it


# ------------------------------------------------------------ outbox + worker
async def outbox_rows(
    sessions: async_sessionmaker[AsyncSession], tenant: TenantData
) -> list[tuple[str, str, int]]:
    async with sessions() as session:
        await bind_tenant(session, tenant.id)
        rows = (
            await session.execute(
                select(OutboxEvent.event_type, OutboxEvent.status, OutboxEvent.attempts)
            )
        ).all()
        return [(r[0], r[1], r[2]) for r in rows]


async def test_outbox_events_are_written_and_dispatched_one_tenant_at_a_time(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
    app_sessions: async_sessionmaker[AsyncSession],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    await (await admin_of(api, a)).ok(
        "POST", "/campuses", {"code": "OA", "name": "Campus A"}, status=201
    )
    await (await admin_of(api, b)).ok(
        "POST", "/campuses", {"code": "OB", "name": "Campus B"}, status=201
    )
    assert ("institution.campus.created", "pending", 0) in await outbox_rows(owner_sessions, a)
    assert ("institution.campus.created", "pending", 0) in await outbox_rows(owner_sessions, b)

    # refusals are audited but never become events
    admin_a = await admin_of(api, a)
    h = await build_hierarchy(admin_a)
    await admin_a.call("POST", f"/campuses/{h['campus']}/deactivate")
    assert not any(r[0].endswith("_denied") for r in await outbox_rows(owner_sessions, a))

    # A spy handler proves the session is bound to the event's tenant: it can see only that
    # tenant's events even though tenant B has pending events at the same time.
    seen: list[tuple[uuid.UUID, set[uuid.UUID]]] = []

    async def spy(session: AsyncSession, _settings: Any, event: OutboxEvent) -> None:
        visible = set((await session.execute(select(OutboxEvent.tenant_id))).scalars())
        seen.append((event.tenant_id, visible))

    monkeypatch.setattr(outbox_module, "HANDLERS", (spy,))
    settings = make_settings()
    assert await dispatch_tenant(app_sessions, settings, a.id) >= 1
    assert seen and all(visible == {tenant} for tenant, visible in seen)
    assert all(tenant == a.id for tenant, _ in seen)
    assert {r[1] for r in await outbox_rows(owner_sessions, a)} == {"processed"}
    assert {r[1] for r in await outbox_rows(owner_sessions, b)} == {"pending"}  # untouched

    # a full pass reaches every active tenant, each under its own context
    results = await dispatch_all(app_sessions, settings)
    assert b.id in results and results[b.id] >= 1
    assert {r[1] for r in await outbox_rows(owner_sessions, b)} == {"processed"}


async def test_failing_handlers_are_retried_with_backoff_then_marked_failed(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
    app_sessions: async_sessionmaker[AsyncSession],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    t: TenantData = await make_tenant()
    await (await admin_of(api, t)).ok(
        "POST", "/campuses", {"code": "RT", "name": "Retry"}, status=201
    )

    async def boom(_s: AsyncSession, _settings: Any, _e: OutboxEvent) -> None:
        raise RuntimeError("mail server down")

    monkeypatch.setattr(outbox_module, "HANDLERS", (boom,))
    settings = make_settings()
    assert await dispatch_tenant(app_sessions, settings, t.id) == 1
    assert await outbox_rows(owner_sessions, t) == [("institution.campus.created", "pending", 1)]
    assert await dispatch_tenant(app_sessions, settings, t.id) == 0  # not due yet (backoff)

    async def make_due(attempts: int) -> None:
        async with owner_sessions() as session:
            await bind_tenant(session, t.id)
            await session.execute(
                update(OutboxEvent).values(attempts=attempts, available_at=datetime.now(UTC))
            )
            await session.commit()

    await make_due(MAX_ATTEMPTS - 1)
    assert await dispatch_tenant(app_sessions, settings, t.id) == 1
    assert await outbox_rows(owner_sessions, t) == [
        ("institution.campus.created", "failed", MAX_ATTEMPTS)
    ]
    async with owner_sessions() as session:
        await bind_tenant(session, t.id)
        error = (await session.execute(select(OutboxEvent.last_error))).scalar_one()
    assert error.startswith("RuntimeError")


async def test_lifecycle_emails_go_to_administrators_only_when_enabled(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sent: list[list[Any]] = []

    async def fake_send(_config: Any, mails: list[Any], **_kw: Any) -> list[None]:
        sent.append(mails)
        return [None] * len(mails)

    monkeypatch.setattr(handlers_module, "resolve_smtp", lambda *_a: (object(), "platform"))
    monkeypatch.setattr(handlers_module, "send_emails_detailed", fake_send)
    settings = make_settings()

    on: TenantData = await make_tenant()
    off: TenantData = await make_tenant()
    for tenant, enable in ((on, True), (off, False)):
        admin = await admin_of(api, tenant)
        if enable:
            await set_value(admin, "notifications.lifecycle_emails", True)
        year = await admin.ok(
            "POST",
            "/academic-years",
            {"label": "2030-31", "startDate": "2030-06-01", "endDate": "2031-05-31"},
            status=201,
        )
        await admin.ok("POST", f"/academic-years/{year['id']}/close")

    await dispatch_tenant(app_sessions, settings, off.id)
    assert sent == []  # off by default: nothing is sent
    await dispatch_tenant(app_sessions, settings, on.id)
    assert len(sent) == 1  # one event of this tenant
    recipients = [m.to for m in sent[0]]
    assert on.email("admin") in recipients and off.email("admin") not in recipients
    assert "academic year" in sent[0][0].subject and "closed" in sent[0][0].subject


# ------------------------------------------------------------ database level
async def test_new_tables_are_tenant_isolated_in_sql(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
) -> None:
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    admin = await admin_of(api, a)
    await set_value(admin, "academics.nested_departments", False)
    await post(admin, "/campuses", {"code": "ISO", "name": "Iso"}, key="iso-1")

    async with app_sessions() as session:
        await bind_tenant(session, b.id)
        for table in ("institution_settings", "outbox_events", "idempotency_keys"):
            count = (await session.execute(text(f"SELECT count(*) FROM {table}"))).scalar_one()  # noqa: S608
            assert count == 0, table  # tenant B sees none of tenant A's rows
        # and cannot write rows that belong to tenant A
        with pytest.raises(Exception, match="row-level security"):
            await session.execute(
                text(
                    "INSERT INTO institution_settings (tenant_id, key, value) "
                    "VALUES (:t, 'academics.nested_departments', 'true')"
                ),
                {"t": a.id},
            )
