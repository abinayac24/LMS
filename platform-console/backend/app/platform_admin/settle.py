# ruff: noqa: E501, S608  (long SQL strings; `table` is one of two fixed names, never user input)
"""The settle engine (Phase 8b-2): turn a CONFIRMED Razorpay payment into an invoice payment and, when
it was a purchase, an active plan. Both paths (a payer's browser result, Razorpay's webhook) call the
same function, and every step is safe to repeat:

* We never trust a browser. `settle_payment` asks Razorpay what happened, then checks the payment is
  captured, belongs to an order we created, and matches the amount and currency we stored.
* A payment id can be recorded once (`payments.gateway_payment_id` is unique), so a replayed webhook, a
  double click and a browser-and-webhook race all end with exactly one payment row.
* If anything looks wrong (amount differs, the invoice was paid another way meanwhile, the plan could
  not be applied) the money is NOT lost and nothing is guessed: the order moves to `review`, the
  Super Admins are told, and a person decides. The plan is never removed automatically.

Way 1 (`payment_attempts`) records the payment on an issued invoice; the existing hook then releases a
held plan request. Way 2 (`plan_purchases`) builds a request and a paid invoice first, then records the
payment, which applies the plan through the same hook (`plan_requests.apply_after_payment`).
"""

import hashlib
import json
import logging
import threading
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.audit.writer import AuditEvent, write_audit_event
from app.core import deferred, steptimer
from app.core.exceptions import AppError
from app.database.platform import platform_session
from app.platform_admin import (
    billing,
    lms_client,
    payment_guard,
    payment_settings,
    payments_gateway,
    plan_mail,
    plan_requests,
)

logger = logging.getLogger("app.platform_admin.settle")

KNOWN_METHODS = ("card", "upi", "netbanking", "wallet")


@dataclass(frozen=True)
class SettleResult:
    outcome: str  # settled | already_settled | pending | failed | review | ignored
    kind: str | None = None  # attempt | purchase


def _method(gw: payments_gateway.GatewayPayment) -> str:
    return gw.method if gw.method in KNOWN_METHODS else "other"


def _audit(
    action: str, resource: str, resource_id: UUID, org_id: UUID, *, correlation_id: str | None,
    ip: str | None, **after: Any,
) -> None:  # fmt: skip
    with platform_session() as session:
        write_audit_event(
            session,
            AuditEvent(
                action=action, resource_type=resource, resource_id=resource_id, organization_id=org_id,
                actor_user_id=None, request_id=correlation_id, ip_address=ip, after_values=after or None,
            ),
        )  # fmt: skip


def _alert(subject: str, body: str) -> None:
    """Tell the Super Admins, in the background: a slow mail server must never hold up the payer's
    confirmation. Never raises: a mail problem must not undo a settled payment."""

    def _send() -> None:
        try:
            plan_mail.send(plan_mail.approver_emails(), subject, body + "\n")
        except Exception:
            logger.warning("could not send a payment alert", exc_info=True)

    threading.Thread(target=_send, name="payment-alert", daemon=True).start()


def payment_row_exists(gateway_payment_id: str) -> bool:
    with platform_session() as session:
        return bool(
            session.execute(
                text("SELECT EXISTS (SELECT 1 FROM payments WHERE gateway_payment_id = :g)"),
                {"g": gateway_payment_id},
            ).scalar_one()
        )


# --------------------------------------------------------------------------- entry point
def settle_payment(
    payment_id: str,
    *,
    source: str,
    ip: str | None = None,
    correlation_id: str | None = None,
    known: tuple[str, Any] | None = None,
    creds: payments_gateway.Credentials | None = None,
) -> SettleResult:
    """Settle one Razorpay payment (idempotent). `source` is "browser" or "webhook", for the audit.

    Receipts and notices go out AFTER this returns (core/deferred.py), and repeated reads of the same
    institution are answered once (lms_client.reuse_reads), so the payer is not kept waiting.

    A caller that has already loaded the order (`known` = ("attempt"|"purchase", row)) and the
    credentials passes them in, so they are not read again from the remote database."""
    with deferred.after_response(), lms_client.reuse_reads():
        return _settle_payment(payment_id, source, ip, correlation_id, known, creds)


