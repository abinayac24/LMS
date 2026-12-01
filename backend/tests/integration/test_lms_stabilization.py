"""Sprint 1B stabilization: instructor assignment rules, category hierarchy, concurrency locks."""

import asyncio
import uuid
from collections.abc import Callable
from typing import Any

import pytest
from app.authz.system_roles import SYSTEM_ROLE_INDEX
from app.db.tenant_context import bind_tenant
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.integration.conftest import TenantData
from tests.integration.test_institution_people import (
    PASSWORD,
    Client,
    admin_of,
    build_hierarchy,
    make_staff,
    role_id,
    settle,
)
from tests.integration.test_lms_structure import new_course, new_lesson, new_module

pytestmark = pytest.mark.integration


async def new_staff_user(admin: Client, name: str = "Staff Person") -> tuple[str, str]:
    email = f"{uuid.uuid4().hex[:10]}@staff.test"
    await admin.ok(
        "POST", "/users", {"email": email, "fullName": name, "password": PASSWORD}, status=201
    )
    user = (await admin.get("/users", q=email)).json()["data"][0]
    return user["id"], email


async def course_roles(
    owner_sessions: async_sessionmaker[AsyncSession], t: TenantData, user_id: str
) -> set[str]:
    async with owner_sessions() as s:
        await bind_tenant(s, t.id)
        rows = await s.execute(
            text(
                "SELECT r.key FROM user_roles ur JOIN roles r ON r.id = ur.role_id "
                "WHERE ur.user_id = :u AND ur.scope_type = 'course'"
            ),
            {"u": uuid.UUID(user_id)},
        )
        return {r[0] for r in rows}


# ------------------------------------------------------------------ instructor assignment
def test_course_instructor_template_holds_exactly_three_permissions() -> None:
    template = SYSTEM_ROLE_INDEX["course_instructor"]
    assert set(template.permissions) == {"course.view", "course.update", "course.content.manage"}
    assert template.allowed_scope_types == ("course",)
    assert template.user_type == "staff"


