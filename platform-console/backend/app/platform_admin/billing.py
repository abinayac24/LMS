# ruff: noqa: E501  (long SQL strings)
"""Invoices and manual payments (Phase 8a).

* Settings are dynamic: free-form company / payment / footer lines, any number of taxes, and a few
  numbers (invoice prefix, days until due, hold-until-paid default, default currency).
* An invoice starts as a DRAFT (lines and taxes editable), is ISSUED (gets INV-YYYY-NNNN, due date and
  a copy of the company lines) and ends PAID (payments cover the total) or VOID. "Overdue" is not
  stored: it is an issued invoice past its due time.
* Payments are append-only. A mistake is corrected with a reversal row.
* A plan request approved with "hold until paid" waits on its invoice: when the payments cover the
  total, the plan is applied (`plan_requests.apply_after_payment`).
Amounts are integers in the currency's minor unit; taxes are added on top of the subtotal.
"""

import json
import logging
from datetime import UTC, date, datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.audit.writer import AuditEvent, write_audit_event
from app.core import deferred
from app.core.exceptions import AppError
from app.database.platform import platform_session
from app.platform_admin import lms_client, plan_mail
from app.platform_admin.actor import PlatformActor

logger = logging.getLogger("app.platform_admin.billing")

DEFAULTS = {
    "invoice_prefix": "INV",
    "due_days": "14",
    "hold_default": "false",
    "currency": "USD",
}
SECTIONS = ("company", "payment", "footer")
METHODS = (
    "bank_transfer",
    "cheque",
    "cash",
    "card",
    "upi",
    "netbanking",
    "wallet",
    "other",
)


# --------------------------------------------------------------------------- settings
def _config(session: Any) -> dict[str, str]:
    rows = {r.key: r.value for r in session.execute(text("SELECT key, value FROM billing_config"))}
    return {k: rows.get(k, v) for k, v in DEFAULTS.items()}


def get_settings() -> dict[str, Any]:
    with platform_session() as session:
        cfg = _config(session)
        fields = session.execute(
            text(
                "SELECT id, section, label, value, show_on_invoice FROM billing_fields ORDER BY section, sort_order, label"
            )
        ).all()
        taxes = session.execute(
            text(
                "SELECT id, name, rate_bp, is_default FROM billing_taxes ORDER BY sort_order, name"
            )
        ).all()
    return {
        "invoice_prefix": cfg["invoice_prefix"],
        "due_days": int(cfg["due_days"]),
        "hold_default": cfg["hold_default"] == "true",
        "currency": cfg["currency"],
        "fields": [
            {
                "id": str(f.id),
                "section": f.section,
                "label": f.label,
                "value": f.value,
                "show_on_invoice": f.show_on_invoice,
            }
            for f in fields
        ],
        "taxes": [
            {
                "id": str(t.id),
                "name": t.name,
                "rate_bp": t.rate_bp,
                "is_default": t.is_default,
            }
            for t in taxes
        ],
    }


