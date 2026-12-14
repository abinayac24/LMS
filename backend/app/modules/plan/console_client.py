"""The LMS's client of the Super Admin console (`/api/v1/internal/institution/{tenant}/...`).

Used for plan requests and the plan list only. Same shared secret as the console's own link to the
LMS (`PLATFORM_SERVICE_KEY`); empty key = the link is closed. A console that is down never takes the
"My plan" page with it: callers get `ConsoleUnavailable` and fall back to what the LMS already holds.
"""

import re
import uuid
from typing import Any

import httpx

from app.core.config import Settings
from app.core.errors import AppError, RateLimitError


class ConsoleUnavailable(Exception):
    """The console cannot be reached or is not configured."""


def camelize(value: Any) -> Any:
    """snake_case keys to camelCase, recursively (the console speaks snake_case, the app camelCase)."""
    if isinstance(value, dict):
        return {
            re.sub(r"_([a-z])", lambda m: m.group(1).upper(), k): camelize(v)
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [camelize(v) for v in value]
    return value


async def call(
    settings: Settings,
    tenant_id: uuid.UUID,
    method: str,
    path: str,
    body: dict[str, Any] | None = None,
    *,
    payment: bool = False,
    extra_headers: dict[str, str] | None = None,
) -> Any:
    if settings.platform_service_key is None:
        raise ConsoleUnavailable("link not configured")
    url = f"{settings.console_url.rstrip('/')}/api/v1/internal/institution/{tenant_id}{path}"
    headers = {"Authorization": f"Bearer {settings.platform_service_key.get_secret_value()}"}
    headers.update(extra_headers or {})
    timeout = (
        settings.console_payment_timeout_seconds if payment else settings.console_timeout_seconds
    )
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.request(method, url, json=body, headers=headers)
    except httpx.HTTPError:
        raise ConsoleUnavailable("unreachable") from None
    if response.status_code in (401, 503) or response.status_code >= 500:
        raise ConsoleUnavailable(f"console answered {response.status_code}")
    payload = response.json() if response.content else {}
    if response.status_code >= 400:
        error = payload.get("error", {}) if isinstance(payload, dict) else {}
        message = str(error.get("message") or "The request was refused")
        if response.status_code == 429:  # a limit or a payment pause: keep the status and the wait
            retry = response.headers.get("Retry-After")
            raise RateLimitError(
                message,
                code=str(error.get("code") or "RATE_LIMITED"),
                headers={"Retry-After": retry} if retry and retry.isdigit() else None,
            )
        refusal = AppError(message, code=str(error.get("code") or "REFUSED"))
        refusal.status_code = response.status_code if response.status_code in (404, 409) else 422
        raise refusal
    return payload.get("data")
