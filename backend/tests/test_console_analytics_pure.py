"""Pure rules of the console analytics: chart buckets, running totals, growth against the last period."""

from datetime import UTC, datetime

import pytest
from app.modules.console.analytics import (
    MAX_ALL_BUCKETS,
    change_percent,
    cumulative,
    make_window,
    per_bucket,
)

NOW = datetime(2026, 12, 12, 10, 30, tzinfo=UTC)  # a Saturday


def test_seven_days_is_seven_daily_buckets_ending_today() -> None:
    w = make_window("7d", NOW)
    assert w.bucket == "day"
    assert len(w.starts) == 7
    assert w.starts[-1] == datetime(2026, 12, 12)
    assert w.starts[0] == datetime(2026, 12, 6)
    assert (NOW - w.since).days == 7
    assert (w.since - w.prev_since).days == 7


def test_ninety_days_is_weekly_and_aligned_to_monday() -> None:
    w = make_window("90d", NOW)
    assert w.bucket == "week"
    assert len(w.starts) == 13
    assert all(s.weekday() == 0 for s in w.starts)
    assert w.starts[-1] == datetime(2026, 12, 7)


def test_one_year_is_twelve_months_across_a_year_boundary() -> None:
    w = make_window("1y", datetime(2026, 2, 3, tzinfo=UTC))
    assert w.bucket == "month"
    assert w.starts[0] == datetime(2025, 3, 1)
    assert w.starts[-1] == datetime(2026, 2, 1)
    assert len(w.starts) == 12


def test_all_time_starts_at_the_first_organization_and_is_capped() -> None:
    w = make_window("all", NOW, datetime(2026, 9, 20, tzinfo=UTC))
    assert w.is_all
    assert w.starts == [
        datetime(2026, 9, 1),
        datetime(2026, 10, 1),
        datetime(2026, 11, 1),
        datetime(2026, 12, 1),
    ]
    old = make_window("all", NOW, datetime(2015, 1, 1, tzinfo=UTC))
    assert len(old.starts) == MAX_ALL_BUCKETS
    assert old.starts[-1] == datetime(2026, 12, 1)


def test_all_time_with_nothing_yet_still_has_two_buckets() -> None:
    assert len(make_window("all", NOW).starts) >= 2


def test_unknown_range_is_rejected() -> None:
    with pytest.raises(ValueError):
        make_window("2y", NOW)


def test_cumulative_keeps_what_existed_before_and_fills_gaps() -> None:
    starts = [datetime(2026, 1, 1), datetime(2026, 2, 1), datetime(2026, 3, 1)]
    assert cumulative(10, {starts[0]: 2, starts[2]: 5}, starts) == [12, 12, 17]
    assert per_bucket({starts[1]: 4}, starts) == [0, 4, 0]


def test_change_percent() -> None:
    assert change_percent(120, 100) == 20.0
    assert change_percent(50, 100) == -50.0
    assert change_percent(5, 0) is None
