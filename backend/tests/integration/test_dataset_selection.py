"""Dataset selection and combined import (start/retry with ``keys``, ``POST /dataset-setup/preview``).

Packages are SYNTHETIC ones written to a temp folder, never the real ``datasets/`` content. Jobs run
in-process like in ``test_dataset_setup.py``, whose helpers are reused.
"""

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

pytestmark = pytest.mark.integration

JAVA = "java-basics"


def two_dataset_root(tmp_path: Path) -> Path:
    root = make_default_dir(tmp_path)
    add_dataset(root, JAVA, "JAV-101", "Java Basics", {"subject": "Programming"})
    return root


def by_key(rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {r["key"]: r for r in rows}


async def test_preview_is_read_only_and_reports_every_selected_dataset(
    make_tenant: Callable[..., Any], owner_sessions: Sessions, tmp_path: Path
) -> None:
    t: TenantData = await make_tenant()
    root = two_dataset_root(tmp_path)
    async with client_for(root, t) as admin:
        await save(admin, "default", "manual")
        got = await admin.ok("POST", "/dataset-setup/preview", {"keys": [KEY, JAVA, "nope"]})
        rows = by_key(got["datasets"])
        assert rows[KEY]["action"] == "will_import" and rows[JAVA]["action"] == "will_import"
        assert rows["nope"]["action"] == "unavailable" and rows["nope"]["reason"]
        assert rows[JAVA]["courseCode"] == "JAV-101" and rows[JAVA]["sha256"]
        assert got["summary"]["selected"] == 3 and got["summary"]["unavailable"] == 1
        assert got["summary"]["canStart"] is False  # one unavailable key blocks the whole request
        ok = await admin.ok("POST", "/dataset-setup/preview", {"keys": [KEY, JAVA, KEY]})
        assert ok["summary"]["selected"] == 2 and ok["summary"]["canStart"] is True  # de-duplicated
        assert (await admin.call("POST", "/dataset-setup/preview", {"keys": []})).status_code == 400
    assert await count(owner_sessions, t, "dataset_setup_items") == 0  # previews wrote nothing
    assert await count(owner_sessions, t, "content_imports") == 0


async def test_invalid_and_empty_selections_are_rejected_before_anything_is_scheduled(
    make_tenant: Callable[..., Any], owner_sessions: Sessions, tmp_path: Path
) -> None:
    t: TenantData = await make_tenant()
    root = two_dataset_root(tmp_path)
    async with client_for(root, t) as admin:
        await save(admin, "default", "manual")
        bad = await admin.call("POST", "/dataset-setup/start", {"keys": [KEY, "nope"]})
        assert bad.status_code == 422
        assert bad.json()["error"]["code"] == "DATASET_NOT_AVAILABLE"
        assert (await admin.call("POST", "/dataset-setup/start", {"keys": []})).status_code == 400
        assert (
            await admin.call("POST", "/dataset-setup/retry", {"keys": ["nope"]})
        ).status_code == 422
    assert await count(owner_sessions, t, "dataset_setup_items") == 0
    assert await count(owner_sessions, t, "content_imports") == 0  # the valid KEY was NOT started


async def test_a_selected_subset_then_a_combined_import_never_duplicates(
    make_tenant: Callable[..., Any],
    owner_sessions: Sessions,
    app_sessions: Sessions,
    tmp_path: Path,
) -> None:
    t: TenantData = await make_tenant()
    root = two_dataset_root(tmp_path)
    async with client_for(root, t) as admin:
        await save(admin, "default", "manual")
        r = await admin.call("POST", "/dataset-setup/start", {"keys": [JAVA]})
        assert r.status_code == 202
        items = by_key(r.json()["data"]["items"])
        assert set(items) == {JAVA}  # only the chosen dataset was started
        assert await run_job(app_sessions, root, t, items[JAVA]) == "completed"

        both = await admin.call("POST", "/dataset-setup/start", {"keys": [KEY, JAVA]})
        assert both.status_code == 202
        items = by_key(both.json()["data"]["items"])
        assert set(items) == {KEY, JAVA}
        assert items[JAVA]["attempts"] == 1 and items[JAVA]["status"] == "completed"  # untouched
        assert items[KEY]["attempts"] == 1 and items[KEY]["status"] == "pending"
        assert await run_job(app_sessions, root, t, items[KEY]) == "completed"

        again = await admin.call("POST", "/dataset-setup/start", {"keys": [KEY, JAVA]})
        done = by_key(again.json()["data"]["items"])
        assert done[KEY]["attempts"] == 1 and done[JAVA]["attempts"] == 1  # nothing re-imported
        assert again.json()["data"]["status"] == "completed"

        preview = await admin.ok("POST", "/dataset-setup/preview", {"keys": [KEY, JAVA]})
        assert {r["action"] for r in preview["datasets"]} == {"already_imported"}
        assert preview["summary"]["canStart"] is False  # nothing left to do
        state = await admin.ok("GET", "/dataset-setup")
        history = by_key(state["items"])
        assert history[JAVA]["datasetVersion"] == "2.0"
        for key in (KEY, JAVA):
            row = history[key]
            assert row["packageSha256"] and row["createdAt"] and row["updatedAt"]
            assert row["courseStatus"] == "draft" and row["updateAvailable"] is False
    assert await count(owner_sessions, t, "courses") == 2
    assert await count(owner_sessions, t, "content_imports") == 2
    assert await count(owner_sessions, t, "dataset_setup_items") == 2


async def test_one_institutions_selection_does_not_touch_another_and_students_are_refused(
    make_tenant: Callable[..., Any],
    owner_sessions: Sessions,
    app_sessions: Sessions,
    tmp_path: Path,
) -> None:
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    root = two_dataset_root(tmp_path)
    async with client_for(root, a) as admin_a, client_for(root, b) as admin_b:
        await save(admin_a, "default", "manual")
        started = await admin_a.call("POST", "/dataset-setup/start", {"keys": [JAVA]})
        assert started.status_code == 202
        # B sees the same catalogue and its own untouched state
        assert JAVA in {r["key"] for r in await admin_b.ok("GET", "/dataset-catalog")}
        seen = await admin_b.ok("POST", "/dataset-setup/preview", {"keys": [JAVA]})
        assert seen["datasets"][0]["action"] == "will_import"
        assert (await admin_b.ok("GET", "/dataset-setup"))["items"] == []
    assert await count(owner_sessions, b, "dataset_setup_items") == 0
    assert await count(owner_sessions, b, "content_imports") == 0
    async with client_for(root, a, "student") as student:
        for path in ("/dataset-setup/preview", "/dataset-setup/start", "/dataset-setup/retry"):
            assert (await student.call("POST", path, {"keys": [JAVA]})).status_code == 403
