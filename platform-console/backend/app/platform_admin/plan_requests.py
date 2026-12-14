# ruff: noqa: E501  (long SQL strings and docstring lines)
"""Plan requests (Phase 5): an institution admin asks to renew, upgrade or downgrade; a Super Admin
approves (the plan is applied with the existing renewal / plan-change logic) or rejects.

Two halves share this module:

* the INSTITUTION half is called by the LMS over the signed link (`api/v1/internal_institution.py`)
  and trusts the LMS for who is asking (it has already authenticated that admin);
* the SUPER ADMIN half is behind `subscription.view` / `subscription.manage`.

Rules
* One open (pending) request per institution; asking again means cancelling the first.
* `renew` always means "the plan the institution is on now"; `change` names another visible plan.
* Approving applies the plan FIRST, and only then marks the request approved, so a refused renewal
  (still expired from the old date, suspended, ...) leaves the request pending for another try.
"""

import logging
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.audit.writer import AuditEvent, write_audit_event
from app.core import deferred
from app.core.exceptions import AppError
from app.database.platform import platform_session
from app.platform_admin import (
    billing,
    entitlements,
    lifecycle,
    lms_client,
    plan_mail,
    plans,
    purchase_rules,
)
from app.platform_admin.actor import PlatformActor

logger = logging.getLogger("app.platform_admin.plan_requests")

_REQUEST_SQL = (
    "SELECT r.id, r.organization_id, r.kind, r.status, r.note, r.requested_by_name,"
    " r.requested_by_email, r.requested_at, r.decided_at, r.decision_reason,"
    " p.id AS plan_id, p.code AS plan_code, p.name AS plan_name,"
    " p.price_minor AS plan_price_minor, p.currency AS plan_currency,"
    " cp.code AS current_plan_code, cp.name AS current_plan_name,"
    " r.invoice_id, inv.number AS invoice_number, r.source"
    " FROM plan_requests r JOIN plans p ON p.id = r.plan_id"
    " LEFT JOIN plans cp ON cp.id = r.current_plan_id"
    " LEFT JOIN invoices inv ON inv.id = r.invoice_id"
)


def _shape(row: Any, *, include_requester: bool) -> dict[str, Any]:
    out = {
        "id": str(row.id),
        "organization_id": str(row.organization_id),
        "kind": row.kind,
        "status": row.status,
        "note": row.note,
        "plan_id": str(row.plan_id),
        "plan_code": row.plan_code,
        "plan_name": row.plan_name,
        "plan_price_minor": int(row.plan_price_minor),
        "plan_currency": row.plan_currency,
        "current_plan_code": row.current_plan_code,
        "current_plan_name": row.current_plan_name,
        "requested_at": row.requested_at.isoformat(),
        "decided_at": row.decided_at.isoformat() if row.decided_at else None,
        "decision_reason": row.decision_reason,
        "invoice_id": str(row.invoice_id) if row.invoice_id else None,
        "invoice_number": row.invoice_number,
        "source": row.source,
    }
    if include_requester:
        out["requested_by_name"] = row.requested_by_name
        out["requested_by_email"] = row.requested_by_email
    return out


def _audit(
    session: Any,
    actor_id: UUID | None,
    action: str,
    org_id: UUID,
    request_id: UUID,
    **after: Any,
) -> None:
    reason = after.pop("reason", None)
    write_audit_event(
        session,
        AuditEvent(
            action=action,
            resource_type="plan_request",
            resource_id=request_id,
            organization_id=org_id,
            actor_user_id=actor_id,
            after_values=after or None,
            reason=reason,
        ),
    )


# --------------------------------------------------------------------------- institution half
def _visible_plans(session: Any, org_id: UUID | None = None) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    override = None
    if org_id is not None:
        override = session.execute(
            text(
                "SELECT purchase_method FROM institution_purchase_policy WHERE organization_id = :o"
            ),
            {"o": org_id},
        ).scalar_one_or_none()
    rows = session.execute(
        text(
            "SELECT id FROM plans WHERE status = 'active' AND visible_to_institutions"
            " ORDER BY price_minor, lower(name)"
        )
    ).all()
    for plan in plans._load_plans(session, [row.id for row in rows]):
        out.append(
            {
                "id": str(plan["id"]),
                "code": plan["code"],
                "name": plan["name"],
                "description": plan["description"],
                "price_minor": int(plan["price_minor"]),
                "currency": plan["currency"],
                "term_seconds": plan["term_seconds"],
                "export_when_restricted": bool(plan["export_when_restricted"]),
                "can_request": purchase_rules.allows_approval(plan["purchase_method"], override),
                "can_buy_now": purchase_rules.allows_self_serve(plan["purchase_method"], override)
                and int(plan["price_minor"]) > 0,
                "features": [
                    {
                        "key": f["key"],
                        "name": f["name"],
                        "description": f["description"],
                        "portal": f["portal"],
                        "status": f["status"],
                    }
                    for f in plan["features"]
                    if f["included"]
                ],
                "limits": [
                    {
                        "key": lim["key"],
                        "name": lim["name"],
                        "unit": lim["unit"],
                        "value": lim["value"],
                    }
                    for lim in plan["limits"]
                ],
            }
        )
    return out


