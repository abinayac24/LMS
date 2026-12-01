"""Phase 2 step 3: importing a validated package as a DRAFT course.

``run_import`` is driven through ``JobAuthorization`` exactly as the ARQ job does it
(``workers/imports.import_course_package`` is used where the worker wrapper itself is the subject).
Packages are uploaded through the real API and validated first, so every import starts from a
genuine ``ready`` package with real staged files. Storage is the temporary ``STORAGE_LOCAL_ROOT``
of the test run, never the development volume.
"""

import asyncio
import uuid
from collections.abc import Callable
from typing import Any

import pytest
from app.authz.permissions import P
from app.core.storage import get_storage
from app.db.tenant_context import bind_tenant
from app.modules.audit.bulk import BulkAuditCollector
from app.modules.lms.files import file_key
from app.modules.lms.services import import_course as importing
from app.modules.lms.services import import_validation as validation
from app.modules.lms.services import revisions as revision_service
from app.modules.lms.services.job_context import JobAuthorization
from app.modules.lms.services.zip_reader import ZipLimits
from app.workers.imports import import_course_package
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.integration.conftest import TenantData, make_settings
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

pytestmark = pytest.mark.integration

PERMS = [P.COURSE_CREATE, P.COURSE_CONTENT_MANAGE]


class Crash(BaseException):
    """A process death: not an ``Exception``, so no handler in the importer can run."""


# ------------------------------------------------------------------------------------ helpers
async def ready_package(
    api: Any,
    t: TenantData,
    sessions: async_sessionmaker[AsyncSession],
    document: dict[str, Any] | None = None,
    extra: dict[str, bytes] | None = None,
) -> uuid.UUID:
    pkg = await upload_package(await admin_of(api, t), package(document, extra))
    session = sessions()
    async with session:
        job = await JobAuthorization.start(
            session, make_settings(), tenant_id=t.id, user_id=t.people["admin"].user_id,
            permissions=[P.COURSE_CREATE],
        )  # fmt: skip
        result = await validation.run_validation(
            job, get_storage(make_settings()), pkg, ZipLimits()
        )
    assert result is not None and result.status == "ready"
    return pkg


async def start_job(
    sessions: async_sessionmaker[AsyncSession], t: TenantData, pkg: uuid.UUID, user: str = "admin"
) -> tuple[JobAuthorization, AsyncSession]:
    session = sessions()
    job = await JobAuthorization.start(
        session,
        make_settings(),
        tenant_id=t.id,
        user_id=t.people[user].user_id,
        permissions=PERMS,
        audit_collector=BulkAuditCollector(pkg),
    )
    return job, session


async def do_import(
    sessions: async_sessionmaker[AsyncSession],
    t: TenantData,
    pkg: uuid.UUID,
    user: str = "admin",
    **kwargs: Any,
) -> Any:
    job, session = await start_job(sessions, t, pkg, user)
    async with session:
        return await importing.run_import(
            job, get_storage(make_settings()), make_settings(), pkg, ZipLimits(), **kwargs
        )


async def q(
    owner_sessions: async_sessionmaker[AsyncSession], t: TenantData, sql: str, **params: Any
) -> list[Any]:
    async with owner_sessions() as s:
        await bind_tenant(s, t.id)
        return list((await s.execute(text(sql), params)).all())


async def scalar(
    owner_sessions: async_sessionmaker[AsyncSession], t: TenantData, sql: str, **params: Any
) -> Any:
    return (await q(owner_sessions, t, sql, **params))[0][0]


async def execute(
    owner_sessions: async_sessionmaker[AsyncSession],
    t: TenantData,
    sql: str,
    disable_trigger: bool = False,
    **params: Any,
) -> None:
    async with owner_sessions() as s:
        await bind_tenant(s, t.id)
        if disable_trigger:
            await s.execute(
                text("ALTER TABLE content_imports DISABLE TRIGGER trg_content_imports_updated_at")
            )
        await s.execute(text(sql), params)
        if disable_trigger:
            await s.execute(
                text("ALTER TABLE content_imports ENABLE TRIGGER trg_content_imports_updated_at")
            )
        await s.commit()


async def make_stale(
    owner_sessions: async_sessionmaker[AsyncSession], t: TenantData, pkg: uuid.UUID
) -> None:
    await execute(
        owner_sessions,
        t,
        "UPDATE content_imports SET updated_at = now() - interval '2 hours' WHERE id = :i",
        disable_trigger=True,
        i=pkg,
    )


async def course_count(owner_sessions: async_sessionmaker[AsyncSession], t: TenantData) -> int:
    return int(await scalar(owner_sessions, t, "SELECT count(*) FROM courses"))


