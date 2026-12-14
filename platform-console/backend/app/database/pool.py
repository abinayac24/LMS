"""Connection settings shared by the console's database engines.

The database is a remote server: a new connection costs 0.2 to 1.4 s and every round trip about
30 ms. Two things keep a request from paying that over and over:

* Connections are kept open and warm (a bigger pool, TCP keep-alive so a firewall does not silently
  drop an idle one, and a recycle age).
* A connection is tested with `SELECT 1` only when it has been idle for a while, instead of on every
  checkout (`pool_pre_ping` did that: one extra round trip for each of the 14 to 24 checkouts a
  payment request makes). A connection that fails the test is replaced before it is handed out.
"""

import time
from typing import Any

from sqlalchemy import Engine, event, exc

IDLE_PING_SECONDS = 20.0

POOL_OPTIONS: dict[str, Any] = {
    "pool_size": 10,
    "max_overflow": 10,
    "pool_recycle": 1800,
    "pool_timeout": 30,
}


def connect_args(timeout_seconds: float) -> dict[str, Any]:
    return {
        "connect_timeout": max(1, int(timeout_seconds)),
        "keepalives": 1,
        "keepalives_idle": 30,
        "keepalives_interval": 10,
        "keepalives_count": 3,
    }


def ping_when_idle(engine: Engine, idle_seconds: float = IDLE_PING_SECONDS) -> None:
    """Replace `pool_pre_ping`: test a pooled connection only after `idle_seconds` unused."""

    @event.listens_for(engine, "checkin")
    def _stamp(dbapi_connection: Any, connection_record: Any) -> None:
        connection_record.info["last_used"] = time.monotonic()

    @event.listens_for(engine, "checkout")
    def _test(dbapi_connection: Any, connection_record: Any, connection_proxy: Any) -> None:
        last = connection_record.info.get("last_used")
        if last is None or time.monotonic() - last < idle_seconds:
            return  # brand new, or used a moment ago: trust it
        cursor = dbapi_connection.cursor()
        try:
            cursor.execute("SELECT 1")
        except Exception as error:
            raise exc.DisconnectionError() from error  # the pool drops it and opens a fresh one
        finally:
            cursor.close()
        # a failed test must not leave the connection inside an open transaction
        dbapi_connection.rollback()