def recent_for_organization(org_id: UUID, limit: int = 10) -> list[dict[str, Any]]:
    """An institution's latest requests (newest first), for the Institution 360 view."""
    with platform_session() as session:
        rows = session.execute(
            text(
                _REQUEST_SQL
                + " WHERE r.organization_id = :org ORDER BY r.requested_at DESC LIMIT :n"
            ),
            {"org": org_id, "n": limit},
        ).all()
    return [_shape(r, include_requester=True) for r in rows]


def institution_overview(org_id: UUID) -> dict[str, Any]:
    """Everything the institution's "My plan" page needs from the console."""
    with platform_session() as session:  # one connection for the whole page
        subscription = lifecycle._detail(session, org_id)
        visible = _visible_plans(session, org_id)
        rows = session.execute(
            text(
                _REQUEST_SQL
                + " WHERE r.organization_id = :org ORDER BY r.requested_at DESC LIMIT 10"
            ),
            {"org": org_id},
        ).all()
    requests = [_shape(r, include_requester=False) for r in rows]
    return {
        "subscription": subscription,
        "plans": visible,
        "pending_request": next(
            (r for r in requests if r["status"] in ("pending", "awaiting_payment")),
            None,
        ),
        "requests": requests,
    }


def create_request(
    org_id: UUID,
    *,
    kind: str,
    plan_id: UUID | None,
    note: str | None,
    requester_name: str,
    requester_email: str,
) -> dict[str, Any]:
    if kind not in ("renew", "change"):
        raise AppError(422, "INVALID_REQUEST_KIND", "Choose renew or change")
    with platform_session() as session:
        sub = session.execute(
            text(
                "SELECT s.plan_id, s.term_end, s.status FROM subscriptions s WHERE s.organization_id = :org"
            ),
            {"org": org_id},
        ).first()
        if sub is None:
            raise AppError(404, "SUBSCRIPTION_NOT_FOUND", "This institution has no plan yet")
        override = session.execute(
            text(
                "SELECT purchase_method FROM institution_purchase_policy WHERE organization_id = :o"
            ),
            {"o": org_id},
        ).scalar_one_or_none()
        if override == "blocked":
            raise AppError(
                409,
                "REQUESTS_OFF",
                "Plan requests are turned off for your institution. Contact your provider.",
            )
        if kind == "renew":
            if sub.term_end is None:
                raise AppError(
                    409,
                    "NO_TERM_TO_RENEW",
                    "Your plan has no end date, so there is nothing to renew",
                )
            target = sub.plan_id
        else:
            if plan_id is None:
                raise AppError(422, "PLAN_REQUIRED", "Choose the plan you want")
            target = plan_id
            chosen = session.execute(
                text("SELECT status, visible_to_institutions FROM plans WHERE id = :id"),
                {"id": plan_id},
            ).first()
            if chosen is None or chosen.status != "active" or not chosen.visible_to_institutions:
                raise AppError(422, "PLAN_NOT_AVAILABLE", "That plan is not available")
            if plan_id == sub.plan_id:
                raise AppError(409, "SAME_PLAN", "That is your current plan. Choose Renew instead")
            method = session.execute(
                text("SELECT purchase_method FROM plans WHERE id = :id"),
                {"id": plan_id},
            ).scalar_one()
            if not purchase_rules.allows_approval(method, override):
                raise AppError(409, "BUY_ONLINE_ONLY", "This plan is bought online. Use Buy now.")
        try:
            row = session.execute(
                text(
                    "INSERT INTO plan_requests (organization_id, kind, plan_id, current_plan_id, note,"
                    " requested_by_name, requested_by_email) VALUES (:org, :kind, :plan, :cur, :note, :n, :e)"
                    " RETURNING id"
                ),
                {"org": org_id, "kind": kind, "plan": target, "cur": sub.plan_id, "note": note or None, "n": requester_name[:200], "e": requester_email.lower()},
            ).one()  # fmt: skip
        except IntegrityError:
            raise AppError(
                409,
                "REQUEST_PENDING",
                "You already have a request waiting. Cancel it to send a new one",
            ) from None
        _audit(session, None, "plan_request.created", org_id, row.id, request_kind=kind)
        shaped = _shape(
            session.execute(text(_REQUEST_SQL + " WHERE r.id = :id"), {"id": row.id}).one(),
            include_requester=False,
        )
    _notify_submitted(org_id, shaped)
    return shaped


