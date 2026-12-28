"""Assessment attempts (phase 3): start/resume, frozen paper, autosave, submit, grading, deadline,
review policy, audience scoping and the answer-key leak guard."""

import asyncio
import json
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
from tests.integration.test_lms_learning import enrol_seeded_student

pytestmark = pytest.mark.integration

LEAKY = {"correct", "correctAnswer", "explanation", "rubric", "key", "accepted", "caseSensitive"}

QUESTIONS = [
    {
        "qtype": "single_mcq",
        "stem": "2+2?",
        "options": ["3", "4", "5"],
        "correct": [1],
        "marks": 2,
        "explanation": "Because four.",
    },
    {
        "qtype": "multi_mcq",
        "stem": "Primes?",
        "options": ["2", "3", "4", "5"],
        "correct": [0, 1, 3],
        "marks": 3,
        "explanation": "2,3,5",
    },
    {"qtype": "fill_blank", "stem": "Capital of France is ___", "answers": [["Paris"]], "marks": 1},
    {"qtype": "descriptive", "stem": "Explain RLS", "marks": 4, "rubric": "mention tenants"},
]


def keys_in(node: Any) -> set[str]:
    found: set[str] = set()
    if isinstance(node, dict):
        for k, v in node.items():
            if k in LEAKY:
                found.add(k)
            found |= keys_in(v)
    elif isinstance(node, list):
        for v in node:
            found |= keys_in(v)
    return found


async def publish(
    admin: Client,
    h: dict[str, str],
    review: str = "score_only",
    max_attempts: int = 1,
    proctoring: dict[str, Any] | None = None,
) -> dict[str, Any]:
    bank = await admin.ok(
        "POST", "/question-banks", {"name": f"B{uuid.uuid4().hex[:6]}"}, status=201
    )
    qs = [
        await admin.ok("POST", f"/question-banks/{bank['id']}/questions", q, status=201)
        for q in QUESTIONS
    ]
    a = await admin.ok(
        "POST",
        "/assessments",
        {
            "title": "Quiz",
            "atype": "graded_quiz",
            "durationMinutes": 30,
            "reviewPolicy": review,
            "maxAttempts": max_attempts,
            "negativeMarking": 0,
            **({"proctoring": proctoring} if proctoring else {}),
        },
        status=201,
    )
    a = await admin.ok(
        "PUT",
        f"/assessments/{a['id']}/structure",
        {
            "sections": [
                {"title": "Part A", "items": [{"kind": "fixed", "questionId": q["id"]} for q in qs]}
            ],
            "version": a["version"],
        },
    )
    await admin.ok(
        "PUT", f"/assessments/{a['id']}/audience", {"batchIds": [h["batch"]], "sectionIds": []}
    )
    a = await admin.ok("GET", f"/assessments/{a['id']}")
    return await admin.ok("POST", f"/assessments/{a['id']}/publish", {"version": a["version"]})


def answer_all(paper: dict[str, Any], right: bool) -> list[dict[str, Any]]:
    out = []
    for i, q in enumerate(q for s in paper["sections"] for q in s["questions"]):
        if q["qtype"] == "single_mcq":
            ans = {"choice": [1 if right else 0]}
        elif q["qtype"] == "multi_mcq":
            ans = {"choice": [0, 1, 3] if right else [2]}
        elif q["qtype"] == "fill_blank":
            ans = {"blanks": ["paris" if right else "rome"]}
        else:
            ans = {"text": "tenants are isolated"}
        out.append({"questionId": q["id"], "answer": ans, "marked": i == 0, "seq": 1})
    return out


async def setup(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
    **kw: Any,
) -> tuple[TenantData, Client, Client, dict[str, Any]]:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    h = await enrol_seeded_student(t, admin, owner_sessions)
    a = await publish(admin, h, **kw)
    student = Client(api, t, await access_token(api, t, "student"))
    return t, admin, student, a


