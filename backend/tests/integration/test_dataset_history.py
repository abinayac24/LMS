"""Dataset Setup history (``dataset_setup_runs``, migration 0021), version updates (update_copy) and
the custom-role permission split (browse/preview with ``course.create``; start/retry/update also
need ``course.content.manage``).

Needs migration 0021 (``alembic/proposed/0021_dataset_setup_runs.py``): every test is skipped while
the table does not exist. Packages are SYNTHETIC ones in a temp folder; jobs run in-process.
"""

import hashlib
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from app.db.tenant_context import bind_tenant
from app.workers import dataset_setup as worker
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncEngine

from tests.integration.conftest import TenantData, make_settings
from tests.integration.test_dataset_setup import (
    KEY,
    Sessions,
    client_for,
    count,
    failure_audits,
    make_default_dir,
    post,
    run_job,
    save,
    state,
)
from tests.integration.test_institution_people import Client
from tests.integration.test_lms_import_course import execute, q
from tests.integration.test_lms_import_validation import manifest, package
from tests.integration.test_role_editing import _custom_role, _holder

pytestmark = pytest.mark.integration


@pytest.fixture(autouse=True)
async def _migration_0021_applied(owner_engine: AsyncEngine) -> None:
    async with owner_engine.connect() as conn:
        present = (
            await conn.execute(text("SELECT to_regclass('public.dataset_setup_runs') IS NOT NULL"))
        ).scalar_one()
    if not present:
        pytest.skip("migration 0021 (alembic/proposed) is not applied to this database")


def publish_v2(root: Path, *, lesson: str = "l3", tag: str = "v2") -> str:
    """Replace the catalogue package with a NEWER one (one extra lesson); returns its SHA-256."""
    dist = root / KEY / "dist"
    for old in dist.iterdir():
        old.unlink()
    doc = manifest()
    doc["course"]["modules"][0]["lessons"].append(
        {"key": lesson, "title": "Extra reading", "type": "text", "bodyFile": "lessons/extra.md"}
    )
    data = package(doc, {"lessons/extra.md": b"# Extra\n"})
    name = f"{KEY}-{tag}.zip"
    (dist / name).write_bytes(data)
    digest = hashlib.sha256(data).hexdigest()
    (dist / f"{name}.sha256").write_text(f"{digest}  {name}\n", encoding="ascii")
    return digest


async def import_original(
    admin: Client, owner_sessions: Sessions, app_sessions: Sessions, root: Path, t: TenantData
) -> dict[str, Any]:
    await save(admin, "default", "manual")
    item = (await post(admin, "start"))["items"][0]
    assert await run_job(app_sessions, root, t, item) == "completed"
    done = (await state(admin))["items"][0]
    assert done["status"] == "completed" and done["courseCode"] == "CS101"
    return done  # type: ignore[no-any-return]


async def run_update(app_sessions: Sessions, root: Path, t: TenantData, run_id: str) -> str:
    return await worker.process_run(
        app_sessions, make_settings(default_dataset_dir=str(root)), t.id, uuid.UUID(run_id)
    )


async def backdate_runs(owner_sessions: Sessions, t: TenantData, hours: int = 2) -> None:
    """Make every run look untouched for ``hours`` (the trigger would reset updated_at)."""
    async with owner_sessions() as s:
        await bind_tenant(s, t.id)
        await s.execute(
            text("ALTER TABLE dataset_setup_runs DISABLE TRIGGER trg_dataset_setup_runs_updated_at")
        )
        await s.execute(
            text("UPDATE dataset_setup_runs SET updated_at = now() - make_interval(hours => :h)"),
            {"h": hours},
        )
        await s.execute(
            text("ALTER TABLE dataset_setup_runs ENABLE TRIGGER trg_dataset_setup_runs_updated_at")
        )
        await s.commit()


async def insert_run(
    owner_sessions: Sessions, t: TenantData, kind: str, attempt: int, code: str | None = None
) -> str | None:
    """Copy the item's first run with another kind / attempt; the database's error text or None."""
    async with owner_sessions() as s:
        await bind_tenant(s, t.id)
        try:
            await s.execute(
                text(
                    "INSERT INTO dataset_setup_runs (tenant_id, item_id, domain, dataset_key, attempt, "
                    "run_kind, package_sha256, status, requested_by, course_code_override) "
                    "SELECT tenant_id, item_id, domain, dataset_key, :a, :k, package_sha256, 'failed', "
                    "requested_by, :c FROM dataset_setup_runs WHERE run_kind = 'import' AND attempt = 1"
                ),
                {"a": attempt, "k": kind, "c": code},
            )
            await s.commit()
        except IntegrityError as exc:
            await s.rollback()
            return str(exc.orig)
    return None