def _notify_submitted(org_id: UUID, request: dict[str, Any]) -> None:
    try:
        name = str(lms_client.get_organization(org_id).get("name") or "An institution")
    except AppError:
        name = "An institution"
    plan_mail.request_submitted(
        organization=name,
        kind=request["kind"],
        plan=request["plan_name"],
        note=request["note"],
    )


def _withdraw_awaiting_payment(org_id: UUID, request_id: UUID) -> dict[str, Any] | None:
    """An approved request that waits for its invoice to be paid: void the unpaid invoice and close the
    request with it (one transaction inside `billing.void_invoice`). None when the request is not in
    that state. A payment on the invoice blocks it: reversing money is a decision for the provider."""
    with platform_session() as session:
        row = session.execute(
            text(
                "SELECT invoice_id FROM plan_requests"
                " WHERE id = :id AND organization_id = :org AND status = 'awaiting_payment'"
            ),
            {"id": request_id, "org": org_id},
        ).first()
    if row is None or row.invoice_id is None:
        return None
    try:
        billing.void_invoice(
            None, row.invoice_id, reason="Withdrawn by the institution",
            request_ip=None, correlation_id=None,
        )  # fmt: skip
    except AppError as exc:
        if exc.code == "INVOICE_HAS_PAYMENTS":
            raise AppError(
                409, "REQUEST_HAS_PAYMENT",
                "A payment was already recorded for this request, so it can no longer be withdrawn."
                " Contact your provider.",
            ) from exc  # fmt: skip
        if exc.code != "INVOICE_ALREADY_VOID":
            raise
    with platform_session() as session:
        _audit(session, None, "plan_request.withdrawn", org_id, request_id)
        return _shape(
            session.execute(text(_REQUEST_SQL + " WHERE r.id = :id"), {"id": request_id}).one(),
            include_requester=False,
        )


def cancel_request(org_id: UUID, request_id: UUID) -> dict[str, Any]:
    withdrawn = _withdraw_awaiting_payment(org_id, request_id)
    if withdrawn is not None:
        return withdrawn
    with platform_session() as session:
        row = session.execute(
            text(
                "UPDATE plan_requests SET status = 'cancelled', decided_at = now()"
                " WHERE id = :id AND organization_id = :org AND status = 'pending' RETURNING id"
            ),
            {"id": request_id, "org": org_id},
        ).first()
        if row is None:
            raise AppError(404, "REQUEST_NOT_FOUND", "There is no waiting request to cancel")
        _audit(session, None, "plan_request.cancelled", org_id, request_id)
        return _shape(
            session.execute(text(_REQUEST_SQL + " WHERE r.id = :id"), {"id": request_id}).one(),
            include_requester=False,
        )


# --------------------------------------------------------------------------- super admin half
def list_requests(status: str | None) -> list[dict[str, Any]]:
    where = "WHERE r.status = :status" if status else ""
    with platform_session() as session:
        rows = session.execute(
            text(
                f"{_REQUEST_SQL} {where} ORDER BY (r.status = 'pending') DESC, r.requested_at DESC LIMIT 200"
            ),
            {"status": status} if status else {},
        ).all()
    items = [_shape(r, include_requester=True) for r in rows]
    names: dict[str, str] = {}
    ids = sorted({i["organization_id"] for i in items})
    if ids:
        try:
            page = lms_client.list_organizations(
                q=None, status=None, page=1, page_size=100, ids=",".join(ids)
            )
            names = {str(o["id"]): str(o["name"]) for o in page.get("items", [])}
        except AppError:
            logger.warning("could not look up institution names for the requests list")
    for item in items:
        item["organization_name"] = names.get(item["organization_id"])
    return items


