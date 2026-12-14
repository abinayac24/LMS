# ruff: noqa: E501  (long SQL strings)
"""License Management: one stable License Key per organization, overrides, suspension, history, export.

The console owns the license; the LMS enforces a SNAPSHOT copy (see `entitlements.build_snapshot`).

* A key is issued ONLY when an organization gets its FIRST plan (`ensure_license`, called from
  `entitlements.assign_plan`). An organization without a plan has no license and is not listed.
* The key never changes on upgrade, downgrade or renewal: the plan, limits, features and term stay in
  `subscriptions` / `plans`; the license row is the stable identity. Only `regenerate_key` replaces it.
* `status` (active / suspended) is the Super Admin's own switch. Expiry and grace are DERIVED from the
  subscription exactly as before (`lifecycle.compute_state`).
* Overrides change ONE limit or module for ONE license without touching the plan. They are merged into
  the snapshot's limits and features (`apply_overrides`), so the LMS needs no separate logic for them.
* Every event is appended to `license_events` (never edited or deleted).
"""

import base64
import json
import logging
import secrets
import time
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.audit.writer import AuditEvent, write_audit_event
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.database.platform import platform_session
from app.platform_admin import entitlements, lifecycle, lms_client, overview
from app.platform_admin.actor import PlatformActor

logger = logging.getLogger("app.platform_admin.licenses")

# No 0/O/1/I: a key read aloud or typed by hand has fewer mistakes.
_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
KEY_PREFIX = "AGNO"
DEFAULT_ORG_PREFIX = "ORG"
MAX_KEY_TRIES = 8

STATUSES = ("active", "in_grace", "restricted", "suspended")
OVERRIDE_MODES = {"limit": ("add", "set", "unlimited"), "feature": ("enable",)}


# --------------------------------------------------------------------------- the key
def _check_char(body: str) -> str:
    """One check character over the key body, so a mistyped key is caught before any lookup."""
    total = 0
    for index, char in enumerate(body, start=1):
        total += index * (_ALPHABET.find(char) + 1)
    return _ALPHABET[total % len(_ALPHABET)]


def org_prefix(code: str | None) -> str:
    """The 2-6 letter organization tag in the key (AGNO-HGU-...): the organization code, A-Z0-9 only."""
    cleaned = "".join(ch for ch in (code or "").upper() if ch.isalnum())[:3]
    return cleaned if len(cleaned) >= 2 else DEFAULT_ORG_PREFIX


def generate_key(prefix: str) -> str:
    """AGNO-<ORG>-XXXX-XXXX from the OS random source; the last character is a check character."""
    raw = "".join(secrets.choice(_ALPHABET) for _ in range(7))
    body = prefix + raw
    tail = raw + _check_char(body)
    return f"{KEY_PREFIX}-{prefix}-{tail[:4]}-{tail[4:]}"


def is_valid_key(key: str) -> bool:
    parts = key.strip().upper().split("-")
    if len(parts) != 4 or parts[0] != KEY_PREFIX or len(parts[2]) != 4 or len(parts[3]) != 4:
        return False
    tail = parts[2] + parts[3]
    if any(ch not in _ALPHABET for ch in tail):
        return False
    return _check_char(parts[1] + tail[:7]) == tail[7]


def mask_key(key: str) -> str:
    parts = key.split("-")
    return f"{parts[0]}-{parts[1]}-••••-{parts[3]}" if len(parts) == 4 else key


# --------------------------------------------------------------------------- status (pure)
def license_status(*, license_status: str, lifecycle_state: str | None) -> str:
    """The status shown to the Super Admin: suspended | restricted | in_grace | active.

    Suspension wins (it is the Super Admin's explicit read-only switch). "restricted" is the
    subscription's expired-and-past-grace (or subscription suspended/cancelled) state."""
    if license_status == "suspended":
        return "suspended"
    if lifecycle_state == "restricted":
        return "restricted"
    if lifecycle_state == "grace":
        return "in_grace"
    return "active"


# --------------------------------------------------------------------------- overrides (pure)
def apply_overrides(
    limits: dict[str, int | None],
    features: dict[str, dict[str, Any]],
    overrides: list[dict[str, Any]],
) -> tuple[dict[str, int | None], dict[str, dict[str, Any]], list[dict[str, Any]]]:
    """Plan limits and features with the live overrides applied. Inputs are not modified.

    For one limit the result does not depend on the order of the rows:
    limit unlimited  no limit (wins over everything)
    limit set        replaces the plan value as the starting point
    limit add        added on top; any number of them stack (an unlimited limit stays unlimited)
    feature enable   included, full access in every state, for both audiences
    """
    out_limits = dict(limits)
    out_features = {k: dict(v) for k, v in features.items()}
    applied: list[dict[str, Any]] = []
    unlimited: set[str] = set()
    starts: dict[str, int] = {}
    extra: dict[str, int] = {}
    for ov in overrides:
        key, mode, value = ov["key"], ov["mode"], ov.get("value")
        if ov["kind"] == "limit":
            if mode == "add":
                extra[key] = extra.get(key, 0) + int(value or 0)
            elif mode == "set":
                starts[key] = int(value or 0)
            elif mode == "unlimited":
                unlimited.add(key)
        elif ov["kind"] == "feature" and mode == "enable":
            out_features[key] = {"included": True, "staff": "full", "student": "full"}
        applied.append({"kind": ov["kind"], "key": key, "mode": mode, "value": value})
    for key in set(starts) | set(extra) | unlimited:
        if key in unlimited:
            out_limits[key] = None
            continue
        base = starts.get(key, out_limits.get(key))
        out_limits[key] = None if base is None else int(base) + extra.get(key, 0)
    return out_limits, out_features, applied


def _listed_override(row: Any) -> dict[str, Any]:
    """An override as the license page shows it: the stored row plus its invoice, if billed."""
    out = _override_dict(row)
    out["revoke_reason"] = row.revoke_reason
    out["invoice"] = (
        {
            "id": out["invoice_id"],
            "number": row.inv_number,
            "status": "overdue" if row.inv_overdue else row.inv_status,
            "currency": row.inv_currency,
            "total_minor": int(row.inv_total),
            "due_at": row.inv_due.isoformat() if row.inv_due else None,
        }
        if row.invoice_id
        else None
    )
    return out


def _override_dict(row: Any) -> dict[str, Any]:
    return {
        "id": str(row.id),
        "kind": row.kind,
        "key": row.key,
        "mode": row.mode,
        "value": row.value,
        "reason": row.reason,
        "expires_at": row.expires_at.isoformat() if row.expires_at else None,
        "created_at": row.created_at.isoformat(),
        "revoked_at": row.revoked_at.isoformat() if row.revoked_at else None,
        "status": row.status,
        "invoice_id": str(row.invoice_id) if row.invoice_id else None,
        "activation_mode": row.activation_mode,
    }


OVERRIDE_COLUMNS = (
    "id, kind, key, mode, value, reason, expires_at, created_at, revoked_at,"
    " status, invoice_id, activation_mode"
)

# What the LMS enforces: active, not ended and not past its end date. An override still awaiting
# payment is deliberately NOT in this list.
_LIVE_OVERRIDES = text(
    f"SELECT {OVERRIDE_COLUMNS}"  # noqa: S608
    " FROM license_overrides WHERE organization_id = :org AND status = 'active'"
    " AND (expires_at IS NULL OR expires_at > now()) ORDER BY created_at"
)


