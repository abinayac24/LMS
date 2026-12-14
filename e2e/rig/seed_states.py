"""Add three more SYNTHETIC governance states to the THROWAWAY database lms_browser (run after seed_browser.py):

* moodle-synthetic-revoked   approved, then the approval REVOKED by a platform reviewer
* moodle-synthetic-infected  registered, but the server scan recorded INFECTED (never approvable)
* moodle-synthetic-tampered  registered with a clean scan, but review.json was edited after it was sealed (invalid)

SAFETY: refuses to run against any database other than lms_browser. Invented reviewer, invented rights holder, the
converter's own test fixture; no real Moodle backup is involved. Never reuse against a real database.
"""
import asyncio
import json
import os
import sys
from pathlib import Path

from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

owner_url = os.environ["MIGRATION_DATABASE_URL"]
assert make_url(owner_url).database == "lms_browser", "refusing: not the throwaway database"
sys.path.insert(0, "/srv")
sys.path.insert(0, "/srv/datasets_tools")

from app.modules.lms.services import dataset_governance as gov
from tests.integration.governance_helpers import decide, grant, platform_admin_id, record_scan, register
from tests.integration.test_moodle_converter_e2e import _converter, build_governed_package

ROOT = Path("/srv/browser-datasets")


def variant(title: str, code: str) -> dict[str, bytes]:
    _, fx, _ = _converter()
    return {
        name: data.replace(b"Synthetic Systems 101", title.encode()).replace(b"SYN 101", code.replace("-", " ").encode())
        for name, data in fx.synthetic_course().items()
    }


def source_of(key: str) -> tuple[str, str]:
    src = json.loads((ROOT / key / "review.json").read_text(encoding="utf-8"))["source"]
    return src["type"], src["reference"]


async def main() -> None:
    engine = create_async_engine(owner_url)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    admin = await platform_admin_id(sessions)

    # 1. approved, then revoked
    key = "moodle-synthetic-revoked"
    work = Path("/tmp/w-rev"); work.mkdir(exist_ok=True)
    sha, _, _ = build_governed_package(ROOT, key, work, entries=variant("Synthetic Revoked Course 301", "SYN-301"), course_code="SYN-301")
    await register(sessions, key, admin, source=source_of(key))
    await grant(sessions, ROOT, key, sha)
    record = json.loads((ROOT / key / "review.json").read_text(encoding="utf-8"))
    await decide(sessions, key, sha, admin, "revoked", review_sha=gov.seal_digest(record))

    # 2. server scan says INFECTED
    key = "moodle-synthetic-infected"
    work = Path("/tmp/w-inf"); work.mkdir(exist_ok=True)
    sha, _, _ = build_governed_package(ROOT, key, work, entries=variant("Synthetic Infected Scan 401", "SYN-401"), course_code="SYN-401")
    await register(sessions, key, admin, source=source_of(key))
    await record_scan(sessions, key, sha, admin, "infected")

    # 3. review edited after it was sealed
    key = "moodle-synthetic-tampered"
    work = Path("/tmp/w-tam"); work.mkdir(exist_ok=True)
    sha, _, _ = build_governed_package(ROOT, key, work, entries=variant("Synthetic Tampered Review 501", "SYN-501"), course_code="SYN-501")
    await register(sessions, key, admin, source=source_of(key))
    await record_scan(sessions, key, sha, admin, "clean")
    path = ROOT / key / "review.json"
    rj = json.loads(path.read_text(encoding="utf-8"))
    rj["rights"]["licence"] = "All-Rights-Reserved (edited after sealing)"
    path.write_text(json.dumps(rj), encoding="utf-8")

    print("states seeded: revoked, infected, tampered")
    await engine.dispose()


asyncio.run(main())
