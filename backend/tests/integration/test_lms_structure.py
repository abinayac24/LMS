"""Integration tests for course structure (Sprint 1B): hierarchy, ordering, scope, flags."""

import uuid
from collections.abc import Callable
from typing import Any

import pytest
from httpx import AsyncClient

from tests.integration.conftest import TenantData, access_token
from tests.integration.test_institution_people import Client, admin_of

pytestmark = pytest.mark.integration


async def new_course(admin: Client, code: str) -> dict[str, Any]:
    return await admin.ok("POST", "/courses", {"title": f"Course {code}", "code": code}, status=201)


async def new_module(admin: Client, course: str, title: str) -> dict[str, Any]:
    return await admin.ok("POST", f"/courses/{course}/modules", {"title": title}, status=201)


async def new_lesson(
    admin: Client,
    course: str,
    module: str,
    title: str,
    section: str | None = None,
    lesson_type: str = "text",
) -> dict[str, Any]:
    body: dict[str, Any] = {"moduleId": module, "title": title, "lessonType": lesson_type}
    if section:
        body["sectionId"] = section
    return await admin.ok("POST", f"/courses/{course}/lessons", body, status=201)


async def outline(admin: Client, course: str) -> dict[str, Any]:
    return (await admin.get(f"/courses/{course}/outline")).json()["data"]


def shape(out: dict[str, Any]) -> list[Any]:
    """[(module title, [loose lesson titles], [(section title, [lesson titles])])]"""
    return [
        (
            m["title"],
            [item["title"] for item in m["lessons"]],
            [(s["title"], [item["title"] for item in s["lessons"]]) for s in m["sections"]],
        )
        for m in out["modules"]
    ]