def live_overrides(session: Session, org_id: UUID) -> list[dict[str, Any]]:
    return [_override_dict(r) for r in session.execute(_LIVE_OVERRIDES, {"org": org_id})]


def license_snapshot_block(session: Session, org_id: UUID, state: str) -> dict[str, Any] | None:
    """The `license` block of the LMS snapshot, or None when the organization has no license."""
    row = session.execute(
        text("SELECT status, key_version FROM licenses WHERE organization_id = :org"),
        {"org": org_id},
    ).first()
    if row is None:
        return None
    return {
        "status": row.status,
        "key_version": row.key_version,
        "state": state,
        "display_status": license_status(license_status=row.status, lifecycle_state=state),
    }


# --------------------------------------------------------------------------- events
def log_event(
    session: Session,
    org_id: UUID,
    event_type: str,
    *,
    actor_id: UUID | None,
    from_plan: str | None = None,
    to_plan: str | None = None,
    before: dict[str, Any] | None = None,
    after: dict[str, Any] | None = None,
    reason: str | None = None,
) -> None:
    """Append to the license history. Does nothing when the organization has no license."""
    exists = session.execute(
        text("SELECT 1 FROM licenses WHERE organization_id = :org"), {"org": org_id}
    ).first()
    if exists is None:
        return
    session.execute(
        text(
            "INSERT INTO license_events (organization_id, event_type, actor_user_id, from_plan_code,"
            " to_plan_code, before_values, after_values, reason)"
            " VALUES (:org, :type, :actor, :frm, :to, CAST(:before AS jsonb), CAST(:after AS jsonb), :reason)"
        ),
        {
            "org": org_id,
            "type": event_type,
            "actor": actor_id,
            "frm": from_plan,
            "to": to_plan,
            "before": json.dumps(before) if before is not None else None,
            "after": json.dumps(after) if after is not None else None,
            "reason": reason,
        },
    )


def _audit(
    session: Session,
    actor: PlatformActor | None,
    action: str,
    org_id: UUID,
    *,
    request_id: str | None = None,
    ip: str | None = None,
    after: dict[str, Any] | None = None,
    reason: str | None = None,
) -> None:
    write_audit_event(
        session,
        AuditEvent(
            action=action,
            resource_type="license",
            resource_id=org_id,
            organization_id=org_id,
            actor_user_id=actor.user_id if actor else None,
            request_id=request_id,
            ip_address=ip,
            after_values=after,
            reason=reason,
        ),
    )


# --------------------------------------------------------------------------- issuing
def _resolve_prefix(org_id: UUID, org_code: str | None) -> str:
    if org_code:
        return org_prefix(org_code)
    try:  # rare (a first plan only); a failure falls back to the generic tag, never blocks the plan
        lms = lms_client.get_organization(org_id)
        return org_prefix(lms.get("code") or str(lms.get("slug") or "").upper())
    except Exception:
        logger.warning("could not read the organization code for a license key", exc_info=True)
        return DEFAULT_ORG_PREFIX


def ensure_license(
    session: Session,
    org_id: UUID,
    *,
    actor_id: UUID | None,
    reason: str,
    org_code: str | None = None,
) -> dict[str, Any]:
    """The organization's license, created if it has none. Idempotent: the key is issued once.

    `reason` is `org_created_with_plan`, `first_plan_assigned` or `backfill`.
    Returns `{"license_key": ..., "created": bool}`."""
    existing = session.execute(
        text("SELECT license_key FROM licenses WHERE organization_id = :org"), {"org": org_id}
    ).first()
    if existing is not None:
        return {"license_key": existing.license_key, "created": False}
    prefix = _resolve_prefix(org_id, org_code)
    for _ in range(MAX_KEY_TRIES):
        key = generate_key(prefix)
        try:
            with session.begin_nested():  # a unique clash rolls back only this insert
                session.execute(
                    text(
                        "INSERT INTO licenses (organization_id, license_key, issued_reason, issued_by)"
                        " VALUES (:org, :key, :reason, :actor)"
                    ),
                    {"org": org_id, "key": key, "reason": reason, "actor": actor_id},
                )
        except IntegrityError:
            raced = session.execute(
                text("SELECT license_key FROM licenses WHERE organization_id = :org"),
                {"org": org_id},
            ).first()
            if raced is not None:  # another request issued it first: same key, not an error
                return {"license_key": raced.license_key, "created": False}
            continue
        log_event(
            session,
            org_id,
            "created",
            actor_id=actor_id,
            after={"issued_reason": reason},
            reason=reason,
        )
        return {"license_key": key, "created": True}
    raise AppError(500, "LICENSE_KEY_FAILED", "Could not issue a unique license key")


def record_plan_change(
    session: Session,
    org_id: UUID,
    *,
    outcome: str,
    previous_plan: str | None,
    new_plan_id: UUID,
    actor_id: UUID | None,
) -> None:
    """Log a plan move as upgraded / downgraded (by price, then by student limit) on the SAME key."""
    if outcome != "changed" or previous_plan is None:
        return
    new = session.execute(
        text(
            "SELECT p.code, p.price_minor,"
            " (SELECT value FROM plan_limits WHERE plan_id = p.id AND limit_key = 'max_students') AS students"
            " FROM plans p WHERE p.id = :id"
        ),
        {"id": new_plan_id},
    ).one()
    old = session.execute(
        text(
            "SELECT p.price_minor,"
            " (SELECT value FROM plan_limits WHERE plan_id = p.id AND limit_key = 'max_students') AS students"
            " FROM plans p WHERE p.code = :c"
        ),
        {"c": previous_plan},
    ).first()
    kind = "plan_changed"
    if old is not None:
        if new.price_minor != old.price_minor:
            kind = "upgraded" if new.price_minor > old.price_minor else "downgraded"
        elif new.students != old.students:
            # NULL = unlimited, which is the larger plan.
            new_s = float("inf") if new.students is None else new.students
            old_s = float("inf") if old.students is None else old.students
            kind = "upgraded" if new_s > old_s else "downgraded"
    log_event(session, org_id, kind, actor_id=actor_id, from_plan=previous_plan, to_plan=new.code)


# --------------------------------------------------------------------------- reading
_LICENSE_ROW = text(
    "SELECT l.organization_id, l.license_key, l.status, l.key_version, l.domain_binding,"
    " l.issued_reason, l.issued_at, l.suspended_at, l.suspend_reason"
    " FROM licenses l WHERE l.organization_id = :org"
)


def _require(session: Session, org_id: UUID) -> Any:
    row = session.execute(_LICENSE_ROW, {"org": org_id}).first()
    if row is None:
        raise AppError(404, "LICENSE_NOT_FOUND", "This organization has no license")
    return row


def _plan_block(org_id: UUID) -> dict[str, Any] | None:
    return lifecycle.get_subscription(org_id)


