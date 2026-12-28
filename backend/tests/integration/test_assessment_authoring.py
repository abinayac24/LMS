"""Assessment authoring (phase 2): lifecycle, freezing, pinning, audience and isolation."""

from collections.abc import Callable
from typing import Any

import pytest
from httpx import AsyncClient

from tests.integration.conftest import TenantData, access_token
from tests.integration.test_institution_people import Client, admin_of, build_hierarchy

pytestmark = pytest.mark.integration

MCQ = {"qtype": "single_mcq", "stem": "2+2?", "options": ["3", "4"], "correct": [1], "marks": 2}


async def _bank_with_questions(
    admin: Client, n: int = 3
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    bank = await admin.ok("POST", "/question-banks", {"name": "Bank"}, status=201)
    qs = [
        await admin.ok(
            "POST",
            f"/question-banks/{bank['id']}/questions",
            {**MCQ, "stem": f"Q{i}", "difficulty": "easy"},
            status=201,
        )
        for i in range(n)
    ]
    return bank, qs


async def test_presets_and_create_applies_the_type_defaults(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    admin = await admin_of(api, await make_tenant())
    presets = await admin.ok("GET", "/assessments/presets")
    assert len(presets) == 10
    apt = await admin.ok(
        "POST", "/assessments", {"title": "Aptitude 1", "atype": "aptitude"}, status=201
    )
    assert apt["calculator"] == "scientific" and apt["durationMinutes"] == 60
    assert apt["status"] == "draft" and apt["issues"]
    # an explicit value beats the preset
    q = await admin.ok(
        "POST",
        "/assessments",
        {"title": "Q", "atype": "aptitude", "calculator": "off", "durationMinutes": None},
        status=201,
    )
    assert q["calculator"] == "off" and q["durationMinutes"] is None
    assert (
        await admin.call("POST", "/assessments", {"title": "x", "atype": "coding"})
    ).status_code == 400


async def test_full_lifecycle_pins_versions_and_freezes(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    h = await build_hierarchy(admin)
    bank, qs = await _bank_with_questions(admin, 4)
    a = await admin.ok(
        "POST", "/assessments", {"title": "Quiz", "atype": "graded_quiz"}, status=201
    )

    structure = {
        "sections": [
            {
                "title": "Part A",
                "items": [
                    {"kind": "fixed", "questionId": qs[0]["id"]},
                    {"kind": "fixed", "questionId": qs[1]["id"], "marks": 5},
                    {
                        "kind": "pool",
                        "bankId": bank["id"],
                        "pickCount": 2,
                        "marks": 1,
                        "difficulty": "easy",
                    },
                ],
            }
        ],
        "version": a["version"],
    }
    a = await admin.ok("PUT", f"/assessments/{a['id']}/structure", structure)
    assert a["questionCount"] == 4 and a["totalMarks"] == 2 + 5 + 2
    # still blocked: nobody can take it yet
    assert any("batch or section" in m for m in a["issues"])
    pub = await admin.call("POST", f"/assessments/{a['id']}/publish", {"version": a["version"]})
    assert pub.status_code == 400

    aud = await admin.ok(
        "PUT", f"/assessments/{a['id']}/audience", {"batchIds": [h["batch"]], "sectionIds": []}
    )
    assert aud["batchIds"] == [h["batch"]]
    a = await admin.ok("GET", f"/assessments/{a['id']}")
    assert a["issues"] == [] and a["audienceCount"] == 1

    # a duplicate question and an unknown field are rejected
    bad = {
        "sections": [{"title": "S", "items": [{"kind": "fixed", "questionId": qs[0]["id"]}] * 2}],
        "version": a["version"],
    }
    assert (await admin.call("PUT", f"/assessments/{a['id']}/structure", bad)).status_code == 400

    a = await admin.ok("POST", f"/assessments/{a['id']}/publish", {"version": a["version"]})
    assert a["status"] == "published"
    assert all(i["pinned"] for s in a["sections"] for i in s["items"])

    # editing the bank question creates v2 but the published paper keeps the pinned stem
    await admin.ok(
        "PUT", f"/questions/{qs[0]['id']}", {**MCQ, "stem": "CHANGED", "version": qs[0]["version"]}
    )
    again = await admin.ok("GET", f"/assessments/{a['id']}")
    stems = [i["stem"] for s in again["sections"] for i in s["items"] if i["kind"] == "fixed"]
    assert "Q0" in stems and "CHANGED" not in stems

    # frozen: structure and locked settings cannot change; the title and schedule can
    frozen = await admin.call(
        "PUT", f"/assessments/{a['id']}/structure", {"sections": [], "version": a["version"]}
    )
    assert frozen.status_code == 409 and frozen.json()["error"]["code"] == "ASSESSMENT_FROZEN"
    settings = {
        "title": "Quiz (renamed)",
        "durationMinutes": a["durationMinutes"],
        "maxAttempts": a["maxAttempts"],
        "passPercent": a["passPercent"],
        "negativeMarking": a["negativeMarking"],
        "calculator": a["calculator"],
        "shuffleQuestions": a["shuffleQuestions"],
        "shuffleOptions": a["shuffleOptions"],
        "reviewPolicy": a["reviewPolicy"],
        "proctoring": a["proctoring"],
        "version": a["version"],
    }
    a = await admin.ok("PATCH", f"/assessments/{a['id']}", settings)
    assert a["title"] == "Quiz (renamed)"
    locked = await admin.call(
        "PATCH",
        f"/assessments/{a['id']}",
        {**settings, "calculator": "basic", "version": a["version"]},
    )
    assert locked.status_code == 400

    # close then archive
    a = await admin.ok("POST", f"/assessments/{a['id']}/close", {"version": a["version"]})
    assert a["status"] == "closed"
    a = await admin.ok("POST", f"/assessments/{a['id']}/archive", {"version": a["version"]})
    assert a["status"] == "archived"
    listed = await admin.ok("GET", "/assessments")
    assert a["id"] not in [x["id"] for x in listed]
    assert a["id"] in [
        x["id"] for x in await admin.ok("GET", "/assessments", params={"status": "archived"})
    ]


async def test_pool_larger_than_bank_blocks_publish_and_stale_edits_conflict(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    admin = await admin_of(api, await make_tenant())
    h = await build_hierarchy(admin)
    bank, _ = await _bank_with_questions(admin, 2)
    a = await admin.ok("POST", "/assessments", {"title": "P", "atype": "timed_test"}, status=201)
    s = {
        "sections": [
            {
                "title": "S",
                "items": [{"kind": "pool", "bankId": bank["id"], "pickCount": 5, "marks": 1}],
            }
        ],
        "version": a["version"],
    }
    a = await admin.ok("PUT", f"/assessments/{a['id']}/structure", s)
    await admin.ok(
        "PUT", f"/assessments/{a['id']}/audience", {"batchIds": [h["batch"]], "sectionIds": []}
    )
    a = await admin.ok("GET", f"/assessments/{a['id']}")
    assert any("only 2 match" in m for m in a["issues"])
    assert (
        await admin.call("POST", f"/assessments/{a['id']}/publish", {"version": a["version"]})
    ).status_code == 400
    stale = await admin.call("PUT", f"/assessments/{a['id']}/structure", {**s, "version": 1})
    assert stale.status_code == 409 and stale.json()["error"]["code"] == "STALE_VERSION"


async def test_draft_can_be_deleted_and_students_and_other_tenants_are_blocked(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    a_t: TenantData = await make_tenant()
    b_t: TenantData = await make_tenant()
    admin_a, admin_b = await admin_of(api, a_t), await admin_of(api, b_t)
    a = await admin_a.ok(
        "POST", "/assessments", {"title": "Secret", "atype": "examination"}, status=201
    )

    student = Client(api, a_t, await access_token(api, a_t, "student"))
    assert (await student.call("GET", "/assessments")).status_code == 403
    assert (await student.call("GET", f"/assessments/{a['id']}")).status_code == 403
    assert (
        await student.call("POST", "/assessments", {"title": "x", "atype": "aptitude"})
    ).status_code == 403
    assert (await admin_b.call("GET", f"/assessments/{a['id']}")).status_code == 404
    assert (await admin_b.call("DELETE", f"/assessments/{a['id']}")).status_code == 404

    assert (await admin_a.call("DELETE", f"/assessments/{a['id']}")).status_code == 204
    assert (await admin_a.call("GET", f"/assessments/{a['id']}")).status_code == 404


async def test_section_and_question_timers_are_saved_validated_and_frozen(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    h = await build_hierarchy(admin)
    _bank, qs = await _bank_with_questions(admin, 3)
    a = await admin.ok(
        "POST",
        "/assessments",
        {"title": "Timed", "atype": "graded_quiz", "durationMinutes": 30},
        status=201,
    )

    def structure(version: int, sec_min: int | None, q_sec: int | None) -> dict[str, Any]:
        return {
            "sections": [
                {
                    "title": "Listening",
                    "timeLimitMinutes": sec_min,
                    "items": [
                        {"kind": "fixed", "questionId": qs[0]["id"], "timeLimitSeconds": q_sec},
                        {"kind": "fixed", "questionId": qs[1]["id"], "timeLimitSeconds": q_sec},
                    ],
                },
                {"title": "Reading", "items": [{"kind": "fixed", "questionId": qs[2]["id"]}]},
            ],
            "version": version,
        }

    await admin.ok(
        "PUT", f"/assessments/{a['id']}/audience", {"batchIds": [h["batch"]], "sectionIds": []}
    )
    a = await admin.ok("GET", f"/assessments/{a['id']}")

    # 30-minute section, 5-minute questions: saved and echoed back; the untimed section stays null
    a = await admin.ok("PUT", f"/assessments/{a['id']}/structure", structure(a["version"], 30, 300))
    first, second = a["sections"]
    assert first["timeLimitMinutes"] == 30 and second["timeLimitMinutes"] is None
    assert [i["timeLimitSeconds"] for i in first["items"]] == [300, 300]
    assert second["items"][0]["timeLimitSeconds"] is None
    assert a["issues"] == []

    # out-of-range values are refused by the schema
    for body in (structure(a["version"], 0, None), structure(a["version"], None, 5)):
        r = await admin.call("PUT", f"/assessments/{a['id']}/structure", body)
        assert r.status_code == 400

    # a section longer than the overall duration, or a question longer than its section, blocks publish
    a = await admin.ok("PUT", f"/assessments/{a['id']}/structure", structure(a["version"], 45, 300))
    assert any("add up to 45 min" in m for m in a["issues"])
    pub = await admin.call("POST", f"/assessments/{a['id']}/publish", {"version": a["version"]})
    assert pub.status_code == 400
    a = await admin.ok("PUT", f"/assessments/{a['id']}/structure", structure(a["version"], 1, 120))
    assert any("question time limit is longer" in m for m in a["issues"])

    # fixing it makes it publishable, and the limits are frozen afterwards
    a = await admin.ok("PUT", f"/assessments/{a['id']}/structure", structure(a["version"], 30, 300))
    a = await admin.ok("POST", f"/assessments/{a['id']}/publish", {"version": a["version"]})
    assert a["status"] == "published"
    assert a["sections"][0]["timeLimitMinutes"] == 30
    frozen = await admin.call(
        "PUT", f"/assessments/{a['id']}/structure", structure(a["version"], 10, 60)
    )
    assert frozen.status_code == 409
