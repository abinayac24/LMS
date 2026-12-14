"""Institution 360 (Phase 6): the pure rules behind the usage bars and the attention flags."""

from datetime import UTC, datetime, timedelta

import pytest

from app.platform_admin.overview import attention_flags, limit_status

NOW = datetime(2026, 12, 8, 12, 0, tzinfo=UTC)


@pytest.mark.parametrize(
    ("used", "limit", "expected"),
    [
        (5, None, ("unlimited", None)),
        (0, 10, ("ok", 0.0)),
        (7, 10, ("ok", 70.0)),
        (8, 10, ("near", 80.0)),  # 80 % is the first "near" value
        (9, 10, ("near", 90.0)),
        (10, 10, ("at_limit", 100.0)),
        (11, 10, ("over", 110.0)),
        (1, 0, ("over", None)),
        (0, 0, ("at_limit", None)),
    ],
)
def test_limit_status(used: float, limit: int | None, expected: tuple[str, float | None]) -> None:
    assert limit_status(used, limit) == expected


def test_no_flags_for_a_healthy_institution() -> None:
    assert (
        attention_flags(
            state="active",
            term_end=NOW + timedelta(days=200),
            now=NOW,
            overdue_invoices=0,
            pending_request=False,
        )
        == []
    )


def test_expiring_within_thirty_days_is_flagged_but_not_after() -> None:
    soon = attention_flags(
        state="active",
        term_end=NOW + timedelta(days=30),
        now=NOW,
        overdue_invoices=0,
        pending_request=False,
    )
    later = attention_flags(
        state="active",
        term_end=NOW + timedelta(days=30, seconds=1),
        now=NOW,
        overdue_invoices=0,
        pending_request=False,
    )
    assert soon == ["expiring_soon"]
    assert later == []


def test_grace_and_restricted_replace_expiring_soon() -> None:
    past = NOW - timedelta(days=1)
    assert attention_flags(
        state="grace", term_end=past, now=NOW, overdue_invoices=0, pending_request=False
    ) == ["in_grace"]
    assert attention_flags(
        state="restricted", term_end=past, now=NOW, overdue_invoices=0, pending_request=False
    ) == ["restricted"]


def test_overdue_invoice_and_open_request_are_added() -> None:
    assert attention_flags(
        state="active",
        term_end=None,
        now=NOW,
        overdue_invoices=2,
        pending_request=True,
    ) == ["overdue_invoice", "open_request"]
