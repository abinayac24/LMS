from fastapi import FastAPI

from app.api.v1.router import API_V1_PREFIX, api_router
from app.auth.tokens import ensure_auth_configured
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging
from app.core.middleware import RequestContextMiddleware


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)
    ensure_auth_configured(settings)  # refuse to boot with a missing or weak JWT signing key

    docs = settings.docs_enabled
    app = FastAPI(
        title="AgnoHire LMS API",
        version="0.1.0",
        openapi_url=f"{API_V1_PREFIX}/openapi.json" if docs else None,
        docs_url=f"{API_V1_PREFIX}/docs" if docs else None,
        redoc_url=None,
    )
    app.add_middleware(RequestContextMiddleware)
    register_exception_handlers(app)
    app.include_router(api_router)
    return app


app = create_app()
