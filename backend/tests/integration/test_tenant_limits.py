"""tenant_limits (migration 0023): the per-organization limits the 5172 console sets.

A tenant session can read its own limit and nobody else's; only a platform session can write it.
"""

from collections.abc import Callable
from typing import Any

import pytest
from app.db.tenant_context import bind_platform, bind_tenant
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.integration.conftest import TenantData


async def _set_limit(
    sessions: async_sessionmaker[AsyncSession], tenant_id: Any, value: int
) -> None:
    async with sessions() as session:
        await bind_platform(session)
        await session.execute(
            text("INSERT INTO tenant_limits (tenant_id, max_campuses) VALUES (:t, :v)"),
            {"t": tenant_id, "v": value},
        )
        await session.commit()


async def test_tenant_reads_only_its_own_limit(
    make_tenant: Callable[..., Any], app_sessions: async_sessionmaker[AsyncSession]
) -> None:
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    await _set_limit(app_sessions, a.id, 2)
    await _set_limit(app_sessions, b.id, 7)
    async with app_sessions() as session:
        await bind_tenant(session, a.id)
        rows = (
            await session.execute(text("SELECT tenant_id, max_campuses FROM tenant_limits"))
        ).all()
        assert [(r[0], r[1]) for r in rows] == [(a.id, 2)]


async def test_tenant_cannot_write_its_limit(
    make_tenant: Callable[..., Any], app_sessions: async_sessionmaker[AsyncSession]
) -> None:
    t: TenantData = await make_tenant()
    await _set_limit(app_sessions, t.id, 1)
    async with app_sessions() as session:
        await bind_tenant(session, t.id)
        # the UPDATE is filtered out by RLS: zero rows, the value is unchanged
        result = await session.execute(text("UPDATE tenant_limits SET max_campuses = 999"))
        assert result.rowcount == 0
        await session.rollback()
        await bind_tenant(session, t.id)
        with pytest.raises(Exception, match="row-level security"):
            await session.execute(
                text("INSERT INTO tenant_limits (tenant_id, max_campuses) VALUES (:t, 5)"),
                {"t": t.id},
            )
        await session.rollback()
    async with app_sessions() as session:
        await bind_tenant(session, t.id)
        assert (
            await session.execute(text("SELECT max_campuses FROM tenant_limits"))
        ).scalar_one() == 1


async def test_limit_range_is_checked_by_the_database(
    make_tenant: Callable[..., Any], app_sessions: async_sessionmaker[AsyncSession]
) -> None:
    t: TenantData = await make_tenant()
    for bad in (-1, 1001):
        with pytest.raises(Exception, match="ck_tenant_limits_max_campuses"):
            await _set_limit(app_sessions, t.id, bad)
