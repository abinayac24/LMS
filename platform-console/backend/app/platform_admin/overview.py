# ruff: noqa: E501  (long SQL strings)
"""Institution 360 (Phase 6): one read-only picture of an institution's plan, usage and billing.

Everything here only reads. The plan, state and dates come from the lifecycle, limits from the plan,
usage from the LMS (live, counts only), invoices and requests from the console's own tables.
When the LMS cannot be reached the usage section is marked unavailable and the rest still loads.
"""

import logging
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import text

from app.core.exceptions import AppError
from app.database.platform import platform_session
from app.platform_admin import billing, lifecycle, lms_client, plan_requests

logger = logging.getLogger("app.platform_admin.overview")

NEAR_RATIO = 0.8  # "near the limit" starts here
EXPIRING_DAYS = 30

_LIMITS = text(
    "SELECT d.key, d.name, d.unit, pl.value FROM limit_definitions d"
    " LEFT JOIN plan_limits pl ON pl.limit_key = d.key AND pl.plan_id = :plan ORDER BY d.sort_order, d.key"
)


def limit_status(used: float, limit: int | None) -> tuple[str, float | None]:
    """(status, percent) of one limit. Pure. `limit` None means unlimited."""
    if limit is None:
        return "unlimited", None
    if limit <= 0:
        return ("over" if used > 0 else "at_limit"), None
    percent = round(used / limit * 100, 1)
    if used > limit:
        return "over", percent
    if used == limit:
        return "at_limit", percent
    if used / limit >= NEAR_RATIO:
        return "near", percent
    return "ok", percent


def attention_flags(
    *,
    state: str | None,
    term_end: datetime | None,
    now: datetime,
    overdue_invoices: int,
    pending_request: bool,
) -> list[str]:
    """Reasons an institution needs a look, from console data only. Pure."""
    flags: list[str] = []
    if state == "grace":
        flags.append("in_grace")
    elif state == "restricted":
        flags.append("restricted")
    elif term_end is not None and term_end - now <= timedelta(days=EXPIRING_DAYS):
        flags.append("expiring_soon")
    if overdue_invoices:
        flags.append("overdue_invoice")
    if pending_request:
        flags.append("open_request")
    return flags


_ATTENTION_SQL = text(
    "SELECT s.organization_id, s.term_end, "  # noqa: S608  (STATE_SQL is a constant, no input)
    + lifecycle.STATE_SQL
    + " AS state,"
    " EXISTS (SELECT 1 FROM invoices i WHERE i.organization_id = s.organization_id"
    "  AND i.status = 'issued' AND i.due_at < now()) AS overdue,"
    " EXISTS (SELECT 1 FROM plan_requests r WHERE r.organization_id = s.organization_id"
    "  AND r.status IN ('pending', 'awaiting_payment')) AS pending,"
    " now() AS db_now FROM subscriptions s"
)


def attention_map() -> dict[str, list[str]]:
    """Attention flags per institution that has any, from console data only (no LMS call), so the
    institutions list can filter and badge without a request per row."""
    with platform_session() as session:
        default = lifecycle.default_grace_seconds(session)
        rows = session.execute(_ATTENTION_SQL, {"default_grace": default}).all()
    out: dict[str, list[str]] = {}
    for r in rows:
        flags = attention_flags(
            state=r.state,
            term_end=r.term_end,
            now=r.db_now,
            overdue_invoices=1 if r.overdue else 0,
            pending_request=bool(r.pending),
        )
        if flags:
            out[str(r.organization_id)] = flags
    return out


