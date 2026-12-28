"""Browser-only proctoring (Phase 4).

Learner: ``POST /learn/attempts/{id}/events`` takes the browser's reports and heartbeat. The SERVER
decides what counts as a violation (from the assessment's own proctoring settings), keeps the count and
terminates + grades the attempt when the limit is reached. The browser only displays the state.

Staff: a per-assessment report (one row per attempt), a per-attempt timeline and a CSV export. All of
it is read-only; ``proctor_events`` is insert-only for the runtime database role.

No webcam, no face detection, no screen capture. This is a deterrent and an audit trail.
"""

import csv
import io
import json
import uuid
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, Response
from pydantic import Field
from sqlalchemy import func, select

from app.authz.context import AuthContext
from app.authz.dependencies import require_permission
from app.authz.permissions import P
from app.core.errors import NotFoundError
from app.core.responses import Envelope, ok
from app.core.schemas import CamelModel, StrictRequest
from app.modules.assessments import proctor_rules as rules
from app.modules.assessments.authoring import _camel_proctor, _get
from app.modules.assessments.finalize import finalize_attempt, now
from app.modules.assessments.learner import (
    _assessment_of,
    _expired,
    _my_attempt,
    _student,
)
from app.modules.assessments.models import AssessmentAttempt, ProctorEvent
from app.modules.assessments.proctor_log import log_event
from app.modules.crud.export import csv_cell
from app.modules.crud.ratelimit import attempt_rate_limit, write_rate_limit
from app.modules.crud.toolkit import audit
from app.modules.identity.models import User
from app.modules.people.models import StudentProfile

router = APIRouter(tags=["assessments-proctoring"])
_ATTEMPT = P.ASSESSMENT_ATTEMPT
_READ = P.ASSESSMENT_READ
MAX_EXPORT_EVENTS = 20000


# ----------------------------------------------------------------------------- learner
class EventIn(StrictRequest):
    kind: rules.ClientKind
    client_at: datetime | None = None
    detail: dict[str, Any] = Field(default_factory=dict)


class EventsIn(StrictRequest):
    #: Random id of this browser tab (made by the page, kept in sessionStorage).
    session_id: str = Field(min_length=8, max_length=64)
    #: True on the first call after the page opens: this tab takes the attempt over.
    claim: bool = False
    events: list[EventIn] = Field(default_factory=list, max_length=rules.MAX_BATCH)


class ProctorStateOut(CamelModel):
    status: str
    enabled: bool
    violation_count: int
    max_violations: int
    new_violations: int = 0
    terminated: bool = False
    session_conflict: bool = False
    server_now: str
    deadline_at: str


def _state(
    attempt: AssessmentAttempt,
    settings: dict[str, Any],
    *,
    new: int = 0,
    conflict: bool = False,
) -> ProctorStateOut:
    return ProctorStateOut(
        status=attempt.status,
        enabled=rules.is_enabled(settings),
        violation_count=attempt.violation_count,
        max_violations=rules.max_violations(settings),
        new_violations=new,
        terminated=attempt.status == "terminated",
        session_conflict=conflict,
        server_now=now().isoformat(),
        deadline_at=attempt.deadline_at.isoformat(),
    )


async def _last_counted(ctx: AuthContext, attempt_id: uuid.UUID) -> dict[str, datetime]:
    rows = (
        await ctx.db.execute(
            select(ProctorEvent.kind, func.max(ProctorEvent.created_at))
            .where(ProctorEvent.attempt_id == attempt_id, ProctorEvent.counted.is_(True))
            .group_by(ProctorEvent.kind)
        )
    ).all()
    out: dict[str, datetime] = {}
    for kind, at in rows:
        fam = rules.family(kind)
        if fam and (fam not in out or at > out[fam]):
            out[fam] = at
    return out


