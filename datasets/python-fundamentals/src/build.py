"""Builds the Python Fundamentals `agnohire-course-package` (format 1.0).

Reads the lesson sources in src/content, writes the package tree (package/), the resource files
(PDF + text), manifest.json, the ZIP (dist/) and the three reports (reports/).

Run (no application code is imported, nothing touches a database):
    python src/build.py
"""

import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from content import COURSE, MODULES  # noqa: E402
from pdfmaker import make_pdf  # noqa: E402

PKG = ROOT / "package"
DIST = ROOT / "dist"
REPORTS = ROOT / "reports"
ZIP_NAME = "python-fundamentals-agnohire-course-package-v1.0.zip"

SECTIONS = (
    ("concepts", "Core concepts"),
    ("practice", "Practice and assessment"),
    ("resources", "Learning resources"),
)
KEY_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
SEGMENT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
FENCE = re.compile(r"```python\n(.*?)```", re.S)


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.replace("\r\n", "\n").encode("utf-8"))


def code_examples(module: dict) -> str:
    n = module["n"]
    out = [
        f"# Module {n}: {module['title']} - code examples",
        "# Python Fundamentals (AgnoHire). Original material written for this course.",
        "# Save a block as a .py file (for example example.py) and run: python example.py",
        "",
    ]
    lessons = [(c["title"], c["body"]) for c in module["concepts"]]
    lessons.append(("Hands-on exercises (solutions)", module["exercises"]["body"]))
    for title, body in lessons:
        blocks = FENCE.findall(body)
        for i, block in enumerate(blocks, 1):
            out.append(f"# {'=' * 70}")
            out.append(f"# {title} - example {i}")
            out.append(f"# {'=' * 70}")
            out.append(block.rstrip())
            out.append("")
    return "\n".join(out) + "\n"


def cheatsheet_body(module: dict) -> str:
    n, title = module["n"], module["title"]
    return f"""This lesson collects the module's reference material in two downloadable files.

## What you will find

- **Quick reference (PDF).** A short, printable summary of Module {n}, *{title}*: the key
  syntax, the rules worth remembering and the most common mistakes. Keep it beside you while you
  do the exercises.
- **Code examples (text).** Every code example from the module's lessons and the worked
  solutions to its exercises, in one plain-text file. Copy a block into a file ending in `.py`
  and run it with `python yourfile.py`. Changing the examples and predicting the result before
  you run them is one of the fastest ways to learn.

## How to use these files

1. Skim the quick reference once to check that nothing in the module is unfamiliar.
2. Re-type, rather than paste, at least two examples. Typing builds the habit of noticing
   punctuation, indentation and names.
3. Come back to the PDF whenever a later module uses something from this one.

The PDF and the examples were written for this course. See the course notes for licensing.
"""


def reading_body(module: dict) -> str:
    r = module["reading"]
    return f"""{r["note"]}

## Reading task

Open the linked page and read it with the module's examples open next to it. For each idea,
find the matching example in this module, then try one small variation of your own in the
interpreter.

## Tips for reading official documentation

- You do not need to read every line. Look for the parts that match what you just practised.
- Run the short examples on the page; the documentation is written to be tried out.
- The page is maintained by the Python community. Details can change between Python versions,
  so check the version selector at the top of the page matches the Python you installed.

The link opens an external website that is not part of this course. Nothing from it is copied
into the course.
"""


