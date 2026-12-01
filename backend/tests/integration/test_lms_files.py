"""Integration tests for learning resources (Sprint 1C): upload, validation, lessons, serving,
tenant isolation and the guarded student view."""

import hashlib
import os
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from app.db.tenant_context import bind_tenant
from httpx import AsyncClient, Response
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.integration.conftest import TenantData, access_token
from tests.integration.test_institution_people import Client, admin_of
from tests.integration.test_lms_learning import enrol_seeded_student
from tests.integration.test_lms_structure import new_course, new_lesson, new_module

pytestmark = pytest.mark.integration

STORAGE_ROOT = Path(os.environ.get("STORAGE_LOCAL_ROOT", "./var/storage")).resolve()
PDF = b"%PDF-1.7\n" + b"0123456789abcdef" * 2000  # ~32 KB
MP4 = b"\x00\x00\x00\x18ftypisom\x00\x00\x02\x00" + bytes(range(256)) * 40
PART = 1024 * 1024  # the default part size is 8 MiB: tests declare big files to get several parts


def media_path(storage_key: str) -> Path:
    return STORAGE_ROOT / storage_key


async def put_part(
    admin: Client, course: str, fid: str, number: int, data: bytes, **headers: str
) -> Response:
    return await admin.api.put(
        f"/api/v1/courses/{course}/files/{fid}/parts/{number}",
        content=data,
        headers={
            **admin.tenant.headers,
            "Authorization": f"Bearer {admin.token}",
            "Content-Type": "application/octet-stream",
            **headers,
        },
    )


async def upload(admin: Client, course: str, name: str, data: bytes) -> dict[str, Any]:
    declared = await admin.ok(
        "POST", f"/courses/{course}/files", {"filename": name, "sizeBytes": len(data)}, status=201
    )
    size = declared["partSizeBytes"]
    for n in range(declared["partCount"]):
        r = await put_part(admin, course, declared["id"], n + 1, data[n * size : (n + 1) * size])
        assert r.status_code == 200, r.text
    return await admin.ok("POST", f"/courses/{course}/files/{declared['id']}/complete")


async def access(client: Client, course: str, fid: str, purpose: str = "view") -> dict[str, Any]:
    return await client.ok("POST", f"/courses/{course}/files/{fid}/access", {"purpose": purpose})


async def fetch(api: AsyncClient, tenant: TenantData, url: str, **headers: str) -> Response:
    return await api.get(url, headers={**tenant.headers, **headers})


async def draft_with(
    admin: Client,
    course: str,
    lesson: dict[str, Any],
    lesson_type: str,
    resources: list[dict[str, Any]],
    body: str = "",
) -> Response:
    return await admin.call(
        "PUT",
        f"/courses/{course}/lessons/{lesson['id']}/draft",
        {
            "title": "R",
            "lessonType": lesson_type,
            "bodyMarkdown": body,
            "resources": resources,
            **({"version": lesson["draft"]["version"]} if lesson.get("draft") else {}),
        },
    )