@router.post(
    "/learn/attempts/{attempt_id}/events",
    response_model=Envelope[ProctorStateOut],
    dependencies=[Depends(attempt_rate_limit)],
    summary="Report browser events and heartbeat; the server counts violations",
)
async def post_events(
    attempt_id: uuid.UUID,
    body: EventsIn,
    ctx: AuthContext = Depends(require_permission(_ATTEMPT)),
) -> dict[str, Any]:
    sid = await _student(ctx)
    attempt = await _my_attempt(ctx, sid, attempt_id, lock="update")
    assessment = await _assessment_of(ctx, attempt)
    settings: dict[str, Any] = dict(assessment.proctoring or {})
    moment = now()
    if attempt.status == "in_progress" and _expired(attempt, moment):
        await finalize_attempt(ctx.db, attempt, reason="time_up", at=attempt.deadline_at)
        await ctx.db.commit()
        await ctx.db.refresh(attempt)
    if attempt.status != "in_progress" or not rules.is_enabled(settings):
        return ok(_state(attempt, settings))

    # One tab owns the attempt. A page that has just opened takes over (and that is logged); an
    # older tab learns about it on its next heartbeat and must stop.
    if attempt.active_session is None:
        attempt.active_session = body.session_id
    elif attempt.active_session != body.session_id:
        if not body.claim:
            return ok(_state(attempt, settings, conflict=True))
        seen = attempt.last_seen_at
        log_event(
            ctx.db,
            attempt,
            "session_takeover",
            detail={"idleSeconds": int((moment - seen).total_seconds()) if seen else None},
        )
        attempt.active_session = body.session_id
    if (
        attempt.last_seen_at is not None
        and (moment - attempt.last_seen_at).total_seconds() > rules.GAP_SECONDS
    ):
        log_event(
            ctx.db,
            attempt,
            "connection_gap",
            detail={"seconds": int((moment - attempt.last_seen_at).total_seconds())},
        )
    attempt.last_seen_at = moment

    new = 0
    if body.events:
        stored = (
            await ctx.db.execute(
                select(func.count())
                .select_from(ProctorEvent)
                .where(ProctorEvent.attempt_id == attempt.id)
            )
        ).scalar_one()
        last = await _last_counted(ctx, attempt.id)
        for ev in body.events:
            counted = rules.should_count(ev.kind, settings, last, moment)
            if not counted and stored >= rules.MAX_EVENTS_PER_ATTEMPT:
                continue  # flood guard: only violations are still kept
            if counted:
                attempt.violation_count += 1
                new += 1
                fam = rules.family(ev.kind)
                if fam:
                    last[fam] = moment
            stored += 1
            log_event(
                ctx.db,
                attempt,
                ev.kind,
                counted=counted,
                violation_no=attempt.violation_count if counted else None,
                client_at=ev.client_at,
                detail=rules.sanitize_detail(ev.detail),
            )
            if counted and rules.limit_reached(attempt.violation_count, settings):
                log_event(
                    ctx.db,
                    attempt,
                    "terminated",
                    detail={
                        "violations": attempt.violation_count,
                        "limit": rules.max_violations(settings),
                    },
                )
                await finalize_attempt(ctx.db, attempt, reason="violations")
                await audit(
                    ctx,
                    "assessment.attempt_terminated",
                    "assessment_attempt",
                    attempt.id,
                    {"violations": attempt.violation_count, "assessment_id": str(assessment.id)},
                )
                break
    await ctx.db.commit()
    await ctx.db.refresh(attempt)
    return ok(_state(attempt, settings, new=new))


# ----------------------------------------------------------------------------- staff report
class ProctorSummary(CamelModel):
    attempts: int
    flagged: int
    terminated: int
    total_violations: int


class ProctorRow(CamelModel):
    attempt_id: uuid.UUID
    student_id: uuid.UUID
    student_name: str
    enrollment_no: str
    attempt_no: int
    status: str
    submit_reason: str | None = None
    started_at: str
    submitted_at: str | None = None
    score: float | None = None
    total_marks: float
    violation_count: int
    event_count: int
    by_kind: dict[str, int]


