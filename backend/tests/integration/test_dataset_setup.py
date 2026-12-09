"""Dataset Setup (per-institution dataset choice, default-dataset import, retries, isolation).

Needs migration 0020 (``alembic/proposed/0020_dataset_setup.py``): every test is skipped while the
tables do not exist, so the normal suite is unaffected until the migration is reviewed and moved
to ``alembic/versions``. Default datasets here are SYNTHETIC packages written to a temp folder
(never the real ``datasets/`` content) and the jobs run in-process, like the other import tests.
"""

import asyncio
import hashlib
import itertools
import json
import uuid
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import pytest
from app.db.tenant_context import bind_tenant
from app.modules.lms.services import revisions as revision_service
from app.modules.lms.services.import_course import RETRYABLE_CODES
from app.workers import dataset_setup as worker
from app.workers.imports import import_course_package, validate_package
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from tests.integration.conftest import TenantData, access_token, make_settings, running_app
from tests.integration.test_institution_people import Client
from tests.integration.test_lms_course_deletion import TREE, file_first_document
from tests.integration.test_lms_import_course import course_count, execute, q, scalar
from tests.integration.test_lms_import_packages import storage
from tests.integration.test_lms_import_validation import manifest, package, staged, upload_package

pytestmark = pytest.mark.integration

KEY = "pyf-test"
Sessions = async_sessionmaker[AsyncSession]


@pytest.fixture(autouse=True)
async def _migration_0020_applied(owner_engine: AsyncEngine) -> None:
    async with owner_engine.connect() as conn:
        present = (
            await conn.execute(
                text(
                    "SELECT to_regclass('public.dataset_setups') IS NOT NULL "
                    "AND to_regclass('public.dataset_setup_items') IS NOT NULL"
                )
            )
        ).scalar_one()
    if not present:
        pytest.skip("migration 0020 (alembic/proposed) is not applied to this database")


# ------------------------------------------------------------------------------------ helpers
def make_default_dir(
    tmp_path: Path, document: dict[str, Any] | None = None, digest: str | None = None
) -> Path:
    """A catalogue folder with ONE synthetic default dataset (ZIP + sidecar + manifest title)."""
    root = tmp_path / "datasets"
    dist = root / KEY / "dist"
    dist.mkdir(parents=True)
    data = package(document)
    name = f"{KEY}-v1.zip"
    (dist / name).write_bytes(data)
    sha = digest or hashlib.sha256(data).hexdigest()
    (dist / f"{name}.sha256").write_text(f"{sha}  {name}\n", encoding="ascii")
    (root / KEY / "package").mkdir()
    (root / KEY / "package" / "manifest.json").write_text(
        json.dumps({"course": {"title": "Test Default", "code": "CS101"}}), encoding="utf-8"
    )
    return root


@asynccontextmanager
async def client_for(root: Path, t: TenantData, role: str = "admin") -> AsyncIterator[Client]:
    async with running_app(default_dataset_dir=str(root)) as (_, http):
        yield Client(http, t, await access_token(http, t, role))  # type: ignore[arg-type]


async def state(admin: Client) -> Any:
    return await admin.ok("GET", "/dataset-setup")


async def save(admin: Client, courses: str, coding: str, **extra: Any) -> Any:
    return await admin.ok(
        "PUT", "/dataset-setup", {"coursesMode": courses, "codingMode": coding, **extra}
    )


async def post(admin: Client, action: str) -> Any:
    r = await admin.call("POST", f"/dataset-setup/{action}")
    assert r.status_code == 202, r.text
    return r.json()["data"]


async def run_job(sessions: Sessions, root: Path, t: TenantData, item: Any) -> str:
    return await worker.process_item(
        sessions, make_settings(default_dataset_dir=str(root)), t.id, uuid.UUID(item["id"])
    )


async def backdate_items(owner_sessions: Sessions, t: TenantData, hours: int = 2) -> None:
    async with owner_sessions() as s:
        await bind_tenant(s, t.id)
        table = "dataset_setup_items"
        await s.execute(text(f"ALTER TABLE {table} DISABLE TRIGGER trg_{table}_updated_at"))  # noqa: S608
        await s.execute(
            text(f"UPDATE {table} SET updated_at = now() - make_interval(hours => :h)"),  # noqa: S608
            {"h": hours},
        )
        await s.execute(text(f"ALTER TABLE {table} ENABLE TRIGGER trg_{table}_updated_at"))  # noqa: S608
        await s.commit()


async def count(owner_sessions: Sessions, t: TenantData, table: str) -> int:
    return int(await scalar(owner_sessions, t, f"SELECT count(*) FROM {table}"))  # noqa: S608


