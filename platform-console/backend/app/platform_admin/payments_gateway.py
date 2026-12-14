# ruff: noqa: E501  (long SQL strings and docstring lines)
"""Razorpay REST client and signature checks (Phase 8b-2). Standard library only.

* Card, UPI and bank details are entered ONLY in Razorpay's hosted window. This module never sees a
  card number, CVV or expiry; it handles order ids, payment ids and the facts Razorpay returns.
* Two DIFFERENT signatures exist and are never mixed:
    - checkout signature: HMAC-SHA256 of `order_id|payment_id` with the KEY SECRET (the browser hands
      it to us after the payer pays);
    - webhook signature: HMAC-SHA256 of the RAW request body with the WEBHOOK SECRET (header
      `X-Razorpay-Signature`). It is verified before the body is parsed.
* Anything a browser tells us is only a hint: `fetch_payment` asks Razorpay itself what happened.
* Errors become `AppError` with a short safe message; keys, secrets and response bodies are never
  logged or returned.
"""

import base64
import hashlib
import hmac
import json
import logging
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from app.core import steptimer
from app.core.exceptions import AppError

logger = logging.getLogger("app.platform_admin.payments_gateway")

API_BASE = "https://api.razorpay.com/v1"
TIMEOUT_SECONDS = 20.0


@dataclass(frozen=True)
class Credentials:
    key_id: str
    key_secret: str
    webhook_secret: str | None
    mode: str  # "test" or "live"


@dataclass(frozen=True)
class GatewayPayment:
    """What Razorpay says about one payment, reduced to what we need."""

    payment_id: str
    order_id: str | None
    status: str  # created, authorized, captured, refunded, failed
    amount_minor: int
    currency: str
    method: str | None  # card, upi, netbanking, wallet, ...
    detail: str | None  # safe display text for the receipt
    error_description: str | None


# --------------------------------------------------------------------------- signatures
def _hex_hmac(secret: str, message: bytes) -> str:
    return hmac.new(secret.encode("utf-8"), message, hashlib.sha256).hexdigest()


def verify_checkout_signature(
    key_secret: str, order_id: str, payment_id: str, signature: str
) -> bool:
    """True when the browser's result was really signed by Razorpay for THIS order and payment."""
    if not key_secret or not order_id or not payment_id or not signature:
        return False
    expected = _hex_hmac(key_secret, f"{order_id}|{payment_id}".encode())
    return hmac.compare_digest(expected, signature.strip().lower())


def verify_webhook_signature(
    webhook_secret: str | None, raw_body: bytes, signature: str | None
) -> bool:
    """True when `raw_body` (exactly as received, never re-serialised) carries a valid signature."""
    if not webhook_secret or not signature:
        return False
    expected = _hex_hmac(webhook_secret, raw_body)
    return hmac.compare_digest(expected, signature.strip().lower())