class ProctorReportOut(CamelModel):
    assessment_id: uuid.UUID
    title: str
    proctoring: dict[str, Any]
    summary: ProctorSummary
    rows: list[ProctorRow]


class TimelineEvent(CamelModel):
    id: uuid.UUID
    kind: str
    label: str
    counted: bool
    violation_no: int | None = None
    at: str
    client_at: str | None = None
    seconds_from_start: int
    detail: dict[str, Any]


class TimelineOut(CamelModel):
    assessment_id: uuid.UUID
    title: str
    proctoring: dict[str, Any]
    attempt: ProctorRow
    events: list[TimelineEvent]


def _row(
    a: AssessmentAttempt, name: str, enrollment_no: str, by_kind: dict[str, int]
) -> ProctorRow:
    return ProctorRow(
        attempt_id=a.id,
        student_id=a.student_id,
        student_name=name,
        enrollment_no=enrollment_no,
        attempt_no=a.attempt_no,
        status=a.status,
        submit_reason=a.submit_reason,
        started_at=a.started_at.isoformat(),
        submitted_at=a.submitted_at.isoformat() if a.submitted_at else None,
        score=float(a.score) if a.score is not None else None,
        total_marks=float(a.total_marks),
        violation_count=a.violation_count,
        event_count=sum(by_kind.values()),
        by_kind=by_kind,
    )


async def _attempt_rows(
    ctx: AuthContext, assessment_id: uuid.UUID, attempt_id: uuid.UUID | None = None
) -> list[ProctorRow]:
    stmt = (
        select(AssessmentAttempt, User.full_name, StudentProfile.enrollment_no)
        .join(StudentProfile, StudentProfile.id == AssessmentAttempt.student_id)
        .join(User, User.id == StudentProfile.user_id)
        .where(AssessmentAttempt.assessment_id == assessment_id)
        .order_by(
            AssessmentAttempt.violation_count.desc(),
            AssessmentAttempt.started_at.desc(),
        )
        .limit(2000)
    )
    if attempt_id is not None:
        stmt = stmt.where(AssessmentAttempt.id == attempt_id)
    found = (await ctx.db.execute(stmt)).all()
    ids = [a.id for a, _, _ in found]
    kinds: dict[uuid.UUID, dict[str, int]] = {}
    if ids:
        for aid, kind, n in (
            await ctx.db.execute(
                select(ProctorEvent.attempt_id, ProctorEvent.kind, func.count())
                .where(
                    ProctorEvent.attempt_id.in_(ids),
                    ProctorEvent.kind.not_in(("attempt_started", "attempt_ended")),
                )
                .group_by(ProctorEvent.attempt_id, ProctorEvent.kind)
            )
        ).all():
            kinds.setdefault(aid, {})[kind] = n
    return [_row(a, name, no, kinds.get(a.id, {})) for a, name, no in found]


@router.get(
    "/assessments/{assessment_id}/proctoring",
    response_model=Envelope[ProctorReportOut],
    summary="Proctoring report: one row per attempt",
)
async def report(
    assessment_id: uuid.UUID, ctx: AuthContext = Depends(require_permission(_READ))
) -> dict[str, Any]:
    a = await _get(ctx, assessment_id)
    rows = await _attempt_rows(ctx, assessment_id)
    return ok(
        ProctorReportOut(
            assessment_id=a.id,
            title=a.title,
            proctoring=_camel_proctor(a.proctoring or {}),
            summary=ProctorSummary(
                attempts=len(rows),
                flagged=sum(1 for r in rows if r.violation_count > 0),
                terminated=sum(1 for r in rows if r.status == "terminated"),
                total_violations=sum(r.violation_count for r in rows),
            ),
            rows=rows,
        )
    )


