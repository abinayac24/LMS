# LMS-AH — Dataset Collection and Import: Existing Implementation Assessment

Status: read-only assessment of the code and migrations as they are today (latest migration `0017`). Nothing was changed, started, migrated or tested to produce it. Statements are based on reading the source; nothing here was exercised at runtime.

## 1. Summary

| Question | Answer |
|---|---|
| Structured course import exists? | **No.** Courses, modules, sections and lessons are created one at a time through the API/UI. |
| Question-bank import exists? | **No.** There is no question, quiz, assessment or question-bank table, API or screen. |
| Coding-exercise import exists? | **No.** There is no coding exercise, test-case or runner. The student nav items "Coding", "Practice", "Assessments", "Training" are placeholders flagged `soon`. |
| Bulk academic record import exists? | **Partly, people only.** Students and faculty CSV import exist. Campuses, departments, programs, batches, sections, years and semesters have CSV **export** but no import. |
| Archive (ZIP) upload exists? | **No, deliberately.** `filetypes.py` rejects archives, SVG, HTML and scripts. |

Conclusion: file upload, the content model and the import-job/outbox patterns are reusable. A dataset importer, the assessment domain (questions, banks, quizzes) and the coding domain must be built.

## 2. Existing features that can be reused

### 2.1 Course and curriculum (`app/modules/lms/`, migrations `0010`, `0011`)
- `courses` (title, code, summary, description, category, department, campus, `learning_objectives` JSONB, duration, thumbnail URL, status draft/published/archived).
- Hierarchy Course → Module → optional Section → Lesson, all with composite tenant FKs; contiguous 1-based `position` assigned by services under a course row lock; caps 200 modules/course, 100 sections/module, 500 lessons/course.
- Lesson content lives in `course_lesson_revisions` (draft/published/superseded, immutable once published, enforced by triggers). Lesson types: `text | document | video | link`. Markdown body ≤ 100,000 chars, sanitised on render. `course_lesson_resources` hold `kind = file | link`.
- Services to call rather than re-implement: course create (`courses.py`), module/section/lesson create (`structure.py`, `lessons.py`), draft save and publish (`revisions.py`), publish rules (`content_rules.publish_problems`, `resource_rules.check_file_resources`), course audience assignment (`assignments.py`, `course_assignments`).
- Archived courses refuse every write; a course with published lessons cannot be deleted. An importer must respect both.

### 2.2 Resource upload (`files.py`, `filetypes.py`, `core/storage.py`, migration `0012`)
- Declare → chunked `PUT` parts (default 8 MB, optional per-part SHA-256, idempotent) → complete (parts present, size match, assemble, magic-byte check, SHA-256). Metadata in `content_files`, bytes in object storage under `tenants/<tenant>/lms/files/<file_id>`.
- Caps: documents 50 MB (`LMS_MAX_DOCUMENT_MB`), video 500 MB (`LMS_MAX_VIDEO_MB`).
- Storage: `ObjectStorage` protocol with `LocalDiskStorage` only. The S3 adapter is **not built**; the production compose file does not mount a file volume yet.
- Serving: signed short-lived token route with live re-authorisation, Range support, `nosniff`. PDF.js viewer and a LibreOffice-to-PDF preview exist.
- Abandoned uploads are purged on the next upload of that course.

### 2.3 People CSV import (`modules/people/imports.py`, tables `import_jobs`, `credential_deliveries`, migrations `0002`, `0007`)
- Types `students` and `faculty` only (DB CHECK `import_type IN ('students','faculty')`).
- Pattern worth copying: template endpoint, validate-then-commit, header aliases, `MAX_ROWS = 1000`, `MAX_CSV_CHARS = 1,000,000`, per-row result (`error` / `skipped` / `failed`), committed chunks of 50, job history and detail endpoints, audit rows without personal data. Students are created in chunks; faculty import is all-or-nothing.
- Weakness for datasets: the CSV is sent inside the JSON request body (no file upload, no background job, so large datasets are limited to 1000 rows per call).

