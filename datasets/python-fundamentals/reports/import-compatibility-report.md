# Import compatibility report

Package `python-fundamentals-agnohire-course-package-v1.0.zip`: format `agnohire-course-package` version `1.0`.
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
lessons/mNN/lNN-<slug>.md      (67 lesson body files, UTF-8 Markdown)
files/mNN-quick-reference.pdf  (10 PDFs)
files/mNN-code-examples.txt    (10 text files)
```

- `manifest.json` is at the ZIP root (required, `MANIFEST_NAME`).
- 88 entries, 303,651 bytes uncompressed, 112,838 bytes compressed.
  Importer defaults: at most 2000 entries, 100 MB per file, 1 GB total, ratio 100. The largest
  entry is `manifest.json` at 41,695 bytes.
- Every path segment matches `[A-Za-z0-9][A-Za-z0-9._-]{0,127}`, depth is 3 or less, there are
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
| `course.code` | `PYF-101` (1-50 characters; check it does not already exist in the institution) |
| `course.title/summary/description` | within the 200 / 500 / 10,000 limits |
| `course.learningObjectives` | 10 items, each at most 300 characters |
| `course.duration` | `About 26 hours` |
| `course.modules[]` | 10 modules (limit 200), keys `m01`..`m10` |
| `module.sections[]` | 30 sections (limit 100 per module); no loose module lessons |
| `section.lessons[]` | 67 lessons in total (limit 500) |
| lesson `key/title/type/bodyFile/durationMinutes` | type is `text`, `document` or `link` |
| lesson `resources[]` | 20 file and 10 link resources (limit 20 per lesson) |
| resource `kind/path/url/title/primary/downloadable` | per the importer schema |

Not used: `categoryCode` and `thumbnailUrl` (optional; a category must already exist and nothing
is invented), `bodyMarkdown` (all bodies use `bodyFile`), `extensions`, and no `video` lessons.
No forbidden identity keys (tenant, user, role, permission, token, password...) appear anywhere.

## Rule-by-rule check

| Importer rule | How the package meets it |
|---------------|--------------------------|
| Keys match `[A-Za-z0-9][A-Za-z0-9._-]{0,63}` and are unique per kind | module `mNN`, section `mNN-concepts/practice/resources`, lesson `mNN-lNN` |
| Lesson has `bodyMarkdown` or `bodyFile`, not both | `bodyFile` only |
| `bodyFile` is a `.md` file, UTF-8, at most 400 KB, at most 100,000 characters, no NUL | all 67 bodies are well below the limits |
| At most one `primary` resource per lesson | one per document or link lesson |
| `file` resource: `path` and no `url`; `link`: `url` and no `path` | as required |
| URLs are absolute http(s) without whitespace | 10 links to docs.python.org |
| Supported file types and magic bytes | `.pdf` starts with `%PDF-`; `.txt` is UTF-8 without NUL; no other types |
| Primary file of a `document` lesson must be a document file | primary file is the PDF |
| No duplicate attachment in one lesson | each lesson attaches distinct files |
| At most 500 lessons, 200 modules, 100 sections per module | 67, 10, 3 |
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
- The course code `PYF-101` and the title must be free in the target institution
  (`COURSE_CODE_EXISTS` is a retryable failure). Change `course.code` in `manifest.json` and
  rebuild if needed.
- The lesson Markdown renders raw HTML as text and images as text in the LMS viewer, so the
  lessons use only plain Markdown: headings, lists, tables, bold, inline code and fenced code.
- The external documentation links point to docs.python.org. They are links only; nothing was
  fetched or copied from them.
- Self-check result: no problems found.
