# Content import execution readiness (Phase 1, Step 2)

Status tags: **VERIFIED** (read in code/compose in this task), **IMPLEMENTED** (changed in this task, not executed), **ASSUMPTION**, **OWNER DECISION**.

> Nothing in this step was run: no containers, tests, builds or migrations (task rule). All new code and tests are **written, not run**. Run the Phase 1 test set before relying on them.

## 1. Audit and outbox design

**Verified behaviour.** `crud/toolkit.py::audit()` calls `record_audit` (one `audit_events` row) and, when `outcome == "success"`, `emit_event` (one `outbox_events` row) in the caller's transaction. Refusals are audited but never emitted. Phase 1 Step 1 services call `audit()` once per created course/module/section/lesson/draft save. A 500-lesson import would therefore write ~500 audit rows and ~500 outbox events, which the worker would then dispatch one by one.

**Implemented design.**
- `app/modules/audit/bulk.py` adds `BulkAuditCollector(import_id)`.
- `AuthContext` gains an optional field `audit_collector` (default `None`). Only the job-context builder sets it. Request contexts (`api/deps.py::build_auth_context`) never do, so every API call audits exactly as before. No global state, no request sniffing.
- `audit()` asks the collector first: `if ctx.audit_collector is not None and collector.absorb(...): return`.
- The collector absorbs only **successful** events in an explicit allow-list: `lms.course.created`, `lms.module.created`, `lms.section.created`, `lms.lesson.created`, `lms.lesson.draft_saved`. It counts them per action (and remembers the course id).
- Never absorbed: any `outcome != "success"` (refusals, `auth.permission_denied` from the authorizer, which is written by the authorizer itself and does not pass through the collector), publishing, deleting, restoring, role/permission changes, file access, and every action not in the list.
- `collector.flush_summary(session, tenant_id, actor_user_id, meta, outcome, course_id, reason, extra)` writes **one** audit row `lms.course.imported` (entity `course`, actor = importing user, tenant, metadata `importId`, `courseId`, per-action `counts`, `absorbedEvents`, plus `extra`) and, on success, **one** outbox event with the same action. `outcome="failed"` writes the audit row only (consistent with refusals; the DB check allows `success|denied|failed`). It resets the collector, so use one per course or call it once per course.
- Result per imported course: 1 audit row + 1 outbox event instead of N.

**Limits.** The summary is only as complete as the caller makes it: the importer must call `flush_summary` once per course, also on failure (in the same transaction as the work, or in a separate one after a rollback). Absorbed events are counted, not individually recorded; per-lesson history remains available through lesson revisions (`created_by`, revision rows).
**OWNER DECISION (minor):** whether `lms.course.created` should additionally stay as its own event. Default chosen: absorbed (the summary carries the course id).

## 2. Worker file-volume access

**Verified.**

| | dev (`docker-compose.yml`) | prod (`docker-compose.prod.yml`) |
|---|---|---|
| Volume | named `lms_files` | named `lms_files` |
| Backend mount | `lms_files:/srv/var/storage` | `lms_files:/srv/var/storage` |
| Storage root setting | not set in env; default `STORAGE_LOCAL_ROOT=./var/storage`, WORKDIR `/srv` -> `/srv/var/storage` | `STORAGE_LOCAL_ROOT=/srv/var/storage` (absolute) |
| Worker mount (before) | **none** | **none** |

Both services use the same image and the shared `*backend-env`, so they resolve the same root path once the volume is mounted. Neither image sets a non-root `USER` (both run as root), so file permissions match. The dev worker bind-mounts only `./backend/app`.

**Implemented (smallest change).** One line added to each `worker` service: `lms_files:/srv/var/storage`. The existing named volume is reused (no new volume, no new top-level volume entry, no path or key convention changed, no S3). Existing data in the volume is untouched.
**To take effect:** recreate the worker (`docker compose up -d worker`); not done here.
**Known caveat (ASSUMPTION):** if production runs the API and the worker on different hosts, a local named volume cannot be shared. This task keeps local disk as required; multi-host needs the not-yet-approved S3 adapter.

## 3. Job authorization lifecycle

