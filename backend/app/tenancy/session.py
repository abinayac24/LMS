"""The only supported way to get a tenant-scoped database session.

The context is applied with set_config(..., is_local => true) (the function form of SET LOCAL) on
the SAME connection and transaction that the caller then uses, so it can never leak to another
request through connection pooling. A transaction that never set a context sees no rows, because
RLS policies compare against NULL (fail closed). Route code does not call this with a context of
its own making: `app/tenancy/dependencies.py` proves membership and hands routes a verified
`WorkspaceAccess` whose `session()` wraps this function.
"""

from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import Engine, text
from sqlalchemy.orm import Session

from app.database.session import get_engine
from app.tenancy.context import TenantContext

_APPLY_CONTEXT = text(
    "SELECT set_config('app.organization_id', :organization_id, true),"
    " set_config('app.workspace_id', :workspace_id, true),"
    " set_config('app.user_id', :user_id, true)"
)


@contextmanager
def tenant_session(context: TenantContext, engine: Engine | None = None) -> Iterator[Session]:
    """Open a transaction on the app role with `context` applied; commit on success.

    Any exception rolls the transaction back. All three settings are written every time
    (None becomes an empty string) so nothing from earlier work on the connection can remain.
    """
    bound_engine = engine if engine is not None else get_engine()
    with Session(bound_engine, expire_on_commit=False) as session, session.begin():
        session.execute(
            _APPLY_CONTEXT,
            {
                "organization_id": str(context.organization_id or ""),
                "workspace_id": str(context.workspace_id or ""),
                "user_id": str(context.user_id or ""),
            },
        )
        yield session
