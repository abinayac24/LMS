"""Razorpay signature checks and payment parsing (Phase 8b-2). Pure: no network, no database."""

import hashlib
import hmac
import json

import pytest

from app.core.exceptions import AppError
from app.platform_admin import payment_settings, payments_gateway, settle
from app.platform_admin.payments_gateway import Credentials

SECRET = "test_key_secret_value"
HOOK = "test_webhook_secret_value"


def _sig(secret: str, message: bytes) -> str:
    return hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()


# ---- checkout signature: order_id|payment_id with the KEY secret
def test_a_correct_checkout_signature_is_accepted() -> None:
    signature = _sig(SECRET, b"order_ABC|pay_XYZ")
    assert payments_gateway.verify_checkout_signature(SECRET, "order_ABC", "pay_XYZ", signature)


@pytest.mark.parametrize(
    ("order", "payment"),
    [("order_OTHER", "pay_XYZ"), ("order_ABC", "pay_OTHER")],
)
def test_a_signature_for_another_order_or_payment_is_refused(order: str, payment: str) -> None:
    signature = _sig(SECRET, b"order_ABC|pay_XYZ")
    assert not payments_gateway.verify_checkout_signature(SECRET, order, payment, signature)


def test_the_checkout_signature_needs_the_key_secret_not_the_webhook_secret() -> None:
    signature = _sig(HOOK, b"order_ABC|pay_XYZ")
    assert not payments_gateway.verify_checkout_signature(SECRET, "order_ABC", "pay_XYZ", signature)


@pytest.mark.parametrize("missing", ["secret", "order", "payment", "signature"])
def test_empty_inputs_never_verify(missing: str) -> None:
    args = {
        "secret": SECRET,
        "order": "order_ABC",
        "payment": "pay_XYZ",
        "signature": _sig(SECRET, b"order_ABC|pay_XYZ"),
    }
    args[missing] = ""
    assert not payments_gateway.verify_checkout_signature(
        args["secret"], args["order"], args["payment"], args["signature"]
    )


# ---- webhook signature: the RAW body with the WEBHOOK secret
def test_a_correct_webhook_signature_is_accepted() -> None:
    body = b'{"event":"payment.captured"}'
    assert payments_gateway.verify_webhook_signature(HOOK, body, _sig(HOOK, body))


def test_a_changed_body_breaks_the_webhook_signature() -> None:
    body = b'{"event":"payment.captured"}'
    assert not payments_gateway.verify_webhook_signature(HOOK, body + b" ", _sig(HOOK, body))


def test_the_webhook_signature_needs_the_webhook_secret() -> None:
    body = b"{}"
    assert not payments_gateway.verify_webhook_signature(HOOK, body, _sig(SECRET, body))


@pytest.mark.parametrize(
    ("secret", "signature"), [(None, "abc"), ("", "abc"), (HOOK, None), (HOOK, "")]
)
def test_a_webhook_without_secret_or_signature_never_verifies(
    secret: str | None, signature: str | None
) -> None:
    assert not payments_gateway.verify_webhook_signature(secret, b"{}", signature)


# ---- what Razorpay tells us, reduced to safe display text
def test_a_card_payment_shows_only_the_network_and_last_four_digits() -> None:
    raw = {"id": "pay_1", "order_id": "order_1", "status": "captured", "amount": 5900000, "currency": "inr",
           "method": "card", "card": {"network": "Visa", "last4": "4242", "number": "SHOULD-NOT-BE-USED"}}  # fmt: skip
    payment = payments_gateway.to_payment(raw)
    assert payment.detail == "Visa •••• 4242"
    assert "SHOULD" not in repr(payment)
    assert payment.currency == "INR"
    assert payment.amount_minor == 5900000


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ({"method": "upi", "vpa": "payer@okbank"}, "payer@okbank"),
        ({"method": "netbanking", "bank": "HDFC"}, "HDFC"),
        ({"method": "wallet", "wallet": "paytm"}, "Paytm"),
        ({"method": "emi"}, "emi"),
        ({}, None),
    ],
)
def test_other_methods_show_a_safe_label(raw: dict[str, object], expected: str | None) -> None:
    assert payments_gateway.safe_detail(raw) == expected


def test_only_real_payment_ids_are_fetched() -> None:
    creds = Credentials("rzp_test_abcdef12", SECRET, HOOK, "test")
    with pytest.raises(AppError) as err:
        payments_gateway.fetch_payment(creds, "order_123")
    assert err.value.code == "INVALID_PAYMENT_ID"


def test_an_order_for_nothing_is_refused_before_any_call() -> None:
    creds = Credentials("rzp_test_abcdef12", SECRET, HOOK, "test")
    with pytest.raises(AppError) as err:
        payments_gateway.create_order(creds, amount_minor=0, currency="INR", receipt="r", notes={})
    assert err.value.code == "INVALID_AMOUNT"


# ---- test keys and live keys are never mixed
@pytest.mark.parametrize(
    ("key_id", "mode", "ok"),
    [
        ("rzp_test_AbCdEf123456", "test", True),
        ("rzp_live_AbCdEf123456", "live", True),
        ("rzp_live_AbCdEf123456", "test", False),
        ("rzp_test_AbCdEf123456", "live", False),
        ("not_a_key", "test", False),
        ("rzp_test_", "test", False),
    ],
)
def test_key_ids_must_match_the_mode(key_id: str, mode: str, ok: bool) -> None:
    assert payment_settings.key_matches_mode(key_id, mode) is ok


# ---- the webhook refuses anything unsigned BEFORE it parses or touches the database
@pytest.fixture
def creds(monkeypatch: pytest.MonkeyPatch) -> Credentials:
    c = Credentials("rzp_test_abcdef12", SECRET, HOOK, "test")
    monkeypatch.setattr(payment_settings, "load_credentials", lambda **_: c)
    return c


def test_an_unsigned_webhook_is_refused(creds: Credentials) -> None:
    with pytest.raises(AppError) as err:
        settle.handle_webhook(
            b'{"event":"payment.captured"}', None, "evt_1", ip=None, correlation_id=None
        )
    assert (err.value.status_code, err.value.code) == (400, "INVALID_SIGNATURE")


def test_a_webhook_signed_with_the_wrong_secret_is_refused(creds: Credentials) -> None:
    body = b'{"event":"payment.captured"}'
    with pytest.raises(AppError) as err:
        settle.handle_webhook(body, _sig(SECRET, body), "evt_1", ip=None, correlation_id=None)
    assert err.value.code == "INVALID_SIGNATURE"


def test_a_signed_body_that_is_not_json_is_refused(creds: Credentials) -> None:
    body = b"not json"
    with pytest.raises(AppError) as err:
        settle.handle_webhook(body, _sig(HOOK, body), "evt_1", ip=None, correlation_id=None)
    assert err.value.code == "INVALID_PAYLOAD"


def test_a_signed_json_list_is_refused(creds: Credentials) -> None:
    body = json.dumps([1, 2]).encode()
    with pytest.raises(AppError) as err:
        settle.handle_webhook(body, _sig(HOOK, body), "evt_1", ip=None, correlation_id=None)
    assert err.value.code == "INVALID_PAYLOAD"
