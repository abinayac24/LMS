"""Alembic environment: async, runs as the schema-owner role (``MIGRATION_DATABASE_URL``)."""

import asyncio

from alembic import context
from app.core.config import get_settings
from app.db import registry  # noqa: F401  (imports every model so metadata is complete)
from app.db.base import Base
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import create_async_engine

target_metadata = Base.metadata


def _migration_url() -> str:
    settings = get_settings()
    if settings.migration_database_url is None:
        raise RuntimeError(
            "MIGRATION_DATABASE_URL (role lms_owner) is required to run migrations; "
            "the runtime DATABASE_URL (lms_app) must never be used for DDL."
        )
    return settings.migration_database_url.get_secret_value()


def _run(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
        transaction_per_migration=True,
    )
    with context.begin_transaction():
        context.run_migrations()


async def _run_async() -> None:
    engine = create_async_engine(_migration_url())
    async with engine.connect() as connection:
        await connection.run_sync(_run)
    await engine.dispose()


if context.is_offline_mode():
    raise RuntimeError("Offline migrations are not supported (RLS/DDL needs a live owner role).")

asyncio.run(_run_async())
