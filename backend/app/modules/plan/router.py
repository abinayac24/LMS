"""The institution's "My plan" (`/api/v1/plan`): its plan, live usage, the plans on offer, and
requests to renew or change the plan.

STAFF ONLY. Every route needs `plan.view` / `plan.request`, which students never hold. The routes are
not tied to a plan feature, so they work in every state: an institution whose plan ended must still be
able to ask for a renewal.

The plan and its state come from the snapshot the LMS already holds, so the page works even when the
console is unreachable; the plan list and the requests come from the console.
"""

import asyncio
import math
import re
import uuid
from datetime import UTC, datetime
from typing import Any, Literal

from fastapi import APIRouter, Depends, Header, Request
from pydantic import Field

from app.api.deps import get_settings_dep
from app.authz.context import AuthContext
from app.authz.dependencies import require_permission
from app.authz.permissions import P
from app.core.config import Settings
from app.core.errors import NotFoundError, ServiceUnavailableError
from app.core.responses import ok
from app.core.schemas import StrictRequest
from app.entitlements import lifecycle
from app.entitlements import resolver as entitlements_resolver
from app.entitlements.limits import LIMIT_NAMES, usage_counts
from app.modules.crud.ratelimit import write_rate_limit
from app.modules.crud.toolkit import audit
from app.modules.plan import console_client, payment_limits

router = APIRouter(prefix="/plan", tags=["plan"])

USAGE_KEYS = ("max_campuses", "max_students", "max_staff", "max_courses", "storage_gb")
UNITS = {"storage_gb": "GB"}


class PlanRequestIn(StrictRequest):
    kind: Literal["renew", "change"]
    plan_id: uuid.UUID | None = None
    note: str | None = Field(default=None, max_length=1000)


def _subscription(snapshot: dict[str, Any] | None, now: datetime) -> dict[str, Any] | None:
    if snapshot is None:
        return None
    grace_end = lifecycle.grace_end(snapshot)
    return {
        "planCode": snapshot["plan_code"],
        "planName": snapshot["plan_name"],
        "status": snapshot["subscription_status"],
        "state": lifecycle.compute_state(snapshot, now),
        "termEnd": snapshot["term_end"],
        "graceSeconds": snapshot["grace_seconds"],
        "graceEndsAt": grace_end.isoformat() if grace_end else None,
        "enforcing": snapshot["mode"] == "enforce",
    }


def _usage(snapshot: dict[str, Any] | None, used: dict[str, float]) -> list[dict[str, Any]]:
    limits = (snapshot or {}).get("limits", {})
    return [
        {
            "key": key,
            "label": LIMIT_NAMES.get(key, key),
            "unit": UNITS.get(key, ""),
            "used": used.get(key, 0),
            "limit": limits.get(key),
        }
        for key in USAGE_KEYS
    ]


def _with_warnings(plans: list[dict[str, Any]], used: dict[str, float]) -> list[dict[str, Any]]:
    """Mark, for each plan, the limits the institution already passes: moving there keeps its data
    but it could not add more of that thing."""
    for plan in plans:
        over = []
        for limit in plan.get("limits", []):
            value = limit.get("value")
            key = limit["key"]
            if value is not None and key in used and used[key] > value:
                over.append({"key": key, "label": limit["name"], "used": used[key], "limit": value})
        plan["exceeds"] = over
    return plans


@router.get("/overview", summary="My plan: state, usage, plans on offer and requests")
async def overview(
    request: Request,
    ctx: AuthContext = Depends(require_permission(P.PLAN_VIEW)),
    settings: Settings = Depends(get_settings_dep),
) -> dict[str, Any]:
    now = datetime.now(UTC)
    snapshot = await entitlements_resolver.load(request.app, ctx.tenant_id)
    used = await usage_counts(ctx.db)
    data: dict[str, Any] = {
        "serverTime": now.isoformat(),
        "subscription": _subscription(snapshot, now),
        "usage": _usage(snapshot, used),
        "consoleAvailable": True,
        "plans": [],
        "pendingRequest": None,
        "requests": [],
    }
    try:
        remote = console_client.camelize(
            await console_client.call(settings, ctx.tenant_id, "GET", "/plan")
        )
    except console_client.ConsoleUnavailable:
        data["consoleAvailable"] = False
        return ok(data)
    data["plans"] = _with_warnings(remote.get("plans", []), used)
    data["pendingRequest"] = remote.get("pendingRequest")
    data["requests"] = remote.get("requests", [])
    return ok(data)


