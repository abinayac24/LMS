"""Dataset Setup through the REAL ARQ worker (opt-in; skipped unless ``IMPORT_E2E_WORKER=1``).

Needs a worker running against the SAME test database, Redis db and storage root as this test (see
``test_lms_import_worker_e2e.py``). The first test queues a job, then revokes the package BEFORE the worker is
allowed to start consuming: the harness starts the worker only after the marker file written here exists, so
the worker must re-check governance at the moment it runs. The second test checks that a worker-run import of an
approved package happens exactly once and stays inside its own institution.
"""

import asyncio
import os
import time
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from app.db.tenant_context import bind_tenant
from sqlalchemy import text

from tests.integration.conftest import TenantData, access_token, running_app
from tests.integration.governance_helpers import grant
from tests.integration.test_dataset_governance_api import add_external
from tests.integration.test_dataset_governance_authority_api import gov_path, platform_for
from tests.integration.test_dataset_setup import Sessions, count, make_default_dir, save

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        os.environ.get("IMPORT_E2E_WORKER") != "1", reason="needs a running ARQ worker"
    ),
]

MARKER = Path(os.environ.get("STORAGE_LOCAL_ROOT", "/tmp/lms-test-storage")) / "revoked.marker"  # noqa: S108


async def item_state(owner_sessions: Sessions, t: TenantData, key: str) -> tuple[str, str | None]:
    async with owner_sessions() as s:
        await bind_tenant(s, t.id)
        row = (
            await s.execute(
                text("SELECT status, error_code FROM dataset_setup_items WHERE dataset_key = :k"),
                {"k": key},
            )
        ).first()
    assert row is not None, "no item row"
    return str(row[0]), row[1]


async def wait_item(
    owner_sessions: Sessions, t: TenantData, key: str, limit: float = 240
) -> tuple[str, str | None]:
    deadline = time.monotonic() + limit
    while time.monotonic() < deadline:
        state = await item_state(owner_sessions, t, key)
        if state[0] in ("completed", "failed"):
            return state
        await asyncio.sleep(1)
    raise AssertionError(f"item did not finish: {await item_state(owner_sessions, t, key)}")


async def test_worker_rechecks_governance_and_refuses_a_job_queued_before_revocation(
    make_tenant: Callable[..., Any], owner_sessions: Sessions, tmp_path: Path
) -> None:
    from tests.integration.test_institution_people import Client

    t: TenantData = await make_tenant()
    other: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)
    key = f"wrk-rev-{uuid.uuid4().hex[:8]}"
    sha = add_external(root, key)
    await grant(owner_sessions, root, key, sha)
    MARKER.unlink(missing_ok=True)
    async with running_app(default_dataset_dir=str(root)) as (_, http):
        admin = Client(http, t, await access_token(http, t, "admin"))  # type: ignore[arg-type]
        await save(admin, "default", "manual")
        started = await admin.call("POST", "/dataset-setup/start", {"keys": [key]})
        assert started.status_code == 202, (
            started.text
        )  # approved at this moment: the job is queued
        assert (await item_state(owner_sessions, t, key))[0] not in (
            "completed",
            "failed",
        )  # still waiting
        p = await platform_for(http, owner_sessions)
        await p.ok(
            "POST",
            gov_path(key, "/decision"),
            {"decision": "revoked", "reason": "licence withdrawn after the job was queued"},
            201,
        )
        MARKER.write_text("revoked", encoding="utf-8")  # only now may the worker start consuming
        status, code = await wait_item(owner_sessions, t, key)
    assert (status, code) == ("failed", "GOVERNANCE_BLOCKED")
    for table in ("courses", "course_modules", "course_lessons", "content_files"):
        assert await count(owner_sessions, t, table) == 0, table
    for table in ("courses", "dataset_setup_items", "content_imports"):
        assert await count(owner_sessions, other, table) == 0, table


