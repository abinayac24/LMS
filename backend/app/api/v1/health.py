"""Health endpoints. Unauthenticated; expose only ok/unavailable, never internals."""

from fastapi import APIRouter, Request

from app.core.exceptions import AppError
from app.core.redis_client import check_redis
from app.core.responses import SuccessEnvelope, success_body
from app.database.session import check_database

router = APIRouter(prefix="/health", tags=["health"])


# exclude_none keeps `meta` to just request_id on non-paginated responses (spec 5.5).
@router.get("", summary="Liveness", response_model_exclude_none=True)
def liveness(request: Request) -> SuccessEnvelope[dict[str, str]]:
    return SuccessEnvelope.model_validate(success_body(request, {"status": "ok"}))


@router.get(
    "/ready",
    summary="Readiness (PostgreSQL and Redis)",
    response_model_exclude_none=True,
)
def readiness(request: Request) -> SuccessEnvelope[dict[str, object]]:
    components = {
        "database": "ok" if check_database() else "unavailable",
        "redis": "ok" if check_redis() else "unavailable",
    }
    if any(state != "ok" for state in components.values()):
        raise AppError(
            503,
            "SERVICE_UNAVAILABLE",
            "Service is not ready",
            [{"component": name, "status": state} for name, state in components.items()],
        )
    return SuccessEnvelope.model_validate(
        success_body(request, {"status": "ok", "components": components})
    )
