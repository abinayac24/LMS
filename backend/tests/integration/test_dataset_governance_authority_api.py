"""Authenticated reviewer approval, server-side scan record, protected source registration, revocation,
worker re-check and the explicit quarantine workflow, through the real platform API and Dataset Setup.

The malware scanner here is a STAND-IN executable that prints ClamAV-shaped output (see
tests/test_dataset_authority_units.py): it proves the integration contract, not detection. No real scan ran.
"""

import os
import stat
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from app.db.tenant_context import bind_platform, bind_tenant
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, ProgrammingError
from sqlalchemy.ext.asyncio import AsyncEngine

from tests.integration.conftest import TenantData, access_token, running_app
from tests.integration.governance_helpers import grant
from tests.integration.test_dataset_governance_api import (
    EXTERNAL,
    Sessions,
    add_external,
    entry,
)
from tests.integration.test_dataset_setup import (
    KEY,
    client_for,
    count,
    make_default_dir,
    run_job,
    save,
)
from tests.integration.test_lms_import_course import q
from tests.integration.test_platform_admin import (
    PlatformClient,
    new_platform_admin,
    platform_login,
)

pytestmark = pytest.mark.integration

STAND_IN = {
    "clean": 'n=$(find "$last" -type f | wc -l); echo "Scanned files: $n"; echo "Infected files: 0"; exit 0',
    "infected": 'echo "$last/x: Eicar-Test-Signature FOUND"; echo "Scanned files: 1"; echo "Infected files: 1"; exit 1',
}


def standin(tmp_path: Path, mode: str) -> str:
    script = tmp_path / f"scanner-{mode}"
    script.write_text(
        '#!/bin/sh\nif [ "$1" = "--version" ]; then echo "ClamAV 1.4.0-standin/27000"; exit 0; fi\n'
        f'for a; do last="$a"; done\n{STAND_IN[mode]}\n',
        encoding="utf-8",
    )
    script.chmod(script.stat().st_mode | stat.S_IXUSR)
    if not os.access(script, os.X_OK):
        pytest.skip("temp directory is not executable")
    return str(script)


async def platform_for(http: Any, owner_sessions: Sessions) -> PlatformClient:
    email = await new_platform_admin(owner_sessions)
    r = await platform_login(http, email)
    assert r.status_code == 200, r.text
    return PlatformClient(http, r.json()["data"]["accessToken"], email)


def gov_path(key: str, tail: str = "") -> str:
    return f"/dataset-governance/{key}{tail}"


async def decision_rows(owner_sessions: Sessions, key: str) -> list[Any]:
    async with owner_sessions() as s:
        await bind_platform(s)
        return list(
            (
                await s.execute(
                    text(
                        "SELECT decision, reviewer_email, reason FROM dataset_review_decisions "
                        "WHERE dataset_key=:k ORDER BY seq"
                    ),
                    {"k": key},
                )
            ).all()
        )


# ------------------------------------------------------------------------------- who may review
async def test_only_an_authenticated_platform_admin_can_touch_governance(
    make_tenant: Callable[..., Any], owner_sessions: Sessions, tmp_path: Path
) -> None:
    t: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)
    add_external(root)
    async with running_app(default_dataset_dir=str(root)) as (_, http):
        tokens = {
            "anonymous": None,
            "institution_admin": await access_token(http, t, "admin"),  # type: ignore[arg-type]
            "student": await access_token(http, t, "student"),  # type: ignore[arg-type]
        }
        calls = [
            ("GET", "/dataset-governance", None),
            ("GET", gov_path(EXTERNAL, "/history"), None),
            ("GET", gov_path(EXTERNAL, "/affected"), None),
            (
                "POST",
                gov_path(EXTERNAL, "/register"),
                {
                    "classification": "external",
                    "sourceType": "x",
                    "sourceReference": "y",
                    "reason": "reasons",
                },
            ),
            ("POST", gov_path(EXTERNAL, "/scan"), None),
            (
                "POST",
                gov_path(EXTERNAL, "/decision"),
                {"decision": "approved", "reason": "looks fine"},
            ),
            (
                "POST",
                gov_path(EXTERNAL, "/quarantine"),
                {"tenantId": str(t.id), "reason": "reasons"},
            ),
        ]
        for who, token in tokens.items():
            for method, tail, body in calls:
                headers = {"Authorization": f"Bearer {token}", **t.headers} if token else t.headers
                r = await http.request(  # type: ignore[attr-defined]
                    method, f"/api/v1/platform{tail}", json=body, headers=headers
                )
                assert r.status_code == 401, (who, method, tail, r.status_code)
    # ...and the tables themselves refuse writes from anybody without the platform flag
    async with owner_sessions() as s:  # schema owner, but NO platform flag
        with pytest.raises((DBAPIError, ProgrammingError)):
            await s.execute(
                text(
                    "INSERT INTO dataset_source_registrations (dataset_key, classification, source_type, source_reference, reason, registered_by) "
                    "VALUES ('x-key','external','t','r','why', gen_random_uuid())"
                )
            )