def count_pending() -> int:
    with platform_session() as session:
        return int(
            session.execute(
                text("SELECT count(*) FROM plan_requests WHERE status = 'pending'")
            ).scalar_one()
        )


def _claim(
    request_id: UUID,
    new_status: str,
    actor: PlatformActor | None,
    reason: str | None,
    from_status: str = "pending",
) -> Any:
    """Atomically move a request out of `from_status` (pending by default) to `new_status`; refuse
    when someone else already did."""
    with platform_session() as session:
        row = session.execute(
            text(
                "UPDATE plan_requests SET status = :s, decided_by = :a, decided_at = now(),"
                " decision_reason = :r WHERE id = :id AND status = :from_status"
                " RETURNING id, organization_id, kind, plan_id, requested_by_name, requested_by_email,"
                " invoice_id"
            ),
            {
                "s": new_status,
                "a": actor.user_id if actor else None,
                "r": reason,
                "id": request_id,
                "from_status": from_status,
            },
        ).first()
        if row is None:
            exists = session.execute(
                text("SELECT status FROM plan_requests WHERE id = :id"),
                {"id": request_id},
            ).first()
            if exists is None:
                raise AppError(404, "REQUEST_NOT_FOUND", "Request not found")
            raise AppError(
                409,
                "REQUEST_ALREADY_DECIDED",
                f"This request was already {exists.status}",
            )
        return row


def _release(request_id: UUID, to_status: str = "pending") -> None:
    """Put a claimed request back (to pending by default) after the plan could not be applied."""
    with platform_session() as session:
        session.execute(
            text(
                "UPDATE plan_requests SET status = :s, decided_by = NULL, decided_at = NULL,"
                " decision_reason = NULL WHERE id = :id"
            ),
            {"id": request_id, "s": to_status},
        )


def _plan_name(plan_id: UUID) -> str:
    with platform_session() as session:
        return str(
            session.execute(
                text("SELECT name FROM plans WHERE id = :id"), {"id": plan_id}
            ).scalar_one()
        )


def _price(plan_id: UUID) -> int:
    with platform_session() as session:
        return int(
            session.execute(
                text("SELECT price_minor FROM plans WHERE id = :id"), {"id": plan_id}
            ).scalar_one()
        )


def _parse(value: Any) -> datetime | None:
    return datetime.fromisoformat(value) if isinstance(value, str) else None


def _apply(
    actor: PlatformActor | None,
    claimed: Any,
    *,
    from_now: bool,
    reason: str | None,
    correlation_id: str | None,
    request_ip: str | None,
) -> None:
    org_id: UUID = claimed.organization_id
    if claimed.kind == "renew":
        lifecycle.renew(
            actor, org_id, from_now=from_now, reason=reason or "Approved plan request",
            request_id=correlation_id, ip=request_ip,
        )  # fmt: skip
    else:
        _change_plan(actor, org_id, claimed.plan_id, request_id=correlation_id, ip=request_ip)


def _raise_invoice(
    actor: PlatformActor,
    claimed: Any,
    request_id: UUID,
    *,
    for_applied_term: bool,
    correlation_id: str | None,
    request_ip: str | None,
) -> dict[str, Any]:
    """Issue the invoice for the plan the request is about and link it to the request. After an
    immediate activation it carries the term that was just applied; a held request has no term yet."""
    start = end = None
    if for_applied_term:
        sub = lifecycle.get_subscription(claimed.organization_id) or {}
        start, end = _parse(sub.get("term_start")), _parse(sub.get("term_end"))
    invoice = billing.create_invoice(
        actor, claimed.organization_id, plan_id=claimed.plan_id, lines=None, taxes=None,
        bill_to=None, notes=None, currency=None, period_start=start, period_end=end,
        request_id=request_id, issue=True, request_ip=request_ip, correlation_id=correlation_id,
    )  # fmt: skip
    with platform_session() as session:
        session.execute(
            text("UPDATE plan_requests SET invoice_id = :i WHERE id = :r"),
            {"i": UUID(invoice["id"]), "r": request_id},
        )
    return invoice