def save_settings(
    actor: PlatformActor, *, invoice_prefix: str, due_days: int, hold_default: bool, currency: str,
    fields: list[dict[str, Any]], taxes: list[dict[str, Any]], request_ip: str | None,
    correlation_id: str | None,
) -> dict[str, Any]:  # fmt: skip
    prefix = invoice_prefix.strip().upper()
    if not prefix.isalnum() or not 1 <= len(prefix) <= 10:
        raise AppError(422, "INVALID_PREFIX", "The invoice prefix is 1 to 10 letters or digits")
    if not 0 <= due_days <= 365:
        raise AppError(422, "INVALID_DUE_DAYS", "Days until due must be between 0 and 365")
    code = currency.strip().upper()
    if len(code) != 3 or not code.isalpha():
        raise AppError(422, "INVALID_CURRENCY", "Use a 3-letter currency code such as USD")
    for f in fields:
        if f["section"] not in SECTIONS:
            raise AppError(422, "INVALID_FIELD_SECTION", "Unknown section")
    with platform_session() as session:
        for key, value in (
            ("invoice_prefix", prefix), ("due_days", str(due_days)),
            ("hold_default", "true" if hold_default else "false"), ("currency", code),
        ):  # fmt: skip
            session.execute(
                text(
                    "INSERT INTO billing_config (key, value) VALUES (:k, :v)"
                    " ON CONFLICT (key) DO UPDATE SET value = :v, updated_at = now()"
                ),
                {"k": key, "v": value},
            )
        session.execute(text("DELETE FROM billing_fields"))
        for i, f in enumerate(fields):
            session.execute(
                text(
                    "INSERT INTO billing_fields (section, label, value, sort_order, show_on_invoice)"
                    " VALUES (:s, :l, :v, :o, :show)"
                ),
                {
                    "s": f["section"],
                    "l": f["label"].strip(),
                    "v": f["value"].strip(),
                    "o": i,
                    "show": f.get("show_on_invoice", True),
                },
            )
        session.execute(text("DELETE FROM billing_taxes"))
        for i, t in enumerate(taxes):
            session.execute(
                text(
                    "INSERT INTO billing_taxes (name, rate_bp, is_default, sort_order) VALUES (:n, :r, :d, :o)"
                ),
                {
                    "n": t["name"].strip(),
                    "r": t["rate_bp"],
                    "d": t.get("is_default", True),
                    "o": i,
                },
            )
        write_audit_event(
            session,
            AuditEvent(
                action="billing.settings_changed", resource_type="billing_settings",
                actor_user_id=actor.user_id, request_id=correlation_id, ip_address=request_ip,
                after_values={"count": len(fields) + len(taxes), "currency": code},
            ),
        )  # fmt: skip
    return get_settings()


# --------------------------------------------------------------------------- reading invoices
_INVOICE_SQL = (
    "SELECT i.*, p.name AS plan_name,"
    " COALESCE((SELECT sum(amount_minor) FROM payments x WHERE x.invoice_id = i.id), 0) AS paid_minor,"
    " (i.status = 'issued' AND i.due_at IS NOT NULL AND i.due_at < now()) AS is_overdue"
    " FROM invoices i LEFT JOIN plans p ON p.id = i.plan_id"
)


def _iso(value: Any) -> str | None:
    return value.isoformat() if value is not None else None


def _shape(session: Any, row: Any, *, detail: bool) -> dict[str, Any]:
    paid = int(row.paid_minor)
    out: dict[str, Any] = {
        "id": str(row.id),
        "number": row.number,
        "organization_id": str(row.organization_id),
        "status": "overdue" if row.is_overdue else row.status,
        "stored_status": row.status,
        "plan_id": str(row.plan_id) if row.plan_id else None,
        "plan_name": row.plan_name,
        "request_id": str(row.request_id) if row.request_id else None,
        "currency": row.currency,
        "subtotal_minor": int(row.subtotal_minor),
        "tax_minor": int(row.tax_minor),
        "total_minor": int(row.total_minor),
        "paid_minor": paid,
        "outstanding_minor": max(int(row.total_minor) - paid, 0),
        "issued_at": _iso(row.issued_at),
        "due_at": _iso(row.due_at),
        "paid_at": _iso(row.paid_at),
        "period_start": _iso(row.period_start),
        "period_end": _iso(row.period_end),
        "created_at": _iso(row.created_at),
    }
    if detail:
        lines = session.execute(
            text(
                "SELECT id, description, quantity, unit_minor, amount_minor FROM invoice_lines WHERE invoice_id = :i ORDER BY sort_order"
            ),
            {"i": row.id},
        ).all()
        taxes = session.execute(
            text(
                "SELECT id, name, rate_bp, amount_minor FROM invoice_taxes WHERE invoice_id = :i ORDER BY sort_order"
            ),
            {"i": row.id},
        ).all()
        pays = session.execute(
            text(
                "SELECT id, amount_minor, paid_on, method, reference, note, reverses_payment_id, recorded_at,"
                " EXISTS (SELECT 1 FROM payments r WHERE r.reverses_payment_id = p.id) AS reversed"
                " FROM payments p WHERE invoice_id = :i ORDER BY recorded_at, id"
            ),
            {"i": row.id},
        ).all()
        out |= {
            "bill_to": row.bill_to,
            "notes": row.notes,
            "void_reason": row.void_reason,
            "voided_at": _iso(row.voided_at),
            "company": row.company_snapshot or [],
            "lines": [
                {"id": str(x.id), "description": x.description, "quantity": x.quantity, "unit_minor": int(x.unit_minor), "amount_minor": int(x.amount_minor)}
                for x in lines
            ],
            "taxes": [
                {"id": str(x.id), "name": x.name, "rate_bp": x.rate_bp, "amount_minor": int(x.amount_minor)}
                for x in taxes
            ],
            "payments": [
                {
                    "id": str(x.id), "amount_minor": int(x.amount_minor), "paid_on": x.paid_on.isoformat(),
                    "method": x.method, "reference": x.reference, "note": x.note,
                    "reverses_payment_id": str(x.reverses_payment_id) if x.reverses_payment_id else None,
                    "reversed": bool(x.reversed), "recorded_at": x.recorded_at.isoformat(),
                }
                for x in pays
            ],
        }  # fmt: skip
    return out