# ------------------------------------------------------------------------------- the approval flow
async def test_review_flow_register_scan_approve_records_the_authenticated_reviewer(
    make_tenant: Callable[..., Any], owner_sessions: Sessions, tmp_path: Path
) -> None:
    t: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)
    key = f"flow-{uuid.uuid4().hex[:8]}"
    sha = add_external(root, key)
    async with running_app(
        default_dataset_dir=str(root), malware_scanner_bin=standin(tmp_path, "clean")
    ) as (_, http):
        p = await platform_for(http, owner_sessions)
        async with client_for(root, t) as admin:
            row = await entry(admin, key)
            assert row["importReady"] is False and "GOVERNANCE_APPROVAL" in [
                x["code"] for x in row["problems"]
            ]
            # unregistered: an approval is refused
            r = await p.call(
                "POST", gov_path(key, "/decision"), {"decision": "approved", "reason": "looks fine"}
            )
            assert (
                r.status_code in (409, 422) and r.json()["error"]["code"] == "SOURCE_NOT_REGISTERED"
            )
            await p.ok(
                "POST",
                gov_path(key, "/register"),
                {
                    "classification": "external",
                    "sourceType": "moodle_backup",
                    "sourceReference": "backup-0123456789ab",
                    "reason": "licensed course",
                },
                201,
            )
            dup = await p.call(
                "POST",
                gov_path(key, "/register"),
                {
                    "classification": "external",
                    "sourceType": "x",
                    "sourceReference": "y",
                    "reason": "again!",
                },
            )
            assert dup.status_code == 409  # a registration is permanent
            # no server scan yet
            r = await p.call(
                "POST", gov_path(key, "/decision"), {"decision": "approved", "reason": "looks fine"}
            )
            assert r.status_code in (409, 422) and r.json()["error"]["code"] in (
                "GATES_NOT_APPROVED",
                "SCAN_REQUIRED",
            )
            scan = await p.ok("POST", gov_path(key, "/scan"), None, 200)
            assert (
                scan["status"] == "clean"
                and scan["scannerVersion"].startswith("ClamAV")
                and scan["packageSha256"] == sha
            )
            assert (await entry(admin, key))[
                "importReady"
            ] is False  # a scan alone is not an approval
            done = await p.ok(
                "POST",
                gov_path(key, "/decision"),
                {"decision": "approved", "reason": "rights and content checked"},
                201,
            )
            assert done["reviewer"] == p.email
            row = await entry(admin, key)
            assert row["importReady"] is True and row["governance"]["status"] == "approved"
            appr = row["governance"]["approval"]
            assert (
                appr["authenticated"] is True
                and appr["reviewer"] == p.email
                and appr["reason"] == "rights and content checked"
            )
            # the free-text reviewer inside review.json is not what was recorded
            assert row["governance"]["review"]["reviewer"] != appr["reviewer"]
            assert row["governance"]["serverScan"]["status"] == "clean"
            hist = await p.ok("GET", gov_path(key, "/history"))
            assert [d["decision"] for d in hist["decisions"]] == ["approved"] and hist[
                "registration"
            ]["classification"] == "external"


