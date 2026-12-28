"""Assessment proctoring (phase 4): the server counts violations and terminates, the log is
append-only, the faculty report/timeline/CSV, tab take-over and tenant scoping."""

import csv
import io
import uuid
from collections.abc import Callable
from typing import Any

import pytest
from app.db.tenant_context import bind_tenant
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.integration.test_assessment_attempts import answer_all, setup
from tests.integration.test_institution_people import admin_of

pytestmark = pytest.mark.integration

STRICT = {
    "enabled": True,
    "fullscreen": False,
    "blockClipboard": True,
    "blockContextMenu": True,
    "detectTabSwitch": True,
    "maxViolations": 3,
}
TAB = "tab-aaaaaaaa"


def ev(*kinds: str) -> list[dict[str, Any]]:
    return [{"kind": k, "clientAt": "2030-01-01T10:00:00Z", "detail": {"k": k}} for k in kinds]


async def post(
    student: Any,
    attempt_id: str,
    events: list[dict[str, Any]],
    session: str = TAB,
    claim: bool = False,
) -> dict[str, Any]:
    return await student.ok(
        "POST",
        f"/learn/attempts/{attempt_id}/events",
        {"sessionId": session, "claim": claim, "events": events},
    )


async def test_server_counts_violations_and_terminates(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t, admin, student, a = await setup(api, make_tenant, owner_sessions, proctoring=STRICT)
    attempt = await student.ok("POST", f"/learn/assessments/{a['id']}/start")
    assert attempt["proctoring"]["maxViolations"] == 3 and attempt["violationCount"] == 0
    await student.ok(
        "PUT",
        f"/learn/attempts/{attempt['id']}/answers",
        {"items": answer_all(attempt, right=True)},
    )

    first = await post(student, attempt["id"], [], claim=True)  # heartbeat only
    assert (
        first["violationCount"] == 0
        and first["maxViolations"] == 3
        and first["terminated"] is False
    )

    # one real tab switch raises two browser events; the server counts it once
    s1 = await post(student, attempt["id"], ev("tab_hidden", "window_blur"))
    assert s1["violationCount"] == 1 and s1["newViolations"] == 1
    # returning to the tab is only logged
    assert (await post(student, attempt["id"], ev("tab_visible")))["violationCount"] == 1
    # fullscreen is not enforced for this assessment: logged, not counted
    assert (await post(student, attempt["id"], ev("fullscreen_exit")))["violationCount"] == 1
    # paste and copy in the same moment: one violation
    s2 = await post(student, attempt["id"], ev("paste", "copy"))
    assert s2["violationCount"] == 2
    # the attempt page still shows the saved answers and the count
    resumed = await student.ok("GET", f"/learn/attempts/{attempt['id']}")
    assert resumed["violationCount"] == 2 and resumed["status"] == "in_progress"

    last = await post(student, attempt["id"], ev("context_menu"))
    assert last["violationCount"] == 3 and last["terminated"] is True
    assert last["status"] == "terminated"

    # the attempt is over and graded with what was saved; nothing more can be saved
    ended = await student.call(
        "PUT",
        f"/learn/attempts/{attempt['id']}/answers",
        {"items": answer_all(attempt, right=False)},
    )
    assert ended.status_code == 409 and ended.json()["error"]["code"] == "ATTEMPT_ENDED"
    result = await student.ok("GET", f"/learn/attempts/{attempt['id']}/result")
    assert result["status"] == "terminated" and result["submitReason"] == "violations"
    assert result["violationCount"] == 3 and result["score"] == 6
    # events after the end change nothing
    assert (await post(student, attempt["id"], ev("paste")))["violationCount"] == 3
    # a terminated attempt used the single attempt
    no = await student.call("POST", f"/learn/assessments/{a['id']}/start")
    assert no.status_code == 409 and no.json()["error"]["code"] == "NO_ATTEMPTS_LEFT"

    # ---- faculty report
    report = await admin.ok("GET", f"/assessments/{a['id']}/proctoring")
    assert report["summary"] == {"attempts": 1, "flagged": 1, "terminated": 1, "totalViolations": 3}
    row = report["rows"][0]
    assert row["status"] == "terminated" and row["violationCount"] == 3 and row["studentName"]
    assert row["byKind"]["tab_hidden"] == 1 and row["byKind"]["fullscreen_exit"] == 1
    assert row["byKind"]["terminated"] == 1 and "attempt_started" not in row["byKind"]

    timeline = await admin.ok(
        "GET", f"/assessments/{a['id']}/attempts/{row['attemptId']}/proctoring"
    )
    kinds = [e["kind"] for e in timeline["events"]]
    assert kinds[0] == "attempt_started" and kinds[-1] == "attempt_ended"
    assert "terminated" in kinds
    counted = [e for e in timeline["events"] if e["counted"]]
    assert [e["violationNo"] for e in counted] == [1, 2, 3]
    assert all(e["label"] for e in timeline["events"])
    # the second browser event of one action is kept but not counted
    blur = next(e for e in timeline["events"] if e["kind"] == "window_blur")
    assert blur["counted"] is False

    # ---- CSV
    resp = await admin.call("GET", f"/assessments/{a['id']}/proctoring/export")
    assert resp.status_code == 200 and resp.headers["content-type"].startswith("text/csv")
    rows = list(csv.reader(io.StringIO(resp.text.lstrip("\ufeff"))))
    assert rows[0][:3] == ["student", "enrollmentNo", "attempt"]
    assert len(rows) - 1 == len(timeline["events"])
    one = await admin.call(
        "GET", f"/assessments/{a['id']}/proctoring/export?attemptId={row['attemptId']}"
    )
    assert one.status_code == 200
    assert (
        await admin.call(
            "GET", f"/assessments/{a['id']}/proctoring/export?attemptId={uuid.uuid4()}"
        )
    ).status_code == 404

    # staff cannot post learner events
    assert (
        await admin.call(
            "POST", f"/learn/attempts/{attempt['id']}/events", {"sessionId": TAB * 2, "events": []}
        )
    ).status_code in (403, 404)


async def test_events_are_ignored_when_proctoring_is_off(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t, admin, student, a = await setup(api, make_tenant, owner_sessions)
    attempt = await student.ok("POST", f"/learn/assessments/{a['id']}/start")
    state = await post(student, attempt["id"], ev("tab_hidden", "paste"), claim=True)
    assert state["enabled"] is False and state["violationCount"] == 0
    report = await admin.ok("GET", f"/assessments/{a['id']}/proctoring")
    assert report["rows"][0]["eventCount"] == 0 and report["proctoring"]["enabled"] is False
    # bad input is still refused: unknown kind, extra field, tiny session id
    for body in (
        {"sessionId": TAB, "events": [{"kind": "hack"}]},
        {"sessionId": TAB, "events": [], "tenantId": "x"},
        {"sessionId": "x", "events": []},
    ):
        assert (
            await student.call("POST", f"/learn/attempts/{attempt['id']}/events", body)
        ).status_code == 400


async def test_a_second_tab_takes_over_and_the_first_is_told(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t, admin, student, a = await setup(api, make_tenant, owner_sessions, proctoring=STRICT)
    attempt = await student.ok("POST", f"/learn/assessments/{a['id']}/start")
    assert (await post(student, attempt["id"], [], session="tab-one-111", claim=True))[
        "sessionConflict"
    ] is False
    # a second tab opens the same attempt
    assert (await post(student, attempt["id"], [], session="tab-two-222", claim=True))[
        "sessionConflict"
    ] is False
    # the first tab's next heartbeat is told to stop, and its events are not counted
    old = await post(student, attempt["id"], ev("paste"), session="tab-one-111")
    assert old["sessionConflict"] is True and old["violationCount"] == 0
    assert (await post(student, attempt["id"], [], session="tab-two-222"))[
        "sessionConflict"
    ] is False
    report = await admin.ok("GET", f"/assessments/{a['id']}/proctoring")
    assert report["rows"][0]["byKind"].get("session_takeover") == 1


async def test_log_is_append_only_and_tenant_scoped(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
    app_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t, admin, student, a = await setup(api, make_tenant, owner_sessions, proctoring=STRICT)
    attempt = await student.ok("POST", f"/learn/assessments/{a['id']}/start")
    await post(student, attempt["id"], ev("tab_hidden"), claim=True)

    # the runtime role can read and add rows but never change or remove them
    async with app_sessions() as s:
        await bind_tenant(s, t.id)
        n = (await s.execute(text("SELECT count(*) FROM proctor_events"))).scalar_one()
        assert n >= 2  # attempt_started + tab_hidden
        for sql in ("UPDATE proctor_events SET counted = false", "DELETE FROM proctor_events"):
            with pytest.raises(DBAPIError):
                await s.execute(text(sql))
            await s.rollback()
            await bind_tenant(s, t.id)
    # unbound, the table shows nothing
    async with app_sessions() as s:
        assert (await s.execute(text("SELECT count(*) FROM proctor_events"))).scalar_one() == 0

    # another institution's admin cannot see this assessment's proctoring
    t2 = await make_tenant()
    admin2 = await admin_of(api, t2)
    assert (await admin2.call("GET", f"/assessments/{a['id']}/proctoring")).status_code == 404
    assert (
        await admin2.call("GET", f"/assessments/{a['id']}/attempts/{attempt['id']}/proctoring")
    ).status_code == 404
