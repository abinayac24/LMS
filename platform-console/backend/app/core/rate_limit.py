"""Redis rate limiting (sliding window, one atomic Lua call per check).

Two failure modes, chosen per call site and stated at the call:
- `fail_closed=True` (login, refresh, logout, invitation preview/accept): if Redis cannot be
  reached the request is refused with 503. These endpoints are the brute-force surface, so
  "limiter down" must not mean "no limits".
- `fail_closed=False` (tenant routes): the outage is logged and a per-process limit applies, so a
  Redis outage does not take the product down.

Keys never contain an email or token: the account bucket uses a hash of the normalized email, and
it is charged whether or not the account exists, so the limiter reveals nothing about accounts.
Tenant keys carry organization, workspace and user ids so one tenant can never spend another's
budget: `rl:org:{o}:workspace:{w}:user:{u}:api`.

Unauthenticated endpoints are limited BEFORE any password hashing, so a flood cannot burn CPU.
"""

import hashlib
import logging
import math
import threading
import time
from uuid import UUID

from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.redis_client import get_redis

logger = logging.getLogger("app.rate_limit")

# Sliding-window counter (one atomic Lua call). The count is the hits in this window plus the share
# of the previous window that still overlaps the last `window` seconds, so there is no double burst
# at a window boundary (a fixed window lets 2x through). The SAME script runs in the LMS
# (modules/plan/payment_limits.py), so one key behaves identically in both apps.
# Returns {estimated hits, seconds until the window turns}.
_WINDOW = """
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
    """The same sliding-window maths in this process's memory. Used ONLY when Redis cannot be
    reached and the call site fails open, so an outage degrades to a per-process limit instead of
    no limit."""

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


def rate_limited(retry_after: int, *, limit: int | None = None) -> AppError:
    headers = {"Retry-After": str(max(1, retry_after))}
    if limit is not None:
        headers.update(
            {
                "RateLimit-Limit": str(limit),
                "RateLimit-Remaining": "0",
                "RateLimit-Reset": str(max(1, retry_after)),
            }
        )
    return AppError(429, "RATE_LIMITED", "Too many requests. Try again later.", headers=headers)


def unavailable() -> AppError:
    return AppError(503, "SERVICE_UNAVAILABLE", "Service temporarily unavailable")


def hit(key: str, window: int) -> tuple[int, int]:
    """Count one hit on `key`: (estimated hits in the sliding window, seconds until it turns)."""
    count, ttl = get_redis().eval(_WINDOW, 1, key, window, time.time())
    return int(count), int(ttl)


def enforce(key: str, *, limit: int, fail_closed: bool) -> None:
    """Count one hit on `key`; raise 429 when the window's budget is spent."""
    window = get_settings().rate_limit_window_seconds
    try:
        count, ttl = hit(key, window)
    except Exception:
        logger.warning("rate limiter unavailable", exc_info=True)
        if fail_closed:
            raise unavailable() from None
        count, ttl = _local.hit(key, window)  # degrade to a per-process limit, never to no limit
    if count > limit:
        raise rate_limited(ttl, limit=limit)


def _ip_part(ip: str | None) -> str:
    return ip or "unknown"


def email_hash(email: str) -> str:
    return hashlib.sha256(email.strip().lower().encode("utf-8")).hexdigest()[:32]


def limit_login(ip: str | None, email: str) -> None:
    settings = get_settings()
    enforce(
        f"rl:auth:login:ip:{_ip_part(ip)}",
        limit=settings.rate_limit_login_ip,
        fail_closed=True,
    )
    enforce(
        f"rl:auth:login:acct:{email_hash(email)}",
        limit=settings.rate_limit_login_account,
        fail_closed=True,
    )


def limit_cookie_endpoint(ip: str | None, name: str) -> None:
    """Refresh and logout, per client IP (the refresh token itself is the credential)."""
    enforce(
        f"rl:auth:{name}:ip:{_ip_part(ip)}",
        limit=get_settings().rate_limit_cookie_ip,
        fail_closed=True,
    )


def limit_invitation(ip: str | None, name: str) -> None:
    enforce(
        f"rl:auth:invitation-{name}:ip:{_ip_part(ip)}",
        limit=get_settings().rate_limit_invitation_ip,
        fail_closed=True,
    )


def limit_tenant(organization_id: UUID, workspace_id: UUID, user_id: UUID) -> None:
    enforce(
        f"rl:org:{organization_id}:workspace:{workspace_id}:user:{user_id}:api",
        limit=get_settings().rate_limit_tenant_user,
        fail_closed=False,
    )


def limit_platform(user_id: UUID, *, write: bool) -> None:
    """A Super Admin's budget, one for reads and one for writes (`rl:platform:user:{u}:{kind}`).

    A write that cannot be counted is refused (503): it changes platform state, and the same
    routes already need Redis for idempotency. A read that cannot be counted proceeds, so a Redis
    outage does not lock administrators out of looking at the platform.
    """
    settings = get_settings()
    enforce(
        f"rl:platform:user:{user_id}:{'write' if write else 'read'}",
        limit=settings.rate_limit_platform_write if write else settings.rate_limit_platform_read,
        fail_closed=write,
    )


def limit_email_test(user_id: UUID) -> None:
    """The "send test email" button, on top of the ordinary write budget.

    It makes the server open a connection to a host an administrator typed, so it gets its own,
    much smaller budget. A test that cannot be counted is refused (503), like any write.
    """
    enforce(
        f"rl:platform:user:{user_id}:email-test",
        limit=get_settings().rate_limit_email_test,
        fail_closed=True,
    )


def limit_account(user_id: UUID, name: str, *, write: bool) -> None:
    """Budget for an account's OWN routes (profile, own sessions), for either surface.

    Fails open in both directions: ending your own session must keep working during an outage.
    """
    settings = get_settings()
    enforce(
        f"rl:account:{user_id}:{name}",
        limit=settings.rate_limit_platform_write if write else settings.rate_limit_platform_read,
        fail_closed=False,
    )


def limit_webhook(ip: str | None, name: str) -> None:
    """A payment gateway's callbacks, per sender IP. Fails OPEN: a limiter outage must never make us
    drop a payment notice (the signature is the real protection, and the gateway retries)."""
    enforce(f"rl:webhook:{name}:ip:{_ip_part(ip)}", limit=300, fail_closed=False)


# Per institution per window. Looser than the LMS's per-user budgets: a backstop that still protects
# the payment gateway if the LMS limiter is down or a caller other than the LMS appears.
PAYMENT_BUDGETS = {"start": 30, "verify": 60, "read": 300}


def limit_payment(organization_id: UUID, kind: str) -> None:
    """Online-payment routes, per institution. Fails OPEN: a limiter outage must not stop a payment
    a customer is making right now (the LMS limits per user; the gateway has its own limits)."""
    key = f"rl:payment:{kind}:org:{organization_id}"
    enforce(key, limit=PAYMENT_BUDGETS[kind], fail_closed=False)
