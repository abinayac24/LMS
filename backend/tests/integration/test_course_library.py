"""Centralized Course Library: platform management, publication gates, institution browse/select/import, isolation.

Packages are SYNTHETIC ones written to a temp folder. The tables come from the PROPOSED migration 0025
(``alembic/proposed``), applied here to the isolated ``lms_test`` database only (never to the live ``lms`` database).
"""

import hashlib
import importlib.util
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from app.db.tenant_context import bind_platform, bind_tenant
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker

from tests.integration.conftest import TenantData, access_token, running_app
from tests.integration.test_dataset_catalog_api import add_dataset
from tests.integration.test_dataset_governance_authority_api import platform_for
from tests.integration.test_dataset_setup import KEY, make_default_dir, run_job
from tests.integration.test_institution_people import Client

pytestmark = pytest.mark.integration

PROPOSED = Path(__file__).resolve().parents[2] / "alembic" / "proposed" / "0025_course_library.py"
Sessions = async_sessionmaker[Any]
KEY2 = "java-basics"


def _apply(sync_conn: Any) -> None:
    spec = importlib.util.spec_from_file_location("proposed_0025", PROPOSED)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    with Operations.context(MigrationContext.configure(sync_conn)):
        module.upgrade()


@pytest.fixture(autouse=True)
async def _table(owner_engine: AsyncEngine) -> None:
    async with owner_engine.begin() as conn:
        if (await conn.execute(text("SELECT current_database()"))).scalar_one() != "lms_test":
            raise RuntimeError("Refusing to apply a proposed migration anywhere but lms_test")
        if not (await conn.execute(text("SELECT to_regclass('public.library_courses') IS NOT NULL"))).scalar_one():
            await conn.run_sync(_apply)


async def listing(c: Any, **params: Any) -> list[dict[str, Any]]:
    return list(await c.ok("GET", "/library/courses", params=params))


