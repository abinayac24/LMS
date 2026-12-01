"""Engine for maintenance scripts: connects as the schema owner (``MIGRATION_DATABASE_URL``).

Never used by the API process. Seeds need it because ``permissions`` / ``tenants`` are
read-only for the runtime role.
"""

from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker, create_async_engine

from app.core.config import Settings


def owner_engine(settings: Settings) -> AsyncEngine:
    if settings.migration_database_url is None:
        raise SystemExit("MIGRATION_DATABASE_URL (role lms_owner) is required for seed scripts.")
    return create_async_engine(settings.migration_database_url.get_secret_value())


def owner_session_factory(engine: AsyncEngine) -> async_sessionmaker:  # type: ignore[type-arg]
    return async_sessionmaker(engine, expire_on_commit=False)
