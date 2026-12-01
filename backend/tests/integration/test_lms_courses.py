"""Integration tests for Course Management (Sprint 1A)."""

from collections.abc import Callable
from typing import Any

import pytest
from httpx import AsyncClient

from tests.integration.conftest import TenantData, access_token
from tests.integration.test_institution_people import (
    Client,
    admin_of,
    build_hierarchy,
    make_staff,
    role_id,
)

pytestmark = pytest.mark.integration


async def test_course_category_lifecycle(api: AsyncClient, make_tenant: Callable[..., Any]) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)

    # 1. Create parent category
    cat_parent = await admin.ok(
        "POST",
        "/course-categories",
        {"name": "Computer Science", "code": "CS-CAT", "description": "Computing disciplines"},
        status=201,
    )
    assert cat_parent["code"] == "CS-CAT"
    assert cat_parent["name"] == "Computer Science"

    # 2. Duplicate category code is refused
    conflict = await admin.call(
        "POST",
        "/course-categories",
        {"name": "Another CS", "code": "CS-CAT"},
    )
    assert conflict.status_code == 409

    # 3. Create child category
    cat_child = await admin.ok(
        "POST",
        "/course-categories",
        {"name": "Software Engineering", "code": "SE-CAT", "parentId": cat_parent["id"]},
        status=201,
    )
    assert cat_child["parentId"] == cat_parent["id"]

    # 4. List categories returns both
    cats_list = (await admin.get("/course-categories")).json()["data"]
    codes = [c["code"] for c in cats_list]
    assert "CS-CAT" in codes
    assert "SE-CAT" in codes

    # 5. Delete child category
    del_res = await admin.call("DELETE", f"/course-categories/{cat_child['id']}")
    assert del_res.status_code == 204


async def test_course_crud_and_versioning(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)

    # Create category first
    cat = await admin.ok(
        "POST",
        "/course-categories",
        {"name": "Engineering", "code": "ENG-CAT"},
        status=201,
    )

    # 1. Create a course in draft status
    course = await admin.ok(
        "POST",
        "/courses",
        {
            "title": "Intro to Algorithms",
            "code": "ALGO101",
            "categoryId": cat["id"],
            "summary": "Core algorithmic thinking and complexity",
            "description": "Sorting, searching, dynamic programming",
            "duration": "10 weeks",
            "learningObjectives": ["Analyze Big-O complexity", "Implement graph traversals"],
        },
        status=201,
    )
    assert course["code"] == "ALGO101"
    assert course["status"] == "draft"
    assert course["version"] == 1
    assert len(course["learningObjectives"]) == 2

    # 2. Duplicate course code is refused with 409
    dup_conflict = await admin.call(
        "POST",
        "/courses",
        {"title": "Algorithms 2", "code": "ALGO101"},
    )
    assert dup_conflict.status_code == 409

    # 3. Update course details with optimistic concurrency
    updated = await admin.ok(
        "PATCH",
        f"/courses/{course['id']}",
        {
            "title": "Algorithms and Data Structures",
            "summary": "Updated comprehensive syllabus",
            "version": 1,
        },
    )
    assert updated["title"] == "Algorithms and Data Structures"
    assert updated["version"] == 2

    # 4. Stale version update is refused with STALE_VERSION
    stale = await admin.call(
        "PATCH",
        f"/courses/{course['id']}",
        {"title": "Stale Title", "version": 1},
    )
    assert stale.status_code == 409
    assert stale.json()["error"]["code"] == "STALE_VERSION"

    # 5. Duplicate course as draft
    dup_res = await admin.ok(
        "POST",
        f"/courses/{course['id']}/duplicate",
        {"newTitle": "Algorithms (Accelerated)", "newCode": "ALGO101-ACC"},
        status=201,
    )
    assert dup_res["code"] == "ALGO101-ACC"
    assert dup_res["status"] == "draft"

    # 6. Archive and restore course
    archived = await admin.ok("POST", f"/courses/{course['id']}/archive")
    assert archived["status"] == "archived"

    # Non-draft course cannot be deleted
    refused_del = await admin.call("DELETE", f"/courses/{course['id']}")
    assert refused_del.status_code == 409
    assert refused_del.json()["error"]["code"] == "NOT_DRAFT"

    # Restore to draft
    restored = await admin.ok("POST", f"/courses/{course['id']}/restore")
    assert restored["status"] == "draft"

    # 7. Check dependents on draft course
    deps = (await admin.get(f"/courses/{course['id']}/dependents")).json()["data"]
    assert deps["canDelete"] is True

    # 8. Delete draft course
    del_res = await admin.call("DELETE", f"/courses/{course['id']}")
    assert del_res.status_code == 204

    # Verify course is gone
    get_res = await admin.call("GET", f"/courses/{course['id']}")
    assert get_res.status_code == 404