async def failure_audits(owner_sessions: Sessions, t: TenantData) -> int:
    return int(
        await scalar(
            owner_sessions,
            t,
            "SELECT count(*) FROM audit_events WHERE action = 'lms.import_package.import_failed'",
        )
    )


# ------------------------------------------------------------------- configuration (no import)
async def test_saving_the_choice_imports_nothing_and_validates_input(
    make_tenant: Callable[..., Any], owner_sessions: Sessions, tmp_path: Path
) -> None:
    t: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)
    async with client_for(root, t) as admin:
        s = await state(admin)
        assert s["configured"] is False and s["status"] == "not_configured"
        assert s["items"] == [] and s["coursesMode"] is None
        assert [d["key"] for d in s["defaults"]] == [KEY]
        assert s["defaults"][0]["title"] == "Test Default" and s["defaults"][0]["started"] is False
        assert s["coding"]["defaultAvailable"] is False  # no coding import exists yet

        saved = await save(admin, "default", "manual")
        assert (saved["status"], saved["coursesMode"], saved["codingMode"]) == (
            "saved", "default", "manual",
        )  # fmt: skip
        assert saved["version"] == 1 and saved["items"] == []

        for bad in (
            {"coursesMode": "none", "codingMode": "default"},
            {"coursesMode": "both", "codingMode": "everything"},
            {"coursesMode": "both", "codingMode": "both", "tenantId": str(uuid.uuid4())},
        ):
            r = await admin.call("PUT", "/dataset-setup", bad)
            assert r.status_code in (400, 422), (bad, r.text)
        stale = await admin.call(
            "PUT", "/dataset-setup", {"coursesMode": "both", "codingMode": "both", "version": 99}
        )
        assert stale.status_code == 409 and stale.json()["error"]["code"] == "STALE_VERSION"
        updated = await save(admin, "both", "both", version=1)
        assert updated["version"] == 2

    for table in ("content_imports", "dataset_setup_items", "courses", "content_files"):
        assert await count(owner_sessions, t, table) == 0, table
    assert await count(owner_sessions, t, "dataset_setups") == 1
    actions = await q(
        owner_sessions, t, "SELECT action FROM audit_events WHERE action LIKE 'lms.dataset_setup%'"
    )
    assert {a[0] for a in actions} == {"lms.dataset_setup.configured"}


async def test_courses_and_coding_are_chosen_independently(
    make_tenant: Callable[..., Any], tmp_path: Path
) -> None:
    t: TenantData = await make_tenant()
    async with client_for(make_default_dir(tmp_path), t) as admin:
        for courses, coding in itertools.product(("default", "manual", "both"), repeat=2):
            await save(admin, courses, coding)
            now = await state(admin)
            assert (now["coursesMode"], now["codingMode"]) == (courses, coding)


async def test_processing_needs_a_default_choice_first(
    make_tenant: Callable[..., Any], owner_sessions: Sessions, tmp_path: Path
) -> None:
    t: TenantData = await make_tenant()
    async with client_for(make_default_dir(tmp_path), t) as admin:
        r = await admin.call("POST", "/dataset-setup/start")  # nothing saved yet
        assert r.status_code == 422 and r.json()["error"]["code"] == "DEFAULT_NOT_SELECTED"
        await save(admin, "manual", "manual")
        r = await admin.call("POST", "/dataset-setup/start")
        assert r.status_code == 422 and r.json()["error"]["code"] == "DEFAULT_NOT_SELECTED"
    assert await count(owner_sessions, t, "content_imports") == 0
    assert await count(owner_sessions, t, "dataset_setup_items") == 0


# ----------------------------------------------------------------------- default dataset flow
async def test_default_dataset_goes_through_validation_and_import_as_a_draft_course(
    make_tenant: Callable[..., Any],
    owner_sessions: Sessions,
    app_sessions: Sessions,
    tmp_path: Path,
) -> None:
    t: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)
    expected_sha = hashlib.sha256(package()).hexdigest()
    async with client_for(root, t) as admin:
        await save(admin, "default", "default")
        started = await post(admin, "start")
        assert started["status"] == "processing"
        item = started["items"][0]
        assert (item["status"], item["attempts"], item["key"]) == ("pending", 1, KEY)
        rows = await q(owner_sessions, t, "SELECT status, created_by, sha256 FROM content_imports")
        assert [(r[0], r[1], r[2]) for r in rows] == [
            ("uploaded", t.people["admin"].user_id, expected_sha)
        ]  # the verified default bytes, owned by the admin who started it
        assert await count(owner_sessions, t, "courses") == 0  # nothing imported until the job runs

        assert await run_job(app_sessions, root, t, item) == "completed"
        done = await state(admin)
        assert done["status"] == "completed"
        it = done["items"][0]
        assert it["status"] == "completed" and it["importStatus"] == "completed"
        assert (it["courseCode"], it["courseTitle"]) == ("CS101", "Intro to Programming")
        assert it["courseRemoved"] is False and it["courseId"]
    assert await q(owner_sessions, t, "SELECT status, code FROM courses") == [("draft", "CS101")]
    actions = {r[0] for r in await q(owner_sessions, t, "SELECT action FROM audit_events")}
    assert {"lms.dataset_setup.configured", "lms.dataset_setup.processing_started"} <= actions