def approve(
    actor: PlatformActor,
    request_id: UUID,
    *,
    from_now: bool,
    reason: str | None,
    request_ip: str | None,
    correlation_id: str | None,
    hold_until_paid: bool = False,
) -> dict[str, Any]:
    """Apply the plan at once and raise an invoice to be paid within its due days; or, with
    `hold_until_paid`, raise the invoice first and apply the plan only when it is fully paid.
    A free plan never waits and gets no invoice."""
    existing = get_request(request_id)
    priced = _price(UUID(existing["plan_id"])) > 0
    hold = hold_until_paid and priced
    claimed = _claim(request_id, "awaiting_payment" if hold else "approved", actor, reason)
    org_id: UUID = claimed.organization_id
    invoice: dict[str, Any] | None = None
    invoice_failed = False
    if hold:
        try:
            invoice = _raise_invoice(
                actor, claimed, request_id, for_applied_term=False,
                correlation_id=correlation_id, request_ip=request_ip,
            )  # fmt: skip
        except Exception:
            _release(request_id)
            raise
    else:
        try:
            _apply(actor, claimed, from_now=from_now, reason=reason, correlation_id=correlation_id, request_ip=request_ip)  # fmt: skip
        except Exception:
            _release(request_id)
            raise
        if priced:
            try:
                invoice = _raise_invoice(
                    actor, claimed, request_id, for_applied_term=True,
                    correlation_id=correlation_id, request_ip=request_ip,
                )  # fmt: skip
            except Exception:
                # The plan is already applied; an invoice can still be raised by hand.
                logger.warning("plan applied but its invoice could not be raised", exc_info=True)
                invoice_failed = True
    with platform_session() as session:
        _audit(
            session, actor.user_id, "plan_request.approved", org_id, request_id,
            request_kind=claimed.kind, request_status="awaiting_payment" if hold else "approved",
            reason=reason,
        )  # fmt: skip
    delivered = plan_mail.request_decided(
        to=claimed.requested_by_email, organization=_org_name(org_id), approved=True,
        plan=_plan_name(claimed.plan_id), reason=None,
        awaiting_invoice=invoice["number"] if hold and invoice else None,
    )  # fmt: skip
    result = get_request(request_id)
    result["email_sent"] = delivered
    result["invoice_failed"] = invoice_failed
    return result


def apply_after_payment(
    actor: PlatformActor | None,
    request_id: UUID,
    *,
    request_ip: str | None,
    correlation_id: str | None,
) -> None:
    """The invoice a request waited on is fully paid: apply the plan (once) and finish the request."""
    claimed = _claim(request_id, "approved", actor, "Paid", from_status="awaiting_payment")
    try:
        try:
            _apply(actor, claimed, from_now=False, reason="Invoice paid", correlation_id=correlation_id, request_ip=request_ip)  # fmt: skip
        except AppError as exc:
            if exc.code != "RENEWAL_STILL_EXPIRED":
                raise
            _apply(actor, claimed, from_now=True, reason="Invoice paid", correlation_id=correlation_id, request_ip=request_ip)  # fmt: skip
    except Exception:
        _release(request_id, "awaiting_payment")
        raise
    sub = lifecycle.get_subscription(claimed.organization_id) or {}
    with platform_session() as session:
        session.execute(
            text("UPDATE invoices SET period_start = :s, period_end = :e WHERE id = :i"),
            {"s": _parse(sub.get("term_start")), "e": _parse(sub.get("term_end")), "i": claimed.invoice_id},
        )  # fmt: skip
        _audit(
            session, actor.user_id if actor else None, "plan_request.approved", claimed.organization_id, request_id,
            request_kind=claimed.kind, request_status="approved", reason="Invoice paid",
        )  # fmt: skip
        # A self-serve purchase that was waiting on this apply (e.g. after the retry button) is done.
        session.execute(
            text(
                "UPDATE plan_purchases SET status = 'settled', settled_at = now(), updated_at = now() WHERE request_id = :r AND status IN ('paid', 'review')"
            ),
            {"r": request_id},
        )
    # In an online settle this runs after the payer has their answer (see core/deferred.py).
    deferred.run_later(
        lambda: plan_mail.request_decided(
            to=claimed.requested_by_email, organization=_org_name(claimed.organization_id),
            approved=True, plan=_plan_name(claimed.plan_id), reason=None,
        )
    )  # fmt: skip


def can_retry_apply(request_status: str, invoice: dict[str, Any] | None) -> str | None:
    """Why the plan cannot be applied again, or None when it can. Pure.

    Only a request that still waits for payment AND whose invoice is fully paid qualifies: that is the
    one state where the money arrived but applying the plan failed."""
    if request_status != "awaiting_payment":
        return "This request is not waiting for payment."
    if invoice is None:
        return "This request has no invoice."
    if invoice["status"] == "void":
        return "The invoice was voided."
    if invoice["outstanding_minor"] > 0 or invoice["status"] != "paid":
        return "The invoice is not fully paid yet."
    return None


