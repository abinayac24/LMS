"""Golden Tenant A / Tenant B isolation suite.

Two independent institutions ("College Alpha" and "College Beta") are populated with the same
shape of data (hierarchy, people, enrollments, documents, calendar, settings, audit, outbox,
idempotency keys, exports). Every test then proves, through the API *and* directly in SQL as the
runtime role, that one tenant can neither see nor touch the other's records. Isolation is
enforced by PostgreSQL forced RLS; these tests would fail if it were replaced by app-only filters.
"""

import re
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import pytest
from app.db.tenant_context import bind_tenant
from app.modules.outbox.models import OutboxEvent
from app.workers import outbox as outbox_module
from app.workers.outbox import dispatch_all, dispatch_tenant
from httpx import AsyncClient, Response
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.integration.conftest import TenantData, make_settings
from tests.integration.test_institution_people import (
    PASSWORD,
    Client,
    admin_of,
    build_hierarchy,
    make_staff,
    role_id,
)

pytestmark = pytest.mark.integration

REFUSED = (400, 403, 404, 409, 422)  # anything but success


# ------------------------------------------------------------------ golden data
@dataclass
class Golden:
    tenant: TenantData
    admin: Client
    name: str
    ids: dict[str, str]
    emails: list[str]


async def post(admin: Client, path: str, body: dict[str, Any], key: str | None = None) -> Response:
    headers = {**admin.tenant.headers, "Authorization": f"Bearer {admin.token}"}
    if key:
        headers["Idempotency-Key"] = key
    return await admin.api.post(f"/api/v1{path}", json=body, headers=headers)


async def seed(admin: Client, tag: str, college: str) -> Golden:
    """The same dataset for every tenant; names and emails carry the tenant tag."""
    low = f"{tag.lower()}{uuid.uuid4().hex[:6]}"  # emails are unique platform-wide
    h = await build_hierarchy(admin, tag)
    enroll = {
        "programId": h["program"],
        "batchId": h["batch"],
        "sectionId": h["a"],
        "academicYearId": h["year"],
    }
    s1 = await admin.ok(
        "POST",
        "/students",
        {
            "email": f"s1@{low}.test",
            "fullName": f"{college} Student One",
            "enrollmentNo": f"{tag}-1",
            "password": PASSWORD,
            "enrollment": enroll,
        },
        status=201,
    )
    s2 = await admin.ok(
        "POST",
        "/students",
        {
            "email": f"s2@{low}.test",
            "fullName": f"{college} Student Two",
            "enrollmentNo": f"{tag}-2",
            "password": PASSWORD,
        },
        status=201,
    )
    enrollment = (await admin.ok("GET", f"/students/{s1['id']}/enrollments"))[0]
    document = await admin.ok(
        "POST",
        f"/students/{s1['id']}/documents",
        {"docType": "id_proof", "title": f"{college} passport", "reference": "scan"},
        status=201,
    )
    faculty = await admin.ok(
        "POST",
        "/faculty",
        {
            "email": f"f1@{low}.test",
            "fullName": f"{college} Faculty",
            "employeeNo": f"F-{tag}",
            "departmentId": h["dept"],
            "password": PASSWORD,
        },
        status=201,
    )
    trainer = await admin.ok(
        "POST",
        "/trainers",
        {
            "email": f"t1@{low}.test",
            "fullName": f"{college} Trainer",
            "employeeNo": f"T-{tag}",
            "password": PASSWORD,
        },
        status=201,
    )
    user = await admin.ok(
        "POST",
        "/users",
        {"email": f"u1@{low}.test", "fullName": f"{college} Staff", "password": PASSWORD},
        status=201,
    )
    event = await admin.ok(
        "POST",
        "/calendar-events",
        {"title": f"{college} convocation", "startDate": "2026-01-10", "endDate": "2026-01-10"},
        status=201,
    )
    # a setting override that differs per tenant
    await admin.ok(
        "PATCH",
        "/institution/settings",
        {
            "items": [
                {"key": "academics.nested_departments", "value": tag == "B"},
                {
                    "key": "calendar.default_event_visibility",
                    "value": "staff" if tag == "A" else "all",
                },
            ]
        },
    )
    # an idempotent create (stores a key) and an export (audit row)
    keyed = await post(
        admin, "/campuses", {"code": f"K{tag}", "name": f"{college} Annex"}, "golden-1"
    )
    assert keyed.status_code == 201, keyed.text
    assert (await admin.call("GET", "/students/export")).status_code == 200
    assignment = (await admin.ok("GET", "/role-assignments"))[0]
    return Golden(
        tenant=admin.tenant,
        admin=admin,
        name=college,
        emails=[
            f"s1@{low}.test",
            f"s2@{low}.test",
            f"f1@{low}.test",
            f"t1@{low}.test",
            f"u1@{low}.test",
        ],
        ids={
            **h,
            "student": s1["id"],
            "student2": s2["id"],
            "enrollment": enrollment["id"],
            "document": document["id"],
            "faculty": faculty["id"],
            "trainer": trainer["id"],
            "user": user["id"],
            "event": event["id"],
            "annex": keyed.json()["data"]["id"],
            "assignment": assignment["id"],
        },
    )


