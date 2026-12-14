# ruff: noqa: E501
"""Usage & Analytics: platform-wide adoption, capacity and revenue, and one organization's deep dive.

Counts come from the LMS (signed internal link, counts only); plan, license, contact and revenue come
from the console's own tables. Read only. Revenue is kept PER CURRENCY (never a mixed total).

Window rule: "all" shows cumulative totals. 7d / 30d / 90d / 1y show what is NEW in that period with
the % change against the previous period of the same length. Active Licenses is always the current
count.
"""

import csv
import io
import threading
import time
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import text

from app.audit.writer import AuditEvent, write_audit_event
from app.core.exceptions import AppError
from app.database.platform import platform_session
from app.platform_admin import entitlements, licenses, lifecycle, lms_client, overview
from app.platform_admin.audit_log import _safe_cell
from app.platform_admin.dashboard import dashboard_status

RANGES = ("all", "7d", "30d", "90d", "1y")
_DAYS = {"7d": 7, "30d": 30, "90d": 90, "1y": 365}
_EPOCH = datetime(1970, 1, 1, tzinfo=UTC)

# limit key (console) -> usage field (LMS analytics rows)
LIMIT_FIELDS = {
    "max_campuses": "campuses",
    "max_students": "students",
    "max_staff": "staff",
    "max_courses": "courses",
    "storage_gb": "storage_gb",
}
# The LMS walks every organization to answer, so its answers are kept briefly (per process). A page
# that only changes the range or reloads does not repeat the walk; data is at most this old.
CACHE_SECONDS = 45.0
_cache: dict[tuple[str, ...], tuple[float, dict[str, Any]]] = {}
_cache_lock = threading.Lock()


def _cached(key: tuple[str, ...], load: Callable[[], dict[str, Any]]) -> dict[str, Any]:
    now = time.monotonic()
    with _cache_lock:
        hit = _cache.get(key)
        if hit is not None and now - hit[0] < CACHE_SECONDS:
            return hit[1]
    value = load()
    with _cache_lock:
        if len(_cache) > 64:
            _cache.clear()
        _cache[key] = (time.monotonic(), value)
    return value


NEAR_PERCENT = 80.0
TOP_COUNT = 5


# --------------------------------------------------------------------------- pure helpers
def check_range(key: str) -> str:
    if key not in RANGES:
        raise AppError(422, "INVALID_RANGE", "Range must be one of all, 7d, 30d, 90d, 1y")
    return key


def window_bounds(key: str, now: datetime) -> tuple[datetime, datetime]:
    """(since, prev_since). Both are the epoch for "all"."""
    check_range(key)
    if key == "all":
        return _EPOCH, _EPOCH
    days = _DAYS[key]
    return now - timedelta(days=days), now - timedelta(days=2 * days)


def change_pct(current: float, previous: float) -> float | None:
    """% change against the previous period. None when there is nothing to compare with."""
    if previous <= 0:
        return None
    return round((current - previous) / previous * 100, 1)


def limit_rows(limits: list[dict[str, Any]], used: dict[str, float]) -> list[dict[str, Any]]:
    """One row per limit: used, limit (None = unlimited), percent and the ok/near/at_limit/over status."""
    rows: list[dict[str, Any]] = []
    for item in limits:
        key = item["key"]
        if key not in LIMIT_FIELDS:
            continue  # e.g. the per-file upload size: it has no "used" count to show
        amount = float(used.get(LIMIT_FIELDS[key], 0))
        status, percent = overview.limit_status(amount, item["value"])
        rows.append(
            {
                "key": key,
                "name": item["name"],
                "unit": item.get("unit"),
                "used": amount,
                "limit": item["value"],
                "percent": percent,
                "status": status,
            }
        )
    return rows


def busiest(rows: list[dict[str, Any]]) -> dict[str, Any] | None:
    """The limit with the highest percent (None when nothing is finite)."""
    finite = [r for r in rows if r["percent"] is not None]
    return max(finite, key=lambda r: r["percent"]) if finite else None


