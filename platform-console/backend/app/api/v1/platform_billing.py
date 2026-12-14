"""Super Admin: /platform/billing (settings) and /platform/invoices (invoices and manual payments).
Viewing needs `subscription.view`; every change needs `subscription.manage`."""

from datetime import date, datetime
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.authorization.dependencies import require_platform_permission
from app.core.client import client_ip
from app.core.responses import get_request_id, success_body
from app.platform_admin import (
    billing,
    online_ops,
    payment_guard,
    payment_settings,
    purchases,
    reconcile,
)
from app.platform_admin.actor import PlatformActor

router = APIRouter(prefix="/platform", tags=["platform-billing"])

ViewSub = Annotated[PlatformActor, Depends(require_platform_permission("subscription.view"))]
ManageSub = Annotated[PlatformActor, Depends(require_platform_permission("subscription.manage"))]

Text = Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)]
Reason = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=500)]


class FieldIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    section: Literal["company", "payment", "footer"]
    label: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    value: Text
    show_on_invoice: bool = True


class TaxIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]
    rate_bp: int = Field(ge=0, le=100000)  # 1800 = 18.00 %
    is_default: bool = True


class SettingsIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    invoice_prefix: str = Field(min_length=1, max_length=10)
    due_days: int = Field(ge=0, le=365)
    hold_default: bool = False
    currency: str = Field(min_length=3, max_length=3)
    fields: list[FieldIn] = Field(max_length=50)
    taxes: list[TaxIn] = Field(max_length=20)


class LineIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    description: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)
    ]
    quantity: int = Field(default=1, ge=1, le=100000)
    unit_minor: int = Field(ge=0, le=10**12)


class InvoiceIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    organization_id: UUID
    plan_id: UUID | None = None
    lines: list[LineIn] | None = Field(default=None, max_length=50)
    taxes: list[TaxIn] | None = Field(default=None, max_length=20)  # None = the default taxes
    bill_to: Text | None = None
    notes: Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)] | None = None
    currency: str | None = Field(default=None, min_length=3, max_length=3)
    period_start: datetime | None = None
    period_end: datetime | None = None
    issue: bool = False


class DraftIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    lines: list[LineIn] = Field(min_length=1, max_length=50)
    taxes: list[TaxIn] = Field(max_length=20)
    bill_to: Text | None = None
    notes: Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)] | None = None
    period_start: datetime | None = None
    period_end: datetime | None = None


class PaymentIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    amount_minor: int = Field(gt=0, le=10**12)
    paid_on: date
    method: str = Field(min_length=1, max_length=40)
    reference: Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)] | None = (
        None
    )
    note: Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)] | None = None


class ReasonIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: Reason


class GatewayIn(BaseModel):
    """Razorpay settings. A blank secret keeps the stored one; secrets are never returned."""

    model_config = ConfigDict(extra="forbid")

    mode: Literal["test", "live"]
    enabled: bool
    key_id: Annotated[str, StringConstraints(strip_whitespace=True, max_length=60)] | None = None
    key_secret: Annotated[str, StringConstraints(max_length=200)] | None = None
    webhook_secret: Annotated[str, StringConstraints(max_length=200)] | None = None
    currencies: list[Annotated[str, StringConstraints(min_length=3, max_length=3)]] = Field(
        max_length=20
    )
    block_when_overdue: bool = True


@router.get("/billing/payment-gateway", summary="Online payment (Razorpay) settings")
def get_gateway(request: Request, actor: ViewSub) -> Any:
    return success_body(request, payment_settings.get_settings())


@router.put("/billing/payment-gateway", summary="Save the online payment settings")
def put_gateway(request: Request, body: GatewayIn, actor: ManageSub) -> Any:
    saved = payment_settings.save_settings(
        actor,
        mode=body.mode,
        enabled=body.enabled,
        key_id=body.key_id,
        key_secret=body.key_secret,
        webhook_secret=body.webhook_secret,
        currencies=body.currencies,
        block_when_overdue=body.block_when_overdue,
        request_ip=client_ip(request),
        correlation_id=get_request_id(request),
    )
    return success_body(request, saved, "Payment settings saved")


