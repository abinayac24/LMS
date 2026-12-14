import uuid
from typing import Any

import pytest

from app.core import rate_limit
from app.core.exceptions import AppError


class FakeRedis:
    """Enough of Redis for the limiter: eval() applies the same sliding-window maths as the Lua script."""

    def __init__(self, broken: bool = False) -> None:
        self.local = rate_limit.LocalWindow()
        self.broken = broken

    def eval(self, script: str, n: int, key: str, window: int, now: float) -> tuple[int, int]:
        if self.broken:
            raise ConnectionError("down")
        return self.local.hit(key, int(window), now)


@pytest.fixture(autouse=True)
def fresh_local(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(rate_limit, "_local", rate_limit.LocalWindow())


def test_an_institution_is_stopped_after_its_budget(monkeypatch: pytest.MonkeyPatch) -> None:
    redis, org = FakeRedis(), uuid.uuid4()
    monkeypatch.setattr(rate_limit, "get_redis", lambda: redis)
    for _ in range(rate_limit.PAYMENT_BUDGETS["start"]):
        rate_limit.limit_payment(org, "start")
    with pytest.raises(AppError) as err:
        rate_limit.limit_payment(org, "start")
    assert err.value.status_code == 429


def test_a_refusal_tells_the_caller_where_they_stand(monkeypatch: pytest.MonkeyPatch) -> None:
    redis = FakeRedis()
    monkeypatch.setattr(rate_limit, "get_redis", lambda: redis)
    key = "rl:test:headers"
    with pytest.raises(AppError) as err:
        for _ in range(3):
            rate_limit.enforce(key, limit=2, fail_closed=False)
    headers = err.value.headers
    assert headers["RateLimit-Limit"] == "2" and headers["RateLimit-Remaining"] == "0"
    assert int(headers["Retry-After"]) >= 1 and headers["RateLimit-Reset"] == headers["Retry-After"]


def test_routes_and_institutions_have_separate_budgets(monkeypatch: pytest.MonkeyPatch) -> None:
    redis = FakeRedis()
    monkeypatch.setattr(rate_limit, "get_redis", lambda: redis)
    a, b = uuid.uuid4(), uuid.uuid4()
    for _ in range(rate_limit.PAYMENT_BUDGETS["start"]):
        rate_limit.limit_payment(a, "start")
    rate_limit.limit_payment(a, "verify")
    rate_limit.limit_payment(b, "start")


def test_a_redis_outage_still_limits_per_process(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(rate_limit, "get_redis", lambda: FakeRedis(broken=True))
    org = uuid.uuid4()
    for _ in range(rate_limit.PAYMENT_BUDGETS["verify"]):
        rate_limit.limit_payment(org, "verify")  # fails open, but is counted locally
    with pytest.raises(AppError) as err:
        rate_limit.limit_payment(org, "verify")
    assert err.value.status_code == 429


def test_a_closed_limiter_refuses_when_redis_is_down(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(rate_limit, "get_redis", lambda: FakeRedis(broken=True))
    with pytest.raises(AppError) as err:
        rate_limit.enforce("rl:test:closed", limit=5, fail_closed=True)
    assert err.value.status_code == 503


def test_no_double_burst_at_a_window_boundary() -> None:
    """A fixed window would let 10 through at second 59 and 10 more at second 61."""
    window = rate_limit.LocalWindow()
    for _ in range(10):
        window.hit("k", 60, now=59.0)
    count, _ = window.hit(
        "k", 60, now=61.0
    )  # 2 s into the next window: ~97 % of the last still counts
    assert count >= 10


def test_old_hits_age_out() -> None:
    window = rate_limit.LocalWindow()
    for _ in range(10):
        window.hit("k", 60, now=10.0)
    count, ttl = window.hit("k", 60, now=200.0)
    assert count == 1 and 1 <= ttl <= 60


def test_budgets_cover_every_kind_used() -> None:
    kinds: Any = rate_limit.PAYMENT_BUDGETS
    assert set(kinds) == {"start", "verify", "read"}
