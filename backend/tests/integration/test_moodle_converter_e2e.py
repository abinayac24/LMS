"""Synthetic end-to-end with the REAL converter output: synthetic Moodle backup -> converter -> universal package ->
review (human step simulated with invented values) -> seal -> governance -> catalogue -> Dataset Setup worker import
-> staff publish -> student view, with a second institution that must never see any of it.

SYNTHETIC fixture built by the converter's own test fixtures; NOT a real Moodle backup. This proves the pipeline
for converter output, not compatibility with real Moodle exports. Needs the converter folder (CONVERTER_TOOLS_DIR,
default: <repo>/datasets/tools); skipped when it is not mounted.
"""

import json
import os
import sys
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from httpx import AsyncClient

from tests.integration.conftest import TenantData, access_token, running_app
from tests.integration.governance_helpers import grant, platform_admin_id, register
from tests.integration.test_dataset_governance_api import Sessions
from tests.integration.test_dataset_setup import count, make_default_dir, run_job, save
from tests.integration.test_institution_people import Client, admin_of
from tests.integration.test_lms_import_course import q
from tests.integration.test_lms_learning import enrol_seeded_student
from tests.integration.test_moodle_governed_e2e import publish_everything

pytestmark = pytest.mark.integration

TOOLS = Path(os.environ.get("CONVERTER_TOOLS_DIR") or Path(__file__).resolve().parents[3] / "datasets" / "tools")
UNSUPPORTED_TITLES = (
    "Check your understanding", "Discussion", "Interactive module", "Drag and drop", "External lab",
    "Mystery plugin", "Draft page", "Secret page",
)


def _converter() -> Any:
    if not (TOOLS / "moodle_converter").is_dir():
        pytest.skip("converter folder not mounted (set CONVERTER_TOOLS_DIR)")
    if str(TOOLS) not in sys.path:
        sys.path.insert(0, str(TOOLS))
    import governance_review as tool
    from moodle_converter import cli
    from moodle_converter.tests import fixtures as fx

    return cli, fx, tool


def build_governed_package(
    root: Path, key: str, work: Path, entries: dict[str, bytes] | None = None, course_code: str = "SYN-101"
) -> tuple[str, dict[str, Any], dict[str, Any]]:
    """Convert a synthetic backup (default: the converter's own fixture), apply an invented reviewer decision, seal it;
    place package + review in the catalogue."""
    cli, fx, tool = _converter()
    backup = work / "backup.mbz"
    backup.write_bytes(fx.mbz(entries if entries is not None else fx.synthetic_course()))
    out = work / "converted"
    code, report = cli.run(backup, out, "synthetic-systems-101", course_code, "1.0", 1, None)
    assert code == 0 and report["status"] == "converted", report.get("validation")
    zip_path = next((out / "build").glob("*.zip"))
    template = json.loads((out / "review.template.json").read_text(encoding="utf-8"))
    assert template["review"]["status"] == "pending"  # the converter itself never approves anything
    # what a human reviewer would do (invented values; no real rights holder exists for this fixture)
    template["rights"].update(
        status="approved", rightsHolder="Synthetic Test Org", licence="CC-BY-4.0",
        grantReference="TEST-GRANT-1", grantScope="internal-only",
    )
    template["malware"] = {
        "status": "clean", "scanner": {"name": "ClamAV", "version": "1.4.0"}, "scannedAt": "2026-12-06T10:00:00Z",
        "filesScanned": 20, "infectedCount": 0, "packageSha256": template["package"]["sha256"],
    }
    template["privacy"]["status"] = "approved"
    for finding in template["privacy"]["findings"]:
        finding["disposition"] = "false_positive"
    for item in template["unsupported"]:
        item.update(disposition="accepted_limitation", note="Re-create in the LMS by hand")
    template["conversion"]["acknowledgedIncomplete"] = True
    template["review"] = {"status": "approved", "reviewer": "Reviewer One", "reviewedAt": "2026-12-06T11:00:00Z"}
    reviewed = work / "reviewed.json"
    reviewed.write_text(json.dumps(template), encoding="utf-8")
    sealed = tool.seal(reviewed, zip_path, work / "review.json")
    manifest = json.loads((out / "package" / "manifest.json").read_text(encoding="utf-8"))
    dist = root / key / "dist"
    dist.mkdir(parents=True)
    data = zip_path.read_bytes()
    name = f"{key}-v1.0.zip"
    (dist / name).write_bytes(data)
    sha = template["package"]["sha256"]
    (dist / f"{name}.sha256").write_text(f"{sha}  {name}\n", encoding="ascii")
    (root / key / "review.json").write_text(json.dumps(sealed), encoding="utf-8")
    return sha, manifest, report