@router.post("/billing/payment-gateway/test", summary="Test the saved Razorpay keys")
def test_gateway(request: Request, actor: ManageSub) -> Any:
    result = payment_settings.check_gateway_connection(
        actor, request_ip=client_ip(request), correlation_id=get_request_id(request)
    )
    return success_body(request, result, "Connected to Razorpay")


@router.get("/billing/reconciliation", summary="Our payments against Razorpay's (read only)")
def get_reconciliation(request: Request, actor: ViewSub, days: int = 30) -> Any:
    return success_body(request, reconcile.run(days))


@router.get("/billing/online-payments", summary="Webhook health and unfinished online payments")
def get_online_payments(request: Request, actor: ViewSub) -> Any:
    return success_body(
        request, {"webhook": online_ops.webhook_health(), "orders": online_ops.in_progress()}
    )


@router.post(
    "/billing/online-payments/{order_id}/check", summary="Ask Razorpay about one order now"
)
def check_online_payment(request: Request, order_id: str, actor: ManageSub) -> Any:
    return success_body(request, online_ops.check_now(order_id))


@router.post("/billing/online-payments/{order_id}/cancel", summary="Cancel one unfinished order")
def cancel_online_payment(request: Request, order_id: str, actor: ManageSub) -> Any:
    return success_body(
        request,
        online_ops.cancel_by_provider(
            actor, order_id, correlation_id=get_request_id(request), ip=client_ip(request)
        ),
    )


@router.get("/billing/online-payments/{order_id}/timeline", summary="The steps of one order")
def online_payment_timeline(request: Request, order_id: str, actor: ViewSub) -> Any:
    return success_body(request, online_ops.timeline(order_id, provider=True))


@router.get("/billing/payment-holds", summary="Institutions whose online payment is paused")
def get_payment_holds(request: Request, actor: ViewSub) -> Any:
    return success_body(request, payment_guard.holds_for_admin())


@router.delete(
    "/billing/payment-holds/{org_id}",
    summary="Lift an institution's online-payment pause",
)
def clear_payment_hold(request: Request, org_id: UUID, actor: ManageSub) -> Any:
    had = payment_guard.clear_by_admin(
        actor,
        org_id,
        request_ip=client_ip(request),
        correlation_id=get_request_id(request),
    )
    return success_body(request, {"cleared": had}, "Online payment resumed")


class PolicyIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # None removes the override: the plan's own purchase method applies again.
    purchase_method: Literal["approval", "self_serve", "both", "blocked"] | None


@router.get(
    "/billing/purchase-policy/{org_id}",
    summary="One institution's purchase method override",
)
def get_purchase_policy(request: Request, org_id: UUID, actor: ViewSub) -> Any:
    return success_body(request, purchases.get_policy(org_id))


@router.put(
    "/billing/purchase-policy/{org_id}",
    summary="Set or clear an institution's purchase method",
)
def put_purchase_policy(request: Request, org_id: UUID, body: PolicyIn, actor: ManageSub) -> Any:
    saved = purchases.set_policy(
        actor, org_id, body.purchase_method,
        correlation_id=get_request_id(request), ip=client_ip(request),
    )  # fmt: skip
    return success_body(request, saved, "Purchase method saved")


@router.get("/billing/settings", summary="Invoice settings, company lines and taxes")
def get_settings(request: Request, actor: ViewSub) -> Any:
    return success_body(request, billing.get_settings())


@router.put("/billing/settings", summary="Replace the invoice settings")
def put_settings(request: Request, body: SettingsIn, actor: ManageSub) -> Any:
    saved = billing.save_settings(
        actor,
        invoice_prefix=body.invoice_prefix,
        due_days=body.due_days,
        hold_default=body.hold_default,
        currency=body.currency,
        fields=[f.model_dump() for f in body.fields],
        taxes=[t.model_dump() for t in body.taxes],
        request_ip=client_ip(request),
        correlation_id=get_request_id(request),
    )
    return success_body(request, saved, "Billing settings saved")


