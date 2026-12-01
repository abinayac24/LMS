"""Request-scoped context helpers.

The correlation ID lives in the ASGI scope state (``scope["state"]``) so exception
handlers that run outside the middleware stack can still read it, and is mirrored to
structlog contextvars so every log line carries it.
"""

import uuid
from typing import Any

CORRELATION_HEADER = "X-Correlation-Id"
REQUEST_ID_HEADER = "X-Request-Id"
STATE_KEY = "correlation_id"

# Accept only reasonably shaped inbound IDs; anything else is replaced.
_MAX_INBOUND_ID_LENGTH = 128


def new_correlation_id() -> str:
    return str(uuid.uuid4())


def sanitize_inbound_id(value: str | None) -> str | None:
    if not value:
        return None
    value = value.strip()
    if not value or len(value) > _MAX_INBOUND_ID_LENGTH:
        return None
    if not all(ch.isalnum() or ch in "-_.:" for ch in value):
        return None
    return value


def get_correlation_id(request: Any) -> str | None:
    """Read the correlation ID from a Starlette Request (backed by ``scope["state"]``)."""
    state = getattr(request, "state", None)
    value = getattr(state, STATE_KEY, None)
    return value if isinstance(value, str) else None
