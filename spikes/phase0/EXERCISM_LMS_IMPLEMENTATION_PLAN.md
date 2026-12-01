# LMS-AH – Exercism Coding Module: Implementation Plan

Status: **PLANNING ONLY.** Nothing described here is implemented. No application code, migration, Docker file, package or runner source was changed to produce this document.

How to read evidence labels used throughout:

| Label | Meaning |
|---|---|
| **[PROVEN]** | Observed in a file or output that exists in this repository (named in the text). |
| **[READ]** | Read directly in source/config files, but not executed by me. |
| **[PROPOSED]** | Design recommendation. Not built and not tested. |
| **[UNVERIFIED]** | Claimed elsewhere (for example `FINDINGS.md`) but not supported by anything I could find in the repository. |
| **[LEGAL REVIEW]** | Needs a qualified reviewer. This document draws no legal conclusion. |

---

## 1. Executive Summary

LMS-AH is today an institution-administration and student-records platform (campuses, programs, batches, sections, people, roles, audit, platform admin). It has **no learning layer**: there are no courses, assignments, assessments or gradebook, and the permission keys `lms.course.*`, `assessment.*`, `performance.read` are placeholders with nothing behind them.

The proposal is a **native coding module**, built inside LMS-AH, that uses Exercism's open Python curriculum as **content** and the Exercism Python test runner as an **isolated execution component**. LMS-AH stays the system of record: tracks, exercises, assignments, submissions, results, grades and progress all live in LMS-AH's PostgreSQL with forced row-level security. The hosted Exercism website is not used.

Key findings:

1. **Content is highly reusable.** The spike copy of `exercism/python` contains 21 concept exercises, 142 practice exercises and 67 concepts, each with Markdown instructions, a stub file, a test file and machine-readable metadata (`slug`, stable `uuid`, difficulty 1–9 for practice exercises, concept prerequisites). MIT-licensed [READ].
2. **The runner works for the happy path.** The official Python test runner image graded a passing and a failing `hello-world` solution under `--network none` and produced `results.json` version 3 in ~0.5 s [PROVEN – `spikes/phase0/scripts/exercism_runner_spike.output.txt`].
3. **The runner is not a sandbox.** It has no timeout, no memory/CPU/output limits, and runs student code in the same process that writes `results.json`. Everything that makes execution safe must be built by LMS-AH around it. The spike did **not** prove those safeguards (see §12.2).
4. **`FINDINGS.md` overstates what was proven.** It says the run used `little-sisters-essay` with `--read-only` and bounded compute. The actual script runs `hello-world` with **only** `--network none`. Those hardening flags are proposals, not proven results (see §2.3).
5. **Licensing needs review before production.** Curriculum: MIT. Runner: AGPL-3.0. Some exercises cite third-party sources. Attribution must travel with imported content (§13).
6. **Recommended approach:** ship a Python-only module first, operating independently but through a small coding-owned assignment abstraction that a future Courses/Assignments/Gradebook can consume. Execution runs in a **dedicated worker on a separate queue**, never in the FastAPI process, with the Docker socket never exposed to the API or the existing worker.

Complexity: Large overall (the execution engine and sandbox are the hard part). A usable Python MVP is roughly phases P0–P5 (§15).

---

## 2. Existing System Assessment

### 2.1 What LMS-AH already provides and the coding module reuses [READ]

| Area | Existing asset | Reuse in coding module |
|---|---|---|
| Tenancy | `tenant_id` on every tenant table, `UNIQUE(tenant_id,id)`, composite FKs, `ENABLE`+`FORCE` RLS on `app_tenant_id()`; `lms_app` has no BYPASSRLS | All coding tenant tables follow the same pattern; the golden isolation suite loops over every table with `tenant_id`, so new tables are covered automatically |
| Academic structure | `programs`, `academic_years`, `semesters`, `batches`, `sections`; `student_enrollments` links student→program/year/batch/section/semester with composite FKs; one active enrollment per student | Assignment targets (program / batch / section / semester / student) resolve to students through `student_enrollments` |
| People | `student_profiles`, `faculty_profiles`, `trainer_profiles`, `faculty_assignments` (section), `trainer_assignments` (batch/section) | Faculty/trainer authority over a section or batch comes from these scoped grants |
| Authorization | RBAC + ABAC (`scope_clause`, `scope_ancestry`), deny-by-default, route markers, permission cache | New `coding.*` permission keys; scope filtering on submissions and assignments |
| Async | ARQ + Redis worker, explicit `bind_tenant` per tenant, outbox with at-least-once handlers, `job_timeout=120`, `max_jobs=4` | A **separate** coding queue and worker; outbox for notifications |
| Idempotency | `crud/idempotency.py` (`Idempotency-Key`, per tenant+user, 24 h) | Submissions and imports |
| Rate limit | `crud/ratelimit.py` (per tenant+user) | Run/submit throttles |
| Audit | `toolkit.audit()` → `audit_events` (+ outbox) | All faculty actions and grade changes |
| Export | `crud/export.py` (CSV, formula guard, 5000-row cap) | Gradebook / results export |
| Storage | `core/storage.py` `ObjectStorage` + `tenant_key()`, local-disk adapter only | Large submission files and logs (S3 adapter is not built) |
| Frontend | `ResourcePage`, `DataTable`, `FormDialog`, `ImpactPanel`, Arctic design tokens; staff app (`router.tsx`) and a separate student-portal build (`router.student.tsx`) | Faculty pages in the admin app, student pages in the student portal |

### 2.2 What is missing and affects this module [READ]

* No Courses, Assignments, Assessments or Gradebook modules (§14).
* No object-storage adapter beyond local disk.
* No in-app notification inbox (email only).
* No student-portal feature code yet (the student feature folder is empty).
* The existing worker's global `job_timeout=120` and shared queue are unsuitable for long or untrusted workloads.

### 2.3 State of the Exercism spike (verified from files)

Present under `spikes/phase0/`:

* `src/exercism-python/` (curriculum, `LICENSE` = MIT, "Copyright (c) 2021 Exercism")
* `src/python-test-runner/` (runner source, Dockerfile, `LICENSE` = GNU AGPL v3)
* `work/exercism/{pass,fail,out-pass,out-fail}` (inputs and outputs of the run)
* `scripts/exercism_runner_spike.sh` and `scripts/exercism_runner_spike.output.txt`
* `FINDINGS.md` (≈56 KB, covers IOMAD, Exercism and Piston)

What the spike **actually did** (script and output) **[PROVEN]**:

```
docker build -q -t phase0-python-test-runner src/python-test-runner
docker run --rm --network none \
  -v work/exercism/<case>:/solution -v work/exercism/out-<case>:/output \
  phase0-python-test-runner hello-world /solution /output
```

* Exercise: `hello-world`. Pass case = the official `.meta/example.py`; fail case = a function returning `"Wrong"`.
* Pass: `1 passed in 0.59s`, `results.json` `status: "pass"`. Fail: `1 failed in 0.48s`, `status: "fail"`, assertion message present.
* Sandbox flags actually used: **`--network none` only.**

Discrepancies between `FINDINGS.md` and the repository:

| `FINDINGS.md` says | Repository shows | Consequence |
|---|---|---|
| §5.1: proof run used `little-sisters-essay`, `--read-only`, "bounded compute limits" | Script uses `hello-world`, `--network none` only; output shows no limits | Read-only root, memory/CPU/PID limits, user, capabilities, seccomp and timeouts are **[UNVERIFIED]** and must be proven in P0 |
| §7.1: license files are `LICENSE.md` | Files are named `LICENSE` (no extension) | Cosmetic, but the documentation should cite the real paths |
| §6/§8 propose JS/Jest and other language runners | Only the Python track and runner exist in the spike | Multi-language support is **proposed only** |
| JSON sample shows top-level `message` and per-test `test_code` as a test name | Real output uses `name` plus `test_code` (source of the test) | Parse the real v3 shape (§3.4), not the `FINDINGS.md` sample |

Not present: any JavaScript/other-language runner, the `exercism/problem-specifications` repository (source of canonical test data), the upstream commit identifier of the spike's `exercism/python` copy (no file recording it was found), or any measurement of memory, CPU, concurrency, cold-start or throughput.

---

## 3. Exercism Repository Analysis

All counts below were measured on the spike copy (`src/exercism-python`) [READ]. The upstream commit of that copy is not recorded; the importer must record and pin one (§9.1).

### 3.1 Repository structure

```
exercism-python/
  config.json          track manifest (language, slug, status, test_runner, files templates,
                       exercises.concept[], exercises.practice[], concepts[], tags)
  concepts/<slug>/     concept docs: about.md, introduction.md, links.json, config.json  (67)
  exercises/concept/<slug>/   21 concept exercises
  exercises/practice/<slug>/  142 practice exercises
  exercises/shared/    shared docs (help.md, tests.md, representations.md) + pytest.ini
  docs/                track-level docs (installation, learning, resources, tools ...)
  LICENSE  (MIT)       requirements*.txt, pytest.ini, pylintrc, bin/ (maintainer tooling)
```

