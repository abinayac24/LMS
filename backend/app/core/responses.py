"""Standard success / error envelopes (spec sections 5.5 and 5.6)."""

from typing import Any

from fastapi import Request
from pydantic import BaseModel, Field


class Meta(BaseModel):
    request_id: str | None = None
    page: int | None = None
    page_size: int | None = None
    total: int | None = None
    total_pages: int | None = None


class SuccessEnvelope[T](BaseModel):
    success: bool = True
    message: str
    data: T
    meta: Meta


class ErrorBody(BaseModel):
    code: str
    details: list[dict[str, Any]] = Field(default_factory=list)


class ErrorEnvelope(BaseModel):
    success: bool = False
    message: str
    error: ErrorBody
    meta: Meta


def get_request_id(request: Request) -> str | None:
    value = getattr(request.state, "request_id", None)
    return value if isinstance(value, str) else None


def success_body(
    request: Request,
    data: Any,
    message: str = "OK",
    meta: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "success": True,
        "message": message,
        "data": data,
        "meta": {"request_id": get_request_id(request), **(meta or {})},
    }


def error_body(
    request: Request,
    code: str,
    message: str,
    details: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    return {
        "success": False,
        "message": message,
        "error": {"code": code, "details": details or []},
        "meta": {"request_id": get_request_id(request)},
    }


ERROR_RESPONSES: dict[int | str, dict[str, Any]] = {
    422: {"model": ErrorEnvelope, "description": "Validation error"},
    500: {"model": ErrorEnvelope, "description": "Internal error"},
}
