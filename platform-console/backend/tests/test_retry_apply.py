"""Retrying a paid request whose plan was never applied (Phase 9): the pure eligibility rule."""

import pytest

from app.platform_admin.plan_requests import can_retry_apply


def _invoice(status: str, outstanding: int) -> dict[str, object]:
    return {"status": status, "outstanding_minor": outstanding}


def test_a_fully_paid_invoice_of_a_waiting_request_can_be_retried() -> None:
    assert can_retry_apply("awaiting_payment", _invoice("paid", 0)) is None


@pytest.mark.parametrize("status", ["pending", "approved", "rejected", "cancelled"])
def test_only_a_request_waiting_for_payment_qualifies(status: str) -> None:
    assert can_retry_apply(status, _invoice("paid", 0)) is not None


def test_a_request_without_an_invoice_is_refused() -> None:
    assert can_retry_apply("awaiting_payment", None) is not None


@pytest.mark.parametrize(
    "invoice",
    [_invoice("issued", 150000), _invoice("overdue", 50000), _invoice("void", 0)],
)
def test_an_unpaid_partly_paid_or_void_invoice_is_refused(invoice: dict[str, object]) -> None:
    assert can_retry_apply("awaiting_payment", invoice) is not None
