"""Record a platform decision (revoked / approved) for a package of the THROWAWAY rig (lms_browser only).
Usage: python decide_browser.py <dataset-key> revoked|approved
Used by the browser acceptance to simulate a licence withdrawn after a job was queued, and its re-approval."""
import asyncio
import json
import os
import sys
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

assert make_url(os.environ["MIGRATION_DATABASE_URL"]).database == "lms_browser", "refusing: not the throwaway database"
sys.path.insert(0, "/srv")
from app.db.tenant_context import bind_platform
from app.modules.lms.services import dataset_governance as gov
from tests.integration.governance_helpers import decide

ROOT = Path("/srv/browser-datasets")


async def main(key: str, decision: str) -> None:
    assert decision in ("revoked", "approved")
    engine = create_async_engine(os.environ["MIGRATION_DATABASE_URL"])
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    record = json.loads((ROOT / key / "review.json").read_text(encoding="utf-8"))
    sha = next((ROOT / key / "dist").glob("*.sha256")).read_text(encoding="ascii").split()[0]
    async with sessions() as s:
        await bind_platform(s)
        admin = (await s.execute(text("SELECT id FROM platform_admins LIMIT 1"))).scalar_one()
        scan = (await s.execute(
            text("SELECT id FROM dataset_scan_records WHERE dataset_key=:k AND package_sha256=:s AND status='clean' "
                 "ORDER BY seq DESC LIMIT 1"), {"k": key, "s": sha})).scalar_one()
    await decide(sessions, key, sha, admin, decision, review_sha=gov.seal_digest(record),
                 scan_id=scan if decision == "approved" else None)
    print(f"{decision} recorded for {key}")
    await engine.dispose()


asyncio.run(main(sys.argv[1], sys.argv[2]))
