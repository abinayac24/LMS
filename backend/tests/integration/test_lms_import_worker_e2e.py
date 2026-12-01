"""API -> Redis queue -> real ARQ worker -> database/storage (opt-in end-to-end check).

Needs a worker process running against the SAME test database, Redis db and storage volume as this
test (see ``docs/CONTENT_IMPORT_EXECUTION_READINESS.md``). Skipped unless ``IMPORT_E2E_WORKER=1``.
The API here is the real FastAPI app (in-process ASGI); the job is consumed by the worker.
"""

import asyncio
import hashlib
import io
import json
import os
import time
import uuid
import zipfile
from collections.abc import Callable
from typing import Any

import pytest
from app.db.tenant_context import bind_tenant
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.integration.conftest import TenantData
from tests.integration.test_institution_people import admin_of
from tests.integration.test_lms_import_packages import storage
from tests.integration.test_lms_import_validation import (
    PDF,
    manifest,
    package,
    row_of,
    staged,
    upload_package,
)

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        os.environ.get("IMPORT_E2E_WORKER") != "1", reason="needs a running ARQ worker"
    ),
]


async def wait_for(
    owner_sessions: async_sessionmaker[AsyncSession],
    t: TenantData,
    pkg: uuid.UUID,
    limit: float = 120,
    done: tuple[str, ...] = ("ready", "failed"),
) -> Any:
    deadline = time.monotonic() + limit
    while time.monotonic() < deadline:
        row = await row_of(owner_sessions, t, pkg)
        if row[0] in done:
            return row
        await asyncio.sleep(1)
    raise AssertionError(f"package did not finish: {await row_of(owner_sessions, t, pkg)}")


async def test_valid_package_goes_through_queue_and_worker(
    api: Any, make_tenant: Callable[..., Any], owner_sessions: async_sessionmaker[AsyncSession]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    pkg = await upload_package(admin, package())
    r = await admin.call("POST", f"/import-packages/{pkg}/validate")
    assert r.status_code == 202, r.text
    status, code, report, digest = await wait_for(owner_sessions, t, pkg)
    assert (status, code) == ("ready", None)
    assert digest == hashlib.sha256(json.dumps(manifest()).encode()).hexdigest()
    assert report["counts"]["lessons"] == 2 and report["entries"] == 3 and report["errors"] == []
    assert await storage().get(staged(t, pkg, "files/guide.pdf")) == PDF
    async with owner_sessions() as s:
        await bind_tenant(s, t.id)
        rows = (
            await s.execute(
                text("SELECT action, outcome FROM audit_events WHERE action LIKE 'lms.import%'")
            )
        ).all()
        assert sorted(tuple(r) for r in rows) == [
            ("lms.import_package.uploaded", "success"),
            ("lms.import_package.validated", "success"),
        ]
        for table in ("courses", "course_modules", "course_lessons", "content_files"):
            assert (await s.execute(text(f"SELECT count(*) FROM {table}"))).scalar_one() == 0  # noqa: S608


async def test_invalid_package_fails_cleanly_in_the_worker(
    api: Any, make_tenant: Callable[..., Any], owner_sessions: async_sessionmaker[AsyncSession]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    # manifest.json and welcome.md are extracted BEFORE the bad PDF is reached, so this proves
    # that partially staged files are removed
    bad = io.BytesIO()
    with zipfile.ZipFile(bad, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("manifest.json", json.dumps(manifest()))
        archive.writestr("lessons/welcome.md", "# Welcome\n")
        archive.writestr("files/guide.pdf", b"definitely not a pdf")
    pkg = await upload_package(admin, bad.getvalue())
    assert (await admin.call("POST", f"/import-packages/{pkg}/validate")).status_code == 202
    status, code, report, _ = await wait_for(owner_sessions, t, pkg)
    assert (status, code) == ("failed", "FILE_CONTENT_MISMATCH")
    assert report["errors"][0]["code"] == "FILE_CONTENT_MISMATCH"
    for path in ("manifest.json", "lessons/welcome.md", "files/guide.pdf"):
        assert not await storage().exists(staged(t, pkg, path)), path
    async with owner_sessions() as s:
        await bind_tenant(s, t.id)
        failed = (
            await s.execute(
                text(
                    "SELECT outcome FROM audit_events "
                    "WHERE action = 'lms.import_package.validation_failed'"
                )
            )
        ).all()
        assert [r[0] for r in failed] == ["failed"]
        events = (
            await s.execute(
                text(
                    "SELECT count(*) FROM outbox_events WHERE event_type LIKE 'lms.import_package.valid%'"
                )
            )
        ).scalar_one()
        assert events == 0  # a failure is audited but never emitted


async def test_import_goes_through_queue_and_worker_and_retry_after_interruption(
    api: Any, make_tenant: Callable[..., Any], owner_sessions: async_sessionmaker[AsyncSession]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    pkg = await upload_package(admin, package())
    assert (await admin.call("POST", f"/import-packages/{pkg}/validate")).status_code == 202
    assert (await wait_for(owner_sessions, t, pkg))[0] == "ready"

    # an interrupted/broken import first: the staged manifest disappears before the job runs
    manifest_key = staged(t, pkg, "manifest.json")
    original = await storage().get(manifest_key)
    await storage().put(manifest_key, b"{}")
    r = await admin.call("POST", f"/import-packages/{pkg}/import")
    assert r.status_code == 202, r.text
    status, code, _, _ = await wait_for(owner_sessions, t, pkg, done=("failed", "completed"))
    assert (status, code) == ("failed", "IMPORT_STAGING_MISSING")
    async with owner_sessions() as s:
        await bind_tenant(s, t.id)
        for table in ("courses", "course_lessons", "content_files"):
            assert (await s.execute(text(f"SELECT count(*) FROM {table}"))).scalar_one() == 0  # noqa: S608
    # a non-retryable failure cannot be restarted; restore the manifest the way a re-upload would,
    # by resetting the row to ready (test-only) and importing for real
    async with owner_sessions() as s:
        await bind_tenant(s, t.id)
        await s.execute(
            text("UPDATE content_imports SET status = 'ready', error_code = NULL WHERE id = :i"),
            {"i": pkg},
        )
        await s.commit()
    await storage().put(manifest_key, original)
    assert (await admin.call("POST", f"/import-packages/{pkg}/import")).status_code == 202
    status, code, report, _ = await wait_for(owner_sessions, t, pkg, done=("failed", "completed"))
    assert (status, code) == ("completed", None), report
    imp = report["import"]
    assert imp["status"] == "completed" and imp["courseStatus"] == "draft"
    assert imp["counts"]["lessons"] == 2 and imp["counts"]["files"] == 1
    async with owner_sessions() as s:
        await bind_tenant(s, t.id)
        assert (await s.execute(text("SELECT status FROM courses"))).scalars().all() == ["draft"]
        assert (await s.execute(text("SELECT count(*) FROM course_lessons"))).scalar_one() == 2
        assert (await s.execute(text("SELECT count(*) FROM content_files"))).scalar_one() == 1
        actions = sorted(
            r[0]
            for r in await s.execute(
                text("SELECT action FROM audit_events WHERE action LIKE 'lms.%'")
            )
        )
        assert actions.count("lms.course.imported") == 1
        assert actions.count("lms.import_package.import_failed") == 1  # the earlier broken attempt
        events = (
            await s.execute(
                text("SELECT count(*) FROM outbox_events WHERE event_type = 'lms.course.imported'")
            )
        ).scalar_one()
        assert events == 1
