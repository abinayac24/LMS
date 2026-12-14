# ruff: noqa: E501  (long SQL strings)
"""Starting an online payment (Phase 8b-2): the order summary, and the Razorpay order.

Two ways in, one engine behind them (`settle.py`):
* Way 1, `start_invoice_payment`: pay an ISSUED invoice (typically one the Super Admin approved with
  "hold until paid", or a normal invoice) online.
* Way 2, `start_purchase`: self-serve "Buy now". Nothing is invoiced until the money is confirmed, so
  no invoice number is used up by someone who walks away. A price and tax SNAPSHOT is stored with the
  order, so a later price or tax edit cannot change what was agreed.

The amount sent to Razorpay always comes from the database (never from the browser).
"""

import json
import logging
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.core.exceptions import AppError
from app.database.platform import platform_session
from app.platform_admin import (
    billing,
    payment_guard,
    payment_settings,
    payments_gateway,
    purchase_rules,
)
from app.platform_admin.purchase_rules import PurchaseFacts, Refusal

logger = logging.getLogger("app.platform_admin.purchases")

ORDER_LIFETIME = timedelta(minutes=10)
OPEN_STATES = ("created", "paid", "review")


# --------------------------------------------------------------------------- eligibility + summary
def _trail(action: str, resource: str, row_id: UUID, org_id: UUID, **extra: Any) -> None:
    """One step of an order's story (shown as its timeline). Never raises: a failed audit write must
    not stop a payer from paying."""
    from app.platform_admin import settle

    try:
        settle._audit(action, resource, row_id, org_id, correlation_id=None, ip=None, **extra)
    except Exception:
        logger.warning("could not record a payment step", exc_info=True)


def _limits_for(session: Any, plan_id: UUID) -> tuple[dict[str, int | None], dict[str, str]]:
    rows = session.execute(
        text(
            "SELECT d.key, d.name AS label, pl.value FROM limit_definitions d"
            " LEFT JOIN plan_limits pl ON pl.limit_key = d.key AND pl.plan_id = :plan"
        ),
        {"plan": plan_id},
    ).all()
    return {r.key: (int(r.value) if r.value is not None else None) for r in rows}, {
        r.key: r.label for r in rows
    }


def build_facts(
    session: Any, org_id: UUID, plan_id: UUID, kind: str, usage: dict[str, int]
) -> tuple[PurchaseFacts, Any]:
    """Everything the rules need, read from the database. Also returns the plan row."""
    plan = session.execute(
        text(
            "SELECT id, code, name, status, visible_to_institutions, price_minor, currency, term_seconds, purchase_method FROM plans WHERE id = :id"
        ),
        {"id": plan_id},
    ).first()
    if plan is None:
        raise AppError(404, "PLAN_NOT_FOUND", "Plan not found")
    sub = session.execute(
        text("SELECT plan_id, status FROM subscriptions WHERE organization_id = :o"),
        {"o": org_id},
    ).first()
    override = session.execute(
        text("SELECT purchase_method FROM institution_purchase_policy WHERE organization_id = :o"),
        {"o": org_id},
    ).scalar_one_or_none()
    gateway = session.execute(
        text("SELECT enabled, currencies, block_when_overdue FROM payment_gateway_settings")
    ).first()
    overdue = bool(
        session.execute(
            text(
                "SELECT EXISTS (SELECT 1 FROM invoices WHERE organization_id = :o AND status = 'issued' AND due_at < now())"
            ),
            {"o": org_id},
        ).scalar_one()
    )
    open_request = bool(
        session.execute(
            text(
                "SELECT EXISTS (SELECT 1 FROM plan_requests WHERE organization_id = :o AND status IN ('pending', 'awaiting_payment'))"
            ),
            {"o": org_id},
        ).scalar_one()
    )
    open_purchase = bool(
        session.execute(
            text(
                "SELECT EXISTS (SELECT 1 FROM plan_purchases WHERE organization_id = :o AND status IN ('paid', 'review'))"
            ),
            {"o": org_id},
        ).scalar_one()
    )
    limits, labels = _limits_for(session, plan_id)
    facts = PurchaseFacts(
        gateway_enabled=bool(gateway and gateway.enabled),
        currency_enabled=bool(gateway and plan.currency in (gateway.currencies or [])),
        plan_active=plan.status == "active",
        plan_visible=bool(plan.visible_to_institutions),
        plan_price_minor=int(plan.price_minor),
        plan_method=plan.purchase_method,
        institution_override=override,
        subscription_status=sub.status if sub else None,
        is_current_plan=bool(sub and sub.plan_id == plan_id),
        has_overdue_invoice=overdue,
        block_when_overdue=bool(gateway.block_when_overdue) if gateway else True,
        has_open_request=open_request,
        has_open_purchase=open_purchase,
        shortfalls=purchase_rules.shortfalls(usage, limits, labels) if kind == "change" else [],
    )
    return facts, plan