### 3.2 Track manifest (`config.json`)

* `language: Python`, `slug: python`, `version: 3`, `online_editor` and `test_runner` (`average_run_time: 2`), `files` templates (`%{snake_slug}.py`, `%{snake_slug}_test.py`, `.meta/example.py`, `.meta/exemplar.py`).
* `status`: `concept_exercises`, `test_runner`, `representer`, `analyzer` flags.
* `exercises.concept[]` (21): `slug, name, uuid, concepts[], prerequisites[], status`. Statuses seen: `beta` (17), none (4).
* `exercises.practice[]` (142): `slug, name, uuid, practices[], prerequisites[], difficulty` (1–9) and, for some, `status` (`deprecated` 14, `wip` 3 across the whole track).
* Practice difficulty histogram (1…9): 34 / 28 / 32 / 24 / 10 / 7 / 5 / 1 / 1.
* `concepts[]` (67): `uuid, slug, name`. `tags`: paradigm, typing, execution mode, platform, runtime.

### 3.3 Exercise anatomy

| Part | Practice exercise | Concept exercise | Representation in LMS-AH |
|---|---|---|---|
| Problem statement | `.docs/instructions.md`; `.docs/instructions.append.md` in 58 exercises; `.docs/introduction.md` in 56 | `.docs/instructions.md`, `.docs/introduction.md` | Stored as Markdown on the exercise **version** (append file concatenated, relative links rewritten) |
| Hints | none (shared `help.md` only) | `.docs/hints.md` (all 21) | `hints_md` on the version; unlock policy per assignment |
| Starter code | `<snake_slug>.py` (stub; `pass` / `NotImplementedError`) | same | `starter_files` JSON (filename→content) |
| Tests | `<snake_slug>_test.py` (2,220 test functions in 142 files; one exercise has two test files) | same | `test_files` on the version, **never sent to students unless marked visible** |
| Reference solution | `.meta/example.py` | `.meta/exemplar.py` | Stored only for **import validation**; never exposed to students |
| Metadata | `.meta/config.json`: `authors, contributors, files{solution,test,example}, blurb, source, source_url` | same + `icon` | Columns + `attribution` JSON snapshot |
| Generator | `.meta/template.j2`, `.meta/tests.toml` (136 present: which canonical cases are skipped) | none | Ignored (maintainer tooling) |
| Design notes | none | `.meta/design.md` | Ignored or stored as faculty-only note |

Identity and progression: `slug` is the human key, `uuid` the stable key; progression comes from `concepts` (taught), `practices` (practised) and `prerequisites` (required concepts). Practice exercises add numeric `difficulty`. Concept exercises have none.

### 3.4 Test execution requirements

* Python 3.13 image, `pytest~=8.4`, `pytest-subtests~=0.14` (runner `requirements.txt` also lists `black<=25.1.0`, `tomli` for older Pythons).
* Tests are `unittest`-style classes run by pytest; some use `subtests` and `@pytest.mark.task(taskno=N)` (concept exercises).
* The test file imports the student module by name (`from hello_world import hello`), so student file name must equal the stub name.
* Exercises have no third-party dependencies beyond the standard library (not exhaustively audited; the importer must check imports during validation).

### 3.5 What can be reused directly and what must be transformed

| Reuse as is | Transform | Do not import |
|---|---|---|
| Instruction/introduction/hints Markdown (text) | Merge `instructions.append.md`; rewrite relative links; sanitise HTML when rendering | `.meta/template.j2`, `tests.toml`, `design.md`, maintainer `bin/` |
| Stub files and test files (bytes) | Extract per-test metadata (name, task id) by running collection in a runner container; assign default weights and visibility | Reference solutions as student-visible content |
| `uuid`, `slug`, `difficulty`, `concepts`, `prerequisites` | Map status: skip `deprecated` and `wip` by default | Exercism website content, mentoring, profile or progress data |
| `authors`, `contributors`, `source`, `source_url` | Snapshot into `attribution` JSON for display and licence notice | |

---

## 4. Functional Requirements

### 4.1 Faculty / Admin

| ID | Requirement |
|---|---|
| F1 | Create/edit/deactivate **coding tracks** (language, name, description) |
| F2 | **Import selected exercises** from a pinned Exercism snapshot, with preview, de-duplication and validation |
| F3 | Organise exercises by language, concept/topic and difficulty; filter and search |
| F4 | Edit imported content as a **new version** (never mutate a version in use) |
| F5 | Configure per-test weight and visibility (sample vs hidden) |
| F6 | Create **coding assignments**: pinned exercise version, title, instructions note, open/due dates, late policy, attempt limit, max points, grading mode (auto / manual / hybrid), hints policy |
| F7 | Assign to program, batch, section, semester or individual students, within the faculty member's scope |
| F8 | Grant per-student extensions / extra attempts with reason (audited) |
| F9 | View all submissions in scope; filter by assignment, student, status, date |
| F10 | Review code (read-only editor), test results, execution log summary |
| F11 | Provide feedback (overall + line comments) and manual score override with reason |
| F12 | Publish or withhold grades; export grades (CSV) |
| F13 | Re-run a submission (new runner version, infra error) |
| F14 | Monitor progress and performance at student, section and batch level |

### 4.2 Student

| ID | Requirement |
|---|---|
| S1 | See assigned exercises with due dates, attempts left, status |
| S2 | Browse available tracks/exercises (only if the institution enables self-practice) |
| S3 | Read instructions, introduction, hints (per policy) |
| S4 | See starter code; write and edit code; draft autosave |
| S5 | **Run** sample tests (does not use an attempt) |
| S6 | **Submit** (uses an attempt; confirmation shown) |
| S7 | See per-test results and error messages (hidden tests show name/status only per policy) |
| S8 | Review submission history and diff between attempts |
| S9 | Track progress by track/concept |
| S10 | Retry after failure while attempts remain |
| S11 | See faculty feedback and published grade |

### 4.3 Additional enterprise requirements (recommended)

* **Hidden tests and weighting** so grading is not simply the public test file.
* **Late policy and accommodations** (extensions, extra attempts, audit trail).
* **Rubric / manual grading** layered on auto score; grade versioning; publish workflow.
* **Plagiarism / similarity** check across a section (normalised token similarity), faculty-only.
* **Quotas and fairness**: per-student run rate, in-flight cap, per-tenant concurrent runners, queue priority for graded submissions over practice runs.
* **Accessibility**: keyboard-operable editor, screen-reader labels, high-contrast tokens, no time pressure on practice runs.
* **Observability**: queue depth, run duration, timeouts, OOM, runner errors per tenant; alerts.
* **Data governance**: retention window for submission code and logs; export/erase on request; no student code in logs.
* **Authoring beyond Exercism**: faculty-authored exercises with own tests (later phase).
* **Integrations**: gradebook feed, LTI/API later; email notifications through the existing outbox.
* **Exam mode** (time-boxed, restricted hints) — later, and requires separate security review.

---

## 5. Faculty Workflow

1. **Set up track.** Faculty with `coding.track.manage` creates "Python Fundamentals".
2. **Import.** Opens the catalogue of bundled sources (for example "Exercism Python @ <pinned commit>"), previews exercises (kind, difficulty, concepts, status), selects some, confirms. An import job validates each exercise by running its reference solution through the runner (must pass) and its stub (should fail), then creates versions. Failures are reported per exercise; nothing partial is activated.
3. **Curate.** Adjusts order, concepts, difficulty label; marks hidden tests and weights; optionally creates version 2 with edited instructions.
4. **Assign.** Builds an assignment: choose exercise (version pinned), dates, attempts, points, late policy, grading mode; picks targets (section(s), batch, program/semester, individual students) limited to their scope. Publishing materialises the list of students; a worker reconciles later enrolment changes.
5. **Monitor.** Assignment page shows submitted / not started / passing / failing, queue state, per-student attempts.
6. **Review.** Opens a submission: code, per-test results, run metadata, similarity flags; adds feedback and optionally overrides the score with a reason.
7. **Publish grades.** Publishes selected or all grades; students are notified; CSV export available.
8. **Analyse.** Batch and section dashboards: completion, pass rate, attempts to pass, hardest tests, inactive students.

---

## 6. Student Workflow

1. Opens the **Coding** area of the student portal; sees assigned exercises and (if enabled) the track catalogue.
2. Opens an exercise: instructions, hints (as allowed), starter code in the editor.
3. Writes code; draft autosaves.
4. **Run tests**: a sample run is queued; the results panel shows per-test pass/fail and messages when finished (polling with backoff in phase 1).
5. **Submit**: confirms; an attempt is consumed; submission is queued; results appear; score computed.
6. If failing and attempts remain, edits and resubmits; history lists every attempt with status and score.
7. Receives faculty feedback and the published grade; progress page updates.

