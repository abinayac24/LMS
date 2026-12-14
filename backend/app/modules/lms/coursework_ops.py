"""Assignment lifecycle operations after publication, and the change history.

``close`` / ``extend`` / ``archive`` need ``course.content.manage`` on the course (instructors).
``reopen`` and ``restore`` additionally need ``course.publish`` (a second check inside the handler,
like publishing a course), so a closed or archived assignment cannot be brought back by everyone
who may edit it. Every operation is audited (``lms.assignment.*``), written to the assignment's
own history (``assignment_events``) and, for extensions, queued as an outbox event that the
notification worker turns into e-mails. Submissions and evaluations are never touched.
"""

import uuid
from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends
from pydantic import Field, field_validator
from sqlalchemy import select

from app.authz.context import AuthContext
from app.authz.dependencies import require_permission
from app.authz.permissions import P
from app.core.errors import BusinessRuleError, ConflictError
from app.core.responses import Envelope, ok
from app.core.schemas import CamelModel, StrictRequest
from app.modules.crud.ratelimit import write_rate_limit
from app.modules.crud.toolkit import audit
from app.modules.lms.common import require_publish, user_names
from app.modules.lms.coursework import (
    AssignmentOut,
    _aware,
    _now,
    effective_status,
    full_out,
    log_event,
    staff_assignment,
)
from app.modules.lms.models import AssignmentEvent

router = APIRouter(tags=["lms-coursework-lifecycle"])


class ExtendIn(StrictRequest):
    due_at: datetime
    reason: Annotated[str, Field(max_length=500)] | None = None

    _tz = field_validator("due_at")(_aware)


class ReopenIn(StrictRequest):
    due_at: datetime | None = None
    reason: Annotated[str, Field(min_length=3, max_length=500)]

    _tz = field_validator("due_at")(_aware)


class EventOut(CamelModel):
    id: uuid.UUID
    event: str
    from_status: str | None = None
    to_status: str | None = None
    details: dict[str, Any] = Field(default_factory=dict)
    actor_name: str | None = None
    created_at: datetime


async def _transition(
    ctx: AuthContext,
    a: Any,
    *,
    to: str,
    event: str,
    audit_action: str,
    details: dict[str, Any] | None = None,
    reason: str | None = None,
) -> AssignmentOut:
    before = effective_status(a, _now())
    a.status = to
    a.version += 1
    a.updated_by = ctx.user_id
    await ctx.db.flush()
    await ctx.db.refresh(a)
    await audit(
        ctx,
        audit_action,
        "assignment",
        a.id,
        {"courseId": str(a.course_id), **(details or {})},
        before_state={"status": before},
        after_state={"status": to},
        reason=reason,
    )
    await log_event(
        ctx, a, event, before, to, {**(details or {}), **({"reason": reason} if reason else {})}
    )
    out = await full_out(ctx, a)
    await ctx.db.commit()
    return out


@router.post(
    "/coursework/{assignment_id}/close",
    response_model=Envelope[AssignmentOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Close submissions now (students keep read access and their results)",
)
async def close_assignment(
    assignment_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CONTENT_MANAGE)),
) -> dict[str, Any]:
    a, _ = await staff_assignment(
        ctx, assignment_id, P.COURSE_CONTENT_MANAGE, write=True, lock=True
    )
    if effective_status(a, _now()) != "published":
        raise ConflictError("Only a published assignment can be closed.", code="INVALID_STATE")
    a.closed_at = _now()
    return ok(
        await _transition(ctx, a, to="closed", event="closed", audit_action="lms.assignment.closed")
    )


@router.post(
    "/coursework/{assignment_id}/extend",
    response_model=Envelope[AssignmentOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Move the submission deadline of a published assignment to a later time",
)
async def extend_deadline(
    assignment_id: uuid.UUID,
    body: ExtendIn,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CONTENT_MANAGE)),
) -> dict[str, Any]:
    a, _ = await staff_assignment(
        ctx, assignment_id, P.COURSE_CONTENT_MANAGE, write=True, lock=True
    )
    if effective_status(a, _now()) != "published":
        raise ConflictError(
            "Only a published assignment's deadline can be extended. Reopen a closed one instead.",
            code="INVALID_STATE",
        )
    if a.due_at is None:
        raise BusinessRuleError("This assignment has no deadline to extend.", code="NO_DEADLINE")
    if body.due_at <= a.due_at or body.due_at <= _now():
        raise BusinessRuleError(
            "The new deadline must be later than the current deadline and in the future.",
            code="DEADLINE_NOT_LATER",
        )
    old = a.due_at
    a.due_at = body.due_at
    reason = (body.reason or "").strip() or None
    return ok(
        await _transition(
            ctx,
            a,
            to="published",
            event="deadline_extended",
            audit_action="lms.assignment.deadline_extended",
            details={"from": old.isoformat(), "to": body.due_at.isoformat()},
            reason=reason,
        )
    )