def compute_totals(session: Any, price_minor: int) -> dict[str, Any]:
    """Price plus the configured default taxes, exactly as an issued invoice would."""
    taxes = []
    tax_total = 0
    for t in billing._default_taxes(session):
        amount = billing._tax_amount(price_minor, int(t["rate_bp"]))
        tax_total += amount
        taxes.append({"name": t["name"], "rate_bp": int(t["rate_bp"]), "amount_minor": amount})
    return {
        "subtotal_minor": price_minor,
        "taxes": taxes,
        "tax_minor": tax_total,
        "total_minor": price_minor + tax_total,
    }


def _refusal_dicts(items: list[Refusal]) -> list[dict[str, str]]:
    return [{"code": r.code, "message": r.message} for r in items]


def summary(org_id: UUID, plan_id: UUID, kind: str, usage: dict[str, int]) -> dict[str, Any]:
    """The proforma order summary: what would be charged, and why not if it cannot be."""
    if kind not in ("change", "renew"):
        raise AppError(422, "INVALID_REQUEST_KIND", "Choose renew or change")
    with platform_session() as session:
        facts, plan = build_facts(session, org_id, plan_id, kind, usage)
        totals = compute_totals(session, int(plan.price_minor))
    blocked = purchase_rules.refusals(facts, kind=kind)
    refusals = _refusal_dicts(blocked)
    paused = payment_guard.seconds_paused(org_id)
    if paused:
        refusals.insert(
            0,
            {"code": "PAYMENTS_PAUSED", "message": payment_guard.pause_message(paused)},
        )
    return {
        "plan_id": str(plan.id),
        "plan_name": plan.name,
        "kind": kind,
        "currency": plan.currency,
        "term_seconds": int(plan.term_seconds) if plan.term_seconds else None,
        **totals,
        "can_pay": not blocked and not paused,
        "refusals": refusals,
        "open_purchase": next((o for o in open_payments(org_id) if o["type"] == "purchase"), None),
    }


# --------------------------------------------------------------------------- orders
def _checkout_payload(creds: payments_gateway.Credentials, **extra: Any) -> dict[str, Any]:
    # The key ID is public by design (the browser needs it). The secret never leaves the server.
    return {"key_id": creds.key_id, "mode": creds.mode, **extra}


