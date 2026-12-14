"""Read an institution's entitlement snapshot (cached) and record would-be refusals.

Fail open, always: a Redis or database problem here must never take an institution down, so every
failure is logged and treated as "no restriction".
"""

import json
import logging
import uuid
from datetime import UTC, datetime
from typing import Any

from fastapi import FastAPI
from sqlalchemy import text

from app.db.tenant_context import bind_tenant

logger = logging.getLogger("app.entitlements")

CACHE_TTL_SECONDS = 60
SHADOW_TTL_SECONDS = 30 * 24 * 3600
_NONE = "-"


def _key(tenant_id: uuid.UUID) -> str:
    return f"ent:v1:{tenant_id}"


def _shadow_key(tenant_id: uuid.UUID) -> str:
    return f"ent:shadow:{tenant_id}"


_SELECT = text(
    "SELECT plan_code, plan_name, subscription_status, features, limits, term_end, grace_seconds,"
    " export_when_restricted, mode, license, source_version FROM tenant_entitlements WHERE tenant_id = :t"
)


def row_to_snapshot(row: Any) -> dict[str, Any]:
    return {
        "plan_code": row.plan_code,
        "plan_name": row.plan_name,
        "subscription_status": row.subscription_status,
        "features": row.features,
        "limits": row.limits,
        "term_end": row.term_end.isoformat() if row.term_end else None,
        "grace_seconds": row.grace_seconds,
        "export_when_restricted": row.export_when_restricted,
        "mode": row.mode,
        "license": row.license or {},
        "version": row.source_version,
    }


async def load(app: FastAPI, tenant_id: uuid.UUID) -> dict[str, Any] | None:
    """The tenant's snapshot, or None when it has no plan (= unrestricted)."""
    redis = app.state.redis
    try:
        cached = await redis.get(_key(tenant_id))
        if cached is not None:
            return None if cached == _NONE else json.loads(cached)
    except Exception:
        logger.warning("entitlement cache read failed", exc_info=True)
    try:
        async with app.state.session_factory() as session:
            await bind_tenant(session, tenant_id, None)
            row = (await session.execute(_SELECT, {"t": tenant_id})).first()
            await session.rollback()
    except Exception:
        logger.warning("entitlement lookup failed; treating as unrestricted", exc_info=True)
        return None
    snapshot = row_to_snapshot(row) if row is not None else None
    try:
        await redis.set(
            _key(tenant_id),
            _NONE if snapshot is None else json.dumps(snapshot),
            ex=CACHE_TTL_SECONDS,
        )
    except Exception:
        logger.warning("entitlement cache write failed", exc_info=True)
    return snapshot


async def invalidate(app: FastAPI, tenant_id: uuid.UUID) -> None:
    try:
        await app.state.redis.delete(_key(tenant_id))
    except Exception:
        logger.warning("entitlement cache invalidation failed", exc_info=True)


async def record_would_block(app: FastAPI, tenant_id: uuid.UUID, features: list[str]) -> None:
    """Report-only: count (per tenant and feature) the requests a plan WOULD have refused."""
    stamp = datetime.now(UTC).isoformat()
    for feature in features:
        logger.info(
            "entitlement.would_block",
            extra={"tenant_id": str(tenant_id), "feature": feature},
        )
    try:
        redis = app.state.redis
        key = _shadow_key(tenant_id)
        async with redis.pipeline(transaction=False) as pipe:
            for feature in features:
                pipe.hincrby(key, feature, 1)
                pipe.hset(key, f"{feature}:last", stamp)
            pipe.expire(key, SHADOW_TTL_SECONDS)
            await pipe.execute()
    except Exception:
        logger.warning("entitlement shadow write failed", exc_info=True)


async def shadow_counts(app: FastAPI, tenant_id: uuid.UUID) -> dict[str, Any]:
    try:
        raw = await app.state.redis.hgetall(_shadow_key(tenant_id))
    except Exception:
        logger.warning("entitlement shadow read failed", exc_info=True)
        return {}
    counts: dict[str, Any] = {}
    for field, value in raw.items():
        if field.endswith(":last"):
            counts.setdefault(field[:-5], {})["last_at"] = value
        else:
            counts.setdefault(field, {})["count"] = int(value)
    return counts
