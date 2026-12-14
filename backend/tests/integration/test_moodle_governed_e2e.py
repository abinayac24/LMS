"""Synthetic end-to-end: governed external package -> catalogue -> Dataset Setup -> tenant import -> staff view ->
publish -> student view, with a second institution that must never see any of it.

SYNTHETIC package (not a real Moodle backup): this proves the platform pipeline after conversion, not Moodle
compatibility. Duplicate starts and retries must not create a second course or second package copy.
"""

import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from httpx import AsyncClient

from tests.integration.conftest import TenantData, access_token, running_app
from tests.integration.governance_helpers import grant
from tests.integration.test_dataset_governance_api import EXTERNAL, Sessions, add_external
from tests.integration.test_dataset_setup import count, make_default_dir, run_job, save
from tests.integration.test_institution_people import Client, admin_of
from tests.integration.test_lms_import_course import q
from tests.integration.test_lms_learning import enrol_seeded_student

pytestmark = pytest.mark.integration


async def publish_everything(admin: Client, course: str) -> int:
    """Staff review step: publish every imported draft lesson and module (publishing stays a human action)."""
    outline = await admin.ok("GET", f"/courses/{course}/outline")
    lessons = 0
    for module in outline["modules"]:
        groups = [module.get("lessons", [])] + [
            s.get("lessons", []) for s in module.get("sections", [])
        ]
        for group in groups:
            for lesson in group:
                if lesson["hasDraft"]:
                    full = await admin.ok("GET", f"/courses/{course}/lessons/{lesson['id']}")
                    await admin.ok(
                        "POST",
                        f"/courses/{course}/lessons/{lesson['id']}/draft/publish",
                        {"version": full["draft"]["version"]},
                    )
                    lessons += 1
        for section in module.get("sections", []):
            if not section["isPublished"]:
                await admin.ok(
                    "PATCH",
                    f"/courses/{course}/sections/{section['id']}",
                    {"isPublished": True, "version": section["version"]},
                )
        await admin.ok(
            "PATCH",
            f"/courses/{course}/modules/{module['id']}",
            {"isPublished": True, "version": module["version"]},
        )
    return lessons


async def test_governed_synthetic_package_reaches_staff_and_enrolled_students_of_one_institution_only(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: Sessions,
    app_sessions: Sessions,
    tmp_path: Path,
) -> None:
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)
    key = f"e2e-{uuid.uuid4().hex[:8]}"
    sha = add_external(root, key)
    # before the authenticated approval and scan nothing can be started
    async with running_app(default_dataset_dir=str(root)) as (_, http):
        admin_a = Client(http, a, await access_token(http, a, "admin"))  # type: ignore[arg-type]
        await save(admin_a, "default", "manual")
        assert (
            await admin_a.call("POST", "/dataset-setup/start", {"keys": [key]})
        ).status_code == 422
        assert await count(owner_sessions, a, "courses") == 0

        await grant(
            owner_sessions, root, key, sha
        )  # registered source + server scan + authenticated approval
        started = await admin_a.call("POST", "/dataset-setup/start", {"keys": [key]})
        assert started.status_code == 202, started.text
        item = started.json()["data"]["items"][0]
        assert await run_job(app_sessions, root, a, item) == "completed"
        # a duplicate start and a retry never create a second course or package copy
        again = await admin_a.call("POST", "/dataset-setup/start", {"keys": [key]})
        assert again.status_code in (202, 409, 422)
        retry = await admin_a.call("POST", "/dataset-setup/retry", {"keys": [key]})
        assert retry.status_code in (202, 409, 422)
        assert await count(owner_sessions, a, "courses") == 1
        assert await count(owner_sessions, a, "dataset_setup_items") == 1

        # staff: the imported course exists as a draft with its structure
        courses = await admin_a.ok("GET", "/courses")
        assert [c["status"] for c in courses] == ["draft"]
        course = courses[0]["id"]
        outline = await admin_a.ok("GET", f"/courses/{course}/outline")
        assert len(outline["modules"]) == 1

        # students see nothing while it is a draft
        student_a = Client(http, a, await access_token(http, a, "student"))  # type: ignore[arg-type]
        student_b = Client(http, b, await access_token(http, b, "student"))  # type: ignore[arg-type]
        assert (await student_a.get("/learn/courses")).json()["data"] == []

        # staff review, publish, assign to a batch with an enrolled student
        h = await enrol_seeded_student(a, admin_a, owner_sessions)
        published_lessons = await publish_everything(admin_a, course)
        assert published_lessons == 2
        assert (await admin_a.ok("POST", f"/courses/{course}/publish"))["status"] == "published"
        await admin_a.ok("PUT", f"/courses/{course}/assignments", {"batchIds": [h["batch"]]})
        mine = (await student_a.get("/learn/courses")).json()["data"]
        assert len(mine) == 1 and mine[0]["id"] == course
        detail = (await student_a.get(f"/learn/courses/{course}")).json()["data"]
        assert detail["id"] == course
        lessons = [le for m in detail["modules"] for le in m.get("lessons", [])] + [
            le
            for m in detail["modules"]
            for s in m.get("sections", [])
            for le in s.get("lessons", [])
        ]
        assert len(lessons) == 2
        # unsupported Moodle activities never become learner-facing placeholders: only the converted lessons exist
        assert not any("unsupported" in (le.get("title") or "").lower() for le in lessons)

        # the other institution: nothing, whichever way it asks
        admin_b = await admin_of(http, b)  # type: ignore[arg-type]
        assert await admin_b.ok("GET", "/courses") == []
        assert (await admin_b.call("GET", f"/courses/{course}/outline")).status_code == 404
        assert (await student_b.get("/learn/courses")).json()["data"] == []
        assert (await student_b.call("GET", f"/learn/courses/{course}")).status_code == 404
    assert (
        await count(owner_sessions, b, "courses") == 0
        and await count(owner_sessions, b, "content_imports") == 0
    )
    assert [tuple(r) for r in await q(owner_sessions, a, "SELECT status FROM courses")] == [
        ("published",)
    ]
    assert EXTERNAL  # the shared constant stays imported for the other tests' key