# ------------------------------------------------------------------------------------- history
async def test_every_attempt_gets_its_own_history_row(
    make_tenant: Callable[..., Any],
    owner_sessions: Sessions,
    app_sessions: Sessions,
    tmp_path: Path,
) -> None:
    t: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)
    async with client_for(root, t) as admin:
        # an unrelated course already uses the package's code: the first two attempts fail
        await admin.ok("POST", "/courses", {"title": "Existing", "code": "CS101"}, status=201)
        await save(admin, "default", "manual")
        item = (await post(admin, "start"))["items"][0]
        queued = (await state(admin))["runs"]
        assert (
            len(queued) == 1 and queued[0]["status"] == "queued" and queued[0]["kind"] == "import"
        )
        assert queued[0]["attempt"] == 1 and queued[0]["startedAt"] is None
        assert queued[0]["requestedBy"] == str(t.people["admin"].user_id)

        assert await run_job(app_sessions, root, t, item) == "failed"
        await post(admin, "retry")
        assert await run_job(app_sessions, root, t, item) == "failed"
        await execute(owner_sessions, t, "UPDATE courses SET code = 'ZZ999' WHERE code = 'CS101'")
        await post(admin, "retry")
        assert await run_job(app_sessions, root, t, item) == "completed"

        history = (await state(admin))["runs"]  # newest first
        assert [(r["attempt"], r["kind"], r["status"]) for r in history] == [
            (3, "retry", "completed"),
            (2, "retry", "failed"),
            (1, "import", "failed"),
        ]
        first, third = history[2], history[0]
        assert first["errorCode"] == "COURSE_CODE_EXISTS"  # attempt 1 keeps ITS failure
        assert third["errorCode"] is None and third["courseId"] and third["finishedAt"]
        assert first["packageSha256"] == third["packageSha256"] and first["packageSizeBytes"] > 0
        for r in history:
            assert r["queuedAt"] and r["startedAt"] and r["finishedAt"]
            assert r["startedAt"] >= r["queuedAt"] and r["finishedAt"] >= r["startedAt"]
            assert r["importId"] == history[0]["importId"]
        assert await failure_audits(owner_sessions, t) == 2
    assert await count(owner_sessions, t, "dataset_setup_items") == 1  # the item row is kept
    assert await count(owner_sessions, t, "dataset_setup_runs") == 3