---

## 7. Proposed System Architecture

### 7.1 Principles [PROPOSED]

* The API never executes student code. It writes rows and enqueues jobs.
* Execution happens only in **ephemeral, unprivileged, network-less containers** started by a **dedicated coding worker** that is the only component allowed to talk to a container engine, and only through a restricted interface.
* LMS-AH is the system of record. The runner image is a stateless function: files in, `results.json` out.
* Tenant isolation: every job carries a tenant id that the worker binds explicitly (`bind_tenant`) before touching data; the container itself is tenant-agnostic and holds no tenant data.

### 7.2 Overall architecture

```mermaid
flowchart LR
  subgraph Clients
    A["Admin / Faculty app (React)"]
    S["Student portal (React)"]
  end
  CADDY["Caddy HTTPS gateway"]
  subgraph Core["LMS-AH core"]
    API["FastAPI: modules/coding (faculty + student routers)"]
    PG[("PostgreSQL 16 with forced RLS")]
    RD[("Redis: ARQ queues + rate limits")]
    MW["Existing ARQ worker (outbox, email)"]
    ST[("Object storage (tenant keyed)")]
  end
  subgraph Exec["Execution plane (isolated)"]
    CW["coding-worker (dedicated queue 'coding')"]
    PX["Restricted container interface (socket proxy or runner node agent)"]
    R1["Ephemeral runner container: no network, read-only, capped"]
    R2["Ephemeral runner container"]
  end
  SNAP["Pinned Exercism snapshot (bundled content)"]
  A --> CADDY
  S --> CADDY
  CADDY --> API
  API --> PG
  API --> RD
  API --> ST
  API -. "bundled import source" .-> SNAP
  RD --> CW
  CW -->|"bind_tenant, read job and files"| PG
  CW --> PX
  PX --> R1
  PX --> R2
  R1 -->|"results.json v3"| CW
  R2 -->|"results.json v3"| CW
  CW -->|"write results, grade, progress"| PG
  CW --> RD
  MW --> PG
  PG -->|"outbox events"| MW
```

### 7.3 Where each concern lives

| Concern | Component |
|---|---|
| Authentication, tenant resolution, RBAC/ABAC | Existing FastAPI pipeline (unchanged) |
| Catalogue, assignments, submissions API | `modules/coding/*` (new) |
| Content import | Import service + job on the coding queue (runs runner validation) |
| Execution | `coding-worker` + runner containers |
| Grading, progress | Executed by the coding worker in the result transaction, via the same service functions the API can call (for re-grade) |
| Notifications | Existing outbox → main worker → email |

---

## 8. Database Schema and ER Relationships

### 8.1 Design rules

* Every tenant table: `tenant_id uuid NOT NULL REFERENCES tenants`, `UNIQUE(tenant_id,id)`, composite FKs `(tenant_id, x_id)`, `ENABLE`+`FORCE` RLS with the standard `app_tenant_id()` policy, explicit least-privilege grants to `lms_app`, `updated_at` trigger where rows are updated, `created_by/updated_by/version` where editable (`ActorMixin` pattern).
* Hand-written additive migration(s); no change to existing tables in the first release.
* **Reuse, don't duplicate:** students (`student_profiles`), faculty (`faculty_profiles`), structure (`programs`, `batches`, `sections`, `semesters`), audit (`audit_events`), idempotency (`idempotency_keys`), outbox (`outbox_events`), storage (`ObjectStorage`). **Difficulty and categories use columns and a concept table, not separate lookup tables.**
* Immutable rows (versions, results) get insert-only grants plus an immutability trigger (same technique as `audit_events`).

### 8.2 Platform-owned reference tables (no `tenant_id`; read-only for `lms_app`, like the permission catalogue)

**`coding_languages`** — purpose: supported languages and their runner. Columns: `id`, `key` (unique, e.g. `python`), `name`, `runner_image` (digest-pinned), `runner_version`, `file_extension`, `default_limits jsonb` (memory, cpu, pids, wall seconds, output bytes), `status`. PK `id`. Indexes: unique `key`. RLS: none (global reference data, written only by migrations/seed script). Note: because it is global it is excluded from the "has tenant_id" RLS loop like `tenant_domains`; this must be stated in the isolation tests.

### 8.3 Tenant tables

| # | Table | Purpose | Important columns | Keys / constraints | Indexes | Notes |
|---|---|---|---|---|---|---|
| 1 | `coding_tracks` | A collection of exercises in one language | `id, tenant_id, language_id→coding_languages, name, slug, description, source_kind (exercism\|custom), source_ref (snapshot id), status, created_by, updated_by, version` | PK `id`; `UNIQUE(tenant_id,id)`; `UNIQUE(tenant_id,slug)` | `(tenant_id,status)` | `language_id` is a global FK (no tenant) |
| 2 | `coding_concepts` | Topics/concepts (Exercism `concepts[]`) | `id, tenant_id, track_id, slug, name, summary_md, source_uuid` | `UNIQUE(tenant_id,track_id,slug)`; FK `(tenant_id,track_id)` | `(tenant_id,track_id)` | Replaces a separate "category" table |
| 3 | `coding_exercises` | Logical exercise within a track | `id, tenant_id, track_id, slug, name, kind (concept\|practice\|custom), difficulty smallint CHECK 1..10 NULL, blurb, source_uuid, active_version_id, status (draft\|active\|retired), position, created_by, updated_by, version` | `UNIQUE(tenant_id,track_id,slug)`; FK `(tenant_id,track_id)`; FK `(tenant_id,active_version_id)` deferred | `(tenant_id,track_id,status)`, `(tenant_id,difficulty)` | Difficulty label ("Easy" …) is a UI mapping, no table |
| 4 | `coding_exercise_concepts` | Concept links | `tenant_id, exercise_id, concept_id, relation (teaches\|practices\|prerequisite)` | PK `(tenant_id,exercise_id,concept_id,relation)`; composite FKs | `(tenant_id,concept_id)` | |
| 5 | `coding_exercise_versions` | **Immutable** content snapshot | `id, tenant_id, exercise_id, version_no, instructions_md, introduction_md, hints_md, starter_files jsonb, test_files jsonb (or storage keys), reference_files_key (storage key, faculty/validation only), runner_slug (exercise slug passed to runner), content_sha256, source_commit, attribution jsonb (authors, contributors, source, source_url, license, upstream_path), validated_at, validation_status, created_by` | `UNIQUE(tenant_id,exercise_id,version_no)`; `UNIQUE(tenant_id,exercise_id,content_sha256)`; FK `(tenant_id,exercise_id)` | `(tenant_id,exercise_id)` | Insert-only + immutability trigger; large blobs via `ObjectStorage` if above a size threshold |
| 6 | `coding_exercise_test_cases` | Per-test metadata for grading | `id, tenant_id, exercise_version_id, test_name, task_id, visibility (sample\|hidden), weight numeric, position` | `UNIQUE(tenant_id,exercise_version_id,test_name)`; FK `(tenant_id,exercise_version_id)` | `(tenant_id,exercise_version_id)` | Names come from collection output; unknown names in a result are recorded with default weight |
| 7 | `coding_assignments` | Faculty-created assignment | `id, tenant_id, exercise_version_id, title, note_md, opens_at, due_at, close_at, late_policy jsonb, max_attempts int NULL, max_points numeric, grading_mode (auto\|manual\|hybrid), attempt_policy (best\|latest\|first), hints_policy, status (draft\|published\|closed), academic_year_id NULL, semester_id NULL, created_by, updated_by, version` | `UNIQUE(tenant_id,id)`; FK `(tenant_id,exercise_version_id)`; FK `(tenant_id,semester_id)` | `(tenant_id,status,due_at)` | Future `course_id` added later (nullable) |
| 8 | `coding_assignment_targets` | What the assignment was addressed to | `tenant_id, assignment_id, target_type (program\|batch\|section\|student), program_id, batch_id, section_id, student_id` + `CHECK` that exactly the matching id is set | PK `id`; composite FKs to `programs`, `batches`, `sections`, `student_profiles` | `(tenant_id,assignment_id)` | Authorised against the actor's scope at write time |
| 9 | `coding_assignment_students` | Materialised per-student assignment | `id, tenant_id, assignment_id, student_id→student_profiles, status (assigned\|in_progress\|submitted\|graded\|excused), attempts_used, extra_attempts, due_override, best_submission_id, first_opened_at, last_activity_at` | `UNIQUE(tenant_id,assignment_id,student_id)`; composite FKs | `(tenant_id,student_id,status)`, `(tenant_id,assignment_id)` | Reconciled by a worker when enrolments change; "student exercise assignments" |
| 10 | `coding_submissions` | One run or submission of code | `id, tenant_id, student_id, exercise_version_id, assignment_student_id NULL, kind (run\|submit), attempt_no NULL, files jsonb (or storage key), files_sha256, status (queued\|running\|completed\|failed\|timeout\|cancelled), idempotency_key, submitted_at, completed_at, created_by` | FK `(tenant_id,student_id)`, `(tenant_id,exercise_version_id)`, `(tenant_id,assignment_student_id)`; `UNIQUE(tenant_id,assignment_student_id,attempt_no) WHERE kind='submit'` | `(tenant_id,student_id,submitted_at DESC)`, `(tenant_id,assignment_student_id)`, `(tenant_id,status)` | Files immutable after creation (trigger) |
| 11 | `coding_execution_jobs` | Execution attempt(s) of a submission | `id, tenant_id, submission_id, runner_image_digest, state (queued\|running\|done\|error\|timeout\|oom\|killed), try_no, enqueued_at, started_at, finished_at, duration_ms, exit_code, timed_out, oom_killed, error_code, error_detail (short, sanitised), worker_id, log_key (storage key, truncated output)` | `UNIQUE(tenant_id,submission_id,try_no)`; FK `(tenant_id,submission_id)` | `(tenant_id,state,enqueued_at)` | Updated only by the worker |
| 12 | `coding_test_results` | Parsed `results.json` rows | `id, tenant_id, submission_id, test_name, task_id, status (pass\|fail\|error), message (capped), output (capped), duration_ms, test_case_id NULL, points_awarded numeric` | `UNIQUE(tenant_id,submission_id,test_name)`; FK `(tenant_id,submission_id)` | `(tenant_id,submission_id)` | Insert-only; uniqueness makes at-least-once result writing safe. Run-level `status`/`message` stored on the job |
| 13 | `coding_feedback` | Faculty comments | `id, tenant_id, submission_id, author_user_id, body_md, line_comments jsonb, visible_to_student bool, created_at` | FK `(tenant_id,submission_id)` | `(tenant_id,submission_id)` | |
| 14 | `coding_grades` | Grade of a student on an assignment | `id, tenant_id, assignment_student_id, submission_id (chosen), auto_score, manual_adjustment, late_penalty, final_score, reason, graded_by, graded_at, published_at, version` | `UNIQUE(tenant_id,assignment_student_id)`; FK `(tenant_id,assignment_student_id)` | `(tenant_id,published_at)` | History: each change also audited (`before_state/after_state`) |
| 15 | `coding_student_progress` | Rolling progress per student and exercise | `tenant_id, student_id, exercise_id, track_id, status (available\|in_progress\|solved), attempts, best_pass_ratio, first_solved_at, last_activity_at` | PK `(tenant_id,student_id,exercise_id)`; composite FKs | `(tenant_id,student_id,track_id)`, `(tenant_id,track_id,status)` | Derived data, rebuildable from submissions |
| 16 | `coding_import_jobs` | Import tracking | `id, tenant_id, track_id, source_ref, requested_slugs jsonb, status, summary jsonb, created_by` | FK `(tenant_id,track_id)` | `(tenant_id,created_at DESC)` | Mirrors the existing `import_jobs` idea but kept separate to avoid coupling to people imports |

