"""Seed the THROWAWAY database lms_browser for the synthetic browser acceptance.

SAFETY: refuses to run against any database other than lms_browser. Everything here is synthetic: invented reviewer,
invented rights holder, converter test fixture. Never reuse these scripts against a real database.
"""
import asyncio
import json
import os
import shutil
import sys
import uuid
from pathlib import Path

from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

owner_url = os.environ["MIGRATION_DATABASE_URL"]
assert make_url(owner_url).database == "lms_browser", "refusing: not the throwaway database"
sys.path.insert(0, "/srv")
sys.path.insert(0, "/srv/datasets_tools")

from app.db.tenant_context import bind_tenant
from app.modules.institution.service import ensure_default_qualifications
from app.modules.tenants.provisioning import create_member, create_tenant, provision_system_roles
from tests.integration.conftest import DEMO_PASSWORD
from tests.integration.governance_helpers import grant, platform_admin_id, register
from tests.integration.test_moodle_converter_e2e import _converter, build_governed_package

ROOT = Path("/srv/browser-datasets")
MAIN = "moodle-synthetic-systems-101"
RETRY = "moodle-synthetic-retry-lab"


async def mk(sessions, slug, name):
    dept = uuid.uuid4()
    async with sessions() as s:
        tid = await create_tenant(s, name=name, slug=slug, domain=f"{slug}.example.test", status="active")
        await s.commit()
        await bind_tenant(s, tid)
        await provision_system_roles(s, tid, all_roles=True)
        await ensure_default_qualifications(s, tid)
        for key, role, st, sid in (
            ("admin", "institution_admin", "tenant", None),
            ("faculty", "faculty", "department", dept),
            ("student", "student", "tenant", None),
        ):
            await create_member(s, tid, email=f"{key}@{slug}.test", full_name=f"{key.title()} {slug}",
                                password=DEMO_PASSWORD, role_key=role, scope_type=st, scope_id=sid)
        await s.commit()
    return tid


async def approve(sessions, key, sha):
    src = json.loads((ROOT / key / "review.json").read_text(encoding="utf-8"))["source"]
    await register(sessions, key, await platform_admin_id(sessions), source=(src["type"], src["reference"]))
    await grant(sessions, ROOT, key, sha)


async def main():
    engine = create_async_engine(owner_url)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    await mk(sessions, "synthetic-uni", "Synthetic University")
    await mk(sessions, "other-uni", "Other University")
    # 1. the main approved package
    work = Path("/tmp/work1"); work.mkdir(exist_ok=True)
    sha, manifest, _ = build_governed_package(ROOT, MAIN, work)
    await approve(sessions, MAIN, sha)
    # 2. a second approved package (other title and code) for the failure / retry scenario
    work2 = Path("/tmp/work2"); work2.mkdir(exist_ok=True)
    _, fx, _ = _converter()
    entries = {
        name: data.replace(b"Synthetic Systems 101", b"Synthetic Retry Lab 202").replace(b"SYN 101", b"SYN 202")
        for name, data in fx.synthetic_course().items()
    }
    sha2, _, _ = build_governed_package(ROOT, RETRY, work2, entries=entries, course_code="SYN-202")
    await approve(sessions, RETRY, sha2)
    # 3. an UNAPPROVED copy of the main package: visible as blocked, never importable
    shutil.copytree(ROOT / MAIN, ROOT / (MAIN + "-unapproved"))
    rj = json.loads((ROOT / (MAIN + "-unapproved") / "review.json").read_text(encoding="utf-8"))
    rj.setdefault("review", {})["status"] = "pending"
    (ROOT / (MAIN + "-unapproved") / "review.json").write_text(json.dumps(rj), encoding="utf-8")
    # display-only: a catalog.json title tells the two fixtures apart on screen. The package, its key and its
    # SHA-256 are untouched, and no governance field (source, rights, review) is declared here.
    (ROOT / (MAIN + "-unapproved") / "catalog.json").write_text(
        json.dumps({"title": "Synthetic Systems 101 (unapproved copy)"}), encoding="utf-8"
    )
    print(json.dumps({"main": MAIN, "retry": RETRY, "modules": len(manifest["course"]["modules"])}))
    await engine.dispose()


asyncio.run(main())
