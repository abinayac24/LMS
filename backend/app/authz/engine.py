"""Centralized, deny-by-default authorization engine.

Three layers, evaluated in order:

1. **RBAC**  - the actor must hold the permission through a currently valid role assignment.
2. **ABAC**  - for *scoped* permissions the assignment's scope (tenant-wide, or a campus /
               department / program / batch / section / course / ... id) must cover the
               resource's ancestry, supplied by a registered scope resolver. Collection
               endpoints use ``scope_filter`` to push the same rule into SQL.
3. **Resource-level** - registered resource policies (ownership, lifecycle, read-only...).

Failure semantics: a missing permission is ``403``; a resource that is out of scope, fails a
policy, or cannot be resolved is ``404`` so existence is never disclosed.
"""

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.authz.cache import PermissionCache
from app.authz.permissions import LEGACY_IMPLIES, is_known_permission, is_scoped_permission
from app.authz.registry import AuthzRegistry, registry
from app.authz.types import Grant, ResourceRef, ScopeFilter
from app.core.errors import ForbiddenError, NotFoundError
from app.core.logging import get_logger
from app.modules.audit.service import RequestMeta, record_audit
from app.modules.identity.repository import load_grants

logger = get_logger(__name__)


def expand_legacy(grants: list[Grant]) -> list[Grant]:
    """Add the granular grants implied by coarse keys (same scope). Idempotent."""
    out = set(grants)
    for grant in grants:
        for implied in LEGACY_IMPLIES.get(grant.permission, ()):
            out.add(Grant(implied, grant.scope_type, grant.scope_id))
    return sorted(out, key=lambda g: (g.permission, g.scope_type, str(g.scope_id)))


class Authorizer:
    def __init__(
        self,
        session: AsyncSession,
        cache: PermissionCache | None,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        authz_registry: AuthzRegistry | None = None,
    ) -> None:
        self.session = session
        self.cache = cache
        self.tenant_id = tenant_id
        self.user_id = user_id
        self.registry = authz_registry or registry
        self._grants: list[Grant] | None = None
        # Set by the request pipeline (api/deps.py); used only to enrich denial audit rows.
        self.meta: RequestMeta = RequestMeta()
        self.request_path: str | None = None

    # ----------------------------------------------------------------- loading
    async def grants(self) -> list[Grant]:
        if self._grants is not None:
            return self._grants
        if self.cache is not None:
            cached = await self.cache.get(self.tenant_id, self.user_id)
            if cached is not None:
                self._grants = expand_legacy(cached)
                return self._grants
        grants, next_expiry = await load_grants(self.session, self.user_id)
        if self.cache is not None:
            max_ttl: int | None = None
            if next_expiry is not None:
                max_ttl = int((next_expiry - datetime.now(UTC)).total_seconds())
            await self.cache.set(self.tenant_id, self.user_id, grants, max_ttl)
        self._grants = expand_legacy(grants)
        return self._grants

    async def permissions(self) -> set[str]:
        return {g.permission for g in await self.grants()}

    # -------------------------------------------------------------------- RBAC
    async def has_permission(self, permission: str) -> bool:
        if not is_known_permission(permission):
            logger.error("authz_unknown_permission", permission=permission)
            return False
        return permission in await self.permissions()

    async def require(self, permission: str) -> None:
        if not await self.has_permission(permission):
            logger.warning("authz_denied", permission=permission, reason="rbac")
            await self._audit_denial(permission)
            raise ForbiddenError()

    async def _audit_denial(self, permission: str) -> None:
        """Record the refusal as an audit row (``auth.permission_denied``).

        The request is failing with 403 anyway, so any pending work is rolled back first (the
        same rule ``impact.deny`` follows) and the audit row is committed on its own. A failure
        here is logged and never replaces the 403.
        """
        try:
            await self.session.rollback()
            await record_audit(
                self.session,
                tenant_id=self.tenant_id,
                action="auth.permission_denied",
                meta=self.meta,
                actor_user_id=self.user_id,
                metadata={"permission": permission, "request": self.request_path},
                reason="The account does not hold this permission",
                outcome="denied",
            )
            await self.session.commit()
        except Exception as exc:  # noqa: BLE001 - never mask the 403
            logger.warning("authz_denial_audit_failed", error_type=type(exc).__name__)

    # -------------------------------------------------------- ABAC (collections)
    async def scope_filter(self, permission: str) -> ScopeFilter:
        """Scopes under which the caller holds ``permission`` (use to filter list queries)."""
        flt = ScopeFilter()
        for grant in await self.grants():
            if grant.permission != permission:
                continue
            if grant.scope_type == "tenant":
                flt.unrestricted = True
            elif grant.scope_id is not None:
                flt.ids_by_type.setdefault(grant.scope_type, set()).add(grant.scope_id)
        return flt

    # ----------------------------------------------------- ABAC + resource level
    async def authorize(
        self, permission: str, resource: ResourceRef, action: str | None = None
    ) -> None:
        await self.require(permission)

        for policy in self.registry.policies_for(resource.type):
            if not await policy(self, resource, action):
                logger.warning(
                    "authz_denied",
                    permission=permission,
                    resource_type=resource.type,
                    reason="policy",
                )
                raise NotFoundError()

        if not is_scoped_permission(permission):
            return

        held = [g for g in await self.grants() if g.permission == permission]
        if any(g.scope_type == "tenant" for g in held):
            return

        resolver = self.registry.resolver_for(resource.type)
        if resolver is None:
            # Deny by default: a scoped permission on a type nobody can resolve.
            logger.error("authz_no_resolver", resource_type=resource.type)
            raise NotFoundError()
        ancestry = await resolver(self.session, resource.id)
        if ancestry is None or not any(
            ancestry.get(g.scope_type) == g.scope_id for g in held if g.scope_id is not None
        ):
            logger.warning(
                "authz_denied",
                permission=permission,
                resource_type=resource.type,
                reason="scope",
            )
            raise NotFoundError()


def build_authorizer(
    session: AsyncSession, redis: Any, ttl_seconds: int, tenant_id: uuid.UUID, user_id: uuid.UUID
) -> Authorizer:
    cache = PermissionCache(redis, ttl_seconds) if redis is not None else None
    return Authorizer(session, cache, tenant_id, user_id)
