"""Tenant provisioning helpers used by seed scripts and tests (and, later, the platform console).

They run on a session connected as ``lms_owner``. FORCE RLS still applies to the owner, so
tenant-scoped writes require a tenant-bound session (``bind_tenant``) exactly like the app.

Known limitation (by design, revisited with the platform console): ``users`` is RLS-hidden
from tenants that do not already contain the person, so linking an *existing* person to a
second tenant is a platform-level operation, not something these helpers do.
"""

import uuid
from dataclasses import dataclass

from sqlalchemy import insert, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.authz.permissions import PERMISSIONS
from app.authz.system_roles import CORE_ROLE_KEYS, SYSTEM_ROLE_INDEX
from app.modules.auth.passwords import hash_password
from app.modules.identity.models import (
    Permission,
    Role,
    RolePermission,
    TenantMembership,
    User,
    UserCredential,
    UserRole,
)
from app.modules.institution.service import ensure_institution
from app.modules.tenants.models import Tenant, TenantDomain


async def upsert_permissions(session: AsyncSession) -> int:
    """Idempotently sync the code catalogue into ``permissions`` (global, no tenant needed)."""
    for p in PERMISSIONS:
        stmt = pg_insert(Permission).values(
            id=uuid.uuid4(),
            key=p.key,
            domain=p.domain,
            description=p.description,
            is_scoped=p.scoped,
        )
        await session.execute(
            stmt.on_conflict_do_update(
                index_elements=[Permission.key],
                set_={
                    "domain": stmt.excluded.domain,
                    "description": stmt.excluded.description,
                    "is_scoped": stmt.excluded.is_scoped,
                },
            )
        )
    return len(PERMISSIONS)


async def create_tenant(
    session: AsyncSession,
    *,
    name: str,
    slug: str,
    domain: str | None = None,
    tenant_type: str = "university",
    status: str = "active",
    branding: dict[str, object] | None = None,
) -> uuid.UUID:
    tenant_id = uuid.uuid4()
    await session.execute(
        insert(Tenant).values(
            id=tenant_id,
            name=name,
            slug=slug,
            type=tenant_type,
            status=status,
            branding=branding or {},
        )
    )
    if domain:
        await session.execute(
            insert(TenantDomain).values(
                id=uuid.uuid4(), tenant_id=tenant_id, host=domain.lower(), is_primary=True
            )
        )
    return tenant_id


async def _permission_ids(session: AsyncSession) -> dict[str, uuid.UUID]:
    return {
        key: pid
        for key, pid in (await session.execute(select(Permission.key, Permission.id))).all()
    }


async def ensure_system_role(
    session: AsyncSession,
    tenant_id: uuid.UUID,
    key: str,
    permission_ids: dict[str, uuid.UUID] | None = None,
) -> uuid.UUID:
    """Create (if missing) one system role from its template and make sure it holds every
    permission of the template. Never removes anything. Requires a tenant-bound session."""
    template = SYSTEM_ROLE_INDEX[key]
    permission_ids = permission_ids or await _permission_ids(session)
    role_id = await session.scalar(select(Role.id).where(Role.key == key))
    if role_id is None:
        role_id = uuid.uuid4()
        await session.execute(
            insert(Role).values(
                id=role_id,
                tenant_id=tenant_id,
                key=template.key,
                name=template.name,
                description=template.description,
                is_system=True,
            )
        )
    for permission in template.permissions:
        await session.execute(
            pg_insert(RolePermission)
            .values(tenant_id=tenant_id, role_id=role_id, permission_id=permission_ids[permission])
            .on_conflict_do_nothing()
        )
    return role_id


async def provision_system_roles(
    session: AsyncSession, tenant_id: uuid.UUID, *, all_roles: bool = False
) -> dict[str, uuid.UUID]:
    """Create/refresh the system roles of a tenant. Requires a tenant-bound session.

    A new institution gets only the core technical roles (``CORE_ROLE_KEYS``) and its single
    institution profile row: no institution master data and no other predefined role. Roles that
    already exist (created earlier or on demand) are refreshed so catalogue updates reach them.
    ``all_roles=True`` creates every template (development demo seed and test fixtures only).
    """
    permission_ids = await _permission_ids(session)
    await ensure_institution(session, tenant_id)  # every tenant has exactly one institution
    existing = set(
        (await session.execute(select(Role.key).where(Role.is_system.is_(True)))).scalars()
    )
    wanted = set(SYSTEM_ROLE_INDEX) if all_roles else (set(CORE_ROLE_KEYS) | existing)
    role_ids: dict[str, uuid.UUID] = {}
    for key in SYSTEM_ROLE_INDEX:
        if key in wanted:
            role_ids[key] = await ensure_system_role(session, tenant_id, key, permission_ids)
    return role_ids


@dataclass(frozen=True)
class CreatedMember:
    user_id: uuid.UUID
    membership_id: uuid.UUID


async def create_member(
    session: AsyncSession,
    tenant_id: uuid.UUID,
    *,
    email: str,
    full_name: str,
    password: str,
    role_key: str,
    scope_type: str = "tenant",
    scope_id: uuid.UUID | None = None,
    status: str = "active",
) -> CreatedMember:
    """Create user + credentials + active membership + one scoped role assignment."""
    template = SYSTEM_ROLE_INDEX[role_key]
    if template.assignable_scope == "assigned" and scope_type == "tenant":
        raise ValueError(
            f"Role {role_key!r} must be assigned on specific resources, not tenant-wide"
        )
    role_id = await session.scalar(select(Role.id).where(Role.key == role_key))
    if role_id is None:
        raise LookupError(f"System role {role_key!r} not provisioned for this tenant")

    user_id = uuid.uuid4()
    membership_id = uuid.uuid4()
    # No RETURNING anywhere: a freshly inserted user is not yet visible through RLS
    # (visibility comes from the membership inserted right after).
    await session.execute(
        insert(User).values(id=user_id, email=email.lower(), full_name=full_name, status="active")
    )
    await session.execute(
        insert(UserCredential).values(user_id=user_id, password_hash=await hash_password(password))
    )
    await session.execute(
        insert(TenantMembership).values(
            id=membership_id,
            tenant_id=tenant_id,
            user_id=user_id,
            user_type=template.user_type,
            status=status,
        )
    )
    await session.execute(
        insert(UserRole).values(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            user_id=user_id,
            role_id=role_id,
            scope_type=scope_type,
            scope_id=scope_id,
        )
    )
    return CreatedMember(user_id=user_id, membership_id=membership_id)