**Verified.** `Authorizer` memoizes grants per instance (`_grants`) and also reads a Redis cache that grant changes invalidate (`invalidate_user/invalidate_tenant`). A context built once at job start therefore never sees a role being revoked. PostgreSQL runs at the default READ COMMITTED level, so a query inside a long transaction sees changes committed meanwhile.

**Implemented** in `services/job_context.py`:
1. `JobAuthorization.start(session, settings, tenant_id, user_id, permissions, redis, meta, audit_collector)`: binds the session with `bind_tenant` (forced RLS), checks the tenant is `active`, re-reads membership + account (`active`, not awaiting the first-login password change), builds the `AuthContext`, requires each listed permission through the normal authorizer. Returns an object whose `.ctx` is the context.
2. `await job.revalidate()` before each **logical chunk** (a course, or every N lessons): repeats the tenant/membership/account checks, replaces `ctx.authz` with a **fresh** authorizer (new object, so revocations are visible; Redis cache or database), and re-requires the job's permissions. Raises `TenantError`/`ForbiddenError`; the job must stop and mark itself failed.
3. Service calls inside a chunk do **not** re-query authorization. They keep their own existing scope checks (`course_for`, `check_placement_scope`, ...) against the context's current authorizer.
- Tenant and user ids come only from the job's trusted record; nothing in an uploaded package (tenant ids, roles, permissions) is read for authorization.
- `build_job_context(...)` is kept as a start-only wrapper (Phase 1 Step 1 API).

**Limits / not done.**
- There is no token or login session in a job, so nothing is refreshed or extended and no new authentication flow was invented. Revalidation reads live DB state instead.
- If `authz.require` denies, the existing authorizer behaviour applies: it rolls back the open transaction and writes one `auth.permission_denied` audit row. So revalidate at a **chunk boundary after committing the previous chunk**.
- The importer must commit per chunk; a single multi-hour transaction would also hold locks (`course_for(lock=True)` takes the course row lock) and defeat the revalidation point.

## 4. Remaining reusable operations for the first (draft-course) importer

First importer scope: create course, modules, sections, lessons, save drafts, attach resource files.

| Need | Source | Status / reason |
|---|---|---|
| Create course | `lms/services/courses.py` | Done (Step 1). Carries every field the importer needs (title, code, summary, description, category, department, campus, objectives, duration, thumbnail), so **course update is not needed**. |
| Create module / section / lesson | `services/structure.py`, `services/lessons.py` | Done. Items are appended with `next_position`, so imported order = creation order: **reorder is not needed**. |
| Save draft + resource rows | `services/revisions.py::save_draft` | Done. Lesson resources (links, file references) are written by `save_draft`/`add_resources` via `ResourceIn`, so **no separate resource-management service is needed**. `check_file_resources` (`lms/resource_rules.py`) requires each file to be `ready` and `course_id == this course`. |
| Publish | `lms/revisions.py::publish_draft`, `courses.py::publish_course` | **Not needed**: the first importer creates draft courses only (publishing stays a human step with `course.publish`). |
| **Register a file from bytes already on disk** | `lms/files.py` (`declare_file` l.196, `upload_part` l.255, `complete_file` l.332) | **Needed, not extracted.** Handlers are HTTP-bound (`request`, `storage_for(request)`, `request.stream()`), tied to a course, and `content_files.course_id` is NOT NULL, so file rows can only be created after the course exists. A job needs a service that, given a storage key/bytes, performs the declare + assemble + magic-byte check + sha256 + `ready` steps without a request. This is explicitly out of scope here ("do not extract file-upload operations"), so it is the first Phase 2 task. |

If the first importer ships **without** files (text/link/video-URL lessons only), no further extraction is required.

## 5. Files added or modified

Added: `backend/app/modules/audit/bulk.py`, `docs/CONTENT_IMPORT_EXECUTION_READINESS.md`.
Modified:
- `backend/app/authz/context.py` (optional `audit_collector` field, default `None`)
- `backend/app/modules/crud/toolkit.py` (collector check at the top of `audit()`)
- `backend/app/modules/lms/services/job_context.py` (`JobAuthorization`, `revalidate`, collector parameter; `build_job_context` kept)
- `backend/tests/integration/test_lms_services.py` (three tests appended, not run)
- `docker-compose.yml`, `docker-compose.prod.yml` (worker volume line)

No migrations, tables, routes, response formats, storage code or frontend changes.

