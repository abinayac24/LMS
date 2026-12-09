# Python Fundamentals: application validation report

Date: 2026-12-01. Package: `dist/python-fundamentals-agnohire-course-package-v1.0.zip`
SHA-256 (verified before and after): `6018675c5bd8db525ff3479df0f788f9b8dfb8ec042ba5e5b26b4f7db56d5cfd`

## 1. What kind of check each result is

| Kind | What it is | Result |
|---|---|---|
| **A. Application validator functions** | The application's own functions, imported from `backend/app` and called in the same order as `run_validation`. | **PASS, 0 errors** |
| B. Standalone checks | My earlier build self-check, snippet runs, output comparison, ZIP/PDF structure checks. They import no application code. | Pass (not evidence of A) |
| C. Full application validation job | `run_validation` as the worker runs it: claim row, heartbeat, re-authorise, audit. Needs a database row and a job user. | **NOT RUN** (needs the database) |
| D. Database import | `import_course`: creates the draft course. | **NOT RUN, by instruction** |

Result A must not be read as C or D. A passing A means the package passes every rule the application applies to the archive and manifest. It does not show that an import will succeed (see section 5).

## 2. Validation entry points

- Worker task `validate_import_package` (`workers/settings.py`) calls `workers/imports.py::validate_package`, which calls `services/import_validation.py::run_validation(job, storage, import_id, limits)`.
- The package rules are in `modules/lms/import_format.py` (`parse_manifest`, `check_manifest`) and `modules/lms/services/zip_reader.py` (`inspect_archive`, `stream_entry`, `normalize_entry_path`).
- Extraction content checks are `import_validation._check_extracted` (magic bytes through `filetypes.file_type_for(...).matches`, UTF-8 Markdown through `content_rules.clean_markdown`).
- `run_validation` as a whole needs a `ContentImport` row, a `JobAuthorization` and storage (database, authorisation, audit). The functions it calls for the package itself need only an `ObjectStorage`. `zip_reader.py` states that none of its functions touch the database or authorisation.

## 3. How check A was run

- The driver is `validation/run_real_validator.py`. It re-implements no rule. It calls `ZipLimits.from_settings(Settings())`, `inspect_archive`, `read_entry_bytes`, `parse_manifest`, `check_manifest`, `import_validation._roles`, `_extract` and `_check_extracted` against a temporary `LocalDiskStorage`.
- It ran in a throw-away container of the project's backend image (`agnohire-lms-backend`, Python 3.12.16) with `--network none`, the `backend/app` folder and the ZIP mounted read-only, and placeholder values for the required settings (`DATABASE_URL` pointed at an unused address that was never contacted; no real credentials were used or requested).
- Not exercised: claim, heartbeat, `job.revalidate()`, the audit row, anything that writes to the database. No course, import record or job was created.
- Limits used (application defaults): 2000 entries, 100 MB per file, 1024 MB total, ratio 100, depth 8, path 240 characters, manifest 1 MB.
- Raw output: `validation/application-validator-result.json`.

## 4. Result of check A (no errors at any stage)

| Stage | Outcome |
|---|---|
| `inspect_archive` (central directory, names, methods, sizes, ratio, overlap, path rules) | OK. 88 entries, 88 files, 303,651 bytes uncompressed, 0 issues |
| `manifest.json` at archive root | OK |
| `parse_manifest` (schema, forbidden keys, format version) | OK. 0 issues |
| `check_manifest` (duplicate keys, MISSING_FILE, TYPE_NOT_ALLOWED, PRIMARY_TYPE_MISMATCH, UNREFERENCED_ENTRY, limits) | OK. 0 issues |
| Extract to staging and `_check_extracted` (size, CRC, PDF magic bytes, text, UTF-8 Markdown) | OK. 88 of 88 |

Application summary of the package: format `agnohire-course-package` 1.0; modules 10; sections 30; lessons 67; file resources 20; link resources 10; roles 20 resource files and 67 body files. Manifest SHA-256 `896b24a4454946e3b37e1c0069815e71ccf43f7f4c963444ca6efd5730a99a0f`.

**Exact list of validation errors: none.**

## 5. Compatibility review

Verified from the manifest (read directly) and the application's counts:

