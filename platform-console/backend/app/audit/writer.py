"""Write audit events through whichever database session the caller already has.

ADR-0021: audit rows store only a user id, never names or emails, so an erasure request is met by
pseudonymizing the user, not by editing audit rows. `before_values` / `after_values` and `reason`
are therefore passed through `sanitize_values`, which only accepts allow-listed keys with simple
values and rejects anything that looks like an email address. Add a key here deliberately.

This module is role-agnostic: the caller passes a session opened as the role that is allowed to
write the event (the auth role for login events, the tenant session for workspace events).
"""

import json
import re
import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session

# Values describe WHAT happened, never WHO (the actor is the actor_user_id column).
ALLOWED_VALUE_KEYS = frozenset(
    {
        "reason",
        "audience",
        "status",
        "previous_status",
        "scope",
        "attempts",
        "method",
        "outcome",
        "count",
        "purchase_method",
        "permission",
        # organization onboarding (counts / flags only, never personal data)
        "max_campuses",
        "delivered",
        # plans and entitlements (names of plans and features, numbers; never personal data)
        "plan_code",
        "plan_name",
        "previous_plan",
        "description",
        "price_minor",
        "currency",
        "term_seconds",
        "export_when_restricted",
        "feature_count",
        "limit_count",
        "features_added",
        "features_removed",
        "features_changed",
        "limits_changed",
        "version",
        "mode",
        "term_end",
        "grace_seconds",
        "lifecycle_state",
        "visible_to_institutions",
        "request_kind",
        "request_status",
        # license management
        "key_version",
    }
)
_EMAIL_LIKE = re.compile(r"[^@\s]+@[^@\s]+")

_INSERT = text(
    "INSERT INTO audit_events (id, actor_user_id, organization_id, workspace_id, action,"
    " resource_type, resource_id, request_id, ip_address, before_values, after_values, reason)"
    " VALUES (:id, :actor, :org, :ws, :action, :resource_type, :resource_id, :request_id,"
    " CAST(:ip AS inet), CAST(:before AS jsonb), CAST(:after AS jsonb), :reason)"
)


@dataclass(frozen=True)
class AuditEvent:
    action: str
    resource_type: str
    resource_id: UUID | None = None
    actor_user_id: UUID | None = None
    organization_id: UUID | None = None
    workspace_id: UUID | None = None
    request_id: str | None = None
    ip_address: str | None = None
    before_values: Mapping[str, object] | None = None
    after_values: Mapping[str, object] | None = None
    reason: str | None = None


def _check_text(value: str, where: str) -> None:
    if _EMAIL_LIKE.search(value):
        raise ValueError(f"audit {where} must not contain an email address")


def sanitize_values(values: Mapping[str, object] | None) -> dict[str, object] | None:
    if values is None:
        return None
    clean: dict[str, object] = {}
    for key, value in values.items():
        if key not in ALLOWED_VALUE_KEYS:
            raise ValueError(f"audit value key {key!r} is not allow-listed")
        if isinstance(value, str):
            _check_text(value, f"value {key!r}")
        elif not (value is None or isinstance(value, (bool, int))):
            raise ValueError(f"audit value {key!r} must be a string, number, boolean or null")
        clean[key] = value
    return clean


def write_audit_event(session: Session, event: AuditEvent) -> None:
    before = sanitize_values(event.before_values)
    after = sanitize_values(event.after_values)
    if event.reason is not None:
        _check_text(event.reason, "reason")
    session.execute(
        _INSERT,
        {
            "id": uuid.uuid4(),
            "actor": event.actor_user_id,
            "org": event.organization_id,
            "ws": event.workspace_id,
            "action": event.action,
            "resource_type": event.resource_type,
            "resource_id": event.resource_id,
            "request_id": event.request_id,
            "ip": event.ip_address,
            "before": None if before is None else json.dumps(before),
            "after": None if after is None else json.dumps(after),
            "reason": event.reason,
        },
    )
