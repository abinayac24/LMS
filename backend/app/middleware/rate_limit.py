"""Redis-backed fixed-window rate limiting for credential endpoints (pure ASGI).

Applies per client IP to ``POST {api_prefix}/auth/login`` and ``/auth/refresh``.
Fails open (logs a warning) if Redis is unreachable so an outage cannot lock users out;
authentication-level lockout (later phase) still protects accounts.
"""

from collections.abc import Iterable
from typing import Any

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from app.core.context import CORRELATION_HEADER, STATE_KEY
from app.core.errors import RateLimitError
from app.core.logging import get_logger
from app.core.responses import error_body

logger = get_logger(__name__)


class RateLimitMiddleware:
    def __init__(
        self,
        app: ASGIApp,
        *,
        paths: Iterable[str],
        limit: int,
        window_seconds: int,
    ) -> None:
        self.app = app
        self.paths = frozenset(paths)
        self.limit = limit
        self.window = window_seconds

    def _client_ip(self, scope: Scope) -> str:
        client = scope.get("client")
        return client[0] if client else "unknown"

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if (
            scope["type"] != "http"
            or scope["method"] != "POST"
            or scope["path"].rstrip("/") not in self.paths
        ):
            await self.app(scope, receive, send)
            return

        redis: Any = getattr(scope["app"].state, "redis", None)
        if redis is None:
            await self.app(scope, receive, send)
            return

        key = f"rl:{scope['path'].rstrip('/')}:{self._client_ip(scope)}"
        try:
            async with redis.pipeline(transaction=True) as pipe:
                pipe.incr(key)
                pipe.expire(key, self.window, nx=True)
                pipe.ttl(key)
                count, _, ttl = await pipe.execute()
        except Exception as exc:  # noqa: BLE001 - fail open on any Redis problem
            logger.warning("rate_limit_unavailable", error_type=type(exc).__name__)
            await self.app(scope, receive, send)
            return

        if count > self.limit:
            retry_after = str(max(int(ttl), 1))
            correlation_id = scope.get("state", {}).get(STATE_KEY)
            headers = {"Retry-After": retry_after}
            if correlation_id:
                headers[CORRELATION_HEADER] = correlation_id
            logger.warning("rate_limited", path=scope["path"], limit=self.limit)
            response = JSONResponse(
                status_code=RateLimitError.status_code,
                content=error_body(
                    RateLimitError.code,
                    RateLimitError.default_message,
                    [{"message": f"Retry after {retry_after} seconds"}],
                    correlation_id,
                ),
                headers=headers,
            )
            await response(scope, receive, send)
            return

        await self.app(scope, receive, send)