## 6. Known limitations

- Nothing executed; new code unrun and unlinted (run `ruff`, `mypy app`, the Phase 1 test set including `test_lms_services.py`).
- Only successful routine create events are summarised; the allow-list is a code constant and must be reviewed if new service operations are added.
- No refresh of an authentication token exists or was created; long platform-side uploads still face the 30-minute platform token (separate, Phase 3).
- Worker volume sharing works for a single Docker host only.
- A denied revalidation rolls back and audits through the existing authorizer path.
- Import idempotency / external keys / import tables are not built (Phase 2).

## 7. Readiness for Phase 2

**Ready** for a draft-course importer that creates course/module/section/lesson/draft content: services (Step 1), summary audit, per-chunk authorization, and a shared worker volume all exist.
**Blockers before Phase 2 can attach files:** (1) request-free file registration service (section 4); (2) a decision where uploaded import packages live before a course exists (they cannot be `content_files`); (3) recreate the worker so the new mount is active, then run the test set; (4) owner decisions from the blueprint that gate later phases (platform roles, licence policy, default visibility, production storage).


---

# Phase 2 Step 2: package format, validation and safe extraction

> **Status: IMPLEMENTED, NOT EXECUTED.** This step was written without running Ruff, mypy, tests, Docker or migrations (task rule). Nothing in this section is verified until the checks listed under "Verification still required" have been run. Evidence tags: *implemented* = code exists; *verified* = executed and passed (nothing is verified yet).

## 9. Import package format (`agnohire-course-package`, version 1.x)

A package is a ZIP with `manifest.json` at its root plus the files the manifest references. Code: `backend/app/modules/lms/import_format.py`.

### 9.1 Compatibility
- `format` must equal `agnohire-course-package`. `formatVersion` is `MAJOR.MINOR` (`1.0`).
- A reader supports MAJOR 1. Another major is rejected (`UNSUPPORTED_VERSION`). Any MINOR of major 1 is accepted.
- Unknown fields are **ignored** (forward compatibility). Vendor data goes under the optional top-level `extensions` object; it is never stored or interpreted. Required fields are never added within a major version.

### 9.2 Trust rules
Nothing in a manifest is an identity or an authorization. Keys that look like tenant, user, owner, role, permission, membership, token, password or secret data are **rejected anywhere in the document** (`FORBIDDEN_FIELD`) instead of silently ignored, so authors learn the data is not used. The importing tenant, user and permissions come only from the trusted import record (`content_imports.created_by`, the bound tenant) and `JobAuthorization`.

### 9.3 Manifest fields

| Path | Req. | Type / limits |
|---|---|---|
| `format` | yes | `"agnohire-course-package"` |
| `formatVersion` | yes | `"1.0"` style string |
| `package.title/description/generator/exportedAt` | no | informational only |
| `extensions` | no | object, ignored |
| `course.code` | yes | 1-50 chars (uppercased on creation later) |
| `course.title` | yes | 1-200 |
| `course.summary` | no | <= 500 |
| `course.description` | no | <= 10,000 |
| `course.learningObjectives` | no | list of <= 50 strings, each <= 300 |
| `course.duration` | no | <= 64 |
| `course.thumbnailUrl` | no | absolute http(s) URL, <= 1000 |
| `course.categoryCode` | no | <= 50; matched to an existing category in a later step, never created |
| `course.modules[]` | yes | 1 to 200 modules |
| module `key`, `title` | yes | key: `[A-Za-z0-9][A-Za-z0-9._-]{0,63}`, unique in the package |
| module `description` | no | <= 2000 |
| module `lessons[]` | no | lessons outside any section |
| module `sections[]` | no | <= 100; each has `key`, `title`, optional `description`, `lessons[]` |
| lesson `key`, `title`, `type` | yes | type: `text`, `document`, `video`, `link`; key unique in the package |
| lesson `bodyMarkdown` **or** `bodyFile` | no | not both. Markdown <= 100,000 chars, no NUL. `bodyFile` is a `.md` file in the ZIP (<= 400 KB, UTF-8) |
| lesson `durationMinutes` | no | 0-100,000 |
| lesson `resources[]` | no | <= 20; at most one `primary` |
| resource `kind` | yes | `file` (needs `path`, no `url`) or `link` (needs `url`, no `path`) |
| resource `title` | yes | 1-200 |
| resource `path` | file | relative path of a file in the ZIP |
| resource `url` | link | absolute http(s) URL |
| resource `primary`, `downloadable` | no | booleans, default false |

