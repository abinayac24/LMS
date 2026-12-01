"""Registries that domain modules use to plug into the authorization engine.

Scope resolver
    ``async (session, resource_id) -> dict[scope_type, uuid] | None``
    Returns the resource's ancestry, e.g. for a course:
    ``{"course": course_id, "department": dept_id, "campus": campus_id}``.
    ``None`` means "does not exist (in this tenant)". The session is tenant-bound, so RLS
    already hides other tenants' rows.

Resource policy
    ``async (actor, resource, action) -> bool``
    Extra rules beyond RBAC/scope (ownership, lifecycle state, read-only roles).
    ALL registered policies for a type must pass.

Unregistered resource types are denied for scoped permissions (deny by default).
"""

import uuid
from collections.abc import Awaitable, Callable
from typing import TYPE_CHECKING

from sqlalchemy.ext.asyncio import AsyncSession

from app.authz.types import ResourceRef

if TYPE_CHECKING:
    from app.authz.engine import Authorizer

ScopeResolver = Callable[[AsyncSession, uuid.UUID], Awaitable[dict[str, uuid.UUID] | None]]
ResourcePolicy = Callable[["Authorizer", ResourceRef, str | None], Awaitable[bool]]


class AuthzRegistry:
    def __init__(self) -> None:
        self._resolvers: dict[str, ScopeResolver] = {}
        self._policies: dict[str, list[ResourcePolicy]] = {}

    def register_scope_resolver(self, resource_type: str, resolver: ScopeResolver) -> None:
        if resource_type in self._resolvers:
            raise ValueError(f"scope resolver already registered for {resource_type!r}")
        self._resolvers[resource_type] = resolver

    def register_resource_policy(self, resource_type: str, policy: ResourcePolicy) -> None:
        self._policies.setdefault(resource_type, []).append(policy)

    def resolver_for(self, resource_type: str) -> ScopeResolver | None:
        return self._resolvers.get(resource_type)

    def policies_for(self, resource_type: str) -> list[ResourcePolicy]:
        return self._policies.get(resource_type, [])

    def clear(self) -> None:
        """Test helper."""
        self._resolvers.clear()
        self._policies.clear()


registry = AuthzRegistry()


async def _owner_only(actor: "Authorizer", resource: ResourceRef, _action: str | None) -> bool:
    return resource.owner_user_id is not None and resource.owner_user_id == actor.user_id


def register_builtin_policies(target: AuthzRegistry | None = None) -> None:
    """``self``: a record owned by the caller (own profile, own submissions...)."""
    (target or registry).register_resource_policy("self", _owner_only)


register_builtin_policies()
