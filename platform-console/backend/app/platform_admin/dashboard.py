"""Dashboard aggregate metrics and service health checks.

Runs under the platform database role (ADR-0018) and require_platform_permission('dashboard.view').
No tenant data, names, hosts, versions or error stacks are ever returned.
"""

import logging
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from typing import Any, Literal
from uuid import UUID

from sqlalchemy import text

from app.core.redis_client import check_redis, get_redis
from app.database.platform import platform_session
from app.database.session import check_database
from app.platform_admin import entitlements, lifecycle, lms_client

logger = logging.getLogger("app.platform_admin.dashboard")

HealthStatus = Literal["ok", "degraded", "down"]

# Written by the worker loop (workers/runner.py::HEARTBEAT_KEY); a test pins that they agree. It is
# repeated here, not imported, so the API never imports the worker's job modules.
HEARTBEAT_KEY = "worker:heartbeat"

_COUNTS_SQL = text(
    """
    SELECT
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
        (SELECT count(*) FROM licenses WHERE status = 'active') AS lic_active,
        (SELECT count(*) FROM licenses l
         JOIN subscriptions s ON s.organization_id = l.organization_id
         WHERE l.status = 'active' AND s.term_end IS NOT NULL
           AND s.term_end <= now()
           AND s.term_end + make_interval(secs => COALESCE(s.grace_seconds, 0)) > now())
         AS lic_in_grace,
        (SELECT count(*) FROM licenses l
         JOIN subscriptions s ON s.organization_id = l.organization_id
         WHERE l.status = 'active' AND s.term_end IS NOT NULL
           AND s.term_end > now()
           AND s.term_end <= now() + interval '7 days')
         AS lic_expiring_soon,
        (SELECT COALESCE(sum(p.amount_minor), 0) FROM payments p
         WHERE p.recorded_at >= date_trunc('month', now()))
         AS rev_month_minor,
        (SELECT count(*) FROM invoices
         WHERE status = 'issued' AND due_at IS NOT NULL AND due_at < now())
         AS inv_overdue,
        (SELECT count(*) FROM plan_requests
         WHERE status IN ('pending', 'awaiting_payment'))
         AS req_pending
    """
)

DASHBOARD_ORG_LIMIT = 50
_USAGE_WORKERS = 8

_PROFILES_SQL = text(
    "SELECT organization_id, primary_contact_name, primary_contact_email"
    " FROM organization_profiles WHERE organization_id = ANY(:ids)"
)
_LICENSES_SQL = text(
    "SELECT organization_id, status FROM licenses WHERE organization_id = ANY(:ids)"
)
_PLAN_LIMITS_SQL = text(
    "SELECT plan_id, limit_key, value FROM plan_limits"
    " WHERE plan_id = ANY(:plans) AND value IS NOT NULL"
)


def get_dashboard_summary() -> dict[str, Any]:
    """Platform staff, sessions and invitations come from the `platform` schema; the organizations
    (LMS tenants), their campuses and their pending administrator invitations come from the LMS
    through the internal link."""
    with platform_session() as session:
        row = session.execute(_COUNTS_SQL).one()._mapping
    lms = lms_client.stats()
    return {
        "organizations": {
            "total": int(lms["organizations_total"]),
            "active": int(lms["organizations_active"]),
            "suspended": int(lms["organizations_suspended"]),
        },
        "campuses": {
            "total": int(lms["campuses_total"]),
            "active": int(lms["campuses_active"]),
        },
        "platform_users": {
            "total": int(row["pu_total"]),
            "active": int(row["pu_active"]),
            "suspended": int(row["pu_suspended"]),
        },
        "active_platform_sessions": int(row["active_sessions"]),
        "pending_invitations": {
            "platform": int(row["inv_platform"]),
            "tenant": int(lms["admin_invitations_pending"]),
        },
        "licenses": {
            "active": int(row["lic_active"]),
            "in_grace": int(row["lic_in_grace"]),
            "expiring_soon": int(row["lic_expiring_soon"]),
        },
        "revenue": {
            "month_minor": int(row["rev_month_minor"]),
            "currency": "INR",
            "overdue_invoices": int(row["inv_overdue"]),
        },
        "plan_requests": {
            "pending": int(row["req_pending"]),
        },
    }