def effective_limits(session: Session, org_id: UUID) -> list[dict[str, Any]]:
    """Per limit: the plan value, the overridden (effective) value and the override that applies."""
    sub = session.execute(
        text("SELECT plan_id FROM subscriptions WHERE organization_id = :org"), {"org": org_id}
    ).first()
    if sub is None:
        return []
    defs = session.execute(
        text(
            "SELECT d.key, d.name, d.unit, pl.value FROM limit_definitions d"
            " LEFT JOIN plan_limits pl ON pl.limit_key = d.key AND pl.plan_id = :plan"
            " ORDER BY d.sort_order, d.key"
        ),
        {"plan": sub.plan_id},
    ).all()
    base = {d.key: d.value for d in defs}
    overrides = [o for o in live_overrides(session, org_id) if o["kind"] == "limit"]
    effective, _, _ = apply_overrides(base, {}, overrides)
    return [
        {
            "key": d.key,
            "name": d.name,
            "unit": d.unit,
            "plan_value": d.value,
            "value": effective[d.key],
            "overridden": effective[d.key] != d.value,
        }
        for d in defs
    ]


def effective_modules(session: Session, org_id: UUID) -> list[dict[str, Any]]:
    sub = session.execute(
        text("SELECT plan_id FROM subscriptions WHERE organization_id = :org"), {"org": org_id}
    ).first()
    if sub is None:
        return []
    rows = session.execute(
        text(
            "SELECT f.key, f.name, f.status, COALESCE(pf.included, false) AS included,"
            " COALESCE(pf.staff_after_grace, 'view_only') AS staff,"
            " COALESCE(pf.student_after_grace, 'view_only') AS student"
            " FROM features f LEFT JOIN plan_features pf ON pf.feature_key = f.key AND pf.plan_id = :plan"
            " ORDER BY f.sort_order, f.key"
        ),
        {"plan": sub.plan_id},
    ).all()
    enabled = {o["key"] for o in live_overrides(session, org_id) if o["kind"] == "feature"}
    return [
        {
            "key": r.key,
            "name": r.name,
            "coming_soon": r.status == "coming_soon",
            "included": bool(r.included) or r.key in enabled,
            "by_override": (not r.included) and r.key in enabled,
            "staff_after_grace": r.staff,
            "student_after_grace": r.student,
        }
        for r in rows
    ]


def get_license(org_id: UUID) -> dict[str, Any]:
    with platform_session() as session:
        row = _require(session, org_id)
        overrides = [
            _listed_override(r)
            for r in session.execute(
                text(
                    "SELECT o.id, o.kind, o.key, o.mode, o.value, o.reason, o.expires_at, o.created_at,"
                    " o.revoked_at, o.status, o.invoice_id, o.activation_mode, o.revoke_reason,"
                    " i.number AS inv_number, i.status AS inv_status, i.currency AS inv_currency,"
                    " i.total_minor AS inv_total, i.due_at AS inv_due,"
                    " (i.status = 'issued' AND i.due_at < now()) AS inv_overdue"
                    " FROM license_overrides o LEFT JOIN invoices i ON i.id = o.invoice_id"
                    " WHERE o.organization_id = :org AND (o.status IN ('active', 'awaiting_payment')"
                    " OR (o.status = 'revoked' AND o.revoke_reason = 'unpaid_overdue'))"
                    " ORDER BY o.created_at DESC"
                ),
                {"org": org_id},
            )
        ]
        limits = effective_limits(session, org_id)
        modules = effective_modules(session, org_id)
    sub = _plan_block(org_id)
    state = sub["state"] if sub else None
    return {
        "organization_id": str(org_id),
        "license_key": row.license_key,
        "key_version": row.key_version,
        "status": license_status(license_status=row.status, lifecycle_state=state),
        "license_status": row.status,
        "issued_reason": row.issued_reason,
        "issued_at": row.issued_at.isoformat(),
        "suspended_at": row.suspended_at.isoformat() if row.suspended_at else None,
        "suspend_reason": row.suspend_reason,
        "domain_binding": row.domain_binding,
        "plan": {
            "plan_code": sub["plan_code"],
            "plan_name": sub["plan_name"],
            "term_start": sub["term_start"],
            "term_end": sub["term_end"],
            "grace_seconds": sub["effective_grace_seconds"],
            "grace_ends_at": sub["grace_ends_at"],
            "subscription_status": sub["status"],
            "state": sub["state"],
            "server_time": sub["server_time"],
        }
        if sub
        else None,
        "overrides": overrides,
        "limits": limits,
        "modules": modules,
    }


def get_usage(org_id: UUID) -> dict[str, Any]:
    """Effective limits against live usage (counts from the LMS). Unavailable when the LMS is down."""
    with platform_session() as session:
        _require(session, org_id)
        limits = effective_limits(session, org_id)
    rows = [
        {"key": item["key"], "name": item["name"], "unit": item["unit"], "value": item["value"]}
        for item in limits
    ]
    usage = overview._usage(org_id, rows)
    plan_values = {item["key"]: item["plan_value"] for item in limits}
    for item in usage["items"]:
        item["plan_value"] = plan_values.get(item["key"])
    return usage