async def test_worker_imports_an_approved_package_exactly_once_inside_its_own_institution(
    make_tenant: Callable[..., Any], owner_sessions: Sessions, tmp_path: Path
) -> None:
    from tests.integration.test_institution_people import Client

    t: TenantData = await make_tenant()
    other: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)
    key = f"wrk-ok-{uuid.uuid4().hex[:8]}"
    sha = add_external(root, key)
    await grant(owner_sessions, root, key, sha)
    async with running_app(default_dataset_dir=str(root)) as (_, http):
        admin = Client(http, t, await access_token(http, t, "admin"))  # type: ignore[arg-type]
        await save(admin, "default", "manual")
        first = await admin.call("POST", "/dataset-setup/start", {"keys": [key]})
        assert first.status_code == 202, first.text
        again = await admin.call(
            "POST", "/dataset-setup/start", {"keys": [key]}
        )  # duplicate request
        assert again.status_code in (202, 409, 422), again.text
        assert await wait_item(owner_sessions, t, key) == ("completed", None)
        # a repeat after completion must not import a second copy
        late = await admin.call("POST", "/dataset-setup/start", {"keys": [key]})
        assert late.status_code in (202, 409, 422), late.text
        await asyncio.sleep(5)
        assert await item_state(owner_sessions, t, key) == ("completed", None)
    assert await count(owner_sessions, t, "courses") == 1
    assert await count(owner_sessions, t, "dataset_setup_items") == 1
    async with owner_sessions() as s:
        await bind_tenant(s, t.id)
        statuses = (await s.execute(text("SELECT status FROM courses"))).scalars().all()
    assert statuses == ["draft"]  # publishing stays manual
    for table in ("courses", "course_lessons", "dataset_setup_items", "content_imports"):
        assert await count(owner_sessions, other, table) == 0, table


async def test_worker_imports_converter_output_exactly_once_and_keeps_the_structure(
    make_tenant: Callable[..., Any], owner_sessions: Sessions, tmp_path: Path
) -> None:
    """The REAL ARQ worker importing the output of the REAL converter (synthetic Moodle fixture): one course,
    the structure of the package, nothing in another institution."""
    import json

    from tests.integration.test_institution_people import Client
    from tests.integration.test_moodle_converter_e2e import _lesson_titles, build_governed_package

    t: TenantData = await make_tenant()
    other: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)
    key = f"wrk-mdl-{uuid.uuid4().hex[:8]}"
    work = tmp_path / "work"
    work.mkdir()
    sha, manifest, _ = build_governed_package(root, key, work)
    src = json.loads((root / key / "review.json").read_text(encoding="utf-8"))["source"]
    from tests.integration.governance_helpers import platform_admin_id, register

    await register(
        owner_sessions, key, await platform_admin_id(owner_sessions), source=(src["type"], src["reference"])
    )
    await grant(owner_sessions, root, key, sha)
    async with running_app(default_dataset_dir=str(root)) as (_, http):
        admin = Client(http, t, await access_token(http, t, "admin"))  # type: ignore[arg-type]
        await save(admin, "default", "manual")
        first = await admin.call("POST", "/dataset-setup/start", {"keys": [key]})
        assert first.status_code == 202, first.text
        again = await admin.call("POST", "/dataset-setup/start", {"keys": [key]})
        assert again.status_code in (202, 409, 422), again.text
        assert await wait_item(owner_sessions, t, key) == ("completed", None)
        late = await admin.call("POST", "/dataset-setup/start", {"keys": [key]})
        assert late.status_code in (202, 409, 422), late.text
        await asyncio.sleep(5)
        assert await item_state(owner_sessions, t, key) == ("completed", None)
    assert await count(owner_sessions, t, "course_lessons") == len(_lesson_titles(manifest))
    assert await count(owner_sessions, t, "courses") == 1
    assert await count(owner_sessions, t, "dataset_setup_items") == 1
    for table in ("courses", "course_lessons", "dataset_setup_items", "content_imports"):
        assert await count(owner_sessions, other, table) == 0, table
