"""Pure rules of Usage & Analytics (no database, no LMS)."""

from datetime import UTC, datetime

import pytest

from app.core.exceptions import AppError
from app.platform_admin import analytics

NOW = datetime(2026, 12, 12, 10, 30, tzinfo=UTC)


def test_window_bounds() -> None:
    since, prev = analytics.window_bounds("30d", NOW)
    assert (NOW - since).days == 30 and (NOW - prev).days == 60
    assert analytics.window_bounds("all", NOW)[0].year == 1970
    with pytest.raises(AppError):
        analytics.check_range("2y")


def test_change_pct() -> None:
    assert analytics.change_pct(120, 100) == 20.0
    assert analytics.change_pct(50, 100) == -50.0
    assert analytics.change_pct(5, 0) is None


def test_limit_rows_and_busiest() -> None:
    limits = [
        {"key": "max_students", "name": "Students", "unit": None, "value": 100},
        {"key": "max_courses", "name": "Courses", "unit": None, "value": None},
        {"key": "storage_gb", "name": "Storage", "unit": "GB", "value": 10},
        {"key": "max_upload_mb", "name": "Upload size", "unit": "MB", "value": 50},
    ]
    rows = analytics.limit_rows(limits, {"students": 94, "courses": 9000, "storage_gb": 5})
    by = {r["key"]: r for r in rows}
    assert by["max_students"]["status"] == "near" and by["max_students"]["percent"] == 94.0
    assert by["max_courses"]["status"] == "unlimited" and by["max_courses"]["percent"] is None
    assert by["storage_gb"]["status"] == "ok"
    assert "max_upload_mb" not in by  # no usage count behind it
    assert analytics.busiest(rows)["key"] == "max_students"
    assert analytics.busiest([by["max_courses"]]) is None


def test_capacity_lists() -> None:
    orgs = [
        {"id": "a", "name": "A", "usage_percent": 94.0, "usage_status": "near"},
        {"id": "b", "name": "B", "usage_percent": 40.0, "usage_status": "ok"},
        {"id": "c", "name": "C", "usage_percent": 120.0, "usage_status": "over"},
        {"id": "d", "name": "D", "usage_percent": None, "usage_status": "unlimited"},
    ]
    lists = analytics.capacity_lists(orgs)
    assert [o["id"] for o in lists["near"]] == ["c", "a"]
    assert [o["id"] for o in lists["top"]] == ["c", "a", "b"]


def test_revenue_block_per_currency() -> None:
    totals = [
        {"currency": "INR", "total": 900, "cur": 300, "prv": 150},
        {"currency": "USD", "total": 50, "cur": 0, "prv": 0},
    ]
    by_bucket = {("INR", "2026-12-01"): 300, ("USD", "2026-11-01"): 50}
    buckets = ["2026-11-01", "2026-12-01"]
    win = analytics.revenue_block(totals, by_bucket, buckets, windowed=True)
    assert win["series"]["INR"] == [0, 300] and win["series"]["USD"] == [50, 0]
    assert win["kpi"][0] == {"currency": "INR", "value_minor": 300, "change": 100.0}
    allt = analytics.revenue_block(totals, by_bucket, buckets, windowed=False)
    assert allt["kpi"][0]["value_minor"] == 900 and allt["kpi"][0]["change"] is None


def test_kpi_semantics() -> None:
    data = {"totals": {"students": 500}, "new": {"students": 30}, "prev": {"students": 20}}
    assert analytics.kpi(data, "students", windowed=False) == {"value": 500, "change": None}
    assert analytics.kpi(data, "students", windowed=True) == {"value": 30, "change": 50.0}


def test_csv_is_formula_safe() -> None:
    data = {
        "range": "all",
        "organizations": [
            {
                "name": "=cmd()", "code": "X", "plan_name": "Pro", "plan_status": "active",
                "usage_percent": None, "campuses": 1, "students": 2, "staff": 3, "courses": 4,
                "storage_gb": 0.5,
            }
        ],
    }  # fmt: skip
    out = analytics.platform_csv(data)
    assert "'=cmd()" in out and out.splitlines()[0].startswith("Range,Organization")


def test_cache_reuses_a_recent_answer(monkeypatch: pytest.MonkeyPatch) -> None:
    analytics._cache.clear()
    calls: list[int] = []

    def load() -> dict[str, int]:
        calls.append(1)
        return {"n": len(calls)}

    assert analytics._cached(("t", "1"), load) == {"n": 1}
    assert analytics._cached(("t", "1"), load) == {"n": 1}
    assert len(calls) == 1
    monkeypatch.setattr(analytics, "CACHE_SECONDS", 0.0)
    assert analytics._cached(("t", "1"), load) == {"n": 2}
    analytics._cache.clear()
