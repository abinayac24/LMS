"""FastAPI application factory."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_v1_router
from app.core.config import Settings, get_settings
from app.core.context import CORRELATION_HEADER, REQUEST_ID_HEADER
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging, get_logger
from app.db.session import create_engine, create_session_factory
from app.middleware.correlation_id import CorrelationIdMiddleware
from app.middleware.rate_limit import RateLimitMiddleware
from app.middleware.request_logging import RequestLoggingMiddleware
from app.middleware.security_headers import SecurityHeadersMiddleware
from app.queue.redis import create_redis

logger = get_logger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level, json_logs=True)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine = create_engine(settings)
        app.state.engine = engine
        app.state.session_factory = create_session_factory(engine)
        app.state.redis = create_redis(settings.redis_url)
        logger.info("app_started", env=settings.env)
        try:
            yield
        finally:
            arq_pool = getattr(app.state, "arq", None)
            if arq_pool is not None:
                await arq_pool.aclose()
            await app.state.redis.aclose()
            await engine.dispose()
            logger.info("app_stopped")

    docs = settings.docs_enabled
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        lifespan=lifespan,
        docs_url=f"{settings.api_prefix}/docs" if docs else None,
        redoc_url=None,
        openapi_url=f"{settings.api_prefix}/openapi.json" if docs else None,
    )
    app.state.settings = settings

    # Middleware: the LAST one added is the OUTERMOST. Order outer -> inner:
    # correlation id -> request logging -> security headers -> CORS -> rate limit -> app
    auth_paths = [
        f"{settings.api_prefix}/auth/login",
        f"{settings.api_prefix}/auth/refresh",
        f"{settings.api_prefix}/auth/accept-invitation",
        f"{settings.api_prefix}/platform/auth/login",
    ]
    app.add_middleware(
        RateLimitMiddleware,
        paths=auth_paths,
        limit=settings.rate_limit_auth_per_min,
        window_seconds=settings.rate_limit_window_seconds,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,  # refresh-token cookie; origins are an explicit allow-list
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=[
            "Authorization",
            "Content-Type",
            "Idempotency-Key",
            "If-Match",
            "X-Requested-With",
            "X-Tenant-Slug",
            "X-Portal",
            REQUEST_ID_HEADER,
        ],
        expose_headers=[CORRELATION_HEADER, "Retry-After"],
        max_age=600,
    )
    app.add_middleware(SecurityHeadersMiddleware, hsts_max_age=settings.hsts_max_age_seconds)
    app.add_middleware(RequestLoggingMiddleware)
    app.add_middleware(CorrelationIdMiddleware)

    register_exception_handlers(app)
    app.include_router(api_v1_router, prefix=settings.api_prefix)
    return app


def __getattr__(name: str) -> FastAPI:
    """Lazy ``app`` attribute so ``uvicorn app.main:app`` works while importing this module
    (e.g. from tests) never requires environment configuration."""
    if name == "app":
        return create_app()
    raise AttributeError(name)
