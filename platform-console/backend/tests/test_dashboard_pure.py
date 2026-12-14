"""Pure rules behind the dashboard's organizations table (no database, no LMS)."""

from app.platform_admin.dashboard import dashboard_status, overall_usage_percent


def test_usage_is_the_busiest_limit() -> None:
    used = {"students": 50.0, "campuses": 3.0, "storage": 10.0}
    limits = {"students": 100, "campuses": 4, "storage": 100}
    assert overall_usage_percent(used, limits) == 75.0


def test_usage_can_pass_one_hundred_and_missing_usage_counts_as_zero() -> None:
    assert overall_usage_percent({"students": 120.0}, {"students": 100, "staff": 10}) == 120.0
    assert overall_usage_percent({}, {"students": 100}) == 0.0


def test_usage_is_none_without_a_finite_limit() -> None:
    assert overall_usage_percent({"students": 5.0}, {}) is None
    assert overall_usage_percent({"students": 5.0}, {"students": 0}) is None


def test_status_priority() -> None:
    assert dashboard_status(org_status="suspended", license_status=None, state=None) == "suspended"
    assert (
        dashboard_status(org_status="active", license_status="suspended", state="grace")
        == "suspended"
    )
    assert (
        dashboard_status(org_status="active", license_status="active", state="restricted")
        == "restricted"
    )
    assert (
        dashboard_status(org_status="active", license_status="active", state="grace") == "in_grace"
    )
    assert dashboard_status(org_status="active", license_status=None, state=None) == "active"