### 8.4 RLS and grants summary [PROPOSED]

* All 16 tenant tables: `ENABLE`+`FORCE` RLS, policy `tenant_id = app_tenant_id()` (USING and WITH CHECK).
* `lms_app` grants: `SELECT, INSERT, UPDATE` on editable tables; **`SELECT, INSERT` only** on `coding_exercise_versions`, `coding_test_results`; no `DELETE` anywhere initially (retire/close instead; a retention job later).
* Student visibility is enforced in the **service layer** (a student sees only their rows through `student_id`), exactly as other student-facing data is, and the golden isolation suite is extended with Tenant A/B coding data.
* The worker connects as `lms_app` and calls `bind_tenant(tenant_id)` taken from the job row it just read, never from a payload.

### 8.5 Entity relationship diagram

```mermaid
erDiagram
  TENANTS ||--o{ CODING_TRACKS : owns
  CODING_LANGUAGES ||--o{ CODING_TRACKS : "runs with"
  CODING_TRACKS ||--o{ CODING_EXERCISES : contains
  CODING_TRACKS ||--o{ CODING_CONCEPTS : defines
  CODING_EXERCISES ||--o{ CODING_EXERCISE_CONCEPTS : tagged
  CODING_CONCEPTS ||--o{ CODING_EXERCISE_CONCEPTS : tagged
  CODING_EXERCISES ||--o{ CODING_EXERCISE_VERSIONS : "has versions"
  CODING_EXERCISE_VERSIONS ||--o{ CODING_EXERCISE_TEST_CASES : "has tests"
  CODING_EXERCISE_VERSIONS ||--o{ CODING_ASSIGNMENTS : "pinned by"
  CODING_ASSIGNMENTS ||--o{ CODING_ASSIGNMENT_TARGETS : "addressed to"
  CODING_ASSIGNMENTS ||--o{ CODING_ASSIGNMENT_STUDENTS : materialises
  STUDENT_PROFILES ||--o{ CODING_ASSIGNMENT_STUDENTS : receives
  PROGRAMS ||--o{ CODING_ASSIGNMENT_TARGETS : target
  BATCHES ||--o{ CODING_ASSIGNMENT_TARGETS : target
  SECTIONS ||--o{ CODING_ASSIGNMENT_TARGETS : target
  STUDENT_ENROLLMENTS }o--|| STUDENT_PROFILES : "enrols"
  STUDENT_ENROLLMENTS }o--|| SECTIONS : "in"
  STUDENT_ENROLLMENTS }o--|| BATCHES : "in"
  CODING_ASSIGNMENT_STUDENTS ||--o{ CODING_SUBMISSIONS : attempts
  STUDENT_PROFILES ||--o{ CODING_SUBMISSIONS : writes
  CODING_EXERCISE_VERSIONS ||--o{ CODING_SUBMISSIONS : "solved against"
  CODING_SUBMISSIONS ||--o{ CODING_EXECUTION_JOBS : "executed by"
  CODING_SUBMISSIONS ||--o{ CODING_TEST_RESULTS : produces
  CODING_SUBMISSIONS ||--o{ CODING_FEEDBACK : receives
  CODING_ASSIGNMENT_STUDENTS ||--o| CODING_GRADES : graded
  STUDENT_PROFILES ||--o{ CODING_STUDENT_PROGRESS : tracks
  CODING_EXERCISES ||--o{ CODING_STUDENT_PROGRESS : tracks
  FACULTY_PROFILES ||--o{ FACULTY_ASSIGNMENTS : teaches
  SECTIONS ||--o{ FACULTY_ASSIGNMENTS : "taught in"
  CODING_TRACKS ||--o{ CODING_IMPORT_JOBS : imports
```

---

## 9. Backend Module Architecture

### 9.1 Layout [PROPOSED]

```
backend/app/modules/coding/
  models.py            SQLAlchemy mirrors of the tables
  schemas.py           request/response models (camelCase, StrictRequest, extra=forbid)
  permissions.py       new coding.* keys (catalogue entry + system role mapping)
  router_faculty.py    /api/v1/coding/...        (coding.* permissions, scoped)
  router_student.py    /api/v1/coding/me/...     (student baseline permission, own rows only)
  importer.py          Exercism snapshot reader + validation gate
  catalogue.py         tracks / exercises / versions / concepts
  assignments.py       assignments, targets, materialisation, reconcile
  submissions.py       run/submit, attempt accounting, idempotency
  execution.py         job creation, queue enqueue, state machine
  runner_client.py     the ONLY place that launches containers (worker side only)
  results.py           strict v3 results.json parsing, mapping to test cases
  grading.py           scoring, late policy, override, publish
  progress.py          progress projection
  similarity.py        (later) plagiarism checks
backend/app/workers/coding.py   run_submission, validate_import, reconcile_assignment, reap_orphans
```

The pinned Exercism snapshot is **bundled content** (a versioned directory in the repository or image with a recorded commit SHA and a manifest), so imports are reproducible and do not reach the internet at runtime. Updating the snapshot is a deliberate release step.

### 9.2 Services and responsibilities

| Service | Responsibility |
|---|---|
| Exercise import | Read snapshot manifest; list importable exercises (skip `deprecated`/`wip`); copy files; merge append docs; rewrite links; compute `content_sha256`; **validation gate**: run reference solution (must pass) and stub (should not pass) through the runner; create track/concepts/exercise/version/test cases; one transaction per exercise; idempotent by `(track, slug, content_sha256)` |
| Submission | Authorise (assignment open, attempts left, student targeted), rate-limit, store files, create submission + job, enqueue; `Idempotency-Key` required |
| Execution job | State machine, enqueue on queue `coding`, retries for infrastructure errors only, never for timeouts |
| Result processing | Strictly validate `results.json`, store rows, map to test cases, compute points |
| Grading | Auto score = sum of weights of passing tests ÷ total × max points; attempt policy; late penalty; manual override with reason; publish |
| Progress | Update `coding_student_progress` in the result transaction |

