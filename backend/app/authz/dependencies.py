"""Route-level authorization declarations.

Every ``/api/v1`` operation must declare exactly one marker dependency:

* ``Depends(public_endpoint)``            - no authentication (health, login, tenant-info...)
* ``Depends(require_authenticated)``      - any authenticated member of the tenant
* ``Depends(require_permission("..."))``  - RBAC gate (scoped permissions additionally
                                            require ``ctx.authz.authorize`` / ``scope_filter``
                                            for resource- and collection-level ABAC)

A test walks the router and fails if any operation lacks a marker (deny by default).
"""

from collections.abc import Awaitable, Callable

from fastapi import Depends

from app.api.deps import get_auth_context
from app.authz.context import AuthContext
from app.authz.permissions import is_known_permission

AUTHZ_MARKER = "__authz_marker__"


def _mark(func: Callable[..., object], marker: str) -> None:
    setattr(func, AUTHZ_MARKER, marker)


def public_endpoint() -> None:
    """Explicitly public route (no auth)."""


_mark(public_endpoint, "public")


async def require_authenticated(ctx: AuthContext = Depends(get_auth_context)) -> AuthContext:
    return ctx


_mark(require_authenticated, "authenticated")


def require_permission(permission: str) -> Callable[..., Awaitable[AuthContext]]:
    if not is_known_permission(permission):
        # Fail at import time: a typo must never silently become "no one" or "everyone".
        raise ValueError(f"Unknown permission key {permission!r}")

    async def dependency(ctx: AuthContext = Depends(get_auth_context)) -> AuthContext:
        await ctx.authz.require(permission)
        return ctx

    _mark(dependency, f"permission:{permission}")
    return dependency
