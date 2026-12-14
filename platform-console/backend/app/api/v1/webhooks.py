"""Public callbacks from the payment gateway: /api/v1/webhooks/razorpay.

No user token exists here. The protection is the signature: Razorpay signs the RAW body with the
webhook secret, and `settle.handle_webhook` verifies it before parsing anything. A bad signature is
refused; a good one is recorded once (a replayed event is a no-op) and settled idempotently.
"""

from typing import Any

from fastapi import APIRouter, Request
from starlette.concurrency import run_in_threadpool

from app.core import rate_limit
from app.core.client import client_ip
from app.core.responses import get_request_id, success_body
from app.platform_admin import settle

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


@router.post("/razorpay", summary="Razorpay payment notifications (signature verified)")
async def razorpay(request: Request) -> Any:
    ip = client_ip(request)
    rate_limit.limit_webhook(ip, "razorpay")
    raw = await request.body()  # the exact bytes the signature was computed over
    result = await run_in_threadpool(
        settle.handle_webhook,
        raw,
        request.headers.get("x-razorpay-signature"),
        request.headers.get("x-razorpay-event-id"),
        ip=ip,
        correlation_id=get_request_id(request),
    )
    return success_body(request, result)
