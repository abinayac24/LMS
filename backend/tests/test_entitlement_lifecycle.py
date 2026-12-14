"""The LMS copy of the subscription lifecycle rule, to the second (mirrors the console's tests)."""

from datetime import UTC, datetime, timedelta

from app.entitlements.lifecycle import compute_state, grace_end

END = datetime(2030, 1, 1, 12, 0, 0, tzinfo=UTC)
ONE = timedelta(seconds=1)


def snap(**over: object) -> dict[str, object]:
    base: dict[str, object] = {
        "subscription_status": "active",
        "term_end": END.isoformat(),
        "grace_seconds": 10,
    }
    base.update(over)
    return base


def test_boundaries_are_exact_to_the_second() -> None:
    assert compute_state(snap(), END - ONE) == "active"
    assert compute_state(snap(), END) == "grace"
    assert compute_state(snap(), END + timedelta(seconds=9)) == "grace"
    assert compute_state(snap(), END + timedelta(seconds=10)) == "restricted"


def test_zero_grace_goes_straight_to_restricted() -> None:
    assert compute_state(snap(grace_seconds=0), END) == "restricted"


def test_no_end_date_is_always_active() -> None:
    assert compute_state(snap(term_end=None), END + timedelta(days=9999)) == "active"
    assert grace_end(snap(term_end=None)) is None


def test_suspended_and_cancelled_are_restricted() -> None:
    assert compute_state(snap(subscription_status="suspended"), END - ONE) == "restricted"
    assert compute_state(snap(subscription_status="cancelled"), END - ONE) == "restricted"


def test_missing_grace_uses_seven_days() -> None:
    s = snap(grace_seconds=None)
    assert compute_state(s, END + timedelta(days=7) - ONE) == "grace"
    assert compute_state(s, END + timedelta(days=7)) == "restricted"
