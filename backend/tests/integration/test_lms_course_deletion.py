"""Deleting a draft course whose lessons reference uploaded files, and cleaning up a failed import.

Regression: ``DELETE FROM courses`` cascades both to the lesson tree (which holds the lesson
resources) and to ``content_files``. The foreign key from ``course_lesson_resources.file_id`` to
``content_files`` is checked as soon as the ``content_files`` cascade runs, and PostgreSQL orders
the two cascades by trigger name, so the file rows could be removed while a resource still pointed
at them (an imported course, whose lessons always reference files, could not be deleted, and the
cleanup of a half-built import failed the same way).
"""

from collections.abc import Callable
from typing import Any

import pytest
from app.modules.lms.files import file_key
from app.modules.lms.services import import_course as importing
from app.modules.lms.services import revisions as revision_service
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.integration.conftest import TenantData
from tests.integration.test_institution_people import admin_of
from tests.integration.test_lms_import_course import (
    do_import,
    q,
    ready_package,
    scalar,
)
from tests.integration.test_lms_import_packages import storage
from tests.integration.test_lms_import_validation import manifest, row_of, staged

pytestmark = pytest.mark.integration

Sessions = async_sessionmaker[AsyncSession]
TREE = (
    "courses",
    "course_modules",
    "course_sections",
    "course_lessons",
    "course_lesson_revisions",
    "course_lesson_resources",
    "content_files",
)


def file_first_document(code: str = "DEL101") -> dict[str, Any]:
    """The lesson that references a file is created FIRST, so a later failure leaves a partial
    course whose lesson resources already point at a content file."""
    return manifest(
        code=code,
        modules=[
            {
                "key": "m1",
                "title": "Basics",
                "sections": [
                    {
                        "key": "s1",
                        "title": "Reading",
                        "lessons": [
                            {
                                "key": "la",
                                "title": "Guide",
                                "type": "document",
                                "resources": [
                                    {
                                        "kind": "file",
                                        "path": "files/guide.pdf",
                                        "title": "Guide",
                                        "primary": True,
                                    }
                                ],
                            },
                            {
                                "key": "lb",
                                "title": "Welcome",
                                "type": "text",
                                "bodyFile": "lessons/welcome.md",
                            },
                        ],
                    }
                ],
            }
        ],
    )


async def counts(owner_sessions: Sessions, t: TenantData) -> dict[str, int]:
    return {
        table: int(await scalar(owner_sessions, t, f"SELECT count(*) FROM {table}"))  # noqa: S608
        for table in TREE
    }


async def imported_course(
    api: Any,
    t: TenantData,
    app_sessions: Sessions,
    document: dict[str, Any],
) -> Any:
    pkg = await ready_package(api, t, app_sessions, document)
    done = await do_import(app_sessions, t, pkg)
    assert done is not None and done.status == "completed"
    return pkg


async def test_an_imported_draft_course_can_be_deleted_and_nothing_else_is_touched(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: Sessions,
    owner_sessions: Sessions,
) -> None:
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    await imported_course(api, a, app_sessions, file_first_document("DEL-A"))
    await imported_course(api, b, app_sessions, file_first_document("DEL-B"))
    before_b = await counts(owner_sessions, b)
    assert before_b["course_lesson_resources"] == 1 and before_b["content_files"] == 1
    file_a = (await q(owner_sessions, a, "SELECT storage_key FROM content_files"))[0][0]
    file_b = (await q(owner_sessions, b, "SELECT storage_key FROM content_files"))[0][0]
    assert await storage().exists(file_a) and await storage().exists(file_b)
    course_a = await scalar(owner_sessions, a, "SELECT id FROM courses")

    admin = await admin_of(api, a)
    deleted = await admin.call("DELETE", f"/courses/{course_a}")
    assert deleted.status_code == 204, deleted.text

    assert set((await counts(owner_sessions, a)).values()) == {0}  # the whole tree is gone
    assert not await storage().exists(file_a)  # and the stored copy of its file
    assert (
        await scalar(
            owner_sessions,
            a,
            "SELECT count(*) FROM audit_events WHERE action = 'lms.course.deleted'",
        )
        == 1
    )
    # the import package of the deleted course is untouched (it can be imported again)
    assert (await q(owner_sessions, a, "SELECT status FROM content_imports"))[0][0] == "completed"
    # another institution's imported course is exactly as it was
    assert await counts(owner_sessions, b) == before_b
    assert await storage().exists(file_b)


async def test_a_failed_import_after_a_file_was_attached_is_cleaned_up_and_retries(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: Sessions,
    owner_sessions: Sessions,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    t: TenantData = await make_tenant()
    other: TenantData = await make_tenant()
    await imported_course(api, other, app_sessions, file_first_document("DEL-OTHER"))
    other_before = await counts(owner_sessions, other)
    admin = await admin_of(api, t)
    await admin.ok("POST", "/courses", {"title": "Unrelated", "code": "KEEP-ME"}, status=201)
    pkg = await ready_package(api, t, app_sessions, file_first_document())

    original = revision_service.save_draft
    calls = {"n": 0}

    async def flaky(ctx: Any, course_id: Any, lesson_id: Any, body: Any) -> Any:
        calls["n"] += 1
        if calls["n"] == 2:  # the first lesson (with its file resource) is already saved
            raise RuntimeError("boom")
        return await original(ctx, course_id, lesson_id, body)

    monkeypatch.setattr(revision_service, "save_draft", flaky)
    assert await do_import(app_sessions, t, pkg, chunk_lessons=1) is None
    status, code, report, _ = await row_of(owner_sessions, t, pkg)
    assert (status, code) == ("failed", "IMPORT_INTERNAL_ERROR")  # never stuck in 'importing'
    assert report["import"]["status"] == "failed" and report["import"]["courseId"] is None
    after = await counts(owner_sessions, t)
    assert after["courses"] == 1  # only the unrelated course remains
    assert {k: v for k, v in after.items() if k != "courses"} == {k: 0 for k in TREE[1:]}
    assert (await q(owner_sessions, t, "SELECT code FROM courses")) == [("KEEP-ME",)]
    file_id = importing.file_id_for(pkg, "files/guide.pdf")
    assert not await storage().exists(file_key(t.id, file_id))  # the copied file was removed
    assert await storage().exists(staged(t, pkg, "files/guide.pdf"))  # staging kept for a retry
    assert await counts(owner_sessions, other) == other_before  # nobody else was touched

    monkeypatch.setattr(revision_service, "save_draft", original)
    assert (await admin.call("POST", f"/import-packages/{pkg}/import")).status_code == 202
    done = await do_import(app_sessions, t, pkg)
    assert done is not None and done.status == "completed"
    final = await counts(owner_sessions, t)
    assert (final["courses"], final["course_lessons"], final["content_files"]) == (2, 2, 1)
    assert final["course_lesson_resources"] == 1
