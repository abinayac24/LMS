"""Liveness and readiness probes. Public (no auth, no tenant context)."""

from typing import Any

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel

from app.authz.dependencies import public_endpoint
from app.core.errors import ServiceUnavailableError
from app.core.logging import get_logger
from app.core.responses import Envelope, ok
from app.db.session import ping_database

router = APIRouter(prefix="/health", tags=["health"], dependencies=[Depends(public_endpoint)])
logger = get_logger(__name__)


class HealthStatus(BaseModel):
    status: str


class ReadinessStatus(BaseModel):
    status: str
    checks: dict[str, str]


@router.get("", response_model=Envelope[HealthStatus], summary="Liveness probe")
async def liveness() -> dict[str, Any]:
    return ok({"status": "ok"})


@router.get("/ready", response_model=Envelope[ReadinessStatus], summary="Readiness probe")
async def readiness(request: Request) -> dict[str, Any]:
    checks: dict[str, str] = {}
    try:
        await ping_database(request.app.state.engine)
        checks["postgres"] = "ok"
    except Exception as exc:  # noqa: BLE001
        logger.warning("readiness_postgres_failed", error_type=type(exc).__name__)
        checks["postgres"] = "unavailable"
    try:
        await request.app.state.redis.ping()
        checks["redis"] = "ok"
    except Exception as exc:  # noqa: BLE001
        logger.warning("readiness_redis_failed", error_type=type(exc).__name__)
        checks["redis"] = "unavailable"

    if any(v != "ok" for v in checks.values()):
        raise ServiceUnavailableError(
            "Dependencies unavailable",
            details=[{"field": k, "message": v} for k, v in checks.items()],
        )
    return ok({"status": "ready", "checks": checks})
