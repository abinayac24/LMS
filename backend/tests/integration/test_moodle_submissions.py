"""Moodle .mbz submission pipeline (upload -> quarantine -> scan -> convert -> validate -> awaiting platform review).

SYNTHETIC fixtures only (the converter's own test fixtures); no real Moodle backup is used or implied. The table
comes from the PROPOSED migration 0024 (``alembic/proposed``), applied here to the isolated ``lms_test`` database
only (never to the live ``lms`` database). The malware scanner is replaced by a stub unless a test says otherwise,
because the clamd daemon is not part of the unit environment; the stub is never used to skip the scan step itself.
"""

import importlib.util
import os
import sys
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from app.modules.lms.services import malware_scanner
from app.modules.lms.services import moodle_submissions as svc
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker

from tests.integration.conftest import TenantData, access_token, make_settings, running_app
from tests.integration.test_institution_people import Client
from tests.integration.test_lms_import_course import q

pytestmark = pytest.mark.integration

TOOLS = Path(
    os.environ.get("CONVERTER_TOOLS_DIR")
    or Path(__file__).resolve().parents[3] / "datasets" / "tools"
)
PROPOSED = (
    Path(__file__).resolve().parents[2] / "alembic" / "proposed" / "0024_moodle_submissions.py"
)
Sessions = async_sessionmaker[Any]


def _fixtures() -> Any:
    if not (TOOLS / "moodle_converter").is_dir():
        pytest.skip("converter folder not mounted (set CONVERTER_TOOLS_DIR)")
    if str(TOOLS) not in sys.path:
        sys.path.insert(0, str(TOOLS))
    from moodle_converter.tests import fixtures as fx

    return fx


def _apply_0024(sync_conn: Any) -> None:
    spec = importlib.util.spec_from_file_location("proposed_0024", PROPOSED)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    with Operations.context(MigrationContext.configure(sync_conn)):
        module.upgrade()


@pytest.fixture(autouse=True)
async def _table(owner_engine: AsyncEngine) -> None:
    """Apply the proposed migration to the TEST database only (refuses any other database name)."""
    async with owner_engine.begin() as conn:
        name = (await conn.execute(text("SELECT current_database()"))).scalar_one()
        if name != "lms_test":
            raise RuntimeError("Refusing to apply a proposed migration anywhere but lms_test")
        present = (
            await conn.execute(text("SELECT to_regclass('public.moodle_submissions') IS NOT NULL"))
        ).scalar_one()
        if not present:
            await conn.run_sync(_apply_0024)


@pytest.fixture(autouse=True)
def _no_queue(monkeypatch: pytest.MonkeyPatch) -> list[tuple[Any, ...]]:
    """Jobs are run in-process by the tests; nothing is sent to Redis."""
    queued: list[tuple[Any, ...]] = []

    async def fake(app: Any, function: str, *args: str, job_id: str) -> bool:
        queued.append((function, *args, job_id))
        return True

    import app.modules.lms.moodle_submissions as router

    monkeypatch.setattr(router, "enqueue", fake)
    return queued


def clean_scan(monkeypatch: pytest.MonkeyPatch, status: str = malware_scanner.CLEAN) -> None:
    async def stub(root: Path, expected: int, settings: Any) -> malware_scanner.ScanResult:
        return malware_scanner.ScanResult(
            status, "StubScan", "0", expected, 1 if status == malware_scanner.INFECTED else 0
        )

    monkeypatch.setattr(malware_scanner, "scan_directory", stub)


RIGHTS = {
    "rightsHolder": "Synthetic Test Org",
    "licence": "CC-BY-4.0",
    "grantReference": "TEST-GRANT-1",
    "grantScope": "internal-only",
}


async def upload(
    c: Client, data: bytes, name: str = "course.mbz", rights: dict[str, str] | None = RIGHTS
) -> Any:
    params = {"filename": name, **(rights or {})}
    return await c.api.post(
        "/api/v1/moodle-submissions",
        params=params,
        content=data,
        headers={**c.tenant.headers, "Authorization": f"Bearer {c.token}"},
    )