def list_invoices(
    *,
    organization_id: UUID | None = None,
    status: str | None = None,
    for_institution: bool = False,
) -> list[dict[str, Any]]:
    clauses: list[str] = []
    params: dict[str, Any] = {}
    if organization_id:
        clauses.append("i.organization_id = :org")
        params["org"] = organization_id
    if for_institution:
        clauses.append("i.status <> 'draft'")  # an institution never sees a draft
    if status == "overdue":
        clauses.append("i.status = 'issued' AND i.due_at < now()")
    elif status:
        clauses.append("i.status = :st")
        params["st"] = status
    where = ("WHERE " + " AND ".join(f"({c})" for c in clauses)) if clauses else ""
    with platform_session() as session:
        rows = session.execute(
            text(f"{_INVOICE_SQL} {where} ORDER BY i.created_at DESC LIMIT 300"), params
        ).all()
        items = [_shape(session, r, detail=False) for r in rows]
    if not for_institution:
        names = _names({i["organization_id"] for i in items})
        for i in items:
            i["organization_name"] = names.get(i["organization_id"])
    return items


def get_invoice(
    invoice_id: UUID,
    *,
    organization_id: UUID | None = None,
    for_institution: bool = False,
    with_name: bool = True,
) -> dict[str, Any]:
    with platform_session() as session:
        row = session.execute(text(_INVOICE_SQL + " WHERE i.id = :id"), {"id": invoice_id}).first()
        if (
            row is None
            or (organization_id is not None and row.organization_id != organization_id)
            or (for_institution and row.status == "draft")
        ):
            raise AppError(404, "INVOICE_NOT_FOUND", "Invoice not found")
        out = _shape(session, row, detail=True)
    if not for_institution and with_name:  # the name costs a call to the LMS: skip it when unused
        out["organization_name"] = _names({out["organization_id"]}).get(out["organization_id"])
    return out


def _names(ids: set[str]) -> dict[str, str]:
    if not ids:
        return {}
    try:
        page = lms_client.list_organizations(
            q=None, status=None, page=1, page_size=100, ids=",".join(sorted(ids))
        )
        return {str(o["id"]): str(o["name"]) for o in page.get("items", [])}
    except AppError:
        logger.warning("could not look up institution names for invoices")
        return {}


# --------------------------------------------------------------------------- writing invoices
def _audit(
    session: Any, actor: PlatformActor | None, action: str, org_id: UUID, invoice_id: UUID,
    *, request_ip: str | None = None, correlation_id: str | None = None, reason: str | None = None,
    **after: Any,
) -> None:  # fmt: skip
    write_audit_event(
        session,
        AuditEvent(
            action=action, resource_type="invoice", resource_id=invoice_id, organization_id=org_id,
            actor_user_id=actor.user_id if actor else None, request_id=correlation_id,
            ip_address=request_ip, after_values=after or None, reason=reason,
        ),
    )  # fmt: skip