async def test_unavailable_or_infected_scanner_results_block_approval(
    make_tenant: Callable[..., Any], owner_sessions: Sessions, tmp_path: Path
) -> None:
    root = make_default_dir(tmp_path)
    key = f"scan-{uuid.uuid4().hex[:8]}"
    add_external(root, key)
    body = {
        "classification": "external",
        "sourceType": "moodle_backup",
        "sourceReference": "backup-0123456789ab",
        "reason": "licensed",
    }
    for label, scanner_settings, expected in (
        ("missing", {"malware_scanner_bin": str(tmp_path / "no-such-clamscan")}, "unavailable"),
        ("infected", {"malware_scanner_bin": standin(tmp_path, "infected")}, "infected"),
        (
            "clamd unreachable",
            {
                "malware_scanner": "clamd",
                "malware_clamd_host": "127.0.0.1",
                "malware_clamd_port": 1,
            },
            "unavailable",
        ),
    ):
        async with running_app(default_dataset_dir=str(root), **scanner_settings) as (
            _,
            http,
        ):
            p = await platform_for(http, owner_sessions)
            await p.call("POST", gov_path(key, "/register"), body)
            scan = await p.ok("POST", gov_path(key, "/scan"), None, 200)
            assert scan["status"] == expected, label
            assert scan["status"] != "clean"
            r = await p.call(
                "POST",
                gov_path(key, "/decision"),
                {"decision": "approved", "reason": "trying anyway"},
            )
            assert r.status_code in (409, 422), (label, r.text)
            assert not (await entry(await _admin(http, make_tenant), key))["importReady"]
    assert [d[0] for d in await decision_rows(owner_sessions, key)] == []


async def _admin(http: Any, make_tenant: Callable[..., Any]) -> Any:
    from tests.integration.test_institution_people import Client

    t: TenantData = await make_tenant()
    return Client(http, t, await access_token(http, t, "admin"))


