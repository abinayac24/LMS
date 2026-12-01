"""Phase 2 step 2: package validation and extraction pipeline. Written, NOT yet run.

``run_validation`` is exercised directly through ``JobAuthorization`` (the same objects the ARQ job
builds); packages are uploaded through the real API first.
"""

import io
import json
import uuid
import zipfile
from collections.abc import Callable
from typing import Any

import pytest
from app.authz.permissions import P
from app.core.storage import get_storage
from app.db.tenant_context import bind_tenant
from app.modules.lms.services import import_packages as packages
from app.modules.lms.services import import_validation as validation
from app.modules.lms.services.job_context import JobAuthorization
from app.modules.lms.services.zip_reader import ZipLimits
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.integration.conftest import TenantData, make_settings
from tests.integration.test_institution_people import admin_of
from tests.integration.test_lms_import_packages import storage, upload

pytestmark = pytest.mark.integration

PDF = b"%PDF-1.4\n" + b"0" * 200


def manifest(**overrides: Any) -> dict[str, Any]:
    course: dict[str, Any] = {
        "code": "CS101",
        "title": "Intro to Programming",
        "modules": [
            {
                "key": "m1",
                "title": "Basics",
                "sections": [
                    {
                        "key": "s1",
                        "title": "Getting started",
                        "lessons": [
                            {
                                "key": "l2",
                                "title": "Reading",
                                "type": "document",
                                "resources": [
                                    {
                                        "kind": "file",
                                        "path": "files/guide.pdf",
                                        "title": "Guide",
                                        "primary": True,
                                    },
                                    {"kind": "link", "url": "https://example.com", "title": "More"},
                                ],
                            }
                        ],
                    }
                ],
                "lessons": [
                    {
                        "key": "l1",
                        "title": "Welcome",
                        "type": "text",
                        "bodyFile": "lessons/welcome.md",
                    }
                ],
            }
        ],
    }
    course.update(overrides)
    return {"format": "agnohire-course-package", "formatVersion": "1.0", "course": course}


def package(document: dict[str, Any] | None = None, extra: dict[str, bytes] | None = None) -> bytes:
    document = document or manifest()
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("manifest.json", json.dumps(document))
        archive.writestr("lessons/welcome.md", "# Welcome\n")
        archive.writestr("files/guide.pdf", PDF)
        for name, data in (extra or {}).items():
            archive.writestr(name, data)
    return buffer.getvalue()


async def upload_package(admin: Any, data: bytes) -> uuid.UUID:
    r = await upload(admin, data)
    assert r.status_code == 201, r.text
    return uuid.UUID(r.json()["data"]["id"])


async def start_job(
    sessions: async_sessionmaker[AsyncSession], t: TenantData, user: str = "admin"
) -> tuple[JobAuthorization, AsyncSession]:
    session = sessions()
    job = await JobAuthorization.start(
        session,
        make_settings(),
        tenant_id=t.id,
        user_id=t.people[user].user_id,
        permissions=[P.COURSE_CREATE],
    )
    return job, session


async def row_of(
    owner_sessions: async_sessionmaker[AsyncSession], t: TenantData, pkg: uuid.UUID
) -> Any:
    async with owner_sessions() as s:
        await bind_tenant(s, t.id)
        return (
            await s.execute(
                text(
                    "SELECT status, error_code, report, manifest_sha256 "
                    "FROM content_imports WHERE id = :i"
                ),
                {"i": pkg},
            )
        ).one()


def staged(t: TenantData, pkg: uuid.UUID, path: str) -> str:
    return validation.staged_key(t.id, pkg, path)