def _tax_amount(subtotal: int, rate_bp: int) -> int:
    return (subtotal * rate_bp + 5000) // 10000  # half up, to the minor unit


def _write_lines_and_taxes(
    session: Any,
    invoice_id: UUID,
    lines: list[dict[str, Any]],
    taxes: list[dict[str, Any]],
) -> tuple[int, int]:
    if not lines:
        raise AppError(422, "INVOICE_NEEDS_LINES", "Add at least one line")
    session.execute(text("DELETE FROM invoice_lines WHERE invoice_id = :i"), {"i": invoice_id})
    session.execute(text("DELETE FROM invoice_taxes WHERE invoice_id = :i"), {"i": invoice_id})
    subtotal = 0
    for i, line in enumerate(lines):
        qty, unit = int(line.get("quantity", 1)), int(line["unit_minor"])
        subtotal += qty * unit
        session.execute(
            text(
                "INSERT INTO invoice_lines (invoice_id, description, quantity, unit_minor, amount_minor, sort_order)"
                " VALUES (:i, :d, :q, :u, :a, :o)"
            ),
            {
                "i": invoice_id,
                "d": line["description"].strip(),
                "q": qty,
                "u": unit,
                "a": qty * unit,
                "o": i,
            },
        )
    tax_total = 0
    for i, tax in enumerate(taxes):
        amount = _tax_amount(subtotal, int(tax["rate_bp"]))
        tax_total += amount
        session.execute(
            text(
                "INSERT INTO invoice_taxes (invoice_id, name, rate_bp, amount_minor, sort_order)"
                " VALUES (:i, :n, :r, :a, :o)"
            ),
            {
                "i": invoice_id,
                "n": tax["name"].strip(),
                "r": int(tax["rate_bp"]),
                "a": amount,
                "o": i,
            },
        )
    session.execute(
        text(
            "UPDATE invoices SET subtotal_minor = :s, tax_minor = :t, total_minor = :s + :t WHERE id = :i"
        ),
        {"s": subtotal, "t": tax_total, "i": invoice_id},
    )
    return subtotal, tax_total


def _default_taxes(session: Any) -> list[dict[str, Any]]:
    return [
        {"name": t.name, "rate_bp": t.rate_bp}
        for t in session.execute(
            text(
                "SELECT name, rate_bp FROM billing_taxes WHERE is_default ORDER BY sort_order, name"
            )
        )
    ]


def create_invoice(
    actor: PlatformActor | None, organization_id: UUID, *, plan_id: UUID | None,
    lines: list[dict[str, Any]] | None, taxes: list[dict[str, Any]] | None, bill_to: str | None,
    notes: str | None, currency: str | None, period_start: datetime | None,
    period_end: datetime | None, request_id: UUID | None = None, issue: bool = False,
    request_ip: str | None = None, correlation_id: str | None = None, notify: bool = True,
    due_days: int | None = None,
) -> dict[str, Any]:  # fmt: skip
    """A draft invoice (or an issued one when `issue`). With no lines the plan's price is used.
    `taxes=None` means the configured default taxes; an empty list means no tax."""
    with platform_session() as session:
        cfg = _config(session)
        plan = None
        if plan_id is not None:
            plan = session.execute(
                text("SELECT name, price_minor, currency FROM plans WHERE id = :id"),
                {"id": plan_id},
            ).first()
            if plan is None:
                raise AppError(404, "PLAN_NOT_FOUND", "Plan not found")
        if not lines:
            if plan is None:
                raise AppError(422, "INVOICE_NEEDS_LINES", "Add at least one line")
            lines = [
                {
                    "description": f"{plan.name} plan",
                    "quantity": 1,
                    "unit_minor": int(plan.price_minor),
                }
            ]
        code = (currency or (plan.currency if plan else None) or cfg["currency"]).strip().upper()
        row = session.execute(
            text(
                "INSERT INTO invoices (organization_id, plan_id, request_id, currency, bill_to, notes,"
                " period_start, period_end, created_by) VALUES (:org, :plan, :req, :cur, :bt, :n, :ps, :pe, :by)"
                " RETURNING id"
            ),
            {"org": organization_id, "plan": plan_id, "req": request_id, "cur": code, "bt": bill_to or None, "n": notes or None, "ps": period_start, "pe": period_end, "by": actor.user_id if actor else None},
        ).one()  # fmt: skip
        _write_lines_and_taxes(
            session, row.id, lines, _default_taxes(session) if taxes is None else taxes
        )
        _audit(session, actor, "invoice.created", organization_id, row.id, request_ip=request_ip, correlation_id=correlation_id, currency=code)  # fmt: skip
    return issue_invoice(actor, row.id, request_ip=request_ip, correlation_id=correlation_id, notify=notify, due_days=due_days) if issue else get_invoice(row.id)  # fmt: skip


