# ruff: noqa: E501
"""Client of the LMS's internal console API (`/api/v1/internal/console`).

Standard library only (no new dependency). Every call carries the shared secret. The LMS is the
single owner of tenant data: this client is how 5172 creates, reads, edits and suspends an
organization without ever touching an LMS table.

Errors are translated to `AppError` with the LMS's own code and message, so the UI shows the real
reason ("An organization with this code already exists", "CAMPUS_LIMIT ...") and never a stack trace.
"""

import contextvars
import copy
import json
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any
from uuid import UUID

from app.core import steptimer
from app.core.config import get_settings
from app.core.exceptions import AppError

PREFIX = "/api/v1/internal/console"

# Inside `reuse_reads()` a repeated GET of the same address is answered from memory (one payment
# settle asks for the same institution several times). Any write clears it, so a read after a
# change is always fresh. Off everywhere else.
_reads: contextvars.ContextVar[dict[tuple[str, tuple[tuple[str, str], ...]], Any] | None] = (
    contextvars.ContextVar("lms_reads", default=None)
)


@contextmanager
def reuse_reads() -> Iterator[None]:
    if _reads.get() is not None:
        yield
        return
    token = _reads.set({})
    try:
        yield
    finally:
        _reads.reset(token)


# Analytics walks every organization inside the LMS, so it gets a longer wait than other calls.
ANALYTICS_TIMEOUT_SECONDS = 60.0


def _timeout_for(path: str, default: float) -> float:
    return max(default, ANALYTICS_TIMEOUT_SECONDS) if "analytics" in path else default


def _request(
    method: str, path: str, body: dict[str, Any] | None = None, **query: Any
) -> dict[str, Any]:
    cache = _reads.get()
    if cache is not None:
        if method != "GET":
            cache.clear()
        else:
            key = (
                path,
                tuple(sorted((k, str(v)) for k, v in query.items() if v is not None)),
            )
            if key not in cache:
                cache[key] = _fetch(method, path, body, **query)
            return copy.deepcopy(cache[key])
    return _fetch(method, path, body, **query)


def _fetch(
    method: str, path: str, body: dict[str, Any] | None = None, **query: Any
) -> dict[str, Any]:
    settings = get_settings()
    if settings.lms_service_key is None:
        raise AppError(
            503,
            "LMS_LINK_NOT_CONFIGURED",
            "The link to the institution service is not configured",
        )
    url = settings.lms_url.rstrip("/") + PREFIX + path
    clean = {k: v for k, v in query.items() if v is not None}
    if clean:
        url += "?" + urllib.parse.urlencode(clean)
    data = json.dumps(body, default=str).encode() if body is not None else None
    req = urllib.request.Request(  # noqa: S310 - fixed, configured http(s) base URL
        url,
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {settings.lms_service_key.get_secret_value()}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
    )
    try:
        with (
            steptimer.step("lms " + steptimer.label_for(method, path)),
            urllib.request.urlopen(  # noqa: S310 - fixed, configured http(s) base URL
                req, timeout=_timeout_for(path, settings.lms_timeout_seconds)
            ) as resp,
        ):
            raw = resp.read()
    except urllib.error.HTTPError as exc:
        raise _translate(exc) from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise AppError(
            503,
            "LMS_UNREACHABLE",
            "The institution service is not reachable right now. Try again.",
        ) from None
    result: dict[str, Any] = json.loads(raw) if raw else {}
    return result


def _translate(exc: urllib.error.HTTPError) -> AppError:
    try:
        payload = json.loads(exc.read() or b"{}")
    except ValueError:
        payload = {}
    err = payload.get("error", {}) if isinstance(payload, dict) else {}
    code = str(err.get("code") or "LMS_ERROR")
    message = str(err.get("message") or "The institution service refused the request")
    details = err.get("details") if isinstance(err.get("details"), list) else None
    status = exc.code if exc.code in (400, 404, 409, 422) else 502
    if exc.code in (401, 503):  # misconfiguration, not the user's mistake
        status, code = 502, "LMS_LINK_REFUSED"
        message = "The institution service refused this console's credentials"
    return AppError(status, code, message, details)


def create_organization(payload: dict[str, Any]) -> dict[str, Any]:
    return _request("POST", "/organizations", payload)


def list_organizations(
    *,
    q: str | None,
    status: str | None,
    page: int,
    page_size: int,
    sort: str = "created_at",
    order: str = "desc",
    ids: str | None = None,
) -> dict[str, Any]:
    return _request(
        "GET",
        "/organizations",
        q=q,
        status=status,
        page=page,
        page_size=page_size,
        sort=sort,
        order=order,
        ids=ids,
    )


def get_organization(org_id: UUID) -> dict[str, Any]:
    return _request("GET", f"/organizations/{org_id}")


def update_organization(org_id: UUID, payload: dict[str, Any]) -> dict[str, Any]:
    return _request("PATCH", f"/organizations/{org_id}", payload)


def suspend(org_id: UUID) -> dict[str, Any]:
    return _request("POST", f"/organizations/{org_id}/suspend")


def activate(org_id: UUID) -> dict[str, Any]:
    return _request("POST", f"/organizations/{org_id}/activate")


def set_limits(org_id: UUID, max_campuses: int) -> dict[str, Any]:
    return _request("PUT", f"/organizations/{org_id}/limits", {"max_campuses": max_campuses})


def admin_invitation(org_id: UUID, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    return _request("POST", f"/organizations/{org_id}/admin-invitation", payload or {})


def list_invitations() -> dict[str, Any]:
    return _request("GET", "/invitations")


def revoke_admin_invitation(org_id: UUID, user_id: UUID) -> dict[str, Any]:
    return _request(
        "POST", f"/organizations/{org_id}/admin-invitation/revoke", {"user_id": str(user_id)}
    )


def admin_change(org_id: UUID, payload: dict[str, Any]) -> dict[str, Any]:
    return _request("POST", f"/organizations/{org_id}/admin-change", payload)


def put_entitlements(org_id: UUID, snapshot: dict[str, Any]) -> dict[str, Any]:
    """Push the organization's plan snapshot (features, limits, term) to the LMS, which enforces it."""
    return _request("PUT", f"/organizations/{org_id}/entitlements", snapshot)


def get_entitlements(org_id: UUID) -> dict[str, Any]:
    return _request("GET", f"/organizations/{org_id}/entitlements")


def get_usage(org_id: UUID) -> dict[str, Any]:
    return _request("GET", f"/organizations/{org_id}/usage")


def stats() -> dict[str, Any]:
    return _request("GET", "/stats")


def platform_analytics(range_key: str) -> dict[str, Any]:
    return _request("GET", "/analytics", range=range_key)


def organization_analytics(org_id: UUID, range_key: str) -> dict[str, Any]:
    return _request("GET", f"/organizations/{org_id}/analytics", range=range_key)
