"""Standard response envelopes.

Success: ``{"data": ..., "meta": {...}}``
Error:   ``{"error": {"code", "message", "details", "correlationId"}}``
"""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, SerializerFunctionWrapHandler, model_serializer
from pydantic.alias_generators import to_camel


class Meta(BaseModel):
    """Pagination/extra metadata. All fields optional; extra keys allowed per endpoint."""

    model_config = ConfigDict(extra="allow", alias_generator=to_camel, populate_by_name=True)

    total: int | None = None
    page: int | None = None
    page_size: int | None = None
    next_cursor: str | None = None

    @model_serializer(mode="wrap")
    def _omit_none(self, handler: SerializerFunctionWrapHandler) -> dict[str, Any]:
        return {k: v for k, v in handler(self).items() if v is not None}


class Envelope[T](BaseModel):
    """Success envelope; use as ``response_model=Envelope[MySchema]``."""

    data: T
    meta: Meta = Field(default_factory=Meta)


class ErrorDetail(BaseModel):
    model_config = ConfigDict(extra="allow")

    field: str | None = None
    message: str
    type: str | None = None


class ErrorPayload(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    code: str
    message: str
    details: list[ErrorDetail] = Field(default_factory=list)
    correlation_id: str | None = None


class ErrorEnvelope(BaseModel):
    error: ErrorPayload


def ok(data: Any, meta: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build a success envelope dict (FastAPI serializes it)."""
    return {"data": data, "meta": meta or {}}


def error_body(
    code: str,
    message: str,
    details: list[dict[str, Any]] | None = None,
    correlation_id: str | None = None,
) -> dict[str, Any]:
    return {
        "error": {
            "code": code,
            "message": message,
            "details": details or [],
            "correlationId": correlation_id,
        }
    }