### 2.4 Assignments (coursework; migrations `0015`, `0016`; `coursework*.py`)
- `assignments` (instructions, max marks, due, text/file submission, late/resubmission rules, scheduling, allowed extensions), `assignment_resources`, `assignment_submissions` (+ files), `assignment_rubric_criteria`, `assignment_evaluations`, `assignment_events`.
- Rubric criteria exist, so rubric-bearing assignments can be imported. These are manually graded work, not auto-graded assessments.

### 2.5 Platform patterns that apply to any importer
- Forced RLS on every tenant table, composite tenant FKs, per-table grants for `lms_app`, `updated_at` triggers (see `0002` helper loop).
- Permission model: `course.create`, `course.update`, `course.content.manage`, `course.publish`, `data.export`; route markers `require_permission`. A test fails if an API route lacks exactly one marker.
- Idempotency (`idempotency_keys`, `crud/idempotency.py::begin`), write rate limit (`crud/ratelimit.py`), audit + outbox (`toolkit.audit()`), ARQ worker with per-tenant `bind_tenant` (`app/workers/`), Fernet-encrypted secrets, notification centre (`0017`) for "import finished".

## 3. Missing features requiring implementation

1. **Import framework**: job table, upload of the source file, staged validation, dry run, commit, per-item results, resume/retry, report download, background processing.
2. **Course package import**: course + modules + sections + lessons + resource files + links + objectives + category, as drafts.
3. **Question bank and assessments**: no entities at all (questions, options, answers, banks, quizzes/attempts, scoring, student UI).
4. **Coding exercises**: no entities, no sandboxed runner, no student editor. Importing these without an executor has limited value.
5. **Academic structure import**: campuses, departments, qualifications, programs (+ program campuses), academic years, semesters, batches, sections, calendar events.
6. **ZIP handling**: safe archive reader (zip-slip, zip-bomb, nested archive, symlink, size/count limits). Archives are currently rejected everywhere.
7. **Provenance and licence metadata** (see section 10); none exists.
8. **S3 storage adapter** and production file volume, needed before large datasets are held in production.
9. **Video/document processing** is only partly present: LibreOffice previews exist; no transcoding, no thumbnail generation.
10. **Bulk course audience assignment** and enrolment-linked import (courses are assigned one at a time).

## 4. Existing database entities and migration dependencies

Tenant tables relevant to import (all with `tenant_id`, forced RLS):

| Area | Tables | Migration |
|---|---|---|
| Hierarchy | `institutions`, `campuses`, `departments`, `qualifications`, `programs`, `program_campuses`, `academic_years`, `semesters`, `batches`, `sections`, `calendar_events` | `0002`, `0004a`–`0004c` |
| People | `users` (global), `tenant_memberships`, `students`, `student_enrollments`, `faculty`, `trainers`, `roles`, `user_roles`, `import_jobs`, `credential_deliveries` | `0001`, `0002`, `0007` |
| Courses | `course_categories`, `courses`, `course_instructors`, `course_modules`, `course_sections`, `course_lessons`, `course_lesson_revisions`, `course_lesson_resources` | `0010`, `0011` |
| Files | `content_files`, `content_file_parts` | `0012` |
| Learning | `course_assignments`, `lesson_progress`, `student_lesson_activity` | `0013`, `0014` |
| Coursework | `assignments`, `assignment_resources`, `assignment_submissions`, `assignment_submission_files`, `assignment_rubric_criteria`, `assignment_evaluations`, `assignment_events`, `assignment_notification_log` | `0015`, `0016` |
| Cross-cutting | `idempotency_keys`, `outbox_events`, `audit_events`, `institution_settings`, `notifications` | `0004d`, `0017` |

Dependency notes for any new migration:
- Head is `0017`; the next migration revises `0017`.
- `course_lesson_revisions` and published revisions are immutable (triggers), so an importer must write drafts and publish through the existing publish path, never `UPDATE` published rows.
- `import_jobs.import_type` has a CHECK limited to `students`/`faculty`; reusing `import_jobs` for new kinds needs that constraint changed, or a separate table (recommended, section 7).
- Positions have no unique constraint by design; the importer must take the same `FOR UPDATE` course lock as the services.

## 5. Supported upload formats (today)