Totals: <= 500 lessons per course (existing service cap). Array order is the import order (items are appended in order).

Supported file types for `kind: "file"` resources are exactly the existing upload allow-list (`filetypes.py`: pdf, doc/docx, ppt/pptx, xls/xlsx, txt, csv, png, jpg/jpeg, gif, webp, mp4, webm), with the same magic-byte check. A primary file of a `document`/`video` lesson must be a document/video file (same rule as draft saving).

### 9.4 Example ZIP

```
course.zip
|-- manifest.json
|-- lessons/
|   `-- welcome.md
`-- files/
    `-- guide.pdf
```

```json
{
  "format": "agnohire-course-package",
  "formatVersion": "1.0",
  "package": { "title": "Intro to Programming", "generator": "export-tool 2.1" },
  "course": {
    "code": "CS101",
    "title": "Intro to Programming",
    "summary": "A first course.",
    "learningObjectives": ["Write a simple program"],
    "modules": [
      {
        "key": "m1",
        "title": "Basics",
        "lessons": [
          { "key": "l1", "title": "Welcome", "type": "text", "bodyFile": "lessons/welcome.md" }
        ],
        "sections": [
          {
            "key": "s1",
            "title": "Getting started",
            "lessons": [
              {
                "key": "l2",
                "title": "Reading",
                "type": "document",
                "durationMinutes": 20,
                "resources": [
                  { "kind": "file", "path": "files/guide.pdf", "title": "Guide", "primary": true },
                  { "kind": "link", "url": "https://example.com/reference", "title": "Reference" }
                ]
              }
            ]
          }
        ]
      }
    ]
  }
}
```

### 9.5 Packaging rules for authors
- Every ZIP entry other than `manifest.json` must be referenced by the manifest (`UNREFERENCED_ENTRY` otherwise).
- File and folder names may use letters, digits, `.`, `_`, `-` only, starting with a letter or digit (same rule as storage-key segments). Names with spaces, non-ASCII characters or OS metadata folders such as `__MACOSX` are rejected: create the ZIP from a clean folder.
- Use `/` separators; no `..`, absolute, drive or UNC paths; at most 8 levels deep.

## 10. ZIP validation and security limits

Code: `services/zip_reader.py` (inspection and streaming) and `import_format.py` (manifest). Packages are read through the storage adapter by ranged reads; the archive is never loaded whole, and only the central directory (capped at 4 MB) and the manifest (<= 1 MB) are held in memory.

| Protection | Rule |
|---|---|
| Structure | EOCD must be found, no trailing data, single disk, entry count equals directory, directory inside the file |
| Entry count | `IMPORT_MAX_ENTRIES` (default 2000), checked **before** the directory is read |
| Per-file size | `IMPORT_MAX_FILE_MB` (100), declared and actually streamed |
| Total size | `IMPORT_MAX_TOTAL_MB` (1024), declared and actually streamed (shared budget) |
| Compression ratio | `IMPORT_MAX_RATIO` (100:1, first 1 MiB exempt) per entry, per archive, and continuously while streaming |
| Package size | `IMPORT_MAX_PACKAGE_MB` (200, from Step 1) |
| Paths | normalised and validated; traversal, absolute, drive, UNC, backslash, control chars, empty/`.`/`..` segments, over-long/deep paths rejected |
| Duplicates | exact and case-insensitive duplicate paths; file/folder conflicts |
| Entry types | symlinks, devices, FIFOs, sockets rejected (Unix mode bits); only stored/deflate; encrypted entries rejected; ZIP64 and multi-disk rejected |
| Anti-confusion | local header must match the central directory (name, method, flags); overlapping entries rejected; CRC32 verified |
| Streaming | decompression output is produced in 64 KiB pieces and counted against declared size, per-file limit, total budget and ratio; any excess aborts the entry |
| Cross-checks | manifest present at the root, valid, every reference resolves, no unreferenced entries, allowed types |
| Content | resource files: magic bytes vs extension; body files: UTF-8 Markdown under the content rules |

All limits are `Settings` fields (`core/config.py`) and can be set through environment variables.

## 11. Extraction architecture

- Destination: `tenants/<tenant>/lms/imports/<import_id>/staging/files/<archive path>`, built with `staging_key` -> `tenant_key`. Every path segment has already passed the same rule as `tenant_key`, so a key cannot leave the import's prefix. The uploaded ZIP (`.../package.zip`) is never modified. Course-owned `content_files` are not touched.
- A file is streamed straight into storage (`put_stream`: temp file then rename). An existing destination is never overwritten: before extracting, the run removes only this import's own staged keys (they are fully determined by the immutable package), then refuses to write over anything that exists.
- Cleanup: every successfully written key is tracked; any failure removes them all. Deleting a **ready** package also removes its staged files (keys recomputed from the package).
- Not done: nested archives are not extracted (a `.docx` is a ZIP but is stored as one file).

## 12. Worker lifecycle

```
uploaded --claim--> validating --ready--> ready
    \__________________\__________________> failed (stable code, staging removed)