async def test_valid_package_becomes_ready_and_is_staged(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    pkg = await upload_package(await admin_of(api, t), package())
    job, session = await start_job(app_sessions, t)
    async with session:
        result = await validation.run_validation(
            job, get_storage(make_settings()), pkg, ZipLimits()
        )
    assert result is not None and result.status == "ready"
    status, code, report, digest = await row_of(owner_sessions, t, pkg)
    assert status == "ready" and code is None and len(digest) == 64
    assert report["counts"] == {
        "modules": 1,
        "sections": 1,
        "lessons": 2,
        "fileResources": 1,
        "linkResources": 1,
    }
    assert await storage().get(staged(t, pkg, "files/guide.pdf")) == PDF
    assert await storage().exists(staged(t, pkg, "manifest.json"))
    assert await storage().exists(packages.package_key(t.id, pkg))  # the upload is untouched
    async with owner_sessions() as s:
        await bind_tenant(s, t.id)
        # nothing was created in the course tables, and course files are untouched
        for table in ("courses", "course_modules", "course_lessons", "content_files"):
            assert (await s.execute(text(f"SELECT count(*) FROM {table}"))).scalar_one() == 0  # noqa: S608
        actions = [
            r[0]
            for r in (
                await s.execute(text("SELECT action FROM audit_events WHERE action LIKE 'lms.%'"))
            )
        ]
        assert sorted(actions) == ["lms.import_package.uploaded", "lms.import_package.validated"]


async def test_invalid_packages_fail_with_structured_issues_and_leave_no_staging(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    cases: dict[str, tuple[bytes, str, str]] = {}

    bad = manifest()
    bad["course"]["tenantId"] = str(uuid.uuid4())
    cases["forbidden"] = (package(bad), "MANIFEST_INVALID", "FORBIDDEN_FIELD")

    cases["traversal"] = (
        package(extra={"../evil.txt": b"x"}),
        "PACKAGE_INVALID",
        "ENTRY_PATH_TRAVERSAL",
    )
    cases["unreferenced"] = (
        package(extra={"extra.txt": b"x"}),
        "PACKAGE_INVALID",
        "UNREFERENCED_ENTRY",
    )

    wrong_magic = io.BytesIO()
    with zipfile.ZipFile(wrong_magic, "w") as archive:
        archive.writestr("manifest.json", json.dumps(manifest()))
        archive.writestr("lessons/welcome.md", "# Welcome\n")
        archive.writestr("files/guide.pdf", b"this is not a pdf")
    cases["magic"] = (wrong_magic.getvalue(), "FILE_CONTENT_MISMATCH", "FILE_CONTENT_MISMATCH")

    no_manifest = io.BytesIO()
    with zipfile.ZipFile(no_manifest, "w") as archive:
        archive.writestr("lessons/welcome.md", "# Welcome\n")
    cases["no_manifest"] = (no_manifest.getvalue(), "PACKAGE_INVALID", "MANIFEST_MISSING")

    for name, (data, expected_code, expected_issue) in cases.items():
        pkg = await upload_package(admin, data)
        job, session = await start_job(app_sessions, t)
        async with session:
            assert (
                await validation.run_validation(job, get_storage(make_settings()), pkg, ZipLimits())
                is None
            )
        status, code, report, _ = await row_of(owner_sessions, t, pkg)
        assert (status, code) == ("failed", expected_code), name
        assert expected_issue in {e["code"] for e in report["errors"]}, name
        # whatever was staged is gone, and the uploaded package itself is kept
        for path in ("manifest.json", "files/guide.pdf", "lessons/welcome.md"):
            assert not await storage().exists(staged(t, pkg, path)), (name, path)
        assert await storage().exists(packages.package_key(t.id, pkg))


async def test_duplicate_job_does_nothing_and_is_idempotent(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    pkg = await upload_package(await admin_of(api, t), package())
    for _ in range(2):
        job, session = await start_job(app_sessions, t)
        async with session:
            await validation.run_validation(job, get_storage(make_settings()), pkg, ZipLimits())
    assert (await row_of(owner_sessions, t, pkg))[0] == "ready"
    async with owner_sessions() as s:
        await bind_tenant(s, t.id)
        count = (
            await s.execute(
                text(
                    "SELECT count(*) FROM audit_events WHERE action = 'lms.import_package.validated'"
                )
            )
        ).scalar_one()
        assert count == 1  # the second run found nothing to do


async def test_a_fresh_validating_claim_blocks_a_second_worker(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    pkg = await upload_package(await admin_of(api, t), package())
    async with owner_sessions() as s:
        await bind_tenant(s, t.id)
        await s.execute(
            text("UPDATE content_imports SET status = 'validating' WHERE id = :i"), {"i": pkg}
        )
        await s.commit()
    job, session = await start_job(app_sessions, t)
    async with session:
        assert (
            await validation.run_validation(job, get_storage(make_settings()), pkg, ZipLimits())
            is None
        )
    assert (await row_of(owner_sessions, t, pkg))[0] == "validating"  # untouched
    # a claim without a heartbeat for longer than the stale window may be taken over
    async with owner_sessions() as s:
        await bind_tenant(s, t.id)
        await s.execute(
            text("ALTER TABLE content_imports DISABLE TRIGGER trg_content_imports_updated_at")
        )
        await s.execute(
            text(
                "UPDATE content_imports SET updated_at = now() - interval '2 hours' WHERE id = :i"
            ),
            {"i": pkg},
        )
        await s.execute(
            text("ALTER TABLE content_imports ENABLE TRIGGER trg_content_imports_updated_at")
        )
        await s.commit()
    job, session = await start_job(app_sessions, t)
    async with session:
        result = await validation.run_validation(
            job, get_storage(make_settings()), pkg, ZipLimits()
        )
    assert result is not None and result.status == "ready"


async def test_another_user_cannot_validate_someone_elses_package(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    pkg = await upload_package(await admin_of(api, t), package())
    session = app_sessions()
    async with session:
        other = await JobAuthorization.start(
            session, make_settings(), tenant_id=t.id, user_id=t.people["faculty"].user_id
        )
        assert (
            await validation.run_validation(other, get_storage(make_settings()), pkg, ZipLimits())
            is None
        )
    assert (await row_of(owner_sessions, t, pkg))[0] == "uploaded"


async def test_revoked_permission_during_extraction_stops_the_job_and_cleans_staging(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    t: TenantData = await make_tenant()
    pkg = await upload_package(await admin_of(api, t), package())
    job, session = await start_job(app_sessions, t)
    original = JobAuthorization.revalidate
    calls = {"n": 0}

    async def revoking(self: JobAuthorization) -> Any:
        calls["n"] += 1
        if calls["n"] == 3:  # start-of-run check, first chunk ok, then the role disappears
            async with owner_sessions() as s:
                await bind_tenant(s, t.id)
                await s.execute(
                    text("DELETE FROM user_roles WHERE user_id = :u"),
                    {"u": t.people["admin"].user_id},
                )
                await s.commit()
        return await original(self)

    monkeypatch.setattr(JobAuthorization, "revalidate", revoking)
    async with session:
        result = await validation.run_validation(
            job, get_storage(make_settings()), pkg, ZipLimits(), chunk_files=1
        )
    assert result is None
    status, code, _, _ = await row_of(owner_sessions, t, pkg)
    assert (status, code) == ("failed", "AUTHORIZATION_LOST")
    for path in ("manifest.json", "files/guide.pdf", "lessons/welcome.md"):
        assert not await storage().exists(staged(t, pkg, path))


async def test_size_limits_fail_extraction_and_clean_up(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    pkg = await upload_package(await admin_of(api, t), package())
    job, session = await start_job(app_sessions, t)
    async with session:
        assert (
            await validation.run_validation(
                job, get_storage(make_settings()), pkg, ZipLimits(max_total_bytes=100)
            )
            is None
        )
    status, code, _, _ = await row_of(owner_sessions, t, pkg)
    assert status == "failed" and code in {"TOTAL_TOO_LARGE", "PACKAGE_INVALID"}
    assert not await storage().exists(staged(t, pkg, "files/guide.pdf"))


async def test_validate_route_is_owner_only_idempotent_and_enforces_state(
    api: Any, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    other: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    pkg = str(await upload_package(admin, package()))
    first = await admin.call("POST", f"/import-packages/{pkg}/validate")
    again = await admin.call("POST", f"/import-packages/{pkg}/validate")
    assert first.status_code == again.status_code == 202
    assert (
        await (await admin_of(api, other)).call("POST", f"/import-packages/{pkg}/validate")
    ).status_code == 404
