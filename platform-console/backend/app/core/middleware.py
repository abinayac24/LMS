"""Request-correlation ID and request logging (pure ASGI middleware)."""

import logging
import re
import time
import uuid

from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core import steptimer
from app.core.logging import request_id_var

SLOW_REQUEST_MS = 1000.0

REQUEST_ID_HEADER = "X-Request-ID"
# Only accept well-formed inbound IDs; anything else is replaced (prevents log injection).
_VALID_REQUEST_ID = re.compile(r"^[A-Za-z0-9-]{8,64}$")

logger = logging.getLogger("app.request")


def resolve_request_id(inbound: str | None) -> str:
    if inbound and _VALID_REQUEST_ID.fullmatch(inbound):
        return inbound
    return str(uuid.uuid4())


class RequestContextMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request_id = resolve_request_id(Headers(scope=scope).get(REQUEST_ID_HEADER))
        # request.state reads scope["state"]; the exception handlers use it.
        scope.setdefault("state", {})["request_id"] = request_id
        token = request_id_var.set(request_id)
        started = time.perf_counter()
        status = 500

        async def send_with_id(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                MutableHeaders(scope=message)[REQUEST_ID_HEADER] = request_id
            await send(message)

        try:
            # Any request slower than SLOW_REQUEST_MS leaves one "payment timing" line: its database
            # round trips, new connections and named steps (no data, only names and milliseconds).
            with steptimer.trace(
                steptimer.label_for(scope["method"], scope["path"]),
                only_if_slower_than_ms=SLOW_REQUEST_MS,
            ):
                await self.app(scope, receive, send_with_id)
        finally:
            logger.info(
                "request completed",
                extra={
                    "fields": {
                        "method": scope["method"],
                        "path": scope["path"],  # no query string: may carry tokens
                        "status": status,
                        "duration_ms": round((time.perf_counter() - started) * 1000, 2),
                    }
                },
            )
            request_id_var.reset(token)
