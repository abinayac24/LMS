"""Alembic environment for the `platform` schema inside the LMS database.

The reference app's own chain (app/database/migrations) builds 19 tables in `public` and stays
untouched for the standalone stack. This chain builds only the 12 tables the five built modules use,
in the `platform` schema, and keeps its version table there too, so it can never collide with the
LMS chain (`public.alembic_version`).
"""

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.core.config import get_settings

config = context.config
_url = get_settings().migration_database_url
if not _url:
    raise RuntimeError("AGNOHIRE_MIGRATION_DATABASE_URL is required (migrator role).")
config.set_main_option("sqlalchemy.url", _url.replace("%", "%%"))

VERSION_SCHEMA = "platform"


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=None,
            version_table="alembic_version",
            version_table_schema=VERSION_SCHEMA,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    raise RuntimeError("offline mode is not supported for the platform schema")
run_migrations_online()