- **Modules:** 10, in order 1 Introduction to Python, 2 Variables and Data Types, 3 Operators and Expressions, 4 Conditional Statements, 5 Loops, 6 Functions, 7 Lists, Tuples and Dictionaries, 8 Object-Oriented Programming, 9 Exception Handling, 10 File Handling. Each has 3 sections (`-concepts`, `-practice`, `-resources`); no loose lessons.
- **Lessons:** 67 = 47 `text` + 10 `document` + 10 `link`. Concepts sections hold 27 text lessons, practice sections 20 (exercises + knowledge check), resources sections 10 document + 10 link.
- **Assessment content:** 75 exercises (pattern `**N. Title`) and 100 knowledge-check questions (pattern `**QN.`) counted from the Markdown bodies. They are ordinary text lessons. **They will not become scored quizzes**: the importer has no assessment schema, the lesson types are only text, document, video and link, and nothing grades them. Answer keys are visible in the lesson text.
- **Files:** 10 PDFs (primary, downloadable, on `document` lessons) and 10 TXT code files (non-primary, downloadable). `pdf` is a `document` file type and passed the document primary check; `txt` is allowed with category `other` and passed the text content check. 0 unreferenced files, 0 missing files.
- **Links:** 10 absolute https links to docs.python.org, one primary link per link lesson. The application checks URL syntax, not that the page exists.
- **Draft-course compatibility:** `import_course` creates a draft course and draft lesson revisions only; it never publishes. The manifest contains no forbidden identity or permission keys and no `categoryCode`.
- **Duration:** lesson minutes sum to 1,547 (about 25.8 hours); the course field says "About 26 hours". Consistent.

Expected, non-error behaviour at import time (from reading `import_course.py`, not run):
- A warning `PACKAGE_METADATA_NOT_STORED`: the `package` block is kept in the import report only.
- The course code is stored upper-case; `PYF-101` is already upper-case.
- `create_course` runs under the importing user's role. A scoped role (for example Department Head) that cannot create a course without a department fails with `IMPORT_PERMISSION_DENIED`. An institution-wide admin is needed.
- Files are copied into the course as `content_files` through the normal file rules.

## 6. Remaining issues

1. **Python 3.12.** The course targets Python 3.10 or newer. On the backend image's Python 3.12.16 (Linux), all 37 lesson snippet groups run without error and all 138 output blocks match (0 mismatches). Earlier runs were on Python 3.13 on Windows. Python 3.10 and 3.11 were not tested; the `match` statement in module 4 is the only 3.10 feature, and 3.12 passing does not prove 3.10 or 3.11. These are standalone checks, not application checks.
2. **Windows path display.** One output block shows `data/report.txt`; Windows prints `data\report.txt`. On Linux/3.12 the block matches, so this is a platform difference in the display, not a content error. No change needed.
3. **Documentation URL redirect.** Earlier (curl, once) 9 links returned 200 and the Built-in Types page (`https://docs.python.org/3/library/stdtypes.html`) returned 301. I tried to re-check today but this shell had no outbound network (all 10 returned no connection), so links are **not** re-verified today. A 301 redirect still works for readers. It is optional to update the URL to the redirect target.
4. **Ownership and licence.** Undecided. The content is original and contains no third-party material, but no copyright holder or licence is declared anywhere in the package, and the importer has no field for them. The owner must decide before publishing. The attribution report lists this as open.
5. **`PYF-101`.** Nothing in the package requires changing it. The application can reject it only at import time with `COURSE_CODE_EXISTS` if that code already exists in the target institution. That cannot be checked without database access, which this task does not permit. If the owner knows of a clash, change `course.code`, rebuild and publish a new package with a new hash.

## 7. Readiness

- **Package validation (check A): passes with no errors.**
- **Ready for a controlled import: yes, subject to these conditions that I could not verify.** (1) `PYF-101` is unused in the target institution. (2) The importing user holds `course.content.manage`-level import rights and can create a course institution-wide. (3) The owner accepts that quizzes and exercises are plain text. (4) The owner decides the licence. (5) The full job validation (check C) has not run; it will run when the package is uploaded, and it adds only database-side steps (claim, authorisation, audit).
- No correction to the package is required.

## 8. Integrity

- The ZIP and its `.sha256` file were not modified. SHA-256 matched the expected value before the check and after.
- No existing file in `src/`, `package/`, `dist/` or `reports/` was changed. The only new files are in `validation/`.
- The importer, schema, migrations, authentication, RLS, existing courses and customer data were not touched. No database connection was made and no credentials were used. No import job, course or publication was created. The backend test suite was not run.