def _settle_payment(
    payment_id: str,
    source: str,
    ip: str | None,
    correlation_id: str | None,
    known: tuple[str, Any] | None = None,
    creds: payments_gateway.Credentials | None = None,
) -> SettleResult:
    if creds is None:
        with steptimer.step("load credentials"):
            creds = payment_settings.load_credentials(require_enabled=False)
    gw = payments_gateway.fetch_payment(creds, payment_id)
    if gw.status == "authorized":
        gw = payments_gateway.capture_payment(creds, gw)
    if not gw.order_id:
        return SettleResult("ignored")
    attempt = purchase = None
    if known is not None and known[1].gateway_order_id == gw.order_id:
        attempt, purchase = (known[1], None) if known[0] == "attempt" else (None, known[1])
    else:
        with steptimer.step("find the order"), platform_session() as session:
            attempt = session.execute(
                text("SELECT * FROM payment_attempts WHERE gateway_order_id = :o"),
                {"o": gw.order_id},
            ).first()
            if attempt is None:
                purchase = session.execute(
                    text("SELECT * FROM plan_purchases WHERE gateway_order_id = :o"),
                    {"o": gw.order_id},
                ).first()
    row = attempt or purchase
    if row is None:
        logger.info("payment for an order this system did not create: ignored")
        return SettleResult("ignored")
    kind = "attempt" if attempt is not None else "purchase"
    table = "payment_attempts" if attempt is not None else "plan_purchases"
    expected = int(row.amount_minor if attempt is not None else row.total_minor)

    if gw.status == "failed":
        with platform_session() as session:
            session.execute(
                text(
                    f"UPDATE {table} SET failure_reason = :r, updated_at = now() WHERE id = :id AND status = 'created'"
                ),
                {"r": (gw.error_description or "Payment failed")[:200], "id": row.id},
            )
        payment_guard.record_failure(row.organization_id, dedupe_id=payment_id, reason="payment_failed")  # fmt: skip
        return SettleResult("failed", kind)
    if gw.status != "captured":
        return SettleResult("pending", kind)
    if gw.amount_minor != expected or gw.currency != row.currency:
        _to_review(table, row, "amount_or_currency_mismatch", correlation_id, ip)
        return SettleResult("review", kind)

    with steptimer.step(f"settle {kind}"):
        if kind == "attempt":
            return _settle_attempt(row, gw, source, ip, correlation_id)
        return _settle_purchase(row, gw, source, ip, correlation_id)


def _to_review(
    table: str, row: Any, reason: str, correlation_id: str | None, ip: str | None
) -> None:
    with platform_session() as session:
        session.execute(
            text(
                f"UPDATE {table} SET status = 'review', failure_reason = :r, updated_at = now() WHERE id = :id AND status <> 'settled'"
            ),
            {"r": reason, "id": row.id},
        )
    _audit(
        "payment.needs_review", "payment_attempt" if table == "payment_attempts" else "plan_purchase",
        row.id, row.organization_id, correlation_id=correlation_id, ip=ip, reason=reason,
    )  # fmt: skip
    _alert(
        "An online payment needs your review",
        f"A payment was received but could not be applied automatically ({reason}).\n"
        "Open the console, check the payment in Razorpay and decide what to do. The money is safe; "
        "nothing was changed automatically.",
    )


def _record(
    invoice_id: UUID,
    gw: payments_gateway.GatewayPayment,
    correlation_id: str | None,
    ip: str | None,
) -> bool:
    """Record the gateway payment on the invoice. True when this call recorded it or it was already
    recorded; False when the invoice can no longer take it (paid another way, voided, ...)."""
    try:
        billing.record_payment(
            None, invoice_id, amount_minor=gw.amount_minor, paid_on=datetime.now(UTC).date(),
            method=_method(gw), reference=gw.payment_id, note=gw.detail, request_ip=ip,
            correlation_id=correlation_id, gateway_payment_id=gw.payment_id,
        )  # fmt: skip
    except AppError as exc:
        if exc.code == "PAYMENT_ALREADY_RECORDED" or payment_row_exists(gw.payment_id):
            return True  # a concurrent settle (or an earlier try) already recorded it
        if exc.code in ("INVOICE_NOT_PAYABLE", "OVERPAYMENT", "INVOICE_NOT_FOUND"):
            return False
        raise
    return True


