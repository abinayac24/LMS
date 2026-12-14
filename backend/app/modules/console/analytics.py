"""Usage and analytics for the console (read only, counts only: no names, no e-mail addresses).

Every tenant-owned row is read with an explicit ``switch_tenant`` and the context is cleared after.
Growth lines are the number of CURRENTLY ACTIVE members created up to the end of each bucket: a
member who has since left is not counted back in time (deactivations are not recorded).
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any, NamedTuple

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import NotFoundError
from app.db.tenant_context import clear_tenant, switch_tenant
from app.entitlements.limits import GIB
from app.modules.tenants.models import Tenant

RANGES = ("all", "7d", "30d", "90d", "1y")
_DAYS = {"7d": 7, "30d": 30, "90d": 90, "1y": 365}
_EPOCH = datetime(1970, 1, 1, tzinfo=UTC)
MAX_ALL_BUCKETS = 36


@dataclass(frozen=True)
class Window:
    key: str
    bucket: str  # day | week | month
    since: datetime  # precise start of the period (epoch for "all")
    prev_since: datetime  # start of the period before it (epoch for "all")
    starts: list[datetime]  # naive UTC start of every chart bucket

    @property
    def is_all(self) -> bool:
        return self.key == "all"

    @property
    def chart_from(self) -> datetime:
        return self.starts[0].replace(tzinfo=UTC)


def _floor(value: datetime, bucket: str) -> datetime:
    day = datetime(value.year, value.month, value.day)
    if bucket == "day":
        return day
    if bucket == "week":
        return day - timedelta(days=day.weekday())
    return datetime(value.year, value.month, 1)


def _step(value: datetime, bucket: str) -> datetime:
    if bucket == "day":
        return value + timedelta(days=1)
    if bucket == "week":
        return value + timedelta(days=7)
    return datetime(value.year + (value.month // 12), value.month % 12 + 1, 1)


def _back(value: datetime, bucket: str, n: int) -> datetime:
    for _ in range(n):
        if bucket == "month":
            value = datetime(value.year - (1 if value.month == 1 else 0), value.month - 1 or 12, 1)
        else:
            value -= timedelta(days=1 if bucket == "day" else 7)
    return value


def make_window(key: str, now: datetime, earliest: datetime | None = None) -> Window:
    """The chart buckets and the period boundaries for one of the five ranges."""
    if key not in RANGES:
        raise ValueError(key)
    now = now.astimezone(UTC)
    naive_now = now.replace(tzinfo=None)
    if key == "all":
        first = _floor((earliest or now).astimezone(UTC).replace(tzinfo=None), "month")
        last = _floor(naive_now, "month")
        starts = [first]
        while starts[-1] < last:
            starts.append(_step(starts[-1], "month"))
        if len(starts) < 2:
            starts.insert(0, _back(starts[0], "month", 1))
        return Window("all", "month", _EPOCH, _EPOCH, starts[-MAX_ALL_BUCKETS:])
    days = _DAYS[key]
    bucket = {"7d": "day", "30d": "day", "90d": "week", "1y": "month"}[key]
    last = _floor(naive_now, bucket)
    count = {"7d": 7, "30d": 30, "90d": 13, "1y": 12}[key]
    starts = [_back(last, bucket, count - 1 - i) for i in range(count)]
    since = now - timedelta(days=days)
    return Window(key, bucket, since, since - timedelta(days=days), starts)


def cumulative(base: int, per_bucket: dict[datetime, int], starts: list[datetime]) -> list[int]:
    """Running total at the end of each bucket, starting from `base` (what existed before)."""
    out: list[int] = []
    total = base
    for start in starts:
        total += per_bucket.get(start, 0)
        out.append(total)
    return out


def per_bucket(rows: dict[datetime, int], starts: list[datetime]) -> list[int]:
    return [rows.get(start, 0) for start in starts]


def change_percent(current: float, previous: float) -> float | None:
    """Growth against the previous period; None when there is nothing to compare with."""
    if previous <= 0:
        return None
    return round((current - previous) / previous * 100, 1)


# ONE statement per organization for every count (the database is remote, so each round trip is
# slow). Same meaning as `entitlements.limits._COUNTS`: active campuses, active student / staff
# memberships, non-archived courses, non-deleted file bytes.
_SUMMARY = text(
    """
    SELECT
      m.students, m.staff, m.students_new, m.staff_new, m.students_prev, m.staff_prev,
      m.base_students, m.base_staff,
      ca.total AS campuses, ca.new AS campuses_new, ca.prev AS campuses_prev,
      co.total AS courses, co.new AS courses_new, co.prev AS courses_prev,
      st.total AS bytes, st.new AS bytes_new, st.prev AS bytes_prev,
      (SELECT count(*) FROM faculty_profiles WHERE status = 'active') AS faculty,
      (SELECT count(*) FROM trainer_profiles WHERE status = 'active') AS trainers
    FROM
      (SELECT
         count(*) FILTER (WHERE status = 'active' AND user_type = 'student') AS students,
         count(*) FILTER (WHERE status = 'active' AND user_type <> 'student') AS staff,
         count(*) FILTER (WHERE status = 'active' AND user_type = 'student'
                          AND created_at >= :s) AS students_new,
         count(*) FILTER (WHERE status = 'active' AND user_type <> 'student'
                          AND created_at >= :s) AS staff_new,
         count(*) FILTER (WHERE status = 'active' AND user_type = 'student'
                          AND created_at >= :p AND created_at < :s) AS students_prev,
         count(*) FILTER (WHERE status = 'active' AND user_type <> 'student'
                          AND created_at >= :p AND created_at < :s) AS staff_prev,
         count(*) FILTER (WHERE status = 'active' AND user_type = 'student'
                          AND created_at < :cf) AS base_students,
         count(*) FILTER (WHERE status = 'active' AND user_type <> 'student'
                          AND created_at < :cf) AS base_staff
       FROM tenant_memberships) m,
      (SELECT count(*) AS total,
              count(*) FILTER (WHERE created_at >= :s) AS new,
              count(*) FILTER (WHERE created_at >= :p AND created_at < :s) AS prev
       FROM campuses WHERE status = 'active') ca,
      (SELECT count(*) AS total,
              count(*) FILTER (WHERE created_at >= :s) AS new,
              count(*) FILTER (WHERE created_at >= :p AND created_at < :s) AS prev
       FROM courses WHERE status <> 'archived') co,
      (SELECT COALESCE(sum(COALESCE(size_bytes, declared_size_bytes)), 0) AS total,
              COALESCE(sum(COALESCE(size_bytes, declared_size_bytes))
                       FILTER (WHERE created_at >= :s), 0) AS new,
              COALESCE(sum(COALESCE(size_bytes, declared_size_bytes))
                       FILTER (WHERE created_at >= :p AND created_at < :s), 0) AS prev
       FROM content_files WHERE deleted_at IS NULL) st
    """
)
_SERIES = text(
    """
    SELECT date_trunc(:b, created_at AT TIME ZONE 'UTC') AS d,
           count(*) FILTER (WHERE user_type = 'student') AS students,
           count(*) FILTER (WHERE user_type <> 'student') AS staff
    FROM tenant_memberships WHERE status = 'active' AND created_at >= :cf GROUP BY 1
    """
)
_LOGINS = text(
    """
    SELECT date_trunc(:b, created_at AT TIME ZONE 'UTC') AS d, count(DISTINCT user_id) AS n
    FROM sessions WHERE created_at >= :cf GROUP BY 1
    """
)


async def tenant_metrics(
    db: AsyncSession, tenant_id: uuid.UUID, w: Window, *, logins: bool
) -> dict[str, Any]:
    """Everything the analytics screens need for ONE organization (3-4 round trips)."""
    p = {"s": w.since, "p": w.prev_since, "cf": w.chart_from}
    await switch_tenant(db, tenant_id)
    try:
        r = (await db.execute(_SUMMARY, p)).one()._mapping
        cf = {"cf": w.chart_from, "b": w.bucket}
        rows = (await db.execute(_SERIES, cf)).all()
        login_rows = (await db.execute(_LOGINS, cf)).all() if logins else []
    finally:
        await clear_tenant(db)
    await db.rollback()
    students_by = {x.d: int(x.students) for x in rows}
    staff_by = {x.d: int(x.staff) for x in rows}
    faculty, trainers = int(r["faculty"]), int(r["trainers"])
    staff = int(r["staff"])

    def gib(value: Any) -> float:
        return round(float(value) / GIB, 3)

    return {
        "campuses": int(r["campuses"]),
        "students": int(r["students"]),
        "staff": staff,
        "faculty": faculty,
        "trainers": trainers,
        "other_staff": max(staff - faculty - trainers, 0),
        "courses": int(r["courses"]),
        "storage_gb": gib(r["bytes"]),
        "new": {
            "campuses": int(r["campuses_new"]),
            "students": int(r["students_new"]),
            "staff": int(r["staff_new"]),
            "courses": int(r["courses_new"]),
            "storage_gb": gib(r["bytes_new"]),
        },
        "prev": {
            "campuses": int(r["campuses_prev"]),
            "students": int(r["students_prev"]),
            "staff": int(r["staff_prev"]),
            "courses": int(r["courses_prev"]),
            "storage_gb": gib(r["bytes_prev"]),
        },
        "series": {
            "students": cumulative(int(r["base_students"]), students_by, w.starts),
            "staff": cumulative(int(r["base_staff"]), staff_by, w.starts),
            "logins": per_bucket({x.d: int(x.n) for x in login_rows}, w.starts),
        },
    }


def _empty_series(w: Window) -> dict[str, list[int]]:
    return {"students": [0] * len(w.starts), "staff": [0] * len(w.starts)}


async def _window(db: AsyncSession, key: str) -> Window:
    earliest = (
        await db.execute(select(Tenant.created_at).order_by(Tenant.created_at).limit(1))
    ).scalar()
    return make_window(key, datetime.now(UTC), earliest)


def _iso(starts: list[datetime]) -> list[str]:
    return [s.date().isoformat() for s in starts]


class _T(NamedTuple):
    id: uuid.UUID
    name: str
    slug: str
    status: str
    created_at: datetime


async def platform_analytics(db: AsyncSession, key: str) -> dict[str, Any]:
    """Every organization's counts plus the platform-wide totals and growth series."""
    w = await _window(db, key)
    # Plain values, read once: `tenant_metrics` rolls the session back after each organization, which
    # expires ORM objects (a later attribute read would need a lazy load, impossible in async).
    tenants = [
        _T(t.id, t.name, t.slug, t.status, t.created_at)
        for t in (await db.execute(select(Tenant).order_by(Tenant.created_at))).scalars()
    ]
    rows: list[dict[str, Any]] = []
    totals = {k: 0 for k in ("campuses", "students", "staff", "courses")}
    storage = 0.0
    new = {k: 0.0 for k in ("campuses", "students", "staff", "courses", "storage_gb")}
    prev = dict(new)
    series = _empty_series(w)
    for t in tenants:
        m = await tenant_metrics(db, t.id, w, logins=False)
        rows.append(
            {
                "id": str(t.id),
                "name": t.name,
                "code": t.slug,
                "status": t.status,
                "created_at": t.created_at.isoformat(),
                **{
                    k: m[k]
                    for k in ("campuses", "students", "staff", "faculty", "courses", "storage_gb")
                },
            }
        )
        for k in totals:
            totals[k] += m[k]
        storage += m["storage_gb"]
        for k in new:
            new[k] += m["new"][k]
            prev[k] += m["prev"][k]
        for k in ("students", "staff"):
            series[k] = [a + b for a, b in zip(series[k], m["series"][k], strict=True)]
    created = [t.created_at.astimezone(UTC).replace(tzinfo=None) for t in tenants]
    before = sum(1 for c in created if c < w.starts[0])
    by_bucket: dict[datetime, int] = {}
    for c in created:
        if c >= w.starts[0]:
            f = _floor(c, w.bucket)
            by_bucket[f] = by_bucket.get(f, 0) + 1
    since = w.since.replace(tzinfo=None)
    prev_since = w.prev_since.replace(tzinfo=None)
    return {
        "range": w.key,
        "bucket": w.bucket,
        "buckets": _iso(w.starts),
        "organizations": rows,
        "totals": {
            "organizations": len(tenants),
            "organizations_active": sum(1 for t in tenants if t.status == "active"),
            **totals,
            "storage_gb": round(storage, 3),
        },
        "new": {
            "organizations": sum(1 for c in created if c >= since),
            **new,
        },
        "prev": {
            "organizations": sum(1 for c in created if prev_since <= c < since),
            **prev,
        },
        "series": {
            **series,
            "new_organizations": per_bucket(by_bucket, w.starts),
            "organizations": cumulative(before, by_bucket, w.starts),
        },
    }