### 9.3 Permissions [PROPOSED]

New keys (names illustrative): `coding.track.view|manage`, `coding.exercise.view|import|manage`, `coding.assignment.view|create|update|publish|close`, `coding.submission.view` (scoped), `coding.review` (feedback), `coding.grade` (override/publish), `coding.progress.view` (scoped), `coding.export`, and student `coding.learn`. Existing placeholder keys are left untouched. Roles are mapped through the catalogue and `sync_system_roles`; any grant change invalidates the permission cache as today.

### 9.4 Lifecycle: assignment → submission → execution → grading → publication

1. Faculty creates a draft assignment pinned to an exercise version; adds targets (checked against their scope).
2. **Publish:** materialise `coding_assignment_students` from targets via `student_enrollments`; audit; outbox event `coding.assignment.published`.
3. Student opens it (`first_opened_at`), edits, optionally **runs** sample tests (a `kind=run` submission, not counted).
4. Student **submits**: attempt check, idempotency, store files, create `coding_submissions(queued)` + `coding_execution_jobs(queued)`, enqueue `run_submission(job_id)`.
5. `coding-worker` picks the job, reads it with an explicit tenant bind, assembles a fresh temp directory (student files + trusted tests), launches the runner container with limits, waits with a wall-clock timeout, collects `results.json` and a capped log, destroys container and temp directory.
6. Results are parsed and written in one tenant-bound transaction; score computed; submission `completed`; progress updated; assignment-student best submission updated per attempt policy.
7. Auto-graded: grade row created (published immediately or held, per assignment setting). Manual/hybrid: appears in the faculty review queue.
8. Faculty review (feedback, override) → **publish** → outbox event → student email/in-app notification.

Assignment states: `draft → published → closed` (reopen allowed with reason). Submission states: `queued → running → completed | failed | timeout | cancelled`.

---

## 10. API Specifications

Base `/api/v1/coding`. JSON is camelCase inside the existing `{data, meta}` / `{error:{code,message,details,correlationId}}` envelope. All writes accept `Idempotency-Key`. Errors follow current codes (403 missing permission, 404 out of scope, 409 conflict, 422 validation, 429 rate limit).

### 10.1 Faculty / admin

| Method & path | Permission | Purpose |
|---|---|---|
| `GET /tracks`, `POST /tracks`, `GET/PATCH /tracks/{id}`, `POST /tracks/{id}/activate\|deactivate` | `coding.track.*` | Track CRUD |
| `GET /sources` | `coding.exercise.import` | Bundled sources (language, snapshot commit, counts) |
| `GET /sources/{source}/exercises?kind&difficulty&concept&q` | same | Preview importable exercises with flags (already imported, deprecated) |
| `POST /tracks/{id}/imports` `{sourceId, exerciseSlugs[]}` → 202 `{jobId}` | same | Start import job |
| `GET /imports/{jobId}` | same | Per-exercise result and validation outcome |
| `GET /exercises?trackId&kind&difficulty&concept&status&q` | `coding.exercise.view` | Catalogue list (paginated, sortable) |
| `GET/PATCH /exercises/{id}` | `coding.exercise.manage` | Metadata, status, position |
| `GET /exercises/{id}/versions`, `POST /exercises/{id}/versions`, `POST /exercises/{id}/versions/{n}/activate` | same | New immutable version, activate |
| `GET/PUT /exercise-versions/{id}/test-cases` | same | Weights and visibility |
| `GET/POST /assignments`, `GET/PATCH /assignments/{id}` | `coding.assignment.*` | Assignment CRUD (stale `version` → 409) |
| `POST /assignments/{id}/publish\|close\|reopen` | `coding.assignment.publish\|close` | Lifecycle (reopen needs `reason`) |
| `GET/PUT /assignments/{id}/targets` | `coding.assignment.update` | Targets, checked against actor scope |
| `GET /assignments/{id}/students` | `coding.submission.view` | Per-student status, attempts, score |
| `POST /assignments/{id}/students/{studentId}/extension` `{dueAt?, extraAttempts?, reason}` | `coding.assignment.update` | Accommodation (audited) |
| `GET /submissions?assignmentId&studentId&status&from&to` | `coding.submission.view` (scoped) | Submissions in scope |
| `GET /submissions/{id}` | same | Code, results, job metadata |
| `POST /submissions/{id}/rerun` | `coding.review` | New execution try |
| `POST /submissions/{id}/feedback` | `coding.review` | Feedback and line comments |
| `PUT /assignment-students/{id}/grade` `{manualAdjustment?, reason}` | `coding.grade` | Override |
| `POST /assignments/{id}/grades/publish` `{assignmentStudentIds?}` | `coding.grade` | Publish |
| `GET /assignments/{id}/grades/export` | `coding.export` + read | CSV (reuses `crud/export.py`) |
| `GET /analytics/overview`, `/analytics/assignments/{id}`, `/analytics/students/{id}` | `coding.progress.view` (scoped) | Dashboards |

### 10.2 Student (own data only)

| Method & path | Purpose |
|---|---|
| `GET /me/assignments?status` | Assigned exercises |
| `GET /me/assignments/{id}` | Detail with attempts left, due, policy |
| `GET /me/tracks`, `GET /me/exercises?trackId&concept&difficulty` | Catalogue (only if self-practice is enabled) |
| `GET /me/exercises/{id}` | Student-safe view: instructions, hints per policy, starter files, **visible tests only**; never hidden tests or reference solutions |
| `PUT /me/exercises/{id}/draft` | Autosave draft |
| `POST /me/exercises/{id}/runs` `{files}` → 202 | Sample run (not counted; stricter rate limit) |
| `POST /me/assignments/{id}/submissions` `{files}` → 202 | Submit (counted) |
| `GET /me/submissions?assignmentId` / `GET /me/submissions/{id}` | History / poll status and filtered results |
| `GET /me/progress`, `GET /me/feedback` | Progress and published feedback/grades |

### 10.3 Example payloads [PROPOSED]

Submit:

```http
POST /api/v1/coding/me/assignments/7c1e…/submissions
Idempotency-Key: 5d0e…
{ "files": { "two_fer.py": "def two_fer(name='you'):\n    return f'One for {name}, one for me.'\n" } }
```
```json
{ "data": { "submissionId": "a91…", "attemptNo": 2, "status": "queued", "attemptsLeft": 1 }, "meta": {} }
```

Poll:

```json
{ "data": {
  "submissionId": "a91…", "status": "completed", "runStatus": "fail", "score": 66.7,
  "tests": [
    { "name": "TwoFerTest.test_no_name_given", "status": "pass", "taskId": 0 },
    { "name": "TwoFerTest.test_a_name_given", "status": "fail",
      "message": "AssertionError: 'One for you…' != 'One for Alice…'" },
    { "name": "(hidden test 1)", "status": "fail", "message": null }
  ],
  "finishedAt": "2026-11-19T10:15:02Z" }, "meta": {} }
```

Limits: files ≤ 10 per submission, ≤ 100 KB each, ≤ 256 KB total; runs 10/min per student, 2 in flight per student; per-tenant concurrent run cap (configurable) [PROPOSED values].

---

## 11. Frontend Architecture

### 11.1 Structure [PROPOSED]

```
frontend/src/features/coding/
  faculty/   CodingDashboard, TracksPage, TrackDetailPage, ImportDialog (preview + select),
             ExercisesPage, ExerciseDetailPage (versions, tests/weights), AssignmentsPage,
             AssignmentBuilder (stepper: exercise → rules → targets → review),
             AssignmentDetailPage (students table), SubmissionReviewPage, AnalyticsPage
  student/   CodingHome, MyAssignmentsPage, TrackBrowser, ExercisePage (instructions | editor | results),
             SubmissionHistory, ProgressPage
  shared/    CodeEditor (lazy), ResultsPanel, TestResultRow, DiffView, StatusBadge,
             useSubmissionPolling, api.ts
```

* Faculty pages use `ResourcePage`/`DataTable`/`FormDialog`/`ImpactPanel` and the existing breadcrumbs; routes under `/app/coding/*` in `router.tsx`, nav entries in `navigation/nav.ts` gated by permission keys mirrored in `lib/permissions.ts`.
* Student pages are added to **`router.student.tsx`** (the student portal build) and, if the unified build is used, `/student/coding/*`.
* Server-state through the existing React Query setup; polling with backoff (1 s → 5 s) until a terminal status; SSE can follow later.
* Design tokens only (no hex); the editor theme reads CSS variables.