# --------------------------------------------------------------------------- Way 1
def _settle_attempt(
    att: Any,
    gw: payments_gateway.GatewayPayment,
    source: str,
    ip: str | None,
    correlation_id: str | None,
) -> SettleResult:
    with platform_session() as session:
        before = session.execute(
            text("SELECT status FROM payment_attempts WHERE id = :id FOR UPDATE"),
            {"id": att.id},
        ).scalar_one()
        if before == "review":
            return SettleResult("review", "attempt")
        session.execute(
            text(
                "UPDATE payment_attempts SET status = 'paid', gateway_payment_id = :p, method = :m,"
                " method_detail = :d, paid_at = COALESCE(paid_at, now()), updated_at = now() WHERE id = :id"
            ),
            {"p": gw.payment_id, "m": _method(gw), "d": gw.detail, "id": att.id},
        )
    already = payment_row_exists(gw.payment_id)
    if not _record(att.invoice_id, gw, correlation_id, ip):
        _to_review(
            "payment_attempts",
            att,
            "invoice_could_not_take_payment",
            correlation_id,
            ip,
        )
        return SettleResult("review", "attempt")
    if not already:
        _audit("payment.online_settled", "payment_attempt", att.id, att.organization_id, correlation_id=correlation_id, ip=ip, method=_method(gw), price_minor=gw.amount_minor, currency=gw.currency, outcome=source)  # fmt: skip
    return SettleResult("already_settled" if already else "settled", "attempt")


# --------------------------------------------------------------------------- Way 2
def _snapshot_taxes(pur: Any) -> list[dict[str, Any]]:
    raw = pur.tax_snapshot
    items = raw if isinstance(raw, list) else json.loads(raw or "[]")
    return [{"name": t["name"], "rate_bp": int(t["rate_bp"])} for t in items]


def _ensure_request(pur: Any) -> UUID:
    """The plan request this purchase will apply through (created once, remembered on the purchase)."""
    if pur.request_id is not None:
        return UUID(str(pur.request_id))
    with platform_session() as session:
        current = session.execute(
            text("SELECT plan_id FROM subscriptions WHERE organization_id = :o"),
            {"o": pur.organization_id},
        ).scalar_one_or_none()
        row = session.execute(
            text(
                "INSERT INTO plan_requests (organization_id, kind, plan_id, current_plan_id, note, status, source,"
                " requested_by_name, requested_by_email, decided_at, decision_reason)"
                " VALUES (:org, :kind, :plan, :cur, :note, 'awaiting_payment', 'self_serve', :n, :e, now(), :why)"
                " RETURNING id"
            ),
            {
                "org": pur.organization_id, "kind": pur.kind, "plan": pur.plan_id, "cur": current,
                "note": "Bought online (self-serve)", "n": pur.requested_by_name or "Institution admin",
                "e": pur.requested_by_email or "unknown@invalid.example", "why": "Paid online",
            },
        ).one()  # fmt: skip
        session.execute(
            text("UPDATE plan_purchases SET request_id = :r, updated_at = now() WHERE id = :id"),
            {"r": row.id, "id": pur.id},
        )
    return UUID(str(row.id))


def _ensure_invoice(pur: Any, request_id: UUID, correlation_id: str | None, ip: str | None) -> UUID:
    if pur.invoice_id is not None:
        return UUID(str(pur.invoice_id))
    invoice = billing.create_invoice(
        None, pur.organization_id, plan_id=pur.plan_id,
        lines=[{"description": pur.description, "quantity": 1, "unit_minor": int(pur.subtotal_minor)}],
        taxes=_snapshot_taxes(pur), bill_to=None, notes="Paid online", currency=pur.currency,
        period_start=None, period_end=None, request_id=request_id, issue=True,
        request_ip=ip, correlation_id=correlation_id, notify=False,
    )  # fmt: skip
    if int(invoice["total_minor"]) != int(pur.total_minor):
        raise AppError(409, "SNAPSHOT_MISMATCH", "The invoice total differs from the agreed price")
    invoice_id = UUID(invoice["id"])
    with platform_session() as session:
        session.execute(
            text("UPDATE plan_requests SET invoice_id = :i WHERE id = :r"),
            {"i": invoice_id, "r": request_id},
        )
        session.execute(
            text("UPDATE plan_purchases SET invoice_id = :i, updated_at = now() WHERE id = :id"),
            {"i": invoice_id, "id": pur.id},
        )
    return invoice_id