@pytest.fixture
async def golden(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> tuple[Golden, Golden]:
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    async with owner_sessions() as session:  # readable names in failures and in the audit trail
        for tenant, name in ((a, "College Alpha"), (b, "College Beta")):
            await session.execute(
                text("UPDATE tenants SET name = :n WHERE id = :i"), {"n": name, "i": tenant.id}
            )
        await session.commit()
    ga = await seed(await admin_of(api, a), "A", "Alpha")
    gb = await seed(await admin_of(api, b), "B", "Beta")
    return ga, gb


def ids_in(payload: Any) -> set[str]:
    """Every UUID-looking string anywhere in a JSON payload."""
    return set(
        re.findall(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", str(payload))
    )


LISTS = (
    "/students",
    "/faculty",
    "/trainers",
    "/users",
    "/campuses",
    "/departments",
    "/programs",
    "/academic-years",
    "/batches",
    "/sections",
    "/calendar-events",
    "/role-assignments",
)


# ------------------------------------------------------------------ reads
async def test_lists_only_return_the_callers_own_records(golden: tuple[Golden, Golden]) -> None:
    a, b = golden
    for me, other in ((a, b), (b, a)):
        for path in LISTS:
            r = await me.admin.get(path, pageSize=100)
            assert r.status_code == 200, f"{path}: {r.text}"
            body = r.json()
            assert body["meta"]["total"] >= 1, path
            leaked = ids_in(body["data"]) & set(other.ids.values())
            assert not leaked, f"{me.name} saw {other.name} ids on {path}: {leaked}"
            assert not any(e in r.text for e in other.emails), f"{path} leaked an email"
        # people the tenant owns are all there
        students = (await me.admin.get("/students", pageSize=100)).json()["data"]
        assert {s["id"] for s in students} == {me.ids["student"], me.ids["student2"]}


async def test_direct_ids_of_the_other_tenant_are_not_found(golden: tuple[Golden, Golden]) -> None:
    a, b = golden
    for me, other in ((b, a), (a, b)):
        i = other.ids
        reads = [
            f"/campuses/{i['campus']}",
            f"/campuses/{i['campus']}/dependents",
            f"/departments/{i['dept']}",
            f"/programs/{i['program']}",
            f"/programs/{i['program']}/campuses",
            f"/academic-years/{i['year']}",
            f"/batches/{i['batch']}",
            f"/sections/{i['a']}",
            f"/calendar-events/{i['event']}",
            f"/students/{i['student']}",
            f"/students/{i['student']}/enrollments",
            f"/students/{i['student']}/documents",
            f"/faculty/{i['faculty']}",
            f"/faculty/{i['faculty']}/assignments",
            f"/trainers/{i['trainer']}",
            f"/trainers/{i['trainer']}/assignments",
            f"/users/{i['user']}",
        ]
        for path in reads:
            r = await me.admin.call("GET", path)
            if path.endswith(("/enrollments", "/documents", "/assignments")):
                # list sub-resources of an unknown parent: 404 or an empty list, never foreign rows
                assert r.status_code == 404 or (r.status_code == 200 and r.json()["data"] == []), (
                    path
                )
            else:
                assert r.status_code == 404, f"{me.name} GET {path} -> {r.status_code}"


# ------------------------------------------------------------------ writes
async def test_other_tenants_records_cannot_be_updated_or_changed(
    golden: tuple[Golden, Golden],
) -> None:
    a, b = golden
    i = a.ids
    attempts: list[tuple[str, str, dict[str, Any] | None]] = [
        ("PATCH", f"/campuses/{i['campus']}", {"name": "hacked"}),
        ("PATCH", f"/departments/{i['dept']}", {"name": "hacked"}),
        ("PATCH", f"/programs/{i['program']}", {"name": "hacked"}),
        ("PATCH", f"/academic-years/{i['year']}", {"label": "hacked"}),
        ("PATCH", f"/batches/{i['batch']}", {"name": "hacked"}),
        ("PATCH", f"/sections/{i['a']}", {"name": "hacked"}),
        ("PATCH", f"/calendar-events/{i['event']}", {"title": "hacked"}),
        ("PATCH", f"/students/{i['student']}", {"fullName": "hacked"}),
        ("PATCH", f"/faculty/{i['faculty']}", {"designation": "hacked"}),
        ("PATCH", f"/trainers/{i['trainer']}", {"specialization": "hacked"}),
        ("PATCH", f"/users/{i['user']}", {"fullName": "hacked"}),
        ("PATCH", f"/student-documents/{i['document']}", {"status": "verified"}),
        ("POST", f"/campuses/{i['campus']}/deactivate", None),
        ("POST", f"/departments/{i['dept']}/deactivate", None),
        ("POST", f"/programs/{i['program']}/deactivate", None),
        ("POST", f"/sections/{i['a']}/deactivate", None),
        ("POST", f"/calendar-events/{i['event']}/deactivate", None),
        ("POST", f"/batches/{i['batch']}/close", {}),
        ("POST", f"/students/{i['student']}/status", {"status": "dropped"}),
        ("POST", f"/enrollments/{i['enrollment']}/transition", {"action": "withdraw"}),
        ("POST", f"/faculty/{i['faculty']}/deactivate", None),
        ("POST", f"/trainers/{i['trainer']}/deactivate", None),
        ("POST", f"/users/{i['user']}/deactivate", None),
        ("DELETE", f"/role-assignments/{i['assignment']}", None),
    ]
    for method, path, body in attempts:
        r = await b.admin.call(method, path, body)
        assert r.status_code in REFUSED, f"Beta {method} {path} -> {r.status_code}: {r.text}"
        assert r.status_code != 200 and r.status_code != 204

    # ...and nothing of Alpha's changed
    admin = a.admin
    assert (await admin.ok("GET", f"/campuses/{i['campus']}"))["status"] == "active"
    assert (await admin.ok("GET", f"/departments/{i['dept']}"))["status"] == "active"
    assert (await admin.ok("GET", f"/programs/{i['program']}"))["name"] == "Program A"
    assert (await admin.ok("GET", f"/batches/{i['batch']}"))["status"] == "active"
    assert (await admin.ok("GET", f"/sections/{i['a']}"))["status"] == "active"
    assert (await admin.ok("GET", f"/calendar-events/{i['event']}"))["title"] == "Alpha convocation"
    student = await admin.ok("GET", f"/students/{i['student']}")
    assert student["fullName"] == "Alpha Student One" and student["status"] == "active"
    assert [e["status"] for e in student["enrollments"]] == ["active"]
    assert (await admin.ok("GET", f"/students/{i['student']}/documents"))[0]["status"] == "pending"
    assert (await admin.ok("GET", f"/faculty/{i['faculty']}"))["status"] == "active"
    assert (await admin.ok("GET", f"/trainers/{i['trainer']}"))["status"] == "active"
    assert (await admin.ok("GET", f"/users/{i['user']}"))["status"] == "active"
    assert any(x["id"] == i["assignment"] for x in await admin.ok("GET", "/role-assignments"))


async def test_cross_tenant_relationships_are_rejected(golden: tuple[Golden, Golden]) -> None:
    a, b = golden
    i, mine = a.ids, b.ids
    admin = b.admin
    before = {path: (await admin.get(path)).json()["meta"]["total"] for path in LISTS}
    faculty_role = await role_id(admin, "faculty")
    attempts: list[tuple[str, str, dict[str, Any]]] = [
        ("POST", "/departments", {"campusId": i["campus"], "code": "DX", "name": "Cross dept"}),
        (
            "POST",
            "/programs",
            {
                "departmentId": i["dept"],
                "code": "PX",
                "name": "Cross program",
                "durationSemesters": 8,
            },
        ),
        (
            "POST",
            "/batches",
            {"programId": i["program"], "academicYearId": i["year"], "name": "BX"},
        ),
        (
            "POST",
            "/batches",
            {"programId": mine["program"], "academicYearId": i["year"], "name": "BY"},
        ),
        ("POST", "/sections", {"batchId": i["batch"], "name": "X"}),
        (
            "POST",
            "/calendar-events",
            {
                "title": "Cross",
                "startDate": "2026-02-01",
                "endDate": "2026-02-01",
                "campusId": i["campus"],
            },
        ),
        (
            "POST",
            "/faculty",
            {
                "email": "cross-f@b.test",
                "fullName": "Cross Faculty",
                "employeeNo": "XF1",
                "departmentId": i["dept"],
                "password": PASSWORD,
            },
        ),
        (
            "POST",
            "/users",
            {
                "email": "cross-u@b.test",
                "fullName": "Cross User",
                "departmentId": i["dept"],
                "password": PASSWORD,
            },
        ),
        (
            "POST",
            "/students",
            {
                "email": "cross-s@b.test",
                "fullName": "Cross Student",
                "enrollmentNo": "XS1",
                "password": PASSWORD,
                "enrollment": {
                    "programId": i["program"],
                    "batchId": i["batch"],
                    "sectionId": i["a"],
                    "academicYearId": i["year"],
                },
            },
        ),
        (
            "POST",
            f"/students/{mine['student2']}/enrollments",
            {"programId": i["program"], "batchId": i["batch"], "academicYearId": i["year"]},
        ),
        ("POST", f"/faculty/{mine['faculty']}/assignments", {"sectionId": i["a"]}),
        ("POST", f"/trainers/{mine['trainer']}/assignments", {"batchId": i["batch"]}),
        (
            "POST",
            "/role-assignments",
            {
                "userId": mine["user"],
                "roleId": faculty_role,
                "scopeType": "section",
                "scopeId": i["a"],
            },
        ),
    ]
    for method, path, body in attempts:
        r = await admin.call(method, path, body)
        assert r.status_code in REFUSED, f"{method} {path} -> {r.status_code}: {r.text}"
    assert before == {path: (await admin.get(path)).json()["meta"]["total"] for path in LISTS}

    # Alpha still has exactly what it had: no foreign child attached to its parents
    sections = (await a.admin.get("/sections", batchId=i["batch"])).json()["data"]
    assert {s["id"] for s in sections} == {i["a"], i["b"]}
    assert (await a.admin.get("/departments", campusId=i["campus"])).json()["meta"]["total"] == 1
    assert (await a.admin.ok("GET", f"/faculty/{i['faculty']}/assignments")) == []


# ------------------------------------------------------------------ settings, audit
async def test_settings_are_per_tenant(golden: tuple[Golden, Golden]) -> None:
    a, b = golden

    async def values(g: Golden) -> dict[str, Any]:
        return {x["key"]: x["value"] for x in await g.admin.ok("GET", "/institution/settings")}

    va, vb = await values(a), await values(b)
    assert (
        va["academics.nested_departments"] is False and vb["academics.nested_departments"] is True
    )
    assert va["calendar.default_event_visibility"] == "staff"
    assert vb["calendar.default_event_visibility"] == "all"
    # a write by one tenant never moves the other
    await a.admin.ok(
        "PATCH",
        "/institution/settings",
        {"items": [{"key": "notifications.lifecycle_emails", "value": True}]},
    )
    assert (await values(b))["notifications.lifecycle_emails"] is False


async def test_audit_history_is_tenant_isolated(
    golden: tuple[Golden, Golden],
    app_sessions: async_sessionmaker[AsyncSession],
) -> None:
    a, b = golden
    for me, other in ((a, b), (b, a)):
        rows = (await me.admin.get("/institution/audit", pageSize=100)).json()["data"]
        assert rows, "the seed produced audit events"
        assert not ids_in(rows) & set(other.ids.values())
        assert not any(e in str(rows) for e in other.emails)
        exported = (
            await me.admin.get("/institution/audit", action="people.student.exported")
        ).json()
        assert exported["meta"]["total"] == 1  # only the caller's own export

    # in SQL: bound to Beta, Alpha's audit rows do not exist
    alpha_ids = [uuid.UUID(v) for v in a.ids.values()]
    async with app_sessions() as session:
        await bind_tenant(session, b.tenant.id)
        hits = (
            await session.execute(
                text("SELECT count(*) FROM audit_events WHERE entity_id = ANY(:ids)"),
                {"ids": alpha_ids},
            )
        ).scalar_one()
        assert hits == 0
        foreign = (
            await session.execute(
                text("SELECT count(*) FROM audit_events WHERE tenant_id <> :t"),
                {"t": b.tenant.id},
            )
        ).scalar_one()
        assert foreign == 0


# ------------------------------------------------------------------ RLS, in SQL
GLOBAL_TABLES = {"tenant_domains"}  # host -> tenant routing; global by design (no tenant data)


async def tenant_tables(sessions: async_sessionmaker[AsyncSession]) -> list[str]:
    async with sessions() as session:
        rows = await session.execute(
            text(
                "SELECT c.relname FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
                "JOIN pg_attribute a ON a.attrelid = c.oid AND a.attname = 'tenant_id' "
                "WHERE n.nspname = 'public' AND c.relkind = 'r' AND NOT a.attisdropped "
                "ORDER BY 1"
            )
        )
        return [r[0] for r in rows if r[0] not in GLOBAL_TABLES]


async def affected(session: AsyncSession, sql: str, params: dict[str, Any]) -> int:
    """Rows changed by a statement; a refusal (no grant, RLS) counts as 0 rows changed."""
    try:
        result = await session.execute(text(sql), params)
    except Exception:  # noqa: BLE001
        return 0
    return int(result.rowcount)  # type: ignore[attr-defined]


async def test_every_tenant_table_has_forced_row_level_security(
    golden: tuple[Golden, Golden],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    tables = await tenant_tables(owner_sessions)
    # the golden data must have exercised the tables this sprint cares about
    assert {
        "student_profiles",
        "student_enrollments",
        "student_documents",
        "faculty_profiles",
        "trainer_profiles",
        "staff_profiles",
        "campuses",
        "departments",
        "programs",
        "academic_years",
        "batches",
        "sections",
        "calendar_events",
        "institution_settings",
        "audit_events",
        "outbox_events",
        "idempotency_keys",
    } <= set(tables)
    async with owner_sessions() as session:
        rows = (
            await session.execute(
                text(
                    "SELECT relname, relrowsecurity, relforcerowsecurity FROM pg_class "
                    "WHERE relname = ANY(:t) AND relkind = 'r'"
                ),
                {"t": tables},
            )
        ).all()
    weak = [r[0] for r in rows if not (r[1] and r[2])]
    assert not weak, f"tables without ENABLE + FORCE row level security: {weak}"


async def test_runtime_role_sees_and_changes_only_the_bound_tenant(
    golden: tuple[Golden, Golden],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    a, b = golden
    tables = await tenant_tables(owner_sessions)

    for table in tables:
        # unbound connection (e.g. a pooled connection after a request): sees nothing
        async with app_sessions() as session:
            count = (await session.execute(text(f"SELECT count(*) FROM {table}"))).scalar_one()  # noqa: S608
            assert count == 0, f"{table}: unbound session saw {count} rows"
        # bound to Beta: every visible row is Beta's, and Alpha's rows are unreachable by id
        async with app_sessions() as session:
            await bind_tenant(session, b.tenant.id)
            foreign = (
                await session.execute(
                    text(f"SELECT count(*) FROM {table} WHERE tenant_id <> :t"),  # noqa: S608
                    {"t": b.tenant.id},
                )
            ).scalar_one()
            assert foreign == 0, f"{table}: Beta saw {foreign} foreign rows"
        # writes aimed at Alpha's rows touch nothing (or are refused outright)
        for verb in (
            f"UPDATE {table} SET tenant_id = tenant_id WHERE tenant_id = :a",  # noqa: S608
            f"DELETE FROM {table} WHERE tenant_id = :a",  # noqa: S608
        ):
            async with app_sessions() as session:
                await bind_tenant(session, b.tenant.id)
                assert await affected(session, verb, {"a": a.tenant.id}) == 0, f"{table}: {verb}"
                await session.rollback()

    # Beta cannot insert a row that belongs to Alpha
    async with app_sessions() as session:
        await bind_tenant(session, b.tenant.id)
        with pytest.raises(Exception, match="row-level security"):
            await session.execute(
                text(
                    "INSERT INTO campuses (id, tenant_id, code, name) VALUES (:i, :t, 'ZZ', 'Zed')"
                ),
                {"i": uuid.uuid4(), "t": a.tenant.id},
            )

    # a connection reused after serving Alpha does not leak Alpha's context to the next user
    async with app_sessions() as session:
        await bind_tenant(session, a.tenant.id)
        assert (await session.execute(text("SELECT count(*) FROM campuses"))).scalar_one() >= 2
        await session.commit()
    async with app_sessions() as session:
        assert (await session.execute(text("SELECT count(*) FROM campuses"))).scalar_one() == 0


# ------------------------------------------------------------------ idempotency
async def test_idempotency_keys_are_not_shared_across_tenants(
    golden: tuple[Golden, Golden],
    app_sessions: async_sessionmaker[AsyncSession],
) -> None:
    a, b = golden
    # both seeds used the key "golden-1" for different campuses: each tenant got its own record
    assert a.ids["annex"] != b.ids["annex"]
    # Alpha's key with Beta's own body is a first use in Beta (never a replay of Alpha's response)
    again = await post(b.admin, "/campuses", {"code": "KB2", "name": "Beta Second"}, "golden-1")
    assert again.status_code == 409 and again.json()["error"]["code"] == "IDEMPOTENCY_KEY_REUSED"
    fresh = await post(b.admin, "/campuses", {"code": "KB2", "name": "Beta Second"}, "golden-2")
    assert fresh.status_code == 201 and "idempotent-replayed" not in fresh.headers
    # Beta cannot make Alpha's stored response come back by presenting Alpha's exact request
    replay = await post(b.admin, "/campuses", {"code": "KA", "name": "Alpha Annex"}, "golden-3")
    assert replay.status_code == 201
    assert replay.json()["data"]["id"] != a.ids["annex"] and ids_in(replay.json()).isdisjoint(
        set(a.ids.values())
    )
    # in SQL: Beta sees only its own keys
    async with app_sessions() as session:
        await bind_tenant(session, b.tenant.id)
        tenants = set(
            (
                await session.execute(text("SELECT DISTINCT tenant_id FROM idempotency_keys"))
            ).scalars()
        )
        assert tenants == {b.tenant.id}


# ------------------------------------------------------------------ exports
EXPORTS = (
    ("/students/export", "students.csv"),
    ("/faculty/export", "faculty.csv"),
    ("/trainers/export", "trainers.csv"),
    ("/users/export", "staff.csv"),
    ("/campuses/export", "campuses.csv"),
    ("/departments/export", "departments.csv"),
    ("/programs/export", "programs.csv"),
    ("/batches/export", "batches.csv"),
    ("/sections/export", "sections.csv"),
    ("/calendar-events/export", "calendar-events.csv"),
    ("/academic-years/export", "academic-years.csv"),
)


async def test_exports_never_cross_tenant_boundaries(golden: tuple[Golden, Golden]) -> None:
    a, b = golden
    for me, other in ((a, b), (b, a)):
        for path, filename in EXPORTS:
            r = await me.admin.call("GET", path)
            assert r.status_code == 200, f"{path}: {r.status_code} {r.text}"
            assert filename in r.headers["content-disposition"]
            assert len(r.text.lstrip("﻿").splitlines()) >= 2, path  # header + own rows
            assert not ids_in(r.text) & set(other.ids.values()), f"{me.name} {path} leaked ids"
            assert not any(e in r.text for e in other.emails), f"{me.name} {path} leaked emails"
            assert other.name not in r.text, f"{me.name} {path} leaked a name"
            assert "temporaryPassword" not in r.text and "emailSent" not in r.text
    # each tenant's exports are in its own audit trail only
    for me in (a, b):
        exported = (
            await me.admin.get("/institution/audit", action="people.faculty.exported")
        ).json()
        assert exported["meta"]["total"] == 1


# ------------------------------------------------------------------ worker
async def test_worker_binds_each_tenant_explicitly(
    golden: tuple[Golden, Golden],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    a, b = golden

    async def states(tenant: TenantData) -> set[str]:
        async with owner_sessions() as session:
            await bind_tenant(session, tenant.id)
            return set((await session.execute(select(OutboxEvent.status))).scalars())

    assert await states(a.tenant) == {"pending"} and await states(b.tenant) == {"pending"}

    # without a tenant context the worker's connection cannot even see the queue
    async with app_sessions() as session:
        assert (await session.execute(text("SELECT count(*) FROM outbox_events"))).scalar_one() == 0

    seen: list[tuple[uuid.UUID, set[uuid.UUID]]] = []

    async def spy(session: AsyncSession, _settings: Any, event: OutboxEvent) -> None:
        visible = set((await session.execute(select(OutboxEvent.tenant_id))).scalars())
        seen.append((event.tenant_id, visible))

    monkeypatch.setattr(outbox_module, "HANDLERS", (spy,))
    settings = make_settings()
    assert await dispatch_tenant(app_sessions, settings, a.tenant.id) >= 1
    assert seen and all(
        tenant == a.tenant.id and visible == {a.tenant.id} for tenant, visible in seen
    )
    assert await states(a.tenant) == {"processed"}
    assert await states(b.tenant) == {"pending"}  # Beta's queue was not touched by Alpha's run

    # a handler failing for one tenant's events does not affect the other tenant
    seen.clear()

    async def flaky(session: AsyncSession, _settings: Any, event: OutboxEvent) -> None:
        if event.tenant_id == b.tenant.id:
            raise RuntimeError("boom")
        seen.append((event.tenant_id, set()))

    monkeypatch.setattr(outbox_module, "HANDLERS", (flaky,))
    results = await dispatch_all(app_sessions, settings)
    assert b.tenant.id in results and results[b.tenant.id] >= 1
    assert await states(b.tenant) == {"pending"}  # retried later, with backoff
    async with owner_sessions() as session:
        await bind_tenant(session, b.tenant.id)
        attempts = set((await session.execute(select(OutboxEvent.attempts))).scalars())
        assert attempts and min(attempts) >= 1
    assert all(tenant != b.tenant.id for tenant, _ in seen)


# ------------------------------------------------------------------ other roles
async def test_staff_of_one_tenant_is_nobody_in_the_other(
    golden: tuple[Golden, Golden], api: AsyncClient
) -> None:
    a, b = golden
    registrar = await make_staff(a.admin, "academic_admin")
    # the same token presented to the other institution is refused (tenant is checked server-side)
    foreign = Client(api, b.tenant, registrar.token)
    for path in ("/students", "/campuses", "/students/export"):
        r = await foreign.call("GET", path)
        assert r.status_code in (401, 403), f"{path}: {r.status_code}"