async def test_hierarchy_ordering_and_delete(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    course = (await new_course(admin, "STR101"))["id"]

    m1 = await new_module(admin, course, "M1")
    m2 = await new_module(admin, course, "M2")
    assert (m1["position"], m2["position"]) == (1, 2)
    s1 = await admin.ok(
        "POST", f"/courses/{course}/modules/{m1['id']}/sections", {"title": "S1"}, status=201
    )
    l1 = await new_lesson(admin, course, m1["id"], "L1")
    l2 = await new_lesson(admin, course, m1["id"], "L2", section=s1["id"])
    assert l1["state"] == "draft" and l1["draft"]["revisionNumber"] == 1

    # loose lessons are listed before sections
    assert shape(await outline(admin, course)) == [("M1", ["L1"], [("S1", ["L2"])]), ("M2", [], [])]

    # reorder: swap modules and move L2 out of its section into M2
    order = {
        "modules": [
            {"id": m2["id"], "lessonIds": [l2["id"]], "sections": []},
            {
                "id": m1["id"],
                "lessonIds": [l1["id"]],
                "sections": [{"id": s1["id"], "lessonIds": []}],
            },
        ]
    }
    out = await admin.ok("PUT", f"/courses/{course}/outline/order", order)
    assert shape(out) == [("M2", ["L2"], []), ("M1", ["L1"], [("S1", [])])]
    assert [m["position"] for m in out["modules"]] == [1, 2]

    # an outline that no longer matches the server state is refused, nothing changes
    bad = {"modules": [{"id": m2["id"], "lessonIds": [l2["id"]], "sections": []}]}
    r = await admin.call("PUT", f"/courses/{course}/outline/order", bad)
    assert r.status_code == 409 and r.json()["error"]["code"] == "OUTLINE_CHANGED"
    assert shape(await outline(admin, course)) == [("M2", ["L2"], []), ("M1", ["L1"], [("S1", [])])]

    # a section cannot be moved to another module
    swapped = {
        "modules": [
            {
                "id": m2["id"],
                "lessonIds": [l2["id"]],
                "sections": [{"id": s1["id"], "lessonIds": []}],
            },
            {"id": m1["id"], "lessonIds": [l1["id"]], "sections": []},
        ]
    }
    r = await admin.call("PUT", f"/courses/{course}/outline/order", swapped)
    assert r.status_code == 422

    # deleting a module that holds lessons needs confirmation; the rest is renumbered
    impact = (await admin.get(f"/courses/{course}/modules/{m2['id']}/dependents")).json()["data"]
    assert impact["lessonCount"] == 1 and impact["publishedLessonCount"] == 0
    r = await admin.call("DELETE", f"/courses/{course}/modules/{m2['id']}")
    assert r.status_code == 409 and r.json()["error"]["code"] == "IMPACT_CONFIRMATION_REQUIRED"
    r = await admin.call(
        "DELETE", f"/courses/{course}/modules/{m2['id']}", params={"confirm": "true"}
    )
    assert r.status_code == 204
    out = await outline(admin, course)
    assert shape(out) == [("M1", ["L1"], [("S1", [])])] and out["modules"][0]["position"] == 1

    # an empty section deletes without confirmation
    assert (await admin.call("DELETE", f"/courses/{course}/sections/{s1['id']}")).status_code == 204


async def test_parent_integrity_and_cross_course(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    a = (await new_course(admin, "INT-A"))["id"]
    b = (await new_course(admin, "INT-B"))["id"]
    ma = await new_module(admin, a, "A-M")
    mb = await new_module(admin, b, "B-M")
    sb = await admin.ok(
        "POST", f"/courses/{b}/modules/{mb['id']}/sections", {"title": "B-S"}, status=201
    )

    # a module / section of another course is invisible (404), whichever endpoint it is used on
    r = await admin.call(
        "POST", f"/courses/{a}/lessons", {"moduleId": mb["id"], "title": "x", "lessonType": "text"}
    )
    assert r.status_code == 404
    r = await admin.call("POST", f"/courses/{a}/modules/{mb['id']}/sections", {"title": "x"})
    assert r.status_code == 404
    r = await admin.call("PATCH", f"/courses/{a}/modules/{mb['id']}", {"title": "x", "version": 1})
    assert r.status_code == 404
    r = await admin.call("DELETE", f"/courses/{a}/sections/{sb['id']}")
    assert r.status_code == 404

    # a section must belong to the lesson's module
    sa_ = await admin.ok(
        "POST", f"/courses/{a}/modules/{ma['id']}/sections", {"title": "A-S"}, status=201
    )
    other = await new_module(admin, a, "A-M2")
    r = await admin.call(
        "POST",
        f"/courses/{a}/lessons",
        {"moduleId": other["id"], "sectionId": sa_["id"], "title": "x", "lessonType": "text"},
    )
    assert r.status_code == 422

    # the order endpoint cannot smuggle another course's rows in
    r = await admin.call("PUT", f"/courses/{a}/outline/order", {"modules": [{"id": mb["id"]}]})
    assert r.status_code == 409


async def test_versions_idempotency_and_archived_course(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    course = (await new_course(admin, "VER101"))["id"]

    # idempotent create: same key + body replays, nothing is created twice
    headers = {**t.headers, "Authorization": f"Bearer {admin.token}", "Idempotency-Key": "mod-1"}
    url = f"/api/v1/courses/{course}/modules"
    first = await api.post(url, json={"title": "Once"}, headers=headers)
    again = await api.post(url, json={"title": "Once"}, headers=headers)
    assert first.status_code == again.status_code == 201
    assert again.headers.get("Idempotent-Replayed") == "true"
    assert first.json()["data"]["id"] == again.json()["data"]["id"]
    assert len((await outline(admin, course))["modules"]) == 1

    # optimistic locking
    module = first.json()["data"]
    updated = await admin.ok(
        "PATCH", f"/courses/{course}/modules/{module['id']}", {"title": "Renamed", "version": 1}
    )
    assert updated["version"] == 2 and updated["title"] == "Renamed"
    r = await admin.call(
        "PATCH", f"/courses/{course}/modules/{module['id']}", {"title": "Stale", "version": 1}
    )
    assert r.status_code == 409 and r.json()["error"]["code"] == "STALE_VERSION"

    # unknown fields (e.g. a tenant id) are rejected
    r = await admin.call(
        "POST", f"/courses/{course}/modules", {"title": "x", "tenantId": str(uuid.uuid4())}
    )
    assert r.status_code == 400

    # archived courses are read-only
    await admin.ok("POST", f"/courses/{course}/archive")
    r = await admin.call("POST", f"/courses/{course}/modules", {"title": "Late"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "COURSE_ARCHIVED"
    assert (await admin.get(f"/courses/{course}/outline")).status_code == 200


async def test_scope_permissions_and_publication_flags(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    mine = (await new_course(admin, "SC-MINE"))["id"]
    other = (await new_course(admin, "SC-OTHER"))["id"]
    module = await new_module(admin, mine, "Shared module")
    await new_module(admin, other, "Other module")
    await admin.ok(
        "POST",
        f"/courses/{mine}/instructors",
        {"userId": str(t.people["faculty"].user_id), "isPrimary": True},
        status=201,
    )

    faculty = Client(api, t, await access_token(api, t, "faculty"))
    student = Client(api, t, await access_token(api, t, "student"))

    # students have no staff access to structure or drafts at all
    for path in (f"/courses/{mine}/outline", f"/courses/{mine}/lessons/{uuid.uuid4()}"):
        assert (await student.get(path)).status_code == 403

    # faculty: their own course yes, the other course is invisible
    assert (await faculty.get(f"/courses/{mine}/outline")).status_code == 200
    assert (await faculty.get(f"/courses/{other}/outline")).status_code == 404
    r = await faculty.call("POST", f"/courses/{other}/modules", {"title": "nope"})
    assert r.status_code == 404

    own = await faculty.ok("POST", f"/courses/{mine}/modules", {"title": "By faculty"}, status=201)
    lesson = await faculty.ok(
        "POST",
        f"/courses/{mine}/lessons",
        {"moduleId": own["id"], "title": "Draft lesson", "lessonType": "text"},
        status=201,
    )

    # ...but publication is a separate permission
    r = await faculty.call(
        "PATCH", f"/courses/{mine}/modules/{own['id']}", {"isPublished": True, "version": 1}
    )
    assert r.status_code == 403
    r = await faculty.call(
        "PATCH",
        f"/courses/{mine}/modules/{own['id']}",
        {"title": "Renamed by faculty", "version": 1},
    )
    assert r.status_code == 200
    r = await faculty.call(
        "POST",
        f"/courses/{mine}/lessons/{lesson['id']}/draft/publish",
        {"version": lesson["draft"]["version"]},
    )
    assert r.status_code == 403

    flipped = await admin.ok(
        "PATCH", f"/courses/{mine}/modules/{module['id']}", {"isPublished": True, "version": 1}
    )
    assert flipped["isPublished"] is True

    # a published flag needs published content on lessons
    r = await admin.call(
        "PATCH",
        f"/courses/{mine}/lessons/{lesson['id']}",
        {"isPublished": True, "version": lesson["version"]},
    )
    assert r.status_code == 409 and r.json()["error"]["code"] == "NOT_PUBLISHABLE"
