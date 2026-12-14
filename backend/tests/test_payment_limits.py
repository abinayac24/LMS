"""Payment-route rate limits: sliding window, per route, per user and institution, headers, fallback."""

import uuid
from types import SimpleNamespace
from typing import Any

import pytest
from app.core.errors import RateLimitError
from app.modules.plan import payment_limits


class FakeRedis:
    """eval() runs the same sliding-window maths as the Lua script."""

    def __init__(self, broken: bool = False) -> None:
        self.window = payment_limits.LocalWindow()
        self.broken = broken

    async def eval(self, script: str, n: int, key: str, window: int, now: float) -> list[int]:
        if self.broken:
            raise ConnectionError("redis down")
        count, ttl = self.window.hit(key, int(window), now)
        return [count, ttl]


class FakeDb:
    def __init__(self) -> None:
        self.commits = 0

    async def commit(self) -> None:
        self.commits += 1


@pytest.fixture(autouse=True)
def fresh_local(monkeypatch: pytest.MonkeyPatch) -> list[Any]:
    monkeypatch.setattr(payment_limits, "_local", payment_limits.LocalWindow())
    audits: list[Any] = []

    async def fake_audit(ctx: Any, action: str, entity: str, *a: Any, **k: Any) -> None:
        audits.append((action, k.get("outcome")))

    monkeypatch.setattr(payment_limits, "audit", fake_audit)
    return audits


def _request(redis: FakeRedis | None) -> Any:
    settings = SimpleNamespace(
        rate_limit_window_seconds=60,
        rate_limit_payment_start_per_min=2,
        rate_limit_payment_verify_per_min=2,
        rate_limit_payment_read_per_min=2,
    )
    return SimpleNamespace(
        app=SimpleNamespace(state=SimpleNamespace(redis=redis, settings=settings))
    )


def _ctx(tenant: uuid.UUID, user: uuid.UUID) -> Any:
    return SimpleNamespace(tenant_id=tenant, user_id=user, db=FakeDb())


def _resp() -> Any:
    return SimpleNamespace(headers={})


async def _call(dep: Any, redis: FakeRedis | None, ctx: Any, resp: Any = None) -> Any:
    response = resp or _resp()
    await dep(_request(redis), response, ctx)
    return response


async def test_a_user_is_stopped_after_their_budget_and_told_when_to_retry() -> None:
    dep = payment_limits.payment_rate_limit(payment_limits.START)
    redis, ctx = FakeRedis(), _ctx(uuid.uuid4(), uuid.uuid4())
    for _ in range(2):
        await _call(dep, redis, ctx)
    with pytest.raises(RateLimitError) as err:
        await _call(dep, redis, ctx)
    h = err.value.headers
    assert (
        int(h["Retry-After"]) >= 1
        and h["RateLimit-Remaining"] == "0"
        and h["RateLimit-Limit"] == "2"
    )


async def test_every_answer_reports_the_remaining_budget() -> None:
    dep = payment_limits.payment_rate_limit(payment_limits.READ)
    resp = await _call(dep, FakeRedis(), _ctx(uuid.uuid4(), uuid.uuid4()))
    assert resp.headers["RateLimit-Limit"] == "2" and resp.headers["RateLimit-Remaining"] == "1"
    assert int(resp.headers["RateLimit-Reset"]) >= 1


async def test_budgets_are_per_route() -> None:
    start = payment_limits.payment_rate_limit(payment_limits.START)
    verify = payment_limits.payment_rate_limit(payment_limits.VERIFY)
    redis, ctx = FakeRedis(), _ctx(uuid.uuid4(), uuid.uuid4())
    for _ in range(2):
        await _call(start, redis, ctx)
    await _call(verify, redis, ctx)  # the verify budget is untouched


async def test_another_institution_is_not_affected() -> None:
    dep = payment_limits.payment_rate_limit(payment_limits.START)
    redis, user = FakeRedis(), uuid.uuid4()
    for _ in range(2):
        await _call(dep, redis, _ctx(uuid.uuid4(), user))
    await _call(dep, redis, _ctx(uuid.uuid4(), user))


async def test_many_users_of_one_institution_hit_the_institution_cap() -> None:
    dep = payment_limits.payment_rate_limit(payment_limits.START)
    redis, tenant = FakeRedis(), uuid.uuid4()
    for _ in range(6):  # cap = 3 x 2, each user stays under their own 2
        await _call(dep, redis, _ctx(tenant, uuid.uuid4()))
    with pytest.raises(RateLimitError) as err:
        await _call(dep, redis, _ctx(tenant, uuid.uuid4()))
    assert err.value.headers["RateLimit-Limit"] == "6"


async def test_a_redis_outage_degrades_to_a_per_process_limit() -> None:
    dep = payment_limits.payment_rate_limit(payment_limits.START)
    ctx = _ctx(uuid.uuid4(), uuid.uuid4())
    for redis in (FakeRedis(broken=True), None):
        local_ctx = ctx if redis is not None else _ctx(uuid.uuid4(), uuid.uuid4())
        for _ in range(2):
            await _call(dep, redis, local_ctx)
        with pytest.raises(RateLimitError):  # still limited, never "no limit"
            await _call(dep, redis, local_ctx)


async def test_repeated_requests_after_a_block_are_audited_once(fresh_local: list[Any]) -> None:
    dep = payment_limits.payment_rate_limit(payment_limits.START)
    redis, ctx = FakeRedis(), _ctx(uuid.uuid4(), uuid.uuid4())
    for _ in range(2):
        await _call(dep, redis, ctx)
    for _ in range(payment_limits.AUDIT_AFTER_BLOCKED + 4):
        with pytest.raises(RateLimitError):
            await _call(dep, redis, ctx)
    assert fresh_local == [("plan.payment_rate_limited", "denied")]
    assert ctx.db.commits == 1  # the audit row is committed before the refusal


def test_the_sliding_window_has_no_double_burst_at_a_boundary() -> None:
    window = payment_limits.LocalWindow()
    for _ in range(10):
        window.hit("k", 60, now=59.0)
    count, _ = window.hit("k", 60, now=61.0)
    assert count >= 10