async def test_both_keeps_default_and_own_uploads_separate_and_manageable(
    make_tenant: Callable[..., Any],
    owner_sessions: Sessions,
    app_sessions: Sessions,
    tmp_path: Path,
) -> None:
    t: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)
    async with client_for(root, t) as admin:
        await save(admin, "both", "both")
        item = (await post(admin, "start"))["items"][0]
        assert await run_job(app_sessions, root, t, item) == "completed"

        # the institution's own package goes through the EXISTING upload/validate/import API
        own = await upload_package(admin, package(manifest(code="OWN1", title="Our course")))
        assert (await admin.call("POST", f"/import-packages/{own}/validate")).status_code == 202
        settings = make_settings()
        assert await validate_package(app_sessions, settings, t.id, own) == "ready"
        assert (await admin.call("POST", f"/import-packages/{own}/import")).status_code == 202
        assert await import_course_package(app_sessions, settings, t.id, own) == "completed"

        final = await state(admin)
        assert final["coursesMode"] == "both" and final["status"] == "completed"
        assert [i["key"] for i in final["items"]] == [KEY]  # only the default is tracked here
        packages = await admin.ok("GET", "/import-packages")
        assert {p["id"] for p in packages} == {item["importId"], str(own)}
        assert str(own) != final["items"][0]["importId"]
    codes = {r[0] for r in await q(owner_sessions, t, "SELECT code FROM courses")}
    assert codes == {"CS101", "OWN1"}
    assert await count(owner_sessions, t, "dataset_setup_items") == 1


# ----------------------------------------------------------------------- duplicate prevention
async def test_repeated_and_concurrent_starts_never_duplicate_a_dataset(
    make_tenant: Callable[..., Any],
    owner_sessions: Sessions,
    app_sessions: Sessions,
    tmp_path: Path,
) -> None:
    t: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)
    async with client_for(root, t) as admin:
        await save(admin, "default", "default")
        results = await asyncio.gather(
            admin.call("POST", "/dataset-setup/start"), admin.call("POST", "/dataset-setup/start")
        )
        assert [r.status_code for r in results] == [202, 202]
        again = await post(admin, "start")  # already queued: nothing new
        assert again["items"][0]["attempts"] == 1
        assert await count(owner_sessions, t, "content_imports") == 1
        assert await count(owner_sessions, t, "dataset_setup_items") == 1

        item = again["items"][0]
        assert await run_job(app_sessions, root, t, item) == "completed"
        assert await run_job(app_sessions, root, t, item) == "skipped"  # a duplicate job is a no-op
        finished = await post(admin, "start")  # completed datasets are never imported again
        assert finished["status"] == "completed" and finished["items"][0]["attempts"] == 1
        retried = await post(admin, "retry")
        assert retried["items"][0]["status"] == "completed"
    assert await course_count(owner_sessions, t) == 1
    assert await count(owner_sessions, t, "content_imports") == 1
    assert await count(owner_sessions, t, "dataset_setup_items") == 1


# -------------------------------------------------------------------------- retry after failure
async def test_retry_after_a_failed_import_restarts_once_per_job_without_duplicates(
    make_tenant: Callable[..., Any],
    owner_sessions: Sessions,
    app_sessions: Sessions,
    tmp_path: Path,
) -> None:
    t: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)
    async with client_for(root, t) as admin:
        # an unrelated course already uses the package's code: the import fails, retryably
        await admin.ok("POST", "/courses", {"title": "Existing", "code": "CS101"}, status=201)
        await save(admin, "default", "default")
        item = (await post(admin, "start"))["items"][0]

        assert await run_job(app_sessions, root, t, item) == "failed"
        failed = await state(admin)
        assert failed["status"] == "failed"
        assert failed["items"][0]["errorCode"] == "COURSE_CODE_EXISTS"
        assert await failure_audits(owner_sessions, t) == 1  # ONE attempt in the first job

        second = await post(admin, "retry")
        assert second["items"][0]["attempts"] == 2 and second["status"] == "processing"
        assert await run_job(app_sessions, root, t, item) == "failed"
        assert await failure_audits(owner_sessions, t) == 2  # one more attempt, not several

        # fix the cause, retry: the SAME package completes; no second copy of anything
        await execute(owner_sessions, t, "UPDATE courses SET code = 'ZZ999' WHERE code = 'CS101'")
        third = await post(admin, "retry")
        assert third["items"][0]["attempts"] == 3
        assert await run_job(app_sessions, root, t, item) == "completed"
        done = await state(admin)
        assert done["status"] == "completed" and done["items"][0]["courseCode"] == "CS101"
    assert await count(owner_sessions, t, "content_imports") == 1  # never re-uploaded
    assert await count(owner_sessions, t, "dataset_setup_items") == 1
    assert {r[0] for r in await q(owner_sessions, t, "SELECT code FROM courses")} == {
        "ZZ999", "CS101",
    }  # fmt: skip


