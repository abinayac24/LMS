"""Dataset Catalogue API: platform-wide entries, per-institution state, search and access rules.

The catalogue itself needs no migration. Only the per-institution ``institution`` state reads
``dataset_setup_items`` (migration 0020), so the one test that exercises it skips until that table
exists. Packages are SYNTHETIC ones written to a temp folder, never the real ``datasets/`` content.

(Written but not executed when authored: the task that created them forbade running tests.)
"""

import hashlib
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from tests.integration.conftest import TenantData
from tests.integration.test_dataset_setup import KEY, client_for, make_default_dir, post, save
from tests.integration.test_lms_import_validation import manifest, package

pytestmark = pytest.mark.integration


def add_dataset(
    root: Path, key: str, code: str, title: str, meta: dict[str, Any] | None = None
) -> None:
    dist = root / key / "dist"
    dist.mkdir(parents=True)
    doc = manifest(code=code, title=title)
    data = package(doc)
    name = f"{key}-v2.0.zip"
    (dist / name).write_bytes(data)
    (dist / f"{name}.sha256").write_text(f"{hashlib.sha256(data).hexdigest()}  {name}\n")
    if meta is not None:
        (root / key / "catalog.json").write_text(json.dumps(meta), encoding="utf-8")


def without_state(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [{k: v for k, v in r.items() if k != "institution"} for r in rows]


async def test_the_catalogue_is_platform_wide_and_identical_for_every_institution(
    make_tenant: Callable[..., Any], tmp_path: Path
) -> None:
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)
    async with client_for(root, a) as admin_a:
        rows_a = await admin_a.ok("GET", "/dataset-catalog")
    async with client_for(root, b) as admin_b:
        rows_b = await admin_b.ok("GET", "/dataset-catalog")
    assert [r["key"] for r in rows_a] == [KEY] and without_state(rows_a) == without_state(rows_b)
    row = rows_a[0]
    assert row["availability"] == "available" and row["importReady"] is True
    assert row["checksum"]["status"] == "verified" and len(row["checksum"]["sha256"]) == 64
    assert row["validation"]["status"] == "valid" and row["validation"]["issues"] == []
    assert row["courseCode"] == "CS101" and row["title"] == "Test Default"
    assert row["counts"]["lessons"] == 2 and row["problems"] == []


async def test_detail_search_filters_and_unavailable_entries(
    make_tenant: Callable[..., Any], tmp_path: Path
) -> None:
    t: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)
    add_dataset(
        root,
        "java-basics",
        "JAV-101",
        "Java Basics",
        {"subject": "Programming", "level": "Beginner"},
    )
    add_dataset(
        root,
        "db-intro",
        "DBM-201",
        "Database Intro",
        {"subject": "Databases", "level": "Intermediate"},
    )
    (root / "db-intro" / "dist" / "db-intro-v2.0.zip.sha256").write_text("0" * 64)  # damaged
    async with client_for(root, t) as admin:
        everything = await admin.call("GET", "/dataset-catalog")
        body = everything.json()
        assert {r["key"] for r in body["data"]} == {KEY, "java-basics", "db-intro"}
        assert body["meta"]["catalogTotal"] == 3 and body["meta"]["importReady"] == 2
        assert body["meta"]["subjects"] == ["Databases", "Programming"]
        assert body["meta"]["institutionStateAvailable"] in (True, False)

        found = await admin.ok("GET", "/dataset-catalog", params={"q": "java"})
        assert [r["key"] for r in found] == ["java-basics"]
        assert [
            r["key"] for r in await admin.ok("GET", "/dataset-catalog", params={"q": "JAV-101"})
        ] == ["java-basics"]
        assert [
            r["key"]
            for r in await admin.ok("GET", "/dataset-catalog", params={"subject": "databases"})
        ] == ["db-intro"]
        assert [
            r["key"]
            for r in await admin.ok("GET", "/dataset-catalog", params={"level": "Beginner"})
        ] == ["java-basics"]
        unavailable = await admin.ok(
            "GET", "/dataset-catalog", params={"availability": "unavailable"}
        )
        assert [r["key"] for r in unavailable] == ["db-intro"]
        assert [p["code"] for p in unavailable[0]["problems"]] == ["CHECKSUM_MISMATCH"]
        assert (
            await admin.ok("GET", "/dataset-catalog", params={"q": "nothing-matches-this"})
        ) == []

        detail = await admin.ok("GET", "/dataset-catalog/java-basics")
        assert detail["version"] == "2.0" and detail["filename"] == "java-basics-v2.0.zip"
        assert [m["title"] for m in detail["outline"]] == ["Basics"]
        assert [(v["version"], v["current"]) for v in detail["versions"]] == [("2.0", True)]
        assert detail["checksum"]["sha256"] and detail["formatVersion"] == "1.0"

        assert (await admin.call("GET", "/dataset-catalog/does-not-exist")).status_code == 404
        coding = await admin.call("GET", "/dataset-catalog", params={"domain": "coding"})
        assert (
            coding.json()["data"] == [] and "No coding datasets" in coding.json()["meta"]["message"]
        )
        assert (
            await admin.call("GET", "/dataset-catalog", params={"availability": "bogus"})
        ).status_code == 400  # the platform maps request-validation errors to 400


async def test_only_users_who_may_use_dataset_setup_can_browse_the_catalogue(
    make_tenant: Callable[..., Any], tmp_path: Path
) -> None:
    t: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)
    async with client_for(root, t, "student") as student:
        assert (await student.call("GET", "/dataset-catalog")).status_code == 403
        assert (await student.call("GET", f"/dataset-catalog/{KEY}")).status_code == 403


async def test_import_state_is_per_institution_and_listing_imports_nothing(
    make_tenant: Callable[..., Any], owner_engine: AsyncEngine, tmp_path: Path
) -> None:
    async with owner_engine.connect() as conn:
        present = (
            await conn.execute(text("SELECT to_regclass('public.dataset_setup_items') IS NOT NULL"))
        ).scalar_one()
    if not present:
        pytest.skip("migration 0020 (alembic/proposed) is not applied to this database")
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)
    async with client_for(root, a) as admin_a, client_for(root, b) as admin_b:
        before = (await admin_a.ok("GET", "/dataset-catalog"))[0]
        assert (
            before["institution"] == {"status": "not_imported"}
            or before["institution"]["status"] == "not_imported"
        )
        # browsing created nothing
        assert (await admin_a.ok("GET", "/dataset-setup"))["items"] == []

        await save(admin_a, "default", "manual")
        await post(admin_a, "start")  # only institution A starts an import
        mine = (await admin_a.ok("GET", f"/dataset-catalog/{KEY}"))["institution"]
        theirs = (await admin_b.ok("GET", f"/dataset-catalog/{KEY}"))["institution"]
        assert mine["status"] in ("queued", "processing", "imported", "failed")
        assert theirs["status"] == "not_imported"  # B's view is unaffected by A's import
        assert (await admin_b.ok("GET", "/dataset-setup"))["items"] == []
        assert mine["updateAvailable"] is False