def _settle_purchase(
    pur: Any,
    gw: payments_gateway.GatewayPayment,
    source: str,
    ip: str | None,
    correlation_id: str | None,
) -> SettleResult:
    with platform_session() as session:
        current = session.execute(
            text("SELECT status FROM plan_purchases WHERE id = :id FOR UPDATE"),
            {"id": pur.id},
        ).scalar_one()
        if current == "settled":
            return SettleResult("already_settled", "purchase")
        if current == "review":
            return SettleResult("review", "purchase")
        session.execute(
            text(
                "UPDATE plan_purchases SET status = 'paid', gateway_payment_id = :p, method = :m, method_detail = :d,"
                " paid_at = COALESCE(paid_at, now()), updated_at = now() WHERE id = :id"
            ),
            {"p": gw.payment_id, "m": _method(gw), "d": gw.detail, "id": pur.id},
        )
        pur = session.execute(
            text("SELECT * FROM plan_purchases WHERE id = :id"), {"id": pur.id}
        ).one()
    try:
        with steptimer.step("prepare request"):
            request_id = _ensure_request(pur)  # `_ensure_invoice` needs no field it changes
        with steptimer.step("issue invoice"):
            invoice_id = _ensure_invoice(pur, request_id, correlation_id, ip)
    except (AppError, IntegrityError):
        logger.warning("could not prepare the purchase", exc_info=True)
        _to_review("plan_purchases", pur, "could_not_prepare_invoice", correlation_id, ip)
        return SettleResult("review", "purchase")
    with steptimer.step("record payment + apply plan"):
        recorded = _record(invoice_id, gw, correlation_id, ip)
    if not recorded:
        _to_review("plan_purchases", pur, "invoice_could_not_take_payment", correlation_id, ip)
        return SettleResult("review", "purchase")
    # Recording the payment applies the plan through the request hook. If that step failed (it logs and
    # carries on, because the money is already saved), try once more here, then hand it to a person.
    status = _request_status(request_id)
    if status == "awaiting_payment":
        try:
            plan_requests.apply_after_payment(
                None, request_id, request_ip=ip, correlation_id=correlation_id
            )
        except Exception:
            logger.warning("could not apply the plan after a self-serve payment", exc_info=True)
        status = _request_status(request_id)
    if status == "awaiting_payment":
        _to_review("plan_purchases", pur, "plan_not_applied", correlation_id, ip)
        return SettleResult("review", "purchase")
    with platform_session() as session:  # one transaction: mark settled and write its audit row
        session.execute(
            text(
                "UPDATE plan_purchases SET status = 'settled', settled_at = now(), updated_at = now() WHERE id = :id AND status <> 'settled'"
            ),
            {"id": pur.id},
        )
        write_audit_event(
            session,
            AuditEvent(
                action="purchase.settled", resource_type="plan_purchase", resource_id=pur.id,
                organization_id=pur.organization_id, actor_user_id=None, request_id=correlation_id,
                ip_address=ip,
                after_values={"method": _method(gw), "price_minor": gw.amount_minor, "currency": gw.currency, "outcome": source},
            ),
        )  # fmt: skip
    _alert(
        "A plan was bought online",
        f"An institution bought the {pur.description} online. The plan is active and the invoice is paid. "
        "No action is needed.",
    )
    return SettleResult("settled", "purchase")


def _request_status(request_id: UUID) -> str | None:
    with platform_session() as session:
        return session.execute(
            text("SELECT status FROM plan_requests WHERE id = :id"), {"id": request_id}
        ).scalar_one_or_none()