async def test_an_unusable_package_is_replaced_and_its_staging_is_purged(
    make_tenant: Callable[..., Any],
    owner_sessions: Sessions,
    app_sessions: Sessions,
    tmp_path: Path,
) -> None:
    t: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)
    async with client_for(root, t) as admin:
        await save(admin, "default", "default")
        item = (await post(admin, "start"))["items"][0]
        old = uuid.UUID(item["importId"])
        assert await validate_package(app_sessions, make_settings(), t.id, old) == "ready"
        assert await storage().exists(staged(t, old, "files/guide.pdf"))
        # break the staged manifest: the import fails with a NON-retryable code
        await storage().put(staged(t, old, "manifest.json"), b"{}")
        assert await run_job(app_sessions, root, t, item) == "failed"
        failed = (await state(admin))["items"][0]
        assert failed["status"] == "failed" and failed["errorCode"] not in RETRYABLE_CODES
        assert await storage().exists(staged(t, old, "files/guide.pdf"))  # staging still there

        retried = (await post(admin, "retry"))["items"][0]
        assert retried["importId"] != str(old) and retried["status"] == "pending"
        assert not await storage().exists(staged(t, old, "files/guide.pdf"))  # purged
        assert (
            await q(owner_sessions, t, "SELECT status FROM content_imports WHERE id = :i", i=old)
        )[0][0] == "deleted"
        assert await run_job(app_sessions, root, t, retried) == "completed"
    assert await course_count(owner_sessions, t) == 1
    assert await count(owner_sessions, t, "dataset_setup_items") == 1


