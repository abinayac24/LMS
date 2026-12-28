"""Question bank (assessments phase 1): CRUD, immutable versions, permissions, tenant isolation."""

from collections.abc import Callable
from typing import Any

import pytest
from app.db.tenant_context import bind_tenant
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.integration.conftest import TenantData, access_token
from tests.integration.test_institution_people import Client, admin_of

pytestmark = pytest.mark.integration

MCQ = {
    "qtype": "single_mcq",
    "stem": "What is 2 + 2?",
    "options": ["3", "4", "5"],
    "correct": [1],
    "explanation": "Basic addition.",
    "tags": ["Math", "math"],
    "marks": 2,
}


async def test_bank_and_question_lifecycle(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    bank = await admin.ok("POST", "/question-banks", {"name": "Aptitude"}, status=201)
    assert bank["questionCount"] == 0
    dup = await admin.call("POST", "/question-banks", {"name": "aptitude"})
    assert dup.status_code == 409

    q = await admin.ok("POST", f"/question-banks/{bank['id']}/questions", MCQ, status=201)
    assert q["versionNo"] == 1 and q["key"] == {"correct": [1]} and q["tags"] == ["math"]

    edited = await admin.ok(
        "PUT",
        f"/questions/{q['id']}",
        {
            **MCQ,
            "stem": "What is 3 + 3?",
            "options": ["5", "6"],
            "correct": [1],
            "version": q["version"],
        },
    )
    assert edited["versionNo"] == 2 and edited["stem"] == "What is 3 + 3?"
    stale = await admin.call("PUT", f"/questions/{q['id']}", {**MCQ, "version": q["version"]})
    assert stale.status_code == 409 and stale.json()["error"]["code"] == "STALE_VERSION"

    listed = await admin.get(f"/question-banks/{bank['id']}/questions", qtype="single_mcq")
    assert [x["id"] for x in listed.json()["data"]] == [q["id"]]

    archived = await admin.ok(
        "POST", f"/questions/{q['id']}/status", {"status": "archived", "version": edited["version"]}
    )
    assert archived["status"] == "archived"
    assert (await admin.get(f"/question-banks/{bank['id']}/questions")).json()["data"] == []
    banks = (await admin.get("/question-banks")).json()["data"]
    assert banks[0]["questionCount"] == 0


async def test_invalid_questions_are_rejected(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    bank = await admin.ok("POST", "/question-banks", {"name": "B"}, status=201)
    url = f"/question-banks/{bank['id']}/questions"
    assert (await admin.call("POST", url, {**MCQ, "correct": [7]})).status_code == 400
    assert (await admin.call("POST", url, {**MCQ, "qtype": "coding"})).status_code == 400
    assert (await admin.call("POST", url, {**MCQ, "tenantId": "x"})).status_code == 400


async def test_students_cannot_use_the_bank_and_tenants_are_isolated(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    admin_a, admin_b = await admin_of(api, a), await admin_of(api, b)
    bank = await admin_a.ok("POST", "/question-banks", {"name": "Private"}, status=201)
    q = await admin_a.ok("POST", f"/question-banks/{bank['id']}/questions", MCQ, status=201)

    student = Client(api, a, await access_token(api, a, "student"))
    assert (await student.call("GET", "/question-banks")).status_code == 403
    assert (await student.call("GET", f"/questions/{q['id']}")).status_code == 403

    assert (await admin_b.call("GET", f"/questions/{q['id']}")).status_code == 404
    assert (await admin_b.get("/question-banks")).json()["data"] == []


async def test_question_versions_are_immutable_in_the_database(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    bank = await admin.ok("POST", "/question-banks", {"name": "Imm"}, status=201)
    q = await admin.ok("POST", f"/question-banks/{bank['id']}/questions", MCQ, status=201)
    async with app_sessions() as s:
        await bind_tenant(s, t.id)
        with pytest.raises(DBAPIError):
            await s.execute(
                text(
                    "UPDATE question_keys SET key = '{}'::jsonb WHERE question_version_id IN "
                    "(SELECT id FROM question_versions WHERE question_id = :q)"
                ),
                {"q": q["id"]},
            )
