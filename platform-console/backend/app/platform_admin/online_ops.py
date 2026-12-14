# ruff: noqa: E501  (long SQL strings)
"""Operating online payments: what the provider and the payer can see and do about ORDERS.

* `webhook_health`: is Razorpay's webhook reaching us? (a payment settled by the background check
  means it did not).
* `in_progress` / `check_now` / `cancel_by_provider`: the provider's panel for unfinished orders.
* `timeline`: the audit trail of one order in plain words, for the payer and for the provider.
* `recent_settled`: payments that completed while the payer was away (the "Payment received" note).
* `idem_*`: the `Idempotency-Key` of a payment start, so two clicks or two tabs make one order.

Nothing here moves money by itself: settling always goes through `settle.settle_payment`.
"""

import json
import logging
from typing import Any
from uuid import UUID

from sqlalchemy import text

from app.core.exceptions import AppError
from app.core.redis_client import get_redis
from app.database.platform import platform_session
from app.platform_admin import purchases, settle

logger = logging.getLogger("app.platform_admin.online_ops")

IDEM_TTL_SECONDS = 600


# --------------------------------------------------------------------------- webhook health
def webhook_health() -> dict[str, Any]:
    """`status`: ok | unused (no online payment yet) | never (payments exist, no webhook ever
    arrived) | missing (payments had to be rescued by the background check in the last 24 h)."""
    with platform_session() as session:
        last, received_24h = session.execute(
            text(
                "SELECT max(received_at), count(*) FILTER (WHERE received_at > now() - interval '24 hours') FROM webhook_events"
            )
        ).one()
        rescued_24h = int(
            session.execute(
                text(
                    "SELECT count(*) FROM audit_events WHERE action IN ('purchase.settled', 'payment.online_settled')"
                    " AND after_values->>'outcome' = 'check' AND occurred_at > now() - interval '24 hours'"
                )
            ).scalar_one()
        )
        any_online = bool(
            session.execute(
                text("SELECT EXISTS (SELECT 1 FROM payments WHERE gateway_payment_id IS NOT NULL)")
            ).scalar_one()
        )
    if rescued_24h > 0:
        status = "missing"
    elif last is None:
        status = "never" if any_online else "unused"
    else:
        status = "ok"
    return {
        "status": status,
        "last_received_at": last.isoformat() if last else None,
        "received_24h": int(received_24h),
        "rescued_24h": rescued_24h,
    }


# --------------------------------------------------------------------------- orders, by id
def _find_order(order_id: str, org_id: UUID | None = None) -> tuple[str, Any]:
    """The order by Razorpay id. With `org_id` it must belong to that institution (payer side)."""
    if org_id is not None:
        return settle._own_order(org_id, order_id)
    with platform_session() as session:
        att = session.execute(
            text("SELECT * FROM payment_attempts WHERE gateway_order_id = :o"), {"o": order_id}
        ).first()
        if att is not None:
            return "attempt", att
        pur = session.execute(
            text("SELECT * FROM plan_purchases WHERE gateway_order_id = :o"), {"o": order_id}
        ).first()
    if pur is None:
        raise AppError(404, "ORDER_NOT_FOUND", "Payment not found")
    return "purchase", pur


def in_progress() -> list[dict[str, Any]]:
    """Unfinished orders across institutions (the provider's panel), oldest first."""
    from app.platform_admin import lms_client

    rows: list[dict[str, Any]] = []
    with platform_session() as session:
        for r in session.execute(
            text(
                "SELECT p.gateway_order_id, p.organization_id, p.total_minor AS amount, p.currency, p.status, p.created_at, p.expires_at, p.description AS title"
                " FROM plan_purchases p WHERE p.status = 'created' OR (p.status = 'expired' AND p.gateway_payment_id IS NULL AND p.updated_at > now() - interval '3 hours')"
                " UNION ALL"
                " SELECT a.gateway_order_id, a.organization_id, a.amount_minor, a.currency, a.status, a.created_at, a.expires_at, 'Invoice ' || i.number"
                " FROM payment_attempts a JOIN invoices i ON i.id = a.invoice_id"
                " WHERE a.status = 'created' OR (a.status = 'expired' AND a.gateway_payment_id IS NULL AND a.updated_at > now() - interval '3 hours')"
                " ORDER BY created_at LIMIT 200"
            )
        ).all():
            rows.append(
                {
                    "order_id": r.gateway_order_id, "organization_id": str(r.organization_id),
                    "title": r.title, "amount_minor": int(r.amount), "currency": r.currency,
                    "status": r.status, "created_at": r.created_at.isoformat(),
                    "expires_at": r.expires_at.isoformat(),
                }
            )  # fmt: skip
    names: dict[str, str | None] = {}
    for row in rows:
        org = row["organization_id"]
        if org not in names:
            try:
                names[org] = str(lms_client.get_organization(UUID(org)).get("name") or "") or None
            except AppError:
                names[org] = None
        row["organization_name"] = names[org]
    return rows