def list_licenses(
    *,
    status: str | None,
    plan: str | None,
    expiring_days: int | None,
    search: str | None,
    page: int,
    page_size: int,
) -> dict[str, Any]:
    """ONLY organizations that have a license row. Organization names come from the LMS."""
    with platform_session() as session:
        default = lifecycle.default_grace_seconds(session)
        rows = session.execute(
            text(
                "SELECT l.organization_id, l.license_key, l.status AS license_status, l.issued_at,"  # noqa: S608
                " p.code AS plan_code, p.name AS plan_name, s.term_end, s.status AS sub_status,"
                f" {lifecycle.STATE_SQL} AS state,"
                " s.term_end + make_interval(secs => COALESCE(s.grace_seconds, :default_grace)) AS grace_end"
                " FROM licenses l JOIN subscriptions s ON s.organization_id = l.organization_id"
                " JOIN plans p ON p.id = s.plan_id ORDER BY l.issued_at DESC"
            ),
            {"default_grace": default},
        ).all()
    items: list[dict[str, Any]] = []
    now = datetime.now(UTC)
    for r in rows:
        shown = license_status(license_status=r.license_status, lifecycle_state=r.state)
        if status and shown != status:
            continue
        if plan and r.plan_code != plan:
            continue
        if expiring_days is not None and not (
            r.term_end is not None and now <= r.term_end <= now + timedelta(days=expiring_days)
        ):
            continue
        items.append(
            {
                "organization_id": str(r.organization_id),
                "license_key": r.license_key,
                "license_key_masked": mask_key(r.license_key),
                "status": shown,
                "plan_code": r.plan_code,
                "plan_name": r.plan_name,
                "term_end": r.term_end.isoformat() if r.term_end else None,
                "grace_end": r.grace_end.isoformat() if r.grace_end else None,
                # Whole days until the plan ends (negative once past); drives the list's alert badge.
                "days_left": (None if r.term_end is None else (r.term_end - now).days),
                "issued_at": r.issued_at.isoformat(),
            }
        )
    names = _names({i["organization_id"] for i in items})
    for i in items:
        i["organization_name"] = names.get(i["organization_id"])
    if search:
        needle = search.strip().lower()
        items = [
            i
            for i in items
            if needle in (i["organization_name"] or "").lower()
            or needle in i["license_key"].lower()
        ]
    total = len(items)
    start = (page - 1) * page_size
    return {
        "items": items[start : start + page_size],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


def _names(ids: set[str]) -> dict[str, str]:
    if not ids:
        return {}
    names: dict[str, str] = {}
    ordered = sorted(ids)
    for start in range(0, len(ordered), 100):  # the LMS page size limit
        try:
            page = lms_client.list_organizations(
                q=None,
                status=None,
                page=1,
                page_size=100,
                ids=",".join(ordered[start : start + 100]),
            )
        except AppError:
            return names
        names.update({str(o["id"]): str(o["name"]) for o in page.get("items", [])})
    return names


def list_events(org_id: UUID, *, limit: int = 200) -> list[dict[str, Any]]:
    with platform_session() as session:
        _require(session, org_id)
        rows = session.execute(
            text(
                "SELECT id, event_type, actor_user_id, from_plan_code, to_plan_code, before_values,"
                " after_values, reason, created_at FROM license_events WHERE organization_id = :org"
                " ORDER BY created_at DESC LIMIT :n"
            ),
            {"org": org_id, "n": limit},
        ).all()
    return [
        {
            "id": str(r.id),
            "event_type": r.event_type,
            "system": r.actor_user_id is None,
            "actor_user_id": str(r.actor_user_id) if r.actor_user_id else None,
            "from_plan_code": r.from_plan_code,
            "to_plan_code": r.to_plan_code,
            "before": r.before_values,
            "after": r.after_values,
            "reason": r.reason,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


# --------------------------------------------------------------------------- actions
def _locked(session: Session, org_id: UUID) -> Any:
    row = session.execute(
        text(
            "SELECT organization_id, license_key, status, key_version, domain_binding"
            " FROM licenses WHERE organization_id = :org FOR UPDATE"
        ),
        {"org": org_id},
    ).first()
    if row is None:
        raise AppError(404, "LICENSE_NOT_FOUND", "This organization has no license")
    return row


def _finish(org_id: UUID) -> dict[str, Any]:
    pushed = True
    try:
        entitlements.push_organization(org_id)
    except AppError:
        logger.warning("entitlement push failed after a license change")
        pushed = False
    detail = get_license(org_id)
    detail["entitlements_pushed"] = pushed
    return detail


def suspend(
    actor: PlatformActor, org_id: UUID, *, reason: str, request_id: str | None, ip: str | None
) -> dict[str, Any]:
    """Staff (5173) become read-only; students (5174) keep viewing and learning."""
    with platform_session() as session:
        row = _locked(session, org_id)
        if row.status == "suspended":
            raise AppError(409, "LICENSE_ALREADY_SUSPENDED", "This license is already suspended")
        session.execute(
            text(
                "UPDATE licenses SET status = 'suspended', suspended_at = now(), suspended_by = :a,"
                " suspend_reason = :r WHERE organization_id = :org"
            ),
            {"a": actor.user_id, "r": reason, "org": org_id},
        )
        log_event(
            session,
            org_id,
            "suspended",
            actor_id=actor.user_id,
            before={"status": "active"},
            after={"status": "suspended"},
            reason=reason,
        )
        _audit(
            session,
            actor,
            "license.suspended",
            org_id,
            request_id=request_id,
            ip=ip,
            after={"status": "suspended"},
            reason=reason,
        )
    return _finish(org_id)


def reactivate(
    actor: PlatformActor, org_id: UUID, *, reason: str, request_id: str | None, ip: str | None
) -> dict[str, Any]:
    with platform_session() as session:
        row = _locked(session, org_id)
        if row.status != "suspended":
            raise AppError(409, "LICENSE_NOT_SUSPENDED", "This license is not suspended")
        session.execute(
            text(
                "UPDATE licenses SET status = 'active', suspended_at = NULL, suspended_by = NULL,"
                " suspend_reason = NULL WHERE organization_id = :org"
            ),
            {"org": org_id},
        )
        log_event(
            session,
            org_id,
            "reactivated",
            actor_id=actor.user_id,
            before={"status": "suspended"},
            after={"status": "active"},
            reason=reason,
        )
        _audit(
            session,
            actor,
            "license.reactivated",
            org_id,
            request_id=request_id,
            ip=ip,
            after={"status": "active"},
            reason=reason,
        )
    return _finish(org_id)


def regenerate_key(
    actor: PlatformActor, org_id: UUID, *, reason: str, request_id: str | None, ip: str | None
) -> dict[str, Any]:
    """Replace the key (only if it is compromised). The old key is retired and every license file
    exported before this is no longer valid (it carries the old `key_version`)."""
    with platform_session() as session:
        row = _locked(session, org_id)
        prefix = row.license_key.split("-")[1]
        for _ in range(MAX_KEY_TRIES):
            new_key = generate_key(prefix)
            if new_key == row.license_key:
                continue
            try:
                with session.begin_nested():
                    session.execute(
                        text(
                            "INSERT INTO license_key_history (license_key, organization_id, key_version, retired_by)"
                            " VALUES (:old, :org, :v, :a)"
                        ),
                        {
                            "old": row.license_key,
                            "org": org_id,
                            "v": row.key_version,
                            "a": actor.user_id,
                        },
                    )
                    session.execute(
                        text(
                            "UPDATE licenses SET license_key = :new, key_version = key_version + 1"
                            " WHERE organization_id = :org"
                        ),
                        {"new": new_key, "org": org_id},
                    )
            except IntegrityError:
                continue
            break
        else:
            raise AppError(500, "LICENSE_KEY_FAILED", "Could not issue a unique license key")
        log_event(
            session,
            org_id,
            "key_regenerated",
            actor_id=actor.user_id,
            before={"key_version": row.key_version},
            after={"key_version": row.key_version + 1},
            reason=reason,
        )
        _audit(
            session,
            actor,
            "license.key_regenerated",
            org_id,
            request_id=request_id,
            ip=ip,
            after={"key_version": row.key_version + 1},
            reason=reason,
        )
    return _finish(org_id)


def _validate_override(session: Session, kind: str, key: str, mode: str, value: int | None) -> None:
    if mode not in OVERRIDE_MODES.get(kind, ()):
        raise AppError(
            422,
            "INVALID_OVERRIDE",
            "That override type does not apply here",
            [{"field": "mode", "message": "Not allowed for this kind"}],
        )
    table, col = ("limit_definitions", "key") if kind == "limit" else ("features", "key")
    found = session.execute(text(f"SELECT 1 FROM {table} WHERE {col} = :k"), {"k": key}).first()  # noqa: S608
    if found is None:
        raise AppError(
            422,
            "INVALID_OVERRIDE",
            "Unknown limit or module",
            [{"field": "key", "message": "Unknown"}],
        )
    if mode in ("add", "set") and (value is None or value < 0 or value > 10_000_000_000):
        raise AppError(
            422,
            "INVALID_OVERRIDE",
            "Enter a number of 0 or more",
            [{"field": "value", "message": "Out of range"}],
        )
    if mode in ("unlimited", "enable") and value is not None:
        raise AppError(
            422,
            "INVALID_OVERRIDE",
            "This override takes no value",
            [{"field": "value", "message": "Not allowed"}],
        )


def add_override(
    actor: PlatformActor,
    org_id: UUID,
    *,
    kind: str,
    key: str,
    mode: str,
    value: int | None,
    reason: str,
    expires_at: datetime | None,
    request_id: str | None,
    ip: str | None,
    amount_minor: int | None = None,
    activation_mode: str | None = None,
    due_days: int | None = None,
    description: str | None = None,
    apply_tax: bool | None = None,
) -> dict[str, Any]:
    """Add (or replace) the override for one limit or module. The replaced one is revoked, never edited.

    With `amount_minor` (only for a limit `add` or a module `enable`) an invoice is issued to the
    institution first and the override is tied to it: `hold_until_paid` keeps it `awaiting_payment`
    (not enforced) until the invoice is paid, `immediate` activates it now and the invoice keeps its
    normal due date."""
    if expires_at is not None and expires_at <= datetime.now(UTC):
        raise AppError(
            422,
            "INVALID_OVERRIDE",
            "The end date must be in the future",
            [{"field": "expires_at", "message": "In the past"}],
        )
    billed = _check_billing_args(
        kind, mode, amount_minor, activation_mode, due_days, description, apply_tax
    )
    invoice: dict[str, Any] | None = None
    if billed:
        invoice = _issue_override_invoice(
            actor,
            org_id,
            kind=kind,
            key=key,
            mode=mode,
            value=value,
            reason=reason,
            amount_minor=int(amount_minor or 0),
            due_days=int(due_days or DEFAULT_OVERRIDE_DUE_DAYS),
            description=description,
            apply_tax=apply_tax is not False,
            request_id=request_id,
            ip=ip,
        )
    try:
        detail = _save_override(
            actor,
            org_id,
            kind=kind,
            key=key,
            mode=mode,
            value=value,
            reason=reason,
            expires_at=expires_at,
            request_id=request_id,
            ip=ip,
            invoice=invoice,
            activation_mode=activation_mode,
        )
    except Exception:
        if invoice is not None:  # never leave an issued invoice for an override that was not saved
            _void_quietly(actor, invoice["id"], request_id, ip)
        raise
    if invoice is not None:
        detail["invoice"] = {
            k: invoice.get(k) for k in ("id", "number", "currency", "total_minor", "due_at")
        }
        _notify_invoice(invoice)
    return detail


DEFAULT_OVERRIDE_DUE_DAYS = 14
MAX_OVERRIDE_DUE_DAYS = 365
MAX_OVERRIDE_AMOUNT_MINOR = 1_000_000_000
ACTIVATION_MODES = ("hold_until_paid", "immediate")


def _check_billing_args(
    kind: str,
    mode: str,
    amount_minor: int | None,
    activation_mode: str | None,
    due_days: int | None,
    description: str | None,
    apply_tax: bool | None = None,
) -> bool:
    """True when the request is billed. Billing options without an amount are refused, not ignored."""
    if amount_minor is None:
        if (
            activation_mode is not None
            or due_days is not None
            or description is not None
            or apply_tax is not None
        ):
            raise AppError(
                422,
                "INVALID_BILLING",
                "Enter an amount to bill, or remove the billing options",
                [{"field": "amount", "message": "Required"}],
            )
        return False
    if (kind, mode) not in (("limit", "add"), ("feature", "enable")):
        raise AppError(
            422,
            "INVALID_BILLING",
            "Only extra capacity and add-on modules can be billed",
            [{"field": "amount", "message": "Not allowed for this override"}],
        )
    if not 0 < amount_minor <= MAX_OVERRIDE_AMOUNT_MINOR:
        raise AppError(
            422,
            "INVALID_BILLING",
            "The amount must be more than zero",
            [{"field": "amount", "message": "Out of range"}],
        )
    if activation_mode not in ACTIVATION_MODES:
        raise AppError(
            422,
            "INVALID_BILLING",
            "Choose when the extra applies: after payment or immediately",
            [{"field": "activation_mode", "message": "Required"}],
        )
    if due_days is not None and not 1 <= due_days <= MAX_OVERRIDE_DUE_DAYS:
        raise AppError(
            422,
            "INVALID_BILLING",
            f"The payment term must be between 1 and {MAX_OVERRIDE_DUE_DAYS} days",
            [{"field": "due_days", "message": "Out of range"}],
        )
    if description is not None and not 0 < len(description.strip()) <= 200:
        raise AppError(
            422,
            "INVALID_BILLING",
            "The invoice line must be 1 to 200 characters",
            [{"field": "description", "message": "Invalid length"}],
        )
    return True


def _issue_override_invoice(
    actor: PlatformActor,
    org_id: UUID,
    *,
    kind: str,
    key: str,
    mode: str,
    value: int | None,
    reason: str,
    amount_minor: int,
    due_days: int,
    description: str | None,
    apply_tax: bool,
    request_id: str | None,
    ip: str | None,
) -> dict[str, Any]:
    """Validate the override, then issue its invoice (tax-exclusive amount; taxes as configured)."""
    from app.platform_admin import billing  # local: keeps the import graph acyclic

    with platform_session() as session:
        _locked(session, org_id)
        _validate_override(session, kind, key, mode, value)
        label = _check_billable(session, org_id, kind, key, value)
    return billing.create_invoice(
        actor,
        org_id,
        plan_id=None,
        lines=[
            {
                "description": (description or "").strip() or label,
                "quantity": 1,
                "unit_minor": amount_minor,
            }
        ],
        taxes=None if apply_tax else [],  # None = the default taxes; [] = no tax on this invoice
        bill_to=None,
        notes=reason,
        currency=None,
        period_start=None,
        period_end=None,
        issue=True,
        request_ip=ip,
        correlation_id=request_id,
        notify=False,
        due_days=due_days,
    )


def _check_billable(session: Session, org_id: UUID, kind: str, key: str, value: int | None) -> str:
    """Refuse a purchase that would buy nothing; return the default invoice line."""
    if kind == "limit":
        d = session.execute(
            text("SELECT name, unit FROM limit_definitions WHERE key = :k"), {"k": key}
        ).one()
        unlimited = session.execute(
            text(
                "SELECT (SELECT pl.value IS NULL FROM subscriptions s JOIN plan_limits pl"
                " ON pl.plan_id = s.plan_id WHERE s.organization_id = :org AND pl.limit_key = :k)"
                " OR EXISTS (SELECT 1 FROM license_overrides WHERE organization_id = :org"
                " AND kind = 'limit' AND key = :k AND mode = 'unlimited' AND status = 'active')"
            ),
            {"org": org_id, "k": key},
        ).scalar_one()
        if unlimited:
            raise AppError(409, "OVERRIDE_NOT_NEEDED", "This limit is already unlimited")
        unit = "" if d.unit == "count" else f" {d.unit}"
        return f"Extra capacity: +{int(value or 0):,}{unit} ({d.name})"
    f = session.execute(text("SELECT name FROM features WHERE key = :k"), {"k": key}).one()
    covered = session.execute(
        text(
            "SELECT EXISTS (SELECT 1 FROM subscriptions s JOIN plan_features pf ON pf.plan_id = s.plan_id"
            " WHERE s.organization_id = :org AND pf.feature_key = :k AND pf.included)"
            " OR EXISTS (SELECT 1 FROM license_overrides WHERE organization_id = :org AND kind = 'feature'"
            " AND key = :k AND status IN ('active', 'awaiting_payment'))"
        ),
        {"org": org_id, "k": key},
    ).scalar_one()
    if covered:
        raise AppError(
            409,
            "OVERRIDE_NOT_NEEDED",
            "This module is already in the plan, enabled, or waiting for payment",
        )
    return f"Add-on module: {f.name}"


def _void_quietly(
    actor: PlatformActor, invoice_id: str, request_id: str | None, ip: str | None
) -> None:
    from app.platform_admin import billing

    try:
        billing.void_invoice(
            actor,
            UUID(str(invoice_id)),
            reason="The license override could not be saved",
            request_ip=ip,
            correlation_id=request_id,
        )
    except Exception:  # the original error is the one to report
        logger.warning("could not void the invoice of an unsaved override", exc_info=True)


def _notify_invoice(invoice: dict[str, Any]) -> None:
    """Tell the institution's admins. A mail problem never undoes the override or the invoice."""
    from app.platform_admin import billing

    try:
        billing._notify(invoice, "issued")
    except Exception:
        logger.warning("could not send the override invoice notice", exc_info=True)


def _save_override(
    actor: PlatformActor,
    org_id: UUID,
    *,
    kind: str,
    key: str,
    mode: str,
    value: int | None,
    reason: str,
    expires_at: datetime | None,
    request_id: str | None,
    ip: str | None,
    invoice: dict[str, Any] | None,
    activation_mode: str | None,
) -> dict[str, Any]:
    status = "active" if invoice is None or activation_mode == "immediate" else "awaiting_payment"
    with platform_session() as session:
        _locked(session, org_id)
        _validate_override(session, kind, key, mode, value)
        if kind == "limit" and mode == "add":
            base = session.execute(
                text(
                    "SELECT pl.value FROM subscriptions s JOIN plan_limits pl ON pl.plan_id = s.plan_id"
                    " WHERE s.organization_id = :org AND pl.limit_key = :k"
                ),
                {"org": org_id, "k": key},
            ).first()
            if base is not None and base.value is None:
                raise AppError(
                    409, "OVERRIDE_NOT_NEEDED", "This limit is already unlimited on the plan"
                )
        # `add` stacks on whatever is already live. `set`, `unlimited` and `enable` replace the live
        # overrides of the same limit/module, except ones the institution paid for (they have an
        # invoice): those end only when someone revokes them on purpose.
        replaced: list[Any] = []
        if mode != "add":
            replaced = list(
                session.execute(
                    text(
                        "UPDATE license_overrides SET status = 'revoked', revoked_at = now(),"
                        " revoked_by = :a, revoke_reason = 'replaced'"
                        " WHERE organization_id = :org AND kind = :kind AND key = :key"
                        " AND status IN ('active', 'awaiting_payment') AND invoice_id IS NULL"
                        " RETURNING mode, value"
                    ),
                    {"a": actor.user_id, "org": org_id, "kind": kind, "key": key},
                )
            )
        try:
            with session.begin_nested():
                session.execute(
                    text(
                        "INSERT INTO license_overrides (organization_id, kind, key, mode, value, reason,"
                        " expires_at, created_by, status, invoice_id, activation_mode)"
                        " VALUES (:org, :kind, :key, :mode, :value, :reason, :exp, :a, :status, :inv, :am)"
                    ),
                    {
                        "org": org_id,
                        "kind": kind,
                        "key": key,
                        "mode": mode,
                        "value": value,
                        "reason": reason,
                        "exp": expires_at,
                        "a": actor.user_id,
                        "status": status,
                        "inv": UUID(str(invoice["id"])) if invoice else None,
                        "am": activation_mode if invoice else None,
                    },
                )
        except IntegrityError:
            raise AppError(
                409,
                "OVERRIDE_PAID_EXISTS",
                "A paid override already covers this. Revoke it first to replace it.",
            ) from None
        if len(replaced) == 1:
            before: dict[str, Any] | None = {"mode": replaced[0].mode, "value": replaced[0].value}
        elif replaced:
            before = {"replaced": [{"mode": r.mode, "value": r.value} for r in replaced]}
        else:
            before = None
        after: dict[str, Any] = {
            "kind": kind,
            "key": key,
            "mode": mode,
            "value": value,
            "expires_at": expires_at.isoformat() if expires_at else None,
        }
        if invoice is not None:
            after |= {
                "status": status,
                "activation_mode": activation_mode,
                "invoice_number": invoice.get("number"),
                "invoice_total_minor": invoice.get("total_minor"),
                "currency": invoice.get("currency"),
                "due_at": invoice.get("due_at"),
            }
        log_event(
            session,
            org_id,
            "override_added" if invoice is None else "override_billed",
            actor_id=actor.user_id,
            before=before,
            after=after,
            reason=reason,
        )
        _audit(
            session,
            actor,
            "license.override_added" if invoice is None else "license.override_billed",
            org_id,
            request_id=request_id,
            ip=ip,
            reason=reason,
        )
    return _finish(org_id)


def revoke_override(
    actor: PlatformActor, org_id: UUID, override_id: UUID, *, request_id: str | None, ip: str | None
) -> dict[str, Any]:
    with platform_session() as session:
        _locked(session, org_id)
        row = session.execute(
            text(
                "UPDATE license_overrides SET status = 'revoked', revoked_at = now(), revoked_by = :a,"
                " revoke_reason = 'manual'"
                " WHERE id = :id AND organization_id = :org AND status IN ('active', 'awaiting_payment')"
                " RETURNING kind, key, mode, value"
            ),
            {"a": actor.user_id, "id": override_id, "org": org_id},
        ).first()
        if row is None:
            raise AppError(
                404, "OVERRIDE_NOT_FOUND", "That override does not exist or was already revoked"
            )
        log_event(
            session,
            org_id,
            "override_revoked",
            actor_id=actor.user_id,
            before={"kind": row.kind, "key": row.key, "mode": row.mode, "value": row.value},
        )
        _audit(session, actor, "license.override_revoked", org_id, request_id=request_id, ip=ip)
    return _finish(org_id)


# --------------------------------------------------------------------------- payment hooks
def _push_orgs(org_ids: set[UUID], why: str) -> None:
    for org_id in org_ids:
        try:
            entitlements.push_organization(org_id)
        except AppError:
            logger.warning("entitlement push failed after %s", why)


def _ov_values(row: Any) -> dict[str, Any]:
    return {"kind": row.kind, "key": row.key, "mode": row.mode, "value": row.value}


def activate_paid(invoice_id: UUID | None = None, *, actor: PlatformActor | None = None) -> int:
    """Switch on the held overrides whose invoice is paid (one invoice, or all when None).

    Idempotent: only `awaiting_payment` rows move, so a replayed payment or the safety-net sweep
    does nothing the second time. Each organization is pushed once."""
    with platform_session() as session:
        rows = session.execute(
            text(
                "UPDATE license_overrides o SET status = 'active' FROM invoices i"
                " WHERE o.invoice_id = i.id AND o.status = 'awaiting_payment' AND i.status = 'paid'"
                " AND (CAST(:inv AS uuid) IS NULL OR o.invoice_id = CAST(:inv AS uuid))"
                " RETURNING o.organization_id, o.kind, o.key, o.mode, o.value, o.invoice_id"
            ),
            {"inv": invoice_id},
        ).all()
        for row in rows:
            log_event(
                session,
                row.organization_id,
                "override_activated",
                actor_id=actor.user_id if actor else None,
                after=_ov_values(row),
                reason="Invoice paid",
            )
    _push_orgs({r.organization_id for r in rows}, "an override was activated")
    return len(rows)


def hold_again(invoice_id: UUID, *, actor: PlatformActor | None = None) -> int:
    """A payment was reversed: a hold-until-paid override that went live on it waits again.

    An `immediate` override is left alone; the overdue rule decides its fate."""
    with platform_session() as session:
        rows = session.execute(
            text(
                "UPDATE license_overrides SET status = 'awaiting_payment'"
                " WHERE invoice_id = :inv AND status = 'active' AND activation_mode = 'hold_until_paid'"
                " RETURNING organization_id, kind, key, mode, value"
            ),
            {"inv": invoice_id},
        ).all()
        for row in rows:
            log_event(
                session,
                row.organization_id,
                "override_held",
                actor_id=actor.user_id if actor else None,
                before=_ov_values(row),
                reason="Payment reversed",
            )
    _push_orgs({r.organization_id for r in rows}, "an override went back on hold")
    return len(rows)


def revoke_for_void(invoice_id: UUID, *, actor: PlatformActor | None = None) -> int:
    """The invoice was voided, so the override bought with it ends (waiting or live)."""
    with platform_session() as session:
        rows = session.execute(
            text(
                "UPDATE license_overrides SET status = 'revoked', revoked_at = now(),"
                " revoked_by = :a, revoke_reason = 'invoice_void'"
                " WHERE invoice_id = :inv AND status IN ('active', 'awaiting_payment')"
                " RETURNING organization_id, kind, key, mode, value"
            ),
            {"inv": invoice_id, "a": actor.user_id if actor else None},
        ).all()
        for row in rows:
            log_event(
                session,
                row.organization_id,
                "override_revoked",
                actor_id=actor.user_id if actor else None,
                before=_ov_values(row),
                reason="Invoice voided",
            )
    _push_orgs({r.organization_id for r in rows}, "an override was revoked with its invoice")
    return len(rows)


def revoke_unpaid_overdue() -> int:
    """End the `immediate` overrides whose invoice passed its due time unpaid.

    Exactly at the due time, no grace. Only the extra cap is removed: nothing the institution
    already created is deleted, further additions are simply refused by the LMS at the plan value.
    A late payment does NOT bring the override back; a Super Admin re-applies it on purpose."""
    with platform_session() as session:
        ids = [
            r.id
            for r in session.execute(
                text(
                    "SELECT o.id FROM license_overrides o JOIN invoices i ON i.id = o.invoice_id"
                    " WHERE o.status = 'active' AND o.activation_mode = 'immediate'"
                    " AND i.status = 'issued' AND i.due_at < now()"
                    " ORDER BY o.created_at LIMIT 200 FOR UPDATE OF o, i"
                )
            )
        ]
        if not ids:
            return 0
        rows = session.execute(
            text(
                "UPDATE license_overrides o SET status = 'revoked', revoked_at = now(),"
                " revoke_reason = 'unpaid_overdue' FROM invoices i"
                " WHERE o.invoice_id = i.id AND o.id = ANY(CAST(:ids AS uuid[]))"
                " RETURNING o.organization_id, o.kind, o.key, o.mode, o.value, o.invoice_id, i.number,"
                " i.currency, i.total_minor, i.due_at,"
                " (SELECT description FROM invoice_lines l WHERE l.invoice_id = i.id"
                "  ORDER BY l.sort_order LIMIT 1) AS line"
            ),
            {"ids": ids},
        ).all()
        for row in rows:
            log_event(
                session,
                row.organization_id,
                "override_revoked_unpaid",
                actor_id=None,
                before=_ov_values(row),
                after={"invoice_number": row.number, "due_at": row.due_at.isoformat()},
                reason="Invoice unpaid at its due date",
            )
    _push_orgs({r.organization_id for r in rows}, "an unpaid override was revoked")
    for row in rows:
        _mail_revoked(row)
    logger.info("override sweep: %d unpaid override(s) revoked", len(rows))
    return len(rows)


def _mail_revoked(row: Any) -> None:
    """Tell the institution's admins once. A mail failure never blocks anything."""
    from app.platform_admin import billing, plan_mail  # local: billing imports this module

    try:
        name, emails = billing._recipients(str(row.organization_id))
        if emails:
            plan_mail.override_revoked_unpaid(
                to=emails,
                organization=name,
                number=row.number or "",
                what=row.line or "the extra capacity added to your license",
                total=billing._money(int(row.total_minor), row.currency),
                due_at=row.due_at,
            )
    except Exception:
        logger.warning("could not send the override-revoked notice", exc_info=True)


def reapply_override(
    actor: PlatformActor, org_id: UUID, override_id: UUID, *, request_id: str | None, ip: str | None
) -> dict[str, Any]:
    """Bring back an override that was auto-revoked because its invoice was unpaid, once that
    invoice has been paid in full (a late payment never restores it by itself)."""
    with platform_session() as session:
        _locked(session, org_id)
        row = session.execute(
            text(
                "SELECT o.kind, o.key, o.mode, o.value, o.expires_at, o.status, o.revoke_reason,"
                " i.status AS invoice_status FROM license_overrides o"
                " JOIN invoices i ON i.id = o.invoice_id"
                " WHERE o.id = :id AND o.organization_id = :org FOR UPDATE OF o"
            ),
            {"id": override_id, "org": org_id},
        ).first()
        if row is None:
            raise AppError(404, "OVERRIDE_NOT_FOUND", "That override does not exist")
        if row.status != "revoked" or row.revoke_reason != "unpaid_overdue":
            raise AppError(
                409,
                "NOT_REAPPLICABLE",
                "Only an override revoked for an unpaid invoice can be re-applied",
            )
        if row.invoice_status != "paid":
            raise AppError(
                409, "INVOICE_UNPAID", "The invoice must be paid before the override is re-applied"
            )
        if row.expires_at is not None and row.expires_at <= datetime.now(UTC):
            raise AppError(409, "OVERRIDE_ENDED", "This override's end date has passed")
        try:
            with session.begin_nested():
                session.execute(
                    text(
                        "UPDATE license_overrides SET status = 'active', revoked_at = NULL,"
                        " revoked_by = NULL, revoke_reason = NULL WHERE id = :id"
                    ),
                    {"id": override_id},
                )
        except IntegrityError:
            raise AppError(
                409, "OVERRIDE_PAID_EXISTS", "A newer override for this item is already live"
            ) from None
        log_event(
            session,
            org_id,
            "override_activated",
            actor_id=actor.user_id,
            after={"kind": row.kind, "key": row.key, "mode": row.mode, "value": row.value},
            reason="Re-applied after payment",
        )
        _audit(session, actor, "license.override_reapplied", org_id, request_id=request_id, ip=ip)
    return _finish(org_id)


def sweep_overrides() -> int:
    """Background pass: end the overrides whose end date has passed and tell the LMS.

    The snapshot builder already ignores an override past its end date, but nothing pushed the
    change, so the LMS kept enforcing the old limit until the next unrelated push. Each ended row
    is marked `expired` (history keeps it) and every affected organization is pushed once.
    It also activates held overrides whose invoice is already paid (safety net if the payment hook
    failed after the payment was saved)."""
    try:
        activate_paid()
        revoke_unpaid_overdue()
    except Exception:
        logger.warning("could not settle override payments", exc_info=True)
    with platform_session() as session:
        ended = session.execute(
            text(
                "UPDATE license_overrides SET status = 'expired', revoked_at = now(),"
                " revoke_reason = 'expired'"
                " WHERE status = 'active' AND expires_at IS NOT NULL AND expires_at <= now()"
                " RETURNING organization_id, kind, key, mode, value"
            )
        ).all()
        for row in ended:
            log_event(
                session,
                row.organization_id,
                "override_expired",
                actor_id=None,
                before={"kind": row.kind, "key": row.key, "mode": row.mode, "value": row.value},
            )
    for org_id in {row.organization_id for row in ended}:
        try:
            entitlements.push_organization(org_id)
        except AppError:
            logger.warning("entitlement push failed after an override expired")
    if ended:
        logger.info("override sweep: %d override(s) expired", len(ended))
    return len(ended)


def set_domain(
    actor: PlatformActor,
    org_id: UUID,
    *,
    domain: str | None,
    request_id: str | None,
    ip: str | None,
) -> dict[str, Any]:
    host = None
    if domain:
        host = domain.strip().lower().removeprefix("https://").removeprefix("http://").rstrip("/")
        if not _valid_host(host):
            raise AppError(
                422,
                "INVALID_DOMAIN",
                "Enter a host name such as lms.example.edu",
                [{"field": "domain", "message": "Not a valid host name"}],
            )
    with platform_session() as session:
        row = _locked(session, org_id)
        try:
            with session.begin_nested():
                session.execute(
                    text("UPDATE licenses SET domain_binding = :d WHERE organization_id = :org"),
                    {"d": host, "org": org_id},
                )
        except IntegrityError:
            raise AppError(
                409, "DOMAIN_IN_USE", "Another license is already bound to that domain"
            ) from None
        log_event(
            session,
            org_id,
            "domain_bound",
            actor_id=actor.user_id,
            before={"domain": row.domain_binding},
            after={"domain": host},
        )
        _audit(session, actor, "license.domain_bound", org_id, request_id=request_id, ip=ip)
    return get_license(org_id)


def _valid_host(host: str) -> bool:
    if not host or len(host) > 253 or host.startswith(".") or "/" in host or " " in host:
        return False
    labels = host.split(".")
    return all(
        label
        and len(label) <= 63
        and not label.startswith("-")
        and not label.endswith("-")
        and all(ch.isalnum() or ch == "-" for ch in label)
        for label in labels
    )


# --------------------------------------------------------------------------- signed export
def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _pad(value: str) -> str:
    return value + "=" * (-len(value) % 4)


def _private_key() -> Ed25519PrivateKey:
    raw = get_settings().license_signing_key
    if raw is None:
        raise AppError(
            503, "LICENSE_SIGNING_UNAVAILABLE", "License signing is not configured on this server"
        )
    try:
        seed = base64.urlsafe_b64decode(
            raw.get_secret_value().strip() + "=" * (-len(raw.get_secret_value().strip()) % 4)
        )
        return Ed25519PrivateKey.from_private_bytes(seed)
    except (ValueError, TypeError):
        raise AppError(
            503, "LICENSE_SIGNING_UNAVAILABLE", "The license signing key is not valid"
        ) from None


def public_key_pem() -> str:
    return (
        _private_key()
        .public_key()
        .public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
        .decode("ascii")
    )


def sign_claims(claims: dict[str, Any]) -> str:
    """A compact JWT signed with EdDSA (Ed25519). The header names the algorithm; verifiers must
    pin it (never accept `none` or another algorithm)."""
    header = {"alg": "EdDSA", "typ": "JWT"}
    signing_input = f"{_b64(json.dumps(header, separators=(',', ':')).encode())}.{_b64(json.dumps(claims, separators=(',', ':'), default=str).encode())}"
    signature = _private_key().sign(signing_input.encode("ascii"))
    return f"{signing_input}.{_b64(signature)}"


def verify_token(
    token: str, public_key: Ed25519PublicKey, *, now: datetime | None = None
) -> dict[str, Any]:
    """Reference verifier (what an on-prem install does): signature, algorithm, nbf and exp."""
    try:
        head_b64, body_b64, sig_b64 = token.split(".")
        header = json.loads(base64.urlsafe_b64decode(_pad(head_b64)))
        if header.get("alg") != "EdDSA":
            raise ValueError("algorithm")
        public_key.verify(
            base64.urlsafe_b64decode(_pad(sig_b64)), f"{head_b64}.{body_b64}".encode("ascii")
        )
        claims: dict[str, Any] = json.loads(base64.urlsafe_b64decode(_pad(body_b64)))
    except Exception:
        raise AppError(422, "LICENSE_INVALID", "The license file is not valid") from None
    at = int((now or datetime.now(UTC)).timestamp())
    if claims.get("nbf", 0) > at or claims.get("exp", at + 1) <= at:
        raise AppError(422, "LICENSE_EXPIRED", "The license file is not valid at this time")
    return claims


def export_license(
    actor: PlatformActor, org_id: UUID, *, request_id: str | None, ip: str | None
) -> dict[str, Any]:
    """A signed license for self-hosted verification: key, plan, EFFECTIVE limits and modules, validity
    (plan end plus grace) and the domain binding. `kv` is the key version: a regenerated key
    invalidates every file exported before it."""
    detail = get_license(org_id)
    plan = detail["plan"]
    if plan is None:
        raise AppError(409, "SUBSCRIPTION_NOT_FOUND", "This organization has no plan to license")
    now = int(time.time())
    valid_until: int | None = None
    if plan["grace_ends_at"]:
        valid_until = int(datetime.fromisoformat(plan["grace_ends_at"]).timestamp())
    claims: dict[str, Any] = {
        "iss": "agnohire-console",
        "sub": detail["organization_id"],
        "key": detail["license_key"],
        "kv": detail["key_version"],
        "plan": plan["plan_code"],
        "suspended": detail["license_status"] == "suspended",
        "limits": {i["key"]: i["value"] for i in detail["limits"]},
        "modules": [m["key"] for m in detail["modules"] if m["included"]],
        "term_end": plan["term_end"],
        "iat": now,
        "nbf": now,
        "jti": str(uuid.uuid4()),
    }
    if valid_until is not None:
        claims["exp"] = valid_until
    if detail["domain_binding"]:
        claims["dom"] = detail["domain_binding"]
    token = sign_claims(claims)
    with platform_session() as session:
        log_event(
            session,
            org_id,
            "exported",
            actor_id=actor.user_id,
            after={"kv": detail["key_version"], "jti": claims["jti"]},
        )
        _audit(session, actor, "license.exported", org_id, request_id=request_id, ip=ip)
    return {"token": token, "claims": claims, "algorithm": "EdDSA"}


def events_csv(org_id: UUID) -> str:
    """The license history as CSV; cells that start like a spreadsheet formula get a leading apostrophe."""
    import csv
    import io

    from app.platform_admin.audit_log import _safe_cell

    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["When", "Event", "By", "From plan", "To plan", "Reason", "Before", "After"])
    for e in list_events(org_id, limit=5000):
        writer.writerow(
            _safe_cell(v)
            for v in (
                e["created_at"],
                e["event_type"],
                "system" if e["system"] else (e["actor_user_id"] or ""),
                e["from_plan_code"] or "",
                e["to_plan_code"] or "",
                e["reason"] or "",
                json.dumps(e["before"], sort_keys=True) if e["before"] else "",
                json.dumps(e["after"], sort_keys=True) if e["after"] else "",
            )
        )
    return out.getvalue()
