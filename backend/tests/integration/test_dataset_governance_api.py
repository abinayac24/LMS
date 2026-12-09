"""Governance of externally sourced packages through the real API, Dataset Setup and worker (isolated test database).

Synthetic packages in a temp folder only (never the real ``datasets/`` content). The point: the gate is enforced
BY THE BACKEND (catalogue -> ``import_ready``), so a blocked package cannot be selected, previewed as importable,
started, retried or copied as an update, whatever the UI does; an approved one flows through the unchanged Dataset
Setup / worker / import engine; and tenant isolation, duplicate protection and native packages are unaffected.
"""

import hashlib
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from tests.integration.conftest import TenantData
from tests.integration.governance_helpers import grant
from tests.integration.test_dataset_setup import (
    KEY,
    client_for,
    count,
    make_default_dir,
    run_job,
    save,
)
from tests.integration.test_lms_import_course import q
from tests.integration.test_lms_import_validation import manifest, package
from tests.test_dataset_governance_units import ingestion, review, seal

pytestmark = pytest.mark.integration

Sessions = async_sessionmaker[AsyncSession]
EXTERNAL = "moodle-conv"


@pytest.fixture(autouse=True)
async def _migration_0020_applied(owner_engine: AsyncEngine) -> None:
    async with owner_engine.connect() as conn:
        present = (
            await conn.execute(text("SELECT to_regclass('public.dataset_setup_items') IS NOT NULL"))
        ).scalar_one()
    if not present:
        pytest.skip("migration 0020 is not applied to this database")


def add_external(
    root: Path,
    key: str = EXTERNAL,
    *,
    approved: bool = True,
    mutate: Callable[[dict[str, Any]], None] | None = None,
) -> str:
    """An externally sourced package (carries the converter's ingestion block) and, optionally, its sealed review."""
    doc = manifest(code="EXT101", title="Converted Course")
    doc["extensions"] = ingestion()
    data = package(doc)
    name = f"{key}-v1.0.zip"
    dist = root / key / "dist"
    dist.mkdir(parents=True)
    (dist / name).write_bytes(data)
    sha = hashlib.sha256(data).hexdigest()
    (dist / f"{name}.sha256").write_text(f"{sha}  {name}\n", encoding="ascii")
    if approved:
        record = review(sha, seal=False)
        if mutate:
            mutate(record)
        (root / key / "review.json").write_text(json.dumps(seal(record)), encoding="utf-8")
    return sha


async def entry(admin: Any, key: str) -> dict[str, Any]:
    return next(r for r in await admin.ok("GET", "/dataset-catalog") if r["key"] == key)


async def test_catalogue_exposes_governance_and_native_entries_stay_exempt(
    make_tenant: Callable[..., Any], tmp_path: Path
) -> None:
    t: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)
    add_external(root, approved=False)
    async with client_for(root, t) as admin:
        native = await entry(admin, KEY)
        assert native["importReady"] is True and native["governance"] == {
            "required": False,
            "status": "not_required",
            "approved": True,
        }
        assert native["source"] is None
        blocked = await entry(admin, EXTERNAL)
        assert blocked["importReady"] is False and blocked["availability"] == "unavailable"
        assert [p["code"] for p in blocked["problems"]] == ["GOVERNANCE_REVIEW_MISSING"]
        assert "review" in blocked["problems"][0]["message"].lower()
        g = blocked["governance"]
        assert (
            g["required"]
            and g["status"] == "pending"
            and not g["approved"]
            and g["version"] == "2026-12-governance-1"
        )
        detail = await admin.ok("GET", f"/dataset-catalog/{EXTERNAL}")
        assert (
            detail["governance"]["errors"][0]["code"] == "REVIEW_MISSING"
            and detail["checksum"]["status"] == "verified"
        )


async def test_a_blocked_package_cannot_be_previewed_selected_or_started(
    make_tenant: Callable[..., Any], owner_sessions: Sessions, tmp_path: Path
) -> None:
    t: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)
    add_external(root, approved=False)
    async with client_for(root, t) as admin:
        await save(admin, "default", "manual")
        preview = await admin.ok("POST", "/dataset-setup/preview", {"keys": [EXTERNAL]})
        assert preview["summary"]["canStart"] is False and preview["summary"]["unavailable"] == 1
        row = next(r for r in preview["datasets"] if r["key"] == EXTERNAL)
        assert row["action"] == "unavailable" and "review" in (row["reason"] or "").lower()
        refused = await admin.call("POST", "/dataset-setup/start", {"keys": [EXTERNAL]})
        assert (
            refused.status_code == 422
            and refused.json()["error"]["code"] == "DATASET_NOT_AVAILABLE"
        )
        # starting "everything import-ready" must not sneak the blocked package in
        started = await admin.call("POST", "/dataset-setup/start")
        assert started.status_code == 202
        assert {i["key"] for i in started.json()["data"]["items"]} == {KEY}
    assert await count(owner_sessions, t, "dataset_setup_items") == 1  # only the native one
    assert await count(owner_sessions, t, "courses") == 0


