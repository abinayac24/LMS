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

from app.core import steptimer
from app.core.config import get_settings
from app.database import pool


@lru_cache
def get_platform_engine() -> Engine:
    settings = get_settings()
    if not settings.platform_database_url:
        raise RuntimeError("AGNOHIRE_PLATFORM_DATABASE_URL is not configured")
    engine = create_engine(
        settings.platform_database_url,
        connect_args=pool.connect_args(settings.database_connect_timeout_seconds),
        **pool.POOL_OPTIONS,
    )
    pool.ping_when_idle(engine)
    steptimer.instrument(engine)  # counts round trips inside a payment trace; no effect elsewhere
    return engine


@contextmanager
def platform_session(engine: Engine | None = None) -> Iterator[Session]:
    """One transaction on the platform role; commit on success, roll back on any exception."""
    bound_engine = engine if engine is not None else get_platform_engine()
    session = Session(bound_engine, expire_on_commit=False)
    try:
        transaction = session.begin()
        try:
            yield session
        except BaseException:
            transaction.rollback()
            raise
        with steptimer.accumulate("db commit"):
            transaction.commit()
    finally:
        with steptimer.accumulate("db close"):
            session.close()