def _lesson_titles(manifest: dict[str, Any]) -> list[str]:
    return [
        lesson["title"]
        for m in manifest["course"]["modules"]
        for group in [m.get("lessons", [])] + [s.get("lessons", []) for s in m.get("sections", [])]
        for lesson in group
    ]


async def test_converter_output_flows_through_the_governed_platform_pipeline(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: Sessions,
    app_sessions: Sessions,
    tmp_path: Path,
) -> None:
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)
    key = f"moodle-syn-{uuid.uuid4().hex[:8]}"
    work = tmp_path / "work"
    work.mkdir()
    sha, manifest, report = build_governed_package(root, key, work)
    expected_modules = [m["title"] for m in manifest["course"]["modules"]]
    expected_lessons = _lesson_titles(manifest)
    assert len(expected_lessons) > 5 and not report["completeness"]["complete"]  # unsupported items exist

    async with running_app(default_dataset_dir=str(root)) as (_, http):
        admin_a = Client(http, a, await access_token(http, a, "admin"))  # type: ignore[arg-type]
        await save(admin_a, "default", "manual")
        # 4. governance: a sealed review alone is not enough; nothing starts before registration, scan and decision
        assert (await admin_a.call("POST", "/dataset-setup/start", {"keys": [key]})).status_code == 422
        assert await count(owner_sessions, a, "courses") == 0
        # the platform admin registers the package under the source the converter recorded (a mismatch would block it)
        src = json.loads((root / key / "review.json").read_text(encoding="utf-8"))["source"]
        await register(
            owner_sessions, key, await platform_admin_id(owner_sessions), source=(src["type"], src["reference"])
        )
        await grant(owner_sessions, root, key, sha)
        # 5/6. catalogue registration and institution-level import through the worker
        started = await admin_a.call("POST", "/dataset-setup/start", {"keys": [key]})
        assert started.status_code == 202, started.text
        item = started.json()["data"]["items"][0]
        assert await run_job(app_sessions, root, a, item) == "completed"
        # 10. duplicate protection
        again = await admin_a.call("POST", "/dataset-setup/start", {"keys": [key]})
        assert again.status_code in (202, 409, 422)
        retry = await admin_a.call("POST", "/dataset-setup/retry", {"keys": [key]})
        assert retry.status_code in (202, 409, 422)
        assert await count(owner_sessions, a, "courses") == 1
        assert await count(owner_sessions, a, "dataset_setup_items") == 1

        # 7. structure and order preserved (staff view, draft)
        courses = await admin_a.ok("GET", "/courses")
        assert [c["status"] for c in courses] == ["draft"]
        course = courses[0]["id"]
        outline = await admin_a.ok("GET", f"/courses/{course}/outline")
        assert [m["title"] for m in outline["modules"]] == expected_modules
        student_a = Client(http, a, await access_token(http, a, "student"))  # type: ignore[arg-type]
        student_b = Client(http, b, await access_token(http, b, "student"))  # type: ignore[arg-type]
        assert (await student_a.get("/learn/courses")).json()["data"] == []  # drafts are invisible

        # 8. staff review and publishing (a human action), 9. student experience
        h = await enrol_seeded_student(a, admin_a, owner_sessions)
        published = await publish_everything(admin_a, course)
        assert published == len(expected_lessons)
        assert (await admin_a.ok("POST", f"/courses/{course}/publish"))["status"] == "published"
        await admin_a.ok("PUT", f"/courses/{course}/assignments", {"batchIds": [h["batch"]]})
        detail = (await student_a.get(f"/learn/courses/{course}")).json()["data"]
        seen = [
            le["title"]
            for m in detail["modules"]
            for group in [m.get("lessons", [])] + [s.get("lessons", []) for s in m.get("sections", [])]
            for le in group
        ]
        assert seen == expected_lessons  # same lessons, same order as the package
        for title in UNSUPPORTED_TITLES:  # no placeholder lessons for unsupported or hidden Moodle content
            assert title not in seen

        # 11. tenant isolation
        admin_b = await admin_of(http, b)  # type: ignore[arg-type]
        assert await admin_b.ok("GET", "/courses") == []
        assert (await admin_b.call("GET", f"/courses/{course}/outline")).status_code == 404
        assert (await student_b.get("/learn/courses")).json()["data"] == []
        assert (await student_b.call("GET", f"/learn/courses/{course}")).status_code == 404
    assert await count(owner_sessions, b, "courses") == 0
    assert [tuple(r) for r in await q(owner_sessions, a, "SELECT status FROM courses")] == [("published",)]