@router.post(
    "/requests",
    status_code=201,
    summary="Ask the provider to renew the plan or change to another",
    dependencies=[Depends(write_rate_limit)],
)
async def create_request(
    body: PlanRequestIn,
    ctx: AuthContext = Depends(require_permission(P.PLAN_REQUEST)),
    settings: Settings = Depends(get_settings_dep),
) -> dict[str, Any]:
    payload = {
        "kind": body.kind,
        "plan_id": str(body.plan_id) if body.plan_id else None,
        "note": body.note or None,
        "requester_name": ctx.full_name,
        "requester_email": ctx.email,
    }
    try:
        created = await console_client.call(settings, ctx.tenant_id, "POST", "/requests", payload)
    except console_client.ConsoleUnavailable:
        raise ServiceUnavailableError(
            "Requests cannot be sent right now. Try again in a few minutes.",
            code="CONSOLE_UNAVAILABLE",
        ) from None
    await audit(ctx, "plan.request_created", "plan_request", None, {"kind": body.kind})
    await ctx.db.commit()
    return ok(console_client.camelize(created))


@router.post(
    "/requests/{request_id}/cancel",
    summary="Withdraw a waiting request",
    dependencies=[Depends(write_rate_limit)],
)
async def cancel_request(
    request_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.PLAN_REQUEST)),
    settings: Settings = Depends(get_settings_dep),
) -> dict[str, Any]:
    try:
        cancelled = await console_client.call(
            settings, ctx.tenant_id, "POST", f"/requests/{request_id}/cancel"
        )
    except console_client.ConsoleUnavailable:
        raise ServiceUnavailableError(
            "The request cannot be cancelled right now. Try again in a few minutes.",
            code="CONSOLE_UNAVAILABLE",
        ) from None
    await audit(ctx, "plan.request_cancelled", "plan_request", None, {})
    await ctx.db.commit()
    return ok(console_client.camelize(cancelled))


@router.get("/invoices", summary="Invoices the provider issued to this institution")
async def invoices(
    ctx: AuthContext = Depends(require_permission(P.PLAN_VIEW)),
    settings: Settings = Depends(get_settings_dep),
) -> dict[str, Any]:
    try:
        items = await console_client.call(settings, ctx.tenant_id, "GET", "/invoices")
    except console_client.ConsoleUnavailable:
        raise ServiceUnavailableError(
            "Invoices cannot be loaded right now. Try again in a few minutes.",
            code="CONSOLE_UNAVAILABLE",
        ) from None
    return ok(console_client.camelize(items))


@router.get("/invoices/{invoice_id}", summary="One invoice with its lines and payments")
async def invoice(
    invoice_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.PLAN_VIEW)),
    settings: Settings = Depends(get_settings_dep),
) -> dict[str, Any]:
    try:
        item = await console_client.call(settings, ctx.tenant_id, "GET", f"/invoices/{invoice_id}")
    except console_client.ConsoleUnavailable:
        raise ServiceUnavailableError(
            "The invoice cannot be loaded right now. Try again in a few minutes.",
            code="CONSOLE_UNAVAILABLE",
        ) from None
    return ok(console_client.camelize(item))


# --------------------------------------------------------------------------- online payment (8b-3)
class PaymentResultIn(StrictRequest):
    """What Razorpay's window hands back after paying. Only the console trusts it, after checking
    the signature and asking Razorpay itself."""

    order_id: str = Field(min_length=6, max_length=64)
    payment_id: str = Field(min_length=6, max_length=64)
    signature: str = Field(min_length=16, max_length=200)


_IDEMPOTENCY = re.compile(r"[A-Za-z0-9_-]{8,128}")


