"""Bring every tenant's system roles up to date with the code definitions (idempotent).

    python -m app.scripts.sync_system_roles

Run after deploying a release that adds permissions/roles. Adds missing roles and missing
role-permission links; never removes anything and never touches custom roles.
"""

import asyncio

from sqlalchemy import select

from app.core.config import get_settings
from app.db.tenant_context import bind_tenant
from app.modules.tenants.models import Tenant
from app.modules.tenants.provisioning import provision_system_roles, upsert_permissions
from app.scripts._db import owner_engine, owner_session_factory


async def main() -> None:
    engine = owner_engine(get_settings())
    try:
        async with owner_session_factory(engine)() as session:
            await upsert_permissions(session)
            await session.commit()
            tenant_ids = list((await session.execute(select(Tenant.id))).scalars())
        for tenant_id in tenant_ids:
            async with owner_session_factory(engine)() as session:
                await bind_tenant(session, tenant_id)
                await provision_system_roles(session, tenant_id)
                await session.commit()
        print(f"sync_system_roles: {len(tenant_ids)} tenant(s) synced")
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