def _usage(org_id: UUID, limits: list[dict[str, Any]]) -> dict[str, Any]:
    try:
        live = lms_client.get_usage(org_id)
    except AppError:
        logger.warning("could not read usage from the LMS", exc_info=True)
        return {"available": False, "items": [], "activity": None}
    used = live.get("usage", {})
    items = []
    for limit in limits:
        value = limit["value"]
        amount = float(used.get(limit["key"], 0))
        status, percent = limit_status(amount, value)
        items.append({**limit, "used": amount, "percent": percent, "status": status})
    return {
        "available": True,
        "items": items,
        "activity": {
            "active_students": live.get("active_students", 0),
            "active_staff": live.get("active_staff", 0),
            "last_staff_login_at": live.get("last_staff_login_at"),
        },
    }


def _shadow(org_id: UUID) -> dict[str, Any]:
    """What report-only mode would have refused (counts by feature), or unavailable."""
    try:
        data = lms_client.get_entitlements(org_id)
    except AppError:
        return {"available": False, "items": [], "mode": None}
    snapshot = data.get("entitlements") or {}
    items = [
        {"key": key, "count": int(v.get("count", 0)), "last_at": v.get("last_at")}
        for key, v in sorted((data.get("shadow") or {}).items())
    ]
    return {"available": True, "items": items, "mode": snapshot.get("mode")}


def _invoice_summary(org_id: UUID) -> dict[str, Any]:
    invoices = billing.list_invoices(organization_id=org_id)
    open_ = [i for i in invoices if i["status"] in ("issued", "overdue")]
    overdue = [i for i in open_ if i["status"] == "overdue"]
    outstanding: dict[str, int] = {}
    for i in open_:
        outstanding[i["currency"]] = outstanding.get(i["currency"], 0) + i["outstanding_minor"]
    paid = [i for i in invoices if i["status"] == "paid" and i["paid_at"]]
    return {
        "open_count": len(open_),
        "overdue_count": len(overdue),
        "outstanding": [{"currency": c, "minor": m} for c, m in sorted(outstanding.items())],
        "last_paid_at": max((i["paid_at"] for i in paid), default=None),
        "recent": [i for i in invoices if i["stored_status"] != "void"][:5],
    }


def _reminders(org_id: UUID) -> list[dict[str, Any]]:
    with platform_session() as session:
        rows = session.execute(
            text(
                "SELECT stage, term_end, sent_at FROM plan_reminders WHERE organization_id = :o"
                " ORDER BY sent_at DESC LIMIT 15"
            ),
            {"o": org_id},
        ).all()
    return [
        {
            "stage": r.stage,
            "term_end": r.term_end.isoformat(),
            "sent_at": r.sent_at.isoformat(),
        }
        for r in rows
    ]


def get_overview(org_id: UUID) -> dict[str, Any]:
    subscription = lifecycle.get_subscription(org_id)
    if subscription is None:
        raise AppError(404, "SUBSCRIPTION_NOT_FOUND", "This institution has no plan yet")
    with platform_session() as session:
        limits = [
            {"key": r.key, "name": r.name, "unit": r.unit, "value": r.value}
            for r in session.execute(_LIMITS, {"plan": UUID(subscription["plan_id"])})
        ]
    invoices = _invoice_summary(org_id)
    requests = plan_requests.recent_for_organization(org_id)
    pending = next((r for r in requests if r["status"] in ("pending", "awaiting_payment")), None)
    term_end = (
        datetime.fromisoformat(subscription["term_end"]) if subscription["term_end"] else None
    )
    usage = _usage(org_id, limits)
    flags = attention_flags(
        state=subscription["state"],
        term_end=term_end,
        now=datetime.now(UTC),
        overdue_invoices=invoices["overdue_count"],
        pending_request=pending is not None,
    )
    if any(i["status"] == "over" for i in usage["items"]):
        flags.append("over_limit")
    elif any(i["status"] in ("near", "at_limit") for i in usage["items"]):
        flags.append("near_limit")
    return {
        "subscription": subscription,
        "attention": flags,
        "usage": usage,
        "shadow": _shadow(org_id),
        "invoices": invoices,
        "requests": requests,
        "pending_request": pending,
        "reminders": _reminders(org_id),
    }
