"""Correlation ID middleware (pure ASGI).

Accepts an inbound ``X-Request-Id`` / ``X-Correlation-Id`` (sanitized) or generates one,
stores it in the scope state and structlog contextvars, and echoes it on every response.
"""

import structlog
from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.context import (
    CORRELATION_HEADER,
    REQUEST_ID_HEADER,
    STATE_KEY,
    new_correlation_id,
    sanitize_inbound_id,
)


class CorrelationIdMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] not in ("http", "websocket"):
            await self.app(scope, receive, send)
            return

        headers = Headers(scope=scope)
        correlation_id = (
            sanitize_inbound_id(headers.get(REQUEST_ID_HEADER))
            or sanitize_inbound_id(headers.get(CORRELATION_HEADER))
            or new_correlation_id()
        )
        scope.setdefault("state", {})[STATE_KEY] = correlation_id

        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(correlation_id=correlation_id)

        async def send_with_header(message: Message) -> None:
            if message["type"] == "http.response.start":
                MutableHeaders(scope=message)[CORRELATION_HEADER] = correlation_id
            await send(message)

        try:
            await self.app(scope, receive, send_with_header)
        finally:
            structlog.contextvars.clear_contextvars()