### 11.2 Key screens

| Screen | Content |
|---|---|
| Faculty dashboard | Active assignments, due soon, submissions awaiting review, queue health indicator, pass-rate trend |
| Student dashboard | Due soon, in progress, recently graded, track progress |
| Track / exercise lists | Filters: language, concept, difficulty, status; search; sort; pagination |
| Exercise details | Instructions, introduction, hints (policy), concepts, difficulty, attribution/licence footer |
| Editor workspace | Split view: instructions (left), editor (right), results panel (bottom), Run / Submit buttons, attempts-left badge, autosave state |
| Results panel | Overall status chip, per-test rows (pass/fail, message in monospace, truncated with "show more"), run duration, timeout/OOM explanation in plain language |
| Submission history | Table of attempts with status, score, time; open any attempt read-only; diff against previous |
| Faculty review | Code viewer with line comments, per-test results, run metadata, similarity flags, feedback box, score override with reason, publish |
| Analytics | Completion and pass rates by batch/section, attempts-to-pass, hardest tests, inactive students; CSV export |

### 11.3 Editor choice: CodeMirror 6 vs Monaco

| Criterion | CodeMirror 6 | Monaco |
|---|---|---|
| Bundle weight | Modular, typically a few hundred KB with Python mode | Several MB plus separate language workers |
| CSP | Works with `script-src 'self'` | Needs workers (often `blob:`/`worker-src`), conflicts with the strict production CSP in `Caddyfile.prod` |
| Mobile / touch | Good | Weak |
| Accessibility | Good keyboard and ARIA support; screen-reader mode | Good, heavier |
| Theming with design tokens | Simple CSS-variable themes | Possible but heavier |
| Features needed here (syntax highlight, indent, line numbers, read-only, diff via merge extension) | Sufficient | Richer (IntelliSense) but IntelliSense is **not wanted** during graded exercises |

**Recommendation: CodeMirror 6, lazy-loaded** on editor routes only. This adds new npm dependencies and needs TL approval (project rule: ask before stack changes). Disable autocomplete suggestions by default for graded work.

---

## 12. Secure Execution Engine Design

### 12.1 What the runner does [READ]

* Invocation: `sh /opt/test-runner/bin/run.sh <slug> <input_dir> <output_dir> [pytest args]` → `bin/run.py` → `runner.run()`.
* **Input contract:** `<input_dir>` must contain the student's solution file(s) **and** the test file(s). If `<input_dir>/.meta/config.json` exists, its `files.test` list names the test files; otherwise it expects `<snake_slug>_test.py`. The platform must therefore assemble this directory itself.
* **Execution:** `pytest.main([... , "--tb=no", <test files>], plugins=[ResultsReporter()])` in the **same process**. Student code is imported by the tests, so it runs inside the process that later writes the report.
* **Output:** after pytest returns, `results.json` is written to `<output_dir>`; then `.pytest_cache` and `__pycache__` are removed from the input directory when owned by the output file's owner.
* **Status:** `pass` when pytest exits OK; `fail` on `TESTS_FAILED`; `error` with a message for any other exit code (collection error, import error, syntax error). Per-test `status` is `pass | fail | error`.
* **`results.json` (version 3) [PROVEN shape]:** `{ "version": 3, "status": "pass|fail|error", "message"?: str, "tests": [ { "name", "status", "message"?, "test_code", "task_id", "output"? } ] }`. Captured stdout of a failing test goes in `output`. Parsing must tolerate absent optional fields and cap sizes.
* **Timeouts:** **none.** An infinite loop hangs the container until something external kills it.
* **Memory / CPU / output / processes:** **none** inside the runner. Whatever the container is started with applies.
* **Failure handling:** exceptions during collection/import become `status: "error"` with a message; a crash of the interpreter produces no `results.json` at all (the platform must treat a missing or invalid file as an infrastructure/student error, not as "pass").
* **Cleanup:** only pytest caches. Containers and temp dirs are the platform's job (`--rm` removes the container; temp directories must be removed by the worker).
* Image: `python:3.13-alpine3.23`, `pytest~=8.4`, `pytest-subtests`, `black`; default user is root unless overridden.

### 12.2 Proven vs proposed capabilities

| Capability | Status |
|---|---|
| Official image builds and runs an Exercism Python exercise | **[PROVEN]** (spike script/output) |
| Pass and fail outcomes produce v3 `results.json`, ~0.5 s for hello-world | **[PROVEN]** |
| No network access (`--network none`) | **[PROVEN]** that it was used and the run succeeded; **not** proven that network access fails from student code |
| Read-only root filesystem works with this runner (needs writable `/tmp`, output dir) | **[UNVERIFIED]** — must be tested; cache dir is `/tmp/python_cache_dir` per `pytest.ini`, bytecode writes may fail harmlessly |
| Non-root user, dropped capabilities, `no-new-privileges`, seccomp | **[UNVERIFIED]** (listed as requirements in `FINDINGS.md` §7.3 only) |
| Memory/CPU/PID limits stop a runaway or fork bomb | **[UNVERIFIED]** |
| Wall-clock timeout and forced cleanup | **[UNVERIFIED]** (runner has none) |
| Behaviour with infinite loop, huge output, `os._exit`, syntax error, import of missing module | **[UNVERIFIED]** by the spike; the runner's own `test/example-*` fixtures cover syntax and import errors **[READ]** |
| Concurrency, throughput, cold start, image size, disk usage | **[UNVERIFIED]** — never measured |
| Other-language runners | **[UNVERIFIED]** — none in the spike |
| ARQ-driven execution, Redis queue, dedicated worker | **[PROPOSED]** |

### 12.3 Proposed execution flow (submission and execution workflow)

```mermaid
sequenceDiagram
  autonumber
  participant ST as Student (browser)
  participant API as FastAPI coding router
  participant DB as PostgreSQL (RLS)
  participant Q as Redis (queue "coding")
  participant W as coding-worker
  participant PX as Restricted container interface
  participant RC as Ephemeral runner container
  participant MW as Main ARQ worker (outbox/email)

  ST->>API: POST submit {files} + Idempotency-Key
  API->>API: authenticate, resolve tenant, authorise (assignment open, attempts left, in scope), rate limit
  API->>DB: insert submission(queued) + execution_job(queued) in one transaction
  API->>Q: enqueue run_submission(job_id) after commit
  API-->>ST: 202 {submissionId, status: queued}
  Q->>W: deliver job (at-least-once)
  W->>DB: read job (tenant id from the row), bind_tenant explicitly
  W->>DB: set job running (guard: only if queued, avoids double run)
  W->>W: build fresh temp dir: student files + trusted tests, size checks
  W->>PX: create container (image digest, no network, read-only, cap-drop ALL, user, memory, cpus, pids, tmpfs, labels)
  PX->>RC: start
  RC->>RC: run.sh slug /solution /output (pytest in-process)
  alt finished before wall-clock limit
    RC-->>W: exit code + /output/results.json + capped logs
  else timeout or OOM
    W->>PX: kill and remove container
    W->>W: mark job timeout/oom (never retried)
  end
  W->>PX: remove container, delete temp dirs
  W->>W: strictly parse results.json (size, schema, version 3), map to test cases
  W->>DB: one transaction: insert results (unique per test), update job/submission, compute score, update grade/progress, audit, outbox event
  W->>Q: ack
  MW->>DB: outbox dispatch: notify student/faculty
  ST->>API: GET submission (poll)
  API->>DB: read own submission and filtered results
  API-->>ST: status, per-test results, score
```

### 12.4 Container and host hardening [PROPOSED]

Per-run container: pinned image **digest**; `--network none`; `--read-only` with a small `tmpfs` for `/tmp` (`noexec,nosuid`) and a size-limited, separate writable output directory; `--user <non-root uid>:<gid>`; `--cap-drop ALL`; `--security-opt no-new-privileges`; default (or stricter custom) seccomp and AppArmor; `--memory` = `--memory-swap`; `--cpus`; `--pids-limit`; `ulimit` for file size and open files; input mounted **read-only**; no host paths other than the two job directories; no Docker socket; unique name and labels (`lms.job`, `lms.tenant`, `lms.started`) for the reaper; hard wall-clock timeout enforced by the worker with kill + remove, in addition to a lower in-container timeout when available.

Host / topology options (decision required, §17):

| Option | Notes |
|---|---|
| A. `coding-worker` talks to a **socket proxy** that only allows create/start/wait/logs/remove and only the allow-listed image | Simplest for dev and a single host; the proxy is the only privileged piece |
| B. **Separate runner node(s)** with their own Docker; the worker pulls jobs, no inbound path from containers | Strongest blast-radius control; more operations |
| C. Add **gVisor (`runsc`) or Kata** as the container runtime on A or B | Adds kernel-level isolation; needs compatibility testing with the runner |
| D. Rootless Docker/Podman for the runner user | Reduces host impact of an escape; check cgroup/limit support |

