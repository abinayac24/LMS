"""Read access to the institution's audit history (``GET /api/v1/institution/audit``).

Rows are tenant-scoped by RLS; the endpoint is gated by ``audit.read`` (institution admins and
auditors). IP address and user agent are deliberately not exposed.
"""

import uuid
from datetime import UTC, date, datetime, time, timedelta
from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy import func, or_, select

from app.authz.context import AuthContext
from app.authz.dependencies import require_permission
from app.authz.permissions import P
from app.core.errors import ValidationFailedError
from app.core.responses import Envelope, ok
from app.core.schemas import CamelModel
from app.modules.audit.models import AuditEvent
from app.modules.crud.toolkit import ListParams, apply_sort, list_params, paginate
from app.modules.identity.models import User

router = APIRouter(prefix="/institution/audit", tags=["audit"])


class AuditEventOut(CamelModel):
    id: uuid.UUID
    occurred_at: datetime
    action: str
    entity_type: str | None = None
    entity_id: uuid.UUID | None = None
    actor_user_id: uuid.UUID | None = None
    actor_name: str | None = None
    metadata: dict[str, Any]
    outcome: str = "success"  # success | denied | failed (legacy *_denied rows read as denied)
    reason: str | None = None
    before_state: dict[str, Any] | None = None
    after_state: dict[str, Any] | None = None
    correlation_id: str | None = None


def _like_pattern(term: str) -> str:
    escaped = term.replace("\\", "\\\\").replace("%", r"\%").replace("_", r"\_")
    return f"%{escaped}%"


def _action_search(term: str) -> Any:
    """Case-insensitive substring match on the action identifier (``auth.refresh.success``) OR on
    the label the UI shows for it (``Refresh success``: the last two identifier parts with
    underscores as spaces, as built by the frontend's ``actionLabel``)."""
    term = " ".join(term.split())
    subject = func.regexp_replace(AuditEvent.action, r"^(?:.*\.)?([^.]+)\.[^.]+$", r"\1")
    verb = func.regexp_replace(AuditEvent.action, r"^.*\.([^.]+)$", r"\1")
    label = func.replace(func.concat(subject, " ", verb), "_", " ")
    clauses: list[Any] = [
        AuditEvent.action.ilike(_like_pattern(term), escape="\\"),
        label.ilike(_like_pattern(term.replace("_", " ")), escape="\\"),
    ]
    if term.lower() in "permission denied":  # the UI's label for auth.permission_denied
        clauses.append(AuditEvent.action == "auth.permission_denied")
    return or_(*clauses)


_LEGACY_DENIED = AuditEvent.action.like(r"%\_denied", escape="\\")


def _day(params: ListParams, name: str) -> date | None:
    raw = params.raw.get(name)
    if not raw:
        return None
    try:
        return date.fromisoformat(raw)
    except ValueError as exc:
        raise ValidationFailedError(
            "Invalid date filter", details=[{"field": name, "message": "Use YYYY-MM-DD"}]
        ) from exc


@router.get("", response_model=Envelope[list[AuditEventOut]], summary="Audit history")
async def list_audit(
    ctx: AuthContext = Depends(require_permission(P.AUDIT_READ)),
    params: ListParams = Depends(list_params),
) -> dict[str, Any]:
    """Filters: ``entityType``, ``entityId``, ``actorId``, ``action`` (case-insensitive substring of the action id or of its UI label), ``from``, ``to``
    and ``outcome`` (``success`` | ``denied``; ``refused=true`` is shorthand for ``denied``)."""
    stmt = select(AuditEvent, User.full_name.label("actor_name")).outerjoin(
        User, User.id == AuditEvent.actor_user_id
    )
    if entity_type := params.raw.get("entityType"):
        stmt = stmt.where(AuditEvent.entity_type == entity_type)
    if (entity_id := params.uuid_filter("entityId")) is not None:
        stmt = stmt.where(AuditEvent.entity_id == entity_id)
    if (actor_id := params.uuid_filter("actorId")) is not None:
        stmt = stmt.where(AuditEvent.actor_user_id == actor_id)
    if action := params.raw.get("action"):
        stmt = stmt.where(_action_search(action))
    outcome = params.raw.get("outcome") or ("denied" if params.raw.get("refused") == "true" else "")
    if outcome == "denied":
        stmt = stmt.where(or_(AuditEvent.outcome == "denied", _LEGACY_DENIED))
    elif outcome == "success":
        stmt = stmt.where(
            or_(AuditEvent.outcome == "success", AuditEvent.outcome.is_(None)),
            ~_LEGACY_DENIED,
        )
    elif outcome:
        raise ValidationFailedError(
            "Invalid outcome", details=[{"field": "outcome", "message": "Use success or denied"}]
        )
    if start := _day(params, "from"):
        stmt = stmt.where(AuditEvent.occurred_at >= datetime.combine(start, time.min, UTC))
    if end := _day(params, "to"):
        stmt = stmt.where(
            AuditEvent.occurred_at < datetime.combine(end + timedelta(days=1), time.min, UTC)
        )
    stmt = apply_sort(
        stmt,
        params.sort,
        {"occurredAt": AuditEvent.occurred_at, "action": AuditEvent.action},
        "-occurredAt",
    )
    rows, meta = await paginate(ctx.db, stmt, params)
    items = [
        AuditEventOut(
            id=e.id,
            occurred_at=e.occurred_at,
            action=e.action,
            entity_type=e.entity_type,
            entity_id=e.entity_id,
            actor_user_id=e.actor_user_id,
            actor_name=name,
            metadata=e.event_metadata,
            outcome=e.outcome or ("denied" if e.action.endswith("_denied") else "success"),
            reason=e.reason,
            before_state=e.before_state,
            after_state=e.after_state,
            correlation_id=e.correlation_id,
        )
        for e, name in rows
    ]
    return ok(items, meta)