async def organization_analytics(
    db: AsyncSession, tenant_id: uuid.UUID, key: str
) -> dict[str, Any]:
    row = await db.get(Tenant, tenant_id)
    if row is None:
        raise NotFoundError("Organization not found")
    tenant = _T(
        row.id, row.name, row.slug, row.status, row.created_at
    )  # plain: see platform_analytics
    w = make_window(key, datetime.now(UTC), tenant.created_at)
    m = await tenant_metrics(db, tenant_id, w, logins=True)
    last = None
    await switch_tenant(db, tenant_id)
    try:
        last = (
            await db.execute(
                text(
                    "SELECT max(u.last_login_at) FROM users u JOIN tenant_memberships m"
                    " ON m.user_id = u.id WHERE m.status = 'active' AND m.user_type <> 'student'"
                )
            )
        ).scalar_one()
    finally:
        await clear_tenant(db)
    await db.rollback()
    return {
        "range": w.key,
        "bucket": w.bucket,
        "buckets": _iso(w.starts),
        "organization": {"id": str(tenant.id), "name": tenant.name, "code": tenant.slug},
        "current": {k: m[k] for k in ("campuses", "students", "staff", "courses", "storage_gb")},
        "breakdown": {
            "students": m["students"],
            "faculty": m["faculty"],
            "trainers": m["trainers"],
            "other_staff": m["other_staff"],
        },
        "new": m["new"],
        "prev": m["prev"],
        "series": m["series"],
        "last_staff_login_at": last.isoformat() if last is not None else None,
    }
