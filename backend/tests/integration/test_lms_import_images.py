"""Images inside lesson Markdown: validation, import, and secure display.

A package lists an image as a file resource of the lesson and references it from the lesson body
(`![alt](relative/path.png)`). The importer rewrites the reference to `lms-file:<file id>`; learners
and staff get the bytes only through the existing signed-URL endpoints (re-authorised on every use).
"""

import io
import json
import re
import uuid
import zipfile
from collections.abc import Callable
from typing import Any

import pytest
from app.core.storage import get_storage
from app.modules.lms.services import import_validation as validation
from app.modules.lms.services.zip_reader import ZipLimits
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.integration.conftest import TenantData, access_token, make_settings
from tests.integration.test_institution_people import Client, admin_of
from tests.integration.test_lms_import_course import do_import, q, ready_package
from tests.integration.test_lms_import_validation import (
    PDF,
    manifest,
    row_of,
    start_job,
    upload_package,
)
from tests.integration.test_lms_learning import enrol_seeded_student

pytestmark = pytest.mark.integration

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
GIF = b"GIF89a" + b"\x00" * 32
IMG = {"kind": "file", "path": "files/img/pic.png", "title": "Diagram"}


def doc(body: str | None = None, inline: bool = False, resources: list[Any] | None = None) -> Any:
    d = manifest()
    lesson = d["course"]["modules"][0]["lessons"][0]
    lesson["resources"] = [IMG] if resources is None else resources
    if inline:
        lesson.pop("bodyFile")
        lesson["bodyMarkdown"] = body or ""
    return d


def build(document: Any, body: str, extra: dict[str, bytes] | None = None) -> bytes:
    """Package whose l1 body file is lessons/m1/welcome.md (so ``../../files/..`` is the way out)."""
    lesson = document["course"]["modules"][0]["lessons"][0]
    uses_file = "bodyFile" in lesson
    if uses_file:
        lesson["bodyFile"] = "lessons/m1/welcome.md"
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest.json", json.dumps(document))
        if uses_file:
            z.writestr("lessons/m1/welcome.md", body)
        z.writestr("files/guide.pdf", PDF)
        for name, data in (extra if extra is not None else {"files/img/pic.png": PNG}).items():
            z.writestr(name, data)
    return out.getvalue()


async def validate(
    api: Any,
    t: TenantData,
    sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
    data: bytes,
) -> tuple[str, str | None, set[str], uuid.UUID]:
    pkg = await upload_package(await admin_of(api, t), data)
    job, session = await start_job(sessions, t)
    async with session:
        await validation.run_validation(job, get_storage(make_settings()), pkg, ZipLimits())
    status, code, report, _ = await row_of(owner_sessions, t, pkg)
    return status, code, {e["code"] for e in (report or {}).get("errors", [])}, pkg


# ----------------------------------------------------------------------------- validation
@pytest.mark.parametrize(
    ("name", "body", "expected"),
    [
        ("external", "![x](https://example.com/a.png)", "IMAGE_EXTERNAL_NOT_ALLOWED"),
        ("data-uri", "![x](data:image/png;base64,AAAA)", "IMAGE_EXTERNAL_NOT_ALLOWED"),
        ("traversal", "![x](../../../../etc/a.png)", "IMAGE_PATH_OUTSIDE_PACKAGE"),
        ("absolute", "![x](/files/img/pic.png)", "IMAGE_PATH_INVALID"),
        ("svg", "![x](../../files/img/pic.svg)", "IMAGE_TYPE_NOT_ALLOWED"),
        ("pdf-as-image", "![x](../../files/guide.pdf)", "IMAGE_TYPE_NOT_ALLOWED"),
        ("not-declared", "![x](../../files/img/other.png)", "IMAGE_NOT_DECLARED"),
        ("missing-entry", "![x](../../files/img/pic.png)", "MISSING_FILE"),
    ],
)
async def test_unsafe_or_undeclared_image_references_fail_validation(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
    name: str,
    body: str,
    expected: str,
) -> None:
    t: TenantData = await make_tenant()
    extra: dict[str, bytes] = {"files/img/pic.png": PNG}
    resources: list[Any] = [IMG]
    if name == "missing-entry":
        extra = {}  # declared and referenced, but the file is not in the ZIP
    if name == "not-declared":
        # other.png exists and is used by ANOTHER lesson, so it is not an orphan: only the
        # embedding lesson's declaration is missing
        extra["files/img/other.png"] = PNG
        d = doc(resources=resources)
        d["course"]["modules"][0]["sections"][0]["lessons"][0]["resources"].append(
            {"kind": "file", "path": "files/img/other.png", "title": "Other"}
        )
        data = build(d, body, extra)
    else:
        data = build(doc(resources=resources), body, extra)
    status, code, issues, pkg = await validate(api, t, app_sessions, owner_sessions, data)
    assert status == "failed", (name, code, issues)
    assert expected in issues or code == expected, (name, code, issues)
    # nothing was created and nothing stays staged
    assert await q(owner_sessions, t, "SELECT id FROM courses") == []
    assert await q(owner_sessions, t, "SELECT id FROM content_files") == []


