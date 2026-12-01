"""Request logging middleware (pure ASGI).

Logs one structured line per request: method, path, status, duration, client IP.
Deliberately omits query strings, headers, cookies and bodies (may contain secrets).
Later phases bind ``tenant_id`` / ``user_id`` to contextvars; they appear automatically.
"""

import time

import structlog
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.logging import get_logger

logger = get_logger("app.request")

_QUIET_PATHS = {"/api/v1/health"}  # liveness probes: log at debug to avoid noise


class RequestLoggingMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        start = time.perf_counter()
        status_holder = {"status": 500}

        async def send_wrapper(message: Message) -> None:
            if message["type"] == "http.response.start":
                status_holder["status"] = message["status"]
            await send(message)

        structlog.contextvars.bind_contextvars(method=scope["method"], path=scope["path"])
        try:
            await self.app(scope, receive, send_wrapper)
        finally:
            duration_ms = round((time.perf_counter() - start) * 1000, 2)
            client = scope.get("client")
            log = logger.debug if scope["path"] in _QUIET_PATHS else logger.info
            log(
                "request_completed",
                status=status_holder["status"],
                duration_ms=duration_ms,
                client_ip=client[0] if client else None,
            )
