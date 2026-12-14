"""Redis connectivity: the health check and the shared client for rate limits and idempotency."""

import logging
from functools import lru_cache

import redis

from app.core.config import get_settings

logger = logging.getLogger("app.redis")


def check_redis() -> bool:
    settings = get_settings()
    timeout = settings.health_check_timeout_seconds
    try:
        client = redis.Redis.from_url(
            settings.redis_url, socket_connect_timeout=timeout, socket_timeout=timeout
        )
        try:
            return bool(client.ping())
        finally:
            client.close()
    except Exception:
        logger.warning("redis health check failed", exc_info=True)
        return False


# A blocking command (the worker's wait for a job) must be allowed to outlast the short socket
# timeout the shared client uses to fail fast; this is the margin on top of the wait itself.
BLOCKING_MARGIN_SECONDS = 15


@lru_cache
def get_blocking_redis() -> redis.Redis:
    """A client for commands that block (BLMOVE): its socket timeout is long on purpose."""
    settings = get_settings()
    return redis.Redis.from_url(
        settings.redis_url,
        decode_responses=True,
        socket_connect_timeout=settings.health_check_timeout_seconds,
        socket_timeout=BLOCKING_MARGIN_SECONDS + 60,
    )


@lru_cache
def get_redis() -> redis.Redis:
    """The shared client (text responses, short timeouts so a dead Redis fails fast)."""
    settings = get_settings()
    timeout = settings.health_check_timeout_seconds
    return redis.Redis.from_url(
        settings.redis_url,
        decode_responses=True,
        socket_connect_timeout=timeout,
        socket_timeout=timeout,
    )
