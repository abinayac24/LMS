"""THROWAWAY RIG ONLY: import programming-course packages into an isolated test institution and check them
end to end through the real API (staff side, then the student portal API).

    docker run --rm "${RIG[@]}" -w /srv agnohire-lms-backend python /srv/rig/verify_programming_courses.py <key> [<key> ...]

SAFETY: refuses any database other than lms_browser. Creates (once) the synthetic institution
``progcourse-uni`` with an admin, a student, an academic hierarchy and an enrolment. Packages are read from
the rig's dataset folder (DEFAULT_DATASET_DIR), never from the live catalogue. Courses are imported as drafts
through Dataset Setup (the existing import workflow); only in THIS throwaway institution are they then
published and assigned to the test batch so that the student-side API can be checked. Prints one JSON line
of evidence per course.
"""

import asyncio
import hashlib
import json
import os
import sys
import time
import uuid
import zipfile
from pathlib import Path

sys.path.insert(0, "/srv")
from httpx import AsyncClient  # noqa: E402
from sqlalchemy import text  # noqa: E402
from sqlalchemy.engine import make_url  # noqa: E402
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine  # noqa: E402

OWNER = os.environ["MIGRATION_DATABASE_URL"]
assert make_url(OWNER).database == "lms_browser", "refusing: not the throwaway database"

from app.db.tenant_context import bind_platform, bind_tenant  # noqa: E402
from app.modules.institution.service import ensure_default_qualifications  # noqa: E402
from app.modules.tenants.provisioning import create_member, create_tenant, provision_system_roles  # noqa: E402
from tests.integration.conftest import DEMO_PASSWORD  # noqa: E402
from tests.integration.test_institution_people import Client, build_hierarchy  # noqa: E402

SLUG = "progcourse-uni"
ROOT = Path(os.environ.get("DEFAULT_DATASET_DIR", "/srv/browser-datasets")) / "courses"
API = "http://lmsbr-backend:8000"


class T:
    headers = {"X-Tenant-Slug": SLUG}


async def ensure_institution(S) -> tuple[uuid.UUID, bool]:
    async with S() as s:
        await bind_platform(s)
        tid = (await s.execute(text("SELECT id FROM tenants WHERE slug=:s"), {"s": SLUG})).scalar_one_or_none()
    if tid:
        return tid, False
    async with S() as s:
        tid = await create_tenant(s, name="Programming Course Test University", slug=SLUG,
                                  domain=f"{SLUG}.example.test", status="active")
        await s.commit()
        await bind_tenant(s, tid)
        await provision_system_roles(s, tid, all_roles=True)
        await ensure_default_qualifications(s, tid)
        for key, role in (("admin", "institution_admin"), ("student", "student")):
            await create_member(s, tid, email=f"{key}@{SLUG}.test", full_name=f"{key.title()} {SLUG}",
                                password=DEMO_PASSWORD, role_key=role, scope_type="tenant", scope_id=None)
        await s.commit()
    return tid, True


async def login(api: AsyncClient, who: str, portal: str) -> Client:
    r = await api.post("/api/v1/auth/login", headers={**T.headers, "X-Portal": portal},
                       json={"email": f"{who}@{SLUG}.test", "password": DEMO_PASSWORD})
    assert r.status_code == 200, r.text
    return Client(api, T(), r.json()["data"]["accessToken"])


async def ok(c: Client, method: str, path: str, body=None, params=None):
    for _ in range(8):
        r = await c.call(method, path, body, params)
        if r.status_code == 429:
            await asyncio.sleep(15)
            continue
        assert r.status_code in (200, 201, 202), f"{method} {path} -> {r.status_code} {r.text[:400]}"
        return r.json()["data"] if r.content else None
    raise AssertionError(f"{method} {path}: still rate limited")


def package(key: str) -> tuple[dict, zipfile.ZipFile, str]:
    zips = sorted((ROOT / key / "dist").glob("*.zip"))
    assert len(zips) == 1, f"{key}: expected exactly one zip"
    z = zipfile.ZipFile(zips[0])
    return json.loads(z.read("manifest.json")), z, hashlib.sha256(zips[0].read_bytes()).hexdigest()


def flat(manifest: dict) -> list[dict]:
    out = []
    for m in manifest["course"]["modules"]:
        out += m.get("lessons", [])
        for s in m.get("sections", []):
            out += s["lessons"]
    return out


