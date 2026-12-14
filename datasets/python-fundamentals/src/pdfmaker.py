"""A tiny dependency-free PDF writer for the quick-reference sheets (text only, A4).

Blocks: ("h", heading) | ("p", paragraph) | ("b", bullet) | ("c", code, may be multi-line).
Only the standard 14 fonts are used (nothing is embedded), so the output is plain ASCII PDF 1.4.
"""

import textwrap

W, H, M = 595, 842, 56
TRANSLIT = {
    "‘": "'", "’": "'", "“": '"', "”": '"', "–": "-", "—": "-",
    "…": "...", "→": "->", "×": "x", " ": " ",
}  # fmt: skip


def ascii_text(s: str) -> str:
    for k, v in TRANSLIT.items():
        s = s.replace(k, v)
    return s.encode("ascii", "replace").decode("ascii")


def esc(s: str) -> str:
    return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def layout(title: str, subtitle: str, blocks: list[tuple[str, str]]) -> list[list[tuple]]:
    """Returns pages; each page is a list of (font, size, x, y, text)."""
    pages: list[list[tuple]] = [[]]
    y = H - M

    def put(font: str, size: float, x: float, text: str, lead: float, before: float = 0) -> None:
        nonlocal y
        y -= before
        if y - lead < M + 18:
            pages.append([])
            y = H - M
        y -= lead
        pages[-1].append((font, size, x, y, text))

    put("F3", 19, M, ascii_text(title), 22)
    put("F1", 10, M, ascii_text(subtitle), 14)
    y -= 6
    for kind, raw in blocks:
        text = ascii_text(raw)
        if kind == "h":
            put("F3", 12.5, M, text, 16, before=10)
        elif kind == "p":
            for line in textwrap.wrap(text, 92):
                put("F1", 10, M, line, 13.5)
        elif kind == "b":
            lines = textwrap.wrap(text, 88)
            for i, line in enumerate(lines):
                put("F1", 10, M + (0 if i == 0 else 12), ("- " if i == 0 else "") + line, 13.5)
        elif kind == "c":
            y -= 3
            for src in text.strip("\n").split("\n"):
                for j, line in enumerate(textwrap.wrap(src, 84, subsequent_indent="    ") or [""]):
                    put("F2", 9, M + 8, line, 11.5)
            y -= 3
    return pages


def make_pdf(title: str, subtitle: str, blocks: list[tuple[str, str]]) -> bytes:
    pages = layout(title, subtitle, blocks)
    total = len(pages)
    objs: list[bytes] = []  # 1-based object numbers = index + 1

    def add(body: str | bytes) -> int:
        objs.append(body.encode("latin-1") if isinstance(body, str) else body)
        return len(objs)

    # 1 catalog, 2 pages (patched later), 3-5 fonts, 6 info
    add("")  # placeholder catalog
    add("")  # placeholder pages
    add("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    add("<< /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >>")
    add("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")
    add(f"<< /Title ({esc(ascii_text(title))}) /Author (AgnoHire LMS) /Producer (course builder) >>")
    page_ids = []
    for number, page in enumerate(pages, 1):
        ops = ["BT"]
        for font, size, x, y, text in page:
            ops.append(f"/{font} {size} Tf 1 0 0 1 {x:.2f} {y:.2f} Tm ({esc(text)}) Tj")
        ops.append("ET")
        ops.append("BT /F1 8.5 Tf 1 0 0 1 %d %d Tm (Page %d of %d) Tj ET" % (W - M - 60, 30, number, total))
        stream = "\n".join(ops)
        cid = add(f"<< /Length {len(stream.encode('latin-1'))} >>\nstream\n{stream}\nendstream")
        pid = add(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {W} {H}] "
            f"/Resources << /Font << /F1 3 0 R /F2 4 0 R /F3 5 0 R >> >> /Contents {cid} 0 R >>"
        )
        page_ids.append(pid)
    objs[0] = b"<< /Type /Catalog /Pages 2 0 R >>"
    kids = " ".join(f"{p} 0 R" for p in page_ids)
    objs[1] = f"<< /Type /Pages /Kids [{kids}] /Count {total} >>".encode("latin-1")

    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = []
    for i, body in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + body + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n".encode() + b"0000000000 65535 f \n"
    for off in offsets:
        out += f"{off:010d} 00000 n \n".encode()
    out += (
        f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R /Info 6 0 R >>\nstartxref\n{xref}\n%%EOF\n"
    ).encode()
    return bytes(out)