async def test_only_active_staff_can_be_instructors(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    course = (await new_course(admin, "INS-1"))["id"]
    url = f"/courses/{course}/instructors"

    # a student account is refused
    r = await admin.call("POST", url, {"userId": str(t.people["student"].user_id)})
    assert r.status_code == 422 and r.json()["error"]["code"] == "INSTRUCTOR_NOT_STAFF"
    # an unknown user is not found
    assert (await admin.call("POST", url, {"userId": str(uuid.uuid4())})).status_code == 404

    # invited and suspended memberships / users are refused
    for column, table, value in (
        ("status", "tenant_memberships", "invited"),
        ("status", "tenant_memberships", "suspended"),
        ("status", "users", "disabled"),
        ("status", "tenant_memberships", "removed"),
    ):
        user_id, _ = await new_staff_user(admin)
        async with owner_sessions() as s:
            await bind_tenant(s, t.id)
            key = "user_id" if table == "tenant_memberships" else "id"
            await s.execute(
                text(f"UPDATE {table} SET {column} = :v WHERE {key} = :u"),  # noqa: S608
                {"v": value, "u": uuid.UUID(user_id)},
            )
            await s.commit()
        r = await admin.call("POST", url, {"userId": user_id})
        assert r.status_code == 422 and r.json()["error"]["code"] == "INSTRUCTOR_NOT_ACTIVE", (
            table,
            value,
            r.text,
        )
        assert await course_roles(owner_sessions, t, user_id) == set()  # nothing was granted

    # an active staff member is accepted and gets the narrow role (not Faculty)
    good_id, _ = await new_staff_user(admin)
    await admin.ok("POST", url, {"userId": good_id, "isPrimary": True}, status=201)
    assert await course_roles(owner_sessions, t, good_id) == {"course_instructor"}

    # removing the instructor revokes the grant
    assert (await admin.call("DELETE", f"{url}/{good_id}")).status_code == 204
    assert await course_roles(owner_sessions, t, good_id) == set()


async def test_instructor_assignment_cannot_escalate_privileges(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    h = await build_hierarchy(admin)
    course = (
        await admin.ok(
            "POST",
            "/courses",
            {"title": "Esc", "code": "ESC-1", "departmentId": h["dept"]},
            status=201,
        )
    )["id"]
    url = f"/courses/{course}/instructors"
    target_id, _ = await new_staff_user(admin)

    # a custom role that may assign instructors but does NOT hold course.update / content.manage
    role = await admin.ok(
        "POST",
        "/roles",
        {"name": "Assigner", "permissions": ["course.view", "course.instructor.manage"]},
        status=201,
    )
    user_id, email = await new_staff_user(admin, "Assigner")
    await admin.ok(
        "POST",
        "/role-assignments",
        {"userId": user_id, "roleId": role["id"], "scopeType": "tenant"},
        status=201,
    )
    login = await api.post(
        "/api/v1/auth/login", headers=t.headers, json={"email": email, "password": PASSWORD}
    )
    assert login.status_code == 200, login.text
    await settle(api, t, login.json()["data"]["accessToken"])
    assigner = Client(api, t, login.json()["data"]["accessToken"])

    r = await assigner.call("POST", url, {"userId": target_id})
    assert r.status_code == 422 and r.json()["error"]["code"] == "PRIVILEGE_ESCALATION"
    assert await course_roles(owner_sessions, t, target_id) == set()

    # a Department Head holds all three permissions, so they may assign inside their department
    head = await make_staff(admin, "department_head", "department", h["dept"])
    await head.ok("POST", url, {"userId": target_id}, status=201)
    assert await course_roles(owner_sessions, t, target_id) == {"course_instructor"}


async def test_legacy_faculty_course_grants_are_still_revoked_with_the_instructor(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    """Assignments made before the Course Instructor role existed hold Faculty on the course."""
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    course = (await new_course(admin, "LEG-1"))["id"]
    user_id, _ = await new_staff_user(admin)
    faculty_role = await role_id(admin, "faculty")
    async with owner_sessions() as s:
        await bind_tenant(s, t.id)
        # the Access screen cannot assign on course scope; Sprint 1A wrote this grant directly
        await s.execute(
            text(
                "INSERT INTO user_roles (tenant_id, user_id, role_id, scope_type, scope_id) "
                "VALUES (:t, :u, :r, 'course', :c)"
            ),
            {
                "t": t.id,
                "u": uuid.UUID(user_id),
                "r": uuid.UUID(faculty_role),
                "c": uuid.UUID(course),
            },
        )
        await s.execute(
            text(
                "INSERT INTO course_instructors (tenant_id, course_id, user_id) VALUES (:t, :c, :u)"
            ),
            {"t": t.id, "c": uuid.UUID(course), "u": uuid.UUID(user_id)},
        )
        await s.commit()
    assert await course_roles(owner_sessions, t, user_id) == {"faculty"}
    assert (
        await admin.call("DELETE", f"/courses/{course}/instructors/{user_id}")
    ).status_code == 204
    assert await course_roles(owner_sessions, t, user_id) == set()


# ------------------------------------------------------------------ categories
async def new_category(admin: Client, code: str, parent: str | None = None) -> dict[str, Any]:
    body: dict[str, Any] = {"name": f"Cat {code}", "code": code}
    if parent:
        body["parentId"] = parent
    return await admin.ok("POST", "/course-categories", body, status=201)


async def test_category_parent_can_be_changed_cleared_and_stays_acyclic(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    a, b, c = [(await new_category(admin, code))["id"] for code in ("A", "B", "C")]

    moved = await admin.ok("PATCH", f"/course-categories/{b}", {"parentId": a, "version": 1})
    assert moved["parentId"] == a and moved["parentName"] == "Cat A"
    cleared = await admin.ok("PATCH", f"/course-categories/{b}", {"parentId": None, "version": 2})
    assert cleared["parentId"] is None
    # a PATCH that does not mention parentId leaves it alone
    await admin.ok("PATCH", f"/course-categories/{b}", {"parentId": a, "version": 3})
    renamed = await admin.ok("PATCH", f"/course-categories/{b}", {"name": "Renamed", "version": 4})
    assert renamed["parentId"] == a and renamed["name"] == "Renamed"

    # cycles are refused: self, child as parent, grandchild as parent
    await admin.ok("PATCH", f"/course-categories/{c}", {"parentId": b, "version": 1})
    for target, parent in ((a, a), (a, b), (a, c)):
        version = (await admin.get(f"/course-categories/{target}")).json()["data"]["version"]
        r = await admin.call(
            "PATCH", f"/course-categories/{target}", {"parentId": parent, "version": version}
        )
        assert r.status_code == 400, (target, parent)


async def test_category_depth_is_capped_on_create_and_move(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    chain: list[str] = []
    for level in range(1, 6):  # five levels is the maximum
        chain.append((await new_category(admin, f"L{level}", chain[-1] if chain else None))["id"])
    r = await admin.call(
        "POST", "/course-categories", {"name": "Too deep", "code": "L6", "parentId": chain[-1]}
    )
    assert r.status_code == 422 and r.json()["error"]["code"] == "CATEGORY_TOO_DEEP"

    # moving a branch under the deepest node would overflow: a 2-level branch at the root
    top = (await new_category(admin, "T1"))["id"]
    child = (await new_category(admin, "T2", top))["id"]
    r = await admin.call(
        "PATCH", f"/course-categories/{top}", {"parentId": chain[-2], "version": 1}
    )  # 4 levels above + top + child = 6
    assert r.status_code == 422 and r.json()["error"]["code"] == "CATEGORY_TOO_DEEP"
    ok_move = await admin.ok(
        "PATCH", f"/course-categories/{top}", {"parentId": chain[-3], "version": 1}
    )  # 3 above + 2 = 5
    assert ok_move["parentId"] == chain[-3]
    assert (await admin.get(f"/course-categories/{child}")).status_code == 200


# ------------------------------------------------------------------ concurrency
async def both(a: Any, b: Any) -> list[int]:
    ra, rb = await asyncio.gather(a, b)
    return sorted([ra.status_code, rb.status_code])


async def test_concurrent_edits_with_the_same_version_cannot_both_succeed(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    course = await new_course(admin, "CON-1")
    cid = course["id"]
    module = await new_module(admin, cid, "M")
    section = await admin.ok(
        "POST", f"/courses/{cid}/modules/{module['id']}/sections", {"title": "S"}, status=201
    )
    cat = await new_category(admin, "CCAT")

    stale = 409
    assert await both(
        admin.call(
            "PATCH", f"/courses/{cid}/modules/{module['id']}", {"title": "x1", "version": 1}
        ),
        admin.call(
            "PATCH", f"/courses/{cid}/modules/{module['id']}", {"title": "x2", "version": 1}
        ),
    ) == [200, stale]
    assert await both(
        admin.call(
            "PATCH", f"/courses/{cid}/sections/{section['id']}", {"title": "y1", "version": 1}
        ),
        admin.call(
            "PATCH", f"/courses/{cid}/sections/{section['id']}", {"title": "y2", "version": 1}
        ),
    ) == [200, stale]
    assert await both(
        admin.call("PATCH", f"/courses/{cid}", {"title": "z1", "version": 1}),
        admin.call("PATCH", f"/courses/{cid}", {"title": "z2", "version": 1}),
    ) == [200, stale]
    assert await both(
        admin.call("PATCH", f"/course-categories/{cat['id']}", {"name": "n1", "version": 1}),
        admin.call("PATCH", f"/course-categories/{cat['id']}", {"name": "n2", "version": 1}),
    ) == [200, stale]
    # the losers were refused, not lost: versions advanced exactly once each
    assert (await admin.get(f"/courses/{cid}")).json()["data"]["version"] == 2


async def hold_course_lock(
    owner_sessions: async_sessionmaker[AsyncSession], t: TenantData, course_id: str, mode: str
) -> AsyncSession:
    """An open transaction holding FOR SHARE / FOR UPDATE on the course row (what a concurrent
    publish / delete holds until it commits)."""
    s = owner_sessions()
    await bind_tenant(s, t.id)
    await s.execute(
        text(f"SELECT id FROM courses WHERE id = :c FOR {mode}"),  # noqa: S608
        {"c": uuid.UUID(course_id)},
    )
    return s


async def blocked(task: "asyncio.Future[Any]") -> bool:
    done, _ = await asyncio.wait({task}, timeout=1.5)
    return not done


async def test_deletes_wait_for_in_flight_publishes_and_publishes_wait_for_deletes(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    course = (await new_course(admin, "LOCK-1"))["id"]
    module = (await new_module(admin, course, "M"))["id"]
    lesson = await new_lesson(admin, course, module, "L", lesson_type="link")
    lesson = await admin.ok(
        "PUT",
        f"/courses/{course}/lessons/{lesson['id']}/draft",
        {
            "title": "L",
            "lessonType": "link",
            "bodyMarkdown": "",
            "resources": [
                {"kind": "link", "url": "https://e.org/x", "title": "x", "isPrimary": True}
            ],
            "version": lesson["draft"]["version"],
        },
    )

    # a publish in flight (FOR SHARE on the course) makes module deletion and course deletion wait
    holder = await hold_course_lock(owner_sessions, t, course, "SHARE")
    delete_module = asyncio.ensure_future(
        admin.call("DELETE", f"/courses/{course}/modules/{module}", params={"confirm": "true"})
    )
    delete_course = asyncio.ensure_future(admin.call("DELETE", f"/courses/{course}"))
    try:
        assert await blocked(delete_module) and await blocked(delete_course)
    finally:
        await holder.rollback()
        await holder.close()
    assert (await delete_module).status_code == 204  # nothing published meanwhile: it proceeds
    assert (await delete_course).status_code == 204

    # a delete in flight (FOR UPDATE) makes a publish wait instead of racing it
    course2 = (await new_course(admin, "LOCK-2"))["id"]
    module2 = (await new_module(admin, course2, "M"))["id"]
    lesson2 = await new_lesson(admin, course2, module2, "T")
    lesson2 = await admin.ok(
        "PUT",
        f"/courses/{course2}/lessons/{lesson2['id']}/draft",
        {
            "title": "T",
            "lessonType": "text",
            "bodyMarkdown": "hello",
            "resources": [],
            "version": lesson2["draft"]["version"],
        },
    )
    holder = await hold_course_lock(owner_sessions, t, course2, "UPDATE")
    publish = asyncio.ensure_future(
        admin.call(
            "POST",
            f"/courses/{course2}/lessons/{lesson2['id']}/draft/publish",
            {"version": lesson2["draft"]["version"]},
        )
    )
    try:
        assert await blocked(publish)
    finally:
        await holder.rollback()
        await holder.close()
    assert (await publish).status_code == 200


async def test_category_depth_edge_cases_clearing_resending_and_renesting(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    chain: list[str] = []
    for level in range(1, 6):
        chain.append((await new_category(admin, f"E{level}", chain[-1] if chain else None))["id"])
    deepest = chain[-1]

    # at the maximum depth, editing is still fine: a rename, and re-sending the SAME parent
    renamed = await admin.ok(
        "PATCH", f"/course-categories/{deepest}", {"name": "Deepest", "version": 1}
    )
    assert renamed["parentId"] == chain[3]
    same = await admin.ok(
        "PATCH", f"/course-categories/{deepest}", {"parentId": chain[3], "version": 2}
    )
    assert same["parentId"] == chain[3]

    # clearing the parent of E2 lifts the whole branch (E2..E5) to levels 1-4 ...
    cleared = await admin.ok(
        "PATCH", f"/course-categories/{chain[1]}", {"parentId": None, "version": 1}
    )
    assert cleared["parentId"] is None
    extra = await new_category(admin, "E6", deepest)  # level 5 now: allowed
    r = await admin.call(
        "POST", "/course-categories", {"name": "Too deep", "code": "E7", "parentId": extra["id"]}
    )
    assert r.status_code == 422 and r.json()["error"]["code"] == "CATEGORY_TOO_DEEP"

    # ... and re-nesting that 5-level branch under any category is refused (5 + 1 > 5)
    version = (await admin.get(f"/course-categories/{chain[1]}")).json()["data"]["version"]
    r = await admin.call(
        "PATCH", f"/course-categories/{chain[1]}", {"parentId": chain[0], "version": version}
    )
    assert r.status_code == 422 and r.json()["error"]["code"] == "CATEGORY_TOO_DEEP"
    # the refused move changed nothing
    still = (await admin.get(f"/course-categories/{chain[1]}")).json()["data"]
    assert still["parentId"] is None and still["version"] == version

    # a leaf can always be moved to the root
    leaf = await admin.ok(
        "PATCH", f"/course-categories/{extra['id']}", {"parentId": None, "version": 1}
    )
    assert leaf["parentId"] is None