| Category | Extensions | Cap | Checked by |
|---|---|---|---|
| Document | pdf, doc, docx, ppt, pptx, xls, xlsx | 50 MB | magic bytes (OLE / `PK` / `%PDF-`) |
| Text/other | txt, csv | 50 MB | UTF-8, no NUL |
| Image | png, jpg, jpeg, gif, webp | 50 MB | magic bytes |
| Video | mp4, webm | 500 MB | `ftyp` / EBML |
| **Refused** | zip and other archives, svg, html, scripts | — | not in the allow-list |

Caveats: Office files are only checked for the `PK` container prefix (a docx, pptx, xlsx and a plain zip are indistinguishable by magic bytes alone). Office previews are converted by LibreOffice. Markdown, JSON, SRT/VTT subtitles and `ipynb` are not accepted as resources. Lesson Markdown is stored in the revision body, not as a file.

## 6. Existing import and CSV behaviour in detail

- Students CSV columns: `email, full_name, enrollment_no, program_code, batch_name, section_name, academic_year`. Faculty: `email, full_name, employee_no, department_code, designation`.
- Resolution by code/name against existing hierarchy; rows are never auto-created parents (a missing program is a row error).
- Export (`GET /{plural}/export`) exists for institution resources and people; it is CSV, capped at 5000 rows, with formula-injection prefixing. It is a useful round-trip format source for hierarchy imports.
- Excel is not parsed ("Save as CSV").

## 7. Recommended import architecture

Principles: reuse the existing services for every write; stage and validate before committing; run in the ARQ worker under an explicit tenant binding; never trust a tenant id, path or id from the package.

```
Upload package ──► import_jobs (kind, status, source file key, manifest hash)
      │                     │
      ▼                     ▼
Object storage     Worker: parse → validate (dry run) → report
(tenants/<t>/lms/         │
 imports/<job>/)          ▼
                    Review screen (errors, warnings, counts, licence summary)
                          │ confirm
                          ▼
                    Worker: commit in small transactions via existing services,
                    resumable, idempotent per item (external_key)
                          │
                          ▼
                    Result report + audit + notification (0017)
```

Key decisions:
1. **Two phases**: `validate` (no writes except the job and staged copy) and `commit`. The commit requires the job's manifest hash, so what was reviewed is what runs.
2. **Stable external keys**: every importable item carries an `external_id` (course code, module/lesson slug, question id). Re-importing the same package updates drafts or skips; it never duplicates. Store the mapping `(tenant, kind, external_id) → entity_id`.
3. **Drafts only**: imported lessons are saved as draft revisions; publishing stays a separate, permissioned action (`course.publish`). Courses are created as `draft`.
4. **Small transactions**: one course (or chunk of questions) per transaction, so a failure leaves earlier items intact and is retryable. Mirror the 50-row chunking of the student import.
5. **Files**: reuse the declare/part/complete pipeline server-side for package files so the type allow-list, magic-byte check, size caps and SHA-256 all apply; never write bytes straight to storage.
6. **ZIP safety**: reject absolute paths, `..`, symlinks, nested archives and encrypted entries; cap entry count, per-entry size, total uncompressed size and compression ratio; read entries as streams, never extract to disk by user-supplied name.
7. **Upload of the package itself** goes through a new import-upload route using the existing chunked mechanism (not inline in a JSON body as the people import does today).
8. **Permission**: a new key such as `data.import` (plus the target permission, e.g. `course.create`) with the same "two checks, one marker" pattern as export. Scope rules apply: a campus- or department-scoped admin may import only inside their scope.
9. **Limits and rate limiting**: package size, item counts, one active import per tenant (advisory lock), write rate limit.

## 8. Recommended formats

### 8.1 Course package (ZIP)
```
course-package.zip
├── manifest.json            # required
├── course.json              # or inline in manifest
├── lessons/
│   ├── m1-intro.md          # lesson Markdown bodies
│   └── ...
├── files/                   # resources referenced by path
│   ├── week1.pdf
│   └── demo.mp4
└── LICENSES.csv             # optional but recommended (section 10)
```