# --------------------------------------------------------------------- newer version (update_copy)
async def test_a_newer_version_becomes_a_separate_draft_course_and_never_touches_the_original(
    make_tenant: Callable[..., Any],
    owner_sessions: Sessions,
    app_sessions: Sessions,
    tmp_path: Path,
) -> None:
    t: TenantData = await make_tenant()
    other: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)
    async with client_for(root, t) as admin, client_for(root, other) as other_admin:
        original = await import_original(admin, owner_sessions, app_sessions, root, t)
        before = await q(
            owner_sessions,
            t,
            "SELECT c.id, c.title, c.status, c.version, "
            "(SELECT count(*) FROM course_lessons l WHERE l.course_id = c.id) FROM courses c",
        )
        assert len(before) == 1
        new_sha = publish_v2(root)

        flagged = (await state(admin))["items"][0]
        assert flagged["updateAvailable"] is True and flagged["status"] == "completed"
        review = await admin.ok("GET", f"/dataset-setup/updates/{KEY}")
        assert review["updateAvailable"] is True and review["canUpdate"] is True
        assert (
            review["latest"]["sha256"] == new_sha and review["installed"]["courseCode"] == "CS101"
        )
        added = [x["key"] for x in review["changes"]["lessons"]["added"]]
        assert added == ["l3"] and review["changes"]["lessons"]["removed"] == []
        assert review["changes"]["lessons"]["unchanged"] == 2
        assert review["suggestedCourseCode"].startswith("CS101-")
        assert "nothing is published" in review["note"]
        assert await count(owner_sessions, t, "courses") == 1  # reviewing wrote nothing

        # explicit confirmation, the reviewed version and a free course code are all required
        path = f"/dataset-setup/updates/{KEY}"
        assert (await admin.call("POST", path, {"expectedSha256": new_sha})).status_code == 400
        stale = await admin.call("POST", path, {"confirm": True, "expectedSha256": "0" * 64})
        assert stale.status_code == 409 and stale.json()["error"]["code"] == "CATALOGUE_CHANGED"
        taken = await admin.call(
            "POST", path, {"confirm": True, "expectedSha256": new_sha, "courseCode": "cs101"}
        )
        assert taken.status_code == 409 and taken.json()["error"]["code"] == "COURSE_CODE_EXISTS"
        assert taken.json()["error"]["details"][0]["suggested"] == review["suggestedCourseCode"]
        bad = await admin.call(
            "POST", path, {"confirm": True, "expectedSha256": new_sha, "courseCode": "no spaces!"}
        )
        assert bad.status_code == 422 and bad.json()["error"]["code"] == "COURSE_CODE_INVALID"
        assert await count(owner_sessions, t, "dataset_setup_runs") == 1  # only the original run

        started = await admin.ok(
            "POST", path, {"confirm": True, "expectedSha256": new_sha}, status=202
        )
        assert started["kind"] == "update_copy" and started["status"] == "queued"
        assert started["courseCodeOverride"] == review["suggestedCourseCode"]
        again = await admin.call("POST", path, {"confirm": True, "expectedSha256": new_sha})
        assert again.status_code == 422 and again.json()["error"]["code"] == "UPDATE_IN_PROGRESS"

        assert await run_update(app_sessions, root, t, started["id"]) == "completed"
        done = [r for r in (await state(admin))["runs"] if r["kind"] == "update_copy"][0]
        assert done["status"] == "completed" and done["finishedAt"] and done["attempt"] == 1
        assert done["courseId"] and done["courseId"] != original["courseId"]
        assert done["packageSha256"] == new_sha and done["requestedBy"] == str(
            t.people["admin"].user_id
        )

        # the original course, its content and the item are exactly as before
        after = await q(
            owner_sessions,
            t,
            "SELECT c.id, c.title, c.status, c.version, "
            "(SELECT count(*) FROM course_lessons l WHERE l.course_id = c.id) "
            "FROM courses c WHERE c.id = :i",
            i=uuid.UUID(original["courseId"]),
        )
        assert [tuple(r) for r in after] == [tuple(r) for r in before]
        item = (await state(admin))["items"][0]
        assert item["courseId"] == original["courseId"] and item["attempts"] == 1
        assert item["packageSha256"] == original["packageSha256"] and item["status"] == "completed"
        rows = await q(
            owner_sessions,
            t,
            "SELECT code, status, (SELECT count(*) FROM course_lessons l WHERE l.course_id = c.id) "
            "FROM courses c ORDER BY code",
        )
        assert [(r[0], r[1], r[2]) for r in rows] == [
            ("CS101", "draft", 2),
            (review["suggestedCourseCode"], "draft", 3),
        ]  # a separate DRAFT course; nothing published

        # the same version cannot be imported twice; the review says so
        dup = await admin.call("POST", path, {"confirm": True, "expectedSha256": new_sha})
        assert dup.status_code == 422 and dup.json()["error"]["code"] == "UPDATE_ALREADY_IMPORTED"
        final = await admin.ok("GET", path)
        assert final["alreadyImportedAsCopy"] is True and final["canUpdate"] is False
        assert final["updateAvailable"] is False  # this version is no longer offered

        actions = await q(
            owner_sessions,
            t,
            "SELECT metadata FROM audit_events WHERE action = 'lms.dataset_setup.update_copy_started'",
        )
        meta = actions[0][0]
        assert meta["toSha256"] == new_sha and meta["courseCode"] == review["suggestedCourseCode"]

        # another institution: nothing of this is visible or reachable
        nothing = await other_admin.call("GET", path)
        assert (
            nothing.status_code == 422 and nothing.json()["error"]["code"] == "DATASET_NOT_IMPORTED"
        )
        assert (await state(other_admin))["runs"] == []
        denied = await other_admin.call("POST", path, {"confirm": True, "expectedSha256": new_sha})
        assert denied.status_code == 422
    assert await count(owner_sessions, other, "dataset_setup_runs") == 0
    assert await count(owner_sessions, other, "courses") == 0