def build() -> dict:
    if PKG.exists():
        for p in sorted(PKG.rglob("*"), reverse=True):
            p.unlink() if p.is_file() else p.rmdir()
    modules_out = []
    for module in MODULES:
        n = module["n"]
        mk = f"m{n:02d}"
        sections = []
        lessons_c = []
        for i, c in enumerate(module["concepts"], 1):
            rel = f"lessons/{mk}/l{i:02d}-{c['slug']}.md"
            write_text(PKG / rel, c["body"].strip() + "\n")
            lessons_c.append(
                {
                    "key": f"{mk}-l{i:02d}",
                    "title": c["title"],
                    "type": "text",
                    "bodyFile": rel,
                    "durationMinutes": c["minutes"],
                }
            )
        sections.append(
            {
                "key": f"{mk}-concepts",
                "title": SECTIONS[0][1],
                "description": module["concepts_description"],
                "lessons": lessons_c,
            }
        )
        nc = len(module["concepts"])
        ex, qz = module["exercises"], module["quiz"]
        rel_ex = f"lessons/{mk}/l{nc + 1:02d}-hands-on-exercises.md"
        rel_qz = f"lessons/{mk}/l{nc + 2:02d}-knowledge-check.md"
        write_text(PKG / rel_ex, ex["body"].strip() + "\n")
        write_text(PKG / rel_qz, qz["body"].strip() + "\n")
        sections.append(
            {
                "key": f"{mk}-practice",
                "title": SECTIONS[1][1],
                "description": "Coding exercises with worked solutions, then a short knowledge "
                "check (multiple choice, true/false and short answer) with an answer key.",
                "lessons": [
                    {
                        "key": f"{mk}-l{nc + 1:02d}",
                        "title": f"Hands-on exercises: {module['title']}",
                        "type": "text",
                        "bodyFile": rel_ex,
                        "durationMinutes": ex["minutes"],
                    },
                    {
                        "key": f"{mk}-l{nc + 2:02d}",
                        "title": f"Knowledge check: {module['title']}",
                        "type": "text",
                        "bodyFile": rel_qz,
                        "durationMinutes": qz["minutes"],
                    },
                ],
            }
        )
        pdf_rel = f"files/{mk}-quick-reference.pdf"
        txt_rel = f"files/{mk}-code-examples.txt"
        cs = module["cheatsheet"]
        pdf_bytes = make_pdf(cs["title"], f"Python Fundamentals - Module {n}", cs["blocks"])
        (PKG / "files").mkdir(parents=True, exist_ok=True)
        (PKG / pdf_rel).write_bytes(pdf_bytes)
        write_text(PKG / txt_rel, code_examples(module))
        rel_cs = f"lessons/{mk}/l{nc + 3:02d}-quick-reference-and-code.md"
        rel_rd = f"lessons/{mk}/l{nc + 4:02d}-official-documentation.md"
        write_text(PKG / rel_cs, cheatsheet_body(module).strip() + "\n")
        write_text(PKG / rel_rd, reading_body(module).strip() + "\n")
        sections.append(
            {
                "key": f"{mk}-resources",
                "title": SECTIONS[2][1],
                "description": "A printable quick-reference PDF, the module's code examples as "
                "plain text, and a pointer to the official Python documentation.",
                "lessons": [
                    {
                        "key": f"{mk}-l{nc + 3:02d}",
                        "title": f"Quick reference and code examples: {module['title']}",
                        "type": "document",
                        "bodyFile": rel_cs,
                        "durationMinutes": 10,
                        "resources": [
                            {
                                "kind": "file",
                                "path": pdf_rel,
                                "title": cs["title"] + " (PDF)",
                                "primary": True,
                                "downloadable": True,
                            },
                            {
                                "kind": "file",
                                "path": txt_rel,
                                "title": f"Module {n} code examples (text)",
                                "downloadable": True,
                            },
                        ],
                    },
                    {
                        "key": f"{mk}-l{nc + 4:02d}",
                        "title": f"Official documentation: {module['title']}",
                        "type": "link",
                        "bodyFile": rel_rd,
                        "durationMinutes": 15,
                        "resources": [
                            {
                                "kind": "link",
                                "url": module["reading"]["url"],
                                "title": module["reading"]["title"],
                                "primary": True,
                            }
                        ],
                    },
                ],
            }
        )
        modules_out.append(
            {
                "key": mk,
                "title": f"{n}. {module['title']}",
                "description": module["description"],
                "sections": sections,
            }
        )
    course = {k: v for k, v in COURSE.items() if k not in ("package",)}
    course["modules"] = modules_out
    manifest = {
        "format": "agnohire-course-package",
        "formatVersion": "1.0",
        "package": COURSE["package"],
        "course": course,
    }
    write_text(PKG / "manifest.json", json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
    return manifest


# ------------------------------------------------------------------------------------ self-check
def check(manifest: dict) -> list[str]:
    """Re-states the importer's documented rules (docs section 9.3 / import_format.py) against the
    generated tree. This script does NOT import or run any application code."""
    problems: list[str] = []
    c = manifest["course"]
    assert 1 <= len(c["code"]) <= 50 and 1 <= len(c["title"]) <= 200
    if len(c.get("summary", "")) > 500:
        problems.append("summary > 500")
    if len(c.get("description", "")) > 10000:
        problems.append("description > 10000")
    if len(c["learningObjectives"]) > 50 or any(len(o) > 300 for o in c["learningObjectives"]):
        problems.append("objectives")
    if len(c.get("duration", "")) > 64:
        problems.append("duration > 64")
    keys: dict[str, set[str]] = {"module": set(), "section": set(), "lesson": set()}
    titles: set[str] = set()
    referenced = {"manifest.json"}
    lessons = 0
    forbidden = {
        "tenant", "tenantid", "institutionid", "user", "userid", "owner", "ownerid", "createdby",
        "updatedby", "membership", "membershipid", "role", "roles", "roleid", "permission",
        "permissions", "authorization", "token", "password", "secret",
    }  # fmt: skip

    def scan(node: object) -> None:
        if isinstance(node, dict):
            for k, v in node.items():
                if k.lower().replace("_", "").replace("-", "") in forbidden:
                    problems.append(f"forbidden key {k}")
                scan(v)
        elif isinstance(node, list):
            for v in node:
                scan(v)

    scan(manifest)

    def add(kind: str, key: str) -> None:
        if not KEY_RE.match(key):
            problems.append(f"bad {kind} key {key}")
        if key.casefold() in keys[kind]:
            problems.append(f"duplicate {kind} key {key}")
        keys[kind].add(key.casefold())

    def lesson_check(lesson: dict) -> None:
        nonlocal lessons
        lessons += 1
        add("lesson", lesson["key"])
        if not 1 <= len(lesson["title"]) <= 200:
            problems.append(f"title length {lesson['key']}")
        if lesson["title"].casefold() in titles:
            problems.append(f"duplicate lesson title {lesson['title']}")
        titles.add(lesson["title"].casefold())
        if lesson["type"] not in ("text", "document", "video", "link"):
            problems.append(f"type {lesson['key']}")
        if "bodyMarkdown" in lesson and "bodyFile" in lesson:
            problems.append(f"both bodies {lesson['key']}")
        bf = lesson.get("bodyFile")
        if bf:
            path = PKG / bf
            if not path.is_file():
                problems.append(f"missing body {bf}")
            else:
                data = path.read_bytes()
                text = data.decode("utf-8")
                if (
                    not bf.endswith(".md")
                    or len(data) > 400 * 1024
                    or len(text) > 100_000
                    or "\x00" in text
                    or len(text.strip()) < 200
                ):
                    problems.append(f"body invalid/too short {bf}")
                referenced.add(bf.casefold())
        if not 0 <= lesson.get("durationMinutes", 0) <= 100_000:
            problems.append(f"duration {lesson['key']}")
        res = lesson.get("resources", [])
        if len(res) > 20 or sum(1 for r in res if r.get("primary")) > 1:
            problems.append(f"resources {lesson['key']}")
        for r in res:
            if not 1 <= len(r["title"]) <= 200:
                problems.append("resource title")
            if r["kind"] == "link":
                if "path" in r or not r["url"].startswith(("http://", "https://")) or " " in r["url"]:
                    problems.append(f"link resource {r}")
            else:
                if "url" in r:
                    problems.append("file resource has url")
                rel = r["path"]
                if not all(SEGMENT_RE.match(s) for s in rel.split("/")):
                    problems.append(f"path segment {rel}")
                p = PKG / rel
                if not p.is_file() or p.stat().st_size == 0:
                    problems.append(f"missing/empty file {rel}")
                    continue
                head = p.read_bytes()[:4096]
                ext = rel.rsplit(".", 1)[-1].lower()
                if ext == "pdf" and not head.startswith(b"%PDF-"):
                    problems.append(f"pdf magic {rel}")
                if ext == "txt":
                    head.decode("utf-8", errors="strict") if len(head) < 4096 else None
                    if b"\x00" in head:
                        problems.append(f"txt NUL {rel}")
                if ext not in ("pdf", "txt"):
                    problems.append(f"unsupported ext {rel}")
                if r.get("primary") and lesson["type"] == "document" and ext != "pdf":
                    problems.append(f"primary type {rel}")
                referenced.add(rel.casefold())

    for m in c["modules"]:
        add("module", m["key"])
        if not m.get("sections"):
            problems.append(f"module without sections {m['key']}")
        for lsn in m.get("lessons", []):
            lesson_check(lsn)
        for s in m["sections"]:
            add("section", s["key"])
            if not s["lessons"]:
                problems.append(f"empty section {s['key']}")
            for lsn in s["lessons"]:
                lesson_check(lsn)
    if lessons > 500:
        problems.append("too many lessons")
    for p in PKG.rglob("*"):
        if p.is_file() and p.relative_to(PKG).as_posix().casefold() not in referenced:
            problems.append(f"unreferenced file {p.relative_to(PKG).as_posix()}")
    return problems


def make_zip() -> Path:
    DIST.mkdir(parents=True, exist_ok=True)
    target = DIST / ZIP_NAME
    files = sorted(
        (p for p in PKG.rglob("*") if p.is_file()),
        key=lambda p: (p.name != "manifest.json" or p.parent != PKG, p.relative_to(PKG).as_posix()),
    )
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in files:
            info = zipfile.ZipInfo(p.relative_to(PKG).as_posix(), (2026, 12, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            info.create_system = 3
            z.writestr(info, p.read_bytes())
    return target


def reports(manifest: dict, zip_path: Path, problems: list[str]) -> None:
    from reportgen import write_reports

    write_reports(ROOT, PKG, manifest, zip_path, problems, REPORTS)


if __name__ == "__main__":
    mf = build()
    probs = check(mf)
    if probs:
        print("SELF-CHECK PROBLEMS:")
        for p in probs:
            print(" -", p)
        sys.exit(1)
    zp = make_zip()
    reports(mf, zp, probs)
    digest = hashlib.sha256(zp.read_bytes()).hexdigest()
    (DIST / (ZIP_NAME + ".sha256")).write_text(f"{digest}  {ZIP_NAME}\n")
    print("OK", zp, zp.stat().st_size, "bytes", digest)