async def test_course_instructor_management_and_role_sync(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    faculty_user = t.people["faculty"]

    # 1. Create a course
    course = await admin.ok(
        "POST",
        "/courses",
        {"title": "Operating Systems", "code": "OS201"},
        status=201,
    )

    # 2. Assign faculty user as primary instructor
    instructors = await admin.ok(
        "POST",
        f"/courses/{course['id']}/instructors",
        {"userId": str(faculty_user.user_id), "isPrimary": True},
        status=201,
    )
    assert len(instructors) == 1
    assert instructors[0]["userId"] == str(faculty_user.user_id)
    assert instructors[0]["isPrimary"] is True

    # 3. Verify instructor listing on course
    course_data = (await admin.get(f"/courses/{course['id']}")).json()["data"]
    assert len(course_data["instructors"]) == 1
    assert course_data["instructors"][0]["isPrimary"] is True

    # 4. Remove instructor
    del_res = await admin.call(
        "DELETE", f"/courses/{course['id']}/instructors/{faculty_user.user_id}"
    )
    assert del_res.status_code == 204

    # 5. Verify instructor is removed
    instructors_after = (await admin.get(f"/courses/{course['id']}/instructors")).json()["data"]
    assert len(instructors_after) == 0


async def test_placement_changes_need_course_create_and_stay_inside_scope(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    """Faculty (course.update) cannot move a course; admins can; a Department Head only within
    their own department. Unchanged placement values are accepted (the edit form sends them)."""
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    h = await build_hierarchy(admin)
    dept2 = await admin.ok(
        "POST",
        "/departments",
        {"campusId": h["campus"], "code": "D2", "name": "Dept 2"},
        status=201,
    )
    cat1 = await admin.ok("POST", "/course-categories", {"name": "One", "code": "C1"}, status=201)
    cat2 = await admin.ok("POST", "/course-categories", {"name": "Two", "code": "C2"}, status=201)
    course = await admin.ok(
        "POST",
        "/courses",
        {"title": "Placed", "code": "PLC1", "departmentId": h["dept"], "categoryId": cat1["id"]},
        status=201,
    )
    cid = course["id"]
    await admin.ok(
        "POST",
        f"/courses/{cid}/instructors",
        {"userId": str(t.people["faculty"].user_id), "isPrimary": True},
        status=201,
    )
    faculty = Client(api, t, await access_token(api, t, "faculty"))

    # Faculty may edit the course itself, and may resend its unchanged placement
    edited = await faculty.ok(
        "PATCH",
        f"/courses/{cid}",
        {
            "title": "Placed (edited)",
            "departmentId": h["dept"],
            "categoryId": cat1["id"],
            "campusId": None,
            "version": course["version"],
        },
    )
    assert edited["title"] == "Placed (edited)" and edited["departmentId"] == h["dept"]

    # ...but cannot move it: department, campus or category
    version = edited["version"]
    for change in (
        {"departmentId": dept2["id"]},
        {"departmentId": None},
        {"campusId": h["campus"]},
        {"categoryId": cat2["id"]},
        {"categoryId": None},
    ):
        r = await faculty.call("PATCH", f"/courses/{cid}", {**change, "version": version})
        assert r.status_code == 403, change
    unchanged = (await admin.get(f"/courses/{cid}")).json()["data"]
    assert unchanged["departmentId"] == h["dept"] and unchanged["categoryId"] == cat1["id"]
    assert unchanged["version"] == version  # refused edits changed nothing

    # a Department Head re-categorises inside their department, but cannot move it out
    head = await make_staff(admin, "department_head", "department", h["dept"])
    ok_edit = await head.ok(
        "PATCH", f"/courses/{cid}", {"categoryId": cat2["id"], "version": version}
    )
    assert ok_edit["categoryId"] == cat2["id"]
    r = await head.call(
        "PATCH", f"/courses/{cid}", {"departmentId": dept2["id"], "version": ok_edit["version"]}
    )
    assert r.status_code == 403

    # an institution admin may re-place it anywhere
    moved = await admin.ok(
        "PATCH", f"/courses/{cid}", {"departmentId": dept2["id"], "version": ok_edit["version"]}
    )
    assert moved["departmentId"] == dept2["id"]


async def test_faculty_cannot_be_assigned_at_department_scope(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    """Faculty are assignable on sections and courses only: a department grant would give
    them every course (and its content) in the department."""
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    h = await build_hierarchy(admin)
    r = await admin.call(
        "POST",
        "/role-assignments",
        {
            "userId": str(t.people["faculty"].user_id),
            "roleId": await role_id(admin, "faculty"),
            "scopeType": "department",
            "scopeId": h["dept"],
        },
    )
    assert r.status_code == 422 and r.json()["error"]["code"] == "INVALID_SCOPE"