# ------------------------------------------------------------------------------- revocation
async def test_revocation_blocks_future_and_queued_imports_and_quarantine_is_explicit_and_non_destructive(
    make_tenant: Callable[..., Any],
    owner_sessions: Sessions,
    app_sessions: Sessions,
    tmp_path: Path,
) -> None:
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    c: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)
    key = f"rev-{uuid.uuid4().hex[:8]}"
    sha = add_external(root, key)
    await grant(owner_sessions, root, key, sha)
    async with running_app(default_dataset_dir=str(root)) as (_, http):
        p = await platform_for(http, owner_sessions)
        async with client_for(root, a) as admin_a, client_for(root, b) as admin_b:
            await save(admin_a, "default", "manual")
            await save(admin_b, "default", "manual")
            started = await admin_a.call("POST", "/dataset-setup/start", {"keys": [key]})
            assert started.status_code == 202, started.text
            assert (
                await run_job(app_sessions, root, a, started.json()["data"]["items"][0])
                == "completed"
            )
            queued = await admin_b.call(
                "POST", "/dataset-setup/start", {"keys": [key]}
            )  # queued while approved
            assert queued.status_code == 202
            queued_item = queued.json()["data"]["items"][0]

            # a package that was never revoked cannot be quarantined
            r = await p.call(
                "POST", gov_path(key, "/quarantine"), {"tenantId": str(a.id), "reason": "premature"}
            )
            assert r.status_code in (409, 422) and r.json()["error"]["code"] == "NOT_REVOKED"

            revoked = await p.ok(
                "POST",
                gov_path(key, "/decision"),
                {"decision": "revoked", "reason": "licence withdrawn by rights holder"},
                201,
            )
            assert revoked["decision"] == "revoked"
            # 1. immediate: the very next catalogue read is blocked, with a readable reason
            row = await entry(admin_b, key)
            assert (
                row["importReady"] is False
                and row["governance"]["status"] == "revoked"
                and row["governance"]["revoked"] is True
            )
            assert [x["code"] for x in row["problems"]] == ["GOVERNANCE_REVOKED"]
            # 2. no new start, preview, or retry
            assert (
                await admin_b.call("POST", "/dataset-setup/start", {"keys": [key]})
            ).status_code in (409, 422)
            prev = await admin_b.ok("POST", "/dataset-setup/preview", {"keys": [key]})
            assert prev["summary"]["canStart"] is False
            # 3. the job that was queued BEFORE the revocation imports nothing
            assert await run_job(app_sessions, root, b, queued_item) == "failed"
            failed = await admin_b.ok("GET", "/dataset-setup")
            assert any(
                i["key"] == key and i["errorCode"] == "GOVERNANCE_BLOCKED" for i in failed["items"]
            ), failed["items"]
            assert await count(owner_sessions, b, "courses") == 0
            # re-approving needs a fresh authenticated decision (the revoked row is history)
            assert (await entry(admin_b, key))["importReady"] is False

    async with running_app(default_dataset_dir=str(root)) as (_, http):
        p = await platform_for(http, owner_sessions)
        # already-imported copies are identified, never silently changed
        affected = await p.ok("GET", gov_path(key, "/affected"))
        by_tenant = {x["tenantId"]: x for x in affected["copies"]}
        assert (
            str(a.id) in by_tenant
            and by_tenant[str(a.id)]["courseStatus"] == "draft"
            and by_tenant[str(a.id)]["quarantined"] is False
        )
        assert str(c.id) not in by_tenant
        assert await count(owner_sessions, a, "courses") == 1
        # explicit, authorised, per-institution quarantine: archive, never delete
        before = await count(owner_sessions, a, "course_modules")
        done = await p.ok(
            "POST",
            gov_path(key, "/quarantine"),
            {"tenantId": str(a.id), "reason": "licence withdrawn; learners must not see it"},
        )
        assert [x["from"] for x in done["quarantined"]] == ["draft"]
        assert (
            await count(owner_sessions, a, "courses") == 1
            and await count(owner_sessions, a, "course_modules") == before > 0
        )
        assert [tuple(x) for x in await q(owner_sessions, a, "SELECT status FROM courses")] == [
            ("archived",)
        ]
        again = await p.ok(
            "POST",
            gov_path(key, "/quarantine"),
            {"tenantId": str(a.id), "reason": "repeat call is harmless"},
        )
        assert again["quarantined"] == [] and again["alreadyQuarantined"] == 1
        # an institution without a copy: nothing to quarantine, and nothing leaks
        none = await p.call(
            "POST", gov_path(key, "/quarantine"), {"tenantId": str(c.id), "reason": "no copy here"}
        )
        assert none.status_code == 404
        # ---- the quarantine cannot be undone by the institution or by direct SQL
        from tests.integration.test_institution_people import Client

        course_id = (await q(owner_sessions, a, "SELECT id FROM courses"))[0][0]
        tenant_admin = Client(http, a, await access_token(http, a, "admin"))  # type: ignore[arg-type]
        for path in ("restore", "publish"):
            r = await tenant_admin.call("POST", f"/courses/{course_id}/{path}")
            assert r.status_code == 409, (path, r.text)
            assert r.json()["error"]["code"] == "COURSE_QUARANTINED", r.text
        for status in ("draft", "published"):
            with pytest.raises((DBAPIError, ProgrammingError)):
                async with owner_sessions() as s:
                    await bind_tenant(s, a.id)
                    await s.execute(
                        text("UPDATE courses SET status = :st WHERE id = :c"),
                        {"st": status, "c": course_id},
                    )
                    await s.commit()
        # the institution cannot write or erase the quarantine log either
        async with app_sessions() as s:
            await bind_tenant(s, a.id)
            with pytest.raises((DBAPIError, ProgrammingError)):
                await s.execute(
                    text(
                        "INSERT INTO dataset_quarantines (id, tenant_id, course_id, dataset_key, package_sha256, action, reason, actor_admin_id) "
                        "VALUES (gen_random_uuid(), :t, :c, :k, :h, 'released', 'x', gen_random_uuid())"
                    ),
                    {"t": a.id, "c": course_id, "k": key, "h": sha},
                )
        async with owner_sessions() as s:
            await bind_tenant(s, a.id)
            deleted = await s.execute(text("DELETE FROM dataset_quarantines"))
            await s.commit()
            assert deleted.rowcount == 0
        assert [tuple(x) for x in await q(owner_sessions, a, "SELECT status FROM courses")] == [
            ("archived",)
        ]
        # another institution sees none of it
        assert await count(owner_sessions, b, "dataset_quarantines") == 0
        # release is a platform decision with a reason; the course stays archived
        norsn = await p.call(
            "POST", gov_path(key, "/release-quarantine"), {"tenantId": str(a.id), "reason": ""}
        )
        assert norsn.status_code in (400, 422)
        # the platform console reads the quarantine log: grouped per copy, with who/why/when, read-only
        listing = await p.ok("GET", "/dataset-governance/quarantines")
        mine = [c for c in listing["copies"] if c["tenantId"] == str(a.id)]
        assert len(mine) == 1 and mine[0]["state"] == "quarantined" and mine[0]["courseId"]
        assert mine[0]["latest"]["actor"] == p.email and mine[0]["latest"]["at"]
        assert "licence withdrawn" in mine[0]["latest"]["reason"]
        assert [h["action"] for h in mine[0]["history"]] == ["quarantined"]
        assert mine[0]["datasetKey"] == key and mine[0]["courseStatus"] == "archived"
        assert listing["quarantined"] >= 1
        # tenant staff and anonymous callers cannot read it
        for headers in (
            {"Authorization": f"Bearer {await access_token(http, a, 'admin')}"},
            {},
        ):
            denied = await http.get(
                "/api/v1/platform/dataset-governance/quarantines", headers=headers
            )
            assert denied.status_code in (401, 403), denied.status_code
        rel = await p.ok(
            "POST",
            gov_path(key, "/release-quarantine"),
            {"tenantId": str(a.id), "reason": "rights holder reinstated the licence"},
        )
        assert len(rel["released"]) == 1
        assert [tuple(x) for x in await q(owner_sessions, a, "SELECT status FROM courses")] == [
            ("archived",)
        ]
        after = await p.ok("GET", "/dataset-governance/quarantines")
        released = [c for c in after["copies"] if c["tenantId"] == str(a.id)][0]
        assert released["state"] == "released" and released["courseStatus"] == "archived"
        assert [h["action"] for h in released["history"]] == ["quarantined", "released"]
        assert released["latest"]["reason"] == "rights holder reinstated the licence"
        back = await tenant_admin.call("POST", f"/courses/{course_id}/restore")
        assert back.status_code == 200, back.text
        # the platform audit trail carries who and why
        async with owner_sessions() as s:
            await bind_platform(s)
            actions = [
                r[0]
                for r in (
                    await s.execute(
                        text(
                            "SELECT action FROM platform_audit_events WHERE metadata->>'key' = :k ORDER BY occurred_at"
                        ),
                        {"k": key},
                    )
                ).all()
            ]
        assert "platform.dataset_governance.quarantined" in actions


