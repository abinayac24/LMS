"""Assessments phase 6: PDF / CSV / Excel import -> drafts -> human review -> question bank."""

import io
from collections.abc import Callable
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.integration.test_assessment_attempts import setup
from tests.integration.test_institution_people import Client

pytestmark = pytest.mark.integration


def make_pdf(lines: list[str]) -> bytes:
    """A minimal one-page PDF whose text layer is ``lines`` (so pypdf can read it back)."""

    def esc(s: str) -> str:
        return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    body = "BT /F1 11 Tf 50 800 Td 14 TL " + " ".join(f"({esc(x)}) Tj T*" for x in lines) + " ET"
    objs = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 842] /Contents 4 0 R "
        "/Resources << /Font << /F1 5 0 R >> >> >>",
        f"<< /Length {len(body)} >>\nstream\n{body}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, o in enumerate(objs, start=1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n{o}\nendobj\n".encode()
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    for off in offsets:
        out += f"{off:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return bytes(out)


async def upload(c: Client, bank_id: str, name: str, data: bytes) -> Any:
    return await c.api.request(
        "POST",
        f"/api/v1/question-banks/{bank_id}/imports",
        params={"filename": name},
        content=data,
        headers={
            **c.tenant.headers,
            "Authorization": f"Bearer {c.token}",
            "Content-Type": "application/octet-stream",
            "X-Requested-With": "XMLHttpRequest",
        },
    )


CSV = (
    "type,question,option_a,option_b,option_c,correct,answer,marks\n"
    "single_mcq,Which planet is red?,Venus,Mars,Jupiter,B,,2\n"
    'multi_mcq,Pick the primes,2,4,5,"A,C",,2\n'
    "fill_blank,Capital of France is ___,,,,,Paris|paris,1\n"
    "single_mcq,No key given here,A1,B1,,,,1\n"
)

PDF_LINES = [
    "1. Largest planet in the solar system? [2 marks]",
    "(a) Mars",
    "(b) Jupiter",
    "(c) Venus",
    "Answer: B",
    "Explanation: Jupiter is the largest.",
    "2. Select all even numbers.",
    "A. 2",
    "B. 3",
    "C. 4",
    "3. Explain polymorphism in your own words.",
    "Answer Key",
    "2. A, C",
]


