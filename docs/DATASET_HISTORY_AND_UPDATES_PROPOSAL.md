# Dataset import history (migration 0021) and version updates — PROPOSAL

Status (3 Dec 2026): **approved by the TL and implemented in code; the migration is NOT applied.** The migration is `backend/alembic/proposed/0021_dataset_setup_runs.py` (additions beyond this text: `course_code_override`, and attempt uniqueness per run kind so an update never disturbs retry numbering). Option A is implemented; Option B is not. See CLAUDE.md "Dataset Setup".

## 1. Requirement and the gap in migration 0020

`dataset_setup_items` holds ONE row per (institution, domain, dataset) and is overwritten by every retry:

| Need | Today (0020) | Gap |
|---|---|---|
| Imported dataset version | not stored (only `package_sha256`) | version string of an older package is lost once the catalogue moves on |
| Start / completion time | `created_at`, `updated_at` | no start-of-processing, no completion time |
| Package size | not stored | only the live catalogue file size is known |
| One record per attempt | `attempts` counter, fields overwritten | earlier failures (code/message/time) are lost (only the audit row remains) |
| Initiating user | `requested_by` (latest only) | not exposed; earlier initiators lost |
| Failure details | latest `error_code`/`error_message` | per-attempt detail lost |
| Newer version import | `UNIQUE (tenant_id, domain, dataset_key)` | a second package for the same dataset has nowhere to live |

## 2. Proposed migration `0021_dataset_import_runs` (additive)

`dataset_setup_items` is **kept unchanged and keeps working** (it stays the "current state" row the page and worker use today).
One new table is the history, plus nothing else.

```sql
CREATE TABLE dataset_setup_runs (
  id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id     uuid NOT NULL REFERENCES tenants (id),
  item_id       uuid NOT NULL,                       -- the dataset_setup_items row this attempt belongs to
  domain        text NOT NULL,
  dataset_key   text NOT NULL,                       -- denormalised: history survives an item being reshaped
  attempt       integer NOT NULL,                    -- 1, 2, ... per item
  run_kind      text NOT NULL DEFAULT 'import',      -- import | retry | update_copy   (update_copy: section 3)
  dataset_version text,                              -- catalogue version string at the time (nullable: unversioned packages)
  package_sha256 text NOT NULL,
  package_size_bytes bigint,
  import_id     uuid,                                -- the content_imports row used by THIS attempt
  course_id     uuid,                                -- course created by this attempt (no FK, like items: a course may be deleted)
  status        text NOT NULL DEFAULT 'queued',      -- queued | processing | completed | failed | cancelled
  error_code    text,
  error_message text,
  requested_by  uuid NOT NULL,                       -- initiating user of THIS attempt
  queued_at     timestamptz NOT NULL DEFAULT now(),
  started_at    timestamptz,                         -- worker picked it up
  finished_at   timestamptz,                         -- completed or failed
  created_at    timestamptz NOT NULL DEFAULT now(),
  updated_at    timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT uq_dataset_setup_runs_tenant_id_id UNIQUE (tenant_id, id),
  CONSTRAINT uq_dataset_setup_runs_attempt UNIQUE (tenant_id, item_id, attempt),
  CONSTRAINT ck_dataset_setup_runs_domain   CHECK (domain IN ('courses','coding')),
  CONSTRAINT ck_dataset_setup_runs_kind     CHECK (run_kind IN ('import','retry','update_copy')),
  CONSTRAINT ck_dataset_setup_runs_status   CHECK (status IN ('queued','processing','completed','failed','cancelled')),
  CONSTRAINT ck_dataset_setup_runs_attempt  CHECK (attempt >= 1),
  CONSTRAINT ck_dataset_setup_runs_times    CHECK (finished_at IS NULL OR started_at IS NULL OR finished_at >= started_at),
  CONSTRAINT fk_dataset_setup_runs_item   FOREIGN KEY (tenant_id, item_id)   REFERENCES dataset_setup_items (tenant_id, id),
  CONSTRAINT fk_dataset_setup_runs_import FOREIGN KEY (tenant_id, import_id) REFERENCES content_imports   (tenant_id, id)
);
CREATE INDEX idx_dataset_setup_runs_item   ON dataset_setup_runs (tenant_id, item_id, attempt DESC);
CREATE INDEX idx_dataset_setup_runs_recent ON dataset_setup_runs (tenant_id, queued_at DESC);
-- same hardening as 0020: updated_at trigger, ENABLE + FORCE RLS, policy tenant_isolation
--   USING / WITH CHECK (tenant_id = app_tenant_id()), REVOKE ALL FROM lms_app, GRANT SELECT, INSERT, UPDATE TO lms_app
```

* **Tenant scoping:** composite foreign keys carry `tenant_id`, so a run can never point at another institution's item or package; RLS is forced exactly like 0020. No DELETE grant (history is append-and-update only).
* **Backfill (inside the migration, idempotent):** one `run_kind='import'` row per existing item, attempt = `attempts` (or 1), status/error copied, `package_sha256` copied, `started_at`/`finished_at` NULL (unknown), `dataset_version`/size NULL (not recoverable). The existing Demo University item becomes one history row.
* **Downgrade:** `DROP TABLE dataset_setup_runs` only. Items, courses, packages are untouched.
* **Code changes that go with it (not part of the migration):** `schedule_default_courses` inserts a `queued` run per scheduled item (version/size from the catalogue entry); the worker sets `started_at`/`processing` and `finished_at`/`completed|failed`+error; `build_state` returns `runs` (newest first) per item; the history card shows them. Items keep being updated as today, so older code paths and tests keep passing.
* **Risk:** the worker writes two tables per transition; both are in the same tenant-bound session/transaction, so they commit together.

