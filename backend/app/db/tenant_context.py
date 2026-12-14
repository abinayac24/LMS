"""Tenant-bound database sessions.

Every transaction of a bound session starts with transaction-local
``app.tenant_id`` / ``app.user_id`` settings (``set_config(..., true)``), which the RLS
policies read through ``app_tenant_id()``. Binding is re-applied by an ``after_begin``
hook, so a session that commits and keeps working is *still* tenant-bound; an unbound
session sees nothing (policies compare against NULL) - i.e. isolation fails closed.

Unit-of-work rule: services call ``await session.commit()`` explicitly as their last
step. FastAPI runs dependency teardown after the response is sent, so teardown only
rolls back anything left uncommitted.
"""

import uuid

from sqlalchemy import event, text
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session as SyncSession

_TENANT_KEY = "rls_tenant_id"
_USER_KEY = "rls_user_id"
_PLATFORM_KEY = "rls_platform"

_SET_CONFIG_SQL = (
    "SELECT set_config('app.tenant_id', $1, true), set_config('app.user_id', $2, true)"
)


@event.listens_for(SyncSession, "after_begin")
def _apply_rls_context(session: SyncSession, _transaction: object, connection: Connection) -> None:
    if session.info.get(_PLATFORM_KEY):
        # Platform administration context (see bind_platform): only the platform API sets it.
        connection.exec_driver_sql("SELECT set_config('app.platform', 'on', true)")
    tenant_id = session.info.get(_TENANT_KEY)
    if tenant_id is None:
        return
    user_id = session.info.get(_USER_KEY)
    connection.exec_driver_sql(_SET_CONFIG_SQL, (str(tenant_id), str(user_id) if user_id else ""))


async def bind_tenant(
    session: AsyncSession, tenant_id: uuid.UUID, user_id: uuid.UUID | None = None
) -> None:
    """Bind ``session`` to a tenant (and optionally a user) and start its transaction."""
    session.sync_session.info[_TENANT_KEY] = tenant_id
    session.sync_session.info[_USER_KEY] = user_id
    if session.in_transaction():
        await session.rollback()
    await session.connection()  # begins the transaction -> after_begin applies the GUCs


async def bind_user(session: AsyncSession, user_id: uuid.UUID) -> None:
    """Attach the authenticated user to an already tenant-bound session."""
    session.sync_session.info[_USER_KEY] = user_id
    await session.execute(text("SELECT set_config('app.user_id', :u, true)"), {"u": str(user_id)})


async def bind_platform(session: AsyncSession) -> None:
    """Mark ``session`` as running in the platform-administration context.

    Sets the transaction-local ``app.platform`` flag that the platform tables' RLS policies and the
    tenant-provisioning functions require. It does NOT select a tenant: tenant tables stay
    invisible until ``switch_tenant`` / ``bind_tenant`` names one explicitly. Only call this after
    authenticating the Super Admin console's service call (``modules/console/deps.py``) or from the bootstrap
    script.
    """
    session.sync_session.info[_PLATFORM_KEY] = True
    if session.in_transaction():
        await session.rollback()
    await session.connection()


async def switch_tenant(session: AsyncSession, tenant_id: uuid.UUID) -> None:
    """Point a platform session at ONE tenant, inside the CURRENT transaction (no rollback).

    Used by provisioning, which must create a tenant and its first records atomically. Later
    transactions of the session stay bound too (``after_begin``). Platform code names the tenant
    explicitly each time; nothing is inferred.
    """
    session.sync_session.info[_TENANT_KEY] = tenant_id
    await session.execute(
        text("SELECT set_config('app.tenant_id', :t, true)"), {"t": str(tenant_id)}
    )


async def clear_tenant(session: AsyncSession) -> None:
    """Drop the tenant context of a platform session (back to 'no tenant data visible')."""
    session.sync_session.info.pop(_TENANT_KEY, None)
    await session.execute(text("SELECT set_config('app.tenant_id', '', true)"))
