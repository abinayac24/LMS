"""Who may publish a course: the supported role/permission combinations (read-only investigation).

Nothing is granted automatically. Faculty and Course Instructor do NOT hold ``course.publish``;
publishing is possible only for holders of the permission, i.e. an Institution/Academic Admin, or a
custom role that an administrator has *explicitly* given ``course.publish``.
"""

import uuid
from collections.abc import Callable
from typing import Any

import pytest
from httpx import AsyncClient

from tests.integration.conftest import TenantData
from tests.integration.test_institution_people import (
    PASSWORD,
    Client,
    admin_of,
    build_hierarchy,
    make_staff,
    settle,
)
from tests.integration.test_lms_structure import new_lesson, new_module
from tests.integration.test_role_editing import _custom_role, _holder

pytestmark = pytest.mark.integration


async def _course_with_published_lesson(admin: Client, code: str, dept: str) -> str:
    course = (
        await admin.ok(
            "POST", "/courses", {"title": f"C {code}", "code": code, "departmentId": dept}, status=201
        )
    )["id"]
    module = await new_module(admin, course, "M")
    lesson = await new_lesson(admin, course, module["id"], "L")
    base = f"/courses/{course}/lessons/{lesson['id']}"
    draft = await admin.ok(
        "PUT",
        f"{base}/draft",
        {
            "title": "L",
            "lessonType": "text",
            "bodyMarkdown": "# Hello",
            "durationMinutes": 5,
            "resources": [],
            "version": lesson["draft"]["version"],
        },
    )
    await admin.ok("POST", f"{base}/draft/publish", {"version": draft["draft"]["version"]})
    return course


async def _status(admin: Client, course: str) -> str:
    return (await admin.get(f"/courses/{course}")).json()["data"]["status"]


async def test_publish_is_limited_to_explicit_holders_of_course_publish(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    h = await build_hierarchy(admin)
    mine = await _course_with_published_lesson(admin, "PUB-1", h["dept"])
    other = await _course_with_published_lesson(admin, "PUB-2", h["dept"])

    # Faculty (section scope) and a Course Instructor never publish: no permission, 403
    faculty = await make_staff(admin, "faculty", "section", h["a"])
    assert (await faculty.call("POST", f"/courses/{mine}/publish")).status_code == 403
    assert (await faculty.call("POST", f"/courses/{mine}/unpublish")).status_code == 403
    head = await make_staff(admin, "department_head", "department", h["dept"])
    assert (await head.call("POST", f"/courses/{mine}/publish")).status_code == 403
    assert await _status(admin, mine) == "draft"

    # a custom role WITHOUT course.publish does not help either
    editor = await _holder(
        admin, await _custom_role(admin, "Editor", ["course.view", "course.content.manage"])
    )
    assert (await editor.call("POST", f"/courses/{mine}/publish")).status_code == 403

    # a custom role that an administrator explicitly gave course.publish may publish and unpublish
    publisher = await _holder(
        admin, await _custom_role(admin, "Publisher", ["course.view", "course.publish"])
    )
    assert (await publisher.call("POST", f"/courses/{mine}/publish")).status_code == 200
    assert await _status(admin, mine) == "published"
    assert (await publisher.call("POST", f"/courses/{mine}/unpublish")).status_code == 200
    assert await _status(admin, mine) == "draft"

    # the same permission held only on a department that does not contain the course is refused
    other_dept = (
        await admin.ok(
            "POST",
            "/departments",
            {"code": "D9", "name": "Elsewhere", "campusId": h["campus"]},
            status=201,
        )
    )["id"]
    scoped_role = await _custom_role(admin, "Dept publisher", ["course.view", "course.publish"])
    email = f"{uuid.uuid4().hex[:10]}@staff.test"
    await admin.ok(
        "POST", "/users", {"email": email, "fullName": "Scoped", "password": PASSWORD}, status=201
    )
    user = (await admin.get("/users", q=email)).json()["data"][0]
    await admin.ok(
        "POST",
        "/role-assignments",
        {"userId": user["id"], "roleId": scoped_role["id"], "scopeType": "department",
         "scopeId": other_dept},
        status=201,
    )
    login = await api.post(
        "/api/v1/auth/login", headers=t.headers, json={"email": email, "password": PASSWORD}
    )
    await settle(api, t, login.json()["data"]["accessToken"])
    scoped = Client(api, t, login.json()["data"]["accessToken"])
    # out of scope the course is not even visible: 404 (hides existence) or 403, never 200
    assert (await scoped.call("POST", f"/courses/{other}/publish")).status_code in (403, 404)
    assert await _status(admin, other) == "draft"