# ------------------------------------------------------------------ upload and serving
async def test_upload_in_parts_then_stream_with_ranges(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    course = (await new_course(admin, "UP-1"))["id"]

    # three 1 MiB-ish parts would need a 1 MiB part size; the default is 8 MiB, so this is ONE part
    f = await upload(admin, course, "Lecture notes.pdf", PDF)
    assert f["status"] == "ready" and f["category"] == "document" and f["inline"] is True
    assert f["sizeBytes"] == len(PDF) and f["sha256"] == hashlib.sha256(PDF).hexdigest()
    assert f["contentType"] == "application/pdf" and f["partCount"] == 1
    assert media_path(
        f"tenants/{t.id}/lms/files/{f['id']}"
    ).exists()  # the bytes are on disk, not in PG
    assert [x["id"] for x in (await admin.get(f"/courses/{course}/files")).json()["data"]] == [
        f["id"]
    ]

    grant = await access(admin, course, f["id"])
    url = grant["url"]
    assert "token=" in url and grant["inline"] is True and grant["expiresAt"]

    whole = await fetch(api, t, url)
    assert whole.status_code == 200 and whole.content == PDF
    h = whole.headers
    assert h["content-type"] == "application/pdf" and h["accept-ranges"] == "bytes"
    assert h["x-content-type-options"] == "nosniff" and "no-store" in h["cache-control"]
    assert h["content-disposition"].startswith("inline;") and h["etag"] == f'"{f["sha256"]}"'
    assert "frame-ancestors 'none'" in h["content-security-policy"]

    part = await fetch(api, t, url, Range="bytes=10-19")
    assert part.status_code == 206 and part.content == PDF[10:20]
    assert part.headers["content-range"] == f"bytes 10-19/{len(PDF)}"
    tail = await fetch(api, t, url, Range="bytes=-5")
    assert tail.status_code == 206 and tail.content == PDF[-5:]
    open_ended = await fetch(api, t, url, Range=f"bytes={len(PDF) - 3}-")
    assert open_ended.content == PDF[-3:]
    bad = await fetch(api, t, url, Range=f"bytes={len(PDF) + 5}-")
    assert bad.status_code == 416 and bad.headers["content-range"] == f"bytes */{len(PDF)}"
    # If-Range with another validator: the range is ignored and the whole file is sent
    other = await fetch(api, t, url, Range="bytes=0-1", **{"If-Range": '"different"'})
    assert other.status_code == 200 and other.content == PDF

    # a download link is an attachment
    dl = await fetch(api, t, (await access(admin, course, f["id"], "download"))["url"])
    assert dl.status_code == 200 and dl.headers["content-disposition"].startswith("attachment;")


async def test_multi_part_upload_resume_and_part_checks(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    course = (await new_course(admin, "UP-2"))["id"]
    data = b"%PDF-" + b"z" * (9 * 1024 * 1024)  # > 8 MiB -> two parts
    declared = await admin.ok(
        "POST",
        f"/courses/{course}/files",
        {"filename": "big.pdf", "sizeBytes": len(data)},
        status=201,
    )
    fid, size = declared["id"], declared["partSizeBytes"]
    assert declared["partCount"] == 2 and declared["status"] == "pending"

    # completing early lists what is missing; nothing is ready yet
    r = await admin.call("POST", f"/courses/{course}/files/{fid}/complete")
    assert r.status_code == 409 and r.json()["error"]["code"] == "PARTS_MISSING"
    assert (await admin.get(f"/courses/{course}/files")).json()[
        "data"
    ] == []  # not listed until ready

    # a corrupted part is refused, a good one is accepted and can be re-sent (idempotent)
    wrong = await put_part(admin, course, fid, 1, data[:size], **{"X-Part-Sha256": "0" * 64})
    assert wrong.status_code == 422 and wrong.json()["error"]["code"] == "PART_CHECKSUM_MISMATCH"
    good_sha = hashlib.sha256(data[:size]).hexdigest()
    assert (
        await put_part(admin, course, fid, 1, data[:size], **{"X-Part-Sha256": good_sha})
    ).status_code == 200
    assert (await put_part(admin, course, fid, 1, data[:size])).status_code == 200
    # progress is visible for resuming
    assert (await admin.get(f"/courses/{course}/files/{fid}")).json()["data"]["receivedParts"] == [
        1
    ]
    # too large, out of range, empty
    assert (await put_part(admin, course, fid, 2, b"x" * (size + 1))).json()["error"][
        "code"
    ] == "PART_TOO_LARGE"
    assert (await put_part(admin, course, fid, 3, b"x")).status_code == 400
    assert (await put_part(admin, course, fid, 2, b"")).status_code == 400

    assert (await put_part(admin, course, fid, 2, data[size:])).status_code == 200
    done = await admin.ok("POST", f"/courses/{course}/files/{fid}/complete")
    assert done["status"] == "ready" and done["sha256"] == hashlib.sha256(data).hexdigest()
    # finished uploads accept nothing more; the part objects are gone
    assert (await put_part(admin, course, fid, 1, b"x")).status_code == 409
    assert not list(STORAGE_ROOT.glob(f"tenants/{t.id}/lms/uploads/{fid}/*"))


async def test_upload_validation(api: AsyncClient, make_tenant: Callable[..., Any]) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    course = (await new_course(admin, "UP-3"))["id"]
    url = f"/courses/{course}/files"

    # types: only the allow-list; the extension decides, never the client's content type
    for name in ("x.svg", "x.html", "x.exe", "x.js", "x.zip", "noext", "x.PHP"):
        r = await admin.call("POST", url, {"filename": name, "sizeBytes": 10})
        assert r.status_code == 400 and r.json()["error"]["code"] == "FILE_TYPE_NOT_ALLOWED", name
    # sizes: documents 50 MB, video 500 MB by default
    big_doc = await admin.call("POST", url, {"filename": "a.pdf", "sizeBytes": 51 * 1024 * 1024})
    assert big_doc.status_code == 422 and big_doc.json()["error"]["code"] == "FILE_TOO_LARGE"
    big_video = await admin.call("POST", url, {"filename": "a.mp4", "sizeBytes": 501 * 1024 * 1024})
    assert big_video.status_code == 422 and big_video.json()["error"]["code"] == "FILE_TOO_LARGE"
    ok_video = await admin.ok(
        "POST", url, {"filename": "a.mp4", "sizeBytes": 400 * 1024 * 1024}, status=201
    )
    assert ok_video["partCount"] == 50 and ok_video["category"] == "video"
    assert (await admin.call("POST", url, {"filename": "a.pdf", "sizeBytes": 0})).status_code == 400
    assert (
        await admin.call(
            "POST", url, {"filename": "a.pdf", "sizeBytes": 5, "tenantId": str(uuid.uuid4())}
        )
    ).status_code == 400

    # content must match the extension: an executable renamed to .pdf is rejected and removed
    declared = await admin.ok("POST", url, {"filename": "fake.pdf", "sizeBytes": 20}, status=201)
    assert (
        await put_part(admin, course, declared["id"], 1, b"MZ\x90\x00" + b"x" * 16)
    ).status_code == 200
    r = await admin.call("POST", f"{url}/{declared['id']}/complete")
    assert r.status_code == 422 and r.json()["error"]["code"] == "FILE_TYPE_MISMATCH"
    assert (await admin.call("GET", f"{url}/{declared['id']}")).status_code == 404
    assert not media_path(f"tenants/{t.id}/lms/files/{declared['id']}").exists()

    # the declared size must be what arrives
    short = await admin.ok("POST", url, {"filename": "short.pdf", "sizeBytes": 100}, status=201)
    assert (await put_part(admin, course, short["id"], 1, b"%PDF-" + b"a" * 50)).status_code == 200
    r = await admin.call("POST", f"{url}/{short['id']}/complete")
    assert r.status_code == 422 and r.json()["error"]["code"] == "SIZE_MISMATCH"

    # an unfinished upload can be abandoned; its parts disappear
    pending = await admin.ok("POST", url, {"filename": "p.pdf", "sizeBytes": 30}, status=201)
    await put_part(admin, course, pending["id"], 1, b"%PDF-" + b"a" * 25)
    assert (await admin.call("DELETE", f"{url}/{pending['id']}")).status_code == 204
    assert (await admin.call("GET", f"{url}/{pending['id']}")).status_code == 404


async def test_abandoned_uploads_are_cleaned_when_the_next_upload_starts(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    course = (await new_course(admin, "UP-4"))["id"]
    old = await admin.ok(
        "POST", f"/courses/{course}/files", {"filename": "old.pdf", "sizeBytes": 30}, status=201
    )
    await put_part(admin, course, old["id"], 1, b"%PDF-" + b"a" * 25)
    async with owner_sessions() as s:
        await bind_tenant(s, t.id)
        await s.execute(
            text("UPDATE content_files SET created_at = now() - interval '2 days' WHERE id = :i"),
            {"i": uuid.UUID(old["id"])},
        )
        await s.commit()
    await admin.ok(
        "POST", f"/courses/{course}/files", {"filename": "new.pdf", "sizeBytes": 30}, status=201
    )
    assert (await admin.call("GET", f"/courses/{course}/files/{old['id']}")).status_code == 404
    assert not list(STORAGE_ROOT.glob(f"tenants/{t.id}/lms/uploads/{old['id']}/*"))


# ------------------------------------------------------------------ lessons and revisions
async def test_files_attach_to_lessons_with_draft_and_published_behaviour(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    course = (await new_course(admin, "LES-1"))["id"]
    other_course = (await new_course(admin, "LES-2"))["id"]
    module = (await new_module(admin, course, "M"))["id"]
    pdf = await upload(admin, course, "slides.pdf", PDF)
    mp4 = await upload(admin, course, "talk.mp4", MP4)
    docx = await upload(admin, course, "notes.docx", b"PK\x03\x04" + b"d" * 200)
    foreign = await upload(admin, other_course, "foreign.pdf", PDF)

    def res(f: dict[str, Any], primary: bool = False, downloadable: bool = False) -> dict[str, Any]:
        return {
            "kind": "file",
            "fileId": f["id"],
            "title": f["filename"],
            "isPrimary": primary,
            "isDownloadable": downloadable,
        }

    # document lesson: primary PDF (+ a downloadable supporting file), then publish
    doc = await new_lesson(admin, course, module, "Doc", lesson_type="document")
    # a file of another course, or a video as the document, is refused
    assert (await draft_with(admin, course, doc, "document", [res(foreign, True)])).json()["error"][
        "code"
    ] == "FILE_NOT_AVAILABLE"
    assert (await draft_with(admin, course, doc, "document", [res(mp4, True)])).json()["error"][
        "code"
    ] == "FILE_TYPE_MISMATCH"
    assert (await draft_with(admin, course, doc, "document", [res(pdf, True), res(pdf)])).json()[
        "error"
    ]["code"] == "DUPLICATE_FILE"
    unknown = {**res(pdf, True), "fileId": str(uuid.uuid4())}
    assert (await draft_with(admin, course, doc, "document", [unknown])).status_code == 422

    saved = (
        await draft_with(
            admin, course, doc, "document", [res(pdf, True), res(docx, downloadable=True)]
        )
    ).json()["data"]
    names = {r["fileName"]: r for r in saved["draft"]["resources"]}
    assert names["slides.pdf"]["fileCategory"] == "document" and names["slides.pdf"][
        "fileSizeBytes"
    ] == len(PDF)
    assert names["notes.docx"]["isDownloadable"] is True
    # a file used by a draft cannot be deleted
    r = await admin.call("DELETE", f"/courses/{course}/files/{pdf['id']}")
    assert r.status_code == 409 and r.json()["error"]["code"] == "IN_USE"
    published = await admin.ok(
        "POST",
        f"/courses/{course}/lessons/{doc['id']}/draft/publish",
        {"version": saved["draft"]["version"]},
    )
    assert published["state"] == "published"
    assert {r["fileName"] for r in published["published"]["resources"]} == {
        "slides.pdf",
        "notes.docx",
    }

    # a new draft may replace the file; the published revision keeps the old one (history intact)
    replacement = await upload(admin, course, "slides-v2.pdf", PDF + b"more")
    draft = (
        await draft_with(admin, course, {"id": doc["id"]}, "document", [res(replacement, True)])
    ).json()["data"]
    assert draft["state"] == "published_with_draft"
    assert [r["fileName"] for r in draft["published"]["resources"]] == [
        "notes.docx",
        "slides.pdf",
    ] or {r["fileName"] for r in draft["published"]["resources"]} == {"slides.pdf", "notes.docx"}
    for f in (pdf, docx, replacement):  # every file is referenced by some revision
        assert (await admin.call("DELETE", f"/courses/{course}/files/{f['id']}")).status_code == 409

    # video lesson with an uploaded video; a PDF cannot be the primary of a video lesson
    video = await new_lesson(admin, course, module, "Video", lesson_type="video")
    assert (await draft_with(admin, course, video, "video", [res(pdf, True)])).json()["error"][
        "code"
    ] == "FILE_TYPE_MISMATCH"
    vsaved = (await draft_with(admin, course, video, "video", [res(mp4, True)])).json()["data"]
    vpub = await admin.ok(
        "POST",
        f"/courses/{course}/lessons/{video['id']}/draft/publish",
        {"version": vsaved["draft"]["version"]},
    )
    assert vpub["state"] == "published"

    # a file deleted (or never ready) cannot slip into a publish: unreferenced files can be deleted
    spare = await upload(admin, course, "spare.pdf", PDF)
    assert (await admin.call("DELETE", f"/courses/{course}/files/{spare['id']}")).status_code == 204
    assert not media_path(f"tenants/{t.id}/lms/files/{spare['id']}").exists()
    txt = await new_lesson(admin, course, module, "Text")
    r = await draft_with(admin, course, txt, "text", [res(spare)], body="hello")
    assert r.status_code == 422 and r.json()["error"]["code"] == "FILE_NOT_AVAILABLE"
    # supporting files on a text lesson are fine
    ok_text = await draft_with(
        admin, course, txt, "text", [res(docx, downloadable=True)], body="hello"
    )
    assert ok_text.status_code == 200

    # deleting the (draft) course removes its files from storage
    scratch = (await new_course(admin, "LES-3"))["id"]
    gone = await upload(admin, scratch, "gone.pdf", PDF)
    key = f"tenants/{t.id}/lms/files/{gone['id']}"
    assert media_path(key).exists()
    assert (await admin.call("DELETE", f"/courses/{scratch}")).status_code == 204
    assert not media_path(key).exists()


# ------------------------------------------------------------------ security
async def test_cross_tenant_and_token_security(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    ta: TenantData = await make_tenant()
    tb: TenantData = await make_tenant()
    admin_a, admin_b = await admin_of(api, ta), await admin_of(api, tb)
    course = (await new_course(admin_a, "SEC-1"))["id"]
    f = await upload(admin_a, course, "secret.pdf", PDF)
    url = (await access(admin_a, course, f["id"]))["url"]

    # another institution cannot see, list, delete or sign the file
    for method, path, body in (
        ("GET", f"/courses/{course}/files", None),
        ("GET", f"/courses/{course}/files/{f['id']}", None),
        ("DELETE", f"/courses/{course}/files/{f['id']}", None),
        ("POST", f"/courses/{course}/files/{f['id']}/access", {"purpose": "view"}),
        ("POST", f"/courses/{course}/files", {"filename": "a.pdf", "sizeBytes": 5}),
    ):
        assert (await admin_b.call(method, path, body)).status_code == 404, path
    # A's signed URL does not work on B's host (the tenant must equal the host's tenant)...
    r = await fetch(api, tb, url)
    assert r.status_code == 403 and r.json()["error"]["code"] == "TENANT_MISMATCH"
    # ... a missing / tampered / foreign token never works, and no bearer token can stand in for it
    assert (await api.get(url.split("?")[0], headers=ta.headers)).status_code == 400
    assert (await fetch(api, ta, url[:-4] + "xxxx")).status_code == 401
    other = await upload(admin_a, course, "other.pdf", PDF)
    r = await fetch(api, ta, url.replace(f["id"], other["id"]))  # token is bound to ONE file
    assert r.status_code == 404
    r = await api.get(
        f"/api/v1/files/{f['id']}/content",
        params={"token": admin_a.token},  # an access token is not a file token
        headers=ta.headers,
    )
    assert r.status_code == 401
    # the signed URL itself works for its owner
    assert (await fetch(api, ta, url)).status_code == 200


async def test_signed_urls_are_reauthorised_on_every_use(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    course = (await new_course(admin, "SEC-2"))["id"]
    f = await upload(admin, course, "doc.pdf", PDF)

    # a faculty member who is not an instructor of the course cannot even request access
    faculty = Client(api, t, await access_token(api, t, "faculty"))
    assert (
        await faculty.call("POST", f"/courses/{course}/files/{f['id']}/access", {"purpose": "view"})
    ).status_code == 404
    # an instructor can, and loses the URL the moment the assignment is removed
    await admin.ok(
        "POST",
        f"/courses/{course}/instructors",
        {"userId": str(t.people["faculty"].user_id)},
        status=201,
    )
    url = (await access(faculty, course, f["id"]))["url"]
    assert (await fetch(api, t, url)).status_code == 200
    assert (
        await admin.call("DELETE", f"/courses/{course}/instructors/{t.people['faculty'].user_id}")
    ).status_code == 204
    assert (await fetch(api, t, url)).status_code in (403, 404)

    # a deleted file stops being served even with a valid URL
    admin_url = (await access(admin, course, f["id"]))["url"]
    assert (await fetch(api, t, admin_url)).status_code == 200
    assert (await admin.call("DELETE", f"/courses/{course}/files/{f['id']}")).status_code == 204
    assert (await fetch(api, t, admin_url)).status_code == 404

    # students hold no staff permissions: no uploads, no staff listing
    student = Client(api, t, await access_token(api, t, "student"))
    assert (
        await student.call(
            "POST", f"/courses/{course}/files", {"filename": "a.pdf", "sizeBytes": 5}
        )
    ).status_code == 403
    assert (await student.get(f"/courses/{course}/files")).status_code == 403


# ------------------------------------------------------------------ guarded student view
async def test_students_only_reach_published_revisions_of_published_courses(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    student = Client(api, t, await access_token(api, t, "student"))
    course = (await new_course(admin, "STU-1"))["id"]
    module = (await new_module(admin, course, "M"))["id"]
    pdf = await upload(admin, course, "reading.pdf", PDF)
    docx = await upload(admin, course, "worksheet.docx", b"PK\x03\x04" + b"w" * 100)
    hidden_docx = await upload(admin, course, "hidden.docx", b"PK\x03\x04" + b"h" * 100)
    notes = await upload(admin, course, "notes.txt", b"hello learners\n")
    unused = await upload(admin, course, "unused.txt", b"not in any lesson\n")
    lesson = await new_lesson(admin, course, module, "Reading", lesson_type="document")
    resources = [
        {
            "kind": "file",
            "fileId": pdf["id"],
            "title": "Reading",
            "isPrimary": True,
            "isDownloadable": False,
        },
        {
            "kind": "file",
            "fileId": docx["id"],
            "title": "Worksheet",
            "isPrimary": False,
            "isDownloadable": True,
        },
        {
            "kind": "file",
            "fileId": hidden_docx["id"],
            "title": "Hidden",
            "isPrimary": False,
            "isDownloadable": False,
        },
        {
            "kind": "file",
            "fileId": notes["id"],
            "title": "Notes",
            "isPrimary": False,
            "isDownloadable": False,
        },
    ]
    saved = (await draft_with(admin, course, lesson, "document", resources, body="v1")).json()[
        "data"
    ]
    await admin.ok(
        "POST",
        f"/courses/{course}/lessons/{lesson['id']}/draft/publish",
        {"version": saved["draft"]["version"]},
    )
    path = f"/learn/courses/{course}/lessons/{lesson['id']}"

    # the course is still a draft (status cannot be published until Sprint 1D): nothing is visible
    assert (await student.call("GET", path)).status_code == 404
    assert (
        await student.call("POST", f"/learn/files/{pdf['id']}/access", {"purpose": "view"})
    ).status_code == 404

    # simulate Sprint 1D's publication with SQL; the student also needs an ACTIVE profile
    async with owner_sessions() as s:
        await bind_tenant(s, t.id)
        await s.execute(
            text("UPDATE courses SET status = 'published' WHERE id = :c"), {"c": uuid.UUID(course)}
        )
        await s.execute(
            text("UPDATE course_modules SET is_published = true WHERE course_id = :c"),
            {"c": uuid.UUID(course)},
        )
        await s.commit()
    assert (await student.call("GET", path)).status_code == 404  # no active student profile yet
    # Sprint 1D: an active enrolment in a batch the course is assigned to
    h = await enrol_seeded_student(t, admin, owner_sessions)
    assert (await student.call("GET", path)).status_code == 404  # not assigned yet
    await admin.ok("PUT", f"/courses/{course}/assignments", {"batchIds": [h["batch"]]})

    lesson_view = (await student.get(path)).json()["data"]
    assert lesson_view["title"] == "R" and lesson_view["bodyMarkdown"] == "v1"
    assert {r["fileName"] for r in lesson_view["resources"]} == {
        "reading.pdf",
        "worksheet.docx",
        "hidden.docx",
        "notes.txt",
    }
    assert "draft" not in lesson_view and "version" not in lesson_view

    # PDFs are viewable inline; Office files only when marked downloadable
    pdf_url = (await student.ok("POST", f"/learn/files/{pdf['id']}/access", {"purpose": "view"}))[
        "url"
    ]
    streamed = await fetch(api, t, pdf_url)
    assert streamed.status_code == 200 and streamed.content == PDF
    assert (
        await student.call("POST", f"/learn/files/{pdf['id']}/access", {"purpose": "download"})
    ).status_code == 404
    docx_url = (
        await student.ok("POST", f"/learn/files/{docx['id']}/access", {"purpose": "download"})
    )["url"]
    got = await fetch(api, t, docx_url)
    assert got.status_code == 200 and got.headers["content-disposition"].startswith("attachment;")
    assert (
        await student.call("POST", f"/learn/files/{hidden_docx['id']}/access", {"purpose": "view"})
    ).status_code == 404

    # reading a converted preview is not a download: it works for a visible file that is NOT
    # downloadable, while Download of that same file stays refused; files outside the lesson are 404
    preview_url = (
        await student.ok("POST", f"/learn/files/{notes['id']}/access", {"purpose": "preview"})
    )["url"]
    shown = await fetch(api, t, preview_url)
    assert shown.status_code == 200 and shown.content.startswith(b"%PDF")
    assert (
        await student.call("POST", f"/learn/files/{notes['id']}/access", {"purpose": "download"})
    ).status_code == 404
    assert (
        await student.call("POST", f"/learn/files/{unused['id']}/access", {"purpose": "preview"})
    ).status_code == 404
    # a PDF has no converted preview
    assert (
        await student.call("POST", f"/learn/files/{pdf['id']}/access", {"purpose": "preview"})
    ).status_code == 404

    # a new DRAFT never reaches the student: its new file and text stay invisible
    new_file = await upload(admin, course, "next.pdf", PDF + b"!")
    await draft_with(
        admin,
        course,
        {"id": lesson["id"]},
        "document",
        [
            {
                "kind": "file",
                "fileId": new_file["id"],
                "title": "Next",
                "isPrimary": True,
                "isDownloadable": True,
            }
        ],
        body="v2 DRAFT",
    )
    assert (await student.get(path)).json()["data"]["bodyMarkdown"] == "v1"
    assert (
        await student.call("POST", f"/learn/files/{new_file['id']}/access", {"purpose": "view"})
    ).status_code == 404

    # hiding the lesson revokes access immediately, including URLs already issued
    flag = (await admin.get(f"/courses/{course}/lessons/{lesson['id']}")).json()["data"]
    await admin.ok(
        "PATCH",
        f"/courses/{course}/lessons/{lesson['id']}",
        {"isPublished": False, "version": flag["version"]},
    )
    assert (await student.call("GET", path)).status_code == 404
    assert (await fetch(api, t, pdf_url)).status_code == 404
    assert (await fetch(api, t, preview_url)).status_code == 404  # a preview link is revoked too
    # staff are not students: the learner endpoints give them nothing
    assert (await admin.call("GET", path)).status_code in (403, 404)


async def test_text_document_preview_is_converted_cached_and_authorised(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    course = (await new_course(admin, "PV-1"))["id"]
    f = await upload(admin, course, "Notes.txt", b"hello preview\n")

    a = await access(admin, course, f["id"], "preview")
    assert a["inline"] is True and a["purpose"] == "preview"
    r = await fetch(api, t, a["url"])
    assert r.status_code == 200 and r.content.startswith(b"%PDF")
    assert r.headers["content-type"].startswith("application/pdf")
    assert (
        "inline" in r.headers["content-disposition"] and ".pdf" in r.headers["content-disposition"]
    )
    assert r.headers["x-content-type-options"] == "nosniff"
    ranged = await fetch(api, t, a["url"], Range="bytes=0-3")
    assert ranged.status_code == 206 and ranged.content == b"%PDF"

    # a PDF/image/video has no converted preview
    pdf = await upload(admin, course, "x.pdf", PDF)
    bad = await admin.api.post(
        f"/api/v1/courses/{course}/files/{pdf['id']}/access",
        json={"purpose": "preview"},
        headers={**t.headers, "Authorization": f"Bearer {admin.token}"},
    )
    assert bad.status_code == 404

    # another tenant's host cannot use the token
    other: TenantData = await make_tenant()
    assert (await fetch(api, other, a["url"])).status_code in (401, 403, 404)
