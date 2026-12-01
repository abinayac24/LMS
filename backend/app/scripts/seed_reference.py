"""Sync the permission catalogue into the database (idempotent, safe in every environment).

python -m app.scripts.seed_reference
"""

import asyncio

from app.core.config import get_settings
from app.modules.tenants.provisioning import upsert_permissions
from app.scripts._db import owner_engine, owner_session_factory


async def main() -> None:
    engine = owner_engine(get_settings())
    try:
        async with owner_session_factory(engine)() as session:
            count = await upsert_permissions(session)
            await session.commit()
        print(f"seed_reference: {count} permissions synced")
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
