"""The privileged platform path (ADR-0018).

Used only by platform services (provisioning, Super Admin metadata views, user creation). It is a
separate LOGIN role with explicit RLS policies on metadata tables; it is NOT a bypass of RLS and
it has no grants on tenant-data tables. Callers must authorize the actor first. In particular,
organization-admin workspace creation runs on this role, so application code MUST verify that the
caller administers the target organization before opening a platform session.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

from app.core.config import get_settings


@lru_cache
def get_platform_engine() -> Engine:
    settings = get_settings()
    if not settings.platform_database_url:
        raise RuntimeError("AGNOHIRE_PLATFORM_DATABASE_URL is not configured")
    return create_engine(
        settings.platform_database_url,
        pool_pre_ping=True,
        connect_args={"connect_timeout": max(1, int(settings.health_check_timeout_seconds))},
    )


@contextmanager
def platform_session(engine: Engine | None = None) -> Iterator[Session]:
    """One transaction on the platform role; commit on success, roll back on any exception."""
    bound_engine = engine if engine is not None else get_platform_engine()
    with Session(bound_engine, expire_on_commit=False) as session, session.begin():
        yield session