async def test_a_failed_default_import_is_cleaned_up_completely_and_the_retry_completes(
    make_tenant: Callable[..., Any],
    owner_sessions: Sessions,
    app_sessions: Sessions,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The package's first lesson (which references a file) is saved, the second fails: the half
    built course, its lesson resources and its stored file copy are all removed, then a retry
    imports exactly one course."""
    t: TenantData = await make_tenant()
    other: TenantData = await make_tenant()
    root = make_default_dir(tmp_path, file_first_document())
    original = revision_service.save_draft
    calls = {"n": 0}

    async def flaky(ctx: Any, course_id: Any, lesson_id: Any, body: Any) -> Any:
        calls["n"] += 1
        if calls["n"] == 2:
            raise RuntimeError("boom")
        return await original(ctx, course_id, lesson_id, body)

    async with client_for(root, other) as other_admin:  # another college, imported normally
        await save(other_admin, "default", "default")
        other_item = (await post(other_admin, "start"))["items"][0]
        assert await run_job(app_sessions, root, other, other_item) == "completed"
    other_before = {tbl: await count(owner_sessions, other, tbl) for tbl in TREE}

    async with client_for(root, t) as admin:
        await save(admin, "default", "default")
        item = (await post(admin, "start"))["items"][0]
        monkeypatch.setattr(revision_service, "save_draft", flaky)
        assert await run_job(app_sessions, root, t, item) == "failed"
        failed = (await state(admin))["items"][0]
        assert (failed["status"], failed["errorCode"]) == ("failed", "IMPORT_INTERNAL_ERROR")
        assert {tbl: await count(owner_sessions, t, tbl) for tbl in TREE} == dict.fromkeys(TREE, 0)
        assert await count(owner_sessions, t, "content_imports") == 1  # the package is kept

        monkeypatch.setattr(revision_service, "save_draft", original)
        retried = await post(admin, "retry")
        assert retried["items"][0]["attempts"] == 2
        assert await run_job(app_sessions, root, t, item) == "completed"
    assert await course_count(owner_sessions, t) == 1
    assert await count(owner_sessions, t, "content_imports") == 1
    assert {tbl: await count(owner_sessions, other, tbl) for tbl in TREE} == other_before


async def test_an_imported_default_course_can_be_deleted_and_is_not_silently_reimported(
    make_tenant: Callable[..., Any],
    owner_sessions: Sessions,
    app_sessions: Sessions,
    tmp_path: Path,
) -> None:
    t: TenantData = await make_tenant()
    root = make_default_dir(tmp_path, file_first_document())
    async with client_for(root, t) as admin:
        await save(admin, "default", "default")
        item = (await post(admin, "start"))["items"][0]
        assert await run_job(app_sessions, root, t, item) == "completed"
        done = (await state(admin))["items"][0]
        gone = await admin.call("DELETE", f"/courses/{done['courseId']}")
        assert gone.status_code == 204, gone.text
        assert {tbl: await count(owner_sessions, t, tbl) for tbl in TREE} == dict.fromkeys(TREE, 0)
        removed = (await state(admin))["items"][0]
        assert removed["courseRemoved"] is True and removed["status"] == "completed"
        again = await post(admin, "start")  # a completed dataset is never silently re-imported
        assert again["items"][0]["attempts"] == 1
    assert await course_count(owner_sessions, t) == 0


# --------------------------------------------------------------------------------- stale status
async def test_a_stalled_item_is_reported_failed_and_a_retry_never_looks_stalled(
    make_tenant: Callable[..., Any], owner_sessions: Sessions, tmp_path: Path
) -> None:
    t: TenantData = await make_tenant()
    async with client_for(make_default_dir(tmp_path), t) as admin:
        await save(admin, "default", "default")
        queued = await post(admin, "start")
        assert queued["status"] == "processing"
        assert (await state(admin))["status"] == "processing"  # fresh: not stalled

        await backdate_items(owner_sessions, t)  # the job vanished two hours ago
        stalled = await state(admin)
        assert stalled["status"] == "failed"
        assert stalled["items"][0]["errorCode"] == "PROCESSING_STALLED"

        retried = await post(admin, "retry")  # regression: the response must not look stalled again
        assert retried["status"] == "processing"
        assert (retried["items"][0]["status"], retried["items"][0]["attempts"]) == ("pending", 2)
        assert (await state(admin))["status"] == "processing"
    assert await count(owner_sessions, t, "content_imports") == 1  # the same package is reused


async def test_retrying_an_old_failure_shows_processing_not_a_stale_timestamp(
    make_tenant: Callable[..., Any],
    owner_sessions: Sessions,
    app_sessions: Sessions,
    tmp_path: Path,
) -> None:
    t: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)
    async with client_for(root, t) as admin:
        await admin.ok("POST", "/courses", {"title": "Existing", "code": "CS101"}, status=201)
        await save(admin, "default", "default")
        item = (await post(admin, "start"))["items"][0]
        assert await run_job(app_sessions, root, t, item) == "failed"
        await backdate_items(owner_sessions, t)  # failed long ago (older than the stall window)
        retried = await post(admin, "retry")
        assert retried["status"] == "processing"
        assert retried["items"][0]["status"] == "pending"
        assert retried["items"][0]["errorCode"] is None


# --------------------------------------------------------------------------- worker handling
async def test_worker_ignores_unknown_and_foreign_items_and_survives_a_crash(
    make_tenant: Callable[..., Any],
    owner_sessions: Sessions,
    app_sessions: Sessions,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    t: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)
    settings = make_settings(default_dataset_dir=str(root))
    assert await worker.process_item(app_sessions, settings, t.id, uuid.uuid4()) == "skipped"
    async with client_for(root, t) as admin:
        await save(admin, "default", "default")
        item = (await post(admin, "start"))["items"][0]

        async def boom(*_: Any, **__: Any) -> str:
            raise RuntimeError("simulated worker crash")

        monkeypatch.setattr(worker, "_drive", boom)
        assert await run_job(app_sessions, root, t, item) == "failed"
        crashed = (await state(admin))["items"][0]
        assert (crashed["status"], crashed["errorCode"]) == ("failed", "DATASET_JOB_ERROR")
        monkeypatch.undo()
        await post(admin, "retry")
        assert await run_job(app_sessions, root, t, item) == "completed"
    assert await course_count(owner_sessions, t) == 1


async def test_a_suspended_institution_processes_nothing_until_reactivated(
    make_tenant: Callable[..., Any],
    owner_sessions: Sessions,
    app_sessions: Sessions,
    tmp_path: Path,
) -> None:
    t: TenantData = await make_tenant()
    other: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)

    async def set_status(tenant: TenantData, value: str) -> None:
        async with owner_sessions() as s:
            await s.execute(
                text("UPDATE tenants SET status = :v WHERE id = :t"), {"v": value, "t": tenant.id}
            )
            await s.commit()

    async with client_for(root, t) as admin:
        await save(admin, "default", "default")
        item = (await post(admin, "start"))["items"][0]  # queued while the institution is active
        await set_status(t, "suspended")

        # a suspended institution cannot use the feature at all through the API ...
        for method, path in (("GET", "/dataset-setup"), ("POST", "/dataset-setup/start")):
            r = await admin.call(method, path)
            assert r.status_code == 403 and r.json()["error"]["code"] == "TENANT_INACTIVE", path
        # ... and a job that was already queued processes nothing and says why
        assert await run_job(app_sessions, root, t, item) == "tenant_inactive"
        assert await course_count(owner_sessions, t) == 0
        row = (await q(owner_sessions, t, "SELECT status, error_code FROM dataset_setup_items"))[0]
        assert tuple(row) == ("failed", "TENANT_INACTIVE")
        assert await count(owner_sessions, t, "content_imports") == 1  # the package is kept

        # suspending one institution does not stop another one
        async with client_for(root, other) as other_admin:
            await save(other_admin, "default", "default")
            other_item = (await post(other_admin, "start"))["items"][0]
            assert await run_job(app_sessions, root, other, other_item) == "completed"
        assert await course_count(owner_sessions, other) == 1
        assert await course_count(owner_sessions, t) == 0

        await set_status(t, "active")
        retried = await post(admin, "retry")  # an explicit retry, reusing the same package
        assert retried["status"] == "processing" and retried["items"][0]["attempts"] == 2
        assert await run_job(app_sessions, root, t, item) == "completed"
        assert (await state(admin))["status"] == "completed"
    assert await course_count(owner_sessions, t) == 1
    assert await count(owner_sessions, t, "content_imports") == 1


async def test_every_institution_initialises_the_same_catalogue_independently(
    make_tenant: Callable[..., Any],
    owner_sessions: Sessions,
    app_sessions: Sessions,
    tmp_path: Path,
) -> None:
    """One central catalogue, many colleges: each import is tenant-owned and independent, and a
    college that is created later uses the same catalogue (no per-college master copy)."""
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)
    items: dict[str, Any] = {}
    for tenant in (a, b):
        async with client_for(root, tenant) as admin:
            await save(admin, "default", "manual")
            items[tenant.slug] = (await post(admin, "start"))["items"][0]
    assert items[a.slug]["importId"] != items[b.slug]["importId"]
    for tenant in (a, b):  # both queued; process in either order
        assert await run_job(app_sessions, root, tenant, items[tenant.slug]) == "completed"

    async def snapshot(tenant: TenantData) -> dict[str, Any]:
        course = (
            await q(
                owner_sessions, tenant, "SELECT id, tenant_id, title, code, status FROM courses"
            )
        )[0]
        files = await q(owner_sessions, tenant, "SELECT id, storage_key FROM content_files")
        package = (await q(owner_sessions, tenant, "SELECT storage_key FROM content_imports"))[0][0]
        lessons = await count(owner_sessions, tenant, "course_lessons")
        return {"course": tuple(course), "files": [tuple(f) for f in files], "package": package,
                "lessons": lessons}  # fmt: skip

    snap = {a.slug: await snapshot(a), b.slug: await snapshot(b)}
    for tenant in (a, b):
        one = snap[tenant.slug]
        assert one["course"][1] == tenant.id and one["course"][3:] == ("CS101", "draft")
        assert one["package"].startswith(f"tenants/{tenant.id}/")  # tenant-owned package copy
        assert one["files"] and all(k.startswith(f"tenants/{tenant.id}/") for _, k in one["files"])
    assert snap[a.slug]["course"][0] != snap[b.slug]["course"][0]
    assert not {f[0] for f in snap[a.slug]["files"]} & {f[0] for f in snap[b.slug]["files"]}
    assert snap[a.slug]["lessons"] == snap[b.slug]["lessons"] == 2

    # A customises its copy: B is not affected in any way
    await execute(owner_sessions, a, "UPDATE courses SET title = 'A customised course'")
    assert (await snapshot(b)) == snap[b.slug]
    assert (await scalar(owner_sessions, b, "SELECT title FROM courses")) == "Intro to Programming"
    async with client_for(root, a) as admin_a:
        again = await post(admin_a, "start")  # a completed dataset is never silently re-imported
        assert again["items"][0]["attempts"] == 1
        assert again["items"][0]["courseTitle"] == "A customised course"
    assert await course_count(owner_sessions, a) == 1  # A keeps its customised copy, still 1
    assert (await snapshot(b)) == snap[b.slug]

    # a college created later uses the very same catalogue; nobody else is touched
    c: TenantData = await make_tenant()
    async with client_for(root, c) as admin_c:
        assert [d["key"] for d in (await state(admin_c))["defaults"]] == [KEY]
        await save(admin_c, "both", "both")
        item_c = (await post(admin_c, "start"))["items"][0]
        assert await run_job(app_sessions, root, c, item_c) == "completed"
        assert (await state(admin_c))["items"][0]["courseTitle"] == "Intro to Programming"
    assert (await snapshot(b)) == snap[b.slug]
    assert (await scalar(owner_sessions, a, "SELECT title FROM courses")) == "A customised course"
    assert (await scalar(owner_sessions, c, "SELECT title FROM courses")) == "Intro to Programming"
    assert await course_count(owner_sessions, c) == 1


async def test_worker_records_a_lost_permission_and_a_missing_package(
    make_tenant: Callable[..., Any],
    owner_sessions: Sessions,
    app_sessions: Sessions,
    tmp_path: Path,
) -> None:
    t: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)
    async with client_for(root, t) as admin:
        await save(admin, "default", "default")
        item = (await post(admin, "start"))["items"][0]
        await execute(
            owner_sessions, t, "DELETE FROM user_roles WHERE user_id = :u",
            u=t.people["admin"].user_id,
        )  # fmt: skip
        assert await run_job(app_sessions, root, t, item) == "failed"
        lost = (await q(owner_sessions, t, "SELECT status, error_code FROM dataset_setup_items"))[0]
        assert tuple(lost) == ("failed", "AUTHORIZATION_LOST")
        await execute(
            owner_sessions, t,
            "UPDATE dataset_setup_items SET status = 'pending', import_id = NULL",
        )  # fmt: skip
        assert await run_job(app_sessions, root, t, item) == "failed"
        missing = (
            await q(owner_sessions, t, "SELECT status, error_code FROM dataset_setup_items")
        )[0]
        assert tuple(missing) == ("failed", "PACKAGE_NOT_FOUND")


# ---------------------------------------------------------------------- integrity of the source
async def test_a_default_file_that_does_not_match_its_checksum_is_refused(
    make_tenant: Callable[..., Any], owner_sessions: Sessions, tmp_path: Path
) -> None:
    """The catalogue verifies the digest up front, so a damaged package is never import-ready: it is
    listed as unavailable (CHECKSUM_MISMATCH) and Start refuses it. (The copy-time comparison in
    ``dataset_setup`` stays as the second line of defence against a file changed in between.)"""
    t: TenantData = await make_tenant()
    root = make_default_dir(tmp_path, digest="0" * 64)
    async with client_for(root, t) as admin:
        await save(admin, "default", "default")
        assert (await state(admin))["defaults"] == []  # not import-ready, so not offered
        listed = (await admin.ok("GET", "/dataset-catalog"))[0]
        assert listed["availability"] == "unavailable" and listed["importReady"] is False
        assert [p["code"] for p in listed["problems"]] == ["CHECKSUM_MISMATCH"]
        r = await admin.call("POST", "/dataset-setup/start")
        assert r.status_code == 422 and r.json()["error"]["code"] == "DEFAULT_DATASET_UNAVAILABLE"
    assert await count(owner_sessions, t, "content_imports") == 0  # rolled back, nothing kept
    assert await count(owner_sessions, t, "dataset_setup_items") == 0


async def test_no_default_dataset_available_is_reported_clearly(
    make_tenant: Callable[..., Any], tmp_path: Path
) -> None:
    t: TenantData = await make_tenant()
    empty = tmp_path / "empty-datasets"
    empty.mkdir()
    async with client_for(empty, t) as admin:
        await save(admin, "default", "default")
        assert (await state(admin))["defaults"] == []
        r = await admin.call("POST", "/dataset-setup/start")
        assert r.status_code == 422 and r.json()["error"]["code"] == "DEFAULT_DATASET_UNAVAILABLE"


# ------------------------------------------------------------------------ isolation and access
async def test_tenant_isolation_permissions_and_rls(
    make_tenant: Callable[..., Any],
    owner_sessions: Sessions,
    app_sessions: Sessions,
    tmp_path: Path,
) -> None:
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)
    async with client_for(root, a) as admin_a:
        await save(admin_a, "default", "both")
        item_a = (await post(admin_a, "start"))["items"][0]
        assert await run_job(app_sessions, root, a, item_a) == "completed"
        http = admin_a.api
        admin_b = Client(http, b, await access_token(http, b, "admin"))
        other = await state(admin_b)  # B sees nothing of A
        assert (other["configured"], other["status"], other["items"]) == (
            False, "not_configured", [],
        )  # fmt: skip
        student = Client(http, b, await access_token(http, b, "student"))
        for method, path in (
            ("GET", "/dataset-setup"), ("PUT", "/dataset-setup"), ("POST", "/dataset-setup/start"),
        ):  # fmt: skip
            body = {"coursesMode": "both", "codingMode": "both"} if method == "PUT" else None
            assert (await student.call(method, path, body)).status_code == 403
        # the student's refusal wrote nothing; B can still configure on its own
        assert (await save(admin_b, "manual", "manual"))["version"] == 1

    # A worker job pointed at the wrong institution finds nothing and changes nothing
    wrong = await worker.process_item(
        app_sessions, make_settings(default_dataset_dir=str(root)), b.id, uuid.UUID(item_a["id"])
    )
    assert wrong == "skipped"
    assert (
        await scalar(owner_sessions, a, "SELECT status FROM dataset_setup_items")
    ) == "completed"
    assert await count(owner_sessions, b, "dataset_setup_items") == 0
    assert await count(owner_sessions, b, "courses") == 0

    async with app_sessions() as s:  # runtime role without a tenant sees nothing
        for table in ("dataset_setups", "dataset_setup_items"):
            assert (await s.execute(text(f"SELECT count(*) FROM {table}"))).scalar_one() == 0  # noqa: S608
    async with app_sessions() as s:  # bound to B: cannot write a row for A
        await bind_tenant(s, b.id)
        with pytest.raises(DBAPIError):
            await s.execute(
                text(
                    "INSERT INTO dataset_setups (tenant_id, courses_mode, coding_mode) "
                    "VALUES (:t, 'both', 'both')"
                ),
                {"t": a.id},
            )
    import_a = await scalar(owner_sessions, a, "SELECT import_id FROM dataset_setup_items")
    async with owner_sessions() as s:  # B's item cannot reference A's package (composite FK)
        await bind_tenant(s, b.id)
        with pytest.raises(DBAPIError):
            await s.execute(
                text(
                    "INSERT INTO dataset_setup_items (tenant_id, domain, dataset_key, package_sha256, "
                    "import_id, requested_by) VALUES (:t, 'courses', 'x', 'h', :i, :u)"
                ),
                {"t": b.id, "i": import_a, "u": b.people["admin"].user_id},
            )
    async with app_sessions() as s:  # the runtime role cannot delete either table's rows
        await bind_tenant(s, a.id)
        with pytest.raises(DBAPIError):
            await s.execute(text("DELETE FROM dataset_setup_items"))


async def test_migration_0020_objects_and_constraints(
    make_tenant: Callable[..., Any], owner_sessions: Sessions, owner_engine: AsyncEngine
) -> None:
    t: TenantData = await make_tenant()
    async with owner_engine.connect() as conn:
        for table in ("dataset_setups", "dataset_setup_items"):
            rls = (
                await conn.execute(
                    text(
                        "SELECT relrowsecurity, relforcerowsecurity FROM pg_class WHERE relname = :t"
                    ),
                    {"t": table},
                )
            ).one()
            assert tuple(rls) == (True, True), table
            policy = (
                await conn.execute(
                    text(
                        "SELECT count(*) FROM pg_policies WHERE tablename = :t AND policyname = 'tenant_isolation'"
                    ),
                    {"t": table},
                )
            ).scalar_one()
            assert policy == 1, table
            privileges = {
                p: (
                    await conn.execute(
                        text("SELECT has_table_privilege('lms_app', :t, :p)"), {"t": table, "p": p}
                    )
                ).scalar_one()
                for p in ("SELECT", "INSERT", "UPDATE", "DELETE")
            }
            assert privileges == {"SELECT": True, "INSERT": True, "UPDATE": True, "DELETE": False}

    async def attempt(sql: str, **params: Any) -> None:
        async with owner_sessions() as s:
            await bind_tenant(s, t.id)
            await s.execute(text(sql), {"t": t.id, **params})
            await s.commit()

    with pytest.raises(DBAPIError):  # mode must be one of the four values
        await attempt("INSERT INTO dataset_setups (tenant_id, courses_mode) VALUES (:t, 'bogus')")
    await attempt("INSERT INTO dataset_setups (tenant_id, courses_mode) VALUES (:t, 'both')")
    with pytest.raises(DBAPIError):  # one configuration per institution
        await attempt("INSERT INTO dataset_setups (tenant_id) VALUES (:t)")
    insert = (
        "INSERT INTO dataset_setup_items (tenant_id, domain, dataset_key, package_sha256, requested_by) "
        "VALUES (:t, :d, 'k', 'h', :u)"
    )
    user = t.people["admin"].user_id
    await attempt(insert, d="courses", u=user)
    with pytest.raises(DBAPIError):  # the duplicate guard
        await attempt(insert, d="courses", u=user)
    with pytest.raises(DBAPIError):  # unknown domain
        await attempt(insert, d="quizzes", u=user)