def check_now(order_id: str) -> dict[str, Any]:
    """Provider: ask Razorpay right now and settle the order if it was paid."""
    kind, _ = _find_order(order_id)
    settled = settle._pull_order(order_id)
    return {"order_id": order_id, "kind": kind, "settled": settled}


def cancel_by_provider(
    actor: Any, order_id: str, *, correlation_id: str | None, ip: str | None
) -> dict[str, Any]:
    _, row = _find_order(order_id)
    out = purchases.cancel_payment(
        row.organization_id, order_id, correlation_id=correlation_id, ip=ip
    )
    settle._audit(
        "payment.cancelled_by_provider", "organization", row.organization_id, row.organization_id,
        correlation_id=correlation_id, ip=ip, reason="cancelled by the provider",
    )  # fmt: skip
    return out


# --------------------------------------------------------------------------- timeline
_PAYER_LABEL = {
    "payment.started": "Payment started",
    "payment.resumed": "Payment resumed",
    "payment.replaced": "Replaced by a new choice",
    "payment.cancelled": "Payment cancelled",
    "purchase.settled": "Payment received and your plan updated",
    "payment.online_settled": "Payment received and recorded on your invoice",
    "payment.needs_review": "Payment received; your provider is checking it",
    "payment.refund_seen": "Refund",
}


def timeline(
    order_id: str, *, org_id: UUID | None = None, provider: bool = False
) -> list[dict[str, Any]]:
    """Plain-words steps of one order. The provider also sees how each payment was confirmed."""
    _, row = _find_order(order_id, org_id)
    with platform_session() as session:
        events = session.execute(
            text(
                "SELECT action, occurred_at, after_values->>'outcome' AS outcome FROM audit_events"
                " WHERE resource_id = :id AND action = ANY(:actions) ORDER BY occurred_at"
            ),
            {"id": row.id, "actions": list(_PAYER_LABEL)},
        ).all()
    out = [{"at": row.created_at.isoformat(), "label": "Order created"}]
    for e in events:
        label = _PAYER_LABEL[e.action]
        if provider and e.outcome in ("browser", "webhook", "check"):
            label += {
                "browser": " (confirmed by the payer's browser)",
                "webhook": " (confirmed by the Razorpay webhook)",
                "check": " (found by the background check: the webhook did not arrive)",
            }[e.outcome]
        out.append({"at": e.occurred_at.isoformat(), "label": label})
    return out


def recent_settled(org_id: UUID) -> list[dict[str, Any]]:
    """Payments that completed in the last 24 h (so a payer who closed the tab sees the result)."""
    out: list[dict[str, Any]] = []
    with platform_session() as session:
        for r in session.execute(
            text(
                "SELECT p.gateway_order_id, p.description AS title, p.total_minor AS amount, p.currency, p.paid_at, i.number"
                " FROM plan_purchases p LEFT JOIN invoices i ON i.id = p.invoice_id"
                " WHERE p.organization_id = :o AND p.status = 'settled' AND p.paid_at > now() - interval '24 hours'"
                " UNION ALL"
                " SELECT a.gateway_order_id, 'Invoice ' || i.number, a.amount_minor, a.currency, a.paid_at, i.number"
                " FROM payment_attempts a JOIN invoices i ON i.id = a.invoice_id"
                " WHERE a.organization_id = :o AND a.status = 'paid' AND a.paid_at > now() - interval '24 hours'"
                " ORDER BY paid_at DESC LIMIT 5"
            ),
            {"o": org_id},
        ).all():
            out.append(
                {
                    "order_id": r.gateway_order_id, "title": r.title, "amount_minor": int(r.amount),
                    "currency": r.currency, "paid_at": r.paid_at.isoformat() if r.paid_at else None,
                    "invoice_number": r.number,
                }
            )  # fmt: skip
    return out


# --------------------------------------------------------------------------- Idempotency-Key
def _idem_key(org_id: UUID, key: str) -> str:
    return f"pay:idem:{org_id}:{key}"


def valid_key(key: str | None) -> str | None:
    import re

    return key if key and re.fullmatch(r"[A-Za-z0-9_-]{8,128}", key) else None


def idem_get(org_id: UUID, key: str | None) -> dict[str, Any] | None:
    """The answer given earlier to this key, if its order can still be paid. Redis down: no cache."""
    k = valid_key(key)
    if k is None:
        return None
    try:
        raw = get_redis().get(_idem_key(org_id, k))
    except Exception:
        logger.warning("idempotency cache unavailable", exc_info=True)
        return None
    if not raw:
        return None
    try:
        saved = json.loads(raw)
        _, row = _find_order(str(saved["order_id"]), org_id)
    except Exception:
        return None
    from datetime import UTC, datetime

    return saved if row.status == "created" and row.expires_at > datetime.now(UTC) else None


def idem_put(org_id: UUID, key: str | None, payload: dict[str, Any]) -> None:
    k = valid_key(key)
    if k is None:
        return
    try:
        get_redis().set(_idem_key(org_id, k), json.dumps(payload), ex=IDEM_TTL_SECONDS)
    except Exception:
        logger.warning("idempotency cache unavailable", exc_info=True)