# --------------------------------------------------------------------------- webhook
def handle_webhook(
    raw_body: bytes, signature: str | None, event_id_header: str | None, *, ip: str | None,
    correlation_id: str | None,
) -> dict[str, str]:  # fmt: skip
    """Verify, record once, then settle. The signature is checked on the RAW bytes before anything is
    parsed. Events we do not act on are acknowledged (so Razorpay stops retrying them)."""
    creds = payment_settings.load_credentials(require_enabled=False)
    if not payments_gateway.verify_webhook_signature(creds.webhook_secret, raw_body, signature):
        raise AppError(400, "INVALID_SIGNATURE", "The signature is not valid")
    try:
        payload = json.loads(raw_body)
    except ValueError:
        raise AppError(400, "INVALID_PAYLOAD", "The body is not valid JSON") from None
    if not isinstance(payload, dict):
        raise AppError(400, "INVALID_PAYLOAD", "The body is not a JSON object")
    event = str(payload.get("event") or "")[:80]
    entity = ((payload.get("payload") or {}).get("payment") or {}).get("entity") or {}
    payment_id = str(entity["id"]) if entity.get("id") else None
    order_id = str(entity["order_id"]) if entity.get("order_id") else None
    event_id = (event_id_header or "").strip()[:100] or _fallback_id(raw_body)

    with platform_session() as session:
        fresh = session.execute(
            text(
                "INSERT INTO webhook_events (event_id, event_type, gateway_order_id, gateway_payment_id)"
                " VALUES (:e, :t, :o, :p) ON CONFLICT (event_id) DO NOTHING RETURNING event_id"
            ),
            {"e": event_id, "t": event, "o": order_id, "p": payment_id},
        ).first()
        if fresh is None:
            done = session.execute(
                text("SELECT outcome FROM webhook_events WHERE event_id = :e"),
                {"e": event_id},
            ).scalar_one()
            if done in ("settled", "ignored", "review"):
                return {"status": "duplicate"}  # already handled: acknowledge, do nothing

    outcome = "ignored"
    try:
        if (
            event
            in (
                "payment.captured",
                "payment.authorized",
                "order.paid",
                "payment.failed",
            )
            and payment_id
        ):
            result = settle_payment(
                payment_id, source="webhook", ip=ip, correlation_id=correlation_id
            )
            outcome = {"settled": "settled", "already_settled": "settled", "review": "review", "failed": "ignored"}.get(result.outcome, "ignored")  # fmt: skip
        elif event.startswith("refund.") or event == "payment.refunded":
            refund = (payload.get("payload") or {}).get("refund", {}).get("entity") or {}
            _refund_seen(event, payment_id, entity, refund, correlation_id, ip)
            outcome = "review"
    except Exception:
        _finish_event(event_id, "failed")
        raise  # a non-2xx answer makes Razorpay retry later
    _finish_event(event_id, outcome)
    return {"status": outcome}


def _finish_event(event_id: str, outcome: str) -> None:
    with platform_session() as session:
        session.execute(
            text(
                "UPDATE webhook_events SET outcome = :o, processed_at = now() WHERE event_id = :e"
            ),
            {"o": outcome, "e": event_id},
        )


def _fallback_id(raw_body: bytes) -> str:
    return "body_" + hashlib.sha256(raw_body).hexdigest()[:40]


def _refund_seen(
    event: str, payment_id: str | None, entity: dict[str, Any], refund: dict[str, Any],
    correlation_id: str | None, ip: str | None,
) -> None:  # fmt: skip
    """A refund happened in the Razorpay dashboard.

    A FULLY refunded, processed payment gets a negative payment row and its invoice goes back to
    unpaid, so the books match the bank. The plan is NEVER removed automatically: a person decides.
    A partial refund, or one that is only started, changes nothing but the alert. Replays are safe
    (one reversal per payment)."""
    row = None
    if payment_id:
        with platform_session() as session:
            row = session.execute(
                text(
                    "SELECT p.id, p.invoice_id, p.amount_minor, i.organization_id FROM payments p"
                    " JOIN invoices i ON i.id = p.invoice_id WHERE p.gateway_payment_id = :g"
                ),
                {"g": payment_id},
            ).first()
    reversed_now = False
    if row is not None:
        paid = int(row.amount_minor)
        refunded = int(refund.get("amount") or entity.get("amount_refunded") or 0)
        done = (
            event in ("refund.processed", "payment.refunded")
            and str(refund.get("status") or "processed") == "processed"
        )
        if done and paid > 0 and refunded >= paid:
            try:
                billing.reverse_payment(
                    None, row.invoice_id, row.id, reason="Refunded in Razorpay",
                    request_ip=ip, correlation_id=correlation_id,
                )  # fmt: skip
                reversed_now = True
            except AppError as exc:
                if exc.code not in ("ALREADY_REVERSED", "INVOICE_ALREADY_VOID"):
                    raise
        _audit("payment.refund_seen", "invoice", row.invoice_id, row.organization_id, correlation_id=correlation_id, ip=ip, outcome="reversed" if reversed_now else "refund", price_minor=refunded)  # fmt: skip
    if reversed_now:
        _alert(
            "A payment was refunded in Razorpay",
            "The payment was recorded as reversed and its invoice is unpaid again. The institution's plan "
            "was NOT changed. Open the institution and decide whether to keep, change or end the plan.",
        )
    else:
        _alert(
            "A refund was started in Razorpay",
            "A refund was seen that needs a person: it is partial, not yet processed, or not matched to a payment. "
            "Nothing was changed automatically. Check the payment in Razorpay and reverse it on the invoice if needed.",
        )


