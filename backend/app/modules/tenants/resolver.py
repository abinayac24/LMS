"""Server-side tenant resolution.

The tenant is NEVER taken from a request body or query string. Order:

1. Exact host match in ``tenant_domains`` (custom or primary domains).
2. ``{slug}.{BASE_DOMAIN}`` sub-domain.
3. ``X-Tenant-Slug`` header, only when ``DEV_TENANT_HEADER_ENABLED`` and not production
   (the config validator refuses that combination in production).

The resolved tenant must be ``active``. The JWT ``tid`` claim is compared against it later.
"""

import uuid
from dataclasses import dataclass
from typing import Any

from fastapi import Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.errors import NotFoundError, TenantError
from app.modules.tenants.models import Tenant, TenantDomain


@dataclass(frozen=True)
class TenantInfo:
    id: uuid.UUID
    slug: str
    name: str
    type: str
    status: str
    branding: dict[str, Any]


def _to_info(tenant: Tenant) -> TenantInfo:
    return TenantInfo(
        id=tenant.id,
        slug=tenant.slug,
        name=tenant.name,
        type=tenant.type,
        status=tenant.status,
        branding=dict(tenant.branding or {}),
    )


def request_host(request: Request, settings: Settings) -> str:
    # Only the Host header: the reverse proxy forwards it unchanged. X-Forwarded-Host is never
    # trusted (any client can send it, and uvicorn does not validate it).
    raw = request.headers.get("host", "")
    host = raw.lower()
    if host.startswith("["):  # IPv6 literal, no tenant semantics
        return host
    return host.split(":", 1)[0]


async def resolve_tenant(session: AsyncSession, request: Request, settings: Settings) -> TenantInfo:
    host = request_host(request, settings)

    tenant: Tenant | None = None
    if host:
        tenant = await session.scalar(
            select(Tenant)
            .join(TenantDomain, TenantDomain.tenant_id == Tenant.id)
            .where(TenantDomain.host == host)
        )

    if tenant is None and host.endswith("." + settings.base_domain):
        slug = host[: -(len(settings.base_domain) + 1)]
        if slug and "." not in slug:
            tenant = await session.scalar(select(Tenant).where(Tenant.slug == slug))

    if tenant is None and settings.dev_tenant_header_enabled and not settings.is_production:
        dev_slug = request.headers.get("x-tenant-slug", "").strip().lower()
        if dev_slug:
            tenant = await session.scalar(select(Tenant).where(Tenant.slug == dev_slug))
        elif host in ("localhost", "127.0.0.1"):
            tenant = await session.scalar(select(Tenant).where(Tenant.slug == "demo"))

    if tenant is None:
        raise NotFoundError("Unknown institution", code="TENANT_NOT_FOUND")
    if tenant.status != "active":
        raise TenantError("This institution is not active", code="TENANT_INACTIVE")
    return _to_info(tenant)
