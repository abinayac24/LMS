"""Writes the three delivery reports from the generated manifest (counts are computed, not typed)."""

import hashlib
import zipfile
from pathlib import Path


def _w(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.replace("\r\n", "\n").encode("utf-8"))


def _lessons(manifest: dict) -> list[tuple[str, str, dict]]:
    out = []
    for m in manifest["course"]["modules"]:
        for lsn in m.get("lessons", []):
            out.append((m["key"], "", lsn))
        for s in m["sections"]:
            for lsn in s["lessons"]:
                out.append((m["key"], s["key"], lsn))
    return out


def write_reports(
    root: Path, pkg: Path, manifest: dict, zip_path: Path, problems: list[str], out: Path
) -> None:
    course = manifest["course"]
    lessons = _lessons(manifest)
    sections = [s for m in course["modules"] for s in m["sections"]]
    file_res = sum(1 for _, _, lsn in lessons for r in lsn.get("resources", []) if r["kind"] == "file")
    link_res = sum(1 for _, _, lsn in lessons for r in lsn.get("resources", []) if r["kind"] == "link")
    minutes = sum(lsn.get("durationMinutes", 0) for _, _, lsn in lessons)
    by_type: dict[str, int] = {}
    for _, _, lsn in lessons:
        by_type[lsn["type"]] = by_type.get(lsn["type"], 0) + 1
    zbytes = zip_path.read_bytes()
    sha = hashlib.sha256(zbytes).hexdigest()
    with zipfile.ZipFile(zip_path) as z:
        entries = z.infolist()
        uncompressed = sum(i.file_size for i in entries)
        names = [i.filename for i in entries]
    md_files = [n for n in names if n.endswith(".md")]
    pdfs = [n for n in names if n.endswith(".pdf")]
    txts = [n for n in names if n.endswith(".txt")]
    largest = max(entries, key=lambda i: i.file_size)

    import re

    n_ex = n_q = n_mc = n_tf = n_sa = 0
    for f in sorted(pkg.glob("lessons/*/*hands-on-exercises.md")):
        n_ex += len(re.findall(r"^\*\*\d+\. [A-Z]", f.read_text(encoding="utf-8"), re.M))
    for f in sorted(pkg.glob("lessons/*/*knowledge-check.md")):
        t = f.read_text(encoding="utf-8").split("## Answer key")[0]
        parts = re.split(r"^## ", t, flags=re.M)
        for part in parts:
            c = len(re.findall(r"^\*\*Q\d+\.", part, re.M))
            if part.startswith("Multiple choice"):
                n_mc += c
            elif part.startswith("True or false"):
                n_tf += c
            elif part.startswith("Short answer"):
                n_sa += c
    n_q = n_mc + n_tf + n_sa
    # ----------------------------------------------------------------------------- structure
    lines = [
        f"# Course structure report: {course['title']} ({course['code']})",
        "",
        f"Package: `{zip_path.name}` (SHA-256 `{sha}`)",
        "",
        "| Item | Count |",
        "|------|-------|",
        f"| Modules | {len(course['modules'])} |",
        f"| Sections | {len(sections)} |",
        f"| Lessons | {len(lessons)} |",
        "| Lessons by type | " + ", ".join(f"{k}: {v}" for k, v in sorted(by_type.items())) + " |",
        f"| File resources (PDF and text) | {file_res} |",
        f"| Link resources | {link_res} |",
        f"| Markdown lesson bodies | {len(md_files)} |",
        f"| Estimated study time | {minutes} minutes ({minutes / 60:.1f} hours) |",
        "",
        "Learning objectives of the course:",
        "",
    ]
    lines += [f"{i}. {o}" for i, o in enumerate(course["learningObjectives"], 1)]
    lines += ["", "## Modules, sections and lessons", ""]
    for m in course["modules"]:
        lines.append(f"### {m['title']}  (`{m['key']}`)")
        lines.append("")
        lines.append(m["description"])
        lines.append("")
        for s in m["sections"]:
            lines.append(f"- **Section: {s['title']}** (`{s['key']}`)")
            for lsn in s["lessons"]:
                extra = ""
                res = lsn.get("resources", [])
                if res:
                    extra = " - resources: " + "; ".join(
                        f"{r['kind']}: {r.get('path') or r.get('url')}" + (" [primary]" if r.get("primary") else "")
                        for r in res
                    )
                lines.append(
                    f"  - `{lsn['key']}` [{lsn['type']}, {lsn.get('durationMinutes', 0)} min] "
                    f"{lsn['title']}{extra}"
                )
        lines.append("")
    lines += [
        "## Assessment content",
        "",
        "The manifest format has no assessment structure, so exercises and knowledge checks are "
        "ordinary Markdown text lessons. Each module has:",
        "",
        "- a **Hands-on exercises** lesson with 6-9 coding exercises and worked solutions, and",
        "- a **Knowledge check** lesson with 6 multiple-choice, 2 true/false and 2 short-answer "
        "questions, followed by an answer key.",
        "",
        f"Across the course that is {n_q} knowledge-check questions ({n_mc} multiple choice, "
        f"{n_tf} true/false, {n_sa} short answer) and {n_ex} coding exercises. Marking and "
        "scoring are not automated.",
    ]
    _w(out / "course-structure-report.md", "\n".join(lines) + "\n")

    # ----------------------------------------------------------------------------- compat
    compat = f"""# Import compatibility report

Package `{zip_path.name}`: format `{manifest['format']}` version `{manifest['formatVersion']}`.
Compared with the importer code (`backend/app/modules/lms/import_format.py`,
`services/zip_reader.py`, `filetypes.py`, `content_rules.py`) and section 9 of
`docs/CONTENT_IMPORT_EXECUTION_READINESS.md`.

> **Not executed.** The package has not been uploaded, validated by the application or imported.
> The checks below were done by reading the importer code and by a standalone script
> (`src/build.py`, function `check`) that restates those rules. That script imports no
> application code. The importer's own validation will be the first real test.

## Package layout

```
manifest.json
lessons/mNN/lNN-<slug>.md      ({len(md_files)} lesson body files, UTF-8 Markdown)
files/mNN-quick-reference.pdf  ({len(pdfs)} PDFs)
files/mNN-code-examples.txt    ({len(txts)} text files)
```

- `manifest.json` is at the ZIP root (required, `MANIFEST_NAME`).
- {len(entries)} entries, {uncompressed:,} bytes uncompressed, {len(zbytes):,} bytes compressed.
  Importer defaults: at most 2000 entries, 100 MB per file, 1 GB total, ratio 100. The largest
  entry is `{largest.filename}` at {largest.file_size:,} bytes.
- Every path segment matches `[A-Za-z0-9][A-Za-z0-9._-]{{0,127}}`, depth is 3 or less, there are
  no spaces, no directory entries, no absolute or `..` paths, no encryption, no ZIP64, deflate
  only.
- **Every file is referenced by the manifest.** The importer rejects unreferenced entries
  (`UNREFERENCED_ENTRY`), so no README, licence or attribution file is inside the ZIP. Those
  reports are delivered next to it.

## Manifest fields used (and nothing else)

| Manifest field | Used for |
|----------------|----------|
| `format`, `formatVersion` | `agnohire-course-package`, `1.0` |
| `package.title/description/generator/exportedAt` | informational |
| `course.code` | `{course['code']}` (1-50 characters; check it does not already exist in the institution) |
| `course.title/summary/description` | within the 200 / 500 / 10,000 limits |
| `course.learningObjectives` | {len(course['learningObjectives'])} items, each at most 300 characters |
| `course.duration` | `{course['duration']}` |
| `course.modules[]` | {len(course['modules'])} modules (limit 200), keys `m01`..`m10` |
| `module.sections[]` | {len(sections)} sections (limit 100 per module); no loose module lessons |
| `section.lessons[]` | {len(lessons)} lessons in total (limit 500) |
| lesson `key/title/type/bodyFile/durationMinutes` | type is `text`, `document` or `link` |
| lesson `resources[]` | {file_res} file and {link_res} link resources (limit 20 per lesson) |
| resource `kind/path/url/title/primary/downloadable` | per the importer schema |

Not used: `categoryCode` and `thumbnailUrl` (optional; a category must already exist and nothing
is invented), `bodyMarkdown` (all bodies use `bodyFile`), `extensions`, and no `video` lessons.
No forbidden identity keys (tenant, user, role, permission, token, password...) appear anywhere.

## Rule-by-rule check

| Importer rule | How the package meets it |
|---------------|--------------------------|
| Keys match `[A-Za-z0-9][A-Za-z0-9._-]{{0,63}}` and are unique per kind | module `mNN`, section `mNN-concepts/practice/resources`, lesson `mNN-lNN` |
| Lesson has `bodyMarkdown` or `bodyFile`, not both | `bodyFile` only |
| `bodyFile` is a `.md` file, UTF-8, at most 400 KB, at most 100,000 characters, no NUL | all {len(md_files)} bodies are well below the limits |
| At most one `primary` resource per lesson | one per document or link lesson |
| `file` resource: `path` and no `url`; `link`: `url` and no `path` | as required |
| URLs are absolute http(s) without whitespace | {link_res} links to docs.python.org |
| Supported file types and magic bytes | `.pdf` starts with `%PDF-`; `.txt` is UTF-8 without NUL; no other types |
| Primary file of a `document` lesson must be a document file | primary file is the PDF |
| No duplicate attachment in one lesson | each lesson attaches distinct files |
| At most 500 lessons, 200 modules, 100 sections per module | {len(lessons)}, {len(course['modules'])}, 3 |
| Unknown fields are ignored; forbidden identity fields are rejected | none present |

## What the importer will do with it

The importer creates a **draft** course. Nothing is published automatically: lesson content is
saved as draft revisions, so a person with `course.publish` must review and publish. Document
lessons are importable as drafts and become publishable because each has a primary PDF. Link
lessons become publishable because each has a primary link.

## Compatibility notes and limits

- **No assessment schema exists** in format 1.0, so quizzes and exercises are Markdown text. No
  unsupported structure was invented.
- **`.py` is not an allowed file type**, so code examples are `.txt` (plain text) and also appear
  inline in the lessons as fenced code blocks.
- The course code `{course['code']}` and the title must be free in the target institution
  (`COURSE_CODE_EXISTS` is a retryable failure). Change `course.code` in `manifest.json` and
  rebuild if needed.
- The lesson Markdown renders raw HTML as text and images as text in the LMS viewer, so the
  lessons use only plain Markdown: headings, lists, tables, bold, inline code and fenced code.
- The external documentation links point to docs.python.org. They are links only; nothing was
  fetched or copied from them.
- Self-check result: {"no problems found" if not problems else "; ".join(problems)}.
"""
    _w(out / "import-compatibility-report.md", compat)

    # ----------------------------------------------------------------------------- attribution
    links = []
    for m in course["modules"]:
        for s in m["sections"]:
            for lsn in s["lessons"]:
                for r in lsn.get("resources", []):
                    if r["kind"] == "link":
                        links.append((m["title"], r["title"], r["url"]))
    rows = "\n".join(f"| {a} | {b} | {c} |" for a, b, c in links)
    attribution = f"""# Dataset attribution and licensing report

Dataset: {course['title']} ({course['code']}), format `{manifest['format']}` {manifest['formatVersion']}.

## Summary

| Question | Answer |
|----------|--------|
| Is third-party text, code, images or video included in the package? | **No.** |
| Are openly licensed materials incorporated? | **No**, so no attribution notices are required inside the package. |
| Who wrote the lessons, exercises, quizzes, code examples and PDFs? | Written originally for this course by the course builder (an AI assistant working for the project owner). |
| Who owns the content and under what licence will it be shared? | **Owner decision.** No licence was chosen. The owner should state the licence (for example all rights reserved to the institution, or an open licence) before ingestion. |

## Original material

- {len(md_files)} Markdown lesson bodies, {len(pdfs)} quick-reference PDFs (generated by the
  dependency-free script `src/pdfmaker.py`) and {len(txts)} code-example text files (extracted
  from the lesson code blocks by `src/build.py`).
- All explanations, examples, exercises, solutions, quiz questions and answer keys were written
  from scratch. Short code snippets use ordinary Python constructs (for example factorial,
  squares, word counts, bank-account and shape classes) that are standard teaching examples; no
  passage was copied from any book, course, website or dataset.
- No external datasets, images, videos, fonts or sample files are used. The PDFs use the
  standard built-in PDF fonts (Helvetica, Courier), so no font files are embedded.

## External references (links only)

Each module ends with a link lesson that points to the official Python documentation. These are
**hyperlinks, not incorporated content**: nothing from these pages was copied into the package.

| Module | Link title | URL |
|--------|-----------|-----|
{rows}

The Python documentation is published by the Python Software Foundation under the Python
Software Foundation licence terms (see https://docs.python.org/3/license.html). Because only a
link is used, no licence obligations are triggered. If the owner later wants to copy or adapt
text from those pages, the licence terms and attribution must be reviewed first.

## Names and trademarks

"Python" and the Python logo are trademarks of the Python Software Foundation. The course uses
the name descriptively (as the subject being taught) and does not use the logo.

## Outstanding checks for the owner

1. Choose the licence and copyright holder for the dataset.
2. Confirm that linking to docs.python.org is acceptable under institution policy.
3. Review the content for fit with the intended audience before publishing.
4. Availability of the links was checked once when the package was built (HTTP status from
   docs.python.org: 200 for nine links; the Built-in Types link answered 301, a redirect). Links
   can change later, so re-check before publishing.
"""
    _w(out / "attribution-and-licensing-report.md", attribution)
