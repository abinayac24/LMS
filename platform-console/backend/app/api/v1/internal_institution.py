"""The institution app's side of plan requests: /api/v1/internal/institution/{organization_id}/...

Called by the LMS over the signed link (bearer = the shared service key, the same secret the console
uses towards the LMS). There is no browser use and no user token: the LMS has already authenticated
the institution admin and tells us who is asking. An empty key closes the link.
"""

import secrets
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Request
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.core import rate_limit
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.responses import success_body
from app.platform_admin import (
    billing,
    lifecycle,
    online_ops,
    payment_settings,
    plan_requests,
    purchases,
    settle,
)


def require_lms_service(authorization: Annotated[str | None, Header()] = None) -> None:
    key = get_settings().lms_service_key
    if key is None:
        raise AppError(503, "LINK_NOT_CONFIGURED", "The institution link is not configured")
    expected = f"Bearer {key.get_secret_value()}"
    if authorization is None or not secrets.compare_digest(authorization, expected):
        raise AppError(401, "LINK_REFUSED", "Not authorised")


router = APIRouter(
    prefix="/internal/institution",
    tags=["internal-institution"],
    dependencies=[Depends(require_lms_service)],
)


class NewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: Literal["renew", "change"]
    plan_id: UUID | None = None
    note: Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)] | None = None
    requester_name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
    ]
    requester_email: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=3, max_length=320)
    ] = Field()


@router.get(
    "/{organization_id}/plan",
    summary="Plan, visible plans and requests of one institution",
)
def overview(request: Request, organization_id: UUID) -> Any:
    return success_body(request, plan_requests.institution_overview(organization_id))


@router.post(
    "/{organization_id}/requests",
    status_code=201,
    summary="Ask to renew or change plan",
)
def create_request(request: Request, organization_id: UUID, body: NewRequest) -> Any:
    created = plan_requests.create_request(
        organization_id,
        kind=body.kind,
        plan_id=body.plan_id,
        note=body.note,
        requester_name=body.requester_name,
        requester_email=body.requester_email,
    )
    return success_body(request, created, "Request sent")


@router.post(
    "/{organization_id}/requests/{request_id}/cancel",
    summary="Withdraw a waiting request",
)
def cancel_request(request: Request, organization_id: UUID, request_id: UUID) -> Any:
    return success_body(
        request,
        plan_requests.cancel_request(organization_id, request_id),
        "Request cancelled",
    )


def _online_currencies() -> list[str]:
    s = payment_settings.get_settings()
    usable = bool(s["enabled"] and s["key_id"] and s["key_secret_set"])
    return list(s["currencies"]) if usable else []


def _with_payable(invoice: dict[str, Any], currencies: list[str]) -> dict[str, Any]:
    return {
        **invoice,
        "payable_online": purchases.invoice_is_payable_online(invoice, currencies),
    }


@router.get("/{organization_id}/invoices", summary="Issued invoices of one institution")
def invoices(request: Request, organization_id: UUID) -> Any:
    currencies = _online_currencies()
    items = billing.list_invoices(organization_id=organization_id, for_institution=True)
    return success_body(request, [_with_payable(i, currencies) for i in items])


@router.get("/{organization_id}/invoices/{invoice_id}", summary="One invoice of the institution")
def invoice(request: Request, organization_id: UUID, invoice_id: UUID) -> Any:
    item = billing.get_invoice(invoice_id, organization_id=organization_id, for_institution=True)
    return success_body(request, _with_payable(item, _online_currencies()))


# ---- online payment (Phase 8b-3)
class VerifyBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    order_id: Annotated[str, StringConstraints(min_length=6, max_length=64)]
    payment_id: Annotated[str, StringConstraints(min_length=6, max_length=64)]
    signature: Annotated[str, StringConstraints(min_length=16, max_length=200)]


class PayBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    requester_email: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=3, max_length=320)
    ]


@router.get("/{organization_id}/payments/config", summary="Whether online payment is offered")
def payment_config(request: Request, organization_id: UUID) -> Any:
    """Only what the screen needs: on/off, the currencies and mode. Never a key or secret."""
    s = payment_settings.get_settings()
    usable = bool(s["enabled"] and s["key_id"] and s["key_secret_set"])
    return success_body(
        request,
        {
            "enabled": usable,
            "currencies": s["currencies"] if usable else [],
            "mode": s["mode"],
        },
    )