Hard rules: the Docker socket is never mounted in the API container or the existing main worker; student code never runs in FastAPI or in any LMS-AH service container; runner containers are never privileged.

### 12.5 Security risks and mitigations

| # | Risk | Mitigation |
|---|---|---|
| 1 | Container escape / kernel exploit | Unprivileged, dropped caps, seccomp, read-only, no host mounts; gVisor/Kata or separate runner nodes; patch cadence; no socket exposure |
| 2 | Infinite loop / CPU burn | External wall-clock timeout with kill+remove, `--cpus`, queue-level job timeout, per-student/tenant concurrency caps |
| 3 | Memory bomb / fork bomb / disk fill | `--memory`=`--memory-swap`, `--pids-limit`, `tmpfs` and output size caps, `ulimit -f`, log truncation |
| 4 | Network exfiltration / SSRF | `--network none`, no DNS, no shared networks |
| 5 | **Results forgery** — student code runs in the process that writes `results.json`; it can write or replace the file, patch pytest/reporter, or exit early | Cannot be eliminated without altering the AGPL runner. Compensating controls: hidden tests, faculty review of submissions for graded work, similarity checks, audit of anomalies (zero-duration or missing-test-name results), results must list the **expected test names**, treat missing/extra names as errors. **Accepted-risk decision for TL (§17)** |
| 6 | Student reads tests (they live beside the solution) | Visible tests are meant to be readable; for hidden tests use a separate trusted mechanism (hidden test file mounted only at grading and treated as sensitive; note forgery risk applies) |
| 7 | Huge or hostile stdout/stderr | Cap captured output, truncate per test, never render as HTML |
| 8 | Zip/path-traversal in uploaded files | Accept only text files with allow-listed names from the stub's file list; normalise paths; no archives |
| 9 | Orphaned containers/temp dirs after worker crash | Labels + reaper cron, job lease/heartbeat, startup sweep |
| 10 | Cross-tenant leakage via worker | Tenant id read from the job row and bound explicitly; containers carry no tenant data; unique temp directory per job; results written under the same bind |
| 11 | Noisy-neighbour starvation | Separate queue and worker pool, priority for graded work, per-tenant caps |
| 12 | Supply chain (runner image, base image, pip deps) | Pin by digest, scan images, rebuild on advisories, no `pip install` at runtime, keep runner unmodified |
| 13 | Sensitive data in logs | Never log submission code or results bodies; log ids, sizes, durations, error codes only |
| 14 | Double execution / duplicate results | Job state guard (`queued→running` compare-and-set), `UNIQUE(submission_id,test_name)`, idempotent result transaction |

### 12.6 Queue and Redis job management [PROPOSED]

* Separate ARQ queue (`coding`) and settings class with its own `job_timeout` (wall limit + margin) and low `max_jobs` per worker, sized to host CPU.
* Jobs carry only `job_id`; no code and no tenant id in the payload.
* Retries: infrastructure errors (container engine unavailable) retry with backoff up to a small cap; timeout/OOM/user-code failures are **final** results.
* A cron `reap_orphans` removes labelled containers older than the limit and stale temp directories; `reconcile_assignment` re-materialises students after enrolment changes.

### 12.7 Future multi-language support [PROPOSED, UNVERIFIED]

The contract is language-agnostic: `<runner image> <slug> <input_dir> <output_dir>` → `results.json` v3. Each Exercism track ships its own runner (`<lang>-test-runner`), so adding a language means: a `coding_languages` row, a pinned image, its limits, and an import mapping for that track's layout (file name conventions differ). Each new runner needs its own proof run, limits calibration (JVM/Node memory), and licence review. Start with Python only.

---

## 13. Licensing and Compliance

This section lists facts found in the repository and items for review. **It is not legal advice and reaches no legal conclusion.**

| Item | Finding | Open question |
|---|---|---|
| Exercism Python track (`src/exercism-python/LICENSE`) | MIT License, "Copyright (c) 2021 Exercism" **[READ]** | MIT requires the copyright and permission notice to be included in copies or substantial portions: ship a NOTICE with imported content and show attribution in the UI **[LEGAL REVIEW]** |
| Per-exercise authorship | Each `.meta/config.json` lists `authors`, `contributors`, `source`, `source_url` **[READ]** | Keep these in `attribution` on every version and show them on the exercise page |
| Third-party sources | `source_url` hosts across practice exercises include Wikipedia (30), GitHub (18), web.archive.org (11), Project Euler (7), WolframAlpha (5), Turing (5) **[READ]** | Whether the exercise text derived from those sources carries separate terms (for example some sources use non-MIT licences) — **[LEGAL REVIEW]**; consider excluding specific exercises |
| Canonical test data | Test files state they are generated from `exercism/problem-specifications` **[READ]**; that repository is **not** in the spike | Verify its licence and whether it needs its own notice **[LEGAL REVIEW]** |
| Test runner (`src/python-test-runner/LICENSE`) | GNU Affero General Public License v3 **[READ]** | Whether running the **unmodified** image as a separate isolated service changes obligations; AGPL §13 (network interaction) applies to modified versions; obligations if the image is **redistributed** to customers (on-prem) or modified later **[LEGAL REVIEW]** |
| Runner dependencies | `pytest`, `pytest-subtests`, `black`, `tomli`; base `python:3.13-alpine` | Collect licences for the image's SBOM for the notice file |
| Process boundary | Design keeps the runner as a separate container exchanging files only; no LMS-AH code imports runner code **[PROPOSED]** | Whether that separation is sufficient is for counsel |
| Trademarks | "Exercism" name and logos | Whether LMS-AH may show "Exercism" in the UI or marketing; avoid implying endorsement **[LEGAL REVIEW]** |
| Edits to exercises | Faculty may edit instructions/tests as new versions | Modification notices; keep upstream path and commit in `attribution` |
| Reference solutions | Present in repo under MIT | Business decision to keep them out of student reach (not a licence matter) |

Compliance actions in the plan: record snapshot commit per import, store attribution and licence text per version, include a `NOTICE`/third-party-licences page in the product, keep the runner unmodified and pinned, and obtain legal sign-off before production use.

---

## 14. LMS-AH Integration Dependencies

| Integration | How the coding module connects |
|---|---|
| Authentication | Existing JWT/session, portal separation (`X-Portal`), `must_change_password` gate; no new auth |
| RBAC | New `coding.*` keys in the catalogue; system-role mapping; custom roles can include them (escalation rules already enforced) |
| RLS | Tenant tables per §8; worker binds tenant explicitly; golden isolation suite extended |
| Academic structure | Targets reference `programs`, `batches`, `sections`, optional `semesters`/`academic_years`; students resolved via `student_enrollments` (active) |
| Faculty/trainer scope | Faculty may target and review only within `faculty_assignments`/`trainer_assignments` scopes through `scope_clause` |
| Student profile | `student_profiles.id` is the student key (as in enrolments) |
| ARQ / Redis | New queue and worker service; existing worker untouched |
| Audit | `toolkit.audit` for track/assignment/grade/extension actions with before/after state; submissions are data, not audit events |
| Idempotency | `begin`/`Guard` on imports, submissions, runs |
| Notifications | Outbox events → existing email templates (new templates for "assignment published", "grade published") |

### 14.1 Dependency on missing modules

| Missing module | Effect on coding module | Recommended handling |
|---|---|---|
| Courses | No `course_id` to attach assignments | Not required for MVP: assignments target program/batch/section/semester. Add nullable `course_id` later |
| Assignments | No shared assignment entity | **Coding owns `coding_assignments`** with a stable "gradable item" shape (item type, id, max points, score, published, due) |
| Assessments / Gradebook | No place to aggregate grades | `coding_grades` is self-contained; a later Gradebook reads the gradable-item view; CSV export covers interim needs |
| Attendance / timetable | None | Not needed |
| Notifications inbox | Email only | Use email now; in-app inbox later |
| Object storage adapter | Local disk only | Keep files in DB for MVP (small), move to storage when the S3 adapter exists |

**Recommendation:** operate **independently, behind a minimal coding-owned assignment abstraction**. Do not wait for Courses/Assignments; design so those modules can adopt or replace `coding_assignments` later without data migration of submissions.

---

## 15. Implementation Phases

Complexity is relative (S < M < L < XL). No dates are given because there is no measured baseline.