def start_purchase(
    org_id: UUID,
    plan_id: UUID,
    kind: str,
    usage: dict[str, int],
    *,
    requester_name: str,
    requester_email: str,
) -> dict[str, Any]:
    """Way 2: re-check every rule, snapshot the price, create the Razorpay order and remember it."""
    if kind not in ("change", "renew"):
        raise AppError(422, "INVALID_REQUEST_KIND", "Choose renew or change")
    payment_guard.assert_not_paused(org_id)
    creds = payment_settings.load_credentials()
    with platform_session() as session:
        facts, plan = build_facts(session, org_id, plan_id, kind, usage)
        problems = purchase_rules.refusals(facts, kind=kind)
        if problems:
            raise AppError(
                409,
                "PURCHASE_NOT_ALLOWED",
                problems[0].message,
                _refusal_dicts(problems),
            )
        totals = compute_totals(session, int(plan.price_minor))
        # An old, abandoned order must not block a new one.
        session.execute(
            text(
                "UPDATE plan_purchases SET status = 'expired', updated_at = now() WHERE organization_id = :o AND status = 'created' AND expires_at <= now()"
            ),
            {"o": org_id},
        )
        unfinished = session.execute(
            text(
                "SELECT * FROM plan_purchases WHERE organization_id = :o AND status = 'created' AND expires_at > now()"
            ),
            {"o": org_id},
        ).first()
    if unfinished is not None:
        same = (
            unfinished.plan_id == plan_id
            and unfinished.kind == kind
            and int(unfinished.total_minor) == totals["total_minor"]
            and unfinished.currency == plan.currency
        )
        if same:
            # A refresh, a double click or a retry after an error: continue with the SAME order.
            _trail("payment.resumed", "plan_purchase", unfinished.id, org_id)
            return _checkout_payload(
                creds, purchase_id=str(unfinished.id), order_id=unfinished.gateway_order_id,
                amount_minor=int(unfinished.total_minor), currency=unfinished.currency,
                description=unfinished.description, resumed=True,
            )  # fmt: skip
        # A different choice: retire the old order (after asking Razorpay whether it was paid).
        _retire("plan_purchases", unfinished, creds, "replaced by a new choice")
    purchase_id = uuid.uuid4()
    description = f"{plan.name} plan" + (" (renewal)" if kind == "renew" else "")
    order_id = payments_gateway.create_order(
        creds, amount_minor=totals["total_minor"], currency=plan.currency,
        receipt=f"pur_{purchase_id.hex[:20]}", notes={"purchase_id": str(purchase_id), "kind": kind},
    )  # fmt: skip
    try:
        with platform_session() as session:
            session.execute(
                text(
                    "INSERT INTO plan_purchases (id, organization_id, plan_id, kind, currency, subtotal_minor, tax_minor,"
                    " total_minor, tax_snapshot, description, gateway_order_id, requested_by_name, requested_by_email, expires_at)"
                    " VALUES (:id, :org, :plan, :kind, :cur, :sub, :tax, :tot, CAST(:snap AS jsonb), :desc, :order, :n, :e, :exp)"
                ),
                {
                    "id": purchase_id, "org": org_id, "plan": plan_id, "kind": kind, "cur": plan.currency,
                    "sub": totals["subtotal_minor"], "tax": totals["tax_minor"], "tot": totals["total_minor"],
                    "snap": json.dumps(totals["taxes"]), "desc": description, "order": order_id,
                    "n": requester_name[:200], "e": requester_email.lower(),
                    "exp": datetime.now(UTC) + ORDER_LIFETIME,
                },
            )  # fmt: skip
    except IntegrityError:
        # Two starts at the same moment (two clicks, two tabs): the other one won. Continue with its order.
        with platform_session() as session:
            won = session.execute(
                text(
                    "SELECT * FROM plan_purchases WHERE organization_id = :o AND status = 'created' AND expires_at > now()"
                ),
                {"o": org_id},
            ).first()
        if won is None:
            raise AppError(
                409, "PURCHASE_OPEN", "You already have a payment in progress."
            ) from None
        return _checkout_payload(
            creds, purchase_id=str(won.id), order_id=won.gateway_order_id,
            amount_minor=int(won.total_minor), currency=won.currency,
            description=won.description, resumed=True,
        )  # fmt: skip
    _trail("payment.started", "plan_purchase", purchase_id, org_id)
    return _checkout_payload(
        creds, purchase_id=str(purchase_id), order_id=order_id, amount_minor=totals["total_minor"],
        currency=plan.currency, description=description,
    )  # fmt: skip