# --------------------------------------------------------------------------- REST
def _request(
    creds: Credentials, method: str, path: str, body: dict[str, Any] | None = None
) -> dict[str, Any]:
    token = base64.b64encode(f"{creds.key_id}:{creds.key_secret}".encode()).decode("ascii")
    req = urllib.request.Request(  # noqa: S310 - fixed https base URL
        API_BASE + path,
        data=json.dumps(body).encode() if body is not None else None,
        method=method,
        headers={
            "Authorization": f"Basic {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
    )
    try:
        with (
            steptimer.step("razorpay " + steptimer.label_for(method, path)),
            urllib.request.urlopen(req, timeout=TIMEOUT_SECONDS) as resp,  # noqa: S310
        ):
            raw = resp.read()
    except urllib.error.HTTPError as exc:
        raise _translate(exc) from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise AppError(
            503,
            "GATEWAY_UNREACHABLE",
            "The payment service is not reachable right now. Try again.",
        ) from None
    try:
        parsed = json.loads(raw) if raw else {}
    except ValueError:
        raise AppError(
            502, "GATEWAY_BAD_RESPONSE", "The payment service sent an unreadable answer"
        ) from None
    return parsed if isinstance(parsed, dict) else {}


def _translate(exc: urllib.error.HTTPError) -> AppError:
    try:
        payload = json.loads(exc.read() or b"{}")
    except ValueError:
        payload = {}
    err = payload.get("error", {}) if isinstance(payload, dict) else {}
    description = str(err.get("description") or "")[:200] if isinstance(err, dict) else ""
    if exc.code in (401, 403):
        return AppError(
            502,
            "GATEWAY_CREDENTIALS_REFUSED",
            "The payment service refused the saved keys",
        )
    if exc.code == 400 and description:
        return AppError(422, "GATEWAY_REQUEST_REFUSED", description)
    if exc.code == 404:
        return AppError(404, "GATEWAY_NOT_FOUND", "The payment service has no such record")
    return AppError(502, "GATEWAY_ERROR", "The payment service could not complete the request")


def safe_detail(payment: dict[str, Any]) -> str | None:
    """Display-only text for the receipt: card network + last 4, the UPI id, the bank or the wallet."""
    method = payment.get("method")
    if method == "card":
        card = payment.get("card") or {}
        network = str(card.get("network") or "Card").strip()
        last4 = str(card.get("last4") or "").strip()
        return f"{network} •••• {last4}" if last4 else network
    if method == "upi":
        vpa = payment.get("vpa")
        return str(vpa) if vpa else "UPI"
    if method == "netbanking":
        bank = payment.get("bank")
        return str(bank) if bank else "Net banking"
    if method == "wallet":
        wallet = payment.get("wallet")
        return str(wallet).title() if wallet else "Wallet"
    return str(method) if method else None


def to_payment(raw: dict[str, Any]) -> GatewayPayment:
    return GatewayPayment(
        payment_id=str(raw.get("id") or ""),
        order_id=str(raw["order_id"]) if raw.get("order_id") else None,
        status=str(raw.get("status") or ""),
        amount_minor=int(raw.get("amount") or 0),
        currency=str(raw.get("currency") or "").upper(),
        method=str(raw["method"]) if raw.get("method") else None,
        detail=safe_detail(raw),
        error_description=str(raw["error_description"])[:200]
        if raw.get("error_description")
        else None,
    )


# A circuit breaker for STARTING payments only (never for settling: a payment already made must always be
# confirmed). After BREAKER_THRESHOLD network or server failures in a row the gateway is not called for
# BREAKER_OPEN_SECONDS, so payers get an immediate, honest answer instead of a long spinner.
BREAKER_THRESHOLD = 5
BREAKER_OPEN_SECONDS = 30
_breaker: dict[str, float] = {"fails": 0.0, "open_until": 0.0}


def breaker_reset() -> None:
    _breaker.update(fails=0.0, open_until=0.0)


def _call_with_breaker(call: Callable[[], dict[str, Any]]) -> dict[str, Any]:
    now = time.monotonic()
    if _breaker["open_until"] > now:
        wait = max(1, int(_breaker["open_until"] - now))
        raise AppError(
            503, "GATEWAY_UNAVAILABLE",
            "Online payment is temporarily unavailable. Try again in a minute, or use the bank details on your invoice.",
            headers={"Retry-After": str(wait)},
        )  # fmt: skip
    try:
        out = call()
    except AppError as exc:
        if exc.code in ("GATEWAY_UNREACHABLE", "GATEWAY_ERROR", "GATEWAY_BAD_RESPONSE"):
            _breaker["fails"] += 1
            if _breaker["fails"] >= BREAKER_THRESHOLD:
                _breaker["open_until"] = time.monotonic() + BREAKER_OPEN_SECONDS
                _breaker["fails"] = 0.0
        raise
    _breaker["fails"] = 0.0
    return out


def create_order(
    creds: Credentials,
    *,
    amount_minor: int,
    currency: str,
    receipt: str,
    notes: dict[str, str],
) -> str:
    """Create a Razorpay order for exactly `amount_minor` and return its id."""
    if amount_minor <= 0:
        raise AppError(422, "INVALID_AMOUNT", "The amount must be more than zero")
    order = _call_with_breaker(
        lambda: _request(
            creds,
            "POST",
            "/orders",
            {
                "amount": amount_minor,
                "currency": currency,
                "receipt": receipt[:40],
                "notes": notes,
            },
        )
    )
    order_id = order.get("id")
    if not isinstance(order_id, str) or not order_id:
        raise AppError(502, "GATEWAY_BAD_RESPONSE", "The payment service did not return an order")
    return order_id


def fetch_payment(creds: Credentials, payment_id: str) -> GatewayPayment:
    """Ask Razorpay what happened to this payment. Never trust a browser's word for it."""
    if not payment_id.startswith("pay_"):
        raise AppError(422, "INVALID_PAYMENT_ID", "That is not a payment id")
    return to_payment(_request(creds, "GET", f"/payments/{payment_id}"))


def list_payments(
    creds: Credentials, *, from_ts: int, to_ts: int, max_items: int = 1000
) -> tuple[list[dict[str, Any]], bool]:
    """Razorpay's own list of payments in a time window, newest first (for reconciliation).

    Returns (items, truncated). `truncated` is True when more existed than `max_items`."""
    items: list[dict[str, Any]] = []
    skip = 0
    while len(items) < max_items:
        page = _request(
            creds, "GET", f"/payments?from={from_ts}&to={to_ts}&count=100&skip={skip}"
        ).get("items")
        batch = [p for p in page if isinstance(p, dict)] if isinstance(page, list) else []
        items.extend(batch)
        if len(batch) < 100:
            return items[:max_items], False
        skip += 100
    return items[:max_items], True


def order_payments(creds: Credentials, order_id: str) -> list[dict[str, Any]]:
    """Every payment Razorpay has for one order (the truth when a browser or webhook never reported)."""
    if not order_id.startswith("order_"):
        raise AppError(422, "INVALID_ORDER_ID", "That is not an order id")
    items = _request(creds, "GET", f"/orders/{order_id}/payments").get("items")
    return [p for p in items if isinstance(p, dict)] if isinstance(items, list) else []


def capture_payment(creds: Credentials, payment: GatewayPayment) -> GatewayPayment:
    """Capture an authorised payment (accounts without automatic capture)."""
    return to_payment(
        _request(
            creds,
            "POST",
            f"/payments/{payment.payment_id}/capture",
            {"amount": payment.amount_minor, "currency": payment.currency},
        )
    )


def check_connection(creds: Credentials) -> None:
    """A cheap authenticated read, used by the settings screen's "Test connection" button."""
    _request(creds, "GET", "/orders?count=1")