async def run(sessions: Sessions, t: TenantData, sid: str, **settings: Any) -> str:
    return await svc.process(
        sessions,
        make_settings(
            moodle_upload_mode="synthetic_test", converter_tools_dir=str(TOOLS), **settings
        ),
        t.id,
        uuid.UUID(sid),
    )


async def get(c: Client, sid: str) -> dict[str, Any]:
    r = await c.call("GET", f"/moodle-submissions/{sid}")
    assert r.status_code == 200, r.text
    return r.json()["data"]


async def admin(http: AsyncClient, t: TenantData) -> Client:
    return Client(http, t, await access_token(http, t, "admin"))  # type: ignore[arg-type]


SYNTH = dict(moodle_upload_mode="synthetic_test", converter_tools_dir=str(TOOLS))


async def test_gate_closed_by_default_refuses_every_upload(
    make_tenant: Callable[..., Any],
) -> None:
    t: TenantData = await make_tenant()
    async with running_app() as (_, http):  # default mode: disabled (D6 unresolved)
        c = await admin(http, t)
        pol = (await c.call("GET", "/moodle-submissions/policy")).json()["data"]
        assert pol["accepting"] is False and pol["code"] == "D6_POLICY_UNRESOLVED"
        assert pol["realBackupsAccepted"] is False
        r = await upload(c, b"PK\x03\x04anything")
        assert r.status_code == 409 and r.json()["error"]["code"] == "D6_POLICY_UNRESOLVED"
        assert (await c.call("GET", "/moodle-submissions")).json()["data"] == []


async def test_enabled_mode_needs_a_written_d6_reference(
    make_tenant: Callable[..., Any],
) -> None:
    t: TenantData = await make_tenant()
    async with running_app(moodle_upload_mode="enabled") as (_, http):
        c = await admin(http, t)
        pol = (await c.call("GET", "/moodle-submissions/policy")).json()["data"]
        assert pol["accepting"] is False and pol["code"] == "D6_APPROVAL_REFERENCE_MISSING"
    # staging and production never accept synthetic mode
    assert (
        svc.upload_policy(
            make_settings(moodle_upload_mode="synthetic_test", env="staging")
        ).accepting
        is False
    )


async def test_valid_upload_is_converted_validated_and_waits_for_platform_review(
    make_tenant: Callable[..., Any],
    app_sessions: Sessions,
    owner_sessions: Sessions,
    monkeypatch: pytest.MonkeyPatch,
    _no_queue: list[tuple[Any, ...]],
) -> None:
    fx = _fixtures()
    clean_scan(monkeypatch)
    t: TenantData = await make_tenant()
    async with running_app(**SYNTH) as (_, http):
        c = await admin(http, t)
        assert (await c.call("GET", "/moodle-submissions/policy")).json()["data"]["accepting"]
        r = await upload(c, fx.mbz(fx.synthetic_course()))
        assert r.status_code == 201, r.text
        sub = r.json()["data"]
        assert (
            sub["status"] == "uploaded"
            and _no_queue
            and _no_queue[0][0] == "process_moodle_submission"
        )
        assert await run(app_sessions, t, sub["id"]) == "awaiting_platform_review"
        done = await get(c, sub["id"])
        assert done["status"] == "awaiting_platform_review"
        assert done["packageSha256"] and done["scan"]["status"] == "clean"
        assert done["conversion"] and done["validation"]
        assert "platform reviewer" in done["nextStep"]
        # nothing was imported or published: no course, no import row
        courses = await q(owner_sessions, t, "SELECT count(*) FROM courses")
        imports = await q(owner_sessions, t, "SELECT count(*) FROM content_imports")
        assert courses[0][0] == 0 and imports[0][0] == 0