def start_invoice_payment(
    org_id: UUID, invoice_id: UUID, *, requester_email: str
) -> dict[str, Any]:
    """Way 1: an order for the FULL outstanding amount of one issued invoice. Asking again while an
    unexpired order for the same amount exists returns that order (a double click, a page reload)."""
    payment_guard.assert_not_paused(org_id)
    creds = payment_settings.load_credentials()
    with platform_session() as session:
        inv = session.execute(
            text(
                "SELECT i.id, i.number, i.status, i.currency, i.total_minor,"
                " COALESCE((SELECT sum(amount_minor) FROM payments p WHERE p.invoice_id = i.id), 0) AS paid"
                " FROM invoices i WHERE i.id = :i AND i.organization_id = :o FOR UPDATE"
            ),
            {"i": invoice_id, "o": org_id},
        ).first()
        if inv is None or inv.status == "draft":
            raise AppError(404, "INVOICE_NOT_FOUND", "Invoice not found")
        if inv.status != "issued":
            raise AppError(409, "INVOICE_NOT_PAYABLE", "This invoice cannot be paid online")
        outstanding = int(inv.total_minor) - int(inv.paid)
        if outstanding <= 0:
            raise AppError(409, "INVOICE_NOT_PAYABLE", "Nothing is due on this invoice")
        gateway = session.execute(text("SELECT currencies FROM payment_gateway_settings")).first()
        if gateway is None or inv.currency not in (gateway.currencies or []):
            raise AppError(
                409,
                "CURRENCY_NOT_ACCEPTED",
                "Online payment is not available in this currency.",
            )
        open_attempt = session.execute(
            text(
                "SELECT id, gateway_order_id, amount_minor, expires_at FROM payment_attempts WHERE invoice_id = :i AND status = 'created'"
            ),
            {"i": invoice_id},
        ).first()
        if open_attempt is not None:
            if (
                open_attempt.expires_at > datetime.now(UTC)
                and int(open_attempt.amount_minor) == outstanding
            ):
                _trail("payment.resumed", "payment_attempt", open_attempt.id, org_id)
                return _checkout_payload(
                    creds, attempt_id=str(open_attempt.id), order_id=open_attempt.gateway_order_id,
                    amount_minor=outstanding, currency=inv.currency, description=f"Invoice {inv.number}",
                )  # fmt: skip
            session.execute(
                text(
                    "UPDATE payment_attempts SET status = 'expired', updated_at = now() WHERE id = :id"
                ),
                {"id": open_attempt.id},
            )
        attempt_id = uuid.uuid4()
        order_id = payments_gateway.create_order(
            creds, amount_minor=outstanding, currency=inv.currency,
            receipt=f"att_{attempt_id.hex[:20]}", notes={"attempt_id": str(attempt_id), "invoice": str(inv.number)},
        )  # fmt: skip
        session.execute(
            text(
                "INSERT INTO payment_attempts (id, organization_id, invoice_id, amount_minor, currency, gateway_order_id,"
                " requested_by_email, expires_at) VALUES (:id, :org, :inv, :amt, :cur, :order, :e, :exp)"
            ),
            {"id": attempt_id, "org": org_id, "inv": invoice_id, "amt": outstanding, "cur": inv.currency, "order": order_id, "e": requester_email.lower(), "exp": datetime.now(UTC) + ORDER_LIFETIME},
        )  # fmt: skip
    _trail("payment.started", "payment_attempt", attempt_id, org_id)
    return _checkout_payload(
        creds, attempt_id=str(attempt_id), order_id=order_id, amount_minor=outstanding,
        currency=inv.currency, description=f"Invoice {inv.number}",
    )  # fmt: skip


def _retire(table: str, row: Any, creds: payments_gateway.Credentials, reason: str) -> None:
    """Close an unfinished order the payer walked away from. Razorpay is asked FIRST: if the money
    arrived after all, the payment is settled instead and the caller is told so. A payment that still
    arrives after the order is closed is settled anyway (the money is real)."""
    from app.platform_admin import settle

    paid = [
        p
        for p in payments_gateway.order_payments(creds, row.gateway_order_id)
        if p.get("status") in ("captured", "authorized")
    ]
    if paid:
        settle.settle_payment(str(paid[0]["id"]), source="check")
        raise AppError(
            409,
            "ALREADY_PAID",
            "That payment was already completed. Your plan is being updated.",
        )
    with platform_session() as session:
        session.execute(
            text(
                f"UPDATE {table} SET status = 'expired', failure_reason = :r, updated_at = now() WHERE id = :id AND status = 'created'"  # noqa: S608 - table is one of two constants
            ),
            {"r": reason[:200], "id": row.id},
        )
    if reason.startswith("replaced"):
        _trail(
            "payment.replaced", "plan_purchase" if table == "plan_purchases" else "payment_attempt",
            row.id, row.organization_id,
        )  # fmt: skip