def update_draft(
    actor: PlatformActor, invoice_id: UUID, *, lines: list[dict[str, Any]],
    taxes: list[dict[str, Any]], bill_to: str | None, notes: str | None,
    period_start: datetime | None, period_end: datetime | None, request_ip: str | None,
    correlation_id: str | None,
) -> dict[str, Any]:  # fmt: skip
    with platform_session() as session:
        row = session.execute(
            text("SELECT organization_id, status FROM invoices WHERE id = :i FOR UPDATE"),
            {"i": invoice_id},
        ).first()
        if row is None:
            raise AppError(404, "INVOICE_NOT_FOUND", "Invoice not found")
        if row.status != "draft":
            raise AppError(409, "INVOICE_NOT_DRAFT", "Only a draft invoice can be edited")
        session.execute(
            text(
                "UPDATE invoices SET bill_to = :bt, notes = :n, period_start = :ps, period_end = :pe WHERE id = :i"
            ),
            {
                "bt": bill_to or None,
                "n": notes or None,
                "ps": period_start,
                "pe": period_end,
                "i": invoice_id,
            },
        )
        _write_lines_and_taxes(session, invoice_id, lines, taxes)
        _audit(session, actor, "invoice.updated", row.organization_id, invoice_id, request_ip=request_ip, correlation_id=correlation_id)  # fmt: skip
    return get_invoice(invoice_id)


def _next_number(session: Any, prefix: str) -> str:
    year = session.execute(
        text("SELECT extract(year FROM now() AT TIME ZONE 'UTC')::int")
    ).scalar_one()
    number = session.execute(
        text(
            "INSERT INTO invoice_counters (year, last_number) VALUES (:y, 1)"
            " ON CONFLICT (year) DO UPDATE SET last_number = invoice_counters.last_number + 1"
            " RETURNING last_number"
        ),
        {"y": year},
    ).scalar_one()
    return f"{prefix}-{year}-{number:04d}"