async def test_a_failed_update_is_retried_with_a_new_history_row_and_a_safe_course_code(
    make_tenant: Callable[..., Any],
    owner_sessions: Sessions,
    app_sessions: Sessions,
    tmp_path: Path,
) -> None:
    t: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)
    async with client_for(root, t) as admin:
        await import_original(admin, owner_sessions, app_sessions, root, t)
        new_sha = publish_v2(root)
        path = f"/dataset-setup/updates/{KEY}"
        suggested = (await admin.ok("GET", path))["suggestedCourseCode"]
        first = await admin.ok(
            "POST", path, {"confirm": True, "expectedSha256": new_sha}, status=202
        )
        # someone creates a course with that code before the job runs: the import fails, the
        # original course is untouched
        await admin.ok("POST", "/courses", {"title": "Squatter", "code": suggested}, status=201)
        assert await run_update(app_sessions, root, t, first["id"]) == "failed"
        runs = [r for r in (await state(admin))["runs"] if r["kind"] == "update_copy"]
        assert runs[0]["status"] == "failed" and runs[0]["errorCode"] == "COURSE_CODE_EXISTS"

        retry = await admin.ok(
            "POST", path, {"confirm": True, "expectedSha256": new_sha}, status=202
        )
        assert retry["attempt"] == 2 and retry["courseCodeOverride"] == f"{suggested}-2"
        assert retry["importId"] != first["importId"]  # a fresh package copy, not the failed one
        assert await run_update(app_sessions, root, t, retry["id"]) == "completed"
        history = [r for r in (await state(admin))["runs"] if r["kind"] == "update_copy"]
        assert [(r["attempt"], r["status"]) for r in history] == [(2, "completed"), (1, "failed")]
        assert history[1]["errorCode"] == "COURSE_CODE_EXISTS"  # attempt 1 kept its own failure
    codes = {r[0] for r in await q(owner_sessions, t, "SELECT code FROM courses")}
    assert codes == {"CS101", suggested, f"{suggested}-2"}
    assert await count(owner_sessions, t, "dataset_setup_items") == 1


# ------------------------------------------------------------------------ hardening (0021 review)
async def test_import_and_retry_share_one_attempt_counter_while_update_copies_number_alone(
    make_tenant: Callable[..., Any],
    owner_sessions: Sessions,
    app_sessions: Sessions,
    tmp_path: Path,
) -> None:
    t: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)
    async with client_for(root, t) as admin:
        await import_original(admin, owner_sessions, app_sessions, root, t)
    index = await q(
        owner_sessions,
        t,
        "SELECT indexdef FROM pg_indexes WHERE indexname = 'uq_dataset_setup_runs_main_attempt'",
    )
    assert len(index) == 1 and "UNIQUE" in index[0][0]
    assert "run_kind = ANY" in index[0][0] or "run_kind IN" in index[0][0]

    # the original import is attempt 1; neither kind may reuse that number
    assert "uq_dataset_setup_runs_main_attempt" in str(
        await insert_run(owner_sessions, t, "retry", 1)
    )
    assert await insert_run(owner_sessions, t, "import", 1) is not None  # same kind: also refused
    assert await insert_run(owner_sessions, t, "retry", 2) is None  # the next number is fine
    assert await insert_run(owner_sessions, t, "retry", 2) is not None  # and only once

    # update copies count on their own: attempt 1 is free even though import 1 / retry 2 exist
    assert await insert_run(owner_sessions, t, "update_copy", 1, "CS101-V2") is None
    assert await insert_run(owner_sessions, t, "update_copy", 1, "CS101-V3") is not None
    assert await insert_run(owner_sessions, t, "update_copy", 2, "CS101-V3") is None
    rows = await q(
        owner_sessions,
        t,
        "SELECT run_kind, attempt FROM dataset_setup_runs ORDER BY run_kind, attempt",
    )
    assert [tuple(r) for r in rows] == [
        ("import", 1),
        ("retry", 2),
        ("update_copy", 1),
        ("update_copy", 2),
    ]
    # an override is only meaningful for an update copy
    assert await insert_run(owner_sessions, t, "retry", 3, "X-1") is not None


