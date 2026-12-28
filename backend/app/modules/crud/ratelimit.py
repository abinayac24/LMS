"""Per-user rate limit for write requests (create / update / transition / settings).

The auth endpoints already have an IP-based limiter (``middleware/rate_limit.py``). This one is a
FastAPI dependency because it needs the authenticated user: the key is (tenant, user), so one
noisy account cannot slow a whole institution and tenants never share a counter. Like the
middleware it fails open when Redis is unreachable.
"""

from typing import Any

from fastapi import Depends, Request

from app.api.deps import get_auth_context
from app.authz.context import AuthContext
from app.core.errors import RateLimitError
from app.core.logging import get_logger

logger = get_logger(__name__)


async def write_rate_limit(request: Request, ctx: AuthContext = Depends(get_auth_context)) -> None:
    redis: Any = getattr(request.app.state, "redis", None)
    if redis is None:
        return
    settings = request.app.state.settings
    key = f"rl:write:{ctx.tenant_id}:{ctx.user_id}"
    try:
        async with redis.pipeline(transaction=True) as pipe:
            pipe.incr(key)
            pipe.expire(key, settings.rate_limit_window_seconds, nx=True)
            pipe.ttl(key)
            count, _, ttl = await pipe.execute()
    except Exception as exc:  # noqa: BLE001 - fail open on any Redis problem
        logger.warning("write_rate_limit_unavailable", error_type=type(exc).__name__)
        return
    if count > settings.rate_limit_write_per_min:
        logger.warning("write_rate_limited", limit=settings.rate_limit_write_per_min)
        raise RateLimitError(headers={"Retry-After": str(max(int(ttl), 1))})


async def attempt_rate_limit(
    request: Request, ctx: AuthContext = Depends(get_auth_context)
) -> None:
    """Separate budget for the traffic of a running assessment attempt (autosave and heartbeat).

    A student mid-exam sends many small requests that are legitimate, so they must neither be throttled
    by the ordinary write budget nor be able to use up the write budget of the rest of their account.
    The key is (tenant, user); a runaway client is still stopped. Fails open like the other limiter.
    """
    redis: Any = getattr(request.app.state, "redis", None)
    if redis is None:
        return
    settings = request.app.state.settings
    key = f"rl:attempt:{ctx.tenant_id}:{ctx.user_id}"
    try:
        async with redis.pipeline(transaction=True) as pipe:
            pipe.incr(key)
            pipe.expire(key, settings.rate_limit_window_seconds, nx=True)
            pipe.ttl(key)
            count, _, ttl = await pipe.execute()
    except Exception as exc:  # noqa: BLE001 - fail open on any Redis problem
        logger.warning("attempt_rate_limit_unavailable", error_type=type(exc).__name__)
        return
    if count > settings.rate_limit_attempt_per_min:
        logger.warning("attempt_rate_limited", limit=settings.rate_limit_attempt_per_min)
        raise RateLimitError(headers={"Retry-After": str(max(int(ttl), 1))})