# ------------------------------------------------------------------------------- append-only history
async def test_decision_history_cannot_be_edited_or_deleted_by_anyone(
    owner_sessions: Sessions, app_sessions: Sessions, owner_engine: AsyncEngine, tmp_path: Path
) -> None:
    root = make_default_dir(tmp_path)
    key = f"hist-{uuid.uuid4().hex[:8]}"
    sha = add_external(root, key)
    await grant(owner_sessions, root, key, sha)
    for stmt in (
        "UPDATE dataset_review_decisions SET reason='rewritten' WHERE dataset_key=:k",
        "DELETE FROM dataset_review_decisions WHERE dataset_key=:k",
        "UPDATE dataset_scan_records SET status='clean' WHERE dataset_key=:k",
        "DELETE FROM dataset_source_registrations WHERE dataset_key=:k",
    ):
        async with owner_sessions() as s:  # even the schema owner, even with the platform flag
            await bind_platform(s)
            # no UPDATE/DELETE policy exists: forced RLS matches no row (the append-only trigger backs it up)
            try:
                changed = (await s.execute(text(stmt), {"k": key})).rowcount  # type: ignore[attr-defined]
            except (DBAPIError, ProgrammingError):
                changed = 0
            assert changed == 0, stmt
            await s.rollback()
    async with owner_sessions() as s:
        await bind_platform(s)
        with pytest.raises((DBAPIError, ProgrammingError)):
            await s.execute(text("TRUNCATE dataset_review_decisions"))
    async with (
        app_sessions() as s
    ):  # runtime role: can read, cannot write without the platform flag
        assert (
            await s.execute(
                text("SELECT count(*) FROM dataset_review_decisions WHERE dataset_key=:k"),
                {"k": key},
            )
        ).scalar_one() == 1
        with pytest.raises((DBAPIError, ProgrammingError)):
            await s.execute(text("UPDATE dataset_review_decisions SET reason='x'"))
    async with app_sessions() as s:
        with pytest.raises((DBAPIError, ProgrammingError)):
            await s.execute(
                text(
                    "INSERT INTO dataset_review_decisions (dataset_key, package_sha256, review_sha256, decision, reason, scan_record_id, reviewer_id, reviewer_email) "
                    "VALUES (:k, :s, :s, 'approved', 'forged', gen_random_uuid(), gen_random_uuid(), 'x@y.z')"
                ),
                {"k": key, "s": sha},
            )
    assert [r[0] for r in await decision_rows(owner_sessions, key)] == ["approved"]