def capacity_lists(orgs: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """Top consumers and the organizations at 80% or more (near) or over their busiest limit."""
    ranked = [o for o in orgs if o.get("usage_percent") is not None]
    ranked.sort(key=lambda o: o["usage_percent"], reverse=True)

    def item(o: dict[str, Any]) -> dict[str, Any]:
        return {
            "id": o["id"],
            "name": o["name"],
            "percent": o["usage_percent"],
            "limit_key": o.get("usage_limit_key"),
            "limit_name": o.get("usage_limit_name"),
            "status": o["usage_status"],
        }

    return {
        "top": [item(o) for o in ranked[:TOP_COUNT]],
        "near": [item(o) for o in ranked if o["usage_percent"] >= NEAR_PERCENT],
    }


def revenue_block(
    totals: list[dict[str, Any]],
    by_bucket: dict[tuple[str, str], int],
    buckets: list[str],
    *,
    windowed: bool,
) -> dict[str, Any]:
    """Per-currency revenue: the KPI (total, or the window with its % change) and the growth series."""
    currencies = sorted({t["currency"] for t in totals} | {c for c, _ in by_bucket})
    kpi = []
    for cur in currencies:
        row = next((t for t in totals if t["currency"] == cur), None)
        total = int(row["total"]) if row else 0
        current = int(row["cur"]) if row else 0
        previous = int(row["prv"]) if row else 0
        kpi.append(
            {
                "currency": cur,
                "value_minor": current if windowed else total,
                "change": change_pct(current, previous) if windowed else None,
            }
        )
    series = {cur: [by_bucket.get((cur, b), 0) for b in buckets] for cur in currencies}
    return {"currencies": currencies, "kpi": kpi, "series": series}


def kpi(data: dict[str, Any], key: str, *, windowed: bool) -> dict[str, Any]:
    if not windowed:
        return {"value": data["totals"][key], "change": None}
    new, prev = data["new"][key], data["prev"][key]
    return {"value": new, "change": change_pct(new, prev)}


# --------------------------------------------------------------------------- SQL
_REVENUE_TOTALS = text(
    """
    SELECT i.currency,
           COALESCE(sum(p.amount_minor), 0) AS total,
           COALESCE(sum(p.amount_minor) FILTER (WHERE p.recorded_at >= :since), 0) AS cur,
           COALESCE(sum(p.amount_minor) FILTER (
               WHERE p.recorded_at >= :prev AND p.recorded_at < :since), 0) AS prv
    FROM payments p JOIN invoices i ON i.id = p.invoice_id
    WHERE (CAST(:org AS uuid) IS NULL OR i.organization_id = :org)
    GROUP BY i.currency
    """
)
_REVENUE_SERIES = text(
    """
    SELECT i.currency, date_trunc(:b, p.recorded_at AT TIME ZONE 'UTC') AS d,
           sum(p.amount_minor) AS amt
    FROM payments p JOIN invoices i ON i.id = p.invoice_id
    WHERE p.recorded_at >= :cf AND (CAST(:org AS uuid) IS NULL OR i.organization_id = :org)
    GROUP BY 1, 2
    """
)
_PROFILES = text(
    "SELECT organization_id, primary_contact_name, primary_contact_email, primary_contact_phone"
    " FROM organization_profiles WHERE organization_id = ANY(:ids)"
)
_LICENSES = text(
    "SELECT organization_id, license_key, status FROM licenses WHERE organization_id = ANY(:ids)"
)


def _revenue(
    session: Any, data: dict[str, Any], now: datetime, org_id: UUID | None
) -> dict[str, Any]:
    since, prev = window_bounds(data["range"], now)
    totals = [
        dict(r._mapping)
        for r in session.execute(_REVENUE_TOTALS, {"since": since, "prev": prev, "org": org_id})
    ]
    buckets: list[str] = data["buckets"]
    first = datetime.fromisoformat(buckets[0]).replace(tzinfo=UTC)
    by_bucket: dict[tuple[str, str], int] = {}
    for r in session.execute(_REVENUE_SERIES, {"b": data["bucket"], "cf": first, "org": org_id}):
        by_bucket[(r.currency, r.d.date().isoformat())] = int(r.amt)
    return revenue_block(totals, by_bucket, buckets, windowed=data["range"] != "all")


# --------------------------------------------------------------------------- platform page
def platform_overview(range_key: str, *, now: datetime | None = None) -> dict[str, Any]:
    check_range(range_key)
    now = now or datetime.now(UTC)
    data = _cached(("platform", range_key), lambda: lms_client.platform_analytics(range_key))
    windowed = data["range"] != "all"
    orgs: list[dict[str, Any]] = data["organizations"]
    ids = [UUID(o["id"]) for o in orgs]
    with platform_session() as session:
        subs = entitlements.subscription_summaries(session, ids) if ids else {}
        states = lifecycle.states_for(session, ids) if ids else {}
        lic = (
            {str(r.organization_id): r.status for r in session.execute(_LICENSES, {"ids": ids})}
            if ids
            else {}
        )
        limits = {str(i): licenses.effective_limits(session, i) for i in ids}
        revenue = _revenue(session, data, now, None)
        active_licenses = int(
            session.execute(
                text("SELECT count(*) FROM licenses WHERE status = 'active'")
            ).scalar_one()
        )
    rows: list[dict[str, Any]] = []
    for o in orgs:
        sub = subs.get(o["id"])
        top = busiest(limit_rows(limits.get(o["id"], []), o)) if sub else None
        rows.append(
            {
                "id": o["id"],
                "name": o["name"],
                "code": o["code"],
                "plan_name": sub["plan_name"] if sub else "No plan",
                "plan_status": dashboard_status(
                    org_status=str(o.get("status", "active")),
                    license_status=lic.get(o["id"]),
                    state=states.get(o["id"]),
                ),
                "usage_percent": top["percent"] if top else None,
                "usage_status": top["status"] if top else "unlimited",
                "usage_limit_key": top["key"] if top else None,
                "usage_limit_name": top["name"] if top else None,
                "campuses": o["campuses"],
                "students": o["students"],
                "staff": o["staff"],
                "courses": o["courses"],
                "storage_gb": o["storage_gb"],
            }
        )
    return {
        "range": data["range"],
        "bucket": data["bucket"],
        "buckets": data["buckets"],
        "windowed": windowed,
        "kpis": {
            "organizations": kpi(data, "organizations", windowed=windowed),
            "campuses": kpi(data, "campuses", windowed=windowed),
            # Active licenses is always the current count (a window does not apply).
            "active_licenses": {"value": active_licenses, "change": None},
            "students": kpi(data, "students", windowed=windowed),
            "courses": kpi(data, "courses", windowed=windowed),
            "staff": kpi(data, "staff", windowed=windowed),
            "storage_gb": kpi(data, "storage_gb", windowed=windowed),
            "revenue": revenue["kpi"],
        },
        "charts": {
            "revenue": {"currencies": revenue["currencies"], "series": revenue["series"]},
            "new_organizations": data["series"]["new_organizations"],
            "students": data["series"]["students"],
            "staff": data["series"]["staff"],
        },
        "capacity": capacity_lists(rows),
        "organizations": rows,
    }


# --------------------------------------------------------------------------- organization deep dive
def organization_detail(
    org_id: UUID, range_key: str, *, include_key: bool, now: datetime | None = None
) -> dict[str, Any]:
    check_range(range_key)
    now = now or datetime.now(UTC)
    data = _cached(
        ("org", str(org_id), range_key),
        lambda: lms_client.organization_analytics(org_id, range_key),
    )
    with platform_session() as session:
        sub = lifecycle.get_subscription(org_id)
        profile = session.execute(_PROFILES, {"ids": [org_id]}).first()
        lic = session.execute(
            text("SELECT license_key, status FROM licenses WHERE organization_id = :o"),
            {"o": org_id},
        ).first()
        limits = licenses.effective_limits(session, org_id)
        modules = licenses.effective_modules(session, org_id)
        revenue = _revenue(session, data, now, org_id)
    usage_rows = limit_rows(limits, data["current"])
    enabled = [m for m in modules if m["included"] and not m["coming_soon"]]
    locked = [m for m in modules if not m["included"] and not m["coming_soon"]]
    return {
        "range": data["range"],
        "bucket": data["bucket"],
        "buckets": data["buckets"],
        "organization": data["organization"],
        "plan": {
            "plan_name": sub["plan_name"] if sub else None,
            "plan_code": sub["plan_code"] if sub else None,
            "state": sub["state"] if sub else None,
            "plan_start": sub["term_start"] if sub else None,
            "plan_end": sub["term_end"] if sub else None,
            # Grace runs from the plan end to the end of the grace window.
            "grace_start": sub["term_end"] if sub else None,
            "grace_end": sub["grace_ends_at"] if sub else None,
        },
        "license": {
            "status": licenses.license_status(
                license_status=lic.status, lifecycle_state=sub["state"] if sub else None
            )
            if lic
            else None,
            "key_masked": licenses.mask_key(lic.license_key) if lic else None,
            "key": lic.license_key if (lic and include_key) else None,
        },
        "admin_contact": {
            "name": profile.primary_contact_name if profile else None,
            "email": profile.primary_contact_email if profile else None,
            "phone": profile.primary_contact_phone if profile else None,
        },
        "modules": {
            "enabled": [{"key": m["key"], "name": m["name"]} for m in enabled],
            "locked": [{"key": m["key"], "name": m["name"]} for m in locked],
            "enabled_count": len(enabled),
            "total_count": len(enabled) + len(locked),
        },
        "usage": usage_rows,
        "breakdown": data["breakdown"],
        "total_active_users": sum(data["breakdown"].values()),
        "last_staff_login_at": data.get("last_staff_login_at"),
        "charts": {
            "students": data["series"]["students"],
            "staff": data["series"]["staff"],
            "logins": data["series"]["logins"],
            "revenue": {"currencies": revenue["currencies"], "series": revenue["series"]},
        },
        "kpis": {
            k: {"value": data["new"][k], "change": change_pct(data["new"][k], data["prev"][k])}
            for k in ("campuses", "students", "staff", "courses", "storage_gb")
        },
        "revenue": revenue["kpi"],
    }


# --------------------------------------------------------------------------- CSV (formula-safe)
def _csv(header: list[str], rows: list[list[Any]]) -> str:
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(header)
    for r in rows:
        writer.writerow(_safe_cell(v) for v in r)
    return out.getvalue()


def platform_csv(data: dict[str, Any]) -> str:
    header = [
        "Range", "Organization", "Code", "Plan", "Plan status", "Limit usage %",
        "Campuses", "Students", "Staff", "Courses", "Storage GB",
    ]  # fmt: skip
    rows = [
        [
            data["range"], o["name"], o["code"], o["plan_name"], o["plan_status"],
            "" if o["usage_percent"] is None else o["usage_percent"],
            o["campuses"], o["students"], o["staff"], o["courses"], o["storage_gb"],
        ]
        for o in data["organizations"]
    ]  # fmt: skip
    return _csv(header, rows)


def organization_csv(data: dict[str, Any]) -> str:
    header = ["Range", "Organization", "Resource", "Used", "Limit", "Percent", "Status"]
    name = data["organization"]["name"]
    rows = [
        [
            data["range"], name, r["name"], r["used"],
            "Unlimited" if r["limit"] is None else r["limit"],
            "" if r["percent"] is None else r["percent"], r["status"],
        ]
        for r in data["usage"]
    ]  # fmt: skip
    return _csv(header, rows)


def record_export(
    actor_user_id: UUID,
    scope: str,
    range_key: str,
    count: int,
    *,
    org_id: UUID | None = None,
    request_id: str | None = None,
    ip: str | None = None,
) -> None:
    """The export is itself audited: who, which scope and range, how many rows (never the data)."""
    with platform_session() as session:
        write_audit_event(
            session,
            AuditEvent(
                action="analytics.exported",
                resource_type="analytics",
                resource_id=org_id,
                organization_id=org_id,
                actor_user_id=actor_user_id,
                request_id=request_id,
                ip_address=ip,
                after_values={"scope": scope, "range": range_key, "count": count},
            ),
        )