async def _console(
    settings: Settings,
    ctx: AuthContext,
    method: str,
    path: str,
    body: dict[str, Any] | None = None,
    idempotency_key: str | None = None,
) -> Any:
    """Payment routes: the longer limit (see `console_payment_timeout_seconds`). An `Idempotency-Key`
    from the browser is passed on, so two clicks or two tabs start ONE order."""
    extra = (
        {"Idempotency-Key": idempotency_key}
        if idempotency_key and _IDEMPOTENCY.fullmatch(idempotency_key)
        else None
    )
    try:
        return await console_client.call(
            settings, ctx.tenant_id, method, path, body, payment=True, extra_headers=extra
        )
    except console_client.ConsoleUnavailable:
        raise ServiceUnavailableError(
            "Payments cannot be processed right now. Try again in a few minutes.",
            code="CONSOLE_UNAVAILABLE",
        ) from None


@router.post(
    "/invoices/{invoice_id}/pay",
    summary="Start paying an invoice online",
    dependencies=[
        Depends(write_rate_limit),
        Depends(payment_limits.payment_rate_limit(payment_limits.START)),
    ],
)
async def pay_invoice(
    invoice_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.PLAN_PURCHASE)),
    settings: Settings = Depends(get_settings_dep),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> dict[str, Any]:
    started = await _console(
        settings,
        ctx,
        "POST",
        f"/invoices/{invoice_id}/pay",
        {"requester_email": ctx.email},
        idempotency_key,
    )
    await audit(ctx, "plan.payment_started", "invoice", invoice_id, {})
    await ctx.db.commit()
    return ok(console_client.camelize(started))


@router.post(
    "/payments/verify",
    summary="Confirm a payment made in the payment window",
    dependencies=[
        Depends(write_rate_limit),
        Depends(payment_limits.payment_rate_limit(payment_limits.VERIFY)),
    ],
)
async def verify_payment(
    body: PaymentResultIn,
    ctx: AuthContext = Depends(require_permission(P.PLAN_PURCHASE)),
    settings: Settings = Depends(get_settings_dep),
) -> dict[str, Any]:
    state = await _console(
        settings,
        ctx,
        "POST",
        "/payments/verify",
        {"order_id": body.order_id, "payment_id": body.payment_id, "signature": body.signature},
    )
    await audit(ctx, "plan.payment_confirmed", "payment", None, {})
    await ctx.db.commit()
    return ok(console_client.camelize(state))


@router.get(
    "/payments/open",
    summary="Unfinished payments that can be resumed or cancelled",
    dependencies=[Depends(payment_limits.payment_rate_limit(payment_limits.READ))],
)
async def open_payments(
    ctx: AuthContext = Depends(require_permission(P.PLAN_PURCHASE)),
    settings: Settings = Depends(get_settings_dep),
) -> dict[str, Any]:
    return ok(console_client.camelize(await _console(settings, ctx, "GET", "/payments/open")))


@router.get(
    "/payments/recent",
    summary="Payments completed in the last day",
    dependencies=[Depends(payment_limits.payment_rate_limit(payment_limits.READ))],
)
async def recent_payments(
    ctx: AuthContext = Depends(require_permission(P.PLAN_PURCHASE)),
    settings: Settings = Depends(get_settings_dep),
) -> dict[str, Any]:
    return ok(console_client.camelize(await _console(settings, ctx, "GET", "/payments/recent")))


@router.get(
    "/payments/pending",
    summary="Unfinished and just-completed payments in one call",
    dependencies=[Depends(payment_limits.payment_rate_limit(payment_limits.READ))],
)
async def pending_payments(
    ctx: AuthContext = Depends(require_permission(P.PLAN_PURCHASE)),
    settings: Settings = Depends(get_settings_dep),
) -> dict[str, Any]:
    """My plan needs both lists. One request means one session check here instead of two, and the two
    console reads run side by side."""
    opened, recent = await asyncio.gather(
        _console(settings, ctx, "GET", "/payments/open"),
        _console(settings, ctx, "GET", "/payments/recent"),
    )
    return ok(console_client.camelize({"open": opened, "recent": recent}))


