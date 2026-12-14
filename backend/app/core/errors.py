"""Application error hierarchy and exception handlers.

Every error leaves the API as ``{"error": {code, message, details, correlationId}}``.
Handlers cover our own ``AppError`` tree, FastAPI/Pydantic request validation,
Starlette HTTP errors (404/405 ...) and any unhandled exception (opaque 500).
"""

from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.context import CORRELATION_HEADER, get_correlation_id
from app.core.logging import get_logger
from app.core.responses import error_body

logger = get_logger(__name__)


class AppError(Exception):
    """Base class for expected, client-visible errors."""

    status_code: int = 500
    code: str = "INTERNAL_ERROR"
    default_message: str = "Internal server error"

    def __init__(
        self,
        message: str | None = None,
        *,
        details: list[dict[str, Any]] | None = None,
        code: str | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        self.message = message or self.default_message
        self.details = details or []
        self.headers = headers or {}
        if code is not None:
            self.code = code
        super().__init__(self.message)


class ValidationFailedError(AppError):
    status_code = 400
    code = "VALIDATION_ERROR"
    default_message = "Request validation failed"


class UnauthorizedError(AppError):
    status_code = 401
    code = "UNAUTHORIZED"
    default_message = "Authentication required"


class ForbiddenError(AppError):
    status_code = 403
    code = "FORBIDDEN"
    default_message = "You do not have permission to perform this action"


class TenantError(ForbiddenError):
    code = "TENANT_FORBIDDEN"
    default_message = "Tenant access denied"


class NotFoundError(AppError):
    """Also used for resources of other tenants: never reveal their existence."""

    status_code = 404
    code = "NOT_FOUND"
    default_message = "Resource not found"


class ConflictError(AppError):
    status_code = 409
    code = "CONFLICT"
    default_message = "Request conflicts with current state"


class PreconditionFailedError(AppError):
    status_code = 412
    code = "PRECONDITION_FAILED"
    default_message = "Resource version mismatch"


class BusinessRuleError(AppError):
    status_code = 422
    code = "BUSINESS_RULE_VIOLATION"
    default_message = "Request violates a business rule"


class LicenseError(AppError):
    status_code = 402
    code = "LICENSE_LIMIT"
    default_message = "License or entitlement limit reached"


class RateLimitError(AppError):
    status_code = 429
    code = "RATE_LIMITED"
    default_message = "Too many requests"


class ServiceUnavailableError(AppError):
    status_code = 503
    code = "SERVICE_UNAVAILABLE"
    default_message = "Service temporarily unavailable"


_STATUS_CODES = {
    400: "BAD_REQUEST",
    401: "UNAUTHORIZED",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    405: "METHOD_NOT_ALLOWED",
    409: "CONFLICT",
    413: "PAYLOAD_TOO_LARGE",
    415: "UNSUPPORTED_MEDIA_TYPE",
    422: "UNPROCESSABLE_ENTITY",
    429: "RATE_LIMITED",
}


def _json(
    request: Request,
    status_code: int,
    code: str,
    message: str,
    details: list[dict[str, Any]] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    correlation_id = get_correlation_id(request)
    out_headers = dict(headers or {})
    if correlation_id:
        out_headers.setdefault(CORRELATION_HEADER, correlation_id)
    return JSONResponse(
        status_code=status_code,
        content=error_body(code, message, details, correlation_id),
        headers=out_headers,
    )


async def app_error_handler(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, AppError)
    if exc.status_code >= 500:
        logger.error("app_error", code=exc.code, message=exc.message)
    return _json(request, exc.status_code, exc.code, exc.message, exc.details, exc.headers)


async def validation_error_handler(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)
    errors = exc.errors()
    details = [
        {
            "field": ".".join(str(part) for part in err.get("loc", ())),
            "message": _clean_message(err),
            "type": err.get("type", "value_error"),
        }
        for err in errors
    ]
    # One failed rule of our own (a cross-field validator such as "end must be after start"):
    # say what it is instead of the generic text, so forms can show it as-is.
    message = ValidationFailedError.default_message
    if len(errors) == 1 and errors[0].get("type") == "value_error":
        message = details[0]["message"]
    return _json(request, 400, ValidationFailedError.code, message, details)


def _clean_message(err: Any) -> str:
    message = str(err.get("msg", "Invalid value"))
    # Pydantic prefixes messages raised by our own validators with "Value error, ".
    return message.removeprefix("Value error, ") if err.get("type") == "value_error" else message


async def http_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, StarletteHTTPException)
    code = _STATUS_CODES.get(exc.status_code, "HTTP_ERROR")
    message = str(exc.detail) if exc.detail else code.replace("_", " ").capitalize()
    headers = dict(exc.headers) if exc.headers else None
    return _json(request, exc.status_code, code, message, headers=headers)


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    # The plan-limit trigger (migration 0027) is the last line of defence against two requests racing
    # past a limit; it answers like the application-level check instead of a 500.
    if "tenant_plan_limit" in str(getattr(exc, "orig", "")):
        return _json(request, 409, "PLAN_LIMIT_REACHED", "This is not available right now.")
    # Never leak internals to the client; full detail goes to the log.
    logger.exception("unhandled_exception", error_type=type(exc).__name__)
    return _json(request, 500, AppError.code, AppError.default_message)


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, app_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)