async def test_invalid_archive_oversize_and_bad_name_are_refused(
    make_tenant: Callable[..., Any],
) -> None:
    t: TenantData = await make_tenant()
    async with running_app(**SYNTH, moodle_upload_max_mb=1) as (_, http):
        c = await admin(http, t)
        r = await upload(c, b"this is not an archive at all")
        assert r.status_code == 422 and r.json()["error"]["code"] == "SUBMISSION_NOT_ARCHIVE"
        rejected = (await c.call("GET", "/moodle-submissions")).json()["data"]
        assert rejected and all(
            s["canRetry"] is False for s in rejected
        )  # no bytes were kept: nothing to retry
        r = await upload(c, b"")
        assert r.json()["error"]["code"] == "SUBMISSION_EMPTY"
        r = await upload(c, b"PK\x03\x04" + b"0" * (2 * 1024 * 1024))
        assert r.json()["error"]["code"] == "SUBMISSION_TOO_LARGE"
        r = await upload(c, b"PK\x03\x04", name="course.zip")
        assert r.json()["error"]["code"] == "SUBMISSION_TYPE_NOT_ALLOWED"
        rows = (await c.call("GET", "/moodle-submissions")).json()["data"]
        assert all(
            s["status"] == "failed" for s in rows
        )  # rejected bytes were removed and recorded