@router.get("/invoices", summary="Invoices, newest first")
def list_invoices(
    request: Request,
    actor: ViewSub,
    status: Literal["draft", "issued", "paid", "overdue", "void"] | None = None,
    organization_id: UUID | None = None,
) -> Any:
    return success_body(
        request, billing.list_invoices(organization_id=organization_id, status=status)
    )


@router.get("/invoices/{invoice_id}", summary="One invoice with lines, taxes and payments")
def get_invoice(request: Request, invoice_id: UUID, actor: ViewSub) -> Any:
    return success_body(request, billing.get_invoice(invoice_id))


@router.post("/invoices", status_code=201, summary="Create a draft (or issued) invoice")
def create_invoice(request: Request, body: InvoiceIn, actor: ManageSub) -> Any:
    created = billing.create_invoice(
        actor,
        body.organization_id,
        plan_id=body.plan_id,
        lines=[x.model_dump() for x in body.lines] if body.lines else None,
        taxes=None if body.taxes is None else [t.model_dump() for t in body.taxes],
        bill_to=body.bill_to,
        notes=body.notes,
        currency=body.currency,
        period_start=body.period_start,
        period_end=body.period_end,
        issue=body.issue,
        request_ip=client_ip(request),
        correlation_id=get_request_id(request),
    )
    return success_body(request, created, "Invoice created")


@router.put("/invoices/{invoice_id}", summary="Edit a draft invoice")
def update_invoice(request: Request, invoice_id: UUID, body: DraftIn, actor: ManageSub) -> Any:
    updated = billing.update_draft(
        actor,
        invoice_id,
        lines=[x.model_dump() for x in body.lines],
        taxes=[t.model_dump() for t in body.taxes],
        bill_to=body.bill_to,
        notes=body.notes,
        period_start=body.period_start,
        period_end=body.period_end,
        request_ip=client_ip(request),
        correlation_id=get_request_id(request),
    )
    return success_body(request, updated, "Draft saved")


@router.post("/invoices/{invoice_id}/issue", summary="Issue a draft: number, due date, e-mail")
def issue_invoice(request: Request, invoice_id: UUID, actor: ManageSub) -> Any:
    issued = billing.issue_invoice(
        actor,
        invoice_id,
        request_ip=client_ip(request),
        correlation_id=get_request_id(request),
    )
    return success_body(request, issued, "Invoice issued")


@router.post("/invoices/{invoice_id}/void", summary="Void an invoice that has no payments")
def void_invoice(request: Request, invoice_id: UUID, body: ReasonIn, actor: ManageSub) -> Any:
    voided = billing.void_invoice(
        actor, invoice_id, reason=body.reason, request_ip=client_ip(request),
        correlation_id=get_request_id(request),
    )  # fmt: skip
    return success_body(request, voided, "Invoice voided")


@router.post("/invoices/{invoice_id}/payments", status_code=201, summary="Record a payment")
def record_payment(request: Request, invoice_id: UUID, body: PaymentIn, actor: ManageSub) -> Any:
    updated = billing.record_payment(
        actor, invoice_id, amount_minor=body.amount_minor, paid_on=body.paid_on,
        method=body.method, reference=body.reference or None, note=body.note or None,
        request_ip=client_ip(request), correlation_id=get_request_id(request),
    )  # fmt: skip
    return success_body(request, updated, "Payment recorded")


@router.post(
    "/invoices/{invoice_id}/payments/{payment_id}/reverse",
    summary="Reverse a payment (a correction)",
)
def reverse_payment(
    request: Request,
    invoice_id: UUID,
    payment_id: UUID,
    body: ReasonIn,
    actor: ManageSub,
) -> Any:
    updated = billing.reverse_payment(
        actor, invoice_id, payment_id, reason=body.reason, request_ip=client_ip(request),
        correlation_id=get_request_id(request),
    )  # fmt: skip
    return success_body(request, updated, "Payment reversed")
