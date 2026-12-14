# ruff: noqa: E501  (long SQL strings and docstring lines)
"""Subscription lifecycle (Phase 3): active -> grace -> restricted, renewal, extension, grace, suspend.

The state is DERIVED from the clock, exact to the second:

* active      now < term_end (or the plan has no end date) and the subscription is `active`
* grace       term_end <= now < term_end + grace
* restricted  now >= term_end + grace, or the subscription is suspended / cancelled

`grace` is the subscription's own override (`grace_seconds`) or, when it has none, the platform default
(`platform_settings.default_grace_seconds`). A grace of 0 goes straight from active to restricted.

`subscriptions.lifecycle_state` is only the state the background sweep last SAW: the sweep notices a
change once, audits it and pushes the new snapshot to the LMS. The LMS also derives the state itself
from the snapshot (its own copy of this rule), so a transition takes effect at the exact second.

Phase 3 changes no enforcement: the LMS gate is still report-only.
"""

import logging
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.audit.writer import AuditEvent, write_audit_event
from app.core import deferred
from app.core.exceptions import AppError
from app.database.platform import platform_session
from app.platform_admin import entitlements
from app.platform_admin.actor import PlatformActor

logger = logging.getLogger("app.platform_admin.lifecycle")

DEFAULT_GRACE_KEY = "default_grace_seconds"
MAX_SECONDS = 315_360_000  # ten years: a sanity cap for extensions and grace

# The same rule as `compute_state`, in SQL (alias `s` = subscriptions, :default_grace bound).
STATE_SQL = (
    "CASE WHEN s.status <> 'active' THEN 'restricted'"
    " WHEN s.term_end IS NULL OR now() < s.term_end THEN 'active'"
    " WHEN now() < s.term_end + make_interval(secs => COALESCE(s.grace_seconds, :default_grace))"
    " THEN 'grace' ELSE 'restricted' END"
)


def compute_state(
    *,
    status: str,
    term_end: datetime | None,
    grace_seconds: int | None,
    default_grace: int,
    now: datetime,
) -> str:
    """The lifecycle state at `now`. Pure, so the boundaries can be tested to the second."""
    if status != "active":
        return "restricted"
    if term_end is None or now < term_end:
        return "active"
    grace = default_grace if grace_seconds is None else grace_seconds
    if now < term_end + timedelta(seconds=grace):
        return "grace"
    return "restricted"


# --------------------------------------------------------------------------- settings
def default_grace_seconds(session: Session) -> int:
    value = session.execute(
        text("SELECT value_bigint FROM platform_settings WHERE key = :k"),
        {"k": DEFAULT_GRACE_KEY},
    ).scalar_one_or_none()
    return int(value) if value is not None else 7 * 24 * 3600


def get_billing_settings() -> dict[str, Any]:
    with platform_session() as session:
        return {"default_grace_seconds": default_grace_seconds(session)}


def _audit(
    session: Session,
    actor_id: UUID | None,
    action: str,
    org_id: UUID,
    *,
    request_id: str | None = None,
    ip: str | None = None,
    before: dict[str, Any] | None = None,
    after: dict[str, Any] | None = None,
    reason: str | None = None,
) -> None:
    write_audit_event(
        session,
        AuditEvent(
            action=action,
            resource_type="organization",
            resource_id=org_id,
            organization_id=org_id,
            actor_user_id=actor_id,
            request_id=request_id,
            ip_address=ip,
            before_values=before,
            after_values=after,
            reason=reason,
        ),
    )


def _license_event(session: Session, org_id: UUID, event_type: str, **kwargs: Any) -> None:
    """Append to the license history (a no-op for an organization without a license)."""
    from app.platform_admin import licenses  # local: licenses imports this module

    licenses.log_event(session, org_id, event_type, **kwargs)


