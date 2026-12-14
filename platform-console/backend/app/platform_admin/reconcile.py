# ruff: noqa: E501  (long SQL strings and message lines)
"""Reconciliation: our payments against what Razorpay says (Phase 8b-5). Read only.

`compare` is pure (no database, no network) so every rule can be tested. `run` gathers both sides for a
window of days and calls it. Nothing here changes any record: it only tells finance where the two
sides disagree, so a person can act. No card data is read or shown, only ids, amounts and statuses.
"""

import time
from typing import Any

from sqlalchemy import text

from app.database.platform import platform_session
from app.platform_admin import payment_settings, payments_gateway

# severity: "action" needs a person, "info" is good to know.
MAX_DAYS = 90


def _finding(code: str, severity: str, message: str, gw: dict[str, Any], ours: dict[str, Any] | None, order: dict[str, Any] | None) -> dict[str, Any]:  # fmt: skip
    return {
        "code": code,
        "severity": severity,
        "message": message,
        "payment_id": gw.get("id"),
        "order_id": gw.get("order_id"),
        "currency": str(gw.get("currency") or "").upper(),
        "gateway_amount_minor": int(gw.get("amount") or 0),
        "gateway_refunded_minor": int(gw.get("amount_refunded") or 0),
        "console_amount_minor": int(ours["amount_minor"]) if ours else None,
        "organization_id": str(order["organization_id"]) if order else None,
        "invoice_number": (ours or order or {}).get("invoice_number"),
    }


def compare(
    gateway: list[dict[str, Any]],
    our_payments: dict[str, dict[str, Any]],
    orders: dict[str, dict[str, Any]],
    reviews: list[dict[str, Any]],
) -> dict[str, Any]:
    """gateway: Razorpay payments. our_payments: gateway_payment_id -> {amount_minor, reversed_minor,
    invoice_number}. orders: gateway_order_id -> {organization_id, status, failure_reason, invoice_number}.
    reviews: orders parked for review."""
    items: list[dict[str, Any]] = []
    matched = 0
    seen: set[str] = set()
    for gw in gateway:
        pid = str(gw.get("id") or "")
        order = orders.get(str(gw.get("order_id") or ""))
        if order is None:
            continue  # not made by this system (the Razorpay account may be shared)
        seen.add(pid)
        status = str(gw.get("status") or "")
        amount = int(gw.get("amount") or 0)
        refunded = int(gw.get("amount_refunded") or 0)
        ours = our_payments.get(pid)
        if status not in ("captured", "refunded"):
            if ours is not None:
                items.append(_finding("recorded_not_captured", "action", "We recorded this payment but Razorpay does not show it as captured.", gw, ours, order))  # fmt: skip
            continue  # failed or abandoned: no money moved
        if ours is None:
            items.append(_finding("not_applied", "action", "Razorpay received this money but no payment is recorded here.", gw, None, order))  # fmt: skip
            continue
        problem = False
        if int(ours["amount_minor"]) != amount:
            items.append(_finding("amount_differs", "action", "The amount recorded here differs from Razorpay's.", gw, ours, order))  # fmt: skip
            problem = True
        reversed_here = int(ours.get("reversed_minor") or 0)
        if refunded >= amount > 0 and reversed_here < amount:
            items.append(_finding("refund_not_reversed", "action", "Razorpay shows this payment fully refunded but it is not reversed here.", gw, ours, order))  # fmt: skip
            problem = True
        elif 0 < refunded < amount:
            items.append(_finding("partial_refund", "info", "Razorpay shows a partial refund. Reverse it on the invoice if the money was returned.", gw, ours, order))  # fmt: skip
            problem = True
        elif refunded == 0 and reversed_here > 0:
            items.append(_finding("reversed_not_refunded", "action", "This payment is reversed here but Razorpay shows no refund.", gw, ours, order))  # fmt: skip
            problem = True
        if not problem:
            matched += 1
    for pid, ours in our_payments.items():
        if pid not in seen:
            items.append({
                "code": "missing_at_gateway", "severity": "action",
                "message": "We recorded this payment but Razorpay's list for this period does not contain it.",
                "payment_id": pid, "order_id": None, "currency": None,
                "gateway_amount_minor": None, "gateway_refunded_minor": None,
                "console_amount_minor": int(ours["amount_minor"]),
                "organization_id": None, "invoice_number": ours.get("invoice_number"),
            })  # fmt: skip
    for r in reviews:
        items.append({
            "code": "needs_review", "severity": "action",
            "message": f"An online payment is parked for review ({r.get('failure_reason') or 'no reason saved'}).",
            "payment_id": r.get("gateway_payment_id"), "order_id": r.get("gateway_order_id"),
            "currency": r.get("currency"), "gateway_amount_minor": None, "gateway_refunded_minor": None,
            "console_amount_minor": int(r["amount_minor"]) if r.get("amount_minor") is not None else None,
            "organization_id": str(r["organization_id"]), "invoice_number": r.get("invoice_number"),
        })  # fmt: skip
    return {
        "matched": matched,
        "needs_action": sum(1 for i in items if i["severity"] == "action"),
        "items": items,
    }