### P0 – Decisions, spike hardening and legal review (S)
* **Objective:** close the **[UNVERIFIED]** items before building.
* **Backend/Frontend:** none.
* **Database:** none.
* **Infra:** extended spike script (new, separate from existing files) proving: read-only root + tmpfs works, non-root, caps dropped, memory/CPU/pids limits, wall-clock kill, infinite loop, huge output, fork bomb, `os._exit`, forged `results.json`, missing `results.json`, syntax/import errors, network attempt, cleanup; measure cold start, memory, parallel runs on the target host.
* **Dependencies:** TL decisions §17; legal review started.
* **Deliverables:** written results, chosen runner topology, accepted-risk decision.
* **Risks:** runner incompatible with read-only/non-root; findings may change topology. **Complexity: S.**

### P1 – Content import and catalogue (M)
* **Objective:** faculty can import and browse Exercism Python exercises.
* **Backend:** `coding_*` catalogue services, importer with validation gate, snapshot bundle + manifest, permissions.
* **Frontend:** faculty tracks/exercises pages, import dialog, exercise detail with attribution.
* **Database:** migration for languages, tracks, concepts, exercises, versions, test cases, import jobs (+ RLS, grants, immutability trigger); golden test additions.
* **Infra:** snapshot added to image/volume; runner image available to the import worker.
* **Dependencies:** P0 (runner for validation); `core/storage` optional.
* **Deliverables:** import of the 163 exercises' eligible subset with validation report.
* **Risks:** link/markdown rewriting, test-name extraction. **Complexity: M.**

### P2 – Secure execution engine (L)
* **Objective:** run a submission safely and store results, API-driven only.
* **Backend:** `coding` queue/worker, `runner_client`, state machine, strict results parser, reaper, quotas, metrics.
* **Frontend:** none (internal test page optional).
* **Database:** submissions, execution jobs, test results.
* **Infra:** `coding-worker` service, socket proxy or runner node, runner image pinned, resource limits.
* **Dependencies:** P0 outcomes; P1 versions to run.
* **Deliverables:** reliable run of pass/fail/timeout/OOM/error cases with cleanup verified; escape/abuse test suite.
* **Risks:** isolation gaps, performance, host operations. **Complexity: L.**

### P3 – Student coding experience (M)
* **Objective:** students solve exercises in the browser.
* **Backend:** student router: exercise view, runs, submit, history, drafts, rate limits, idempotency.
* **Frontend:** student portal Coding area: exercise page, CodeMirror editor, results panel, history.
* **Database:** drafts (small table or JSON on progress), progress table.
* **Infra:** CSP check for editor; new npm dependency (approval).
* **Dependencies:** P2.
* **Deliverables:** self-practice flow end to end (if self-practice is enabled).
* **Risks:** polling load, editor accessibility. **Complexity: M.**

### P4 – Assignments, targets, deadlines, attempts (M)
* **Objective:** faculty control who gets what and when.
* **Backend:** assignments, targets, materialisation/reconcile worker, attempt and late rules, extensions, permissions, audit.
* **Frontend:** assignment builder, assignment detail, student "my assignments".
* **Database:** assignments, targets, assignment_students.
* **Infra:** reconcile cron.
* **Dependencies:** P3; existing scope engine.
* **Deliverables:** published assignments reach exactly the right students; attempts enforced.
* **Risks:** enrolment changes mid-assignment, scope checks. **Complexity: M.**

### P5 – Grading, review and feedback (M)
* **Objective:** scores, manual review, publishing, export.
* **Backend:** grading service, overrides with reason, feedback, publish, CSV export, outbox events.
* **Frontend:** submission review page, grading table, publish actions, student feedback view.
* **Database:** feedback, grades.
* **Infra:** email templates.
* **Dependencies:** P4.
* **Deliverables:** complete assignment → grade → publish loop.
* **Risks:** grading policy disputes, results-forgery review process. **Complexity: M.**

### P6 – Analytics, notifications, similarity, quotas (M)
* **Objective:** monitoring and enterprise features.
* **Backend:** analytics queries (scoped), similarity service, per-tenant quota settings (registered in institution settings), notification templates.
* **Frontend:** analytics dashboards, similarity flags, quota/settings page.
* **Database:** possible materialised summaries, similarity table.
* **Infra:** metrics/alerts for queue depth and failures.
* **Dependencies:** P5. **Risks:** query cost at scale; privacy of similarity data. **Complexity: M.**

### P7 – Hardening and release (M)
* **Objective:** production readiness.
* **Work:** load and soak tests, escape-attempt regression suite, golden Tenant A/B coding data in isolation suite, backup/restore and retention policy, observability, runbooks, legal sign-off, accessibility audit.
* **Dependencies:** all above. **Risks:** capacity planning. **Complexity: M.**

### P8 – Additional languages and custom exercises (L)
* **Objective:** JavaScript (and others) and faculty-authored exercises.
* **Work:** per-language runner proof, image pinning, import mapping, limits, licence review; authoring UI for custom tests.
* **Dependencies:** P7. **Risks:** each runner's behaviour differs; new licences. **Complexity: L per language.**

Priority order: P0 → P1 → P2 → P3 → P4 → P5 gives a working Python module; P6–P8 expand it.

---

## 16. Risks and Mitigation

| # | Risk | Likelihood / impact | Mitigation |
|---|---|---|---|
| R1 | Sandbox escape or abuse | Low–Med / Critical | §12.4–12.5; separate runner nodes or gVisor; P0 abuse tests; escape regression suite |
| R2 | Results forgery by student code | High / Med (grading integrity) | Hidden tests, review, similarity checks, expected-test-name validation; TL accepted-risk decision; not claimed as solved |
| R3 | Spike overstated (`FINDINGS.md`) | Realised / Med | P0 re-proves hardening; correct the document |
| R4 | AGPL / content licence misunderstanding | Med / High | Legal review before production; keep runner unmodified; attribution/NOTICE |
| R5 | Runner unsuited to read-only/non-root | Med / Med | Test in P0; fall back to a writable tmpfs layout or custom (unmodified-source) wrapper image reviewed by legal |
| R6 | Capacity: bursts at deadlines | High / Med | Dedicated queue, per-tenant caps, autoscaled runner nodes, priority for graded runs |
| R7 | Tenant leakage via worker or logs | Low / Critical | Explicit `bind_tenant`, no tenant data in containers, golden tests, no code in logs |
| R8 | Scope creep into Courses/Assessments | Med / Med | Minimal assignment abstraction; explicit non-goals |
| R9 | Content drift between snapshot and upstream | Med / Low | Pinned commit, versioned imports, manual refresh |
| R10 | Editor CSP/accessibility problems | Low / Med | CodeMirror, early CSP test, accessibility audit |
| R11 | Student privacy / retention | Med / Med | Retention policy, access scoping, erasure support, no telemetry beyond need |
| R12 | New dependency approvals delay work | Med / Low | Raise early (§17) |

---

## 17. Open Technical Decisions (Require TL Approval)

1. **Content ownership:** tenant-owned copies imported by faculty (recommended) vs a shared platform catalogue.
2. **Execution topology:** socket proxy on one host vs separate runner nodes; whether to adopt gVisor/Kata/rootless as a requirement.
3. **Results-forgery risk:** accept with compensating controls (recommended for formative work), or require a different grading mechanism for summative work.
4. **Hidden tests policy:** which assignments use them; who can see them.
5. **New dependencies:** CodeMirror 6 packages; any container-engine client library for the worker; socket-proxy image.
6. **Legal review scope and timing** (§13) and whether to ship the runner image to on-prem customers.
7. **Self-practice vs assigned-only** for students; per-institution setting?
8. **Plagiarism/similarity:** include in MVP or P6; privacy stance.
9. **Retention and quotas:** how long to keep submission code/logs; per-tenant concurrency and daily run caps.
10. **Branding:** show "Exercism" in the UI or present neutrally with attribution page.
11. **Storage:** keep files in PostgreSQL for MVP or wait for an S3 adapter.
12. **Languages after Python** and order.
13. **Assignment abstraction:** confirm coding-owned model now, adopt/replace when Courses/Assignments arrive.
14. **Snapshot governance:** who updates the pinned Exercism snapshot and how often.

---

## 18. Final Recommendation

**Proceed to P0.** The curriculum is a strong, reusable, permissively licensed content source, and the runner already produces a useful structured result. But the runner is only a test harness: safety, quotas, timeouts, isolation, queueing, cleanup, grading integrity and licence compliance are LMS-AH's responsibility, and the spike proved only the happy path with `--network none`.

Recommended path:

1. **Approve P0** (extend the spike to prove or disprove each unverified safeguard, measure capacity, start legal review).
2. **Build Python-only first**: catalogue/import → execution engine → student experience → assignments → grading, using a coding-owned assignment abstraction and a dedicated worker with no Docker socket in the API or existing worker.
3. **Choose CodeMirror 6** for the editor (subject to approval).
4. **Do not expand to other languages** until Python is hardened and the licence review is complete.
5. **Correct `FINDINGS.md`** where it states hardening was proven.

No implementation should begin without separate approval.