@pytest.mark.parametrize(
    ("label", "mutate", "problem"),
    [
        ("rights", lambda r: r["rights"].pop("grantReference"), "GOVERNANCE_RIGHTS"),
        ("malware", lambda r: r["malware"].update(status="infected"), "GOVERNANCE_MALWARE"),
        ("privacy", lambda r: r["privacy"].update(findings=[]), "GOVERNANCE_PRIVACY"),
        ("unsupported", lambda r: r["unsupported"].pop(), "GOVERNANCE_UNSUPPORTED"),
        ("incomplete", lambda r: r.update(conversion={}), "GOVERNANCE_COMPLETENESS"),
    ],
)
async def test_each_failed_gate_blocks_the_start_with_a_readable_reason(
    make_tenant: Callable[..., Any],
    owner_sessions: Sessions,
    tmp_path: Path,
    label: str,
    mutate: Callable[[dict[str, Any]], None],
    problem: str,
) -> None:
    t: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)
    add_external(root, mutate=mutate)
    async with client_for(root, t) as admin:
        row = await entry(admin, EXTERNAL)
        assert row["importReady"] is False and problem in [p["code"] for p in row["problems"]], (
            label
        )
        assert all(
            p["message"] != p["code"] for p in row["problems"]
        )  # an explanation, never a bare code
        await save(admin, "default", "manual")
        assert (
            await admin.call("POST", "/dataset-setup/start", {"keys": [EXTERNAL]})
        ).status_code == 422
    assert await count(owner_sessions, t, "content_imports") == 0


async def test_an_approved_package_imports_as_a_draft_through_the_unchanged_engine_for_one_institution_only(
    make_tenant: Callable[..., Any],
    owner_sessions: Sessions,
    app_sessions: Sessions,
    tmp_path: Path,
) -> None:
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)
    sha = add_external(root)
    await grant(owner_sessions, root, EXTERNAL, sha)
    async with client_for(root, a) as admin_a, client_for(root, b) as admin_b:
        row = await entry(admin_a, EXTERNAL)
        assert (
            row["importReady"] is True
            and row["governance"]["status"] == "approved"
            and row["checksum"]["sha256"] == sha
        )
        assert (
            row["governance"]["unsupported"]["total"] == 2
            and row["governance"]["conversion"]["complete"] is False
        )
        await save(admin_a, "default", "manual")
        started = await admin_a.call("POST", "/dataset-setup/start", {"keys": [EXTERNAL]})
        assert started.status_code == 202, started.text
        item = started.json()["data"]["items"][0]
        assert await run_job(app_sessions, root, a, item) == "completed"
        # one draft course in A, nothing in B, and B's catalogue view says not imported
        rows = await q(owner_sessions, a, "SELECT code, status FROM courses")
        assert [tuple(r) for r in rows] == [
            ("EXT101", "draft")
        ]  # imported as a DRAFT; publishing stays manual
        assert (
            await count(owner_sessions, b, "courses") == 0
            and await count(owner_sessions, b, "dataset_setup_items") == 0
        )
        assert (await entry(admin_b, EXTERNAL))["institution"]["status"] == "not_imported"
        # a second start does not duplicate (existing unique guard)
        again = await admin_a.call("POST", "/dataset-setup/start", {"keys": [EXTERNAL]})
        assert again.status_code in (202, 409, 422)
        assert await count(owner_sessions, a, "courses") == 1


async def test_replacing_the_zip_after_review_blocks_the_package_and_a_new_review_restores_it(
    make_tenant: Callable[..., Any], owner_sessions: Sessions, tmp_path: Path
) -> None:
    t: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)
    old = add_external(root)
    await grant(owner_sessions, root, EXTERNAL, old)
    async with client_for(root, t) as admin:
        assert (await entry(admin, EXTERNAL))["importReady"] is True
        # a different ZIP replaces the package; its sidecar is regenerated, the old review stays
        doc = manifest(code="EXT101", title="Converted Course v2")
        doc["extensions"] = ingestion()
        data = package(doc)
        zip_path = next((root / EXTERNAL / "dist").glob("*.zip"))
        zip_path.write_bytes(data)
        new = hashlib.sha256(data).hexdigest()
        Path(str(zip_path) + ".sha256").write_text(f"{new}  {zip_path.name}\n", encoding="ascii")
        assert new != old
        stale = await entry(admin, EXTERNAL)
        assert stale["importReady"] is False and stale["governance"]["status"] == "stale"
        assert [p["code"] for p in stale["problems"]] == ["GOVERNANCE_REVIEW_STALE"]
        assert (
            await admin.call("POST", "/dataset-setup/start", {"keys": [EXTERNAL]})
        ).status_code in (409, 422)
        # approving the NEW package restores it
        (root / EXTERNAL / "review.json").write_text(
            json.dumps(seal(review(new, seal=False))), encoding="utf-8"
        )
        # the new review alone is not enough: the authenticated approval and scan belong to the OLD bytes
        assert (await entry(admin, EXTERNAL))["importReady"] is False
        await grant(owner_sessions, root, EXTERNAL, new)
        assert (await entry(admin, EXTERNAL))["importReady"] is True


async def test_students_still_cannot_browse_the_catalogue_and_governance_is_not_a_bypass(
    make_tenant: Callable[..., Any], tmp_path: Path
) -> None:
    t: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)
    add_external(root)
    async with client_for(root, t, "student") as student:
        assert (await student.call("GET", "/dataset-catalog")).status_code == 403
        assert (await student.call("GET", f"/dataset-catalog/{EXTERNAL}")).status_code == 403
        assert (
            await student.call("POST", "/dataset-setup/start", {"keys": [EXTERNAL]})
        ).status_code == 403


async def test_no_tenant_or_backup_identifier_leaks_into_the_governance_response(
    make_tenant: Callable[..., Any], tmp_path: Path
) -> None:
    t: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)
    add_external(root)
    async with client_for(root, t) as admin:
        body = json.dumps(await admin.ok("GET", f"/dataset-catalog/{EXTERNAL}"))
        assert (
            str(t.id) not in body
        )  # the catalogue is platform data: no tenant id anywhere in an entry
        assert ".mbz" not in body  # and no backup file name
