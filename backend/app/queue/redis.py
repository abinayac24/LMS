"""Shared async Redis client factory (cache, rate limiting; ARQ pool arrives with the worker)."""

from redis.asyncio import Redis


def create_redis(url: str) -> Redis:
    client: Redis = Redis.from_url(url, decode_responses=True, health_check_interval=30)
    return client