async def test_a_native_package_is_unaffected_by_any_of_this(
    make_tenant: Callable[..., Any],
    owner_sessions: Sessions,
    app_sessions: Sessions,
    tmp_path: Path,
) -> None:
    t: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)
    async with client_for(root, t) as admin:
        native = await entry(admin, KEY)
        assert native["importReady"] is True and native["governance"]["required"] is False
        await save(admin, "default", "manual")
        started = await admin.call("POST", "/dataset-setup/start", {"keys": [KEY]})
        assert started.status_code == 202
        assert (
            await run_job(app_sessions, root, t, started.json()["data"]["items"][0]) == "completed"
        )
    assert await count(owner_sessions, t, "courses") == 1


# ------------------------------------------------------------------------------- strict classification
async def test_strict_mode_native_pins_and_external_approval_through_the_real_api(
    make_tenant: Callable[..., Any],
    owner_sessions: Sessions,
    app_sessions: Sessions,
    tmp_path: Path,
) -> None:
    import hashlib

    from tests.integration.governance_helpers import platform_admin_id
    from tests.integration.test_institution_people import Client

    t: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)  # native, marker-free package under KEY
    native_sha = hashlib.sha256(next((root / KEY / "dist").glob("*.zip")).read_bytes()).hexdigest()
    ext_ok = f"ext-ok-{uuid.uuid4().hex[:6]}"
    ext_no = f"ext-no-{uuid.uuid4().hex[:6]}"
    sha_ok = add_external(root, ext_ok)
    add_external(root, ext_no, approved=False)
    await grant(owner_sessions, root, ext_ok, sha_ok)
    overrides = {"default_dataset_dir": str(root), "dataset_classification_strict": True}

    async def client(http: Any) -> Client:
        return Client(http, t, await access_token(http, t, "admin"))

    async with running_app(**overrides) as (_, http):
        admin = await client(http)
        # 1. strict, unpinned native: blocked as UNCLASSIFIED and cannot start
        row = await entry(admin, KEY)
        assert row["importReady"] is False
        assert [p["code"] for p in row["problems"]] == ["GOVERNANCE_UNCLASSIFIED"]
        await save(admin, "default", "manual")
        refused = await admin.call("POST", "/dataset-setup/start", {"keys": [KEY]})
        assert refused.status_code in (409, 422), refused.text
        assert await count(owner_sessions, t, "content_imports") == 0
        # 2. external: approved one stays importable, unapproved one stays blocked (strict changes neither)
        assert (await entry(admin, ext_ok))["importReady"] is True
        assert (await entry(admin, ext_no))["importReady"] is False

    # 3. an operator pins the native package by SHA-256 (trusted store, platform actor only)
    admin_id = await platform_admin_id(owner_sessions)
    async with owner_sessions() as s:
        await bind_platform(s)
        await s.execute(
            text(
                "INSERT INTO dataset_source_registrations (dataset_key, classification, package_sha256, reason, registered_by) "
                "VALUES (:k, 'native', :h, 'baseline pin', :a)"
            ),
            {"k": KEY, "h": native_sha, "a": admin_id},
        )
        await s.commit()
    async with running_app(**overrides) as (_, http):
        admin = await client(http)
        assert (await entry(admin, KEY))["importReady"] is True
        started = await admin.call("POST", "/dataset-setup/start", {"keys": [KEY]})
        assert started.status_code == 202, started.text
        assert (
            await run_job(app_sessions, root, t, started.json()["data"]["items"][0]) == "completed"
        )
    # 4. the pin is per package version: a different package under the same key is unclassified again
    other = make_default_dir(tmp_path / "v2", document=None)
    changed = other / KEY / "dist"
    from tests.integration.test_lms_import_validation import manifest as _manifest
    from tests.integration.test_lms_import_validation import package as _package

    data = _package(_manifest(code="NEW101", title="Changed Native"))
    new_name = "native-changed-v1.zip"
    for old in changed.glob("*"):
        old.unlink()
    (changed / new_name).write_bytes(data)
    (changed / f"{new_name}.sha256").write_text(
        f"{hashlib.sha256(data).hexdigest()}  {new_name}\n", encoding="ascii"
    )
    async with running_app(default_dataset_dir=str(other), dataset_classification_strict=True) as (
        _,
        http,
    ):
        admin = await client(http)
        moved = await entry(admin, KEY)
        assert moved["importReady"] is False
        assert [p["code"] for p in moved["problems"]] == ["GOVERNANCE_UNCLASSIFIED"]