@router.get(
    "/assessments/{assessment_id}/attempts/{attempt_id}/proctoring",
    response_model=Envelope[TimelineOut],
    summary="One attempt's full proctoring timeline",
)
async def timeline(
    assessment_id: uuid.UUID,
    attempt_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(_READ)),
) -> dict[str, Any]:
    a = await _get(ctx, assessment_id)
    rows = await _attempt_rows(ctx, assessment_id, attempt_id)
    if not rows:
        raise NotFoundError("Attempt not found")
    started = datetime.fromisoformat(rows[0].started_at)
    events = (
        await ctx.db.execute(
            select(ProctorEvent)
            .where(ProctorEvent.attempt_id == attempt_id)
            .order_by(
                ProctorEvent.created_at,
                (ProctorEvent.kind == "attempt_started").desc(),
                (ProctorEvent.kind == "attempt_ended").asc(),
                ProctorEvent.id,
            )
            .limit(rules.MAX_EVENTS_PER_ATTEMPT + 50)
        )
    ).scalars()
    return ok(
        TimelineOut(
            assessment_id=a.id,
            title=a.title,
            proctoring=_camel_proctor(a.proctoring or {}),
            attempt=rows[0],
            events=[
                TimelineEvent(
                    id=e.id,
                    kind=e.kind,
                    label=rules.label(e.kind),
                    counted=e.counted,
                    violation_no=e.violation_no,
                    at=e.created_at.isoformat(),
                    client_at=e.client_at.isoformat() if e.client_at else None,
                    seconds_from_start=max(0, int((e.created_at - started).total_seconds())),
                    detail=e.detail,
                )
                for e in events
            ],
        )
    )


@router.get(
    "/assessments/{assessment_id}/proctoring/export",
    summary="CSV of the proctoring timeline (all attempts, or one with ?attemptId=)",
)
async def export(
    assessment_id: uuid.UUID,
    attemptId: uuid.UUID | None = None,  # noqa: N803  (query name is camelCase by API convention)
    ctx: AuthContext = Depends(require_permission(_READ)),
    _: None = Depends(write_rate_limit),
) -> Response:
    await ctx.authz.require(P.EXPORT_DATA)
    a = await _get(ctx, assessment_id)
    rows = {r.attempt_id: r for r in await _attempt_rows(ctx, assessment_id, attemptId)}
    if attemptId is not None and not rows:
        raise NotFoundError("Attempt not found")
    events = list(
        (
            await ctx.db.execute(
                select(ProctorEvent)
                .where(ProctorEvent.attempt_id.in_(list(rows)))
                .order_by(ProctorEvent.attempt_id, ProctorEvent.created_at, ProctorEvent.id)
                .limit(MAX_EXPORT_EVENTS + 1)
            )
        ).scalars()
    )
    truncated = len(events) > MAX_EXPORT_EVENTS
    events = events[:MAX_EXPORT_EVENTS]
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\r\n")
    writer.writerow(
        [
            "student",
            "enrollmentNo",
            "attempt",
            "attemptStatus",
            "time",
            "secondsFromStart",
            "event",
            "description",
            "counted",
            "violationNo",
            "detail",
        ]
    )
    for e in events:
        r = rows[e.attempt_id]
        started = datetime.fromisoformat(r.started_at)
        writer.writerow(
            [
                csv_cell(v)
                for v in (
                    r.student_name,
                    r.enrollment_no,
                    r.attempt_no,
                    r.status,
                    e.created_at,
                    max(0, int((e.created_at - started).total_seconds())),
                    e.kind,
                    rules.label(e.kind),
                    e.counted,
                    e.violation_no,
                    json.dumps(e.detail, separators=(",", ":")) if e.detail else "",
                )
            ]
        )
    await audit(
        ctx,
        "assessment.proctoring.exported",
        "assessment",
        a.id,
        {"events": len(events), "truncated": truncated, "attempt_id": str(attemptId or "")},
    )
    await ctx.db.commit()
    headers = {"Content-Disposition": 'attachment; filename="proctoring-report.csv"'}
    if truncated:
        headers["X-Export-Truncated"] = "true"
    return Response("﻿" + buffer.getvalue(), media_type="text/csv; charset=utf-8", headers=headers)