async def test_image_references_in_inline_markdown_are_checked_too(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    for body, expected in (
        ("![x](https://example.com/a.png)", "IMAGE_EXTERNAL_NOT_ALLOWED"),
        ("![x](files/img/missing.png)", "IMAGE_NOT_DECLARED"),
    ):
        data = build(doc(body, inline=True), "")
        status, code, issues, _ = await validate(api, t, app_sessions, owner_sessions, data)
        assert status == "failed" and expected in issues, (body, issues)
    # a declared image in inline Markdown (relative to the package root) is fine
    ok = build(doc("Look: ![Diagram](files/img/pic.png)", inline=True), "")
    status, _, issues, _ = await validate(api, t, app_sessions, owner_sessions, ok)
    assert status == "ready", issues


async def test_images_inside_code_are_not_treated_as_references(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    body = (
        "Use `![x](https://example.com/a.png)` like so:\n\n```\n![y](../../etc/passwd.png)\n```\n"
    )
    data = build(doc(resources=[]), body, {})
    status, _, issues, _ = await validate(api, t, app_sessions, owner_sessions, data)
    assert status == "ready", issues


async def test_a_package_without_images_is_unchanged(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    """The existing layout (no image references, no image files) still imports byte-for-byte."""
    t: TenantData = await make_tenant()
    pkg = await ready_package(api, t, app_sessions)
    result = await do_import(app_sessions, t, pkg)
    assert result is not None and result.status == "completed"
    bodies = await q(owner_sessions, t, "SELECT body_markdown FROM course_lesson_revisions")
    assert all("lms-file:" not in (b[0] or "") for b in bodies)


# ----------------------------------------------------------------------------- import + display
async def import_image_course(
    api: Any,
    t: TenantData,
    sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
    extra: dict[str, bytes] | None = None,
    body: str | None = None,
) -> uuid.UUID:
    body = (
        body or '# Welcome\n\nThe stack:\n\n![A stack diagram](../../files/img/pic.png "Stack")\n'
    )
    data = build(doc(), body, extra)
    pkg = await upload_package(await admin_of(api, t), data)
    job, session = await start_job(sessions, t)
    async with session:
        assert (
            await validation.run_validation(job, get_storage(make_settings()), pkg, ZipLimits())
        ) is not None
    result = await do_import(sessions, t, pkg)
    assert result is not None and result.status == "completed", result and result.report
    return pkg


async def test_import_rewrites_images_to_tenant_file_references(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    await import_image_course(api, t, app_sessions, owner_sessions)
    files = await q(
        owner_sessions,
        t,
        "SELECT id, category, extension, status, storage_key, course_id FROM content_files "
        "WHERE extension = 'png'",
    )
    assert len(files) == 1
    fid, category, _, status, key, course_id = files[0]
    assert (category, status) == ("image", "ready")
    assert key.startswith(f"tenants/{t.id}/") and await get_storage(make_settings()).get(key) == PNG
    [(body,)] = await q(
        owner_sessions,
        t,
        "SELECT body_markdown FROM course_lesson_revisions WHERE body_markdown LIKE '%stack%'",
    )
    assert f'![A stack diagram](lms-file:{fid} "Stack")' in body
    assert "pic.png" not in body and "../" not in body
    # the image is a resource of the same draft revision (that is what authorises the learner)
    rows = await q(
        owner_sessions,
        t,
        "SELECT r.file_id, r.is_primary, r.is_downloadable FROM course_lesson_resources r "
        "JOIN content_files f ON f.id = r.file_id WHERE f.extension = 'png'",
    )
    assert rows == [(fid, False, False)]
    assert course_id is not None


async def test_wrong_image_bytes_are_rejected_by_the_existing_file_checks(
    api: Any,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    data = build(
        doc(), "![x](../../files/img/pic.png)", {"files/img/pic.png": GIF}
    )  # GIF named .png
    status, code, issues, _ = await validate(api, t, app_sessions, owner_sessions, data)
    assert status == "failed" and "FILE_CONTENT_MISMATCH" in issues | {code or ""}


async def test_learner_sees_the_image_only_through_signed_authorised_urls(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    other: TenantData = await make_tenant()
    await import_image_course(api, t, app_sessions, owner_sessions)
    admin = await admin_of(api, t)
    student = Client(api, t, await access_token(api, t, "student"))
    h = await enrol_seeded_student(t, admin, owner_sessions)
    course = str((await q(owner_sessions, t, "SELECT id FROM courses"))[0][0])
    fid = str(
        (await q(owner_sessions, t, "SELECT id FROM content_files WHERE extension='png'"))[0][0]
    )

    # staff may open it from the builder
    staff = await admin.ok("POST", f"/courses/{course}/files/{fid}/access", {"purpose": "view"})
    got = await api.get(staff["url"], headers=t.headers)
    assert (
        got.status_code == 200 and got.content == PNG and got.headers["content-type"] == "image/png"
    )

    # before the course is published and assigned, the learner cannot reach the image
    assert (
        await student.call("POST", f"/learn/files/{fid}/access", {"purpose": "view"})
    ).status_code == 404

    outline = await admin.ok("GET", f"/courses/{course}/outline")
    module = outline["modules"][0]
    await admin.ok(
        "PATCH",
        f"/courses/{course}/modules/{module['id']}",
        {"isPublished": True, "version": module["version"]},
    )
    lesson = next(x for x in module["lessons"] if x["title"] == "Welcome")
    detail = await admin.ok("GET", f"/courses/{course}/lessons/{lesson['id']}")
    await admin.ok(
        "POST",
        f"/courses/{course}/lessons/{lesson['id']}/draft/publish",
        {"version": detail["draft"]["version"]},
    )
    await admin.ok("POST", f"/courses/{course}/publish")
    await admin.ok("PUT", f"/courses/{course}/assignments", {"batchIds": [h["batch"]]})

    view = await student.ok("GET", f"/learn/courses/{course}/lessons/{lesson['id']}")
    assert f"lms-file:{fid}" in view["bodyMarkdown"]
    assert fid in {r["fileId"] for r in view["resources"] if r["kind"] == "file"}
    access = await student.ok("POST", f"/learn/files/{fid}/access", {"purpose": "view"})
    assert access["inline"] is True and access["contentType"] == "image/png"
    served = await api.get(access["url"], headers=t.headers)
    assert served.status_code == 200 and served.content == PNG
    assert "no-store" in served.headers["cache-control"]
    assert served.headers["x-content-type-options"] == "nosniff"
    # a learner cannot download it (not marked downloadable) but may view it
    assert (
        await student.call("POST", f"/learn/files/{fid}/access", {"purpose": "download"})
    ).status_code == 404

    # ... the signed URL is bound to this institution: another tenant's host refuses it
    cross = await api.get(access["url"], headers=other.headers)
    assert cross.status_code in (401, 403, 404)
    # ... and another institution's users cannot ask for the file at all
    other_student = Client(api, other, await access_token(api, other, "student"))
    other_admin = await admin_of(api, other)
    assert (
        await other_student.call("POST", f"/learn/files/{fid}/access", {"purpose": "view"})
    ).status_code in (403, 404)
    assert (
        await other_admin.call("POST", f"/courses/{course}/files/{fid}/access", {"purpose": "view"})
    ).status_code in (403, 404)

    # unpublishing the course withdraws the image with it
    await admin.ok("POST", f"/courses/{course}/unpublish")
    assert (
        await student.call("POST", f"/learn/files/{fid}/access", {"purpose": "view"})
    ).status_code == 404
    assert re.fullmatch(r"[0-9a-f-]{36}", fid)
