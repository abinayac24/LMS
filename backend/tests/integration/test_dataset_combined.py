"""Combined datasets, provider gating and tenant isolation through the real API.

Catalogue folders are SYNTHETIC (tmp_path); the real ``datasets/`` content is never read. Jobs run
in-process through the helpers of ``test_dataset_setup``. Needs migration 0020 (and 0021 for history)
like the other dataset-setup integration tests.

(Written but not executed when authored: the task that created them forbade running tests.)
"""

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tests.integration.conftest import TenantData
from tests.integration.test_dataset_catalog_api import add_dataset
from tests.integration.test_dataset_setup import (
    KEY,
    Sessions,
    client_for,
    count,
    make_default_dir,
    run_job,
    save,
)
from tests.integration.test_lms_import_course import execute, q

pytestmark = pytest.mark.integration

JAVA = "java-basics"
BUNDLE = "programming-bundle"


def write_meta(root: Path, key: str, meta: dict[str, Any]) -> None:
    (root / key).mkdir(parents=True, exist_ok=True)
    (root / key / "catalog.json").write_text(json.dumps(meta), encoding="utf-8")


def bundle_root(tmp_path: Path, components: list[dict[str, Any]] | None = None) -> Path:
    root = make_default_dir(tmp_path)
    add_dataset(root, JAVA, "JAV-101", "Java Basics", {"subject": "Programming"})
    write_meta(
        root,
        BUNDLE,
        {
            "title": "Programming bundle",
            "kind": "combined",
            "category": "Programming",
            "components": components if components is not None else [{"key": KEY}, {"key": JAVA}],
        },
    )
    return root


