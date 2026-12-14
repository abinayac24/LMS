"""Application errors and the central exception handlers.

Handlers never put stack traces, exception text, or request input into responses.
Details for unexpected errors go to the server log only.
"""

import logging
from http import HTTPStatus
from typing import Any, cast

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.middleware import REQUEST_ID_HEADER
from app.core.responses import error_body, get_request_id

logger = logging.getLogger("app.errors")


class AppError(Exception):
    """An expected, client-safe error. `message` and `details` are returned to the client."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        details: list[dict[str, Any]] | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details or []
        self.headers = headers or {}


def _respond(
    request: Request,
    status_code: int,
    code: str,
    message: str,
    details: list[dict[str, Any]] | None = None,
    extra_headers: dict[str, str] | None = None,
) -> JSONResponse:
    headers = dict(extra_headers or {})
    request_id = get_request_id(request)
    if request_id:
        headers[REQUEST_ID_HEADER] = request_id
    return JSONResponse(
        status_code=status_code,
        content=error_body(request, code, message, details),
        headers=headers,
    )


async def _app_error_handler(request: Request, exc: Exception) -> JSONResponse:
    app_error = cast(AppError, exc)  # registered only for AppError
    return _respond(
        request,
        app_error.status_code,
        app_error.code,
        app_error.message,
        app_error.details,
        app_error.headers,
    )


async def _validation_handler(request: Request, exc: Exception) -> JSONResponse:
    validation_error = cast(RequestValidationError, exc)  # registered only for this type
    details = [
        {
            # loc[0] is body/query/path/header; the rest names the field.
            "field": ".".join(str(part) for part in err["loc"][1:]),
            "location": str(err["loc"][0]) if err["loc"] else "",
            "message": err["msg"],
            "type": err["type"],
        }
        for err in validation_error.errors()
    ]
    return _respond(request, 422, "VALIDATION_ERROR", "Request validation failed", details)


async def _http_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    http_error = cast(StarletteHTTPException, exc)  # registered only for this type
    status_code = http_error.status_code
    phrase = HTTPStatus(status_code).phrase if status_code in HTTPStatus else "Error"
    code = phrase.upper().replace(" ", "_").replace("'", "")
    return _respond(request, status_code, code, phrase)


async def _database_unavailable_handler(request: Request, exc: Exception) -> JSONResponse:
    """The database could not be reached in time: a retryable 503, not an opaque 500."""
    logger.error("database unavailable", exc_info=exc)
    return _respond(
        request, 503, "DATABASE_UNAVAILABLE",
        "The service is busy for a moment. Please try again in a few seconds.",
        extra_headers={"Retry-After": "5"},
    )  # fmt: skip


async def _unhandled_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.error("unhandled exception", exc_info=exc)
    return _respond(request, 500, "INTERNAL_ERROR", "An unexpected error occurred")


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, _app_error_handler)
    app.add_exception_handler(RequestValidationError, _validation_handler)
    app.add_exception_handler(StarletteHTTPException, _http_exception_handler)
    app.add_exception_handler(OperationalError, _database_unavailable_handler)
    app.add_exception_handler(Exception, _unhandled_handler)
