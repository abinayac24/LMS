"""Integration tests for lesson revisions (Sprint 1B): lifecycle, immutability, rollback, isolation."""

import uuid
from collections.abc import Callable
from typing import Any

import pytest
from app.db.tenant_context import bind_tenant
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.integration.conftest import TenantData, access_token
from tests.integration.test_institution_people import Client, admin_of
from tests.integration.test_lms_structure import new_course, new_lesson, new_module

pytestmark = pytest.mark.integration


def draft_body(lesson: dict[str, Any], **over: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "title": lesson["draft"]["title"] if lesson.get("draft") else "T",
        "lessonType": "text",
        "bodyMarkdown": "# Hello\n\nbody",
        "durationMinutes": 5,
        "resources": [],
    }
    if lesson.get("draft"):
        body["version"] = lesson["draft"]["version"]
    body.update(over)
    return body


async def setup(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> tuple[TenantData, Client, str, str]:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    course = (await new_course(admin, f"REV{uuid.uuid4().hex[:6].upper()}"))["id"]
    module = (await new_module(admin, course, "M"))["id"]
    return t, admin, course, module


async def test_revision_lifecycle_publish_edit_rollback(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    _, admin, course, module = await setup(api, make_tenant)
    base = f"/courses/{course}/lessons"
    lesson = await new_lesson(admin, course, module, "Intro")
    lid = lesson["id"]

    # an empty text draft cannot be published; a stale version cannot either
    r = await admin.call(
        "POST", f"{base}/{lid}/draft/publish", {"version": lesson["draft"]["version"]}
    )
    assert r.status_code == 422 and r.json()["error"]["code"] == "NOT_PUBLISHABLE"

    lesson = await admin.ok(
        "PUT", f"{base}/{lid}/draft", draft_body(lesson, bodyMarkdown="v1 text")
    )
    assert lesson["state"] == "draft" and lesson["draft"]["bodyMarkdown"] == "v1 text"
    r = await admin.call("POST", f"{base}/{lid}/draft/publish", {"version": 99})
    assert r.status_code == 409 and r.json()["error"]["code"] == "STALE_VERSION"
    stale = await admin.call("PUT", f"{base}/{lid}/draft", draft_body(lesson, version=99))
    assert stale.status_code == 409

    lesson = await admin.ok(
        "POST",
        f"{base}/{lid}/draft/publish",
        {"version": lesson["draft"]["version"], "changeNote": "first"},
    )
    assert lesson["state"] == "published" and lesson["isPublished"] is True
    assert lesson["draft"] is None and lesson["published"]["revisionNumber"] == 1
    assert lesson["published"]["publishedAt"] and lesson["published"]["publishedByName"]

    # editing a published lesson creates a new draft; the published content is untouched
    lesson = await admin.ok(
        "PUT", f"{base}/{lid}/draft", draft_body({}, title="Intro", bodyMarkdown="v2 text")
    )
    assert lesson["state"] == "published_with_draft" and lesson["draft"]["revisionNumber"] == 2
    assert lesson["published"]["bodyMarkdown"] == "v1 text"
    published_preview = (await admin.get(f"{base}/{lid}/preview", source="published")).json()[
        "data"
    ]
    assert published_preview["bodyMarkdown"] == "v1 text"
    draft_preview = (await admin.get(f"{base}/{lid}/preview")).json()["data"]
    assert draft_preview["bodyMarkdown"] == "v2 text"
    # a second "first save" without a version is refused while a draft exists
    r = await admin.call("PUT", f"{base}/{lid}/draft", draft_body({}, title="Intro"))
    assert r.status_code == 409

    # discard returns to the published version
    lesson = await admin.ok("DELETE", f"{base}/{lid}/draft")
    assert lesson["state"] == "published" and lesson["draft"] is None

    lesson = await admin.ok(
        "PUT", f"{base}/{lid}/draft", draft_body({}, title="Intro", bodyMarkdown="v3 text")
    )
    lesson = await admin.ok(
        "POST", f"{base}/{lid}/draft/publish", {"version": lesson["draft"]["version"]}
    )
    assert lesson["published"]["bodyMarkdown"] == "v3 text"

    history = (await admin.get(f"{base}/{lid}/revisions")).json()["data"]
    assert [(h["revisionNumber"], h["state"]) for h in history] == [
        (2, "published"),
        (1, "superseded"),
    ]

    # rollback copies revision 1 into a NEW draft; published content stays v3 until it is published
    lesson = await admin.ok(
        "POST", f"{base}/{lid}/revisions/{history[1]['id']}/restore", {}, status=201
    )
    assert lesson["draft"]["bodyMarkdown"] == "v1 text"
    assert lesson["draft"]["restoredFromRevisionId"] == history[1]["id"]
    assert lesson["published"]["bodyMarkdown"] == "v3 text"
    r = await admin.call("POST", f"{base}/{lid}/revisions/{history[1]['id']}/restore", {})
    assert r.status_code == 409 and r.json()["error"]["code"] == "DRAFT_EXISTS"
    lesson = await admin.ok(
        "POST",
        f"{base}/{lid}/revisions/{history[1]['id']}/restore",
        {"replaceDraft": True},
        status=201,
    )
    lesson = await admin.ok(
        "POST", f"{base}/{lid}/draft/publish", {"version": lesson["draft"]["version"]}
    )
    assert lesson["published"]["bodyMarkdown"] == "v1 text"
    history = (await admin.get(f"{base}/{lid}/revisions")).json()["data"]
    assert [h["state"] for h in history].count("published") == 1

    # a never-published lesson keeps its only draft
    fresh = await new_lesson(admin, course, module, "Fresh")
    r = await admin.call("DELETE", f"{base}/{fresh['id']}/draft")
    assert r.status_code == 409 and r.json()["error"]["code"] == "LAST_DRAFT"


async def test_lesson_types_resources_and_content_rules(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    _, admin, course, module = await setup(api, make_tenant)
    base = f"/courses/{course}/lessons"

    # link lesson: needs a primary http(s) link; dangerous schemes are never stored
    link = await new_lesson(admin, course, module, "Reading", lesson_type="link")
    for bad in ("javascript:alert(1)", "data:text/html,x", "ftp://x.org/f", "https://a b.org"):
        r = await admin.call(
            "PUT",
            f"{base}/{link['id']}/draft",
            draft_body(
                link,
                lessonType="link",
                resources=[{"kind": "link", "url": bad, "title": "x", "isPrimary": True}],
            ),
        )
        assert r.status_code == 400, bad
    r = await admin.call(
        "POST", f"{base}/{link['id']}/draft/publish", {"version": link["draft"]["version"]}
    )
    assert r.status_code == 422
    link = await admin.ok(
        "PUT",
        f"{base}/{link['id']}/draft",
        draft_body(
            link,
            lessonType="link",
            resources=[
                {"kind": "link", "url": "https://example.org/a", "title": "Ref", "isPrimary": True}
            ],
        ),
    )
    assert link["draft"]["resources"][0]["url"] == "https://example.org/a"
    link = await admin.ok(
        "POST", f"{base}/{link['id']}/draft/publish", {"version": link["draft"]["version"]}
    )
    assert link["state"] == "published"

    # video lesson accepts an external URL for now
    video = await new_lesson(admin, course, module, "Talk", lesson_type="video")
    video = await admin.ok(
        "PUT",
        f"{base}/{video['id']}/draft",
        draft_body(
            video,
            lessonType="video",
            resources=[
                {
                    "kind": "link",
                    "url": "https://video.example.org/w",
                    "title": "Talk",
                    "isPrimary": True,
                }
            ],
        ),
    )
    video = await admin.ok(
        "POST", f"{base}/{video['id']}/draft/publish", {"version": video["draft"]["version"]}
    )
    assert video["state"] == "published"

    # Sprint 1C: a file resource must reference a READY file of the course (see test_lms_files.py); an unknown file is refused, and a document lesson without its file cannot be published
    doc = await new_lesson(admin, course, module, "Slides", lesson_type="document")
    r = await admin.call(
        "PUT",
        f"{base}/{doc['id']}/draft",
        draft_body(
            doc,
            lessonType="document",
            resources=[
                {"kind": "file", "fileId": str(uuid.uuid4()), "title": "f", "isPrimary": True}
            ],
        ),
    )
    assert r.status_code == 422 and r.json()["error"]["code"] == "FILE_NOT_AVAILABLE"
    r = await admin.call(
        "POST", f"{base}/{doc['id']}/draft/publish", {"version": doc["draft"]["version"]}
    )
    assert r.status_code == 422

    # content limits
    r = await admin.call("PUT", f"{base}/{doc['id']}/draft", draft_body(doc, bodyMarkdown="a\x00b"))
    assert r.status_code == 400
    r = await admin.call(
        "PUT", f"{base}/{doc['id']}/draft", draft_body(doc, bodyMarkdown="x" * 100_001)
    )
    assert r.status_code == 400
    # Markdown whitespace is preserved exactly
    kept = await admin.ok(
        "PUT", f"{base}/{doc['id']}/draft", draft_body(doc, bodyMarkdown="    code\n\n")
    )
    assert kept["draft"]["bodyMarkdown"] == "    code\n\n"
    # two primaries are refused
    two = [
        {"kind": "link", "url": "https://e.org/1", "title": "1", "isPrimary": True},
        {"kind": "link", "url": "https://e.org/2", "title": "2", "isPrimary": True},
    ]
    r = await admin.call("PUT", f"{base}/{doc['id']}/draft", draft_body(kept, resources=two))
    assert r.status_code == 400


async def test_published_revisions_are_immutable_in_the_database(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t, admin, course, module = await setup(api, make_tenant)
    base = f"/courses/{course}/lessons"
    lesson = await new_lesson(admin, course, module, "Frozen", lesson_type="link")
    lesson = await admin.ok(
        "PUT",
        f"{base}/{lesson['id']}/draft",
        draft_body(
            lesson,
            lessonType="link",
            resources=[{"kind": "link", "url": "https://e.org/x", "title": "x", "isPrimary": True}],
        ),
    )
    lesson = await admin.ok(
        "POST", f"{base}/{lesson['id']}/draft/publish", {"version": lesson["draft"]["version"]}
    )
    lid, rid = lesson["id"], lesson["published"]["id"]
    # a second draft so the pointer guard has something to refuse
    lesson = await admin.ok(
        "PUT", f"{base}/{lid}/draft", draft_body({}, title="Frozen", lessonType="link")
    )
    draft_id = lesson["draft"]["id"]

    statements = [
        ("UPDATE course_lesson_revisions SET body_markdown = 'hacked' WHERE id = :r", "immutable"),
        ("UPDATE course_lesson_revisions SET title = 'hacked' WHERE id = :r", "immutable"),
        (
            "UPDATE course_lesson_revisions SET state = 'draft', published_at = NULL WHERE id = :r",
            "check|draft",
        ),
        ("UPDATE course_lesson_resources SET title = 'hacked' WHERE revision_id = :r", "immutable"),
        ("DELETE FROM course_lesson_resources WHERE revision_id = :r", "immutable"),
        (
            "INSERT INTO course_lesson_resources (tenant_id, revision_id, kind, url, title) "
            "VALUES (:t, :r, 'link', 'https://e.org/y', 'y')",
            "immutable",
        ),
        ("DELETE FROM course_lesson_revisions WHERE id = :r", "cannot be deleted"),
        # the published pointer may only reference a published revision (here: the draft)
        (
            "UPDATE course_lessons SET published_revision_id = :d WHERE id = :l",
            "published revision",
        ),
    ]
    for sql, expected in statements:
        async with app_sessions() as session:
            await bind_tenant(session, t.id)
            with pytest.raises(Exception, match=expected):
                await session.execute(
                    text(sql),
                    {"r": uuid.UUID(rid), "d": uuid.UUID(draft_id), "l": uuid.UUID(lid), "t": t.id},
                )
            await session.rollback()

    # still intact, and a draft's own content is editable
    again = await admin.ok("GET", f"{base}/{lid}")
    assert again["published"]["id"] == rid

    # deleting the lesson removes every revision (cascade is allowed; direct deletes are not)
    r = await admin.call("DELETE", f"{base}/{lid}")
    assert r.status_code == 409 and r.json()["error"]["code"] == "IMPACT_CONFIRMATION_REQUIRED"
    assert (
        await admin.call("DELETE", f"{base}/{lid}", params={"confirm": "true"})
    ).status_code == 204
    async with app_sessions() as session:
        await bind_tenant(session, t.id)
        left = (
            await session.execute(
                text("SELECT count(*) FROM course_lesson_revisions WHERE lesson_id = :l"),
                {"l": uuid.UUID(lid)},
            )
        ).scalar_one()
        assert left == 0


async def test_course_delete_blocked_by_published_content(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    _, admin, course, module = await setup(api, make_tenant)
    base = f"/courses/{course}/lessons"
    # draft-only content does not block deleting a draft course
    other = (await new_course(admin, "DEL-OK"))["id"]
    om = await new_module(admin, other, "M")
    await new_lesson(admin, other, om["id"], "L")
    assert (await admin.call("DELETE", f"/courses/{other}")).status_code == 204

    lesson = await new_lesson(admin, course, module, "Live")
    lesson = await admin.ok(
        "PUT", f"{base}/{lesson['id']}/draft", draft_body(lesson, bodyMarkdown="x")
    )
    await admin.ok(
        "POST", f"{base}/{lesson['id']}/draft/publish", {"version": lesson["draft"]["version"]}
    )
    deps = (await admin.get(f"/courses/{course}/dependents")).json()["data"]
    assert deps["canDelete"] is False and deps["blockers"]
    r = await admin.call("DELETE", f"/courses/{course}")
    assert r.status_code == 409 and r.json()["error"]["code"] == "HAS_PUBLISHED_CONTENT"


async def test_content_is_tenant_isolated_and_hidden_from_students(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    ta, admin_a, course_a, module_a = await setup(api, make_tenant)
    tb: TenantData = await make_tenant()
    admin_b = await admin_of(api, tb)
    lesson = await new_lesson(admin_a, course_a, module_a, "Secret")

    for path in (
        f"/courses/{course_a}/outline",
        f"/courses/{course_a}/lessons/{lesson['id']}",
        f"/courses/{course_a}/lessons/{lesson['id']}/revisions",
        f"/courses/{course_a}/lessons/{lesson['id']}/preview",
    ):
        assert (await admin_b.get(path)).status_code == 404
    r = await admin_b.call("POST", f"/courses/{course_a}/modules", {"title": "x"})
    assert r.status_code == 404
    r = await admin_b.call(
        "PUT", f"/courses/{course_a}/lessons/{lesson['id']}/draft", draft_body(lesson)
    )
    assert r.status_code == 404

    student = Client(api, ta, await access_token(api, ta, "student"))
    for method, path in (
        ("GET", f"/courses/{course_a}/lessons/{lesson['id']}/preview"),
        ("GET", f"/courses/{course_a}/lessons/{lesson['id']}/revisions"),
        ("PUT", f"/courses/{course_a}/lessons/{lesson['id']}/draft"),
    ):
        r = await student.call(method, path, draft_body(lesson) if method == "PUT" else None)
        assert r.status_code == 403