def lessons_doc(n: int, code: str = "BIG1") -> dict[str, Any]:
    """One module, n inline-body lessons; no files, so no staging beyond the manifest."""
    doc = manifest()
    doc["course"] = {
        "code": code,
        "title": "Big course",
        "modules": [
            {
                "key": "m1",
                "title": "Only module",
                "lessons": [
                    {
                        "key": f"l{i}",
                        "title": f"Lesson {i}",
                        "type": "text",
                        "bodyMarkdown": f"Body {i}",
                    }  # fmt: skip
                    for i in range(n)
                ],
            }
        ],
    }
    return doc


def lessons_package(n: int, code: str = "BIG1") -> bytes:
    import io
    import json
    import zipfile

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("manifest.json", json.dumps(lessons_doc(n, code)))
    return buffer.getvalue()


async def ready_lessons_package(
    api: Any, t: TenantData, sessions: async_sessionmaker[AsyncSession], n: int, code: str = "BIG1"
) -> uuid.UUID:
    pkg = await upload_package(await admin_of(api, t), lessons_package(n, code))
    session = sessions()
    async with session:
        job = await JobAuthorization.start(
            session, make_settings(), tenant_id=t.id, user_id=t.people["admin"].user_id,
            permissions=[P.COURSE_CREATE],
        )  # fmt: skip
        assert (
            await validation.run_validation(job, get_storage(make_settings()), pkg, ZipLimits())
        ) is not None
    return pkg


