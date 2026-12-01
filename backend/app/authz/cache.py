"""Redis cache for a user's effective grants.

Key layout: ``authz:{tenant}:{version}:{user}`` where ``version`` is a per-tenant counter
(``authz:ver:{tenant}``). Invalidation:

* ``invalidate_user``   - delete one user's entry (role assignment changed).
* ``invalidate_tenant`` - bump the tenant version, orphaning every cached entry
                          (role-permission change, bulk operations).

Redis outages never break authorization: they degrade to a database read.
"""

import json
import uuid
from typing import Any

from app.authz.types import Grant
from app.core.logging import get_logger

logger = get_logger(__name__)


class PermissionCache:
    def __init__(self, redis: Any, ttl_seconds: int) -> None:
        self.redis = redis
        self.ttl = ttl_seconds

    async def _version(self, tenant_id: uuid.UUID) -> str:
        value = await self.redis.get(f"authz:ver:{tenant_id}")
        return str(value) if value is not None else "0"

    async def _key(self, tenant_id: uuid.UUID, user_id: uuid.UUID) -> str:
        return f"authz:{tenant_id}:{await self._version(tenant_id)}:{user_id}"

    async def get(self, tenant_id: uuid.UUID, user_id: uuid.UUID) -> list[Grant] | None:
        try:
            raw = await self.redis.get(await self._key(tenant_id, user_id))
        except Exception as exc:  # noqa: BLE001 - cache must never break authorization
            logger.warning("authz_cache_read_failed", error_type=type(exc).__name__)
            return None
        if raw is None:
            return None
        try:
            return [
                Grant(
                    permission=item["p"],
                    scope_type=item["t"],
                    scope_id=uuid.UUID(item["i"]) if item["i"] else None,
                )
                for item in json.loads(raw)
            ]
        except (ValueError, KeyError, TypeError):
            return None

    async def set(
        self,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        grants: list[Grant],
        max_ttl_seconds: int | None = None,
    ) -> None:
        ttl = self.ttl if max_ttl_seconds is None else max(1, min(self.ttl, max_ttl_seconds))
        payload = json.dumps(
            [
                {"p": g.permission, "t": g.scope_type, "i": str(g.scope_id) if g.scope_id else None}
                for g in grants
            ]
        )
        try:
            await self.redis.set(await self._key(tenant_id, user_id), payload, ex=ttl)
        except Exception as exc:  # noqa: BLE001
            logger.warning("authz_cache_write_failed", error_type=type(exc).__name__)

    async def invalidate_user(self, tenant_id: uuid.UUID, user_id: uuid.UUID) -> None:
        try:
            await self.redis.delete(await self._key(tenant_id, user_id))
        except Exception as exc:  # noqa: BLE001
            logger.warning("authz_cache_invalidate_failed", error_type=type(exc).__name__)

    async def invalidate_tenant(self, tenant_id: uuid.UUID) -> None:
        try:
            await self.redis.incr(f"authz:ver:{tenant_id}")
        except Exception as exc:  # noqa: BLE001
            logger.warning("authz_cache_invalidate_failed", error_type=type(exc).__name__)
