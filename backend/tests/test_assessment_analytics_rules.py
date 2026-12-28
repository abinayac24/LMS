"""Pure analytics maths and the separate attempt rate limit (no database)."""

import types
from typing import Any

import pytest
from app.core.errors import RateLimitError
from app.modules.assessments import analytics_rules as r
from app.modules.crud.ratelimit import attempt_rate_limit


def resp(
    total: float, marks: float, choice: tuple[int, ...] = (), answered: bool = True
) -> r.Response:
    return r.Response(total, marks, 1.0, answered, marks >= 1.0, choice)


def test_describe_and_histogram() -> None:
    d = r.describe([10, 20, 30, 100])
    assert d["mean"] == 40 and d["median"] == 25 and d["min"] == 10 and d["max"] == 100
    assert r.describe([])["mean"] is None
    h = r.histogram([0, 9.9, 10, 55, 100, 100])
    assert [b["count"] for b in h] == [2, 1, 0, 0, 0, 1, 0, 0, 0, 2]  # 100 is in the last bucket
    assert h[0] == {"from": 0, "to": 10, "count": 2}


def test_difficulty_and_discrimination() -> None:
    # 20 students ranked by total: the top 10 all get it right, the bottom 10 all get it wrong
    rs = [resp(100 - i, 1.0 if i < 10 else 0.0) for i in range(20)]
    st = r.item_stats(rs)
    assert st.difficulty == 0.5 and st.discrimination == 1.0 and st.correct_percent == 50.0
    assert st.flags == []
    # the reverse: strong students got it wrong -> negative discrimination is flagged
    bad = r.item_stats([resp(100 - i, 0.0 if i < 10 else 1.0) for i in range(20)])
    assert bad.discrimination == -1.0 and "negative_discrimination" in bad.flags


def test_small_groups_are_not_judged() -> None:
    st = r.item_stats([resp(90, 1.0), resp(50, 0.0), resp(40, 1.0)])
    assert st.attempts == 3 and st.discrimination is None and st.flags == []
    assert r.item_stats([]).difficulty is None


def test_flags_too_easy_hard_skipped() -> None:
    easy = r.item_stats([resp(50 + i, 1.0) for i in range(12)])
    assert "too_easy" in easy.flags and "weak_discrimination" not in easy.flags
    hard = r.item_stats([resp(50 + i, 0.0) for i in range(12)])
    assert "too_hard" in hard.flags
    skipped = r.item_stats([resp(50 + i, 0.0, answered=False) for i in range(12)])
    assert "often_skipped" in skipped.flags


def test_negative_marks_do_not_lower_difficulty_below_zero() -> None:
    rs = [r.Response(50, -0.25, 1.0, True, False) for _ in range(4)]
    assert r.item_stats(rs).difficulty == 0.0


def test_distractors_count_each_option() -> None:
    rs = [
        resp(100 - i, 1.0 if i < 8 else 0.0, (1,) if i < 8 else (0,) if i < 12 else (0, 2))
        for i in range(12)
    ]
    out = r.distractors(rs, [(0, "a"), (1, "b"), (2, "c"), (3, "d")], {1})
    by = {o["position"]: o for o in out}
    assert by[1]["correct"] and by[1]["picked"] == 8 and by[1]["pickedPercent"] == 66.7
    assert by[0]["picked"] == 4 and by[2]["picked"] == 0 and by[3]["picked"] == 0
    assert (
        by[3]["unused"] is True and by[0]["unused"] is False
    )  # 12 attempts: enough to call it unused
    assert by[1]["pickedByTop"] >= by[1]["pickedByBottom"]


class _Pipe:
    def __init__(self, store: dict[str, int]) -> None:
        self.store, self.key = store, ""

    async def __aenter__(self) -> "_Pipe":
        return self

    async def __aexit__(self, *a: Any) -> None:
        return None

    def incr(self, key: str) -> None:
        self.key = key
        self.store[key] = self.store.get(key, 0) + 1

    def expire(self, *a: Any, **k: Any) -> None: ...

    def ttl(self, key: str) -> None: ...

    async def execute(self) -> tuple[int, bool, int]:
        return self.store[self.key], True, 30


class _Redis:
    def __init__(self) -> None:
        self.store: dict[str, int] = {}

    def pipeline(self, transaction: bool = True) -> _Pipe:
        return _Pipe(self.store)


def _req(limit: int, redis: Any) -> Any:
    settings = types.SimpleNamespace(rate_limit_attempt_per_min=limit, rate_limit_window_seconds=60)
    return types.SimpleNamespace(
        app=types.SimpleNamespace(state=types.SimpleNamespace(redis=redis, settings=settings))
    )


async def test_attempt_rate_limit_is_its_own_budget() -> None:
    redis = _Redis()
    ctx = types.SimpleNamespace(tenant_id="t", user_id="u")
    req = _req(3, redis)
    for _ in range(3):
        await attempt_rate_limit(req, ctx)  # type: ignore[arg-type]
    with pytest.raises(RateLimitError):
        await attempt_rate_limit(req, ctx)  # type: ignore[arg-type]
    assert list(redis.store) == ["rl:attempt:t:u"]  # never touches the write budget key
    # another user is unaffected; no Redis means fail open
    await attempt_rate_limit(req, types.SimpleNamespace(tenant_id="t", user_id="other"))  # type: ignore[arg-type]
    await attempt_rate_limit(_req(1, None), ctx)  # type: ignore[arg-type]