# ----------------------------------------------------------------------------- the happy path
async def test_valid_package_creates_one_draft_course_with_ordered_tree(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    pkg = await ready_package(api, t, app_sessions)
    result = await do_import(app_sessions, t, pkg)
    assert result is not None and result.status == "completed"

    # (1) exactly one course, a draft, created by the importing user; (9) never published
    courses = await q(owner_sessions, t, "SELECT id, code, title, status, created_by FROM courses")
    assert len(courses) == 1
    course_id, code, title, status, created_by = courses[0]
    assert (code, title, status) == ("CS101", "Intro to Programming", "draft")
    assert created_by == t.people["admin"].user_id
    assert (
        await scalar(
            owner_sessions,
            t,
            "SELECT count(*) FROM course_lessons WHERE is_published OR published_revision_id IS NOT NULL",
        )
        == 0
    )
    assert (
        await scalar(
            owner_sessions,
            t,
            "SELECT count(*) FROM course_modules WHERE is_published")
        == 0
    )  # fmt: skip
    assert (
        await scalar(owner_sessions, t, "SELECT count(*) FROM course_sections WHERE is_published")
        == 0
    )

    # (2) tree and ordering: module -> module-level lesson l1, then section s1 -> l2
    modules = await q(owner_sessions, t, "SELECT id, title, position FROM course_modules")
    assert [m[1] for m in modules] == ["Basics"]
    sections = await q(owner_sessions, t, "SELECT id, module_id, title FROM course_sections")
    assert [s[2] for s in sections] == ["Getting started"] and sections[0][1] == modules[0][0]
    lessons = await q(
        owner_sessions,
        t,
        "SELECT l.id, r.title, l.module_id, l.section_id, l.position, l.draft_revision_id, "
        "r.id, r.state, r.revision_number, r.body_markdown, r.lesson_type "
        "FROM course_lessons l JOIN course_lesson_revisions r ON r.lesson_id = l.id "
        "ORDER BY l.position, r.title",
    )
    assert {row[1] for row in lessons} == {"Welcome", "Reading"}
    by_title = {row[1]: row for row in lessons}
    welcome, reading = by_title["Welcome"], by_title["Reading"]
    assert welcome[3] is None and reading[3] == sections[0][0]  # section placement
    assert welcome[4] == reading[4] == 1  # positions are per parent (module level / section)
    # (3) body preserved: bodyFile content, rendered as stored Markdown
    assert welcome[9].strip() == "# Welcome"
    # (4) one draft revision per lesson, revision 1, the lesson's draft pointer
    for row in lessons:
        assert row[7] == "draft" and row[5] == row[6] and row[8] == 1
    assert (
        await scalar(owner_sessions, t, "SELECT count(*) FROM course_lesson_revisions") == 2
    )  # no hidden extra revisions

    # (8) report
    report = result.report["import"]
    assert report["status"] == "completed" and report["courseId"] == str(course_id)
    assert report["courseStatus"] == "draft" and report["packageId"] == str(pkg)
    assert report["counts"] == {
        "modules": 1, "sections": 1, "lessons": 2, "resources": 2, "files": 1, "links": 1,
    }  # fmt: skip
    assert report["idMap"]["modules"] == {"m1": str(modules[0][0])}
    assert report["idMap"]["sections"] == {"s1": str(sections[0][0])}
    assert report["idMap"]["lessons"] == {"l1": str(welcome[0]), "l2": str(reading[0])}
    assert report["errors"] == [] and report["completedAt"]
    persisted = (await row_of(owner_sessions, t, pkg))[2]["import"]
    assert persisted["courseId"] == str(course_id)
    # validation part of the report is preserved next to the import section
    assert (await row_of(owner_sessions, t, pkg))[2]["counts"]["lessons"] == 2


async def test_resources_are_copied_registered_and_related_correctly(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    doc = manifest()
    # a second lesson that references the SAME staged file (case-insensitively different spelling)
    doc["course"]["modules"][0]["lessons"].append(
        {
            "key": "l3",
            "title": "Again",
            "type": "document",
            "resources": [{"kind": "file", "path": "files/guide.pdf", "title": "Guide again"}],
        }
    )
    pkg = await ready_package(api, t, app_sessions, doc)
    result = await do_import(app_sessions, t, pkg)
    assert result is not None and result.status == "completed", result and result.report

    files = await q(
        owner_sessions,
        t,
        "SELECT id, course_id, storage_key, status, size_bytes, sha256, original_filename, "
        "category, extension FROM content_files",
    )
    assert len(files) == 1  # (6) one file row for two references
    fid, fcourse, key, fstatus, size, digest, name, category, extension = files[0]
    course_id = await scalar(owner_sessions, t, "SELECT id FROM courses")
    assert fcourse == course_id and fstatus == "ready" and size == len(PDF)
    assert key == file_key(t.id, fid) and name == "guide.pdf" and extension in ("pdf", ".pdf")
    assert await storage().get(key) == PDF  # (5) the bytes were copied to the course-file key
    import hashlib

    assert digest == hashlib.sha256(PDF).hexdigest()
    resources = await q(
        owner_sessions,
        t,
        "SELECT r.kind, r.file_id, r.url, r.title, r.is_primary, rev.state, l.course_id "
        "FROM course_lesson_resources r "
        "JOIN course_lesson_revisions rev ON rev.id = r.revision_id "
        "JOIN course_lessons l ON l.id = rev.lesson_id ORDER BY r.title",
    )
    assert [r[3] for r in resources] == ["Guide", "Guide again", "More"]
    file_refs = [r for r in resources if r[0] == "file"]
    assert len(file_refs) == 2 and {r[1] for r in file_refs} == {fid}
    assert all(r[5] == "draft" and r[6] == course_id for r in resources)
    link = next(r for r in resources if r[0] == "link")
    assert link[1] is None and link[2] == "https://example.com"
    assert next(r for r in resources if r[3] == "Guide")[4] is True
    # the source (staging) is purged once the import completed, the original ZIP is kept
    assert not await storage().exists(staged(t, pkg, "files/guide.pdf"))
    assert await storage().exists(f"tenants/{t.id}/lms/imports/{pkg}/package.zip")
    assert key.startswith(f"tenants/{t.id}/")


async def test_lessons_are_registered_through_the_revision_service(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    t: TenantData = await make_tenant()
    pkg = await ready_package(api, t, app_sessions)
    original = revision_service.save_draft
    calls: list[str] = []

    async def spy(ctx: Any, course_id: Any, lesson_id: Any, body: Any) -> Any:
        calls.append(body.title)
        return await original(ctx, course_id, lesson_id, body)

    monkeypatch.setattr(revision_service, "save_draft", spy)
    assert (await do_import(app_sessions, t, pkg)).status == "completed"
    assert calls == ["Welcome", "Reading"]  # manifest order: module lesson, then section lesson


# ----------------------------------------------------------------- state, claim and duplicates
async def test_package_that_is_not_ready_cannot_be_imported(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    pkg = await upload_package(admin, package())  # status 'uploaded', never validated
    assert await do_import(app_sessions, t, pkg) is None
    assert (await row_of(owner_sessions, t, pkg))[0] == "uploaded"
    assert await course_count(owner_sessions, t) == 0
    # the API refuses it as well
    r = await admin.call("POST", f"/import-packages/{pkg}/import")
    assert r.status_code == 409 and r.json()["error"]["code"] == "IMPORT_STATE"


async def test_manifest_sha_mismatch_prevents_the_import_and_creates_nothing(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    pkg = await ready_package(api, t, app_sessions)
    # tamper with the staged manifest after validation
    await storage().put(staged(t, pkg, "manifest.json"), b'{"tampered": true}')
    assert await do_import(app_sessions, t, pkg) is None
    status, code, report, _ = await row_of(owner_sessions, t, pkg)
    assert (status, code) == ("failed", "IMPORT_STAGING_MISSING")
    assert report["import"]["status"] == "failed" and report["counts"]["lessons"] == 2
    assert await course_count(owner_sessions, t) == 0
    audits = await q(
        owner_sessions,
        t,
        "SELECT outcome FROM audit_events WHERE action = 'lms.import_package.import_failed'",
    )
    assert [a[0] for a in audits] == ["failed"]


async def test_duplicate_job_does_not_create_a_second_course(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    pkg = await ready_package(api, t, app_sessions)
    assert (await do_import(app_sessions, t, pkg)).status == "completed"
    assert await do_import(app_sessions, t, pkg) is None  # the duplicate finds nothing to do
    assert await course_count(owner_sessions, t) == 1
    summaries = await q(
        owner_sessions, t, "SELECT count(*) FROM audit_events WHERE action = 'lms.course.imported'"
    )
    assert summaries[0][0] == 1


async def test_concurrent_attempts_claim_the_package_only_once(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    pkg = await ready_package(api, t, app_sessions)
    results = await asyncio.gather(
        *(do_import(app_sessions, t, pkg) for _ in range(4)), return_exceptions=True
    )
    assert not [r for r in results if isinstance(r, BaseException)], results
    assert [r.status for r in results if r is not None and not isinstance(r, BaseException)] == [
        "completed"
    ]
    assert await course_count(owner_sessions, t) == 1
    assert await scalar(owner_sessions, t, "SELECT count(*) FROM course_modules") == 1
    assert await scalar(owner_sessions, t, "SELECT count(*) FROM course_lessons") == 2


# ------------------------------------------------------------------------- failures and retry
async def test_failure_midway_marks_failed_removes_the_partial_course_and_retry_completes(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    pkg = await ready_package(api, t, app_sessions)
    original = revision_service.save_draft
    state = {"n": 0}

    async def flaky(ctx: Any, course_id: Any, lesson_id: Any, body: Any) -> Any:
        state["n"] += 1
        if state["n"] == 2:
            raise RuntimeError("boom with internal detail /secret/path")
        return await original(ctx, course_id, lesson_id, body)

    monkeypatch.setattr(revision_service, "save_draft", flaky)
    assert await do_import(app_sessions, t, pkg, chunk_lessons=1) is None
    status, code, report, _ = await row_of(owner_sessions, t, pkg)
    assert (status, code) == ("failed", "IMPORT_INTERNAL_ERROR")  # (14) never 'completed'
    assert "secret" not in str(report)  # no internal detail is stored or shown
    assert report["import"]["status"] == "failed" and report["import"]["courseId"] is None
    for table in ("courses", "course_modules", "course_sections", "course_lessons",
                  "course_lesson_revisions", "course_lesson_resources", "content_files"):  # fmt: skip
        assert await scalar(owner_sessions, t, f"SELECT count(*) FROM {table}") == 0, table  # noqa: S608
    file_id = importing.file_id_for(pkg, "files/guide.pdf")
    assert not await storage().exists(file_key(t.id, file_id))  # the copy was removed too
    assert await storage().exists(staged(t, pkg, "files/guide.pdf"))  # staging kept for retry
    # (22) failure audit, no success audit and no outbox event
    actions = await q(
        owner_sessions, t, "SELECT action, outcome FROM audit_events WHERE action LIKE 'lms.%'"
    )
    assert ("lms.import_package.import_failed", "failed") in [tuple(a) for a in actions]
    assert "lms.course.imported" not in [a[0] for a in actions]
    assert (
        await scalar(
            owner_sessions,
            t,
            "SELECT count(*) FROM outbox_events WHERE event_type = 'lms.course.imported'",
        )
        == 0
    )

    # (15) retry through the API restarts from scratch and ends with exactly one course
    monkeypatch.setattr(revision_service, "save_draft", original)
    r = await admin.call("POST", f"/import-packages/{pkg}/import")
    assert r.status_code == 202 and r.json()["data"]["status"] == "ready"
    done = await do_import(app_sessions, t, pkg)
    assert done is not None and done.status == "completed"
    assert await course_count(owner_sessions, t) == 1
    assert await scalar(owner_sessions, t, "SELECT count(*) FROM course_lessons") == 2
    assert await scalar(owner_sessions, t, "SELECT count(*) FROM content_files") == 1
    assert (
        await scalar(
            owner_sessions,
            t,
            "SELECT count(*) FROM audit_events WHERE action = 'lms.course.imported'",
        )
        == 1
    )


async def test_non_retryable_failure_cannot_be_restarted_through_the_api(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    pkg = await ready_package(api, t, app_sessions)
    await storage().put(staged(t, pkg, "manifest.json"), b"{}")
    await do_import(app_sessions, t, pkg)
    status, code, _, _ = await row_of(owner_sessions, t, pkg)
    assert status == "failed" and code == "IMPORT_STAGING_MISSING"
    r = await admin.call("POST", f"/import-packages/{pkg}/import")
    assert r.status_code == 409


@pytest.mark.parametrize("crash_after", [1, 3])
async def test_crash_then_stale_recovery_leaves_a_single_complete_course(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
    monkeypatch: pytest.MonkeyPatch,
    crash_after: int,
) -> None:
    """A process death (not an exception) after some lessons were committed in earlier chunks."""
    t: TenantData = await make_tenant()
    pkg = await ready_lessons_package(api, t, app_sessions, 5, code="CRASH")
    original = revision_service.save_draft
    state = {"n": 0}

    async def dying(ctx: Any, course_id: Any, lesson_id: Any, body: Any) -> Any:
        state["n"] += 1
        if state["n"] == crash_after + 1:
            raise Crash
        return await original(ctx, course_id, lesson_id, body)

    monkeypatch.setattr(revision_service, "save_draft", dying)
    job, session = await start_job(app_sessions, t, pkg)
    with pytest.raises(Crash):
        async with session:
            await importing.run_import(
                job,
                get_storage(make_settings()),
                make_settings(),
                pkg,
                ZipLimits(),
                chunk_lessons=1,
            )
    # what a dead worker leaves behind: 'importing', a committed partial draft course
    assert (await row_of(owner_sessions, t, pkg))[0] == "importing"
    assert await course_count(owner_sessions, t) == 1
    partial = await scalar(owner_sessions, t, "SELECT count(*) FROM course_lessons")
    assert 0 < partial <= 5
    # a fresh claim is NOT taken over
    monkeypatch.setattr(revision_service, "save_draft", original)
    assert await do_import(app_sessions, t, pkg) is None
    assert (await row_of(owner_sessions, t, pkg))[0] == "importing"
    assert await course_count(owner_sessions, t) == 1
    # (16) once stale it is recovered: the partial course is replaced, never duplicated
    await make_stale(owner_sessions, t, pkg)
    done = await do_import(app_sessions, t, pkg)
    assert done is not None and done.status == "completed"
    assert await course_count(owner_sessions, t) == 1
    assert await scalar(owner_sessions, t, "SELECT count(*) FROM course_modules") == 1
    assert await scalar(owner_sessions, t, "SELECT count(*) FROM course_lessons") == 5
    assert await scalar(owner_sessions, t, "SELECT count(*) FROM course_lesson_revisions") == 5
    assert done.report["import"]["attempt"] == 2
    assert done.report["import"]["counts"]["lessons"] == 5
    assert (
        await scalar(
            owner_sessions,
            t,
            "SELECT count(*) FROM audit_events WHERE action = 'lms.course.imported'",
        )
        == 1
    )
    assert (
        await scalar(
            owner_sessions,
            t,
            "SELECT count(*) FROM outbox_events WHERE event_type = 'lms.course.imported'",
        )
        == 1
    )


async def test_crash_right_after_the_claim_or_course_creation_is_recoverable(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    t: TenantData = await make_tenant()
    pkg = await ready_lessons_package(api, t, app_sessions, 2, code="EARLY")
    # (a) dies after the course was committed but before any module exists
    original = importing._Importer.run_tree  # noqa: SLF001

    async def die(self: Any) -> None:
        raise Crash

    monkeypatch.setattr(importing._Importer, "run_tree", die)  # noqa: SLF001
    job, session = await start_job(app_sessions, t, pkg)
    with pytest.raises(Crash):
        async with session:
            await importing.run_import(
                job, get_storage(make_settings()), make_settings(), pkg, ZipLimits()
            )
    assert await course_count(owner_sessions, t) == 1
    report = (await row_of(owner_sessions, t, pkg))[2]
    assert report["import"]["courseId"]  # the course id was recorded atomically with the course
    # a retry takes over only when stale, then discards and rebuilds
    monkeypatch.setattr(importing._Importer, "run_tree", original)  # noqa: SLF001
    await make_stale(owner_sessions, t, pkg)
    done = await do_import(app_sessions, t, pkg)
    assert done is not None and done.status == "completed"
    assert await course_count(owner_sessions, t) == 1


async def test_crash_between_claim_and_discard_does_not_orphan_the_dead_course(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Regression: the stale takeover used to clear the dead attempt's course id at claim time."""
    t: TenantData = await make_tenant()
    pkg = await ready_lessons_package(api, t, app_sessions, 2, code="ORPH")
    original_tree = importing._Importer.run_tree  # noqa: SLF001

    async def die(self: Any) -> None:
        raise Crash

    monkeypatch.setattr(importing._Importer, "run_tree", die)  # noqa: SLF001
    job, session = await start_job(app_sessions, t, pkg)
    with pytest.raises(Crash):
        async with session:
            await importing.run_import(
                job, get_storage(make_settings()), make_settings(), pkg, ZipLimits()
            )
    dead_course = (await row_of(owner_sessions, t, pkg))[2]["import"]["courseId"]
    await make_stale(owner_sessions, t, pkg)
    # second takeover also dies right after the claim (before the discard)
    original_discard = importing.discard_partial_course

    async def crash_discard(*args: Any, **kwargs: Any) -> Any:
        raise Crash

    monkeypatch.setattr(importing, "discard_partial_course", crash_discard)
    job, session = await start_job(app_sessions, t, pkg)
    with pytest.raises(Crash):
        async with session:
            await importing.run_import(
                job, get_storage(make_settings()), make_settings(), pkg, ZipLimits()
            )
    assert (await row_of(owner_sessions, t, pkg))[2]["import"]["courseId"] == dead_course
    # third takeover succeeds and cleans up the first attempt's course
    monkeypatch.setattr(importing, "discard_partial_course", original_discard)
    monkeypatch.setattr(importing._Importer, "run_tree", original_tree)  # noqa: SLF001
    await make_stale(owner_sessions, t, pkg)
    assert (await do_import(app_sessions, t, pkg)).status == "completed"
    assert await course_count(owner_sessions, t) == 1
    assert (
        await scalar(
            owner_sessions,
            t,
            "SELECT count(*) FROM courses WHERE id = :c",
            c=uuid.UUID(dead_course),
        )
        == 0
    )


async def test_crash_during_file_copy_leaves_no_orphan_after_recovery(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    t: TenantData = await make_tenant()
    pkg = await ready_package(api, t, app_sessions)
    store = get_storage(make_settings())
    target = file_key(t.id, importing.file_id_for(pkg, "files/guide.pdf"))
    original_put = type(store).put_stream

    async def copy_then_die(self: Any, key: str, chunks: Any, **kwargs: Any) -> Any:
        await original_put(self, key, chunks, **kwargs)  # the object is complete...
        if key == target:
            raise Crash  # ...but its row was never committed

    monkeypatch.setattr(type(store), "put_stream", copy_then_die)
    job, session = await start_job(app_sessions, t, pkg)
    with pytest.raises(Crash):
        async with session:
            await importing.run_import(job, store, make_settings(), pkg, ZipLimits())
    assert await store.exists(target)  # the documented orphan window
    assert await scalar(owner_sessions, t, "SELECT count(*) FROM content_files") == 0
    monkeypatch.setattr(type(store), "put_stream", original_put)
    await make_stale(owner_sessions, t, pkg)
    done = await do_import(app_sessions, t, pkg)
    assert done is not None and done.status == "completed"
    # the recovery overwrote it with the one registered object: same deterministic key, one row
    assert await scalar(owner_sessions, t, "SELECT count(*) FROM content_files") == 1
    assert await store.get(target) == PDF


async def test_storage_error_fails_retryably_and_cleans_the_partial_copy(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    t: TenantData = await make_tenant()
    pkg = await ready_package(api, t, app_sessions)
    store = get_storage(make_settings())
    target = file_key(t.id, importing.file_id_for(pkg, "files/guide.pdf"))
    original_put = type(store).put_stream

    async def broken(self: Any, key: str, chunks: Any, **kwargs: Any) -> Any:
        if key == target:
            await original_put(self, key, chunks, **kwargs)
            raise OSError("disk full")
        return await original_put(self, key, chunks, **kwargs)

    monkeypatch.setattr(type(store), "put_stream", broken)
    assert await do_import(app_sessions, t, pkg) is None
    status, code, _, _ = await row_of(owner_sessions, t, pkg)
    assert (status, code) == ("failed", "IMPORT_STORAGE_ERROR")
    assert code in importing.RETRYABLE_CODES
    assert not await store.exists(target)
    assert await course_count(owner_sessions, t) == 0


# ------------------------------------------------------------------------ authorization
async def test_permission_revoked_during_chunk_processing_fails_and_cleans_up(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    t: TenantData = await make_tenant()
    pkg = await ready_lessons_package(api, t, app_sessions, 5, code="REVOKE")
    original = JobAuthorization.revalidate
    calls = {"n": 0}

    async def revoking(self: JobAuthorization) -> Any:
        calls["n"] += 1
        if calls["n"] == 4:  # claim, course, then some chunks pass; then the role disappears
            await execute(
                owner_sessions, t, "DELETE FROM user_roles WHERE user_id = :u",
                u=t.people["admin"].user_id,
            )  # fmt: skip
        return await original(self)

    monkeypatch.setattr(JobAuthorization, "revalidate", revoking)
    assert await do_import(app_sessions, t, pkg, chunk_lessons=1) is None
    status, code, report, _ = await row_of(owner_sessions, t, pkg)
    assert (status, code) == ("failed", "IMPORT_AUTHORIZATION_LOST")
    assert code in importing.RETRYABLE_CODES  # retryable once the access is restored
    # cleanup still works without any permission, and removed ONLY this import's course
    assert await course_count(owner_sessions, t) == 0
    assert await scalar(owner_sessions, t, "SELECT count(*) FROM course_lessons") == 0
    assert report["import"]["courseId"] is None
    failures = await q(
        owner_sessions,
        t,
        "SELECT outcome FROM audit_events WHERE action = 'lms.import_package.import_failed'",
    )
    assert [f[0] for f in failures] == ["failed"]


async def test_user_without_permission_cannot_import_someone_elses_or_any_package(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    pkg = await ready_package(api, t, app_sessions)
    # a student cannot even start a job with these permissions
    session = app_sessions()
    async with session:
        with pytest.raises(Exception) as caught:  # ForbiddenError
            await JobAuthorization.start(
                session, make_settings(), tenant_id=t.id,
                user_id=t.people["student"].user_id, permissions=PERMS,
            )  # fmt: skip
        assert "ermission" in str(caught.value) or caught.type.__name__ == "ForbiddenError"
    # another permitted user (faculty) is not the uploader: the package is invisible to them
    try:
        await do_import(app_sessions, t, pkg, user="faculty")
    except Exception as exc:  # noqa: BLE001 - faculty may lack the course.create permission outright
        assert type(exc).__name__ in {"ForbiddenError", "NotFoundError"}
    assert (await row_of(owner_sessions, t, pkg))[0] == "ready"
    assert await course_count(owner_sessions, t) == 0


async def test_worker_leaves_the_package_ready_for_a_suspended_institution(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    pkg = await ready_package(api, t, app_sessions)
    async with owner_sessions() as s:
        await s.execute(text("UPDATE tenants SET status = 'suspended' WHERE id = :t"), {"t": t.id})
        await s.commit()
    outcome = await import_course_package(app_sessions, make_settings(), t.id, pkg)
    assert outcome == "tenant_inactive"
    assert (await row_of(owner_sessions, t, pkg))[
        0
    ] == "ready"  # documented: runs after reactivation
    assert await course_count(owner_sessions, t) == 0
    async with owner_sessions() as s:
        await s.execute(text("UPDATE tenants SET status = 'active' WHERE id = :t"), {"t": t.id})
        await s.commit()
    assert await import_course_package(app_sessions, make_settings(), t.id, pkg) == "completed"
    assert await course_count(owner_sessions, t) == 1


async def test_worker_fails_the_import_when_the_uploader_lost_the_permission(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    pkg = await ready_package(api, t, app_sessions)
    await execute(
        owner_sessions, t, "DELETE FROM user_roles WHERE user_id = :u", u=t.people["admin"].user_id
    )
    assert await import_course_package(app_sessions, make_settings(), t.id, pkg) == "failed"
    status, code, _, _ = await row_of(owner_sessions, t, pkg)
    assert (status, code) == ("failed", "IMPORT_AUTHORIZATION_LOST")
    assert await course_count(owner_sessions, t) == 0


async def test_cross_tenant_package_is_invisible_and_nothing_is_written(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    pkg = await ready_package(api, a, app_sessions)
    # tenant B's admin, even with a valid job, cannot see or import tenant A's package
    job, session = await start_job(app_sessions, b, pkg)
    async with session:
        assert (
            await importing.run_import(
                job, get_storage(make_settings()), make_settings(), pkg, ZipLimits()
            )
            is None
        )
    assert (await row_of(owner_sessions, a, pkg))[0] == "ready"
    assert await course_count(owner_sessions, a) == 0 and await course_count(owner_sessions, b) == 0
    assert await import_course_package(app_sessions, make_settings(), b.id, pkg) == "not_found"
    assert await storage().exists(staged(a, pkg, "files/guide.pdf"))  # A's staging untouched
    # the API for B answers 404
    assert (
        await (await admin_of(api, b)).call("POST", f"/import-packages/{pkg}/import")
    ).status_code == 404
    # a successful import of A only ever writes under A's prefix
    assert (await do_import(app_sessions, a, pkg)).status == "completed"
    keys = await q(owner_sessions, a, "SELECT storage_key FROM content_files")
    assert keys and all(k[0].startswith(f"tenants/{a.id}/") for k in keys)
    assert await scalar(owner_sessions, b, "SELECT count(*) FROM content_files") == 0


async def test_failed_import_never_touches_an_unrelated_course_or_file(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    t: TenantData = await make_tenant()
    # an unrelated, fully imported course (same user, a draft: the most "deletable" lookalike)
    other = await ready_package(api, t, app_sessions)
    assert (await do_import(app_sessions, t, other)).status == "completed"
    other_course = await scalar(owner_sessions, t, "SELECT id FROM courses")
    other_file_key = await scalar(owner_sessions, t, "SELECT storage_key FROM content_files")
    # a second package fails midway
    doc = manifest()
    doc["course"]["code"] = "SECOND"
    pkg = await ready_package(api, t, app_sessions, doc)
    original = revision_service.save_draft

    async def failing(ctx: Any, course_id: Any, lesson_id: Any, body: Any) -> Any:
        raise RuntimeError("boom")

    monkeypatch.setattr(revision_service, "save_draft", failing)
    assert await do_import(app_sessions, t, pkg) is None
    monkeypatch.setattr(revision_service, "save_draft", original)
    assert await course_count(owner_sessions, t) == 1
    assert await scalar(owner_sessions, t, "SELECT id FROM courses") == other_course
    assert await scalar(owner_sessions, t, "SELECT count(*) FROM course_lessons") == 2
    assert await scalar(owner_sessions, t, "SELECT count(*) FROM content_files") == 1
    assert await storage().get(other_file_key) == PDF


async def test_cleanup_refuses_a_course_that_is_no_longer_a_pure_draft(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Cleanup is bounded by the recorded course id plus draft + ownership + unpublished checks."""
    t: TenantData = await make_tenant()
    pkg = await ready_lessons_package(api, t, app_sessions, 2, code="KEEP")

    async def die(self: Any) -> None:
        raise Crash

    original_tree = importing._Importer.run_tree  # noqa: SLF001
    monkeypatch.setattr(importing._Importer, "run_tree", die)  # noqa: SLF001
    job, session = await start_job(app_sessions, t, pkg)
    with pytest.raises(Crash):
        async with session:
            await importing.run_import(
                job, get_storage(make_settings()), make_settings(), pkg, ZipLimits()
            )
    monkeypatch.setattr(importing._Importer, "run_tree", original_tree)  # noqa: SLF001
    # somebody else took ownership of the dead attempt's course meanwhile
    await execute(
        owner_sessions, t, "UPDATE courses SET created_by = :u", u=t.people["faculty"].user_id
    )
    await make_stale(owner_sessions, t, pkg)
    result = await do_import(app_sessions, t, pkg)
    assert result is None  # same course code exists: COURSE_CODE_EXISTS, the course is kept
    status, code, _, _ = await row_of(owner_sessions, t, pkg)
    assert (status, code) == ("failed", "COURSE_CODE_EXISTS")
    assert await course_count(owner_sessions, t) == 1  # not deleted


# --------------------------------------------------------------------- audit + chunk strategy
async def test_success_writes_exactly_one_summary_audit_and_one_outbox_event(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    pkg = await ready_package(api, t, app_sessions)
    assert (await do_import(app_sessions, t, pkg)).status == "completed"
    actions = [
        tuple(r)
        for r in await q(
            owner_sessions,
            t,
            "SELECT action, outcome FROM audit_events WHERE action LIKE 'lms.%' ORDER BY action",
        )
    ]
    assert actions == [
        ("lms.course.imported", "success"),
        ("lms.import_package.uploaded", "success"),
        ("lms.import_package.validated", "success"),
    ], actions
    events = await q(
        owner_sessions,
        t,
        "SELECT event_type FROM outbox_events WHERE event_type = 'lms.course.imported'",
    )
    assert len(events) == 1
    meta = (
        await q(
            owner_sessions,
            t,
            "SELECT metadata FROM audit_events WHERE action = 'lms.course.imported'",
        )
    )[0][0]
    assert meta["importId"] == str(pkg) and meta["importCounts"]["lessons"] == 2
    assert meta["counts"]  # the collector's absorbed routine events
    assert (await row_of(owner_sessions, t, pkg))[0] == "completed"


async def test_chunks_commit_progress_and_revalidate(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    pkg = await ready_lessons_package(api, t, app_sessions, 7, code="CHUNKS")
    job, session = await start_job(app_sessions, t, pkg)
    async with session:
        result = await importing.run_import(
            job, get_storage(make_settings()), make_settings(), pkg, ZipLimits(), chunk_lessons=3
        )
        revalidations = job.revalidations
    assert result is not None and result.status == "completed"
    # start + claim-time + course + 2 mid-run chunks (after lessons 3 and 6) + the final heartbeat
    assert revalidations >= 5
    assert result.report is not None and result.report["import"]["counts"]["lessons"] == 7
    positions = [
        r[0]
        for r in await q(owner_sessions, t, "SELECT position FROM course_lessons ORDER BY position")
    ]
    assert positions == sorted(positions) and len(set(positions)) == 7


async def test_large_import_does_not_grow_the_session_unboundedly_or_time_out(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    pkg = await ready_lessons_package(api, t, app_sessions, 60, code="LARGE")
    result = await do_import(app_sessions, t, pkg)
    assert result is not None and result.status == "completed"
    assert result.report["import"]["counts"]["lessons"] == 60
    assert await scalar(owner_sessions, t, "SELECT count(*) FROM course_lessons") == 60


def test_deterministic_file_ids_are_per_import_and_case_insensitive() -> None:
    a, b = uuid.uuid4(), uuid.uuid4()
    assert importing.file_id_for(a, "Files/Guide.pdf") == importing.file_id_for(
        a, "files/guide.pdf"
    )
    assert importing.file_id_for(a, "files/guide.pdf") != importing.file_id_for(
        b, "files/guide.pdf"
    )
    assert importing.file_id_for(a, "files/a.pdf") != importing.file_id_for(a, "files/b.pdf")


async def test_slow_chunks_still_heartbeat_by_time(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A chunk of slow work must not outlive the stale window without a commit + heartbeat."""
    t: TenantData = await make_tenant()
    pkg = await ready_lessons_package(api, t, app_sessions, 4, code="BEAT")
    monkeypatch.setattr(importing, "HEARTBEAT_SECONDS", 0.0)
    job, session = await start_job(app_sessions, t, pkg)
    async with session:
        result = await importing.run_import(
            job, get_storage(make_settings()), make_settings(), pkg, ZipLimits(), chunk_lessons=1000
        )
        revalidations = job.revalidations
    assert result is not None and result.status == "completed"
    assert revalidations >= 6  # 3 base + one per lesson after the first
