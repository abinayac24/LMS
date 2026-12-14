"""Payment velocity guard: repeated failures pause online payment starts for one institution."""

import uuid
from typing import Any

import pytest

from app.core import rate_limit
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.platform_admin import payment_guard, settle


class GuardRedis:
    def __init__(self, broken: bool = False) -> None:
        self.keys: dict[str, int] = {}
        self.ttls: dict[str, int] = {}
        self.local = rate_limit.LocalWindow()
        self.broken = broken

    def _check(self) -> None:
        if self.broken:
            raise ConnectionError("down")

    def set(self, key: str, value: Any, nx: bool = False, ex: int | None = None) -> bool:
        self._check()
        if nx and key in self.keys:
            return False
        self.keys[key] = value
        self.ttls[key] = ex or 0
        return True

    def ttl(self, key: str) -> int:
        self._check()
        return self.ttls.get(key, -2) if key in self.keys else -2

    def delete(self, key: str) -> int:
        self._check()
        return 1 if self.keys.pop(key, None) is not None else 0

    def scan_iter(self, match: str, count: int = 0) -> list[str]:
        self._check()
        prefix = match.rstrip("*")
        return [k for k in list(self.keys) if k.startswith(prefix)]

    def eval(self, script: str, n: int, key: str, window: int, now: float) -> tuple[int, int]:
        self._check()
        return self.local.hit(key, int(window), now)


@pytest.fixture
def env(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    redis = GuardRedis()
    sent: dict[str, list[Any]] = {"audit": [], "alert": []}
    monkeypatch.setattr(payment_guard, "get_redis", lambda: redis)
    monkeypatch.setattr(rate_limit, "get_redis", lambda: redis)
    monkeypatch.setattr(settle, "_audit", lambda *a, **k: sent["audit"].append((a, k)))
    monkeypatch.setattr(settle, "_alert", lambda *a, **k: sent["alert"].append(a))
    return {"redis": redis, "sent": sent}


def _fail(org: uuid.UUID, times: int, ids: bool = True) -> None:
    for i in range(times):
        payment_guard.record_failure(org, dedupe_id=f"pay_{i}" if ids else None)


def test_failures_below_the_threshold_do_not_pause(env: dict[str, Any]) -> None:
    org = uuid.uuid4()
    _fail(org, get_settings().payment_failure_threshold - 1)
    payment_guard.assert_not_paused(org)
    assert env["sent"]["alert"] == []


def test_reaching_the_threshold_pauses_alerts_and_audits_once(env: dict[str, Any]) -> None:
    org = uuid.uuid4()
    _fail(org, get_settings().payment_failure_threshold + 3)
    with pytest.raises(AppError) as err:
        payment_guard.assert_not_paused(org)
    assert err.value.status_code == 429 and err.value.code == "PAYMENTS_PAUSED"
    assert int(err.value.headers["Retry-After"]) == get_settings().payment_hold_seconds
    assert len(env["sent"]["alert"]) == 1 and len(env["sent"]["audit"]) == 1


def test_the_same_failure_arriving_twice_counts_once(env: dict[str, Any]) -> None:
    org = uuid.uuid4()
    for _ in range(get_settings().payment_failure_threshold + 2):
        payment_guard.record_failure(org, dedupe_id="pay_same")  # browser AND webhook
    payment_guard.assert_not_paused(org)


def test_one_institution_does_not_pause_another(env: dict[str, Any]) -> None:
    a, b = uuid.uuid4(), uuid.uuid4()
    _fail(a, get_settings().payment_failure_threshold)
    payment_guard.assert_not_paused(b)


def test_an_admin_can_lift_the_pause_and_the_count_restarts(env: dict[str, Any]) -> None:
    org = uuid.uuid4()
    _fail(org, get_settings().payment_failure_threshold)
    assert payment_guard.clear(org) is True
    payment_guard.assert_not_paused(org)
    assert payment_guard.clear(org) is False


def test_holds_are_listed_with_time_left(env: dict[str, Any]) -> None:
    org = uuid.uuid4()
    _fail(org, get_settings().payment_failure_threshold)
    holds = payment_guard.list_holds()
    assert holds == [
        {"organization_id": str(org), "seconds_left": get_settings().payment_hold_seconds}
    ]


def test_a_redis_outage_never_blocks_a_payment(env: dict[str, Any]) -> None:
    env["redis"].broken = True
    org = uuid.uuid4()
    payment_guard.record_failure(org, dedupe_id="pay_1")  # must not raise
    payment_guard.assert_not_paused(org)
    assert payment_guard.seconds_paused(org) == 0


def test_the_pause_message_is_plain_and_has_no_internals() -> None:
    text = payment_guard.pause_message(95)
    assert "2 minutes" in text and "pay_" not in text and "redis" not in text.lower()