async def fetch_file(api: AsyncClient, url: str) -> bytes:
    r = await api.get(url if url.startswith("http") else url, headers=T.headers)
    assert r.status_code == 200, f"file {url} -> {r.status_code}"
    return r.content


async def main(keys: list[str]) -> None:
    eng = create_async_engine(OWNER)
    S = async_sessionmaker(eng, expire_on_commit=False)
    tid, created = await ensure_institution(S)
    async with AsyncClient(base_url=API, timeout=120) as api:
        admin = await login(api, "admin", "admin")
        if created:
            h = await build_hierarchy(admin)
            async with S() as s:
                await bind_tenant(s, tid)
                uid = (await s.execute(text("SELECT id FROM users WHERE email=:e"), {"e": f"student@{SLUG}.test"})).scalar_one()
                sid = uuid.uuid4()
                await s.execute(text("INSERT INTO student_profiles (id, tenant_id, user_id, enrollment_no) VALUES (:i,:t,:u,'PCT0001')"),
                                {"i": sid, "t": tid, "u": uid})
                await s.execute(text("INSERT INTO student_enrollments (tenant_id, student_id, program_id, academic_year_id, batch_id, section_id, status) "
                                     "VALUES (:t,:s,:p,:y,:b,:sec,'active')"),
                                {"t": tid, "s": sid, "p": uuid.UUID(h["program"]), "y": uuid.UUID(h["year"]),
                                 "b": uuid.UUID(h["batch"]), "sec": uuid.UUID(h["a"])})
                await s.commit()
        async with S() as s:
            await bind_tenant(s, tid)
            batch = str((await s.execute(text(
                "SELECT e.batch_id FROM student_enrollments e JOIN student_profiles p ON p.id=e.student_id "
                "JOIN users u ON u.id=p.user_id WHERE u.email=:e AND e.status='active'"), {"e": f"student@{SLUG}.test"})).scalar_one())

        # ---- catalogue + import through Dataset Setup --------------------------------------------------
        state = await ok(admin, "GET", "/dataset-setup")
        if state.get("coursesMode") not in ("default", "both"):
            body = {"coursesMode": "default", "codingMode": "manual"}
            if state.get("version") is not None:
                body["version"] = state["version"]
            await ok(admin, "PUT", "/dataset-setup", body)
        catalogue = {e["key"]: e for e in await ok(admin, "GET", "/dataset-catalog")}
        for k in keys:
            e = catalogue.get(k)
            assert e is not None, f"{k}: not in the rig catalogue"
            assert e.get("importReady"), f"{k}: not import-ready: {e.get('problems')}"
        t0 = time.time()
        preview = await ok(admin, "POST", "/dataset-setup/preview", {"keys": keys})
        todo = [k for k in keys if any(d.get("key") == k and d.get("action") in ("will_import", "will_retry")
                                       for d in preview.get("datasets", []))] or keys
        r = await admin.call("POST", "/dataset-setup/start", {"keys": keys})
        start_status = r.status_code
        items = {}
        while time.time() - t0 < 3600:
            st = await ok(admin, "GET", "/dataset-setup")
            items = {i["key"]: i for i in st["items"] if i["key"] in keys}
            if len(items) == len(keys) and all(i["status"] in ("completed", "failed") for i in items.values()):
                break
            await asyncio.sleep(5)
        import_seconds = round(time.time() - t0)

        student = await login(api, "student", "student")
        for k in keys:
            ev = {"key": k, "startStatus": start_status, "importSeconds": import_seconds, "checks": {}, "errors": []}
            try:
                manifest, z, sha = package(k)
                ev["zipSha256"] = sha
                item = items.get(k)
                assert item and item["status"] == "completed", f"import not completed: {item and (item.get('status'), item.get('errorCode'), item.get('errorMessage'))}"
                course = item["courseId"]
                ev["courseId"], ev["courseCode"] = course, item.get("courseCode")
                outline = await ok(admin, "GET", f"/courses/{course}/outline")
                mods = outline["modules"]
                m_lessons = flat(manifest)
                o_lessons = [(m, s, l) for m in mods for s in m["sections"] for l in s["lessons"]]
                counts = {"modules": (len(manifest["course"]["modules"]), len(mods)),
                          "sections": (sum(len(m["sections"]) for m in manifest["course"]["modules"]),
                                       sum(len(m["sections"]) for m in mods)),
                          "lessons": (len(m_lessons), len(o_lessons) + sum(len(m["lessons"]) for m in mods))}
                ev["checks"]["counts(manifest,imported)"] = counts
                assert all(a == b for a, b in counts.values()), f"count mismatch {counts}"
                # ---- staff: every lesson body, title and resource list equals the package ----------------
                files_expected, body_mismatch = {}, []
                for ml, (_, _, ol) in zip(m_lessons, o_lessons):
                    d = await ok(admin, "GET", f"/courses/{course}/lessons/{ol['id']}")
                    draft = d["draft"]
                    want = z.read(ml["bodyFile"]).decode("utf-8")
                    if draft["title"] != ml["title"] or draft["bodyMarkdown"].strip() != want.strip():
                        body_mismatch.append(ml["key"])
                    kinds = sorted((r["kind"], r.get("url") or r.get("fileName")) for r in draft["resources"])
                    want_kinds = sorted((r["kind"], r.get("url") or Path(r["path"]).name) for r in ml.get("resources", []))
                    if kinds != want_kinds:
                        body_mismatch.append(ml["key"] + ":resources")
                    for r_ in ml.get("resources", []):
                        if r_["kind"] == "file":
                            files_expected[Path(r_["path"]).name] = hashlib.sha256(z.read(r_["path"])).hexdigest()
                    ol["_draftVersion"] = draft.get("version")
                ev["checks"]["lessonBodiesAndResourcesIdentical"] = not body_mismatch
                assert not body_mismatch, f"differs: {body_mismatch[:10]}"
                # ---- publish inside the throwaway institution only, assign to the test batch ------------
                for _, _, ol in o_lessons:
                    if not ol["hasPublished"]:
                        await ok(admin, "POST", f"/courses/{course}/lessons/{ol['id']}/draft/publish",
                                 {"version": ol["_draftVersion"]})
                outline = await ok(admin, "GET", f"/courses/{course}/outline")
                for m in outline["modules"]:
                    for s in m["sections"]:
                        if not s["isPublished"]:
                            await ok(admin, "PATCH", f"/courses/{course}/sections/{s['id']}", {"isPublished": True, "version": s["version"]})
                    if not m["isPublished"]:
                        await ok(admin, "PATCH", f"/courses/{course}/modules/{m['id']}", {"isPublished": True, "version": m["version"]})
                if outline["courseStatus"] != "published":
                    await ok(admin, "POST", f"/courses/{course}/publish")
                await ok(admin, "PUT", f"/courses/{course}/assignments", {"batchIds": [batch]})
                # ---- student portal API ------------------------------------------------------------------
                mine = {c["id"]: c for c in await ok(student, "GET", "/learn/courses")}
                assert course in mine, "course not visible to the enrolled student"
                ev["checks"]["studentSeesCourse"] = True
                detail = await ok(student, "GET", f"/learn/courses/{course}")
                ev["checks"]["studentTotalLessons"] = (len(m_lessons), detail.get("totalLessons"))
                assert detail.get("totalLessons") == len(m_lessons), "student lesson total differs"
                seen_files, bad = 0, []
                for ml, (_, _, ol) in zip(m_lessons, o_lessons):
                    lv = await ok(student, "GET", f"/learn/courses/{course}/lessons/{ol['id']}")
                    if lv["bodyMarkdown"].strip() != z.read(ml["bodyFile"]).decode("utf-8").strip():
                        bad.append(ml["key"])
                    for res in lv["resources"]:
                        if res["kind"] == "file":
                            acc = await ok(student, "POST", f"/learn/files/{res['fileId']}/access", {"purpose": "download"})
                            data = await fetch_file(api, acc["url"])
                            if hashlib.sha256(data).hexdigest() != files_expected.get(res["fileName"]):
                                bad.append(f"{ml['key']}:{res['fileName']}")
                            seen_files += 1
                ev["checks"]["studentLessonBodiesIdentical"] = not bad
                ev["checks"]["studentDownloadedFiles(sha256 ok)"] = (seen_files, len(files_expected))
                assert not bad, f"student view differs: {bad[:10]}"
                assert seen_files == len(files_expected), "not every downloadable file reached the student"
                ev["result"] = "PASS"
            except AssertionError as exc:
                ev["errors"].append(str(exc))
                ev["result"] = "FAIL"
            print(json.dumps(ev), flush=True)
    await eng.dispose()


asyncio.run(main(sys.argv[1:]))
