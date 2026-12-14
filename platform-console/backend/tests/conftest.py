import base64
import os

# Settings are read from the environment; set safe test values before the app is imported.
os.environ.setdefault("AGNOHIRE_ENVIRONMENT", "test")
os.environ.setdefault("AGNOHIRE_DATABASE_URL", "postgresql+psycopg://test:test@localhost:1/test")
os.environ.setdefault("AGNOHIRE_REDIS_URL", "redis://localhost:1/0")
# Test-only signing key (never a real secret); the API refuses to boot without one.
os.environ.setdefault("AGNOHIRE_JWT_SIGNING_KEY", "test-only-jwt-signing-key-0123456789abcdef")
os.environ.setdefault("AGNOHIRE_INVITATION_TOKEN_KEY", "test-only-invitation-key-fedcba9876543210")
# Test-only Fernet key (32 bytes, url-safe base64) for the stored SMTP password; never a real secret.
os.environ.setdefault(
    "AGNOHIRE_SETTINGS_ENCRYPTION_KEY",
    base64.urlsafe_b64encode(b"test-only-settings-key-01234567!").decode("ascii"),
)

from collections.abc import Iterator

import pytest
from fastapi import APIRouter, FastAPI, Request
from fastapi.testclient import TestClient

from app.core.exceptions import AppError
from app.core.pagination import PageDep, resolve_sort, validate_filters
from app.core.responses import success_body
from app.main import create_app


def _test_router() -> APIRouter:
    router = APIRouter(prefix="/_test")

    @router.get("/boom")
    def boom() -> None:
        raise RuntimeError("super-secret-db-password in connection string")

    @router.get("/app-error")
    def app_error() -> None:
        raise AppError(409, "CONFLICT_TEST", "Conflict happened", [{"field": "x"}])

    @router.get("/int/{value}")
    def int_param(value: int) -> dict[str, int]:
        return {"value": value}

    @router.get("/items")
    def items(
        request: Request,
        page: PageDep,
        sort_by: str | None = None,
        sort_order: str | None = None,
        status: str | None = None,
    ) -> dict[str, object]:
        sort = resolve_sort(sort_by, sort_order, allowed={"name", "created_at"}, default="name")
        filters = validate_filters({"status": status}, allowed={"status"})
        return success_body(
            request,
            {"sort": [sort.field, sort.order], "filters": filters},
            meta=page.meta(total=45),
        )

    return router


@pytest.fixture
def app() -> FastAPI:
    application = create_app()
    application.include_router(_test_router())
    return application


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    # raise_server_exceptions=False so we can assert on the 500 response the client would see.
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client
