"""Phase 2 step 1: import package staging (upload before any course exists)."""

import io
import uuid
import zipfile
from collections.abc import Callable
from typing import Any

import pytest
from app.core.errors import ForbiddenError, NotFoundError
from app.core.storage import get_storage
from app.db.tenant_context import bind_tenant
from app.modules.lms.services import import_packages as svc
from app.modules.lms.services import job_context
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.integration.conftest import TenantData, access_token, make_settings, running_app
from tests.integration.test_institution_people import Client, admin_of, make_staff

pytestmark = pytest.mark.integration


def make_zip(entries: int = 2) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for i in range(entries):
            archive.writestr(f"lesson-{i}.md", f"# Lesson {i}\n")
    return buffer.getvalue()


async def upload(client: Client, data: bytes, filename: str = "course.zip") -> Any:
    return await client.api.post(
        "/api/v1/import-packages",
        params={"filename": filename},
        content=data,
        headers={
            **client.tenant.headers,
            "Authorization": f"Bearer {client.token}",
            "Content-Type": "application/zip",
        },
    )


def storage() -> Any:
    return get_storage(make_settings())


async def test_upload_stores_package_under_tenant_prefix_without_a_course(
    api: Any, make_tenant: Callable[..., Any], owner_sessions: async_sessionmaker[AsyncSession]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    data = make_zip()
    r = await upload(admin, data)
    assert r.status_code == 201, r.text
    body = r.json()["data"]
    assert body["status"] == "uploaded" and body["sizeBytes"] == len(data)
    assert body["kind"] == "course_package" and body["filename"] == "course.zip"

    key = f"tenants/{t.id}/lms/imports/{body['id']}/package.zip"
    assert await storage().exists(key)
    assert await storage().get(key) == data
    async with owner_sessions() as s:
        await bind_tenant(s, t.id)
        row = (
            await s.execute(
                text("SELECT storage_key, sha256, status FROM content_imports WHERE id = :i"),
                {"i": uuid.UUID(body["id"])},
            )
        ).one()
        assert row[0] == key and row[1] == body["sha256"] and row[2] == "uploaded"
        # staged apart from course files and without any course
        assert (await s.execute(text("SELECT count(*) FROM content_files"))).scalar_one() == 0
        assert (await s.execute(text("SELECT count(*) FROM courses"))).scalar_one() == 0
        audit_rows = (
            await s.execute(
                text("SELECT action FROM audit_events WHERE action = 'lms.import_package.uploaded'")
            )
        ).all()
        assert len(audit_rows) == 1


async def test_bad_packages_are_rejected_and_leave_no_bytes(
    api: Any, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)

    r = await upload(admin, make_zip(), "course.txt")
    assert r.status_code == 422 and r.json()["error"]["code"] == "PACKAGE_TYPE_NOT_ALLOWED"
    r = await upload(admin, b"this is not a zip", "course.zip")
    assert r.status_code == 422 and r.json()["error"]["code"] == "PACKAGE_NOT_ZIP"
    r = await upload(admin, b"", "course.zip")
    assert r.status_code == 422 and r.json()["error"]["code"] == "PACKAGE_EMPTY"

    listed = (await admin.get("/import-packages")).json()["data"]
    assert {p["errorCode"] for p in listed} == {"PACKAGE_NOT_ZIP", "PACKAGE_EMPTY"}
    assert all(p["status"] == "failed" for p in listed)
    for p in listed:
        assert not await storage().exists(f"tenants/{t.id}/lms/imports/{p['id']}/package.zip")


async def test_size_limit_is_enforced_up_front_and_while_streaming(
    make_tenant: Callable[..., Any],
) -> None:
    t: TenantData = await make_tenant()
    big = b"PK" + bytes([3, 4]) + bytes(1024 * 1024)  # just over the 1 MB limit configured below
    async with running_app(import_max_package_mb=1) as (_, client):
        admin = await admin_of(client, t)
        # declared Content-Length: refused before anything is stored or registered
        r = await upload(admin, big)
        assert r.status_code == 422 and r.json()["error"]["code"] == "PACKAGE_TOO_LARGE"
        assert (await admin.get("/import-packages")).json()["data"] == []

        # no Content-Length (chunked): the limit is enforced while streaming, the bytes are
        # dropped and the row is kept as failed
        async def chunks() -> Any:
            for i in range(0, len(big), 64 * 1024):
                yield big[i : i + 64 * 1024]

        r = await upload(admin, chunks())  # type: ignore[arg-type]
        assert r.status_code == 422 and r.json()["error"]["code"] == "PACKAGE_TOO_LARGE"
        listed = (await admin.get("/import-packages")).json()["data"]
        assert [p["status"] for p in listed] == ["failed"]
        assert not await storage().exists(
            f"tenants/{t.id}/lms/imports/{listed[0]['id']}/package.zip"
        )


async def test_only_the_owner_sees_a_package_and_tenants_are_isolated(
    api: Any, make_tenant: Callable[..., Any]
) -> None:
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    admin_a = await admin_of(api, a)
    admin_b = await admin_of(api, b)
    other_a = await make_staff(admin_a, "academic_admin")  # also holds course.create
    pkg = (await upload(admin_a, make_zip())).json()["data"]["id"]

    assert (await admin_a.get(f"/import-packages/{pkg}")).status_code == 200
    for stranger in (admin_b, other_a):
        assert (await stranger.get(f"/import-packages/{pkg}")).status_code == 404
        assert (await stranger.call("DELETE", f"/import-packages/{pkg}")).status_code == 404
        assert (await stranger.get("/import-packages")).json()["data"] == []
    # the package was not touched by the refused deletes
    assert await storage().exists(f"tenants/{a.id}/lms/imports/{pkg}/package.zip")


async def test_students_cannot_upload(api: Any, make_tenant: Callable[..., Any]) -> None:
    t: TenantData = await make_tenant()
    student = Client(api, t, await access_token(api, t, "student"))
    r = await upload(student, make_zip())
    assert r.status_code == 403


async def test_delete_removes_object_and_hides_the_package(
    api: Any, make_tenant: Callable[..., Any], owner_sessions: async_sessionmaker[AsyncSession]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    pkg = (await upload(admin, make_zip())).json()["data"]["id"]
    key = f"tenants/{t.id}/lms/imports/{pkg}/package.zip"
    assert (await admin.call("DELETE", f"/import-packages/{pkg}")).status_code == 204
    assert not await storage().exists(key)
    assert (await admin.get(f"/import-packages/{pkg}")).status_code == 404
    async with owner_sessions() as s:
        await bind_tenant(s, t.id)
        status = (
            await s.execute(
                text("SELECT status FROM content_imports WHERE id = :i"), {"i": uuid.UUID(pkg)}
            )
        ).scalar_one()
        assert status == "deleted"


async def test_database_rls_and_grants(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
) -> None:
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    pkg = (await upload(await admin_of(api, a), make_zip())).json()["data"]["id"]
    async with app_sessions() as s:  # runtime role, no tenant bound: sees nothing
        assert (await s.execute(text("SELECT count(*) FROM content_imports"))).scalar_one() == 0
    async with app_sessions() as s:  # another tenant bound: sees nothing
        await bind_tenant(s, b.id)
        assert (await s.execute(text("SELECT count(*) FROM content_imports"))).scalar_one() == 0
    async with app_sessions() as s:  # no DELETE grant even for the owning tenant
        await bind_tenant(s, a.id)
        with pytest.raises(DBAPIError):
            await s.execute(
                text("DELETE FROM content_imports WHERE id = :i"), {"i": uuid.UUID(pkg)}
            )


async def test_worker_reads_the_package_through_a_job_context(
    api: Any, make_tenant: Callable[..., Any], app_sessions: async_sessionmaker[AsyncSession]
) -> None:
    t: TenantData = await make_tenant()
    data = make_zip(5)
    pkg = uuid.UUID((await upload(await admin_of(api, t), data)).json()["data"]["id"])
    settings = make_settings()
    async with app_sessions() as session:  # a separate session/process view, as a worker has
        job = await job_context.JobAuthorization.start(
            session,
            settings,
            tenant_id=t.id,
            user_id=t.people["admin"].user_id,
            permissions=["course.create"],
        )
        row = await svc.load_package(job.ctx, pkg)
        assert await svc.package_available(get_storage(settings), row)
        received = b"".join([c async for c in svc.iter_package(get_storage(settings), row)])
        assert received == data
        # another user's job context cannot see it
    async with app_sessions() as session:
        other = await job_context.JobAuthorization.start(
            session, settings, tenant_id=t.id, user_id=t.people["faculty"].user_id
        )
        with pytest.raises(NotFoundError):
            await svc.load_package(other.ctx, pkg)
    # another tenant's user is rejected before anything is read
    t2: TenantData = await make_tenant()
    async with app_sessions() as session:
        with pytest.raises(ForbiddenError):
            await job_context.JobAuthorization.start(
                session, settings, tenant_id=t.id, user_id=t2.people["admin"].user_id
            )


async def test_stale_uploading_rows_are_purged(
    api: Any, make_tenant: Callable[..., Any], owner_sessions: async_sessionmaker[AsyncSession]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    stale_id = uuid.uuid4()
    key = f"tenants/{t.id}/lms/imports/{stale_id}/package.zip"
    await storage().put(key, b"partial")
    async with owner_sessions() as s:
        await bind_tenant(s, t.id)
        await s.execute(
            text(
                "INSERT INTO content_imports (id, tenant_id, status, storage_key, "
                "original_filename, created_by, created_at) VALUES (:i, :t, 'uploading', :k, "
                "'old.zip', :u, now() - interval '3 days')"
            ),
            {"i": stale_id, "t": t.id, "k": key, "u": t.people["admin"].user_id},
        )
        await s.commit()
    assert (await upload(admin, make_zip())).status_code == 201  # begin_package purges first
    assert not await storage().exists(key)
    async with owner_sessions() as s:
        await bind_tenant(s, t.id)
        row = (
            await s.execute(
                text("SELECT status, error_code FROM content_imports WHERE id = :i"),
                {"i": stale_id},
            )
        ).one()
        assert tuple(row) == ("failed", "UPLOAD_ABANDONED")