def set_default_grace(
    actor: PlatformActor, seconds: int, *, request_id: str | None, ip: str | None
) -> dict[str, Any]:
    """Change the platform default grace and give every institution WITHOUT its own override the new
    value (the LMS holds a copy)."""
    if seconds < 0 or seconds > MAX_SECONDS:
        raise AppError(
            422, "INVALID_GRACE", "Grace must be between 0 seconds and 10 years",
            [{"field": "default_grace_seconds", "message": "Out of range"}],
        )  # fmt: skip
    with platform_session() as session:
        before = default_grace_seconds(session)
        session.execute(
            text(
                "INSERT INTO platform_settings (key, value_bigint, updated_by) VALUES (:k, :v, :a)"
                " ON CONFLICT (key) DO UPDATE SET value_bigint = :v, updated_by = :a, updated_at = now()"
            ),
            {"k": DEFAULT_GRACE_KEY, "v": seconds, "a": actor.user_id},
        )
        orgs = [
            r.organization_id
            for r in session.execute(
                text("SELECT organization_id FROM subscriptions WHERE grace_seconds IS NULL")
            )
        ]
        write_audit_event(
            session,
            AuditEvent(
                action="platform.default_grace_changed",
                resource_type="platform_settings",
                actor_user_id=actor.user_id,
                request_id=request_id,
                ip_address=ip,
                before_values={"grace_seconds": before},
                after_values={"grace_seconds": seconds, "count": len(orgs)},
            ),
        )
    refresh_states()
    pushed = sum(1 for org in orgs if _push(org))
    return {"default_grace_seconds": seconds, "affected": len(orgs), "pushed": pushed}


def _push(org_id: UUID) -> bool:
    """Send the snapshot to the LMS; a failure is logged, never raised (the LMS also derives the
    state itself and the sweep/Apply can push again)."""
    try:
        return entitlements.push_organization(org_id)
    except AppError:
        logger.warning("entitlement push failed for an organization after a lifecycle change")
        return False


# --------------------------------------------------------------------------- reading
_DETAIL = text(
    "SELECT s.organization_id, s.status, s.lifecycle_state, s.enforcement_mode, s.term_start, s.term_end, s.grace_seconds,"  # noqa: S608
    " s.purchased_at, s.plan_id, p.code AS plan_code, p.name AS plan_name, p.term_seconds,"
    f" now() AS db_now, {STATE_SQL} AS computed_state"
    " FROM subscriptions s JOIN plans p ON p.id = s.plan_id WHERE s.organization_id = :org"
)


def _detail(session: Session, org_id: UUID) -> dict[str, Any] | None:
    default = default_grace_seconds(session)
    row = session.execute(_DETAIL, {"org": org_id, "default_grace": default}).first()
    if row is None:
        return None
    effective = default if row.grace_seconds is None else int(row.grace_seconds)
    grace_ends = (
        row.term_end + timedelta(seconds=effective)
        if row.term_end is not None and row.status == "active"
        else None
    )
    licensed = (
        session.execute(
            text("SELECT 1 FROM licenses WHERE organization_id = :org"), {"org": org_id}
        ).first()
        is not None
    )
    history = [
        {
            "source": h.source,
            "term_start": h.term_start.isoformat(),
            "term_end": h.term_end.isoformat() if h.term_end else None,
            "plan_code": h.plan_code,
            "reason": h.reason,
            "created_at": h.created_at.isoformat(),
        }
        for h in session.execute(
            text(
                "SELECT t.source, t.term_start, t.term_end, t.reason, t.created_at, p.code AS plan_code"
                " FROM subscription_terms t JOIN plans p ON p.id = t.plan_id"
                " WHERE t.organization_id = :org ORDER BY t.created_at DESC, t.term_start DESC LIMIT 20"
            ),
            {"org": org_id},
        )
    ]
    return {
        "organization_id": str(row.organization_id),
        "plan_id": str(row.plan_id),
        "plan_code": row.plan_code,
        "plan_name": row.plan_name,
        "plan_term_seconds": row.term_seconds,
        "status": row.status,
        "enforcement_mode": "enforce" if licensed else row.enforcement_mode,
        "licensed": licensed,
        "state": row.computed_state,
        "term_start": row.term_start.isoformat(),
        "term_end": row.term_end.isoformat() if row.term_end else None,
        "grace_seconds": row.grace_seconds,
        "effective_grace_seconds": effective,
        "default_grace_seconds": default,
        "grace_ends_at": grace_ends.isoformat() if grace_ends else None,
        "server_time": row.db_now.isoformat(),
        "history": history,
    }


def get_subscription(org_id: UUID) -> dict[str, Any] | None:
    with platform_session() as session:
        return _detail(session, org_id)


def states_for(session: Session, org_ids: list[UUID]) -> dict[str, str]:
    """Derived state per organization (those without a subscription are absent)."""
    default = default_grace_seconds(session)
    rows = session.execute(
        text(
            f"SELECT s.organization_id, {STATE_SQL} AS state FROM subscriptions s"  # noqa: S608
            " WHERE s.organization_id = ANY(:ids)"
        ),
        {"ids": org_ids, "default_grace": default},
    )
    return {str(r.organization_id): r.state for r in rows}


