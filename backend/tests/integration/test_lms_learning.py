"""Integration tests for the student learning portal (Sprint 1D): course assignment, publication,
visibility of every level, progress, enrolment rules and tenant isolation."""

import uuid
from collections.abc import Callable
from typing import Any

import pytest
from app.db.tenant_context import bind_tenant
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.integration.conftest import TenantData, access_token
from tests.integration.test_institution_people import Client, admin_of, build_hierarchy
from tests.integration.test_lms_structure import new_course, new_lesson, new_module

pytestmark = pytest.mark.integration


async def enrol_seeded_student(
    t: TenantData,
    admin: Client,
    owner_sessions: async_sessionmaker[AsyncSession],
    status: str = "active",
) -> dict[str, str]:
    """Give the tenant's seeded student account a profile and an enrolment in a new batch."""
    h = await build_hierarchy(admin)
    async with owner_sessions() as s:
        await bind_tenant(s, t.id)
        student_id = uuid.uuid4()
        await s.execute(
            text(
                "INSERT INTO student_profiles (id, tenant_id, user_id, enrollment_no) "
                "VALUES (:i, :t, :u, :e)"
            ),
            {
                "i": student_id,
                "t": t.id,
                "u": t.people["student"].user_id,
                "e": f"E{uuid.uuid4().hex[:8]}",
            },
        )
        await s.execute(
            text(
                "INSERT INTO student_enrollments (tenant_id, student_id, program_id, "
                "academic_year_id, batch_id, section_id, status) "
                "VALUES (:t, :s, :p, :y, :b, :sec, :st)"
            ),
            {
                "t": t.id,
                "s": student_id,
                "p": uuid.UUID(h["program"]),
                "y": uuid.UUID(h["year"]),
                "b": uuid.UUID(h["batch"]),
                "sec": uuid.UUID(h["a"]),
                "st": status,
            },
        )
        await s.commit()
    return {**h, "student_id": str(student_id)}


async def publish_text_lesson(
    admin: Client, course: str, module: str, title: str, section: str | None = None
) -> dict[str, Any]:
    lesson = await new_lesson(admin, course, module, title, section=section)
    saved = await admin.ok(
        "PUT",
        f"/courses/{course}/lessons/{lesson['id']}/draft",
        {
            "title": title,
            "lessonType": "text",
            "bodyMarkdown": f"# {title}\n\nBody.",
            "version": lesson["draft"]["version"],
        },
    )
    await admin.ok(
        "POST",
        f"/courses/{course}/lessons/{lesson['id']}/draft/publish",
        {"version": saved["draft"]["version"]},
    )
    return lesson


async def publish_module(admin: Client, course: str, module: dict[str, Any]) -> None:
    await admin.ok(
        "PATCH",
        f"/courses/{course}/modules/{module['id']}",
        {"isPublished": True, "version": module["version"]},
    )


async def student_titles(student: Client) -> list[str]:
    return [c["title"] for c in (await student.get("/learn/courses")).json()["data"]]