def overall_usage_percent(used: dict[str, float], limits: dict[str, int]) -> float | None:
    """The busiest limit decides: the highest used/limit ratio, in percent. Pure.
    None when the plan has no finite limit to measure against."""
    ratios = [
        used.get(key, 0.0) / value * 100 for key, value in limits.items() if value and value > 0
    ]
    return round(max(ratios), 1) if ratios else None


def dashboard_status(*, org_status: str, license_status: str | None, state: str | None) -> str:
    """One badge per organization: suspended > restricted > in_grace > active. Pure."""
    if org_status in ("suspended", "archived") or license_status == "suspended":
        return "suspended"
    if state == "restricted":
        return "restricted"
    if state == "grace":
        return "in_grace"
    return "active"


def _read_usage(org_id: str) -> dict[str, float] | None:
    try:
        live = lms_client.get_usage(UUID(org_id))
    except Exception:  # the LMS being slow or down must not break the dashboard
        logger.warning("dashboard: usage unavailable for one organization", exc_info=True)
        return None
    return {k: float(v) for k, v in (live.get("usage") or {}).items()}


def get_dashboard_organizations() -> list[dict[str, Any]]:
    """Organizations overview rows. The organizations (LMS tenants) come from the LMS through the
    internal link; plan, license, contact and expiry come from the console's own tables. Usage is
    the busiest plan limit, read live from the LMS (None = unavailable or nothing to measure)."""
    result = lms_client.list_organizations(
        q=None,
        status=None,
        page=1,
        page_size=DASHBOARD_ORG_LIMIT,
        sort="created_at",
        order="desc",
    )
    items: list[dict[str, Any]] = result.get("items") or []
    if not items:
        return []
    ids = [UUID(i["id"]) for i in items]
    with platform_session() as session:
        profiles = {str(r.organization_id): r for r in session.execute(_PROFILES_SQL, {"ids": ids})}
        licenses = {
            str(r.organization_id): r.status for r in session.execute(_LICENSES_SQL, {"ids": ids})
        }
        subs = entitlements.subscription_summaries(session, ids)
        states = lifecycle.states_for(session, ids)
        plan_ids = list({UUID(s["plan_id"]) for s in subs.values()})
        limits_by_plan: dict[str, dict[str, int]] = {}
        if plan_ids:
            for r in session.execute(_PLAN_LIMITS_SQL, {"plans": plan_ids}):
                limits_by_plan.setdefault(str(r.plan_id), {})[r.limit_key] = int(r.value)
    with ThreadPoolExecutor(max_workers=_USAGE_WORKERS) as pool:
        usages = list(pool.map(_read_usage, [i["id"] for i in items]))
    rows: list[dict[str, Any]] = []
    for item, used in zip(items, usages, strict=True):
        org_id = item["id"]
        sub = subs.get(org_id)
        profile = profiles.get(org_id)
        percent = None
        if sub is not None and used is not None:
            percent = overall_usage_percent(used, limits_by_plan.get(sub["plan_id"], {}))
        rows.append(
            {
                "id": org_id,
                "name": item["name"],
                "code": item.get("code") or str(item.get("slug", "")).upper(),
                "plan_name": sub["plan_name"] if sub else "No plan",
                "status": dashboard_status(
                    org_status=str(item.get("status", "active")),
                    license_status=licenses.get(org_id),
                    state=states.get(org_id),
                ),
                "usage_percent": percent,
                "primary_contact_name": profile.primary_contact_name if profile else None,
                "primary_contact_email": profile.primary_contact_email if profile else None,
                "expires_at": sub["term_end"] if sub else None,
            }
        )
    return rows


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