```

- Trigger: `POST /import-packages/{id}/validate` (owner, `course.create`) enqueues ARQ job `validate_import_package` (id `import-validate:<import_id>:<row version>`; ARQ de-duplicates identical ids). A failed package with a transient code (`INTERNAL_ERROR`, `AUTHORIZATION_LOST`, `STORAGE_ERROR`) may be re-validated; a stale `validating` claim (no heartbeat for 30 min) may be taken over.
- Job (`workers/imports.py`): payload = tenant id + import id only. The tenant is bound first (RLS: a forged id finds nothing); the importing user is the row's `created_by`. `JobAuthorization.start` re-checks tenant, membership, account state and `course.create` at job start. The permission cache is not used in the worker (`redis=None`): the database is the source of truth.
- Pipeline (`services/import_validation.py::run_validation`): claim (row lock, `validating` committed) -> `revalidate` -> inspect ZIP -> read/validate manifest -> heartbeat -> **per chunk** (<= 25 files or 64 MiB): `await job.revalidate()`, extract, content checks, heartbeat commit -> `ready` (report, manifest digest, audit).
- Concurrency/retries: only one worker can hold the claim (`FOR UPDATE` + committed status); a duplicate job finds `validating`/`ready` and does nothing. ARQ `max_tries=1`, timeout 30 min; the job records its own failures.
- Suspended institution: the job skips and leaves the package untouched. Owner deactivated or permission removed: the package is marked `failed` (`AUTHORIZATION_LOST`).

## 13. Failure handling

`content_imports.error_code` / `error_message` / `report` carry the outcome. `report.errors` is a capped (50) list of `{code, message, path}`; messages never include file contents, storage keys or exception text. Codes used: `PACKAGE_INVALID`, `MANIFEST_INVALID`, `PACKAGE_MISSING`, `ZIP_*`, `ENTRY_*`, `TOTAL_TOO_LARGE`, `COMPRESSION_RATIO_EXCEEDED`, `TOO_MANY_ENTRIES`, `FILE_CONTENT_MISMATCH`, `BODY_FILE_INVALID`, `AUTHORIZATION_LOST`, `INTERNAL_ERROR` (generic message, details only in server logs).

## 14. Audit

- `lms.import_package.validated` (success: audit row + one outbox event) with counts, entry count, uncompressed bytes and manifest digest.
- `lms.import_package.validation_failed` (`outcome="failed"`: audit row only, code as reason).
- No per-file audit and no course summary (`BulkAuditCollector.flush_summary` is not called: no course exists yet). Existing API audit behaviour, ownership rules, soft delete and tenant isolation are unchanged.

## 15. Files for this step

Added: `services/zip_reader.py`, `services/import_validation.py`, `import_format.py`, `workers/imports.py`, `queue/jobs.py`, `alembic/versions/0019_import_validation.py`, `tests/test_import_zip.py`, `tests/integration/test_lms_import_validation.py`.
Modified: `core/config.py` (limits), `modules/lms/models.py` (`report`, `manifest_sha256`), `schemas.py` (`ImportPackageOut` adds both), `import_packages.py` (validate route; delete also purges staging), `workers/settings.py` (job registered), `main.py` (closes the ARQ pool on shutdown), this document.
Migration `0019` adds two nullable columns to `content_imports` (no new table, grants/RLS unchanged); it must be applied before the new code runs.

## 16. Verification still required (nothing below has been run)

1. `ruff check`, `ruff format --check`, `mypy app` on the new/changed files (hand-written, never linted).
2. Apply migration `0019` to a test database; run `tests/test_import_zip.py` and `tests/integration/test_lms_import_validation.py` (both unrun and likely to need small fixes), then the existing LMS, golden isolation and Step 1 suites.
3. Rebuild/recreate the worker so `validate_import_package` is registered, then run one package end to end through the queue.
4. Review the zip reader against real-world archives (Windows Explorer, macOS Archive Utility, Python `zipfile`, `zip`, `7z`): the strict name rule will reject OS metadata entries by design.

## 17. Known limitations

- Strict names (no spaces/non-ASCII) may annoy authors; relaxing needs a separate display-name vs storage-name mapping.
- ZIP64 is unsupported (limits keep packages far below 4 GB).
- `report` stores only a capped error list and a count summary, not the full parsed manifest.
- The validate endpoint has no idempotency key beyond ARQ job-id de-duplication.
- A worker that dies mid-run leaves `validating` until the 30-minute stale window passes and someone re-triggers validation; there is no scheduler yet.
- Only the uploader can see a package; admin visibility is not built.

## 18. Remaining dependencies for Phase 2 Step 3

1. Request-free **file-registration service**: create `content_files` rows from staged files (copy/stream into `tenants/<t>/lms/files/<id>`, size, sha256, type and magic checks re-run) after the course exists.
2. The **importer**: create the course through `services/courses.py`, then modules, sections, lessons and drafts through the existing services using `BulkAuditCollector` (one `lms.course.imported` summary per course) and `job.revalidate()` per chunk; per-item idempotency/external keys for safe re-runs.
3. Mapping rules: `categoryCode` resolution, `course.code` collisions, department/campus selection (owner decision: chosen by the importing user at confirm time, never from the manifest).
4. A preview/plan step (counts, conflicts) between `ready` and `importing`, and a status UI.
5. Cleanup of staging after a successful import.

---

# Phase 2 Step 3: importing a validated package (implemented, NOT executed)

Nothing in this part has been run: no tests, lint, type check, Docker or migration.

## 19. Flow

`POST /import-packages/{id}/import` (permissions `course.create` + `course.content.manage`, owner only, 202) queues the ARQ job `import_course_job` (`workers/imports.py::import_course_package`, job id `import-course:<id>:<version>`). The worker builds a `JobAuthorization` for the PACKAGE OWNER (`content_imports.created_by`) with a `BulkAuditCollector`, then `services/import_course.py::run_import`:

1. **Claim**: row lock, `ready` (or an `importing` claim older than 30 min) -> `importing`, committed. Any other state returns without doing anything (duplicate jobs are harmless).
2. **Load**: the staged `manifest.json` is read from staging, its SHA-256 must equal `manifest_sha256` recorded at validation, and it is parsed again with the validation rules. Only the ZIP central directory is read, to map manifest paths to the exact staged archive paths.
3. **Dead attempt**: if the claim was stale, the partial draft course recorded by that attempt is discarded first.
4. **Course** via `services.courses.create_course` (always `draft`). Its id is written to `report.import.courseId` in the same transaction.
5. **Tree** in manifest order via `create_module`, `create_section`, `create_lesson`, then `revisions.save_draft` (body, duration, resources). Module-level lessons come before the module's sections, as in the editor. Lessons stay DRAFT revisions: nothing is published, the course is not published.
6. **Resources**: each distinct staged file becomes ONE `content_files` row (status `ready`, original filename, extension/category/content type from the allow-list, size and SHA-256 from the copy) owned by the new course. The staged object is copied (streamed) to the normal course-file key `tenants/<t>/lms/files/<file_id>`; nothing is uploaded again and no storage code is duplicated. Magic bytes, size and the per-category size cap are re-checked. The same file used by several lessons is registered once. Link resources are stored as links.
7. **Chunks**: every 20 lessons the importer bumps the heartbeat, COMMITS, then calls `job.revalidate()` (tenant, membership, account state, permissions, fresh authorizer).
8. **Completion** (one transaction): `completed`, the report, and the single `lms.course.imported` audit row + outbox event. Staging is then purged (best effort; the stored ZIP stays).

## 20. Transactions and retries

* The tree is committed in chunks, never as one transaction. Course creation, each chunk and completion are separate commits; each commit is a consistent prefix (a lesson, its draft revision and its file rows are always committed together).
* Progress that survives a crash: `status=importing`, a heartbeat (`updated_at`) and `report.import.courseId`.
* **Retry = start over.** A failed or abandoned import discards the draft course it created (rows go with it by foreign key, storage objects are removed after the commit) and begins again, so no duplicate content can exist. Discarding only touches a course that is a `draft`, was created by the importing user, is recorded in the report and has no published lesson; anything else is left alone and never deleted. File ids are deterministic (`uuid5(import_id, staged path)`), so objects copied by an interrupted attempt are found and removed too.
* Duplicate success audit is impossible: the summary row is written in the same transaction that sets `completed`, and only a claimed `importing` row can complete.
* Retryable failure codes (`POST .../import` again): `IMPORT_INTERNAL_ERROR`, `IMPORT_AUTHORIZATION_LOST`, `IMPORT_STORAGE_ERROR`, `IMPORT_PERMISSION_DENIED`, `COURSE_CODE_EXISTS`. Others (`IMPORT_STAGING_MISSING`, `IMPORT_INVALID_CONTENT`, `IMPORT_STATE_CHANGED`) need a new upload.

## 21. Authorization and isolation

Tenant and user come from the trusted job (`tenant_id` + the package owner), never from the ZIP or manifest; forbidden identity keys were already rejected at validation. `course.create` and `course.content.manage` are required at start and at every revalidation; the service calls keep their own scope checks (`course_for`, `check_placement_scope`). A scoped role that must name a department (for example a Department Head) cannot import, because a package cannot choose a department: the import fails with `IMPORT_PERMISSION_DENIED`. A suspended institution leaves the package `ready`. All reads use the tenant-bound session (forced RLS) and tenant-prefixed storage keys. An import never grants permissions or changes roles. Cleanup of the importer's own partial course does not re-authorize (the importer may have lost access; it only removes what it created).

## 22. Audit and report

* Success: `lms.course.imported` (one row + outbox event) with the import id, course id, absorbed counts per action and file/link counts. The routine create events are absorbed by the collector (no per-lesson rows). Registering files writes no per-file audit row (counted in the summary).
* Failure: one `lms.import_package.import_failed` row (outcome `failed`, stable code), no outbox event.
* Report: `content_imports.report` keeps the validation part and gets an `import` section: `status`, `packageId`, `courseId`, `courseCode`, `courseStatus` (`draft`), `counts` (modules, sections, lessons, resources, files, links), `warnings`, `errors`, `attempt`, `startedAt`, `completedAt`, `idMap` (manifest key -> created id for modules, sections and lessons: the traceability link), `sourcePackage` (package metadata), `manifestSha256`.

## 23. Manifest fields

Used: course title, code (upper-cased by the service), summary, description, learningObjectives, duration, thumbnailUrl; module/section title and description; lesson title, type, body (inline or file), durationMinutes; resources (file/link, title, primary, downloadable). `category_code` is matched to an existing category (never created; otherwise warning `CATEGORY_NOT_FOUND`). Not stored because the model has no field: package metadata (title, description, generator, exportedAt; kept in the report only) and `extensions` (ignored). Department and campus are never taken from a package.

## 24. Files for this step

New: `services/import_course.py`. Modified: `workers/imports.py`, `workers/settings.py`, `lms/import_packages.py` (new endpoint; delete purges staging also for a failed import). No migration (`content_imports` already has `report` and the `importing`/`completed` states).

## 25. Not verified / known limitations

* Everything above is unexecuted; tests for the importer are not written yet.
* A crash between copying a file and committing its row leaves an object that the next attempt (or failure cleanup) removes; a crash without any further attempt leaves it until the package is retried or deleted.
* A course is visible (as a draft) to staff with access while it is being imported; a user who edits it mid-import could cause a failure, and a failed import then deletes it.
* Lesson `is_required`, availability windows and lesson descriptions have no manifest fields.
* A single large file is copied inside one chunk (its time counts toward the 30-minute stale window).