def by_key(rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {r["key"]: r for r in rows}


async def test_combined_dataset_is_listed_identically_for_every_institution(
    make_tenant: Callable[..., Any], tmp_path: Path
) -> None:
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    root = bundle_root(tmp_path)
    async with client_for(root, a) as admin_a, client_for(root, b) as admin_b:
        rows_a = by_key(await admin_a.ok("GET", "/dataset-catalog"))
        rows_b = by_key(await admin_b.ok("GET", "/dataset-catalog"))
        assert set(rows_a) == set(rows_b) == {KEY, JAVA, BUNDLE}
        bundle = rows_a[BUNDLE]
        assert bundle["kind"] == "combined" and bundle["importReady"] is True
        assert [c["key"] for c in bundle["components"]] == [KEY, JAVA]
        assert all(c["available"] for c in bundle["components"])
        assert bundle["importSupported"] is True
        only = await admin_a.ok("GET", "/dataset-catalog?kind=combined")
        assert [r["key"] for r in only] == [BUNDLE]
        plain = await admin_a.ok("GET", "/dataset-catalog?kind=dataset")
        assert BUNDLE not in {r["key"] for r in plain}


async def test_combined_import_creates_each_component_once_and_status_follows_the_parts(
    make_tenant: Callable[..., Any],
    owner_sessions: Sessions,
    app_sessions: Sessions,
    tmp_path: Path,
) -> None:
    t: TenantData = await make_tenant()
    root = bundle_root(tmp_path)
    async with client_for(root, t) as admin:
        await save(admin, "default", "manual")
        # one component imported on its own first
        first = await admin.call("POST", "/dataset-setup/start", {"keys": [JAVA]})
        assert first.status_code == 202
        java_item = by_key(first.json()["data"]["items"])[JAVA]
        assert await run_job(app_sessions, root, t, java_item) == "completed"
        state = await admin.ok("GET", "/dataset-setup")
        assert by_key(state["combined"])[BUNDLE]["status"] == "partial"  # one of two parts

        # the combination only adds the missing part; the finished one is untouched
        preview = await admin.ok("POST", "/dataset-setup/preview", {"keys": [BUNDLE]})
        actions = {r["key"]: r["action"] for r in preview["datasets"]}
        assert actions == {KEY: "will_import", JAVA: "already_imported"}
        assert preview["selection"][0]["kind"] == "combined"
        started = await admin.call("POST", "/dataset-setup/start", {"keys": [BUNDLE]})
        assert started.status_code == 202
        items = by_key(started.json()["data"]["items"])
        assert items[JAVA]["attempts"] == 1 and items[JAVA]["status"] == "completed"
        assert items[KEY]["status"] == "pending"
        assert by_key(started.json()["data"]["combined"])[BUNDLE]["status"] == "queued"

        assert await run_job(app_sessions, root, t, items[KEY]) == "completed"
        done = await admin.ok("GET", "/dataset-setup")
        parts = by_key(by_key(done["combined"])[BUNDLE]["components"])
        assert {p["status"] for p in parts.values()} == {"imported"}
        assert by_key(done["combined"])[BUNDLE]["status"] == "imported"

        again = await admin.call("POST", "/dataset-setup/start", {"keys": [BUNDLE, KEY, JAVA]})
        again_items = by_key(again.json()["data"]["items"])
        assert again_items[KEY]["attempts"] == 1 and again_items[JAVA]["attempts"] == 1
    assert await count(owner_sessions, t, "courses") == 2
    assert (
        await count(owner_sessions, t, "dataset_setup_items") == 2
    )  # the bundle has no row of its own
    assert await count(owner_sessions, t, "content_imports") == 2


async def test_a_combination_with_an_unavailable_part_is_refused_whole_and_schedules_nothing(
    make_tenant: Callable[..., Any], owner_sessions: Sessions, tmp_path: Path
) -> None:
    t: TenantData = await make_tenant()
    root = bundle_root(tmp_path, [{"key": KEY}, {"key": "ghost"}])
    async with client_for(root, t) as admin:
        await save(admin, "default", "manual")
        entry = by_key(await admin.ok("GET", "/dataset-catalog"))[BUNDLE]
        assert entry["importReady"] is False
        assert {p["code"] for p in entry["problems"]} >= {"COMPONENT_MISSING"}
        preview = await admin.ok("POST", "/dataset-setup/preview", {"keys": [BUNDLE]})
        assert preview["summary"]["canStart"] is False
        bad = await admin.call("POST", "/dataset-setup/start", {"keys": [BUNDLE]})
        assert bad.status_code == 422 and bad.json()["error"]["code"] == "DATASET_NOT_AVAILABLE"
        # the healthy dataset remains importable on its own
        ok = await admin.call("POST", "/dataset-setup/start", {"keys": [KEY]})
        assert ok.status_code == 202
    assert await count(owner_sessions, t, "dataset_setup_items") == 1


async def test_circular_and_version_conflicting_definitions_are_unavailable(
    make_tenant: Callable[..., Any], tmp_path: Path
) -> None:
    t: TenantData = await make_tenant()
    root = bundle_root(tmp_path, [{"key": KEY, "version": "9.9"}])  # PYF's real version differs
    write_meta(
        root,
        "loop-a",
        {
            "title": "A",
            "kind": "combined",
            "components": [{"key": JAVA}],
            "dependencies": ["loop-b"],
        },
    )
    write_meta(
        root,
        "loop-b",
        {
            "title": "B",
            "kind": "combined",
            "components": [{"key": KEY}],
            "dependencies": ["loop-a"],
        },
    )
    async with client_for(root, t) as admin:
        rows = by_key(await admin.ok("GET", "/dataset-catalog"))
        assert "COMPONENT_VERSION_MISMATCH" in {p["code"] for p in rows[BUNDLE]["problems"]}
        assert "DEPENDENCY_CYCLE" in {p["code"] for p in rows["loop-a"]["problems"]}
        assert rows["loop-a"]["importReady"] is False and rows["loop-b"]["importReady"] is False
        bad = await admin.call("POST", "/dataset-setup/start", {"keys": ["loop-a"]})
        assert bad.status_code == 422


async def test_foreign_provider_entries_are_listed_but_can_never_be_imported(
    make_tenant: Callable[..., Any], owner_sessions: Sessions, tmp_path: Path
) -> None:
    t: TenantData = await make_tenant()
    root = bundle_root(tmp_path)
    write_meta(
        root,
        "ext-exercises",
        {"title": "External exercises", "provider": "some_platform", "domain": "coding"},
    )
    async with client_for(root, t) as admin:
        await save(admin, "default", "default")
        listed = by_key(await admin.ok("GET", "/dataset-catalog?domain=coding"))
        entry = listed["ext-exercises"]
        assert entry["importReady"] is False and entry["importSupported"] is False
        assert "PROVIDER_UNAVAILABLE" in {p["code"] for p in entry["problems"]}
        assert "ext-exercises" not in {r["key"] for r in await admin.ok("GET", "/dataset-catalog")}
        providers = {p["name"]: p for p in await admin.ok("GET", "/dataset-providers")}
        assert providers["native_course"]["importSupported"] is True
        assert "some_platform" not in providers
        bad = await admin.call("POST", "/dataset-setup/start", {"keys": ["ext-exercises"]})
        assert bad.status_code == 422 and bad.json()["error"]["code"] == "DATASET_NOT_AVAILABLE"
        # a start with no selection still imports only the real native datasets
        everything = await admin.call("POST", "/dataset-setup/start")
        assert everything.status_code == 202
        assert set(by_key(everything.json()["data"]["items"])) == {KEY, JAVA}
    assert await count(owner_sessions, t, "dataset_setup_items") == 2


async def test_one_institutions_combined_import_never_changes_another_and_students_are_refused(
    make_tenant: Callable[..., Any],
    owner_sessions: Sessions,
    app_sessions: Sessions,
    tmp_path: Path,
) -> None:
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    root = bundle_root(tmp_path)
    async with client_for(root, a) as admin_a, client_for(root, b) as admin_b:
        await save(admin_a, "default", "manual")
        started = await admin_a.call("POST", "/dataset-setup/start", {"keys": [BUNDLE]})
        assert started.status_code == 202
        for item in started.json()["data"]["items"]:
            assert await run_job(app_sessions, root, a, item) == "completed"
        seen_b = await admin_b.ok("GET", "/dataset-setup")
        assert seen_b["items"] == []
        assert by_key(seen_b["combined"])[BUNDLE]["status"] == "not_imported"
        cat_b = by_key(await admin_b.ok("GET", "/dataset-catalog"))
        assert cat_b[BUNDLE]["institution"]["status"] == "not_imported"
        cat_a = by_key(await admin_a.ok("GET", "/dataset-catalog"))
        assert cat_a[BUNDLE]["institution"]["status"] == "imported"
        detail = await admin_b.ok("GET", f"/dataset-catalog/{BUNDLE}")
        assert {c["status"] for c in detail["institution"]["components"]} == {"not_imported"}
    for table in ("dataset_setup_items", "content_imports", "courses"):
        assert await count(owner_sessions, b, table) == 0
    async with client_for(root, a, "student") as student:
        for path in ("/dataset-catalog", "/dataset-providers"):
            assert (await student.call("GET", path)).status_code == 403
        assert (
            await student.call("POST", "/dataset-setup/start", {"keys": [BUNDLE]})
        ).status_code == 403


async def test_retrying_a_combined_dataset_reruns_only_the_failed_component(
    make_tenant: Callable[..., Any],
    owner_sessions: Sessions,
    app_sessions: Sessions,
    tmp_path: Path,
) -> None:
    t: TenantData = await make_tenant()
    root = bundle_root(tmp_path)
    async with client_for(root, t) as admin:
        # an unrelated course already uses the Java package's code: ONLY that component fails
        await admin.ok("POST", "/courses", {"title": "Taken", "code": "JAV-101"}, status=201)
        await save(admin, "default", "manual")
        started = await admin.call("POST", "/dataset-setup/start", {"keys": [BUNDLE]})
        assert started.status_code == 202
        items = by_key(started.json()["data"]["items"])
        assert await run_job(app_sessions, root, t, items[KEY]) == "completed"
        assert await run_job(app_sessions, root, t, items[JAVA]) == "failed"

        mid = await admin.ok("GET", "/dataset-setup")
        parts = by_key(by_key(mid["combined"])[BUNDLE]["components"])
        assert (parts[KEY]["status"], parts[JAVA]["status"]) == ("imported", "failed")
        assert by_key(mid["combined"])[BUNDLE]["status"] == "partial"  # never "imported"
        done_item = by_key(mid["items"])[KEY]
        imports_before = await count(owner_sessions, t, "content_imports")

        # fix the cause, then retry the whole combination
        await execute(owner_sessions, t, "UPDATE courses SET code = 'ZZ999' WHERE code = 'JAV-101'")
        retry = await admin.call("POST", "/dataset-setup/retry", {"keys": [BUNDLE]})
        assert retry.status_code == 202
        after = by_key(retry.json()["data"]["items"])
        assert after[KEY]["attempts"] == 1  # the finished component is NOT queued again
        assert (
            after[KEY]["status"] == "completed" and after[KEY]["courseId"] == done_item["courseId"]
        )
        assert after[JAVA]["attempts"] == 2
        assert await run_job(app_sessions, root, t, after[JAVA]) == "completed"

        final = await admin.ok("GET", "/dataset-setup")
        assert by_key(final["combined"])[BUNDLE]["status"] == "imported"
        runs = [(r["key"], r["attempt"], r["kind"], r["status"]) for r in final["runs"]]
        assert sorted(runs) == sorted(
            [
                (KEY, 1, "import", "completed"),
                (JAVA, 1, "import", "failed"),
                (JAVA, 2, "retry", "completed"),
            ]
        )
        failed_run = next(r for r in final["runs"] if r["key"] == JAVA and r["attempt"] == 1)
        assert failed_run["errorCode"] == "COURSE_CODE_EXISTS"  # attempt 1 keeps its own failure
    assert await count(owner_sessions, t, "dataset_setup_items") == 2
    assert (
        await count(owner_sessions, t, "content_imports") == imports_before
    )  # reused, no re-upload
    assert {r[0] for r in await q(owner_sessions, t, "SELECT code FROM courses")} == {
        "ZZ999", "JAV-101", "CS101",
    }  # fmt: skip
