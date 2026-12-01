"""Dashboard aggregate metrics and service health checks.

Runs under the platform database role (ADR-0018) and require_platform_permission('dashboard.view').
No tenant data, names, hosts, versions or error stacks are ever returned.
"""

from datetime import UTC, datetime
from typing import Any, Literal

from sqlalchemy import text

from app.core.redis_client import check_redis, get_redis
from app.database.platform import platform_session
from app.database.session import check_database

HealthStatus = Literal["ok", "degraded", "down"]

# Written by the worker loop (workers/runner.py::HEARTBEAT_KEY); a test pins that they agree. It is
# repeated here, not imported, so the API never imports the worker's job modules.
HEARTBEAT_KEY = "worker:heartbeat"

_COUNTS_SQL = text(
    """
    SELECT
        (SELECT count(*) FROM organizations WHERE deleted_at IS NULL) AS org_total,
        (SELECT count(*) FROM organizations
         WHERE deleted_at IS NULL AND status = 'ACTIVE') AS org_active,
        (SELECT count(*) FROM organizations
         WHERE deleted_at IS NULL AND status = 'SUSPENDED') AS org_suspended,
        (SELECT count(*) FROM workspaces WHERE deleted_at IS NULL) AS ws_total,
        (SELECT count(*) FROM workspaces
         WHERE deleted_at IS NULL AND status = 'ACTIVE') AS ws_active,
        (SELECT count(*) FROM users
         WHERE deleted_at IS NULL AND account_type = 'PLATFORM') AS pu_total,
        (SELECT count(*) FROM users
         WHERE deleted_at IS NULL AND account_type = 'PLATFORM' AND status = 'ACTIVE')
         AS pu_active,
        (SELECT count(*) FROM users
         WHERE deleted_at IS NULL AND account_type = 'PLATFORM' AND status = 'SUSPENDED')
         AS pu_suspended,
        (SELECT count(*) FROM auth_sessions
         WHERE audience = 'platform' AND revoked_at IS NULL AND expires_at > now())
         AS active_sessions,
        (SELECT count(*) FROM invitations
         WHERE status = 'PENDING' AND expires_at > now() AND scope = 'platform')
         AS inv_platform,
        (SELECT count(*) FROM invitations
         WHERE status = 'PENDING' AND expires_at > now() AND scope <> 'platform')
         AS inv_tenant
    """
)


def get_dashboard_summary() -> dict[str, Any]:
    with platform_session() as session:
        row = session.execute(_COUNTS_SQL).one()._mapping

    return {
        "organizations": {
            "total": int(row["org_total"]),
            "active": int(row["org_active"]),
            "suspended": int(row["org_suspended"]),
        },
        "workspaces": {
            "total": int(row["ws_total"]),
            "active": int(row["ws_active"]),
        },
        "platform_users": {
            "total": int(row["pu_total"]),
            "active": int(row["pu_active"]),
            "suspended": int(row["pu_suspended"]),
        },
        "active_platform_sessions": int(row["active_sessions"]),
        "pending_invitations": {
            "platform": int(row["inv_platform"]),
            "tenant": int(row["inv_tenant"]),
        },
    }


def get_worker_status() -> HealthStatus:
    """`ok` while the worker keeps rewriting its heartbeat key (it expires 30 s after it stops)."""
    try:
        client = get_redis()
        try:
            return "ok" if client.exists(HEARTBEAT_KEY) else "down"
        finally:
            client.close()
    except Exception:
        return "down"


def get_dashboard_health() -> dict[str, Any]:
    api_status: HealthStatus = "ok"
    db_status: HealthStatus = "ok" if check_database() else "down"
    redis_status: HealthStatus = "ok" if check_redis() else "down"
    worker_status: HealthStatus = get_worker_status()

    return {
        "api": api_status,
        "database": db_status,
        "redis": redis_status,
        "worker": worker_status,
        "checked_at": datetime.now(UTC).isoformat(),
    }