# --------------------------------------------------------------------------- actions
def _locked(session: Session, org_id: UUID) -> Any:
    row = session.execute(
        text(
            "SELECT s.status, s.term_start, s.term_end, s.grace_seconds, s.plan_id,"
            " p.term_seconds, p.code AS plan_code, now() AS db_now"
            " FROM subscriptions s JOIN plans p ON p.id = s.plan_id"
            " WHERE s.organization_id = :org FOR UPDATE OF s"
        ),
        {"org": org_id},
    ).first()
    if row is None:
        raise AppError(404, "SUBSCRIPTION_NOT_FOUND", "This institution has no plan yet")
    return row


def _ledger(
    session: Session,
    org_id: UUID,
    plan_id: UUID,
    *,
    start: datetime,
    end: datetime | None,
    source: str,
    reason: str | None,
    actor_id: UUID | None,
) -> None:
    session.execute(
        text(
            "INSERT INTO subscription_terms (organization_id, plan_id, term_start, term_end, source,"
            " reason, created_by) VALUES (:org, :plan, :s, :e, :src, :reason, :actor)"
        ),
        {"org": org_id, "plan": plan_id, "s": start, "e": end, "src": source, "reason": reason, "actor": actor_id},
    )  # fmt: skip


def _sync_state(session: Session, org_id: UUID) -> None:
    default = default_grace_seconds(session)
    session.execute(
        text(
            f"UPDATE subscriptions s SET lifecycle_state = {STATE_SQL}, state_changed_at = now()"  # noqa: S608
            f" WHERE s.organization_id = :org AND s.lifecycle_state <> {STATE_SQL}"
        ),
        {"org": org_id, "default_grace": default},
    )


def _finish(org_id: UUID) -> dict[str, Any]:
    if deferred.is_deferring():  # an online payment: the LMS copy follows right after the receipt
        entitlements.push_in_background(org_id)
        pushed = False
    else:
        pushed = _push(org_id)
    detail = get_subscription(org_id)
    if detail is None:  # cannot happen right after a change; never answer with nothing
        raise AppError(404, "SUBSCRIPTION_NOT_FOUND", "This institution has no plan yet")
    detail["entitlements_pushed"] = pushed
    return detail


def renew(
    actor: PlatformActor | None,
    org_id: UUID,
    *,
    from_now: bool,
    reason: str | None,
    request_id: str | None,
    ip: str | None,
) -> dict[str, Any]:
    """Add one plan term. Chains from the OLD expiry (no gap, no overlap); when that would still end
    in the past the caller must say `from_now` to restart the term at this moment instead."""
    actor_id = actor.user_id if actor else None  # None = the system (an online payment)
    with platform_session() as session:
        sub = _locked(session, org_id)
        if sub.status != "active":
            raise AppError(
                409,
                "SUBSCRIPTION_NOT_ACTIVE",
                "Reactivate the subscription before renewing it",
            )
        if sub.term_seconds is None or sub.term_end is None:
            raise AppError(
                409,
                "NO_TERM_TO_RENEW",
                "This plan has no end date, so there is nothing to renew",
            )
        term = timedelta(seconds=int(sub.term_seconds))
        if from_now:
            new_start, new_end = sub.db_now, sub.db_now + term
        else:
            new_start, new_end = sub.term_end, sub.term_end + term
            if new_end <= sub.db_now:
                raise AppError(
                    409,
                    "RENEWAL_STILL_EXPIRED",
                    "Renewing from the old expiry would still end in the past. "
                    "Choose to renew from now, or extend the term.",
                )
        session.execute(
            text(
                "UPDATE subscriptions SET term_start = :s, term_end = :e, updated_by = :a, updated_at = now(),"
                " version = version + 1 WHERE organization_id = :org"
            ),
            {"s": new_start, "e": new_end, "a": actor_id, "org": org_id},
        )
        _ledger(session, org_id, sub.plan_id, start=new_start, end=new_end, source="renewal", reason=reason, actor_id=actor_id)  # fmt: skip
        _license_event(session, org_id, "renewed", actor_id=actor_id, from_plan=sub.plan_code, to_plan=sub.plan_code, before={"term_end": sub.term_end.isoformat()}, after={"term_end": new_end.isoformat()}, reason=reason)  # fmt: skip
        _sync_state(session, org_id)
        _audit(
            session, actor_id, "subscription.renewed", org_id, request_id=request_id, ip=ip,
            before={"term_end": sub.term_end.isoformat()},
            after={"term_end": new_end.isoformat(), "plan_code": sub.plan_code, "outcome": "from_now" if from_now else "chained"},
            reason=reason,
        )  # fmt: skip
    return _finish(org_id)