def catalogue(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    """Two synthetic catalogue packages; returns the folder and each package's SHA-256."""
    root = make_default_dir(tmp_path)
    add_dataset(root, KEY2, "JAV-101", "Java Basics", {"subject": "Programming"})
    shas = {}
    for key in (KEY, KEY2):
        z = next((root / key / "dist").glob("*.zip"))
        shas[key] = hashlib.sha256(z.read_bytes()).hexdigest()
    return root, shas


LICENCE = {
    "licenceName": "Test Licence 1.0", "rightsHolder": "Synthetic Provider", "evidenceReference": "TEST-REF-1",
    "redistributionAllowed": True, "commercialUseAllowed": True, "modificationAllowed": True,
}


async def make_entry(p: Any, slug: str, key: str, sha: str, *, subject: str = "Programming", publish: bool = True) -> dict[str, Any]:
    prov = next((x for x in await p.ok("GET", "/library/providers") if x["key"] == "synthetic-provider"), None) or await p.ok(
        "POST", "/library/providers", {"key": "synthetic-provider", "name": "Synthetic Provider", "providerType": "partner"}, status=201)
    course = await p.ok("POST", "/library/courses", {"slug": slug, "providerId": prov["id"], "title": slug.title(), "subject": subject, "level": "beginner", "tags": ["x"]}, status=201)
    await p.ok("POST", f"/library/courses/{course['id']}/licence", LICENCE, status=201)
    v = await p.ok("POST", f"/library/courses/{course['id']}/versions", {"versionLabel": "1.0", "datasetKey": key, "packageSha256": sha}, status=201)
    if publish:
        await p.ok("POST", f"/library/courses/{course['id']}/versions/{v['id']}/publish")
        await p.ok("POST", f"/library/courses/{course['id']}/publish")
    return {"course": course, "version": v}


async def test_publication_gates_and_visibility(make_tenant: Callable[..., Any], owner_sessions: Sessions, tmp_path: Path) -> None:
    t: TenantData = await make_tenant()
    root, shas = catalogue(tmp_path)
    async with running_app(default_dataset_dir=str(root)) as (_, http):
        p = await platform_for(http, owner_sessions)
        admin = Client(http, t, await access_token(http, t, "admin"))
        prov = await p.ok("POST", "/library/providers", {"key": "gate-provider", "name": "Gate", "providerType": "agnohire"}, status=201)
        c = await p.ok("POST", "/library/courses", {"slug": "gate-course", "providerId": prov["id"], "title": "Gate"}, status=201)
        cid = c["id"]
        # wrong digest / unknown package refused
        bad = await p.call("POST", f"/library/courses/{cid}/versions", {"versionLabel": "1", "datasetKey": KEY, "packageSha256": "0" * 64})
        assert bad.status_code == 422 and bad.json()["error"]["code"] == "PACKAGE_DIGEST_MISMATCH"
        assert (await p.call("POST", f"/library/courses/{cid}/versions", {"versionLabel": "1", "datasetKey": "nope", "packageSha256": "0" * 64})).status_code == 422
        v = await p.ok("POST", f"/library/courses/{cid}/versions", {"versionLabel": "1", "datasetKey": KEY, "packageSha256": shas[KEY]}, status=201)
        # no licence evidence: cannot publish
        r = await p.call("POST", f"/library/courses/{cid}/versions/{v['id']}/publish")
        assert r.status_code == 422 and r.json()["error"]["code"] == "LICENCE_EVIDENCE_MISSING"
        # evidence that forbids redistribution: still cannot
        await p.ok("POST", f"/library/courses/{cid}/licence", {**LICENCE, "redistributionAllowed": False}, status=201)
        r = await p.call("POST", f"/library/courses/{cid}/versions/{v['id']}/publish")
        assert r.json()["error"]["code"] == "LICENCE_REDISTRIBUTION_NOT_ALLOWED"
        await p.ok("POST", f"/library/courses/{cid}/licence", LICENCE, status=201)
        assert (await p.call("POST", f"/library/courses/{cid}/publish")).json()["error"]["code"] == "NO_PUBLISHED_VERSION"
        # drafts are invisible to the institution (database policy), published ones are visible
        assert (await listing(admin, q="gate")) == []
        await p.ok("POST", f"/library/courses/{cid}/versions/{v['id']}/publish")
        assert (await listing(admin, q="gate")) == []  # the entry itself is still a draft
        await p.ok("POST", f"/library/courses/{cid}/publish")
        rows = await listing(admin, q="gate")
        assert [r["slug"] for r in rows] == ["gate-course"] and rows[0]["institution"]["selected"] is False
        d = await admin.ok("GET", f"/library/courses/{cid}")
        assert d["licence"]["redistributionAllowed"] is True and d["preview"]["importReady"] is True
        # unpublish hides it again, archive is permanent
        await p.ok("POST", f"/library/courses/{cid}/unpublish")
        assert (await listing(admin, q="gate")) == []
        assert (await admin.call("GET", f"/library/courses/{cid}")).status_code == 404
        await p.ok("POST", f"/library/courses/{cid}/archive")
        assert (await p.call("POST", f"/library/courses/{cid}/publish")).status_code == 409


async def test_filters_and_facets(make_tenant: Callable[..., Any], owner_sessions: Sessions, tmp_path: Path) -> None:
    t: TenantData = await make_tenant()
    root, shas = catalogue(tmp_path)
    async with running_app(default_dataset_dir=str(root)) as (_, http):
        p = await platform_for(http, owner_sessions)
        admin = Client(http, t, await access_token(http, t, "admin"))
        await make_entry(p, "alpha-course", KEY, shas[KEY], subject="FiltA")
        await make_entry(p, "beta-course", KEY2, shas[KEY2], subject="FiltB")
        assert {r["slug"] for r in await listing(admin, q="-course")} >= {"alpha-course", "beta-course"}
        assert [r["slug"] for r in await admin.ok("GET", "/library/courses", params={"subject": "FiltB"})] == ["beta-course"]
        assert [r["slug"] for r in await admin.ok("GET", "/library/courses", params={"q": "alpha"})] == ["alpha-course"]
        assert await admin.ok("GET", "/library/courses", params={"provider": "nobody"}) == []
        f = await admin.ok("GET", "/library/facets")
        assert {"FiltA", "FiltB"} <= set(f["subjects"]) and "synthetic-provider" in {x["key"] for x in f["providers"]}


async def test_select_import_duplicate_protection_and_isolation(
    make_tenant: Callable[..., Any], owner_sessions: Sessions, tmp_path: Path
) -> None:
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    root, shas = catalogue(tmp_path)
    async with running_app(default_dataset_dir=str(root)) as (_, http):
        p = await platform_for(http, owner_sessions)
        ca = Client(http, a, await access_token(http, a, "admin"))
        cb = Client(http, b, await access_token(http, b, "admin"))
        e = await make_entry(p, "shared-course", KEY, shas[KEY])
        cid = e["course"]["id"]
        sel = await ca.ok("POST", f"/library/courses/{cid}/select")
        assert sel["institution"]["selected"] is True and sel["institution"]["importStatus"] == "not_imported"
        await ca.ok("POST", f"/library/courses/{cid}/select")  # idempotent
        # selecting imports nothing
        async with owner_sessions() as s:
            await bind_tenant(s, a.id)
            assert (await s.execute(text("SELECT count(*) FROM dataset_setup_items"))).scalar_one() == 0
        started = await ca.ok("POST", f"/library/courses/{cid}/import", status=202)
        assert started["queued"] == 1 and started["institution"]["importStatus"] in ("pending", "queued")
        state = await ca.ok("GET", "/dataset-setup")
        assert state["coursesMode"] == "both"  # the explicit import enabled default datasets, audited
        assert await run_job(owner_sessions, root, a, state["items"][0]) == "completed"
        done = (await ca.ok("GET", "/library/imports"))[0]
        assert done["institution"]["importStatus"] == "completed" and done["institution"]["importedCourseId"]
        # a second import is refused: no duplicate course
        dup = await ca.call("POST", f"/library/courses/{cid}/import")
        assert dup.status_code == 409 and dup.json()["error"]["code"] == "ALREADY_IMPORTED"
        # institution B sees the same catalogue but nothing of A's selection or course
        assert (await listing(cb, q="shared-course"))[0]["institution"]["selected"] is False
        assert await cb.ok("GET", "/library/imports") == []
        async with owner_sessions() as s:
            await bind_tenant(s, b.id)
            assert (await s.execute(text("SELECT count(*) FROM library_selections"))).scalar_one() == 0
            assert (await s.execute(text("SELECT count(*) FROM courses"))).scalar_one() == 0
        # B imports its OWN copy
        await cb.ok("POST", f"/library/courses/{cid}/import", status=202)
        sb = await cb.ok("GET", "/dataset-setup")
        assert await run_job(owner_sessions, root, b, sb["items"][0]) == "completed"
        ids = []
        for t in (a, b):
            async with owner_sessions() as s:
                await bind_tenant(s, t.id)
                ids.append((await s.execute(text("SELECT id FROM courses"))).scalar_one())
        assert ids[0] != ids[1]
        # the platform sees both adoptions
        adoption = await p.ok("GET", f"/library/courses/{cid}/adoption")
        assert {x["tenantId"] for x in adoption} == {str(a.id), str(b.id)}


async def test_withdrawn_rights_stop_new_imports_but_not_existing_copies(
    make_tenant: Callable[..., Any], owner_sessions: Sessions, tmp_path: Path
) -> None:
    t: TenantData = await make_tenant()
    root, shas = catalogue(tmp_path)
    async with running_app(default_dataset_dir=str(root)) as (_, http):
        p = await platform_for(http, owner_sessions)
        admin = Client(http, t, await access_token(http, t, "admin"))
        e = await make_entry(p, "rights-course", KEY, shas[KEY])
        cid = e["course"]["id"]
        await p.ok("POST", f"/library/courses/{cid}/licence", {**LICENCE, "redistributionAllowed": False}, status=201)
        r = await admin.call("POST", f"/library/courses/{cid}/import")
        assert r.status_code == 422 and r.json()["error"]["code"] == "LICENCE_REDISTRIBUTION_NOT_ALLOWED"
        async with owner_sessions() as s:
            await bind_tenant(s, t.id)
            assert (await s.execute(text("SELECT count(*) FROM dataset_setup_items"))).scalar_one() == 0


async def test_new_release_offers_an_update_and_records_the_decision(
    make_tenant: Callable[..., Any], owner_sessions: Sessions, tmp_path: Path
) -> None:
    t: TenantData = await make_tenant()
    root, shas = catalogue(tmp_path)
    async with running_app(default_dataset_dir=str(root)) as (_, http):
        p = await platform_for(http, owner_sessions)
        admin = Client(http, t, await access_token(http, t, "admin"))
        e = await make_entry(p, "versioned-course", KEY, shas[KEY])
        cid = e["course"]["id"]
        await admin.ok("POST", f"/library/courses/{cid}/select")
        assert (await admin.call("POST", f"/library/courses/{cid}/update-decision", {"decision": "deferred"})).json()["error"]["code"] == "NO_UPDATE_AVAILABLE"
        v2 = await p.ok("POST", f"/library/courses/{cid}/versions", {"versionLabel": "2.0", "datasetKey": KEY2, "packageSha256": shas[KEY2]}, status=201)
        await p.ok("POST", f"/library/courses/{cid}/versions/{v2['id']}/publish")
        row = (await listing(admin, q="versioned-course"))[0]
        assert row["versionLabel"] == "2.0" and row["institution"]["updateAvailable"] is True
        assert row["institution"]["updateDecision"] == "pending"
        done = await admin.ok("POST", f"/library/courses/{cid}/update-decision", {"decision": "deferred"})
        assert done["institution"]["updateDecision"] == "deferred"
        detail = await p.ok("GET", f"/library/courses/{cid}")
        assert {v["status"] for v in detail["versions"]} == {"published", "superseded"}


async def test_authorization_and_database_policies(make_tenant: Callable[..., Any], owner_sessions: Sessions, tmp_path: Path, owner_engine: AsyncEngine) -> None:
    t: TenantData = await make_tenant()
    root, shas = catalogue(tmp_path)
    async with running_app(default_dataset_dir=str(root)) as (_, http):
        p = await platform_for(http, owner_sessions)
        admin = Client(http, t, await access_token(http, t, "admin"))
        student = Client(http, t, await access_token(http, t, "student"))
        e = await make_entry(p, "secure-course", KEY, shas[KEY])
        cid = e["course"]["id"]
        # an institution token (and no token) never reaches the platform management API
        for method, path in (("GET", "/api/v1/platform/library/courses"), ("POST", "/api/v1/platform/library/providers"), ("POST", f"/api/v1/platform/library/courses/{cid}/publish")):
            for headers in ({**t.headers, "Authorization": f"Bearer {admin.token}"}, {}):
                r = await http.request(method, path, headers=headers, json={} if method == "POST" else None)
                assert r.status_code == 401, (path, r.status_code)
        # students have no library access
        assert (await student.call("GET", "/library/courses")).status_code == 403
        assert (await student.call("POST", f"/library/courses/{cid}/import")).status_code == 403
        # database level: a tenant-bound runtime session cannot write global tables, and evidence is append-only
        async with owner_sessions() as s:
            await bind_tenant(s, t.id)
            with pytest.raises(DBAPIError):  # INSERT is refused outright by the policy
                async with s.begin_nested():
                    await s.execute(text("INSERT INTO library_providers (key,name,provider_type,created_by) VALUES ('x-prov','X','other',gen_random_uuid())"))
            for sql in ("UPDATE library_courses SET title='hijack'", "UPDATE library_licence_evidence SET rights_holder='x'",
                        "DELETE FROM library_licence_evidence", "UPDATE library_course_versions SET status='withdrawn'"):
                assert (await s.execute(text(sql))).rowcount == 0, sql  # RLS: no row is writable, none changes
        async with owner_sessions() as s:
            await bind_platform(s)
            assert (await s.execute(text("UPDATE library_licence_evidence SET rights_holder='x'"))).rowcount == 0  # no UPDATE policy for anyone
            assert (await s.execute(text("SELECT count(*) FROM library_licence_evidence WHERE rights_holder='x'"))).scalar_one() == 0