async def test_course_visibility_progress_and_enrolment_rules(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    student = Client(api, t, await access_token(api, t, "student"))
    h = await enrol_seeded_student(t, admin, owner_sessions)

    course = (await new_course(admin, "LRN-1"))["id"]
    module = await new_module(admin, course, "Module 1")
    section = await admin.ok(
        "POST", f"/courses/{course}/modules/{module['id']}/sections", {"title": "Sec"}, status=201
    )
    loose = await publish_text_lesson(admin, course, module["id"], "Loose lesson")
    inside = await publish_text_lesson(admin, course, module["id"], "In section", section["id"])
    hidden = await publish_text_lesson(admin, course, module["id"], "Hidden lesson")
    draft_only = await new_lesson(admin, course, module["id"], "Never published")
    await publish_module(admin, course, module)

    # nothing is visible while the course is a draft and unassigned
    assert await student_titles(student) == []
    # a course with no published lesson cannot be published
    empty = (await new_course(admin, "LRN-EMPTY"))["id"]
    assert (await admin.call("POST", f"/courses/{empty}/publish")).status_code == 409

    published = await admin.ok("POST", f"/courses/{course}/publish")
    assert published["status"] == "published"
    assert await student_titles(student) == []  # published but not assigned: still invisible
    assert (await student.call("GET", f"/learn/courses/{course}")).status_code == 404

    # students cannot assign, publish or see staff endpoints
    assert (
        await student.call("PUT", f"/courses/{course}/assignments", {"batchIds": [h["batch"]]})
    ).status_code == 403
    assert (await student.call("POST", f"/courses/{course}/unpublish")).status_code == 403

    await admin.ok("PUT", f"/courses/{course}/assignments", {"batchIds": [h["batch"]]})
    assert await student_titles(student) == ["Course LRN-1"]

    # the section is not published yet: its lesson is hidden; the unpublished lesson never shows
    detail = (await student.get(f"/learn/courses/{course}")).json()["data"]
    assert detail["totalLessons"] == 2 + 0  # loose + hidden-flag lessons only (section hidden)
    names = [lsn["title"] for m in detail["modules"] for lsn in m["lessons"]]
    assert "Never published" not in names and "In section" not in names
    assert detail["modules"][0]["sections"] == []

    sec = await admin.ok("GET", f"/courses/{course}/outline")
    sec_row = next(s for m in sec["modules"] for s in m["sections"])
    await admin.ok(
        "PATCH",
        f"/courses/{course}/sections/{section['id']}",
        {"isPublished": True, "version": sec_row["version"]},
    )
    detail = (await student.get(f"/learn/courses/{course}")).json()["data"]
    assert detail["totalLessons"] == 3
    assert [s["title"] for s in detail["modules"][0]["sections"]] == ["Sec"]
    # loose lessons are listed before the sections; the order of reading is stable
    assert detail["nextLessonId"] == loose["id"] and detail["progressPercent"] == 0

    # progress: mark complete (idempotent), undo
    done = await student.ok("POST", f"/learn/lessons/{loose['id']}/complete")
    assert done["completedLessons"] == 1 and done["progressPercent"] == 33
    again = await student.ok("POST", f"/learn/lessons/{loose['id']}/complete")
    assert again["completedLessons"] == 1
    card = (await student.get("/learn/courses")).json()["data"][0]
    assert card["started"] is True and card["completedLessons"] == 1
    lesson_view = (await student.get(f"/learn/courses/{course}/lessons/{loose['id']}")).json()[
        "data"
    ]
    assert lesson_view["completed"] is True and lesson_view["bodyMarkdown"].startswith("# Loose")
    undone = await student.ok("DELETE", f"/learn/lessons/{loose['id']}/complete")
    assert undone["completedLessons"] == 0 and undone["completed"] is False

    # a never-published lesson cannot be completed or read
    assert (
        await student.call("POST", f"/learn/lessons/{draft_only['id']}/complete")
    ).status_code == 404
    assert (
        await student.call("GET", f"/learn/courses/{course}/lessons/{draft_only['id']}")
    ).status_code == 404

    # hiding a lesson removes it from the curriculum and from progress
    flag = (await admin.get(f"/courses/{course}/lessons/{hidden['id']}")).json()["data"]
    await admin.ok(
        "PATCH",
        f"/courses/{course}/lessons/{hidden['id']}",
        {"isPublished": False, "version": flag["version"]},
    )
    assert (await student.get(f"/learn/courses/{course}")).json()["data"]["totalLessons"] == 2
    assert (
        await student.call("GET", f"/learn/courses/{course}/lessons/{hidden['id']}")
    ).status_code == 404

    # section assignment works the same way (and replaces the batch assignment)
    await admin.ok("PUT", f"/courses/{course}/assignments", {"sectionIds": [h["a"]]})
    assert await student_titles(student) == ["Course LRN-1"]
    await admin.ok("PUT", f"/courses/{course}/assignments", {"sectionIds": [h["b"]]})
    assert await student_titles(student) == []  # the student is in section A, not B
    await admin.ok("PUT", f"/courses/{course}/assignments", {"batchIds": [h["batch"]]})
    assert await student_titles(student) == ["Course LRN-1"]

    # unpublishing hides it at once, content and progress are kept
    await admin.ok("POST", f"/courses/{course}/unpublish")
    assert await student_titles(student) == []
    assert (await student.call("GET", f"/learn/courses/{course}")).status_code == 404
    await admin.ok("POST", f"/courses/{course}/publish")
    assert await student_titles(student) == ["Course LRN-1"]
    _ = inside

    # a withdrawn enrolment or a disabled profile ends access
    async with owner_sessions() as s:
        await bind_tenant(s, t.id)
        await s.execute(
            text("UPDATE student_enrollments SET status = 'withdrawn' WHERE tenant_id = :t"),
            {"t": t.id},
        )
        await s.commit()
    assert await student_titles(student) == []
    assert (await student.call("GET", f"/learn/courses/{course}")).status_code == 404

    # staff are not learners
    assert (await admin.get("/learn/courses")).json()["data"] == []


async def test_assignment_rules_and_tenant_isolation(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    other: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    other_admin = await admin_of(api, other)
    h = await enrol_seeded_student(t, admin, owner_sessions)
    foreign = await build_hierarchy(other_admin)

    course = (await new_course(admin, "ASG-1"))["id"]
    # another institution's batch/section does not exist here
    assert (
        await admin.call("PUT", f"/courses/{course}/assignments", {"batchIds": [foreign["batch"]]})
    ).status_code == 404
    assert (
        await admin.call("PUT", f"/courses/{course}/assignments", {"sectionIds": [foreign["a"]]})
    ).status_code == 404

    saved = await admin.ok(
        "PUT", f"/courses/{course}/assignments", {"batchIds": [h["batch"]], "sectionIds": [h["b"]]}
    )
    assert saved["batchIds"] == [h["batch"]] and saved["sectionIds"] == [h["b"]]
    assert (await admin.get(f"/courses/{course}/assignments")).json()["data"]["batchIds"] == [
        h["batch"]
    ]
    # the other institution cannot see or change this course's audience
    assert (await other_admin.call("GET", f"/courses/{course}/assignments")).status_code == 404
    assert (
        await other_admin.call("PUT", f"/courses/{course}/assignments", {"batchIds": []})
    ).status_code == 404

    # a closed batch cannot be newly assigned
    await admin.ok("POST", f"/batches/{h['batch']}/close")
    other_course = (await new_course(admin, "ASG-2"))["id"]
    assert (
        await admin.call("PUT", f"/courses/{other_course}/assignments", {"batchIds": [h["batch"]]})
    ).status_code == 400

    # a student of another institution sees nothing of this one
    other_student = Client(api, other, await access_token(api, other, "student"))
    assert (await other_student.get("/learn/courses")).json()["data"] == []
    assert (await other_student.call("GET", f"/learn/courses/{course}")).status_code == 404


async def test_audience_batch_section_visibility_and_closed_batch(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    """Batch = all its sections; section = only that section; unticking hides at once; a closed
    batch hides the course while its assignment rows stay (and can still be removed)."""
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    student = Client(api, t, await access_token(api, t, "student"))
    h = await enrol_seeded_student(t, admin, owner_sessions)  # the student is in section A

    course = (await new_course(admin, "AUD-1"))["id"]
    module = await new_module(admin, course, "Module 1")
    await publish_text_lesson(admin, course, module["id"], "Lesson")
    await publish_module(admin, course, module)
    await admin.ok("POST", f"/courses/{course}/publish")

    # section B only: the student (section A) must not see it
    await admin.ok("PUT", f"/courses/{course}/assignments", {"sectionIds": [h["b"]]})
    assert await student_titles(student) == []
    # section A only: visible
    await admin.ok("PUT", f"/courses/{course}/assignments", {"sectionIds": [h["a"]]})
    assert await student_titles(student) == ["Course AUD-1"]
    # the whole batch includes every section
    await admin.ok("PUT", f"/courses/{course}/assignments", {"batchIds": [h["batch"]]})
    assert await student_titles(student) == ["Course AUD-1"]
    # unticking everything hides it immediately
    await admin.ok("PUT", f"/courses/{course}/assignments", {"batchIds": [], "sectionIds": []})
    assert await student_titles(student) == []

    # the assignment read-back carries status, campus and batch ids for the dialog
    await admin.ok("PUT", f"/courses/{course}/assignments", {"sectionIds": [h["a"]]})
    out = (await admin.get(f"/courses/{course}/assignments")).json()["data"]
    assert out["sections"][0]["status"] == "active" and out["sections"][0]["batchId"] == h["batch"]
    assert out["sections"][0]["campusId"]

    # a closed batch no longer shows the course (batch and section assignments alike) ...
    await admin.ok("PUT", f"/courses/{course}/assignments", {"batchIds": [h["batch"]]})
    assert await student_titles(student) == ["Course AUD-1"]
    await admin.ok("POST", f"/batches/{h['batch']}/close")
    assert await student_titles(student) == []
    assert (await student.call("GET", f"/learn/courses/{course}")).status_code == 404
    # ... but the rows are kept, reported as closed, and can still be removed
    out = (await admin.get(f"/courses/{course}/assignments")).json()["data"]
    assert out["batchIds"] == [h["batch"]] and out["batches"][0]["status"] == "closed"
    await admin.ok("POST", f"/batches/{h['batch']}/reopen", {"reason": "Late admissions"})
    assert await student_titles(student) == ["Course AUD-1"]
    await admin.ok("POST", f"/batches/{h['batch']}/close")
    await admin.ok("PUT", f"/courses/{course}/assignments", {"batchIds": []})
    assert (await admin.get(f"/courses/{course}/assignments")).json()["data"]["batchIds"] == []
