"""The auth database path: login, refresh and invitation acceptance (ADR-0023).

These requests arrive before any tenant context exists, so they use the dedicated `agnohire_auth`
role. Its policies are each bound to ONE transaction-local key; this module sets those keys the
same way tenant_session sets the tenant context: with set_config(..., is_local => true), on the
connection and transaction the caller then uses, writing every key every time (None becomes an
empty string) so nothing from earlier work can remain. With no key set the role sees nothing.

The keys are set only AFTER the service has parsed the credential or token it was handed, never
from raw request fields. `bind_auth_user` lets one transaction learn a user id from a row the
database itself returned (for example the owner of a presented refresh token) and then act as
that user for the rest of the transaction.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from functools import lru_cache
from uuid import UUID

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database import pool


@lru_cache
def get_auth_engine() -> Engine:
    settings = get_settings()
    if not settings.auth_database_url:
        raise RuntimeError("AGNOHIRE_AUTH_DATABASE_URL is not configured")
    engine = create_engine(
        settings.auth_database_url,
        connect_args=pool.connect_args(settings.database_connect_timeout_seconds),
        **pool.POOL_OPTIONS,
    )
    pool.ping_when_idle(engine)
    return engine


@dataclass(frozen=True)
class AuthContext:
    """The keys an auth transaction starts with. Every field is optional; none means 'no key'."""

    email: str | None = None
    user_id: UUID | None = None
    invitation_id: UUID | None = None
    invitation_token_hash: str | None = None
    refresh_hash: str | None = None


_APPLY_KEYS = text(
    "SELECT set_config('app.auth_email', :email, true),"
    " set_config('app.auth_user_id', :user_id, true),"
    " set_config('app.auth_invitation_id', :invitation_id, true),"
    " set_config('app.auth_invitation_token_hash', :invitation_token_hash, true),"
    " set_config('app.auth_refresh_hash', :refresh_hash, true)"
)
_BIND_USER = text("SELECT set_config('app.auth_user_id', :user_id, true)")


@contextmanager
def auth_session(context: AuthContext, engine: Engine | None = None) -> Iterator[Session]:
    """Open a transaction on the auth role with `context` applied; commit on success."""
    bound_engine = engine if engine is not None else get_auth_engine()
    with Session(bound_engine, expire_on_commit=False) as session, session.begin():
        session.execute(
            _APPLY_KEYS,
            {
                "email": context.email or "",
                "user_id": str(context.user_id or ""),
                "invitation_id": str(context.invitation_id or ""),
                "invitation_token_hash": context.invitation_token_hash or "",
                "refresh_hash": context.refresh_hash or "",
            },
        )
        yield session


def bind_auth_user(session: Session, user_id: UUID) -> None:
    """Act as `user_id` for the rest of this transaction (id must come from the database)."""
    session.execute(_BIND_USER, {"user_id": str(user_id)})