# --------------------------------------------------------------------------- the payer's browser (Phase 8b-3)
def _own_order(org_id: UUID, order_id: str) -> tuple[str, Any]:
    kind, row, _ = _lookup(org_id, order_id, number=False)
    return kind, row


def _lookup(org_id: UUID, order_id: str, *, number: bool) -> tuple[str, Any, str | None]:
    """The order must exist AND belong to this institution; otherwise it is simply not found. With
    `number`, the invoice number is read in the same transaction (one connection, not two)."""
    with platform_session() as session:
        att = session.execute(
            text(
                "SELECT * FROM payment_attempts WHERE gateway_order_id = :o AND organization_id = :org"
            ),
            {"o": order_id, "org": org_id},
        ).first()
        if att is not None:
            return "attempt", att, _invoice_number(session, att) if number else None
        pur = session.execute(
            text(
                "SELECT * FROM plan_purchases WHERE gateway_order_id = :o AND organization_id = :org"
            ),
            {"o": order_id, "org": org_id},
        ).first()
        if pur is None:
            raise AppError(404, "ORDER_NOT_FOUND", "Payment not found")
        return "purchase", pur, _invoice_number(session, pur) if number else None


def _invoice_number(session: Any, row: Any) -> str | None:
    if not row.invoice_id:
        return None
    value = session.execute(
        text("SELECT number FROM invoices WHERE id = :i"), {"i": row.invoice_id}
    ).scalar_one_or_none()
    return str(value) if value is not None else None


def _pull_order(order_id: str) -> bool:
    """Settle the order's captured payment, if Razorpay has one. Never raises (a gateway hiccup just
    means "not yet"); True when a payment was settled."""
    try:
        creds = payment_settings.load_credentials(require_enabled=False)
        for p in payments_gateway.order_payments(creds, order_id):
            if p.get("status") in ("captured", "authorized"):
                return settle_payment(str(p["id"]), source="check").outcome in (
                    "settled",
                    "already_settled",
                )
    except Exception:
        logger.warning("could not check the order with the gateway", exc_info=True)
    return False


def order_status(org_id: UUID, order_id: str) -> dict[str, Any]:
    """What the screen may show for one order: a short state and, once paid, the receipt facts.
    Only the institution's own order is visible. No gateway secrets, ids of other tenants or raw
    gateway answers are included."""
    kind, row, number = _lookup(org_id, order_id, number=True)
    # Neither the webhook nor the browser has reported yet: ask Razorpay once, right now, so the
    # screen does not have to wait for the background check.
    if (
        row.status == "created"
        and (datetime.now(UTC) - row.created_at).total_seconds() > 20
        and _pull_order(order_id)
    ):
        kind, row, number = _lookup(org_id, order_id, number=True)
    state = {
        "created": "pending",
        "paid": "paid",
        "settled": "paid",
        "review": "review",
    }.get(row.status, "failed")
    out: dict[str, Any] = {
        "state": state,
        "kind": kind,
        "reason": row.failure_reason if state == "failed" else None,
    }
    if state == "paid":
        out["receipt"] = {
            "invoice_number": number,
            "amount_minor": int(row.amount_minor if kind == "attempt" else row.total_minor),
            "currency": row.currency,
            "method": row.method,
            "method_detail": row.method_detail,
            "paid_at": row.paid_at.isoformat() if row.paid_at else None,
            "payment_id": row.gateway_payment_id,
        }
    return out


def verify_browser_result(
    org_id: UUID,
    *,
    order_id: str,
    payment_id: str,
    signature: str,
    ip: str | None,
    correlation_id: str | None,
) -> dict[str, Any]:
    """The payer's browser says "paid". The signature proves Razorpay said it; Razorpay is then asked
    directly (settle_payment). Result: the same state as `order_status`."""
    with steptimer.trace("verify"):
        with steptimer.step("check the order"):
            known = _own_order(org_id, order_id)
            creds = payment_settings.load_credentials(require_enabled=False)
        if not payments_gateway.verify_checkout_signature(
            creds.key_secret, order_id, payment_id, signature
        ):
            payment_guard.record_failure(org_id, reason="bad_signature")
            raise AppError(422, "BAD_SIGNATURE", "The payment result could not be verified")
        result = settle_payment(
            payment_id,
            source="browser",
            ip=ip,
            correlation_id=correlation_id,
            known=known,
            creds=creds,
        )
        if result.outcome == "ignored":
            raise AppError(404, "ORDER_NOT_FOUND", "Payment not found")
        with steptimer.step("read the final state"):
            return order_status(org_id, order_id)
