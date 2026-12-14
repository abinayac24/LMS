"""Database engine access (single place for DB connectivity)."""

import logging
from functools import lru_cache

from sqlalchemy import Engine, create_engine, text

from app.core.config import get_settings

logger = logging.getLogger("app.database")


@lru_cache
def get_engine() -> Engine:
    settings = get_settings()
    return create_engine(
        settings.database_url,
        pool_pre_ping=True,
        connect_args={"connect_timeout": max(1, int(settings.health_check_timeout_seconds))},
    )


def check_database() -> bool:
    try:
        with get_engine().connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except Exception:
        logger.warning("database health check failed", exc_info=True)
        return False