def extend(
    actor: PlatformActor,
    org_id: UUID,
    *,
    seconds: int,
    reason: str,
    request_id: str | None,
    ip: str | None,
) -> dict[str, Any]:
    """Move the term end later by an exact number of seconds (the UI turns minutes, hours or days
    into seconds)."""
    if seconds < 1 or seconds > MAX_SECONDS:
        raise AppError(
            422, "INVALID_EXTENSION", "The extension must be between 1 second and 10 years",
            [{"field": "seconds", "message": "Out of range"}],
        )  # fmt: skip
    with platform_session() as session:
        sub = _locked(session, org_id)
        if sub.status != "active":
            raise AppError(
                409,
                "SUBSCRIPTION_NOT_ACTIVE",
                "Reactivate the subscription before extending it",
            )
        if sub.term_end is None:
            raise AppError(409, "NO_TERM_TO_EXTEND", "This plan has no end date to extend")
        new_end = sub.term_end + timedelta(seconds=seconds)
        session.execute(
            text(
                "UPDATE subscriptions SET term_end = :e, updated_by = :a, updated_at = now(),"
                " version = version + 1 WHERE organization_id = :org"
            ),
            {"e": new_end, "a": actor.user_id, "org": org_id},
        )
        _ledger(session, org_id, sub.plan_id, start=sub.term_end, end=new_end, source="extension", reason=reason, actor_id=actor.user_id)  # fmt: skip
        _license_event(session, org_id, "extended", actor_id=actor.user_id, from_plan=sub.plan_code, to_plan=sub.plan_code, before={"term_end": sub.term_end.isoformat()}, after={"term_end": new_end.isoformat()}, reason=reason)  # fmt: skip
        _sync_state(session, org_id)
        _audit(
            session, actor.user_id, "subscription.extended", org_id, request_id=request_id, ip=ip,
            before={"term_end": sub.term_end.isoformat()},
            after={"term_end": new_end.isoformat(), "term_seconds": seconds, "plan_code": sub.plan_code},
            reason=reason,
        )  # fmt: skip
    return _finish(org_id)


def set_grace(
    actor: PlatformActor,
    org_id: UUID,
    *,
    seconds: int | None,
    request_id: str | None,
    ip: str | None,
) -> dict[str, Any]:
    """Give this institution its own grace period, or clear it (None) to follow the platform default."""
    if seconds is not None and (seconds < 0 or seconds > MAX_SECONDS):
        raise AppError(
            422, "INVALID_GRACE", "Grace must be between 0 seconds and 10 years",
            [{"field": "seconds", "message": "Out of range"}],
        )  # fmt: skip
    with platform_session() as session:
        sub = _locked(session, org_id)
        session.execute(
            text(
                "UPDATE subscriptions SET grace_seconds = :g, updated_by = :a, updated_at = now(),"
                " version = version + 1 WHERE organization_id = :org"
            ),
            {"g": seconds, "a": actor.user_id, "org": org_id},
        )
        _sync_state(session, org_id)
        _audit(
            session, actor.user_id, "subscription.grace_changed", org_id, request_id=request_id, ip=ip,
            before={"grace_seconds": sub.grace_seconds}, after={"grace_seconds": seconds},
        )  # fmt: skip
        _license_event(session, org_id, "grace_changed", actor_id=actor.user_id, before={"grace_seconds": sub.grace_seconds}, after={"grace_seconds": seconds})  # fmt: skip
    return _finish(org_id)


_TRANSITIONS: dict[str, tuple[set[str], str]] = {
    "suspend": ({"active"}, "suspended"),
    "cancel": ({"active", "suspended"}, "cancelled"),
    "reactivate": ({"suspended", "cancelled"}, "active"),
}


_STATUS_ACTION = {
    "suspend": "subscription.suspended",
    "cancel": "subscription.cancelled",
    "reactivate": "subscription.reactivated",
}