@router.get(
    "/payments/{order_id}/timeline",
    summary="The steps of one payment",
    dependencies=[Depends(payment_limits.payment_rate_limit(payment_limits.READ))],
)
async def payment_timeline(
    order_id: str,
    ctx: AuthContext = Depends(require_permission(P.PLAN_PURCHASE)),
    settings: Settings = Depends(get_settings_dep),
) -> dict[str, Any]:
    if not 6 <= len(order_id) <= 64 or not order_id.replace("_", "").isalnum():
        raise NotFoundError("Payment not found")
    return ok(
        console_client.camelize(
            await _console(settings, ctx, "GET", f"/payments/{order_id}/timeline")
        )
    )


@router.post(
    "/payments/{order_id}/cancel",
    summary="Give up an unfinished payment",
    dependencies=[
        Depends(write_rate_limit),
        Depends(payment_limits.payment_rate_limit(payment_limits.START)),
    ],
)
async def cancel_payment(
    order_id: str,
    ctx: AuthContext = Depends(require_permission(P.PLAN_PURCHASE)),
    settings: Settings = Depends(get_settings_dep),
) -> dict[str, Any]:
    if not 6 <= len(order_id) <= 64 or not order_id.replace("_", "").isalnum():
        raise NotFoundError("Payment not found")
    state = await _console(settings, ctx, "POST", f"/payments/{order_id}/cancel", {})
    await audit(ctx, "plan.payment_cancelled", "payment", None, {})
    await ctx.db.commit()
    return ok(console_client.camelize(state))


@router.get(
    "/payments/{order_id}",
    summary="State of one payment",
    dependencies=[Depends(payment_limits.payment_rate_limit(payment_limits.READ))],
)
async def payment_state(
    order_id: str,
    ctx: AuthContext = Depends(require_permission(P.PLAN_PURCHASE)),
    settings: Settings = Depends(get_settings_dep),
) -> dict[str, Any]:
    if not 6 <= len(order_id) <= 64 or not order_id.replace("_", "").isalnum():
        raise NotFoundError("Payment not found")
    return ok(
        console_client.camelize(await _console(settings, ctx, "GET", f"/payments/{order_id}"))
    )


# --------------------------------------------------------------------------- self-serve Buy now (8b-4)
class OrderIn(StrictRequest):
    kind: Literal["renew", "change"]
    plan_id: uuid.UUID | None = None


async def _order_body(ctx: AuthContext, body: OrderIn) -> dict[str, Any]:
    """The live usage is measured HERE (the console cannot see it) so a downgrade that would leave the
    institution over the new limits is refused with exact numbers."""
    used = await usage_counts(ctx.db)
    return {
        "kind": body.kind,
        "plan_id": str(body.plan_id) if body.plan_id else None,
        "usage": {k: math.ceil(used.get(k, 0)) for k in USAGE_KEYS},
    }


@router.post(
    "/purchases/summary",
    summary="Order summary for buying a plan online",
    dependencies=[Depends(payment_limits.payment_rate_limit(payment_limits.READ))],
)
async def purchase_summary(
    body: OrderIn,
    ctx: AuthContext = Depends(require_permission(P.PLAN_PURCHASE)),
    settings: Settings = Depends(get_settings_dep),
) -> dict[str, Any]:
    result = await _console(
        settings, ctx, "POST", "/purchases/summary", await _order_body(ctx, body)
    )
    return ok(console_client.camelize(result))


@router.post(
    "/purchases",
    summary="Start buying a plan online (Buy now)",
    dependencies=[
        Depends(write_rate_limit),
        Depends(payment_limits.payment_rate_limit(payment_limits.START)),
    ],
)
async def buy_now(
    body: OrderIn,
    ctx: AuthContext = Depends(require_permission(P.PLAN_PURCHASE)),
    settings: Settings = Depends(get_settings_dep),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> dict[str, Any]:
    payload = {
        **await _order_body(ctx, body),
        "requester_name": ctx.full_name,
        "requester_email": ctx.email,
    }
    started = await _console(settings, ctx, "POST", "/purchases", payload, idempotency_key)
    await audit(ctx, "plan.purchase_started", "plan", body.plan_id, {"kind": body.kind})
    await ctx.db.commit()
    return ok(console_client.camelize(started))