async def test_a_stalled_update_attempt_is_closed_and_releases_its_course_code(
    make_tenant: Callable[..., Any],
    owner_sessions: Sessions,
    app_sessions: Sessions,
    tmp_path: Path,
) -> None:
    t: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)
    async with client_for(root, t) as admin:
        await import_original(admin, owner_sessions, app_sessions, root, t)
        new_sha = publish_v2(root)
        path = f"/dataset-setup/updates/{KEY}"
        body = {"confirm": True, "expectedSha256": new_sha}
        suggested = (await admin.ok("GET", path))["suggestedCourseCode"]

        # attempt 1 fails for real (its code was taken meanwhile)
        first = await admin.ok("POST", path, body, status=202)
        await admin.ok("POST", "/courses", {"title": "Squatter", "code": suggested}, status=201)
        assert await run_update(app_sessions, root, t, first["id"]) == "failed"
        failed_before = await q(
            owner_sessions,
            t,
            "SELECT status, error_code, error_message, finished_at, course_code_override "
            "FROM dataset_setup_runs WHERE run_kind = 'update_copy' AND attempt = 1",
        )

        # attempt 2 is queued and its job is lost
        second = await admin.ok("POST", path, body, status=202)
        assert second["attempt"] == 2 and second["courseCodeOverride"] == f"{suggested}-2"
        await backdate_runs(owner_sessions, t)
        review = await admin.ok("GET", path)  # reading never writes: shown as failed, row unchanged
        lost = [u for u in review["updates"] if u["attempt"] == 2][0]
        assert lost["status"] == "failed" and lost["errorCode"] == "PROCESSING_STALLED"
        assert review["canUpdate"] is True
        raw = await q(
            owner_sessions,
            t,
            "SELECT status, finished_at FROM dataset_setup_runs "
            "WHERE run_kind = 'update_copy' AND attempt = 2",
        )
        assert raw[0][0] == "queued" and raw[0][1] is None

        # scheduling attempt 3 closes attempt 2 and frees its code: no needless '-3'
        third = await admin.ok("POST", path, body, status=202)
        assert third["attempt"] == 3 and third["courseCodeOverride"] == f"{suggested}-2"
        closed = await q(
            owner_sessions,
            t,
            "SELECT status, error_code, error_message, finished_at FROM dataset_setup_runs "
            "WHERE run_kind = 'update_copy' AND attempt = 2",
        )
        assert closed[0][0] == "failed" and closed[0][1] == "PROCESSING_STALLED"
        assert closed[0][2] and closed[0][3] is not None
        failed_after = await q(
            owner_sessions,
            t,
            "SELECT status, error_code, error_message, finished_at, course_code_override "
            "FROM dataset_setup_runs WHERE run_kind = 'update_copy' AND attempt = 1",
        )
        assert [tuple(r) for r in failed_after] == [tuple(r) for r in failed_before]

        assert await run_update(app_sessions, root, t, third["id"]) == "completed"
        history = [r for r in (await state(admin))["runs"] if r["kind"] == "update_copy"]
        assert [(r["attempt"], r["status"]) for r in history] == [
            (3, "completed"),
            (2, "failed"),
            (1, "failed"),
        ]
    codes = {r[0] for r in await q(owner_sessions, t, "SELECT code FROM courses")}
    assert codes == {"CS101", suggested, f"{suggested}-2"}
    assert await count(owner_sessions, t, "dataset_setup_items") == 1


async def test_an_imported_version_stops_being_offered_but_a_later_one_is_detected(
    make_tenant: Callable[..., Any],
    owner_sessions: Sessions,
    app_sessions: Sessions,
    tmp_path: Path,
) -> None:
    t: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)
    async with client_for(root, t) as admin:
        original = await import_original(admin, owner_sessions, app_sessions, root, t)
        path = f"/dataset-setup/updates/{KEY}"
        v2 = publish_v2(root)
        started = await admin.ok("POST", path, {"confirm": True, "expectedSha256": v2}, status=202)
        # while it runs the update is still on offer (nothing finished yet)
        assert (await state(admin))["items"][0]["updateAvailable"] is True
        assert await run_update(app_sessions, root, t, started["id"]) == "completed"

        after = await state(admin)
        assert after["items"][0]["updateAvailable"] is False
        assert [d["updateAvailable"] for d in after["defaults"]] == [False]
        review = await admin.ok("GET", path)
        assert review["updateAvailable"] is False and review["canUpdate"] is False
        assert review["alreadyImportedAsCopy"] is True
        # the item and its course stay the original ones
        item = after["items"][0]
        assert item["courseId"] == original["courseId"] and item["attempts"] == 1
        assert item["packageSha256"] == original["packageSha256"]

        # a later package is a new digest: detected again and importable as its own copy
        v3 = publish_v2(root, lesson="l4", tag="v3")
        assert v3 != v2
        later = await state(admin)
        assert later["items"][0]["updateAvailable"] is True
        assert [d["updateAvailable"] for d in later["defaults"]] == [True]
        review3 = await admin.ok("GET", path)
        assert review3["updateAvailable"] is True and review3["canUpdate"] is True
        assert review3["alreadyImportedAsCopy"] is False
        second = await admin.ok("POST", path, {"confirm": True, "expectedSha256": v3}, status=202)
        assert second["attempt"] == 1 + 1  # update copies number on their own: 1 (v2), 2 (v3)
        assert await run_update(app_sessions, root, t, second["id"]) == "completed"
        done = await state(admin)
        assert done["items"][0]["updateAvailable"] is False
        assert done["items"][0]["attempts"] == 1  # the item's own counter never moved
    assert await count(owner_sessions, t, "courses") == 3
    assert await count(owner_sessions, t, "dataset_setup_items") == 1