def change_status(
    actor: PlatformActor,
    org_id: UUID,
    *,
    action: str,
    reason: str,
    request_id: str | None,
    ip: str | None,
) -> dict[str, Any]:
    """Suspend, cancel or reactivate. Suspended and cancelled behave like restricted; a reactivated
    subscription is judged again by its term (renew it if the term has passed)."""
    allowed_from, target = _TRANSITIONS[action]
    with platform_session() as session:
        sub = _locked(session, org_id)
        if sub.status not in allowed_from:
            raise AppError(
                409,
                "INVALID_TRANSITION",
                f"A {sub.status} subscription cannot be {action}d",
            )
        session.execute(
            text(
                "UPDATE subscriptions SET status = :st, updated_by = :a, updated_at = now(),"
                " version = version + 1 WHERE organization_id = :org"
            ),
            {"st": target, "a": actor.user_id, "org": org_id},
        )
        _sync_state(session, org_id)
        _audit(
            session, actor.user_id, _STATUS_ACTION[action],
            org_id, request_id=request_id, ip=ip,
            before={"status": sub.status}, after={"status": target, "plan_code": sub.plan_code}, reason=reason,
        )  # fmt: skip
    return _finish(org_id)


def set_enforcement(
    actor: PlatformActor,
    org_id: UUID,
    *,
    mode: str,
    request_id: str | None,
    ip: str | None,
) -> dict[str, Any]:
    """Switch the institution between `report_only` and `enforce`. Enforcement makes the LMS REFUSE
    what the plan does not allow, so it is a deliberate per-institution switch."""
    if mode not in ("report_only", "enforce"):
        raise AppError(
            422, "INVALID_MODE", "Mode must be report_only or enforce",
            [{"field": "mode", "message": "Unknown mode"}],
        )  # fmt: skip
    with platform_session() as session:
        sub = _locked_mode(session, org_id)
        if session.execute(
            text("SELECT 1 FROM licenses WHERE organization_id = :org"), {"org": org_id}
        ).first():
            raise AppError(
                409,
                "LICENSE_ENFORCED",
                "A licensed institution is always enforced; its mode cannot be changed",
            )
        if sub.enforcement_mode == mode:
            raise AppError(409, "MODE_UNCHANGED", "Enforcement is already set that way")
        session.execute(
            text(
                "UPDATE subscriptions SET enforcement_mode = :m, updated_by = :a, updated_at = now(),"
                " version = version + 1 WHERE organization_id = :org"
            ),
            {"m": mode, "a": actor.user_id, "org": org_id},
        )
        _audit(
            session, actor.user_id, "subscription.enforcement_changed", org_id,
            request_id=request_id, ip=ip,
            before={"mode": sub.enforcement_mode}, after={"mode": mode},
        )  # fmt: skip
    return _finish(org_id)


def _locked_mode(session: Session, org_id: UUID) -> Any:
    row = session.execute(
        text("SELECT enforcement_mode FROM subscriptions WHERE organization_id = :org FOR UPDATE"),
        {"org": org_id},
    ).first()
    if row is None:
        raise AppError(404, "SUBSCRIPTION_NOT_FOUND", "This institution has no plan yet")
    return row


# --------------------------------------------------------------------------- the sweep
def refresh_states() -> list[UUID]:
    """Bring every stored `lifecycle_state` in line with the clock. Returns the organizations whose
    state changed (each change is audited once, with no actor)."""
    changed: list[tuple[UUID, str, str]] = []
    with platform_session() as session:
        default = default_grace_seconds(session)
        rows = session.execute(
            text(
                f"SELECT s.organization_id, s.lifecycle_state AS old, {STATE_SQL} AS new"  # noqa: S608
                " FROM subscriptions s WHERE s.lifecycle_state <> " + STATE_SQL + " FOR UPDATE OF s"
            ),
            {"default_grace": default},
        ).all()
        for row in rows:
            session.execute(
                text(
                    "UPDATE subscriptions SET lifecycle_state = :n, state_changed_at = now()"
                    " WHERE organization_id = :org"
                ),
                {"n": row.new, "org": row.organization_id},
            )
            _audit(
                session, None, "subscription.state_changed", row.organization_id,
                before={"lifecycle_state": row.old}, after={"lifecycle_state": row.new},
            )  # fmt: skip
            _license_event(
                session, row.organization_id,
                {"grace": "grace_entered", "restricted": "restricted"}.get(row.new, "restored"),
                actor_id=None, before={"lifecycle_state": row.old}, after={"lifecycle_state": row.new},
            )  # fmt: skip
            changed.append((row.organization_id, row.old, row.new))
    return [org for org, _, _ in changed]


def sweep() -> int:
    """One pass of the background check: record transitions and tell the LMS about each one."""
    changed = refresh_states()
    for org_id in changed:
        _push(org_id)
    if changed:
        logger.info("lifecycle sweep: %d subscription(s) changed state", len(changed))
    return len(changed)


def utcnow() -> datetime:
    return datetime.now(UTC)