def open_payments(org_id: UUID) -> list[dict[str, Any]]:
    """The unfinished orders of one institution (for "resume or cancel" on the screen)."""
    out: list[dict[str, Any]] = []
    with platform_session() as session:
        for r in session.execute(
            text(
                "SELECT p.id, p.plan_id, p.kind, p.total_minor, p.currency, p.gateway_order_id, p.expires_at, p.description, pl.name AS plan_name"
                " FROM plan_purchases p JOIN plans pl ON pl.id = p.plan_id"
                " WHERE p.organization_id = :o AND p.status = 'created' AND p.expires_at > now()"
            ),
            {"o": org_id},
        ).all():
            out.append(
                {
                    "type": "purchase", "order_id": r.gateway_order_id, "title": r.description,
                    "plan_id": str(r.plan_id), "plan_name": r.plan_name, "kind": r.kind,
                    "amount_minor": int(r.total_minor), "currency": r.currency,
                    "expires_at": r.expires_at.isoformat(),
                }
            )  # fmt: skip
        for a in session.execute(
            text(
                "SELECT a.invoice_id, a.amount_minor, a.currency, a.gateway_order_id, a.expires_at, i.number"
                " FROM payment_attempts a JOIN invoices i ON i.id = a.invoice_id"
                " WHERE a.organization_id = :o AND a.status = 'created' AND a.expires_at > now()"
            ),
            {"o": org_id},
        ).all():
            out.append(
                {
                    "type": "invoice", "order_id": a.gateway_order_id, "title": f"Invoice {a.number}",
                    "invoice_id": str(a.invoice_id), "invoice_number": a.number, "amount_minor": int(a.amount_minor),
                    "currency": a.currency, "expires_at": a.expires_at.isoformat(),
                }
            )  # fmt: skip
    return out


def cancel_payment(
    org_id: UUID, order_id: str, *, correlation_id: str | None, ip: str | None
) -> dict[str, Any]:
    """The payer gives up on an unfinished order. Refused (and settled instead) if it was paid."""
    from app.platform_admin import settle

    kind, row = settle._own_order(org_id, order_id)
    if row.status != "created":
        if row.status in ("paid", "settled", "review"):
            raise AppError(409, "ALREADY_PAID", "That payment was already completed.")
        return {"state": "cancelled"}  # already closed: cancelling again changes nothing
    creds = payment_settings.load_credentials(require_enabled=False)
    _retire(
        "payment_attempts" if kind == "attempt" else "plan_purchases",
        row,
        creds,
        "cancelled by the payer",
    )
    settle._audit(
        "payment.cancelled", "payment_attempt" if kind == "attempt" else "plan_purchase", row.id, org_id,
        correlation_id=correlation_id, ip=ip, reason="cancelled by the payer",
    )  # fmt: skip
    return {"state": "cancelled"}


def sweep_open_orders() -> int:
    """Safety net for a payment whose webhook and browser report both never arrived: ask Razorpay
    about every recent unfinished order and settle what was paid. Runs from the worker, every minute.
    Returns how many payments it settled (each one means the webhook was missing)."""
    from app.platform_admin import settle

    with platform_session() as session:
        orders = session.execute(
            text(
                "SELECT gateway_order_id FROM plan_purchases WHERE status IN ('created', 'expired') AND gateway_payment_id IS NULL"
                " AND created_at < now() - interval '45 seconds' AND created_at > now() - interval '3 hours'"
                " UNION ALL SELECT gateway_order_id FROM payment_attempts WHERE status IN ('created', 'expired') AND gateway_payment_id IS NULL"
                " AND created_at < now() - interval '45 seconds' AND created_at > now() - interval '3 hours' LIMIT 100"
            )
        ).all()
    if not orders:
        return 0
    creds = payment_settings.load_credentials(require_enabled=False)
    rescued = 0
    for (order_id,) in orders:
        try:
            for p in payments_gateway.order_payments(creds, order_id):
                if p.get("status") in ("captured", "authorized"):
                    settle.settle_payment(str(p["id"]), source="check")
                    rescued += 1
                    break
        except Exception:
            logger.warning("order check failed", exc_info=True)
    if rescued:
        settle._alert(
            "Payments were settled by the background check",
            f"{rescued} payment(s) were completed but never reported by the webhook. "
            "Check that the Razorpay webhook URL and secret are correct.",
        )
    return rescued


