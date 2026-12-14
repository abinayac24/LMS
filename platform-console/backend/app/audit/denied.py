"""Audit events for refused access, written so an attacker cannot flood the audit table.

Two kinds, both through the auth role (the only role that can write events with no or an
unproven tenant context; its allow-list already contains these actions, ADR-0023):
- `auth.access_denied`: a signed-in caller was refused (workspace, permission, platform access);
- `invitation.accept_failed`: someone presented an invitation token that did not work.

Flooding protection: at most ONE event per (event kind, caller, reason, target) per window
(`denied_audit_window_seconds`), enforced with a Redis `SET NX EX`. The rate limiter already caps
request volume; this caps rows. If Redis is down the event IS written (losing audit is worse than
a burst of rows), and the caller's request is never failed by an audit problem: any error here is
logged and swallowed, because turning a 403 into a 500 would be its own bug.

The real reason is recorded here even though the client always sees one uniform message. Audit
values are allow-listed codes, never emails, tokens or free text (see audit/writer.py).
"""

import logging
from uuid import UUID

from app.audit.writer import AuditEvent, write_audit_event
from app.core.config import get_settings
from app.core.redis_client import get_redis
from app.database.auth import AuthContext, auth_session

logger = logging.getLogger("app.audit.denied")


def _first_in_window(dedupe_key: str) -> bool:
    try:
        stored = get_redis().set(
            dedupe_key, "1", nx=True, ex=get_settings().denied_audit_window_seconds
        )
    except Exception:
        logger.warning("audit flood guard unavailable; writing the event", exc_info=True)
        return True
    return bool(stored)


def _write(event: AuditEvent, dedupe_key: str, user_id: UUID | None) -> None:
    try:
        if not _first_in_window(dedupe_key):
            return
        with auth_session(AuthContext(user_id=user_id)) as session:
            write_audit_event(session, event)
    except Exception:
        logger.warning("could not write an audit event", exc_info=True)


def record_access_denied(
    *,
    user_id: UUID,
    surface: str,
    reason: str,
    resource_type: str,
    claimed_id: UUID | None = None,
    permission: str | None = None,
    organization_id: UUID | None = None,
    workspace_id: UUID | None = None,
    request_id: str | None = None,
    ip: str | None = None,
) -> None:
    """`claimed_id` is what the client NAMED (never trusted); organization/workspace ids are
    passed only when the server has verified them."""
    values: dict[str, object] = {"scope": surface, "reason": reason}
    if permission is not None:
        values["permission"] = permission
    event = AuditEvent(
        action="auth.access_denied",
        resource_type=resource_type,
        resource_id=claimed_id,
        actor_user_id=user_id,
        organization_id=organization_id,
        workspace_id=workspace_id,
        request_id=request_id,
        ip_address=ip,
        after_values=values,
    )
    dedupe = f"af:denied:{user_id}:{surface}:{reason}:{permission or ''}:{claimed_id or ''}"
    _write(event, dedupe, user_id)


def record_invitation_accept_failed(*, ip: str | None, request_id: str | None) -> None:
    event = AuditEvent(
        action="invitation.accept_failed",
        resource_type="invitation",
        request_id=request_id,
        ip_address=ip,
        after_values={"reason": "invalid_token"},
    )
    _write(event, f"af:accept:{ip or 'unknown'}", None)
