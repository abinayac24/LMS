"""Phase 2 step 3 hardening: a course that a package import is still building is read-only.

The lock is the ``importing`` ``content_imports`` row that records the course
(``common.ensure_not_importing``). Only the import's own job passes it.
"""

import uuid
from collections.abc import Callable
from typing import Any

import pytest
from app.core.errors import ConflictError
from app.core.storage import get_storage
from app.modules.lms.common import ensure_not_importing
from app.modules.lms.schemas import DraftIn, LessonCreate, ModuleCreate
from app.modules.lms.services import import_course as importing
from app.modules.lms.services import lessons as lesson_service
from app.modules.lms.services import revisions as revision_service
from app.modules.lms.services import structure as structure_service
from app.modules.lms.services.zip_reader import ZipLimits
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.integration.conftest import TenantData, make_settings
from tests.integration.test_institution_people import admin_of
from tests.integration.test_lms_import_course import (
    Crash,
    course_count,
    do_import,
    make_stale,
    ready_lessons_package,
    ready_package,
    scalar,
    start_job,
)
from tests.integration.test_lms_import_validation import row_of

pytestmark = pytest.mark.integration


async def locked_course(
    api: Any,
    t: TenantData,
    sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
    monkeypatch: pytest.MonkeyPatch,
    code: str = "LOCK",
) -> tuple[uuid.UUID, uuid.UUID, uuid.UUID, uuid.UUID]:
    """A worker that 'died' mid-import: status importing and a committed partial course with a
    module and lessons. Returns (package, course, module, lesson)."""
    pkg = await ready_lessons_package(api, t, sessions, 5, code=code)
    original = revision_service.save_draft
    state = {"n": 0}

    async def dying(ctx: Any, course_id: Any, lesson_id: Any, body: Any) -> Any:
        state["n"] += 1
        if state["n"] == 3:
            raise Crash
        return await original(ctx, course_id, lesson_id, body)

    monkeypatch.setattr(revision_service, "save_draft", dying)
    job, session = await start_job(sessions, t, pkg)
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
    monkeypatch.setattr(revision_service, "save_draft", original)
    course = await scalar(owner_sessions, t, "SELECT id FROM courses WHERE code = :c", c=code)
    module = await scalar(owner_sessions, t, "SELECT id FROM course_modules LIMIT 1")
    lesson = await scalar(owner_sessions, t, "SELECT id FROM course_lessons LIMIT 1")
    assert (await row_of(owner_sessions, t, pkg))[0] == "importing"
    return pkg, course, module, lesson


