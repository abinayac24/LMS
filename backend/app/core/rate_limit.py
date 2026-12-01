"""Redis rate limiting (fixed window, one atomic Lua call per check).

Two failure modes, chosen per call site and stated at the call:
- `fail_closed=True` (login, refresh, logout, invitation preview/accept): if Redis cannot be
  reached the request is refused with 503. These endpoints are the brute-force surface, so
  "limiter down" must not mean "no limits".
- `fail_closed=False` (tenant routes): the request proceeds and the outage is logged, so a Redis
  outage does not take the product down.

Keys never contain an email or token: the account bucket uses a hash of the normalized email, and
it is charged whether or not the account exists, so the limiter reveals nothing about accounts.
Tenant keys carry organization, workspace and user ids so one tenant can never spend another's
budget: `rl:org:{o}:workspace:{w}:user:{u}:api`.

Unauthenticated endpoints are limited BEFORE any password hashing, so a flood cannot burn CPU.
"""

import hashlib
import logging
from uuid import UUID

from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.redis_client import get_redis

logger = logging.getLogger("app.rate_limit")

# INCR + EXPIRE are one atomic step; the TTL is re-armed if a key somehow lost it.
_WINDOW = """
local count = redis.call('INCR', KEYS[1])
local ttl = redis.call('TTL', KEYS[1])
if count == 1 or ttl < 0 then
  redis.call('EXPIRE', KEYS[1], ARGV[1])
  ttl = tonumber(ARGV[1])
end
return {count, ttl}
"""


def rate_limited(retry_after: int) -> AppError:
    return AppError(
        429,
        "RATE_LIMITED",
        "Too many requests. Try again later.",
        headers={"Retry-After": str(max(1, retry_after))},
    )


def unavailable() -> AppError:
    return AppError(503, "SERVICE_UNAVAILABLE", "Service temporarily unavailable")


def enforce(key: str, *, limit: int, fail_closed: bool) -> None:
    """Count one hit on `key`; raise 429 when the window's budget is spent."""
    window = get_settings().rate_limit_window_seconds
    try:
        count, ttl = get_redis().eval(_WINDOW, 1, key, window)
    except Exception:
        logger.warning("rate limiter unavailable", exc_info=True)
        if fail_closed:
            raise unavailable() from None
        return
    if int(count) > limit:
        raise rate_limited(int(ttl))


def _ip_part(ip: str | None) -> str:
    return ip or "unknown"


def email_hash(email: str) -> str:
    return hashlib.sha256(email.strip().lower().encode("utf-8")).hexdigest()[:32]


def limit_login(ip: str | None, email: str) -> None:
    settings = get_settings()
    enforce(
        f"rl:auth:login:ip:{_ip_part(ip)}", limit=settings.rate_limit_login_ip, fail_closed=True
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