def issue_invoice(
    actor: PlatformActor | None, invoice_id: UUID, *, request_ip: str | None = None,
    correlation_id: str | None = None, notify: bool = True, due_days: int | None = None,
) -> dict[str, Any]:  # fmt: skip
    """Issue a draft. `due_days` overrides the platform's default payment term for this invoice."""
    with platform_session() as session:
        row = session.execute(
            text(
                "SELECT organization_id, status, total_minor FROM invoices WHERE id = :i FOR UPDATE"
            ),
            {"i": invoice_id},
        ).first()
        if row is None:
            raise AppError(404, "INVOICE_NOT_FOUND", "Invoice not found")
        if row.status != "draft":
            raise AppError(409, "INVOICE_NOT_DRAFT", "This invoice was already issued")
        cfg = _config(session)
        number = _next_number(session, cfg["invoice_prefix"])
        company = [
            {"section": f.section, "label": f.label, "value": f.value}
            for f in session.execute(
                text(
                    "SELECT section, label, value FROM billing_fields WHERE show_on_invoice ORDER BY section, sort_order"
                )
            )
        ]
        paid_now = int(row.total_minor) == 0  # a free invoice needs no payment
        session.execute(
            text(
                "UPDATE invoices SET number = :n, status = :st, issued_at = now(),"
                " due_at = now() + make_interval(days => :d), company_snapshot = CAST(:c AS jsonb),"
                " paid_at = CASE WHEN :st = 'paid' THEN now() END WHERE id = :i"
            ),
            {
                "n": number,
                "st": "paid" if paid_now else "issued",
                "d": int(due_days if due_days is not None else cfg["due_days"]),
                "c": json.dumps(company),
                "i": invoice_id,
            },
        )
        _audit(session, actor, "invoice.issued", row.organization_id, invoice_id, request_ip=request_ip, correlation_id=correlation_id, price_minor=int(row.total_minor))  # fmt: skip
    detail = get_invoice(invoice_id, with_name=actor is not None)
    if notify:
        _notify(detail, "issued")
    return detail


def void_invoice(
    actor: PlatformActor | None, invoice_id: UUID, *, reason: str, request_ip: str | None,
    correlation_id: str | None, request_status: str = "cancelled",
) -> dict[str, Any]:  # fmt: skip
    with platform_session() as session:
        row = session.execute(
            text(
                "SELECT organization_id, status,"
                " COALESCE((SELECT sum(amount_minor) FROM payments p WHERE p.invoice_id = i.id), 0) AS paid"
                " FROM invoices i WHERE id = :i FOR UPDATE"
            ),
            {"i": invoice_id},
        ).first()
        if row is None:
            raise AppError(404, "INVOICE_NOT_FOUND", "Invoice not found")
        if row.status == "void":
            raise AppError(409, "INVOICE_ALREADY_VOID", "This invoice is already void")
        if int(row.paid) != 0:
            raise AppError(
                409,
                "INVOICE_HAS_PAYMENTS",
                "Reverse the payments before voiding the invoice",
            )
        session.execute(
            text(
                "UPDATE invoices SET status = 'void', voided_at = now(), void_reason = :r WHERE id = :i"
            ),
            {"r": reason, "i": invoice_id},
        )
        # A request that was waiting for this invoice is closed with it.
        session.execute(
            text(
                "UPDATE plan_requests SET status = :rs, decided_by = :a, decided_at = now(),"
                " decision_reason = :dr WHERE invoice_id = :i AND status = 'awaiting_payment'"
            ),
            {
                "i": invoice_id,
                "rs": request_status,
                "a": actor.user_id if actor else None,
                "dr": reason if request_status == "rejected" else "Invoice voided",
            },
        )
        _audit(session, actor, "invoice.voided", row.organization_id, invoice_id, request_ip=request_ip, correlation_id=correlation_id, reason=reason)  # fmt: skip
    _release_overrides(invoice_id, actor, "void")
    return get_invoice(invoice_id)