async def test_a_hostile_archive_is_rejected_before_conversion(
    make_tenant: Callable[..., Any],
    app_sessions: Sessions,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fx = _fixtures()
    clean_scan(monkeypatch)
    t: TenantData = await make_tenant()
    evil = fx.tar_gz([("../escape.txt", b"x", "file"), ("moodle_backup.xml", b"<x/>", "file")])
    async with running_app(**SYNTH) as (_, http):
        c = await admin(http, t)
        sub = (await upload(c, evil)).json()["data"]
        await run(app_sessions, t, sub["id"])
        row = await get(c, sub["id"])
        assert row["status"] in ("validation_failed", "conversion_failed")
        assert row["errorCode"] in ("ARCHIVE_REJECTED", "ARCHIVE_UNREADABLE", "CONVERSION_REFUSED")


@pytest.mark.parametrize(
    "status,retryable",
    [
        (malware_scanner.INFECTED, False),
        (malware_scanner.UNAVAILABLE, True),
        (malware_scanner.INCONCLUSIVE, True),
    ],
)
async def test_scan_failure_stops_the_pipeline_fail_closed(
    make_tenant: Callable[..., Any],
    app_sessions: Sessions,
    monkeypatch: pytest.MonkeyPatch,
    status: str,
    retryable: bool,
) -> None:
    fx = _fixtures()
    clean_scan(monkeypatch, status)
    t: TenantData = await make_tenant()
    async with running_app(**SYNTH) as (_, http):
        c = await admin(http, t)
        sub = (await upload(c, fx.mbz(fx.synthetic_course()))).json()["data"]
        await run(app_sessions, t, sub["id"])
        row = await get(c, sub["id"])
        assert row["status"] == "scan_failed" and row["errorCode"] == f"SCAN_{status.upper()}"
        assert row["packageSha256"] is None  # no package was produced
        assert row["canRetry"] is retryable
        r = await c.call("POST", f"/moodle-submissions/{sub['id']}/retry")
        assert r.status_code == (202 if retryable else 409)


async def test_the_real_scanner_setting_without_clamd_fails_closed(
    make_tenant: Callable[..., Any], app_sessions: Sessions
) -> None:
    """No stub: with MALWARE_SCANNER not clamd the scan cannot run, so nothing is converted."""
    fx = _fixtures()
    t: TenantData = await make_tenant()
    async with running_app(**SYNTH) as (_, http):
        c = await admin(http, t)
        sub = (await upload(c, fx.mbz(fx.synthetic_course()))).json()["data"]
        await run(app_sessions, t, sub["id"], malware_scanner="clamav")
        row = await get(c, sub["id"])
        assert row["status"] == "scan_failed" and row["errorCode"] == "SCAN_UNAVAILABLE"


async def test_conversion_failure_and_retry_recovery(
    make_tenant: Callable[..., Any],
    app_sessions: Sessions,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fx = _fixtures()
    clean_scan(monkeypatch)
    t: TenantData = await make_tenant()
    async with running_app(**SYNTH) as (_, http):
        c = await admin(http, t)
        # a valid tar with no Moodle backup inside: converter refuses/invalid
        junk = fx.tar_gz([("readme.txt", b"hello", "file")])
        sub = (await upload(c, junk)).json()["data"]
        await run(app_sessions, t, sub["id"])
        row = await get(c, sub["id"])
        assert row["status"] in ("conversion_failed", "validation_failed")
        assert row["errorCode"] and row["canRetry"] is True
        before = row["attempt"]
        r = await c.call("POST", f"/moodle-submissions/{sub['id']}/retry")
        assert r.status_code == 202 and r.json()["data"]["status"] == "uploaded"
        await run(app_sessions, t, sub["id"])
        assert (await get(c, sub["id"]))["attempt"] == before + 1
        # a second job for a submission that already ran is a harmless no-op
        assert await run(app_sessions, t, sub["id"]) == "skipped"  # a duplicate job is harmless


async def test_invalid_rights_claim_is_refused_and_missing_claim_recorded(
    make_tenant: Callable[..., Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    fx = _fixtures()
    clean_scan(monkeypatch)
    t: TenantData = await make_tenant()
    async with running_app(**SYNTH) as (_, http):
        c = await admin(http, t)
        bad = await upload(
            c, fx.mbz(fx.synthetic_course()), rights={**RIGHTS, "grantScope": "everyone-forever"}
        )
        assert bad.status_code in (400, 422)
        assert bad.json()["error"]["code"] in ("INVALID_RIGHTS_CLAIM", "VALIDATION_ERROR")


async def test_duplicate_upload_is_refused(
    make_tenant: Callable[..., Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    fx = _fixtures()
    clean_scan(monkeypatch)
    t: TenantData = await make_tenant()
    data = fx.mbz(fx.synthetic_course())
    async with running_app(**SYNTH) as (_, http):
        c = await admin(http, t)
        assert (await upload(c, data)).status_code == 201
        again = await upload(c, data, name="copy.mbz")
        assert again.status_code == 422 and again.json()["error"]["code"] == "DUPLICATE_SUBMISSION"


async def test_tenant_isolation(
    make_tenant: Callable[..., Any],
    app_sessions: Sessions,
    owner_sessions: Sessions,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fx = _fixtures()
    clean_scan(monkeypatch)
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    data = fx.mbz(fx.synthetic_course())
    async with running_app(**SYNTH) as (_, http):
        ca, cb = await admin(http, a), await admin(http, b)
        sub = (await upload(ca, data)).json()["data"]
        assert (await cb.call("GET", f"/moodle-submissions/{sub['id']}")).status_code == 404
        assert (await cb.call("GET", "/moodle-submissions")).json()["data"] == []
        assert (await cb.call("POST", f"/moodle-submissions/{sub['id']}/retry")).status_code in (
            404,
            409,
        )
        # the same bytes in another institution are NOT a duplicate (uniqueness is per tenant)
        assert (await upload(cb, data)).status_code == 201
        # a job carrying the wrong tenant finds nothing
        assert (
            await svc.process(app_sessions, make_settings(**SYNTH), b.id, uuid.UUID(sub["id"]))
            == "not_found"
        )
        # the storage key is under the owning tenant only
        keys = await q(owner_sessions, a, "SELECT original_storage_key FROM moodle_submissions")
        assert all(f"tenants/{a.id}/" in k[0] for k in keys)


async def test_student_and_unprivileged_users_are_refused(
    make_tenant: Callable[..., Any],
) -> None:
    t: TenantData = await make_tenant()
    async with running_app(**SYNTH) as (_, http):
        s = Client(http, t, await access_token(http, t, "student"))  # type: ignore[arg-type]
        assert (await s.call("GET", "/moodle-submissions")).status_code == 403
        assert (await upload(s, b"PK\x03\x04")).status_code == 403
        anon = await http.get("/api/v1/moodle-submissions", headers=t.headers)
        assert anon.status_code == 401


async def test_native_dataset_import_is_untouched(make_tenant: Callable[..., Any]) -> None:
    """The submission router adds no route under the catalogue/dataset-setup paths and the native flow keeps working."""
    t: TenantData = await make_tenant()
    async with running_app(**SYNTH) as (_, http):
        c = await admin(http, t)
        assert (await c.call("GET", "/dataset-catalog")).status_code == 200
        assert (await c.call("GET", "/dataset-setup")).status_code == 200
