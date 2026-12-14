"""Throwaway rig only: give the synthetic tenant ONE failed default-dataset import (plus its failed attempt-1 run).

The failure is SEEDED (a worker interruption cannot be reproduced on demand); everything after it is real: the Retry
button, the API, the worker and the importer. SAFETY: refuses any database other than lms_browser. Synthetic data only.
"""
import asyncio
import os
import sys
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

assert make_url(os.environ["MIGRATION_DATABASE_URL"]).database == "lms_browser", "refusing: not the throwaway database"
sys.path.insert(0, "/srv")
from app.db.tenant_context import bind_platform, bind_tenant  # noqa: E402

SLUG = "synthetic-uni"
KEY = os.environ.get("RETRY_KEY", "python-fundamentals")
DIST = Path("/srv/browser-datasets") / KEY / "dist"


async def main() -> None:
    sha = next(DIST.glob("*.sha256")).read_text().split()[0]
    S = async_sessionmaker(create_async_engine(os.environ["MIGRATION_DATABASE_URL"]), expire_on_commit=False)
    async with S() as s:
        await bind_platform(s)
        tid = (await s.execute(text("SELECT id FROM tenants WHERE slug=:s"), {"s": SLUG})).scalar_one()
        await bind_tenant(s, tid)
        uid = (await s.execute(text("SELECT id FROM users WHERE email=:e"), {"e": f"admin@{SLUG}.test"})).scalar_one()
        await s.execute(text("INSERT INTO dataset_setups (tenant_id, courses_mode, coding_mode, created_by, updated_by) VALUES (:t,'default','default',:u,:u)"), {"t": tid, "u": uid})
        item = (await s.execute(text(
            "INSERT INTO dataset_setup_items (tenant_id, domain, dataset_key, package_sha256, status, attempts, error_code, error_message, requested_by) "
            "VALUES (:t,'courses',:k,:h,'failed',1,'WORKER_INTERRUPTED','The import worker stopped before finishing (seeded for the retry test).',:u) RETURNING id"),
            {"t": tid, "k": KEY, "h": sha, "u": uid})).scalar_one()
        await s.execute(text(
            "INSERT INTO dataset_setup_runs (tenant_id, item_id, domain, dataset_key, attempt, run_kind, package_sha256, status, error_code, error_message, requested_by, started_at, finished_at) "
            "VALUES (:t,:i,'courses',:k,1,'import',:h,'failed','WORKER_INTERRUPTED','The import worker stopped before finishing (seeded for the retry test).',:u, now() - interval '2 minutes', now() - interval '1 minute')"),
            {"t": tid, "i": item, "k": KEY, "h": sha, "u": uid})
        await s.commit()
    print("failed item seeded:", KEY)


asyncio.run(main())