@router.post(
    "/coursework/{assignment_id}/reopen",
    response_model=Envelope[AssignmentOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Reopen a closed assignment (needs course.publish; a reason is required)",
)
async def reopen_assignment(
    assignment_id: uuid.UUID,
    body: ReopenIn,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CONTENT_MANAGE)),
) -> dict[str, Any]:
    a, _ = await staff_assignment(
        ctx, assignment_id, P.COURSE_CONTENT_MANAGE, write=True, lock=True
    )
    await require_publish(ctx, a.course_id)
    if a.status != "closed":
        raise ConflictError("Only a closed assignment can be reopened.", code="INVALID_STATE")
    details: dict[str, Any] = {}
    if body.due_at is not None:
        if body.due_at <= _now():
            raise BusinessRuleError(
                "The new deadline must be in the future.", code="DEADLINE_NOT_LATER"
            )
        details = {
            "from": a.due_at.isoformat() if a.due_at else None,
            "to": body.due_at.isoformat(),
        }
        a.due_at = body.due_at
    a.closed_at = None
    return ok(
        await _transition(
            ctx,
            a,
            to="published",
            event="reopened",
            audit_action="lms.assignment.reopened",
            details=details,
            reason=body.reason.strip(),
        )
    )


@router.post(
    "/coursework/{assignment_id}/archive",
    response_model=Envelope[AssignmentOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Archive an assignment (hidden from students; submissions and results are kept)",
)
async def archive_assignment(
    assignment_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CONTENT_MANAGE)),
) -> dict[str, Any]:
    a, _ = await staff_assignment(
        ctx, assignment_id, P.COURSE_CONTENT_MANAGE, write=True, lock=True
    )
    if a.status == "archived":
        raise ConflictError("This assignment is already archived.", code="INVALID_STATE")
    a.archived_at = _now()
    return ok(
        await _transition(
            ctx, a, to="archived", event="archived", audit_action="lms.assignment.archived"
        )
    )


@router.post(
    "/coursework/{assignment_id}/restore",
    response_model=Envelope[AssignmentOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Restore an archived assignment (needs course.publish)",
)
async def restore_assignment(
    assignment_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CONTENT_MANAGE)),
) -> dict[str, Any]:
    a, _ = await staff_assignment(ctx, assignment_id, P.COURSE_CONTENT_MANAGE, lock=True)
    await require_publish(ctx, a.course_id)
    if a.status != "archived":
        raise ConflictError("Only an archived assignment can be restored.", code="INVALID_STATE")
    a.archived_at = None
    # Never published: back to a draft. Published before: restored CLOSED, so students are not
    # surprised by an open assignment; reopen it deliberately.
    target = "draft" if a.published_at is None else "closed"
    if target == "closed":
        a.closed_at = _now()
    return ok(
        await _transition(
            ctx, a, to=target, event="restored", audit_action="lms.assignment.restored"
        )
    )


@router.get(
    "/coursework/{assignment_id}/history",
    response_model=Envelope[list[EventOut]],
    summary="Change history of an assignment (newest first)",
)
async def assignment_history(
    assignment_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.COURSE_VIEW)),
) -> dict[str, Any]:
    a, _ = await staff_assignment(ctx, assignment_id, P.COURSE_VIEW)
    rows = list(
        (
            await ctx.db.execute(
                select(AssignmentEvent)
                .where(AssignmentEvent.assignment_id == a.id)
                .order_by(AssignmentEvent.created_at.desc(), AssignmentEvent.id)
                .limit(200)
            )
        ).scalars()
    )
    names = await user_names(ctx, [r.actor_user_id for r in rows])
    return ok(
        [
            EventOut(
                id=r.id,
                event=r.event,
                from_status=r.from_status,
                to_status=r.to_status,
                details=r.details,
                actor_name=names.get(r.actor_user_id) if r.actor_user_id else None,
                created_at=r.created_at,
            )
            for r in rows
        ]
    )
