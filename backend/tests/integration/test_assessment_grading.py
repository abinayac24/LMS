"""Assessments phase 5: manual grading, regrade history, gradebook, calendar feeds, My Progress."""

import csv
import io
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from app.db.tenant_context import bind_tenant
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.integration.test_assessment_attempts import answer_all, setup

pytestmark = pytest.mark.integration


async def submitted(student: Any, a: dict[str, Any]) -> dict[str, Any]:
    attempt = await student.ok("POST", f"/learn/assessments/{a['id']}/start")
    await student.ok(
        "PUT",
        f"/learn/attempts/{attempt['id']}/answers",
        {"items": answer_all(attempt, right=True)},
    )
    result = await student.ok("POST", f"/learn/attempts/{attempt['id']}/submit")
    return {"attempt": attempt, "result": result}


async def test_manual_grading_regrade_history_gradebook_and_feeds(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t, admin, student, a = await setup(api, make_tenant, owner_sessions)
    done = await submitted(student, a)
    attempt_id = done["attempt"]["id"]
    # objective part scored (2 + 3 + 1), the essay waits for a human
    assert done["result"]["pendingManual"] == 1 and done["result"]["score"] == 6
    assert done["result"]["status"] == "submitted" and done["result"]["passed"] is None

    queue = await admin.ok("GET", f"/assessments/{a['id']}/grading/queue")
    assert [r["attemptId"] for r in queue] == [attempt_id]
    sheet = await admin.ok("GET", f"/assessments/{a['id']}/attempts/{attempt_id}/grading")
    manual = [q for q in sheet["questions"] if q["manual"]]
    assert len(manual) == 1 and manual[0]["status"] == "pending_manual"
    assert manual[0]["yourAnswer"]["text"] == "tenants are isolated"
    vid = manual[0]["questionId"]
    path = f"/assessments/{a['id']}/attempts/{attempt_id}/grades/{vid}"

    # refused: more than the maximum, and an objective question
    assert (await admin.call("PUT", path, {"marks": 5})).status_code == 400
    auto = next(q for q in sheet["questions"] if not q["manual"])
    r = await admin.call(
        "PUT",
        f"/assessments/{a['id']}/attempts/{attempt_id}/grades/{auto['questionId']}",
        {"marks": 1},
    )
    assert r.status_code == 409 and r.json()["error"]["code"] == "NOT_MANUAL"
    # a student cannot reach the staff routes
    assert (await student.call("GET", f"/assessments/{a['id']}/grading/queue")).status_code == 403

    row = await admin.ok("PUT", path, {"marks": 3, "feedback": "Good, add detail."})
    assert row["status"] == "graded" and row["score"] == 9 and row["pendingManual"] == 0
    assert (await admin.ok("GET", f"/assessments/{a['id']}/grading/queue")) == []

    # regrade: the earlier mark is kept in the history
    row = await admin.ok("PUT", path, {"marks": 4})
    assert row["score"] == 10 and row["status"] == "graded"
    sheet = await admin.ok("GET", f"/assessments/{a['id']}/attempts/{attempt_id}/grading")
    q = next(x for x in sheet["questions"] if x["manual"])
    assert [h["newMarks"] for h in q["history"]] == [3, 4]
    assert q["history"][1]["oldMarks"] == 3 and q["marks"] == 4

    # the student sees the final result
    res = await student.ok("GET", f"/learn/attempts/{attempt_id}/result")
    assert res["score"] == 10 and res["status"] == "graded" and res["pendingManual"] == 0

    gb = await admin.ok("GET", f"/assessments/{a['id']}/gradebook")
    assert gb["summary"]["attempts"] == 1 and gb["summary"]["pendingGrading"] == 0
    assert gb["summary"]["averagePercent"] == 100 and gb["rows"][0]["percent"] == 100
    export = await admin.call("GET", f"/assessments/{a['id']}/gradebook/export")
    assert export.status_code == 200
    rows = list(csv.reader(io.StringIO(export.text)))
    assert rows[0][0] == "Student" and rows[1][4] == "10.00" or rows[1][4] == "10.0"

    # My Progress feed
    prog = await student.ok("GET", "/learn/assessment-progress")
    assert prog["summary"]["attempted"] == 1 and prog["summary"]["awaitingGrading"] == 0
    assert prog["items"][0]["bestPercent"] == 100 and prog["items"][0]["attempts"] == 1

    # calendar feeds: a result event for the student, window validation, staff feed
    now = datetime.now(UTC)
    params = {
        "from": (now - timedelta(days=1)).isoformat(),
        "to": (now + timedelta(days=1)).isoformat(),
    }
    feed = await student.ok("GET", "/learn/assessment-calendar", params=params)
    assert [e["kind"] for e in feed] == ["assessment_result"] and feed[0]["marks"] == 10
    assert (await admin.ok("GET", "/assessment-calendar", params=params)) == []
    assert (await student.call("GET", "/assessment-calendar", params=params)).status_code == 403

    # the graded event reached the outbox (notification source)
    async with owner_sessions() as s:
        await bind_tenant(s, t.id)
        kinds = {
            r[0]
            for r in (
                await s.execute(
                    text(
                        "SELECT event_type FROM outbox_events WHERE event_type LIKE 'assessment.%'"
                    )
                )
            ).all()
        }
    assert {"assessment.published", "assessment.attempt_graded"} <= kinds


async def test_grade_history_is_append_only(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
    app_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t, admin, student, a = await setup(api, make_tenant, owner_sessions)
    done = await submitted(student, a)
    attempt_id = done["attempt"]["id"]
    sheet = await admin.ok("GET", f"/assessments/{a['id']}/attempts/{attempt_id}/grading")
    vid = next(q["questionId"] for q in sheet["questions"] if q["manual"])
    await admin.ok(
        "PUT", f"/assessments/{a['id']}/attempts/{attempt_id}/grades/{vid}", {"marks": 2}
    )
    async with app_sessions() as s:
        await bind_tenant(s, t.id)
        assert (await s.execute(text("SELECT count(*) FROM attempt_grade_history"))).scalar() == 1
        for stmt in (
            "UPDATE attempt_grade_history SET new_marks = 9",
            "DELETE FROM attempt_grade_history",
        ):
            with pytest.raises(DBAPIError):
                await s.execute(text(stmt))
            await s.rollback()
            await bind_tenant(s, t.id)


async def test_analytics_export_and_bank_reuse(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t, admin, student, a = await setup(api, make_tenant, owner_sessions)
    # before any attempt finishes there is nothing to analyse, and nothing breaks
    empty = await admin.ok("GET", f"/assessments/{a['id']}/analytics")
    assert empty["attempts"] == 0 and empty["scores"]["mean"] is None
    assert len(empty["distribution"]) == 10 and empty["passRate"] is None

    done = await submitted(student, a)
    attempt_id = done["attempt"]["id"]
    # an attempt still waiting for the essay is left out (its total is not final yet)
    assert (await admin.ok("GET", f"/assessments/{a['id']}/analytics"))["attempts"] == 0
    sheet = await admin.ok("GET", f"/assessments/{a['id']}/attempts/{attempt_id}/grading")
    vid = next(q["questionId"] for q in sheet["questions"] if q["manual"])
    await admin.ok(
        "PUT", f"/assessments/{a['id']}/attempts/{attempt_id}/grades/{vid}", {"marks": 4}
    )

    data = await admin.ok("GET", f"/assessments/{a['id']}/analytics")
    assert data["attempts"] == 1 and data["scores"]["mean"] == 100
    assert data["enoughForDiscrimination"] is False
    assert data["distribution"][9]["count"] == 1
    qs = {q["qtype"]: q for q in data["questions"]}
    assert set(qs) == {"single_mcq", "multi_mcq", "fill_blank", "descriptive"}
    single = qs["single_mcq"]
    assert single["difficulty"] == 1.0 and single["correctPercent"] == 100.0
    assert (
        single["discrimination"] is None and single["flags"] == []
    )  # one student is not enough to judge
    picked = {o["text"]: o["picked"] for o in single["options"]}
    assert picked == {"3": 0, "4": 1, "5": 0}
    assert next(o for o in single["options"] if o["text"] == "4")["correct"] is True
    assert qs["descriptive"]["options"] == [] and qs["descriptive"]["correctPercent"] is None

    # staff only
    assert (await student.call("GET", f"/assessments/{a['id']}/analytics")).status_code == 403
    exp = await admin.call("GET", f"/assessments/{a['id']}/analytics/export")
    assert exp.status_code == 200 and "text/csv" in exp.headers["content-type"]
    rows = list(csv.reader(io.StringIO(exp.text)))
    assert rows[0][0] == "Section" and len(rows) == 5
    assert (
        await student.call("GET", f"/assessments/{a['id']}/analytics/export")
    ).status_code == 403

    # bank reuse: each of the 4 questions is used once and was answered once
    banks = await admin.ok("GET", "/question-banks")
    reuse = await admin.ok("GET", f"/question-banks/{banks[0]['id']}/reuse")
    assert reuse["total"] == 4 and reuse["neverUsed"] == 0
    assert all(r["assessments"] == 1 and r["attempts"] == 1 for r in reuse["rows"])
    # a question nobody put on a paper shows up as never used
    await admin.ok(
        "POST",
        f"/question-banks/{banks[0]['id']}/questions",
        {
            "qtype": "true_false",
            "stem": "RLS is on?",
            "options": ["True", "False"],
            "correct": [0],
            "marks": 1,
        },
        status=201,
    )
    reuse = await admin.ok("GET", f"/question-banks/{banks[0]['id']}/reuse")
    assert reuse["total"] == 5 and reuse["neverUsed"] == 1 and reuse["rows"][0]["neverUsed"] is True
    assert (await student.call("GET", f"/question-banks/{banks[0]['id']}/reuse")).status_code == 403