async def test_csv_import_review_approve_discard(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t, admin, student, _ = await setup(api, make_tenant, owner_sessions)

    # templates (staff only)
    for fmt, magic in (("csv", b"type,question"), ("xlsx", b"PK")):
        r = await admin.call("GET", "/question-imports/template", params={"format": fmt})
        assert r.status_code == 200 and r.content.lstrip(b"\xef\xbb\xbf").startswith(magic)
    assert (await student.call("GET", "/question-imports/template")).status_code == 403

    bank = await admin.ok("POST", "/question-banks", {"name": "Imported bank"}, status=201)
    bid = bank["id"]
    assert (await upload(student, bid, "q.csv", CSV.encode())).status_code == 403

    r = await upload(admin, bid, "q.csv", CSV.encode())
    assert r.status_code == 201, r.text
    batch = r.json()["data"]
    assert batch["total"] == 4 and batch["source"] == "csv"
    assert batch["counts"]["ready"] == 3 and batch["counts"]["withErrors"] == 1

    # the same file is never staged twice
    again = await upload(admin, bid, "renamed.csv", CSV.encode())
    assert again.status_code == 200 and again.json()["data"]["replayed"] is True
    assert again.json()["data"]["id"] == batch["id"]

    detail = await admin.ok("GET", f"/question-imports/{batch['id']}")
    drafts = detail["drafts"]
    assert [d["sourceRef"] for d in drafts] == ["Row 2", "Row 3", "Row 4", "Row 5"]
    bad = drafts[3]
    assert bad["errors"] and bad["payload"]["correct"] == []

    # nothing is in the bank before approval
    assert (await admin.ok("GET", f"/question-banks/{bid}/questions")) == []

    # a person fixes the bad draft (it becomes ready), and rejects another one
    fixed = await admin.ok(
        "PATCH",
        f"/question-drafts/{bad['id']}",
        {**bad["payload"], "correct": [1]},
    )
    assert fixed["errors"] == [] and fixed["status"] == "needs_review"
    rejected = await admin.ok(
        "POST", f"/question-drafts/{drafts[2]['id']}/status", {"status": "rejected"}
    )
    assert rejected["status"] == "rejected"
    assert (
        await student.call("POST", f"/question-drafts/{bad['id']}/status", {"status": "rejected"})
    ).status_code == 403

    result = await admin.ok("POST", f"/question-imports/{batch['id']}/approve", {"draftIds": None})
    assert result["approved"] == 3 and result["skipped"] == 0
    qs = await admin.ok("GET", f"/question-banks/{bid}/questions")
    assert sorted(q["qtype"] for q in qs) == ["multi_mcq", "single_mcq", "single_mcq"]
    q1 = next(q for q in qs if q["stem"].startswith("Which planet"))
    assert q1["key"]["correct"] == [1] and q1["marks"] == 2

    # approving twice creates nothing more; an approved draft cannot be edited
    again_ok = await admin.ok(
        "POST", f"/question-imports/{batch['id']}/approve", {"draftIds": None}
    )
    assert again_ok["approved"] == 0
    after = await admin.ok("GET", f"/question-imports/{batch['id']}")
    assert after["counts"]["approved"] == 3 and after["counts"]["rejected"] == 1
    approved = next(d for d in after["drafts"] if d["status"] == "approved")
    r = await admin.call("PATCH", f"/question-drafts/{approved['id']}", approved["payload"])
    assert r.status_code == 409 and r.json()["error"]["code"] == "ALREADY_APPROVED"

    # an invalid draft is skipped, never created
    again_batch = await upload(admin, bid, "two.csv", b"question\nNo options or answer at all?\n")
    assert again_batch.status_code == 201  # becomes a Descriptive draft, valid
    discarded = await admin.ok("DELETE", f"/question-imports/{batch['id']}")
    assert discarded["discarded"] is True
    assert (await admin.call("GET", f"/question-imports/{batch['id']}")).status_code == 404
    assert len(await admin.ok("GET", f"/question-banks/{bid}/questions")) == 3  # approved stay

    # archived banks take no imports
    await admin.ok("PATCH", f"/question-banks/{bid}", {"status": "archived", "version": 1})
    r = await upload(admin, bid, "three.csv", b"question\nAnother one?\n")
    assert r.status_code == 409 and r.json()["error"]["code"] == "BANK_ARCHIVED"


async def test_pdf_xlsx_and_refused_files(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t, admin, student, _ = await setup(api, make_tenant, owner_sessions)
    bank = await admin.ok("POST", "/question-banks", {"name": "Files"}, status=201)
    bid = bank["id"]

    r = await upload(admin, bid, "paper.pdf", make_pdf(PDF_LINES))
    assert r.status_code == 201, r.text
    detail = await admin.ok("GET", f"/question-imports/{r.json()['data']['id']}")
    d = detail["drafts"]
    assert len(d) == 3 and detail["source"] == "pdf"
    assert d[0]["payload"]["qtype"] == "single_mcq" and d[0]["payload"]["correct"] == [1]
    assert d[0]["payload"]["marks"] == 2 and d[0]["payload"]["explanation"].startswith("Jupiter")
    assert d[1]["payload"]["qtype"] == "multi_mcq" and d[1]["payload"]["correct"] == [
        0,
        2,
    ]  # from the key
    assert d[2]["payload"]["qtype"] == "descriptive" and d[2]["confidence"] < 1
    assert d[0]["sourceRef"] == "Q1 (page 1)"

    import openpyxl

    wb = openpyxl.Workbook()
    ws = wb.active
    assert ws is not None
    ws.append(["type", "question", "option_a", "option_b", "correct", "marks"])
    ws.append(["single_mcq", "Pick B", "x", "y", "B", 3])
    ws.append(["true_false", "Water is wet", None, None, "True", 1])
    buf = io.BytesIO()
    wb.save(buf)
    r = await upload(admin, bid, "q.xlsx", buf.getvalue())
    assert r.status_code == 201, r.text
    x = await admin.ok("GET", f"/question-imports/{r.json()['data']['id']}")
    assert [q["payload"]["qtype"] for q in x["drafts"]] == ["single_mcq", "true_false"]
    assert x["drafts"][0]["payload"]["marks"] == 3 and x["counts"]["ready"] == 2

    async def refused(name: str, data: bytes, code: str) -> None:
        resp = await upload(admin, bid, name, data)
        assert resp.status_code == 400, resp.text
        assert resp.json()["error"]["code"] == code

    await refused("run.exe", b"MZ....", "UNSUPPORTED_TYPE")
    await refused("fake.pdf", b"this is not a pdf", "BAD_FILE")
    await refused("fake.xlsx", b"not a zip", "BAD_FILE")
    await refused("empty.csv", b"", "EMPTY_FILE")
    await refused("scan.pdf", make_pdf([]), "NO_TEXT_FOUND")
    await refused(
        "plain.pdf", make_pdf(["Just some text without numbered questions."]), "NO_QUESTIONS_FOUND"
    )
    await refused("big.csv", b"question\n" + b"x" * (10 * 1024 * 1024 + 1), "FILE_TOO_LARGE")