# ----------------------------------------------------------------------------- custom role split
async def test_course_create_alone_may_browse_and_preview_but_not_start_retry_or_update(
    make_tenant: Callable[..., Any], owner_sessions: Sessions, tmp_path: Path
) -> None:
    t: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)
    async with client_for(root, t) as admin:
        await save(admin, "default", "manual")  # configured by the admin
        viewer_role = await _custom_role(admin, "Dataset viewer", ["course.create", "course.view"])
        viewer = await _holder(admin, viewer_role, "Viewer")
        manager_role = await _custom_role(
            admin,
            "Dataset manager",
            ["course.create", "course.view", "course.content.manage"],
        )
        manager = await _holder(admin, manager_role, "Manager")

        # allowed with course.create: catalogue, state, read-only preview, update review
        assert (await viewer.call("GET", "/dataset-catalog")).status_code == 200
        assert (await viewer.call("GET", f"/dataset-catalog/{KEY}")).status_code == 200
        assert (await viewer.call("GET", "/dataset-setup")).status_code == 200
        preview = await viewer.call("POST", "/dataset-setup/preview", {"keys": [KEY]})
        assert preview.status_code == 200 and preview.json()["data"]["summary"]["canStart"] is True
        review = await viewer.call("GET", f"/dataset-setup/updates/{KEY}")
        assert review.status_code == 422  # allowed to ask; nothing imported yet

        # refused without course.content.manage, by the backend, before anything is written
        body = {"coursesMode": "both", "codingMode": "both"}
        assert (await viewer.call("PUT", "/dataset-setup", body)).status_code == 403
        assert (await viewer.call("POST", "/dataset-setup/start")).status_code == 403
        assert (
            await viewer.call("POST", "/dataset-setup/start", {"keys": [KEY]})
        ).status_code == 403
        assert (await viewer.call("POST", "/dataset-setup/retry")).status_code == 403
        update = {"confirm": True, "expectedSha256": "0" * 64}
        assert (
            await viewer.call("POST", f"/dataset-setup/updates/{KEY}", update)
        ).status_code == 403
        assert await count(owner_sessions, t, "dataset_setup_items") == 0
        assert await count(owner_sessions, t, "content_imports") == 0
        assert await count(owner_sessions, t, "dataset_setup_runs") == 0

        # the same role plus course.content.manage may start
        started = await manager.call("POST", "/dataset-setup/start", {"keys": [KEY]})
        assert started.status_code == 202
    assert await count(owner_sessions, t, "dataset_setup_runs") == 1


def test_the_migration_file_is_the_documented_one() -> None:
    """Static guard (no database): additive, one table, forced RLS, lms_app without DELETE."""
    source = (
        Path(__file__).resolve().parents[2] / "alembic" / "proposed" / "0021_dataset_setup_runs.py"
    ).read_text(encoding="utf-8")
    assert 'down_revision: str | None = "0020"' in source
    assert "CREATE TABLE {TABLE}" in source and "DROP TABLE IF EXISTS" in source
    assert "FORCE ROW LEVEL SECURITY" in source and "tenant_id = app_tenant_id()" in source
    assert "CREATE UNIQUE INDEX uq_{TABLE}_main_attempt" in source
    assert "WHERE run_kind IN ('import','retry')" in source
    assert "GRANT SELECT, INSERT, UPDATE ON" in source and "DELETE" not in source.split("GRANT")[1]