def expire_stale() -> int:
    """Free the 'one open order' slot of orders nobody paid in time. A payment that still arrives
    later is settled anyway (the money is real); this only stops an old order blocking a new one."""
    with platform_session() as session:
        a = session.execute(
            text(
                "UPDATE payment_attempts SET status = 'expired', updated_at = now() WHERE status = 'created' AND expires_at <= now() RETURNING id"
            )
        ).all()
        p = session.execute(
            text(
                "UPDATE plan_purchases SET status = 'expired', updated_at = now() WHERE status = 'created' AND expires_at <= now() RETURNING id"
            )
        ).all()
    return len(a) + len(p)


def invoice_is_payable_online(invoice: dict[str, Any], currencies: list[str]) -> bool:
    """Whether 5173 should show "Pay now" on this invoice."""
    return (
        invoice["stored_status"] == "issued"
        and invoice["outstanding_minor"] > 0
        and invoice["currency"] in currencies
    )


# --------------------------------------------------------------------------- per-institution policy
def get_policy(org_id: UUID) -> dict[str, Any]:
    with platform_session() as session:
        method = session.execute(
            text(
                "SELECT purchase_method FROM institution_purchase_policy WHERE organization_id = :o"
            ),
            {"o": org_id},
        ).scalar_one_or_none()
    return {"organization_id": str(org_id), "purchase_method": method}


def set_policy(
    actor: Any,
    org_id: UUID,
    method: str | None,
    *,
    correlation_id: str | None,
    ip: str | None,
) -> dict[str, Any]:
    """`None` removes the override (the plan's own setting applies again)."""
    from app.audit.writer import AuditEvent, write_audit_event

    if method is not None and method not in purchase_rules.OVERRIDES:
        raise AppError(422, "INVALID_PURCHASE_METHOD", "Unknown purchase method")
    with platform_session() as session:
        if (
            session.execute(
                text("SELECT 1 FROM subscriptions WHERE organization_id = :o"),
                {"o": org_id},
            ).first()
            is None
        ):
            raise AppError(404, "ORGANIZATION_NOT_FOUND", "Institution not found")
        before = session.execute(
            text(
                "SELECT purchase_method FROM institution_purchase_policy WHERE organization_id = :o"
            ),
            {"o": org_id},
        ).scalar_one_or_none()
        if method is None:
            session.execute(
                text("DELETE FROM institution_purchase_policy WHERE organization_id = :o"),
                {"o": org_id},
            )
        else:
            session.execute(
                text(
                    "INSERT INTO institution_purchase_policy (organization_id, purchase_method, updated_by)"
                    " VALUES (:o, :m, :a) ON CONFLICT (organization_id) DO UPDATE"
                    " SET purchase_method = :m, updated_by = :a, updated_at = now()"
                ),
                {"o": org_id, "m": method, "a": actor.user_id},
            )
        write_audit_event(
            session,
            AuditEvent(
                action="purchase_policy.changed", resource_type="organization", resource_id=org_id,
                organization_id=org_id, actor_user_id=actor.user_id,
                before_values={"purchase_method": before}, after_values={"purchase_method": method},
                ip_address=ip, request_id=correlation_id,
            ),
        )  # fmt: skip
    return get_policy(org_id)


def request_impact(request_id: UUID) -> dict[str, Any]:
    """For the Approve dialog: which limits of the REQUESTED plan the institution already exceeds.
    The same rule that blocks a self-serve downgrade; here it only warns (a person may still approve)."""
    from app.platform_admin import lms_client

    with platform_session() as session:
        req = session.execute(
            text("SELECT organization_id, plan_id, kind FROM plan_requests WHERE id = :id"),
            {"id": request_id},
        ).first()
        if req is None:
            raise AppError(404, "REQUEST_NOT_FOUND", "Request not found")
        limits, labels = _limits_for(session, req.plan_id)
    if req.kind != "change":
        return {"available": True, "shortfalls": []}
    try:
        live = lms_client.get_usage(req.organization_id)
    except AppError:
        logger.warning("could not read usage for a request impact", exc_info=True)
        return {"available": False, "shortfalls": []}
    usage = {k: int(-(-float(v) // 1)) for k, v in (live.get("usage") or {}).items()}
    found = purchase_rules.shortfalls(usage, limits, labels)
    return {
        "available": True,
        "shortfalls": [{"label": f.label, "used": f.used, "allowed": f.allowed} for f in found],
    }