def retry_apply(
    actor: PlatformActor,
    request_id: UUID,
    *,
    request_ip: str | None,
    correlation_id: str | None,
) -> dict[str, Any]:
    """Apply the plan of a request whose invoice is paid but whose plan was never applied (the apply
    step failed after the payment was saved). Safe to repeat: the request is claimed atomically, so
    a second call, or a late payment hook, cannot apply the plan twice."""
    existing = get_request(request_id)
    invoice = billing.get_invoice(UUID(existing["invoice_id"])) if existing["invoice_id"] else None
    refusal = can_retry_apply(existing["status"], invoice)
    if refusal is not None:
        raise AppError(409, "REQUEST_NOT_RETRYABLE", refusal)
    apply_after_payment(actor, request_id, request_ip=request_ip, correlation_id=correlation_id)
    return get_request(request_id)


def reject(actor: PlatformActor, request_id: UUID, *, reason: str) -> dict[str, Any]:
    existing = get_request(request_id)
    if existing["status"] == "awaiting_payment" and existing["invoice_id"]:
        # Voiding the waiting invoice closes the request as rejected (refused when money was paid).
        billing.void_invoice(
            actor, UUID(existing["invoice_id"]), reason=reason, request_ip=None,
            correlation_id=None, request_status="rejected",
        )  # fmt: skip
        claimed = _request_row(request_id)
    else:
        claimed = _claim(request_id, "rejected", actor, reason)
    with platform_session() as session:
        _audit(
            session,
            actor.user_id,
            "plan_request.rejected",
            claimed.organization_id,
            request_id,
            request_kind=claimed.kind,
            reason=reason,
        )
    delivered = plan_mail.request_decided(
        to=claimed.requested_by_email, organization=_org_name(claimed.organization_id),
        approved=False, plan=_plan_name(claimed.plan_id), reason=reason,
    )  # fmt: skip
    result = get_request(request_id)
    result["email_sent"] = delivered
    return result


def _request_row(request_id: UUID) -> Any:
    with platform_session() as session:
        return session.execute(
            text(
                "SELECT id, organization_id, kind, plan_id, requested_by_name, requested_by_email,"
                " invoice_id FROM plan_requests WHERE id = :id"
            ),
            {"id": request_id},
        ).one()


def get_request(request_id: UUID) -> dict[str, Any]:
    with platform_session() as session:
        row = session.execute(text(_REQUEST_SQL + " WHERE r.id = :id"), {"id": request_id}).first()
    if row is None:
        raise AppError(404, "REQUEST_NOT_FOUND", "Request not found")
    return _shape(row, include_requester=True)


def _org_name(org_id: UUID) -> str:
    try:
        return str(lms_client.get_organization(org_id).get("name") or "your institution")
    except AppError:
        return "your institution"


def _change_plan(
    actor: PlatformActor | None,
    org_id: UUID,
    plan_id: UUID,
    *,
    request_id: str | None,
    ip: str | None,
) -> None:
    """Move the institution to `plan_id` (a new term from now, ledgered as `plan_change`)."""
    actor_id = actor.user_id if actor else None
    with platform_session() as session:
        entitlements.require_assignable_plan(session, plan_id)
        outcome = entitlements.set_plan(session, org_id, plan_id, actor_id=actor_id)
        if outcome["outcome"] != "unchanged":
            code = session.execute(
                text("SELECT code FROM plans WHERE id = :id"), {"id": plan_id}
            ).scalar_one()
            after: dict[str, Any] = {"plan_code": code, "outcome": outcome["outcome"]}
            if outcome["previous_plan"]:
                after["previous_plan"] = outcome["previous_plan"]
            write_audit_event(
                session,
                AuditEvent(
                    action="subscription.plan_changed", resource_type="organization", resource_id=org_id,
                    organization_id=org_id, actor_user_id=actor_id, request_id=request_id,
                    ip_address=ip, after_values=after,
                ),
            )  # fmt: skip
    if deferred.is_deferring():  # an online payment: push after the receipt, with retries
        entitlements.push_in_background(org_id)
        return
    try:
        entitlements.push_organization(org_id)
    except AppError:
        logger.warning("entitlement push failed after approving a plan request")