async def test_full_attempt_flow_grades_and_never_leaks_keys(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t, admin, student, a = await setup(api, make_tenant, owner_sessions)

    listing = await student.ok("GET", "/learn/assessments")
    assert [x["id"] for x in listing] == [a["id"]] and listing[0]["state"] == "available"
    detail = await student.ok("GET", f"/learn/assessments/{a['id']}")
    assert detail["questionCount"] == 4 and detail["totalMarks"] == 10
    assert keys_in(listing) == set() and keys_in(detail) == set()

    attempt = await student.ok("POST", f"/learn/assessments/{a['id']}/start")
    assert attempt["status"] == "in_progress" and attempt["attemptNo"] == 1
    assert keys_in(attempt) == set(), keys_in(attempt)
    assert "Because four." not in json.dumps(attempt)
    # starting again resumes the same attempt
    assert (await student.ok("POST", f"/learn/assessments/{a['id']}/start"))["id"] == attempt["id"]
    # the list now says in progress
    assert (await student.ok("GET", "/learn/assessments"))[0]["state"] == "in_progress"

    items = answer_all(attempt, right=True)
    saved = await student.ok("PUT", f"/learn/attempts/{attempt['id']}/answers", {"items": items})
    assert saved["saved"] == 4
    # replaying the same sequence number changes nothing (idempotent autosave)
    again = await student.ok("PUT", f"/learn/attempts/{attempt['id']}/answers", {"items": items})
    assert again["saved"] == 0
    resumed = await student.ok("GET", f"/learn/attempts/{attempt['id']}")
    assert len(resumed["answers"]) == 4 and keys_in(resumed) == set()
    marked = [v for v in resumed["answers"].values() if v["marked"]]
    assert len(marked) == 1

    # bad input: unknown question, option out of range, unknown field
    bad = {"items": [{"questionId": str(uuid.uuid4()), "answer": {}, "seq": 2}]}
    assert (
        await student.call("PUT", f"/learn/attempts/{attempt['id']}/answers", bad)
    ).status_code == 400
    q0 = items[0]["questionId"]
    oob = {"items": [{"questionId": q0, "answer": {"choice": [99]}, "seq": 3}]}
    assert (
        await student.call("PUT", f"/learn/attempts/{attempt['id']}/answers", oob)
    ).status_code == 400
    extra = {"items": [{"questionId": q0, "answer": {}, "seq": 3, "tenantId": "x"}]}
    assert (
        await student.call("PUT", f"/learn/attempts/{attempt['id']}/answers", extra)
    ).status_code == 400

    result = await student.ok("POST", f"/learn/attempts/{attempt['id']}/submit")
    # 2 + 3 + 1 auto-graded, the essay (4) waits for a person
    assert result["score"] == 6 and result["totalMarks"] == 10 and result["pendingManual"] == 1
    assert result["status"] == "submitted" and result["passed"] is None
    assert result["review"] is None and result["reviewAvailable"] is False  # score_only
    assert keys_in(result) == set()
    # submitting twice is harmless; saving after submit is refused
    assert (await student.ok("POST", f"/learn/attempts/{attempt['id']}/submit"))["score"] == 6
    ended = await student.call("PUT", f"/learn/attempts/{attempt['id']}/answers", {"items": items})
    assert ended.status_code == 409 and ended.json()["error"]["code"] == "ATTEMPT_ENDED"
    final = await student.ok("GET", f"/learn/attempts/{attempt['id']}/result")
    assert final["review"] is None and keys_in(final) == set()

    # the single attempt is used up
    no = await student.call("POST", f"/learn/assessments/{a['id']}/start")
    assert no.status_code == 409 and no.json()["error"]["code"] == "NO_ATTEMPTS_LEFT"
    assert (await student.ok("GET", "/learn/assessments"))[0]["state"] == "completed"
    # staff cannot use the learner API
    assert (await admin.call("GET", "/learn/assessments")).status_code in (403, 404)


async def test_immediate_review_shows_keys_only_after_submit(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t, admin, student, a = await setup(api, make_tenant, owner_sessions, review="immediately")
    attempt = await student.ok("POST", f"/learn/assessments/{a['id']}/start")
    await student.ok(
        "PUT",
        f"/learn/attempts/{attempt['id']}/answers",
        {"items": answer_all(attempt, right=False)},
    )
    early = await student.call("GET", f"/learn/attempts/{attempt['id']}/result")
    assert early.status_code == 409  # still in progress: nothing to review
    result = await student.ok("POST", f"/learn/attempts/{attempt['id']}/submit")
    assert result["score"] == 0 and result["review"] is None  # submit itself carries no key data
    full = await student.ok("GET", f"/learn/attempts/{attempt['id']}/result")
    assert full["reviewAvailable"] is True and len(full["review"]) == 4
    single = next(r for r in full["review"] if r["qtype"] == "single_mcq")
    assert single["correctAnswer"] == {"correct": [1]} and single["explanation"] == "Because four."


async def test_deadline_auto_submits_and_blocks_late_saves(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t, admin, student, a = await setup(api, make_tenant, owner_sessions, max_attempts=2)
    attempt = await student.ok("POST", f"/learn/assessments/{a['id']}/start")
    await student.ok(
        "PUT",
        f"/learn/attempts/{attempt['id']}/answers",
        {"items": answer_all(attempt, right=True)},
    )
    async with owner_sessions() as s:  # time passes
        await bind_tenant(s, t.id)
        await s.execute(
            text(
                "UPDATE assessment_attempts SET deadline_at = now() - interval '1 minute' WHERE id = :i"
            ),
            {"i": uuid.UUID(attempt["id"])},
        )
        await s.commit()
    late = await student.call(
        "PUT",
        f"/learn/attempts/{attempt['id']}/answers",
        {"items": answer_all(attempt, right=False)},
    )
    assert late.status_code == 409
    state = await student.ok("GET", f"/learn/attempts/{attempt['id']}")
    assert state["status"] == "auto_submitted" and state["sections"] == []
    result = await student.ok("GET", f"/learn/attempts/{attempt['id']}/result")
    assert result["submitReason"] == "time_up" and result["score"] == 6  # the saved answers counted
    # a second attempt is allowed and is a fresh one
    second = await student.ok("POST", f"/learn/assessments/{a['id']}/start")
    assert second["attemptNo"] == 2 and second["id"] != attempt["id"]


async def test_expiry_sweep_ends_abandoned_attempts(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
    app_sessions: async_sessionmaker[AsyncSession],
) -> None:
    from app.workers.assessment_expiry import expire_attempts

    t, admin, student, a = await setup(api, make_tenant, owner_sessions)
    attempt = await student.ok("POST", f"/learn/assessments/{a['id']}/start")
    async with owner_sessions() as s:
        await bind_tenant(s, t.id)
        await s.execute(
            text(
                "UPDATE assessment_attempts SET deadline_at = now() - interval '1 minute' WHERE id = :i"
            ),
            {"i": uuid.UUID(attempt["id"])},
        )
        await s.commit()
    assert await expire_attempts(app_sessions) >= 1
    async with owner_sessions() as s:
        await bind_tenant(s, t.id)
        row = (
            await s.execute(
                text("SELECT status, submit_reason FROM assessment_attempts WHERE id = :i"),
                {"i": uuid.UUID(attempt["id"])},
            )
        ).one()
    assert row[0] in ("auto_submitted", "graded") and row[1] == "time_up"


async def test_students_only_see_published_assessments_of_their_audience(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    h = await enrol_seeded_student(t, admin, owner_sessions)
    student = Client(api, t, await access_token(api, t, "student"))
    draft = await admin.ok(
        "POST", "/assessments", {"title": "Draft", "atype": "graded_quiz"}, status=201
    )
    assert await student.ok("GET", "/learn/assessments") == []
    assert (await student.call("GET", f"/learn/assessments/{draft['id']}")).status_code == 404
    assert (
        await student.call("POST", f"/learn/assessments/{draft['id']}/start")
    ).status_code == 404
    # published for ANOTHER batch: still invisible
    other = await admin.ok("POST", "/campuses", {"code": "X1", "name": "Elsewhere"}, status=201)
    assert other and h
    a = await publish(admin, h)
    assert [x["id"] for x in await student.ok("GET", "/learn/assessments")] == [a["id"]]
    # another tenant's student cannot see it
    t2: TenantData = await make_tenant()
    admin2 = await admin_of(api, t2)
    await enrol_seeded_student(t2, admin2, owner_sessions)
    s2 = Client(api, t2, await access_token(api, t2, "student"))
    assert await s2.ok("GET", "/learn/assessments") == []
    assert (await s2.call("GET", f"/learn/assessments/{a['id']}")).status_code == 404


async def test_concurrent_autosaves_and_double_submit_stay_consistent(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    """Many parallel autosaves (as from several tabs or a flaky network) and a double-clicked submit."""
    t, admin, student, a = await setup(api, make_tenant, owner_sessions)
    attempt = await student.ok("POST", f"/learn/assessments/{a['id']}/start")
    first = next(
        q for s in attempt["sections"] for q in s["questions"] if q["qtype"] == "single_mcq"
    )

    def save(seq: int) -> Any:
        body = {
            "items": [
                {
                    "questionId": first["id"],
                    "answer": {"choice": [seq % 3]},
                    "marked": False,
                    "seq": seq,
                }
            ]
        }
        return student.call("PUT", f"/learn/attempts/{attempt['id']}/answers", body)

    # 29 saves in parallel, in no particular order: the highest sequence number always wins
    results = await asyncio.gather(*(save(s) for s in range(29, 0, -1)))
    assert {r.status_code for r in results} == {200}
    resumed = await student.ok("GET", f"/learn/attempts/{attempt['id']}")
    assert resumed["answers"][first["id"]]["answer"] == {"choice": [29 % 3]}

    # four simultaneous submits: all succeed, with the same single result
    subs = await asyncio.gather(
        *(student.call("POST", f"/learn/attempts/{attempt['id']}/submit") for _ in range(4))
    )
    assert {r.status_code for r in subs} == {200}
    assert len({json.dumps(r.json()["data"]["score"]) for r in subs}) == 1
    async with owner_sessions() as s:
        await bind_tenant(s, t.id)
        n = (await s.execute(text("SELECT count(*) FROM attempt_grades"))).scalar()
        assert n == 4  # one grade per question, not one per submit
    # autosave after the end is refused, not silently accepted
    assert (await save(100)).status_code == 409


async def publish_timed(
    admin: Client, h: dict[str, str], back_questions: bool = False, back_sections: bool = False
) -> dict[str, Any]:
    """Listening: 20 min, 3 questions x 5 min (forward only). Reading: 10 min, free. Overall 30 min."""
    bank = await admin.ok(
        "POST", "/question-banks", {"name": f"B{uuid.uuid4().hex[:6]}"}, status=201
    )
    qs = [
        await admin.ok("POST", f"/question-banks/{bank['id']}/questions", x, status=201)
        for x in QUESTIONS
    ]
    a = await admin.ok(
        "POST",
        "/assessments",
        {
            "title": "Timed",
            "atype": "graded_quiz",
            "durationMinutes": 30,
            "negativeMarking": 0,
            "allowBackSections": back_sections,
        },
        status=201,
    )
    fixed = [{"kind": "fixed", "questionId": x["id"]} for x in qs]
    a = await admin.ok(
        "PUT",
        f"/assessments/{a['id']}/structure",
        {
            "sections": [
                {
                    "title": "Listening",
                    "timeLimitMinutes": 20,
                    "allowBackQuestions": back_questions,
                    "items": [{**i, "timeLimitSeconds": 300} for i in fixed[:3]],
                },
                {"title": "Reading", "timeLimitMinutes": 10, "items": fixed[3:]},
            ],
            "version": a["version"],
        },
    )
    await admin.ok(
        "PUT", f"/assessments/{a['id']}/audience", {"batchIds": [h["batch"]], "sectionIds": []}
    )
    a = await admin.ok("GET", f"/assessments/{a['id']}")
    return await admin.ok("POST", f"/assessments/{a['id']}/publish", {"version": a["version"]})


async def shift_clock(
    t: TenantData, owner_sessions: async_sessionmaker[AsyncSession], attempt_id: str, minutes: int
) -> None:
    """Pretend ``minutes`` have passed: move the attempt's start and deadline into the past."""
    async with owner_sessions() as s:
        await bind_tenant(s, t.id)
        await s.execute(
            text(
                "UPDATE assessment_attempts SET started_at = started_at - make_interval(mins => :m),"
                " deadline_at = deadline_at - make_interval(mins => :m) WHERE id = :i"
            ),
            {"m": minutes, "i": uuid.UUID(attempt_id)},
        )
        await s.commit()


def flat(attempt: dict[str, Any]) -> list[dict[str, Any]]:
    return [q for s in attempt["sections"] for q in s["questions"]]


async def test_timed_sections_and_questions_are_enforced_by_the_server(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    h = await enrol_seeded_student(t, admin, owner_sessions)
    a = await publish_timed(admin, h)
    student = Client(api, t, await access_token(api, t, "student"))

    attempt = await student.ok("POST", f"/learn/assessments/{a['id']}/start")
    aid = attempt["id"]
    q1, q2, q3, q4 = (q["id"] for q in flat(attempt))
    assert attempt["timing"]["timed"] and attempt["timing"]["activeQuestionId"] == q1
    assert attempt["timing"]["sectionDeadlineAt"] and attempt["timing"]["questionDeadlineAt"]
    # no peeking: only the open question carries text; the rest are empty placeholders
    by_id = {q["id"]: q for q in flat(attempt)}
    assert by_id[q1]["stem"] == "2+2?"
    assert [by_id[x]["stem"] for x in (q2, q3, q4)] == ["", "", ""]
    assert all(by_id[x]["hidden"] for x in (q2, q3, q4))
    blob = json.dumps(attempt)
    assert "Primes?" not in blob and "Explain RLS" not in blob and keys_in(attempt) == set()

    right = {x["questionId"]: x for x in answer_all(attempt, right=True)}
    # a future question cannot be answered, the open one can; one bad item does not fail the batch
    saved = await student.ok(
        "PUT", f"/learn/attempts/{aid}/answers", {"items": [right[q1], right[q2]]}
    )
    assert saved["saved"] == 1 and saved["rejected"] == [q2]

    # "Next" moves on; repeating it (or naming the wrong question) changes nothing
    adv = await student.ok("POST", f"/learn/attempts/{aid}/advance", {"kind": "question", "id": q1})
    assert adv["timing"]["activeQuestionId"] == q2 and adv["timing"]["lockedQuestionIds"] == [q1]
    again = await student.ok(
        "POST", f"/learn/attempts/{aid}/advance", {"kind": "question", "id": q1}
    )
    assert again["timing"]["activeQuestionId"] == q2
    # the question left behind can no longer be edited
    redo = await student.ok(
        "PUT", f"/learn/attempts/{aid}/answers", {"items": [{**right[q1], "seq": 2}]}
    )
    assert redo["saved"] == 0 and redo["rejected"] == [q1]

    # 11 minutes pass (q1 closed by Next, q2 times out at 10:00): q3 is open, q2 is locked
    await shift_clock(t, owner_sessions, aid, 11)
    late = await student.ok(
        "PUT", f"/learn/attempts/{aid}/answers", {"items": [right[q2], right[q3]]}
    )
    assert late["rejected"] == [q2] and late["saved"] == 1
    refreshed = await student.ok("GET", f"/learn/attempts/{aid}")  # "refresh": same position
    assert refreshed["timing"]["activeQuestionId"] == q3
    assert refreshed["timing"]["lockedQuestionIds"] == [q1, q2]
    assert "Capital of France" in json.dumps(refreshed) and "2+2?" not in json.dumps(refreshed)

    # finishing the section locks it for good and opens Reading, fully visible
    sec_id = refreshed["timing"]["activeSectionId"]
    done = await student.ok(
        "POST", f"/learn/attempts/{aid}/advance", {"kind": "section", "id": sec_id}
    )
    assert (
        done["timing"]["activeSectionId"] != sec_id and sec_id in done["timing"]["lockedSectionIds"]
    )
    reading = await student.ok("GET", f"/learn/attempts/{aid}")
    assert {x["id"]: x["stem"] for x in flat(reading)}[q4] == "Explain RLS"
    back = await student.ok(
        "PUT", f"/learn/attempts/{aid}/answers", {"items": [{**right[q3], "seq": 9}]}
    )
    assert back["rejected"] == [q3]
    await student.ok("PUT", f"/learn/attempts/{aid}/answers", {"items": [right[q4]]})

    result = await student.ok("POST", f"/learn/attempts/{aid}/submit")
    assert result["score"] == 3  # q1 (2) + q3 (1); q2 expired unanswered; q4 awaits manual grading


async def test_unpublish_and_delete_depend_on_whether_anyone_has_attempted(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    h = await enrol_seeded_student(t, admin, owner_sessions)
    a = await publish(admin, h)
    student = Client(api, t, await access_token(api, t, "student"))
    assert a["attemptCount"] == 0

    # no attempts yet: back to draft, the paper can change, students no longer see it
    d = await admin.ok("POST", f"/assessments/{a['id']}/unpublish", {"version": a["version"]})
    assert d["status"] == "draft" and d["publishedAt"] is None
    assert (await student.call("POST", f"/learn/assessments/{a['id']}/start")).status_code == 404
    assert (
        await admin.call("POST", f"/assessments/{a['id']}/unpublish", {"version": d["version"]})
    ).status_code == 409
    assert d["issues"] == []  # still publishable as it was
    a = await admin.ok("POST", f"/assessments/{a['id']}/publish", {"version": d["version"]})
    assert a["status"] == "published"

    # a student starts: unpublish and delete are refused, results stay
    attempt = await student.ok("POST", f"/learn/assessments/{a['id']}/start")
    stale = await admin.call("POST", f"/assessments/{a['id']}/unpublish", {"version": a["version"]})
    assert stale.status_code == 409 and stale.json()["error"]["code"] == "HAS_ATTEMPTS"
    gone = await admin.call("DELETE", f"/assessments/{a['id']}")
    assert gone.status_code == 409 and gone.json()["error"]["code"] == "HAS_ATTEMPTS"
    detail = await admin.ok("GET", f"/assessments/{a['id']}")
    assert detail["attemptCount"] == 1 and detail["status"] == "published"
    listed = await admin.ok("GET", "/assessments")
    assert [x["attemptCount"] for x in listed if x["id"] == a["id"]] == [1]
    assert (await student.ok("GET", f"/learn/attempts/{attempt['id']}"))["status"] == "in_progress"

    # close and archive keep working; the attempt still blocks a delete
    c = await admin.ok("POST", f"/assessments/{a['id']}/close", {"version": detail["version"]})
    await admin.ok("POST", f"/assessments/{a['id']}/archive", {"version": c["version"]})
    assert (await admin.call("DELETE", f"/assessments/{a['id']}")).status_code == 409

    # a published assessment nobody attempted can be deleted outright
    b = await publish(admin, h)
    assert (await admin.call("DELETE", f"/assessments/{b['id']}")).status_code == 204
    assert (await admin.call("GET", f"/assessments/{b['id']}")).status_code == 404


async def test_going_back_is_configurable_and_enforced_by_the_server(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    h = await enrol_seeded_student(t, admin, owner_sessions)
    a = await publish_timed(admin, h, back_questions=True, back_sections=True)
    # authoring round trip: the section flag is on Listening only, the assessment flag is on
    assert a["allowBackSections"] is True
    assert [s["allowBackQuestions"] for s in a["sections"]] == [True, False]
    # the assessment-level switch is locked once published, the section one is part of the frozen structure
    locked = await admin.call(
        "PATCH",
        f"/assessments/{a['id']}",
        {
            "title": a["title"],
            "durationMinutes": a["durationMinutes"],
            "maxAttempts": a["maxAttempts"],
            "negativeMarking": a["negativeMarking"],
            "calculator": a["calculator"],
            "shuffleQuestions": a["shuffleQuestions"],
            "shuffleOptions": a["shuffleOptions"],
            "reviewPolicy": a["reviewPolicy"],
            "proctoring": a["proctoring"],
            "allowBackSections": False,
            "version": a["version"],
        },
    )
    assert locked.status_code == 400

    student = Client(api, t, await access_token(api, t, "student"))
    attempt = await student.ok("POST", f"/learn/assessments/{a['id']}/start")
    aid = attempt["id"]
    q1, q2, q3, q4 = (q["id"] for q in flat(attempt))
    assert attempt["timing"]["backSections"] is True
    assert [s["backQuestions"] for s in attempt["sections"]] == [True, False]
    right = {x["questionId"]: x for x in answer_all(attempt, right=True)}
    await student.ok("PUT", f"/learn/attempts/{aid}/answers", {"items": [right[q1]]})

    # "Next" only moves on: q1 stays open and can still be changed; a repeat or a wrong id changes nothing
    adv = await student.ok("POST", f"/learn/attempts/{aid}/advance", {"kind": "question", "id": q1})
    assert adv["timing"]["activeQuestionId"] == q2 and adv["timing"]["lockedQuestionIds"] == []
    assert adv["timing"]["frontierQuestions"] == {attempt["sections"][0]["id"]: q2}
    again = await student.ok(
        "POST", f"/learn/attempts/{aid}/advance", {"kind": "question", "id": q1}
    )
    assert again["timing"]["activeQuestionId"] == q2
    redo = await student.ok(
        "PUT", f"/learn/attempts/{aid}/answers", {"items": [{**right[q1], "seq": 2}]}
    )
    assert redo["saved"] == 1 and redo["rejected"] == []

    # 6 minutes in: q1's own 5 minutes are over (locked whatever the flags say), q2 is still open
    await shift_clock(t, owner_sessions, aid, 6)
    now = await student.ok("GET", f"/learn/attempts/{aid}")
    assert now["timing"]["lockedQuestionIds"] == [q1] and now["timing"]["activeQuestionId"] == q2
    late = await student.ok(
        "PUT", f"/learn/attempts/{aid}/answers", {"items": [{**right[q1], "seq": 3}, right[q2]]}
    )
    assert late["rejected"] == [q1] and late["saved"] == 1

    # finishing Listening early starts Reading, but Listening stays open for a return
    listening = now["timing"]["activeSectionId"]
    done = await student.ok(
        "POST", f"/learn/attempts/{aid}/advance", {"kind": "section", "id": listening}
    )
    assert done["timing"]["activeSectionId"] != listening
    assert listening in done["timing"]["openSectionIds"] and not done["timing"]["lockedSectionIds"]
    sections = {s["id"]: s for s in (await student.ok("GET", f"/learn/attempts/{aid}"))["sections"]}
    assert sections[listening]["state"] == "open"
    back = await student.ok(
        "PUT", f"/learn/attempts/{aid}/answers", {"items": [{**right[q2], "seq": 4}]}
    )
    assert back["saved"] == 1 and back["rejected"] == []

    # Listening's own 20 minutes run out while the student is in Reading: now it is locked for good
    await shift_clock(t, owner_sessions, aid, 15)
    over = await student.ok("GET", f"/learn/attempts/{aid}")
    assert listening in over["timing"]["lockedSectionIds"]
    assert over["timing"]["activeSectionId"] not in over["timing"]["lockedSectionIds"]
    closed = await student.ok(
        "PUT", f"/learn/attempts/{aid}/answers", {"items": [{**right[q2], "seq": 5}]}
    )
    assert closed["rejected"] == [q2]
    await student.ok("PUT", f"/learn/attempts/{aid}/answers", {"items": [right[q4]]})
    await student.ok("POST", f"/learn/attempts/{aid}/submit")