@router.post("/{organization_id}/invoices/{invoice_id}/pay", summary="Start paying an invoice")
def pay_invoice(request: Request, organization_id: UUID, invoice_id: UUID, body: PayBody) -> Any:
    rate_limit.limit_payment(organization_id, "start")
    key = request.headers.get("Idempotency-Key")
    if (saved := online_ops.idem_get(organization_id, key)) is not None:
        return success_body(request, saved)
    started = purchases.start_invoice_payment(
        organization_id, invoice_id, requester_email=body.requester_email
    )
    online_ops.idem_put(organization_id, key, started)
    return success_body(request, started)


@router.post(
    "/{organization_id}/payments/verify",
    summary="The payer's browser reports a payment",
)
def verify_payment(request: Request, organization_id: UUID, body: VerifyBody) -> Any:
    rate_limit.limit_payment(organization_id, "verify")
    ip = request.client.host if request.client else None
    return success_body(
        request,
        settle.verify_browser_result(
            organization_id,
            order_id=body.order_id,
            payment_id=body.payment_id,
            signature=body.signature,
            ip=ip,
            correlation_id=getattr(request.state, "request_id", None),
        ),
    )


@router.get(
    "/{organization_id}/payments/recent",
    summary="Payments completed in the last day",
)
def recent_payments(request: Request, organization_id: UUID) -> Any:
    rate_limit.limit_payment(organization_id, "read")
    return success_body(request, online_ops.recent_settled(organization_id))


@router.get(
    "/{organization_id}/payments/{order_id}/timeline",
    summary="The steps of one payment",
)
def payment_timeline(request: Request, organization_id: UUID, order_id: str) -> Any:
    rate_limit.limit_payment(organization_id, "read")
    return success_body(request, online_ops.timeline(order_id, org_id=organization_id))


@router.get(
    "/{organization_id}/payments/open",
    summary="Unfinished payments to resume or cancel",
)
def open_payments(request: Request, organization_id: UUID) -> Any:
    rate_limit.limit_payment(organization_id, "read")
    return success_body(request, purchases.open_payments(organization_id))


@router.post(
    "/{organization_id}/payments/{order_id}/cancel",
    summary="Give up an unfinished payment",
)
def cancel_payment(request: Request, organization_id: UUID, order_id: str) -> Any:
    rate_limit.limit_payment(organization_id, "start")
    return success_body(
        request,
        purchases.cancel_payment(
            organization_id, order_id,
            correlation_id=getattr(request.state, "request_id", None),
            ip=request.client.host if request.client else None,
        ),
    )  # fmt: skip


@router.get("/{organization_id}/payments/{order_id}", summary="State of one order")
def payment_state(request: Request, organization_id: UUID, order_id: str) -> Any:
    rate_limit.limit_payment(organization_id, "read")
    return success_body(request, settle.order_status(organization_id, order_id))


# ---- self-serve "Buy now" (Phase 8b-4)
class OrderBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: Literal["renew", "change"]
    plan_id: UUID | None = None
    # The LMS measures live usage (students, campuses...) and sends it so the console can refuse a
    # downgrade that would leave the institution over the new limits.
    usage: dict[str, Annotated[int, Field(ge=0, le=10_000_000_000)]] = Field(default_factory=dict)


class BuyBody(OrderBody):
    requester_name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
    ]
    requester_email: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=3, max_length=320)
    ]


def _target_plan(organization_id: UUID, kind: str, plan_id: UUID | None) -> UUID:
    if kind == "renew":
        sub = lifecycle.get_subscription(organization_id)
        current = sub.get("plan_id") if sub else None
        if current is None:
            raise AppError(404, "SUBSCRIPTION_NOT_FOUND", "This institution has no plan yet")
        return UUID(str(current))
    if plan_id is None:
        raise AppError(422, "PLAN_REQUIRED", "Choose the plan you want")
    return plan_id


@router.post("/{organization_id}/purchases/summary", summary="Order summary for Buy now")
def purchase_summary(request: Request, organization_id: UUID, body: OrderBody) -> Any:
    rate_limit.limit_payment(organization_id, "read")
    plan = _target_plan(organization_id, body.kind, body.plan_id)
    return success_body(request, purchases.summary(organization_id, plan, body.kind, body.usage))


@router.post("/{organization_id}/purchases", summary="Start a self-serve purchase")
def buy_now(request: Request, organization_id: UUID, body: BuyBody) -> Any:
    rate_limit.limit_payment(organization_id, "start")
    key = request.headers.get("Idempotency-Key")
    if (saved := online_ops.idem_get(organization_id, key)) is not None:
        return success_body(request, saved)
    plan = _target_plan(organization_id, body.kind, body.plan_id)
    started = purchases.start_purchase(
        organization_id, plan, body.kind, body.usage,
        requester_name=body.requester_name, requester_email=body.requester_email,
    )  # fmt: skip
    online_ops.idem_put(organization_id, key, started)
    return success_body(request, started)