async def test_staff_cannot_change_or_publish_a_course_that_is_being_imported(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    _, course, module, lesson = await locked_course(
        api, t, app_sessions, owner_sessions, monkeypatch
    )
    calls: list[tuple[str, str, Any]] = [
        ("PATCH", f"/courses/{course}", {"title": "Hijacked", "version": 1}),
        ("POST", f"/courses/{course}/publish", None),
        ("POST", f"/courses/{course}/unpublish", None),
        ("POST", f"/courses/{course}/archive", None),
        ("POST", f"/courses/{course}/restore", None),
        ("POST", f"/courses/{course}/duplicate", {"newTitle": "Copy", "newCode": "LOCK-COPY"}),
        ("DELETE", f"/courses/{course}", None),
        ("POST", f"/courses/{course}/modules", {"title": "Extra"}),
        ("PATCH", f"/courses/{course}/modules/{module}", {"title": "Renamed", "version": 1}),
        ("DELETE", f"/courses/{course}/modules/{module}", None),
        ("POST", f"/courses/{course}/modules/{module}/sections", {"title": "S"}),
        (
            "POST",
            f"/courses/{course}/lessons",
            {"moduleId": str(module), "title": "Extra", "lessonType": "text"},
        ),
        ("PATCH", f"/courses/{course}/lessons/{lesson}", {"isRequired": False, "version": 1}),
        ("DELETE", f"/courses/{course}/lessons/{lesson}", None),
    ]
    for method, path, body in calls:
        r = await admin.call(method, path, body)
        assert r.status_code == 409, (method, path, r.status_code, r.text)
        assert r.json()["error"]["code"] == "COURSE_IMPORTING", (method, path, r.text)

    # the service layer (modules, lessons, revisions) refuses too, for any non-importer context
    job, session = await start_job(app_sessions, t, uuid.uuid4())  # not this import's collector
    async with session:
        with pytest.raises(ConflictError) as caught:
            await structure_service.create_module(job.ctx, course, ModuleCreate(title="x"))
        assert caught.value.code == "COURSE_IMPORTING"
        await session.rollback()
        with pytest.raises(ConflictError):
            await lesson_service.create_lesson(
                job.ctx, course, LessonCreate(module_id=module, title="x", lesson_type="text")
            )
        await session.rollback()
        with pytest.raises(ConflictError):
            await revision_service.save_draft(
                job.ctx, course, lesson, DraftIn(title="x", lesson_type="text", version=1)
            )
    title = await scalar(owner_sessions, t, "SELECT title FROM courses WHERE id = :c", c=course)
    assert title != "Hijacked"
    assert (
        await scalar(owner_sessions, t, "SELECT status FROM courses WHERE id = :c", c=course)
        == "draft"
    )
    assert await scalar(owner_sessions, t, "SELECT count(*) FROM course_modules") == 1


async def test_unrelated_courses_stay_editable_while_another_is_importing(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    await locked_course(api, t, app_sessions, owner_sessions, monkeypatch)
    made = await admin.call("POST", "/courses", {"title": "Other", "code": "OTHER"})
    assert made.status_code == 201, made.text
    other = made.json()["data"]
    r = await admin.call(
        "PATCH", f"/courses/{other['id']}", {"title": "Other 2", "version": other["version"]}
    )
    assert r.status_code == 200, r.text
    r = await admin.call("POST", f"/courses/{other['id']}/modules", {"title": "M"})
    assert r.status_code == 201, r.text


async def test_course_becomes_editable_once_the_import_completes(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    pkg, course, _, _ = await locked_course(api, t, app_sessions, owner_sessions, monkeypatch)
    blocked = await admin.call("POST", f"/courses/{course}/modules", {"title": "x"})
    assert blocked.status_code == 409
    await make_stale(owner_sessions, t, pkg)
    done = await do_import(app_sessions, t, pkg)  # recovery replaces the partial course
    assert done is not None and done.status == "completed"
    new_course = await scalar(owner_sessions, t, "SELECT id FROM courses")
    got = await admin.call("GET", f"/courses/{new_course}")
    assert got.status_code == 200
    r = await admin.call(
        "PATCH",
        f"/courses/{new_course}",
        {"title": "Edited", "version": got.json()["data"]["version"]},
    )
    assert r.status_code == 200, r.text
    r = await admin.call("POST", f"/courses/{new_course}/modules", {"title": "More"})
    assert r.status_code == 201, r.text
    lesson = await scalar(owner_sessions, t, "SELECT id FROM course_lessons LIMIT 1")
    lesson_version = await scalar(
        owner_sessions, t, "SELECT version FROM course_lessons WHERE id = :i", i=lesson
    )
    r = await admin.call(
        "PATCH",
        f"/courses/{new_course}/lessons/{lesson}",
        {"isRequired": False, "version": lesson_version},
    )
    assert r.status_code == 200, r.text


async def test_failed_import_still_cleans_up_a_locked_partial_course(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    t: TenantData = await make_tenant()
    pkg, course, _, _ = await locked_course(api, t, app_sessions, owner_sessions, monkeypatch)
    job, session = await start_job(app_sessions, t, pkg)
    async with session:
        await importing.fail_import(
            job,
            session,
            get_storage(make_settings()),
            t.people["admin"].user_id,
            pkg,
            "IMPORT_INTERNAL_ERROR",
            "x",
        )
    assert (await row_of(owner_sessions, t, pkg))[0] == "failed"
    assert await course_count(owner_sessions, t) == 0
    assert (
        await scalar(owner_sessions, t, "SELECT count(*) FROM courses WHERE id = :c", c=course) == 0
    )


async def test_import_lock_is_tenant_isolated_and_only_the_importer_bypasses_it(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    pkg, course, _, _ = await locked_course(api, a, app_sessions, owner_sessions, monkeypatch)
    # another tenant's admin gets plain 404s: no hint that an import is running
    other = await admin_of(api, b)
    for method, path, body in (
        ("PATCH", f"/courses/{course}", {"title": "x", "version": 1}),
        ("POST", f"/courses/{course}/publish", None),
        ("POST", f"/courses/{course}/modules", {"title": "x"}),
    ):
        r = await other.call(method, path, body)
        assert r.status_code == 404, (path, r.text)
    # RLS: from tenant B's session the import row is invisible, so the guard finds nothing
    job_b, session_b = await start_job(app_sessions, b, uuid.uuid4())
    async with session_b:
        await ensure_not_importing(job_b.ctx, course)
    # the importer's own context (collector of THIS import, same user) passes
    job_a, session_a = await start_job(app_sessions, a, pkg)
    async with session_a:
        await ensure_not_importing(job_a.ctx, course)
    # a different import id, or the same id for a different user, does not
    job_x, session_x = await start_job(app_sessions, a, uuid.uuid4())
    async with session_x:
        with pytest.raises(ConflictError):
            await ensure_not_importing(job_x.ctx, course)
    job_y, session_y = await start_job(app_sessions, a, pkg)
    async with session_y:
        job_y.ctx.user_id = a.people["faculty"].user_id  # same import id, another user
        with pytest.raises(ConflictError):
            await ensure_not_importing(job_y.ctx, course)


async def test_importer_is_not_blocked_by_its_own_lock_end_to_end(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    pkg = await ready_package(api, t, app_sessions)
    # chunk_lessons=1: many committed 'importing' states, each followed by guarded writes
    done = await do_import(app_sessions, t, pkg, chunk_lessons=1)
    assert done is not None and done.status == "completed"
    assert await scalar(owner_sessions, t, "SELECT count(*) FROM course_lessons") == 2