# --------------------------------------------------------------------------- payments
def record_payment(
    actor: PlatformActor | None, invoice_id: UUID, *, amount_minor: int, paid_on: date, method: str,
    reference: str | None, note: str | None, request_ip: str | None, correlation_id: str | None,
    gateway_payment_id: str | None = None,
) -> dict[str, Any]:  # fmt: skip
    if method not in METHODS:
        raise AppError(422, "INVALID_METHOD", "Choose a payment method from the list")
    if amount_minor <= 0:
        raise AppError(422, "INVALID_AMOUNT", "The amount must be more than zero")
    if paid_on > datetime.now(UTC).date() + timedelta(days=1):
        raise AppError(422, "INVALID_DATE", "The payment date cannot be in the future")
    with platform_session() as session:
        inv = session.execute(
            text(
                "SELECT organization_id, status, total_minor,"
                " COALESCE((SELECT sum(amount_minor) FROM payments p WHERE p.invoice_id = i.id), 0) AS paid"
                " FROM invoices i WHERE id = :i FOR UPDATE"
            ),
            {"i": invoice_id},
        ).first()
        if inv is None:
            raise AppError(404, "INVOICE_NOT_FOUND", "Invoice not found")
        if inv.status != "issued":
            raise AppError(
                409,
                "INVOICE_NOT_PAYABLE",
                "Payments can only be recorded on an issued, unpaid invoice",
            )
        outstanding = int(inv.total_minor) - int(inv.paid)
        if amount_minor > outstanding:
            raise AppError(422, "OVERPAYMENT", "That is more than the amount still due")
        try:
            with (
                session.begin_nested()
            ):  # a duplicate gateway payment must not poison the outer transaction
                pay = session.execute(
                    text(
                        "INSERT INTO payments (invoice_id, amount_minor, paid_on, method, reference, note, recorded_by, gateway_payment_id)"
                        " VALUES (:i, :a, :d, :m, :r, :n, :by, :g) RETURNING id"
                    ),
                    {"i": invoice_id, "a": amount_minor, "d": paid_on, "m": method, "r": reference or None, "n": note or None, "by": actor.user_id if actor else None, "g": gateway_payment_id},
                ).one()  # fmt: skip
        except IntegrityError:
            raise AppError(
                409, "PAYMENT_ALREADY_RECORDED", "This payment was already recorded"
            ) from None
        settled = amount_minor == outstanding
        if settled:
            session.execute(
                text("UPDATE invoices SET status = 'paid', paid_at = now() WHERE id = :i"),
                {"i": invoice_id},
            )
        _audit(session, actor, "payment.recorded", inv.organization_id, pay.id, request_ip=request_ip, correlation_id=correlation_id, method=method, price_minor=amount_minor, outcome="gateway" if gateway_payment_id else "manual")  # fmt: skip
    detail = get_invoice(invoice_id, with_name=actor is not None)
    if settled:
        _after_paid(actor, detail, request_ip, correlation_id)
    # In an online settle this runs after the payer has their answer (see core/deferred.py).
    deferred.run_later(lambda: _notify(detail, "payment"))
    return detail


def reverse_payment(
    actor: PlatformActor | None, invoice_id: UUID, payment_id: UUID, *, reason: str,
    request_ip: str | None, correlation_id: str | None,
) -> dict[str, Any]:  # fmt: skip
    with platform_session() as session:
        inv = session.execute(
            text("SELECT organization_id, status FROM invoices WHERE id = :i FOR UPDATE"),
            {"i": invoice_id},
        ).first()
        pay = session.execute(
            text(
                "SELECT amount_minor, paid_on, method FROM payments WHERE id = :p AND invoice_id = :i"
            ),
            {"p": payment_id, "i": invoice_id},
        ).first()
        if inv is None or pay is None:
            raise AppError(404, "PAYMENT_NOT_FOUND", "Payment not found")
        if inv.status == "void":
            raise AppError(409, "INVOICE_ALREADY_VOID", "This invoice is void")
        if int(pay.amount_minor) <= 0:
            raise AppError(409, "NOT_REVERSIBLE", "A reversal cannot be reversed")
        try:
            rev = session.execute(
                text(
                    "INSERT INTO payments (invoice_id, amount_minor, paid_on, method, note, reverses_payment_id, recorded_by)"
                    " VALUES (:i, :a, CURRENT_DATE, :m, :n, :p, :by) RETURNING id"
                ),
                {"i": invoice_id, "a": -int(pay.amount_minor), "m": pay.method, "n": reason, "p": payment_id, "by": actor.user_id if actor else None},
            ).one()  # fmt: skip
        except IntegrityError:
            raise AppError(409, "ALREADY_REVERSED", "This payment was already reversed") from None
        if inv.status == "paid":
            session.execute(
                text("UPDATE invoices SET status = 'issued', paid_at = NULL WHERE id = :i"),
                {"i": invoice_id},
            )
        _audit(session, actor, "payment.reversed", inv.organization_id, rev.id, request_ip=request_ip, correlation_id=correlation_id, reason=reason, price_minor=int(pay.amount_minor))  # fmt: skip
    if inv.status == "paid":
        _release_overrides(invoice_id, actor, "reverse")
    return get_invoice(invoice_id, with_name=actor is not None)