def run(days: int) -> dict[str, Any]:
    days = max(1, min(int(days), MAX_DAYS))
    now = int(time.time())
    start = now - days * 86400
    creds = payment_settings.load_credentials(require_enabled=False)
    gateway, truncated = payments_gateway.list_payments(creds, from_ts=start, to_ts=now)
    with platform_session() as session:
        orders = {
            r.gateway_order_id: dict(r._mapping)
            for r in session.execute(
                text(
                    "SELECT a.gateway_order_id, a.organization_id, a.status, a.failure_reason, i.number AS invoice_number"
                    " FROM payment_attempts a LEFT JOIN invoices i ON i.id = a.invoice_id"
                    " WHERE a.created_at >= to_timestamp(:s) - interval '7 days'"
                    " UNION ALL "
                    "SELECT p.gateway_order_id, p.organization_id, p.status, p.failure_reason, i.number"
                    " FROM plan_purchases p LEFT JOIN invoices i ON i.id = p.invoice_id"
                    " WHERE p.created_at >= to_timestamp(:s) - interval '7 days'"
                ),
                {"s": start},
            )
        }
        ours = {
            r.gateway_payment_id: dict(r._mapping)
            for r in session.execute(
                text(
                    "SELECT p.gateway_payment_id, p.amount_minor, i.number AS invoice_number,"
                    " COALESCE((SELECT -sum(x.amount_minor) FROM payments x WHERE x.reverses_payment_id = p.id), 0) AS reversed_minor"
                    " FROM payments p JOIN invoices i ON i.id = p.invoice_id"
                    " WHERE p.gateway_payment_id IS NOT NULL AND p.recorded_at >= to_timestamp(:s)"
                ),
                {"s": start},
            )
        }
        reviews = [
            dict(r._mapping)
            for r in session.execute(
                text(
                    "SELECT a.gateway_order_id, a.gateway_payment_id, a.organization_id, a.amount_minor, a.currency,"
                    " a.failure_reason, i.number AS invoice_number FROM payment_attempts a"
                    " LEFT JOIN invoices i ON i.id = a.invoice_id WHERE a.status = 'review'"
                    " UNION ALL "
                    "SELECT p.gateway_order_id, p.gateway_payment_id, p.organization_id, p.total_minor, p.currency,"
                    " p.failure_reason, i.number FROM plan_purchases p LEFT JOIN invoices i ON i.id = p.invoice_id"
                    " WHERE p.status = 'review'"
                )
            )
        ]
    result = compare(gateway, ours, orders, reviews)
    return {
        "days": days,
        "mode": creds.mode,
        "gateway_payments_seen": len(gateway),
        "truncated": truncated,
        **result,
    }
