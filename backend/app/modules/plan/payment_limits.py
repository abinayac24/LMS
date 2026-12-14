"""Rate limits for the online-payment routes (Phase 8b-5).

* Sliding window (not a fixed one): no double burst at a window boundary. The Lua script is the SAME text
  the console runs (platform-console/backend/app/core/rate_limit.py), and a test pins that, so a key
  behaves identically in both apps.
* Every budget is counted per (institution, user) AND per institution, per route, so one account or a
  team of accounts cannot hammer the payment gateway through us.
* If Redis cannot be reached the limit degrades to a per-process one (never to "no limit").
* Callers always learn where they stand: `RateLimit-Limit/Remaining/Reset` on every answer and
  `Retry-After` on a 429, so a client can wait instead of hammering.
* A caller who keeps going after being blocked is audited ONCE per window (`plan.payment_rate_limited`),
  and every block is a structured log line carrying the route and institution id (no personal data).
* Keys hold ids only.
"""

import math
import threading
import time
from collections.abc import Awaitable, Callable
from typing import Any

from fastapi import Depends, Request, Response

from app.api.deps import get_auth_context
from app.authz.context import AuthContext
from app.core.errors import RateLimitError
from app.core.logging import get_logger
from app.modules.crud.toolkit import audit

logger = get_logger(__name__)

# name -> Settings attribute holding the per-user budget per window
START = ("pay-start", "rate_limit_payment_start_per_min")  # creates a gateway order
VERIFY = ("pay-verify", "rate_limit_payment_verify_per_min")  # confirms a payment with the gateway
READ = ("pay-read", "rate_limit_payment_read_per_min")  # summary and status polling
# One institution may use at most this many times a user's budget across all its users.
TENANT_MULTIPLE = 3
# A caller still sending this many requests AFTER being blocked is written to the audit trail.
AUDIT_AFTER_BLOCKED = 5

# Keep byte-for-byte equal to the console's script (a test compares them).
WINDOW_SCRIPT = """
local window = tonumber(ARGV[1])
local now = tonumber(ARGV[2])
local idx = math.floor(now / window)
local cur = redis.call('INCR', KEYS[1] .. ':' .. idx)
if cur == 1 then redis.call('EXPIRE', KEYS[1] .. ':' .. idx, window * 2) end
local prev = tonumber(redis.call('GET', KEYS[1] .. ':' .. (idx - 1)) or '0')
local into = (now - idx * window) / window
local est = math.floor(prev * (1 - into) + cur)
local ttl = math.ceil(window - (now - idx * window))
return {est, ttl}
"""


class LocalWindow:
    """The same maths in this process's memory: the fallback when Redis cannot be reached."""

    MAX_KEYS = 10_000

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._counts: dict[str, dict[int, int]] = {}

    def hit(self, key: str, window: int, now: float | None = None) -> tuple[int, int]:
        t = time.time() if now is None else now
        idx = int(t // window)
        with self._lock:
            if len(self._counts) > self.MAX_KEYS:
                self._counts = {k: v for k, v in self._counts.items() if max(v) >= idx - 1}
            slot = self._counts.setdefault(key, {})
            slot[idx] = slot.get(idx, 0) + 1
            for old in [i for i in slot if i < idx - 1]:
                del slot[old]
            into = (t - idx * window) / window
            estimate = int(slot.get(idx - 1, 0) * (1 - into) + slot[idx])
        return estimate, math.ceil(window - (t - idx * window))


_local = LocalWindow()


async def hit(redis: Any, key: str, window: int) -> tuple[int, int]:
    """Count one hit: (estimated hits in the sliding window, seconds until it turns)."""
    count, ttl = await redis.eval(WINDOW_SCRIPT, 1, key, window, time.time())
    return int(count), max(int(ttl), 1)


async def _count(redis: Any, key: str, window: int) -> tuple[int, int]:
    if redis is not None:
        try:
            return await hit(redis, key, window)
        except Exception as exc:  # noqa: BLE001 - degrade to the local limiter on any Redis problem
            logger.warning("payment_rate_limit_redis_unavailable", error_type=type(exc).__name__)
    return _local.hit(key, window)


def payment_rate_limit(budget: tuple[str, str]) -> Callable[..., Awaitable[None]]:
    name, attr = budget

    async def dependency(
        request: Request, response: Response, ctx: AuthContext = Depends(get_auth_context)
    ) -> None:
        redis: Any = getattr(request.app.state, "redis", None)
        settings = request.app.state.settings
        per_user = int(getattr(settings, attr))
        window = int(settings.rate_limit_window_seconds)
        user_count, user_ttl = await _count(
            redis, f"rl:{name}:{ctx.tenant_id}:{ctx.user_id}", window
        )
        org_count, org_ttl = await _count(redis, f"rl:{name}:{ctx.tenant_id}", window)
        org_limit = per_user * TENANT_MULTIPLE
        blocked_user, blocked_org = user_count > per_user, org_count > org_limit
        if blocked_user or blocked_org:
            limit, wait = (per_user, user_ttl) if blocked_user else (org_limit, org_ttl)
            logger.warning(
                "payment_rate_limited",
                route=name, tenant_id=str(ctx.tenant_id), scope="user" if blocked_user else "institution",
            )  # fmt: skip
            if blocked_user and user_count == per_user + AUDIT_AFTER_BLOCKED:
                await audit(
                    ctx, "plan.payment_rate_limited", "plan", None, {"route": name},
                    outcome="denied", reason="Repeated requests after being blocked",
                )  # fmt: skip
                await ctx.db.commit()  # the audit row must survive the refusal below
            raise RateLimitError(
                "Too many attempts. Please wait a moment and try again.",
                headers={
                    "Retry-After": str(wait),
                    "RateLimit-Limit": str(limit),
                    "RateLimit-Remaining": "0",
                    "RateLimit-Reset": str(wait),
                },
            )
        response.headers["RateLimit-Limit"] = str(per_user)
        response.headers["RateLimit-Remaining"] = str(max(0, per_user - user_count))
        response.headers["RateLimit-Reset"] = str(user_ttl)

    return dependency
