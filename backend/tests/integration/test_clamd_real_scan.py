"""REAL ClamAV integration: the platform's scan route talks to a genuine clamd daemon (no stand-in, no fake socket).

Opt-in: set CLAMD_E2E=1 and run where the daemon is reachable (inside the compose network the service is `clamav`,
port 3310). Skipped otherwise, so a plain `pytest` run never pretends to have scanned anything.

What is real here: the daemon, its signature database, the INSTREAM protocol, the platform `/scan` route, the
database scan record and the approval gate that reads it. What is synthetic: the Moodle backup (invented content) and
the reviewer's decision values. The only malicious sample is the harmless industry-standard EICAR test string,
assembled in memory and never stored in the repository.
"""

import json
import os
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from httpx import AsyncClient

from tests.integration.conftest import TenantData, access_token, running_app
from tests.integration.governance_helpers import grant, platform_admin_id, register
from tests.integration.test_dataset_governance_api import Sessions, entry
from tests.integration.test_dataset_governance_authority_api import gov_path, platform_for
from tests.integration.test_dataset_setup import client_for, count, make_default_dir, run_job, save
from tests.integration.test_moodle_converter_e2e import _converter, build_governed_package

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(os.environ.get("CLAMD_E2E") != "1", reason="set CLAMD_E2E=1 with a reachable clamd to run"),
]

REAL = {
    "malware_scanner": "clamd",
    "malware_clamd_host": os.environ.get("MALWARE_CLAMD_HOST", "clamav"),
    "malware_clamd_port": int(os.environ.get("MALWARE_CLAMD_PORT", "3310")),
}


def _eicar() -> bytes:
    head = "X5O!P%@AP[4" + chr(92) + "PZX54(P^)7CC)7}$"
    return (head + "EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*").encode("ascii")


def _course_with(extra_name: str | None, extra_bytes: bytes | None) -> dict[str, bytes]:
    _, fx, _ = _converter()
    b = fx.CourseBuilder()
    b.section(1, 0, "Intro", [11, 12])
    b.activity(11, 1, "page", "Lesson", fx._page("Lesson", "<p>Plain text.</p>"))
    if extra_name is None:
        b.activity(12, 1, "page", "Filler", fx._page("Filler", "<p>filler</p>"))
    else:
        ctx = b.activity(12, 1, "resource", "Sample file", fx._simple("resource", "Sample file"))
        b.file(ctx, "mod_resource", "content", 0, extra_name, extra_bytes or b"", sortorder=1, mimetype="text/plain")
    return b.build()


async def _register(owner_sessions: Sessions, root: Path, key: str) -> None:
    src = json.loads((root / key / "review.json").read_text(encoding="utf-8"))["source"]
    await register(owner_sessions, key, await platform_admin_id(owner_sessions), source=(src["type"], src["reference"]))


async def test_real_clamd_clean_moodle_package_is_scanned_approved_and_imported(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: Sessions,
    app_sessions: Sessions,
    tmp_path: Path,
) -> None:
    t: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)
    key = f"real-clean-{uuid.uuid4().hex[:8]}"
    work = tmp_path / "w"
    work.mkdir()
    sha, _, _ = build_governed_package(root, key, work, _course_with(None, None))
    async with running_app(default_dataset_dir=str(root), **REAL) as (_, http):
        p = await platform_for(http, owner_sessions)
        await _register(owner_sessions, root, key)
        scan = await p.ok("POST", gov_path(key, "/scan"), None, 200)
        assert scan["status"] == "clean" and scan["packageSha256"] == sha
        assert scan["scannerVersion"].startswith("ClamAV") and scan["filesScanned"] > 0
        evidence = scan.get("evidence") or {}
        assert evidence.get("mode") == "clamd-instream" and evidence.get("definitionVersion")  # a REAL daemon answered
        await p.ok("POST", gov_path(key, "/decision"), {"decision": "approved", "reason": "synthetic acceptance"}, 201)
        async with client_for(root, t) as admin:
            assert (await entry(admin, key))["importReady"] is True
            await save(admin, "default", "manual")
            started = await admin.call("POST", "/dataset-setup/start", {"keys": [key]})
            assert started.status_code == 202, started.text
            assert await run_job(app_sessions, root, t, started.json()["data"]["items"][0]) == "completed"
        assert await count(owner_sessions, t, "courses") == 1


async def test_real_clamd_detects_eicar_inside_a_converted_moodle_package_and_blocks_it(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: Sessions,
    tmp_path: Path,
) -> None:
    t: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)
    key = f"real-eicar-{uuid.uuid4().hex[:8]}"
    work = tmp_path / "w"
    work.mkdir()
    sha, manifest, _ = build_governed_package(root, key, work, _course_with("notes.txt", _eicar()))
    async with running_app(default_dataset_dir=str(root), **REAL) as (_, http):
        p = await platform_for(http, owner_sessions)
        await _register(owner_sessions, root, key)
        scan = await p.ok("POST", gov_path(key, "/scan"), None, 200)
        assert scan["status"] == "infected" and scan["infectedCount"] >= 1, scan
        assert scan["packageSha256"] == sha
        # an infected scan can never lead to an approval
        r = await p.call("POST", gov_path(key, "/decision"), {"decision": "approved", "reason": "trying anyway"})
        assert r.status_code in (409, 422), r.text
        async with client_for(root, t) as admin:
            row = await entry(admin, key)
            assert row["importReady"] is False
            started = await admin.call("POST", "/dataset-setup/start", {"keys": [key]})
            assert started.status_code == 422
        assert await count(owner_sessions, t, "courses") == 0
    assert manifest["course"]["modules"]  # the package itself was well-formed: only the scanner stopped it


async def test_real_clamd_outage_fails_closed(
    api: AsyncClient, owner_sessions: Sessions, tmp_path: Path
) -> None:
    """Pointing the platform at a port nothing listens on is the same condition as a stopped daemon."""
    root = make_default_dir(tmp_path)
    key = f"real-down-{uuid.uuid4().hex[:8]}"
    work = tmp_path / "w"
    work.mkdir()
    build_governed_package(root, key, work, _course_with(None, None))
    down = {**REAL, "malware_clamd_host": "127.0.0.1", "malware_clamd_port": 1}
    async with running_app(default_dataset_dir=str(root), **down) as (_, http):
        p = await platform_for(http, owner_sessions)
        await _register(owner_sessions, root, key)
        scan = await p.ok("POST", gov_path(key, "/scan"), None, 200)
        assert scan["status"] == "unavailable"
        r = await p.call("POST", gov_path(key, "/decision"), {"decision": "approved", "reason": "no scan"})
        assert r.status_code in (409, 422)
    assert grant  # imported for parity with the other governance tests; no grant is made here
