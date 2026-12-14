"""Alembic environment. RLS policies are versioned as SQL inside migrations (ADR-0004)."""

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.core.config import get_settings
from app.database.base import Base

config = context.config
_migration_url = get_settings().migration_database_url
if not _migration_url:
    raise RuntimeError(
        "AGNOHIRE_MIGRATION_DATABASE_URL is required: migrations must run as the migrator role "
        "(never the app role, never a superuser). See docs/RUNNING.md."
    )
# Escape % so ConfigParser interpolation does not mangle URL-encoded passwords.
config.set_main_option("sqlalchemy.url", _migration_url.replace("%", "%%"))
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