`manifest.json` (illustrative):
```json
{
  "format": "lms-ah.course-package",
  "version": 1,
  "externalId": "py101",
  "course": {
    "code": "PY101", "title": "Python Programming", "summary": "...",
    "learningObjectives": ["..."], "duration": "8 weeks", "category": "python"
  },
  "modules": [
    {
      "externalId": "m1", "title": "Basics", "position": 1,
      "lessons": [
        { "externalId": "m1-l1", "title": "Variables", "type": "text",
          "bodyFile": "lessons/m1-intro.md", "durationMinutes": 15, "required": true },
        { "externalId": "m1-l2", "title": "Slides", "type": "document",
          "resources": [{ "kind": "file", "path": "files/week1.pdf", "primary": true, "downloadable": false }] },
        { "externalId": "m1-l3", "title": "Reference", "type": "link",
          "resources": [{ "kind": "link", "url": "https://example.org/doc", "primary": true }] }
      ],
      "sections": [ { "externalId": "m1-s1", "title": "Loops", "lessons": [] } ]
    }
  ]
}
```
Rules: lesson `type` ∈ `text|document|video|link` (the existing check); file paths must resolve inside the ZIP; every `externalId` unique within the package; unknown fields rejected (the project's request schemas use `extra="forbid"`).

### 8.2 Question bank (JSON, CSV for the simple case)
JSON (`format: "lms-ah.question-bank"`):
```json
{
  "format": "lms-ah.question-bank", "version": 1, "externalId": "py-basics",
  "title": "Python basics", "courseCode": "PY101",
  "questions": [
    { "externalId": "q1", "type": "single_choice", "text": "What is len([1,2])?",
      "options": [{"id":"a","text":"1"},{"id":"b","text":"2","correct":true}],
      "marks": 1, "difficulty": "easy", "topic": "lists", "explanation": "...",
      "source": {"licence": "CC-BY-4.0", "attribution": "...", "url": "..."} }
  ]
}
```
Types to define in the design: `single_choice`, `multiple_choice`, `true_false`, `short_answer`, `numeric`, `long_answer` (manual marking). CSV columns: `external_id,type,text,option_a..option_f,correct,marks,difficulty,topic,explanation,licence,attribution`.
This format is **proposed**; there is no schema to import into yet.

### 8.3 Coding exercise (JSON, inside a ZIP when files are large)
```json
{
  "format": "lms-ah.coding-exercise", "version": 1, "externalId": "ex-sum",
  "title": "Sum of two numbers", "language": "python", "statementFile": "statement.md",
  "starterCodeFile": "starter.py", "timeLimitMs": 2000, "memoryLimitMb": 128,
  "testCases": [
    { "externalId": "t1", "input": "1 2\n", "expectedOutput": "3\n", "hidden": false, "marks": 1 },
    { "externalId": "t2", "inputFile": "tests/t2.in", "expectedOutputFile": "tests/t2.out", "hidden": true, "marks": 2 }
  ]
}
```
Hidden test cases must never be returned to students. Do not import until the runner design is approved (section 9).

### 8.4 Academic structure and people (CSV)
One CSV per entity, header-aliased like the people import: `campuses.csv`, `departments.csv`, `programs.csv`, `batches.csv`, `sections.csv`, `academic_years.csv`, `semesters.csv`. Use the existing export columns as the template so export → edit → import round-trips. Parents are referenced by code, never by id.

## 9. Required new components

### Backend
- `modules/imports/` (new): `models.py`, `router.py`, `service.py`, `staging.py` (validated plan storage), `report.py`.
- `parsers/`: `course_package.py`, `question_bank.py`, `coding_exercise.py`, `structure_csv.py`; shared `zip_reader.py` (safety limits) and `schema.py` (strict Pydantic, `extra="forbid"`).
- `appliers/`: thin wrappers calling the existing course, structure, lesson, revision and file services (no SQL that bypasses their rules).
- ARQ jobs `import_validate` and `import_commit` in `app/workers/`, with explicit `bind_tenant`.
- Permission `data.import` in `authz/permissions.py` and `system_roles.py`, then `sync_system_roles`.
- Assessment domain (own design and sprint): questions, options, banks, quizzes, attempts, scoring, learner API.
- Coding domain (own design and sprint): exercise and test-case tables, submissions, isolated executor (container or microVM, no network, CPU/memory/time limits), result API.
- Audit actions `import.<kind>.validated|committed|failed` carrying counts, never content.
- S3 `ObjectStorage` adapter before production-scale datasets.

### Frontend
- "Imports" area (staff): upload with chunked progress (reuse `FileUploader`), template downloads, validation report (errors/warnings per item, filterable), licence summary, confirm step, result and history pages, retry failed items.
- Question-bank and coding screens only once those domains exist.
- Permission-gated navigation entry (cosmetic; the API enforces).

## 10. Database changes required (proposal only; no migration created)

New migration `0018` (revises `0017`), hand-written SQL with ENABLE+FORCE RLS, composite tenant FKs, explicit `lms_app` grants and `updated_at` triggers:

1. `content_imports` — id, tenant, `kind`, `status` (uploaded, validating, validated, committing, committed, failed, cancelled), `source_file_id` (FK to `content_files`), `manifest_sha256`, `summary` JSONB, `created_by`, timestamps. Separate from `import_jobs` to avoid its type CHECK.
2. `content_import_items` — job, `external_id`, `entity_type`, `entity_id`, `status` (planned, created, updated, skipped, failed), `message`.
3. `import_external_keys` — `UNIQUE(tenant_id, kind, external_id)` → `entity_id` for idempotent re-import.
4. Provenance/licence: add nullable `source_label`, `licence`, `attribution`, `source_url` to `courses`, `content_files` and (new) question and exercise tables, or one `content_provenance` table keyed by entity. Needed so licence status survives the import.
5. Assessment and coding tables, only when those domains are approved.
6. `import_jobs` CHECK change only if the existing table is reused (not recommended).
7. Do not add DELETE grants. Imported content is removed through existing delete rules.

## 11. Tenant isolation and licensing considerations

Tenant isolation
- Tenant comes only from the authenticated request/host. A package must not carry a tenant id, and any such field is rejected.
- All staged data, job rows, item rows and storage keys are tenant-scoped (`tenants/<tenant>/lms/imports/<job>/...`); the worker binds the tenant before touching data, as the invitation and outbox workers do.
- References inside a package resolve only against records visible to the importing user's scope (campus/department/program); out-of-scope references fail as "not found", consistent with 404 behaviour elsewhere.
- Datasets must not be shared across tenants by a hidden global store. If a common catalogue is wanted, it needs an explicit, separately authorised platform-level design (platform admin identity, copy-into-tenant model), not a relaxed RLS policy.
- Add the new tables to the golden isolation suite (its table loop covers any new `tenant_id` table automatically).

Licensing and content rights
- No licence, source or attribution fields exist today. For third-party educational material (open textbooks, MOOCs, question sets, code exercises) record licence, attribution and source per item at import, and surface it to learners where the licence requires it.
- Block or flag non-commercial (CC-NC), no-derivatives (CC-ND), share-alike (CC-SA) and "all rights reserved" material according to the institution's intended use; the LMS is multi-tenant and commercial, so NC/ND material needs an explicit decision before it is loaded.
- Treat bundled copyrighted question banks or proprietary exam content as unusable unless the owner's licence is held; the importer should refuse items without a declared licence unless the tenant admin confirms.
- Student personal data in any dataset is out of scope for content packages; keep people data on the credentialed people import path.
- Uploaded files are served only through the signed, re-authorised route; never publish public URLs for imported media.
- Personal data in logs/audit: counts and ids only.

## 12. Risks and open questions

- Decide the assessment and coding data models first; the import formats in 8.2 and 8.3 are only drafts.
- ZIP support is a new attack surface; it needs the limits in section 7 and its own tests.
- Production storage: the S3 adapter and a production volume do not exist, so bulk media should not be loaded in production until they do.
- Video size (500 MB cap) and lack of transcoding limit usable datasets.
- Confirm who may import (Institution Admin and Academic Admin only, as with export) and whether imports must be scoped for Department Heads.
- Confirm the licence policy (accepted licences, attribution display).
- Existing tests for the new importer would need the `lms_test` database and Redis db 15 flow in `CLAUDE.md`.

## 13. Suggested delivery order

1. Licence/provenance fields and policy decision.
2. Import framework (job, staging, report, worker) with the **academic-structure CSV** importer (smallest scope, proves the framework).
3. **Course package** importer (drafts), reusing the existing services and upload pipeline.
4. Assessment domain, then **question-bank** importer.
5. Coding domain with an isolated executor, then **coding-exercise** importer.
6. S3 adapter and production storage before large media datasets.
