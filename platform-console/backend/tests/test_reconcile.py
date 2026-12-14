from typing import Any

from app.platform_admin import reconcile

ORDER = {"organization_id": "11111111-1111-1111-1111-111111111111", "invoice_number": "INV-1"}


def _gw(pid: str = "pay_1", **kw: Any) -> dict[str, Any]:
    base = {"id": pid, "order_id": "order_1", "status": "captured", "amount": 1000, "currency": "INR", "amount_refunded": 0}  # fmt: skip
    return {**base, **kw}


def _codes(result: dict[str, Any]) -> list[str]:
    return [i["code"] for i in result["items"]]


def _run(gw: list[dict[str, Any]], ours: dict[str, Any], reviews: list[dict[str, Any]] | None = None) -> dict[str, Any]:  # fmt: skip
    return reconcile.compare(gw, ours, {"order_1": ORDER}, reviews or [])


def test_a_matching_payment_is_clean() -> None:
    r = _run([_gw()], {"pay_1": {"amount_minor": 1000, "reversed_minor": 0}})
    assert r["matched"] == 1 and r["items"] == [] and r["needs_action"] == 0


def test_money_received_but_not_recorded() -> None:
    assert _codes(_run([_gw()], {})) == ["not_applied"]


def test_a_payment_for_an_order_we_did_not_make_is_ignored() -> None:
    r = reconcile.compare([_gw(order_id="order_other")], {}, {"order_1": ORDER}, [])
    assert r["items"] == [] and r["matched"] == 0


def test_failed_payment_with_no_record_is_fine() -> None:
    assert _run([_gw(status="failed")], {})["items"] == []


def test_recorded_but_not_captured() -> None:
    r = _run([_gw(status="failed")], {"pay_1": {"amount_minor": 1000, "reversed_minor": 0}})
    assert _codes(r) == ["recorded_not_captured"]


def test_amount_difference() -> None:
    assert _codes(_run([_gw()], {"pay_1": {"amount_minor": 900, "reversed_minor": 0}})) == ["amount_differs"]  # fmt: skip


def test_full_refund_not_reversed_and_reversed() -> None:
    gw = _gw(status="refunded", amount_refunded=1000)
    assert _codes(_run([gw], {"pay_1": {"amount_minor": 1000, "reversed_minor": 0}})) == ["refund_not_reversed"]  # fmt: skip
    assert _run([gw], {"pay_1": {"amount_minor": 1000, "reversed_minor": 1000}})["matched"] == 1


def test_partial_refund_is_information_only() -> None:
    r = _run([_gw(amount_refunded=100)], {"pay_1": {"amount_minor": 1000, "reversed_minor": 0}})
    assert _codes(r) == ["partial_refund"] and r["needs_action"] == 0


def test_reversed_here_but_no_refund_at_razorpay() -> None:
    r = _run([_gw()], {"pay_1": {"amount_minor": 1000, "reversed_minor": 1000}})
    assert _codes(r) == ["reversed_not_refunded"]


def test_our_payment_missing_from_razorpays_list() -> None:
    r = _run([], {"pay_9": {"amount_minor": 500, "reversed_minor": 0}})
    assert _codes(r) == ["missing_at_gateway"]


def test_parked_reviews_are_listed() -> None:
    review = {"organization_id": "o", "failure_reason": "amount_or_currency_mismatch", "amount_minor": 1000, "gateway_order_id": "order_2"}  # fmt: skip
    r = _run([], {}, [review])
    assert _codes(r) == ["needs_review"] and "amount_or_currency_mismatch" in r["items"][0]["message"]  # fmt: skip