## 3. Version-update architecture (proposal — workflow first, nothing implemented)

Principles: an update is **never automatic**, **never changes an existing course or its content**, student progress and enrollment live on the original course and are never touched.

### 3.1 Detection (works today)
`updateAvailable` = the catalogue's SHA-256 differs from the one the institution imported (already exposed in the catalogue and history card). With 0021 it can also say "you imported v1.0, catalogue has v1.1".

### 3.2 Workflow offered to the administrator
1. **See it:** the Dataset Setup page shows "Newer version available: v1.0 → v1.1" on the dataset (already partly built).
2. **Review (read-only):** a "Compare" action returns a summary diff between the imported package and the new one, computed from the two manifests (the old manifest is re-readable from the institution's own stored import package): modules/sections/lessons added, removed or retitled, resources added/changed. No writes.
3. **Choose explicitly** (both need `course.create` + `course.content.manage`, an audited confirmation naming the versions):
   * **Option A — "Create a separate course from v1.1" (the safe default; proposed first).** The new package is imported as a NEW draft course next to the old one. The old course is untouched. Needs one small importer capability that does not exist today: a **course-code override** (courses are unique per institution by code, and the importer fails with `COURSE_CODE_EXISTS`), e.g. admin-supplied `PYF-101-v1.1`. The run is recorded as `run_kind='update_copy'`, `course_id` = the new course.
   * **Option B — "Apply changes to my existing course" (phase 2, only if the TL wants it).** Would create new *draft revisions* of lessons through the existing lesson revision system (published content stays live until an admin publishes), matching lessons by the manifest `key` (the importer already records key→lesson id in the import report). Lessons the institution edited, added or deleted are listed as conflicts and skipped unless the admin picks them. Never deletes; removed lessons are only flagged. This needs its own design review because it touches published-content rules; it is **not** proposed for the first release.
4. **After import:** the admin publishes the new course through the existing publish flow and assigns students through existing enrollment. Students keep their progress on the old course; migrating students between courses is a manual, separate decision.

### 3.3 Data model impact
`dataset_setup_runs` (section 2) carries every update attempt. `dataset_setup_items` keeps pointing at the original course. A second `content_imports` row is created for the new package (already how imports work). No existing row is altered.

### 3.4 Needed approvals / open decisions
* Approve migration 0021 as written (or amend).
* Approve Option A first; defer Option B.
* Approve the importer course-code override (small change in `import_course.py`, validated like any course code).
* Decide who may approve updates (proposal: same as import — `course.create` + `course.content.manage`).

## 4. Permission review: `course.create` without `course.content.manage`

Facts (code): catalogue, `GET /dataset-setup` and `POST /dataset-setup/preview` need `course.create`. Save, start and retry additionally need `course.content.manage`. All built-in roles that hold `course.create` also hold `course.content.manage`; only a **custom role** can have the first without the second.

Intended behaviour recommended (and what the code already does): such a custom role **may browse the catalogue and preview an import summary, but may not start, retry or change the setup** (403 on those). Rationale: preview and catalogue expose only platform-wide package metadata plus that institution's own state and write nothing; starting creates packages, files and courses, which is exactly what `course.content.manage` guards in the existing import. No permission was changed. Options if the TL disagrees: (a) require `course.content.manage` for preview too (stricter; hides the summary from view-only roles), or (b) leave as is. Recommendation: leave as is.
Test gap: the suite proves a *student* gets 403 everywhere; a test with a custom role (create without content.manage → preview 200, start 403) should be added when custom-role fixtures are available.

## 5. Student-portal verification plan (NOT executed — needs approval)

Approvals needed first: (1) publish the Demo University PYF-101 draft course, (2) assign it to one named test student, (3) for isolation, access to a second institution (Savitha admin credentials, or a fresh test tenant) and its own import.

1. **Baseline (read-only):** record course id `38b92c57-d915-4c5e-a991-47ab55fdb1a6` status `draft`; confirm `student@demo.edu` sees no such course.
2. **Publish (approval 1):** as the Demo admin use the existing publish action (`POST /courses/{id}/publish`, UI Courses → PYF-101 → Publish). Check status `published`, lessons have published revisions, audit row exists.
3. **Assign (approval 2):** use the existing enrollment/assignment UI for `student@demo.edu` (a record in `course_assignments`).
4. **Student visibility:** log in to the student portal as that student; the course appears under My courses; a different student not assigned does not see it.
5. **Open content:** open the course, a Markdown lesson, a lesson with a PDF resource, a link resource; confirm files download through signed URLs with correct type, and the images in lessons render (no external requests).
6. **Progress:** mark a lesson complete; confirm it persists after reload.
7. **Tenant isolation (approval 3):** repeat import/publish/assign in the second institution; confirm (a) a student of institution A gets 404/403 for institution B's course id and file URLs, (b) B's admin Dataset Setup shows only B's items and runs, (c) a staff user of A cannot read B's `/dataset-setup` or courses.
8. **Rollback/cleanup:** none is destructive; unpublish via the existing action if the course should return to draft; remove the test assignment via the existing UI.
Evidence to save: screenshots, API status codes, row counts of `courses`/`course_assignments`/`dataset_setup_items` before and after.