def _release_overrides(invoice_id: UUID, actor: PlatformActor | None, what: str) -> None:
    """A void or a payment reversal changes what a license override bought on this invoice.

    The invoice change is already saved; a failure here is logged and never undoes it."""
    from app.platform_admin import licenses  # local: licenses imports this module

    try:
        if what == "void":
            licenses.revoke_for_void(invoice_id, actor=actor)
        else:
            licenses.hold_again(invoice_id, actor=actor)
    except Exception:
        logger.warning("could not update the license override after %s", what, exc_info=True)


def _after_paid(
    actor: PlatformActor | None,
    invoice: dict[str, Any],
    request_ip: str | None,
    correlation_id: str | None,
) -> None:
    """A fully paid invoice releases the plan request or the license override waiting for it."""
    from app.platform_admin import (  # local: these import this module
        licenses,
        plan_requests,
    )

    try:
        licenses.activate_paid(UUID(invoice["id"]), actor=actor)
    except Exception:  # the overdue-sweep safety net activates it within a minute
        logger.warning("could not activate the override after payment", exc_info=True)
    if not invoice["request_id"]:
        return

    try:
        plan_requests.apply_after_payment(
            actor,
            UUID(invoice["request_id"]),
            request_ip=request_ip,
            correlation_id=correlation_id,
        )
    except Exception:  # payment is saved; reverse and re-record it to retry applying the plan
        logger.warning("could not apply the plan after payment", exc_info=True)


# --------------------------------------------------------------------------- mail
def _money(minor: int, currency: str) -> str:
    return f"{currency} {minor / 100:,.2f}"


def _recipients(org_id: str) -> tuple[str, list[str]]:
    try:
        detail = lms_client.get_organization(UUID(org_id))
    except AppError:
        return "your institution", []
    return (
        str(detail.get("name") or "your institution"),
        [str(a["email"]) for a in detail.get("admins", []) if a.get("state") == "active"],
    )


def _notify(invoice: dict[str, Any], kind: str) -> bool:
    name, emails = _recipients(invoice["organization_id"])
    if not emails:
        return False
    return plan_mail.invoice_notice(
        to=emails, organization=name, kind=kind, number=invoice["number"] or "",
        total=_money(invoice["total_minor"], invoice["currency"]),
        outstanding=_money(invoice["outstanding_minor"], invoice["currency"]),
        due_at=invoice["due_at"],
    )  # fmt: skip


def send_overdue_notices() -> int:
    """Once per invoice, e-mail the institution admins when it passes its due time unpaid."""
    sent = 0
    with platform_session() as session:
        ids = [
            r.id
            for r in session.execute(
                text(
                    "SELECT i.id FROM invoices i WHERE i.status = 'issued' AND i.due_at < now()"
                    " AND NOT EXISTS (SELECT 1 FROM invoice_notices n WHERE n.invoice_id = i.id AND n.kind = 'overdue')"
                    " LIMIT 50"
                )
            )
        ]
    for invoice_id in ids:
        detail = get_invoice(invoice_id)
        name, emails = _recipients(detail["organization_id"])
        ok = bool(emails) and plan_mail.invoice_notice(
            to=emails, organization=name, kind="overdue", number=detail["number"] or "",
            total=_money(detail["total_minor"], detail["currency"]),
            outstanding=_money(detail["outstanding_minor"], detail["currency"]), due_at=detail["due_at"],
        )  # fmt: skip
        if emails and not ok:
            continue  # mail not ready: try on the next pass
        with platform_session() as session:
            session.execute(
                text(
                    "INSERT INTO invoice_notices (invoice_id, kind) VALUES (:i, 'overdue') ON CONFLICT DO NOTHING"
                ),
                {"i": invoice_id},
            )
        sent += 1 if emails else 0
    return sent
