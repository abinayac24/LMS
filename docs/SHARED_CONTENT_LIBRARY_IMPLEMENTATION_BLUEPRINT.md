# LMS-AH — Shared Content Library: Implementation Blueprint

Companion to [SHARED_CONTENT_LIBRARY_ARCHITECTURE.md](SHARED_CONTENT_LIBRARY_ARCHITECTURE.md) and [DATASET_IMPORT_ASSESSMENT.md](DATASET_IMPORT_ASSESSMENT.md).

How this was produced: read-only review of the source and Alembic history. Nothing was changed, started, migrated or tested. Every finding is tagged:

- **[VERIFIED]** read in the current code or migrations (file path given).
- **[PROPOSED]** new design, does not exist yet.
- **[ASSUMPTION]** believed true, not confirmed against running behaviour.
- **[OWNER]** needs a project-owner decision.

Verified means "read in source", not "executed". No test was run, so behaviour claims are code-reading claims.

---

## 1. Executive summary

The dual-content model (AgnoHire-managed library plus institution-owned content, one import engine, independent editable copies) fits the codebase. Most of what it needs already exists: platform identity and RLS gate, course/lesson revision model, file pipeline, audit/outbox, ARQ per-tenant workers, notifications.

The review found that the architecture document is **mostly right but wrong or incomplete in nine places** that would have caused rework (section 2). The most important:

1. **`content_files` cannot hold an import package.** `content_files.course_id` is `NOT NULL` with a composite FK to `courses` (`0012_lms_files.py`). The architecture's `content_imports.source_file_id → content_files` is invalid, because a package exists before any course does.
2. **The worker container has no file volume.** Neither `docker-compose.yml` nor `docker-compose.prod.yml` mounts `lms_files` into the `worker` service (only `backend`). Installs and imports run in the worker, so they could not read or write files today.
3. **`import_external_keys`, `dataset_installations`, `content_imports` and migration `0018` do not exist.** They appear only in the two design documents. The migration head is `0017`.
4. **The LMS "services" are request handlers**, but the extraction is smaller than feared: every helper already takes an `AuthContext` dataclass with no FastAPI dependency. A worker can build one for the importing user, so the business logic can move almost unchanged. The real changes are removing `commit()` calls, idempotency and `Request`-bound storage access from the shared path.
5. **`audit()` also writes an outbox row**, so a 500-lesson import would create thousands of events unless the engine batches audit.
6. **Platform admins have no roles, and the platform token lasts 30 minutes with no refresh**, which affects both the author/reviewer/publisher workflow and large library uploads.

None of the seven owner decisions blocks Phase 1 (service extraction). Phases 3 and 7 are blocked by decisions 1, 2, 3 and 6. Recommended first task: **Phase 1, extracting the course create and lesson draft/publish operations into services with the existing integration tests as the safety net** (section 11).

---

## 2. Architecture review findings

### 2.1 Confirmed as correct
| Claim | Evidence |
|---|---|
| Platform tables are gated by `app_is_platform()` with forced RLS; tenant sessions cannot read them | `0005_platform_admin.py`, `0006_platform_settings.py` (`platform_only` policy, `REVOKE ALL` then `GRANT SELECT, INSERT, UPDATE` to `lms_app`) [VERIFIED] |
| Platform code names a tenant explicitly (`switch_tenant`, `clear_tenant`); no implicit tenant | `db/tenant_context.py` [VERIFIED] |
| Workers bind each tenant explicitly in a new session | `workers/invitations.py::deliver_tenant` → `bind_tenant` [VERIFIED] |
| Published lesson revisions are immutable (triggers), so an update can only ever create drafts | `0011_lms_structure.py` (`lms_revision_guard()` trigger function) [VERIFIED] |
| `import_jobs` is restricted to students and faculty | `0002_institution_people.py`: `CHECK (import_type IN ('students','faculty'))`, status `('validated','committed','rejected')` [VERIFIED] |
| Storage is the `ObjectStorage` protocol with `LocalDiskStorage` only; no server-side copy | `core/storage.py` (put, delete, exists, put_stream, compose, iter_range, size) [VERIFIED] |
| `duplicate_course` copies metadata only | `lms/courses.py::duplicate_course` [VERIFIED] |
| Course caps 200 modules / 100 sections / 500 lessons | `lms/content_rules.py` (`MAX_MODULES_PER_COURSE = 200`, `MAX_SECTIONS_PER_MODULE = 100`, `MAX_LESSONS_PER_COURSE = 500`) [VERIFIED] |

### 2.2 Contradictions and gaps (the architecture document must be amended)
| # | Finding | Evidence | Required correction |
|---|---|---|---|
| F1 | `content_imports.source_file_id → content_files` is impossible. `content_files.course_id` is `NOT NULL` + composite FK to `courses`; the upload pipeline (`declare_file`) starts with `course_for(...)` | `models.py::ContentFile`, `0012` line ~68/99, `files.py::declare_file` [VERIFIED] | Stage the package with its own record: `content_imports.package_storage_key / size / sha256`, key `tenants/<t>/lms/imports/<job>/package`. Resource files become `content_files` only **after** the target course exists. |
| F2 | The upload endpoints are course-bound and request-bound (`storage_for(request)`, `request.app.state.settings`), so neither platform library upload nor tenant package upload can reuse them as they are | `files.py` [VERIFIED] | New generic chunk-upload service (not course-bound) used by import packages and library packages; `files.py` keeps course resources and shares only the low-level part/compose/hash helpers. |
| F3 | `import_external_keys`, `dataset_installations`, `content_imports`, `content_provenance` do not exist; migration `0018` does not exist | grep over `alembic/versions` and `app` found none; head is `0017` [VERIFIED] | The earlier documents say "proposed"; treat them only as designs. |
| F4 | `import_jobs` cannot be reused or widened: besides the type CHECK it is the target of a composite FK from `credential_deliveries (tenant_id, import_job_id)` | `0007_credential_deliveries.py` line 47 [VERIFIED] | Keep decision: new tables, never touch `import_jobs`. |
| F5 | Idempotency in this codebase is **HTTP-bound** (`idem.begin(ctx, request, response, body)`, advisory lock per key, response replay) | `crud/idempotency.py` [VERIFIED] | Import engine idempotency is item-level (`(tenant, kind, external_id)` plus manifest hash); `Idempotency-Key` stays on the HTTP "start/confirm import" calls only. |
| F6 | Every create handler calls `ctx.db.commit()` itself | `courses.py::create_course`, `structure.py::create_module`, `lessons.py::create_lesson`, `revisions.py::save_draft` [VERIFIED] | Services flush only; the API handler or import job owns the commit (section 4). |
| F7 | Platform identity has no roles and `PlatformContext` carries no permission object; platform token TTL is `platform_access_ttl_min` (default 30, `core/config.py`), no refresh endpoint found in `platform/` [VERIFIED for the TTL; absence of refresh is an [ASSUMPTION] from CLAUDE.md and the module layout] | `platform/models.py`, `platform/deps.py`, `platform/security.py` [VERIFIED] | Roles needed before the review workflow; large library uploads must finish inside the token life or the platform needs a refresh/longer TTL decision. |
| F8 | `audit()` writes the audit row **and** an outbox event per call | `crud/toolkit.py::audit` [VERIFIED] | Import commit must not call per-entity `audit()` for thousands of rows; use one summary audit per job plus optional per-course audit (service parameter). |
| F9 | Customisation hash cannot use database ids: resources point at tenant-specific `content_files.id` | `course_lesson_resources` [VERIFIED] | Hash over normalised content: title, type, body, duration, resource kind/url/primary/downloadable, and file **sha256** (not id), plus structure position. |

### 2.3 Additional gaps to fold into the design
- **Install order**: course must exist before its files (F1), so install = create course → modules/sections/lessons → files → draft resource links.
- **Code collisions**: `uq_courses_tenant_code` exists (`create_course` maps the violation to a conflict). Install needs a user-chosen or generated unique code, as `duplicate_course` does.
- **Archived courses refuse writes** (`course_for(write=True)` raises `COURSE_ARCHIVED`): an update to an archived install must fail with a clear status, not partly apply.
- **Existing tenant draft**: `save_draft` requires a matching `version` token when a draft already exists. An update targeting a lesson that has an unpublished tenant draft is a conflict by definition.
- **Course metadata has no revision history** (title, description, objectives are plain columns with `version`). Updates to metadata must be hash-compared and offered, never silently applied.
- **Categories**: `course_categories` is tenant-owned; creating one needs `course.category.manage`. The importer must map by slug/name to an existing category; creating categories during install is an [ASSUMPTION] needing a rule.
- **Assignments and rubrics** (`assignments`, `assignment_rubric_criteria`, `0015`/`0016`) are bound to a course audience and dates. Recommended: **exclude assignments from package v1** [OWNER to confirm]; they can be added as draft-without-dates later.
- **Notification on completion**: in-app notifications are outbox-driven (`workers/inapp_notifications.py::notify_inapp`). A new action such as `import.completed` needs a mapping there. [PROPOSED]
- **Library usage reporting** (which institution installed what) can only be read by looping tenants one at a time (platform pattern) because platform sessions see no tenant data otherwise. [VERIFIED pattern: `platform` dashboard]
- **Library RLS**: the runtime role `lms_app` is the same for tenant and platform requests, so write protection on library tables rests entirely on `WITH CHECK (app_is_platform())`, exactly as `platform_settings` does. SQL-level tests (as `lms_app` without the flag) must prove it. [VERIFIED pattern, PROPOSED tables]
- **Route-marker test**: every `/api/v1` route needs exactly one marker (`public_endpoint`, `require_authenticated`, `require_permission`, `require_platform_admin`). New routes must satisfy it, and platform role checks must be a second in-handler check, like `require_publish`. [VERIFIED: CLAUDE.md, `tests/test_security_units.py`]
- **Retention**: `lms_app` has no DELETE on most tables. Import staging purge needs either a narrow DELETE grant on the staging tables only or status-based archival.

---

## 3. Existing implementation reuse map

Legend: **Reuse** as is; **Adapt** small change; **Extract** move logic to a service; **Untouched** must not change.

### 3.1 Migrations and database
| Item | File | Responsibility | Reuse? | Change | Keep untouched |
|---|---|---|---|---|---|
| Revision chain | `alembic/versions/` | Linear chain `0001→0002→0003→0004a→0004b→0004c→0004d→0005→0006→0007→0008→0009→0010→0011→0011a→0011b→0012→0013→0014→0015→0016→0017`; head `0017`; no branch; `alembic/proposed/` holds only the approved-and-moved `0011b` notes | Yes | Add `0018`+ revising `0017` | All existing revisions |
| `import_jobs` | `0002_institution_people.py`, `people/models.py::ImportJob`, `people/imports.py` | Student/faculty CSV job record, referenced by `credential_deliveries` | **No** | none | Whole table, its CHECKs, FK from `0007` |
| `credential_deliveries` | `0007_credential_deliveries.py` | Encrypted password hand-off | n/a | none | Untouched |
| Courses, structure, revisions, resources | `0010`, `0011` | Course → Module → Section → Lesson; draft/published/superseded revisions; immutability triggers | **Yes** (import writes through them) | none | All triggers, composite FKs, caps |
| `content_files`, `content_file_parts` | `0012` | Course-bound file metadata, upload parts | Yes for **resource files**; **no** for packages (F1) | none | Table definition |
| `course_assignments`, learning tables | `0013`, `0014` | Audience and learner progress | No (out of scope) | none | Untouched |
| Coursework tables | `0015`, `0016` | Assignments, rubrics, submissions | Not in v1 packages | none | Untouched |
| `notifications` | `0017` | In-app inbox | Yes (completion notices) | extra event mapping in worker code | Table untouched |
| Platform tables and gate | `0005`, `0006` | `platform_admins`, audit, `app_is_platform()`, `platform_settings` | Yes (pattern and audit) | add role storage | Existing policies/functions |

### 3.2 Backend code
| Module | Responsibility today | Reuse | What changes | What stays |
|---|---|---|---|---|
| `lms/courses.py` | Course CRUD handlers, scope checks, duplicate, publish | **Extract** `create_course`, metadata update | Move body into services | Route decorators, `idem`, response shaping |
| `lms/structure.py` | Module/section CRUD, outline, reorder, caps | **Extract** `create_module`, `create_section` | Same | `reorder_outline`, dependents/impact, deletes untouched |
| `lms/lessons.py` | Lesson create (with empty first draft) | **Extract** `create_lesson` | Same | PATCH/delete handlers |
| `lms/revisions.py` | `save_draft`, `publish_draft`, restore, preview | **Extract** `save_draft`, `publish_draft` | Same | History, preview, restore |
| `lms/files.py` | Declare, part PUT, complete, delete, preview, access | **Extract** a "store a stream as a course file" service | New service shares magic-byte/sha/size logic | Chunked HTTP endpoints, access/preview |
| `lms/filetypes.py`, `resource_rules.py`, `content_rules.py` | Allow-list, resource and publish validation | **Reuse** unchanged | none | All rules |
| `lms/common.py` | `course_for`, `load_*`, `next_position`, `require_publish` | **Reuse** (already `AuthContext`-based) | none | All locking semantics |
| `lms/assignments.py` | Course audience | No | none | Untouched |
| `lms/coursework.py` | Assignments/rubrics | Later | none | Untouched |
| `authz/context.py::AuthContext` | Dataclass: tenant, user, membership, session, db, authz, meta | **Reuse as the service context** | Add a job-context builder (section 4.3) | Dataclass shape |
| `authz/engine.py::build_authorizer` | Authorizer for (session, redis, ttl, tenant, user) | Reuse in worker | none | Engine |
| `api/deps.py::build_auth_context` | Request validation of membership/session | Reference only | New sibling builds a job context | Request path untouched |
| `crud/toolkit.py::audit` | Audit row + outbox event | Reuse | Add summary-audit use, optional suppression flag at service level | Default behaviour |
| `crud/idempotency.py` | HTTP idempotency | Handlers only | none | Untouched |
| `crud/ratelimit.py` | Write limit | HTTP only | Import start/confirm routes use it | Untouched |
| `core/storage.py` | `ObjectStorage`, `LocalDiskStorage`, `tenant_key` | Reuse | Add `platform_key()` | Existing functions, no S3 |
| `people/imports.py` | Student/faculty CSV flow | **Pattern only** (template, aliases, chunk commits, per-row results) | none | Whole module |
| `workers/settings.py`, `invitations.py`, `outbox.py` | ARQ cron jobs, per-tenant binding | Reuse pattern | New jobs registered | Existing jobs |
| `workers/inapp_notifications.py` | Outbox-driven in-app notices | Adapt | Map `import.*` actions | Existing mappings |
| `modules/platform/{deps,router,service,audit,models}.py` | Platform auth, routes, audit | Reuse | Add roles; library routes | Provisioning flow |
| `authz/permissions.py`, `system_roles.py` | Permission catalogue, role templates, `CORE_ROLE_KEYS` | Adapt | Add `library.browse`, `library.install`, `data.import` | Existing keys |

### 3.3 Frontend
`layouts/PlatformLayout.tsx`, `features/platform/*`, `lib/platformApi.ts`, `stores/platformStore.ts` (platform UI), `features/lms/builder/*` (provenance badge), `components/app/FormDialog.tsx`, `features/resource/ResourcePage.tsx` (list screens), `FileUploader` (chunked upload UI, reusable for packages), `navigation/nav.ts`, `lib/permissions.ts`, `router.tsx`. All reuse; additions only.

### 3.4 Infrastructure
- `docker-compose.yml` and `docker-compose.prod.yml`: `backend` mounts `lms_files:/srv/var/storage`; **`worker` does not** [VERIFIED]. [ASSUMPTION: the existing `cleanup_orphan_uploads` worker job (`workers/coursework_notifications.py`) therefore cannot see local-disk files in either environment; confirm before relying on it.] This is the single required infra change: mount the same volume in `worker` (dev and prod). Not S3.

---

## 4. Reusable-service extraction plan

No code is extracted now. This is the plan for Phase 1.

### 4.1 Target shape
```
API handler (stays in router modules)          Service (new, request-agnostic)
─────────────────────────────────────          ───────────────────────────────────────
route decorator, Depends(require_permission)   def/async function(ctx: AuthContext, ...)
write_rate_limit dependency                    loads + authorises with course_for / ctx.authz
Request/Response, Idempotency-Key guard        enforces caps, parent checks, scope checks
validate body → pass plain arguments           writes rows, flush() only, never commit()
shape the Envelope / ok(...) response          calls audit(ctx, ...) in the same transaction
guard.save(...) and ctx.db.commit()            returns model/dataclass, not an HTTP payload
```
New location: `backend/app/modules/lms/service/` (one module per area) or `*_service.py` beside each router. Handlers become thin; behaviour must stay byte-for-byte.

### 4.2 Per-operation plan
| Operation (handler) | Handler responsibility today | Move to service | Stays in handler | Notes |
|---|---|---|---|---|
| Create course (`courses.py::create_course`) | Idempotency guard, ABAC placement (`_check_placement_scope`), FK existence checks for category/department/campus, build `Course`, flush with `IntegrityError`→code conflict, audit `lms.course.created`, build `CourseOut`, `guard.save`, commit | Scope check, FK checks, insert, conflict mapping, audit | `idem.begin/save`, `CourseOut`/envelope, commit | Service takes a plain `CourseData`. Importer passes a unique code. |
| Update course metadata (`update_course`) | Version check, placement-change permission, audit | All except envelope/commit | HTTP shaping | Needed for Phase 5 metadata updates (hash-gated). |
| Create module (`structure.py::create_module`) | Guard, `course_for(lock=True)`, cap 200, `next_position`, insert, audit | Lock, cap, position, insert, audit | Guard/commit/envelope | Lock order stays course → module. |
| Create section (`create_section`) | Same with module parent check, cap 100 | Same | Same | |
| Create lesson (`lessons.py::create_lesson`) | Guard, lock, parent module/section check, cap 500, position, insert lesson **and its empty first draft revision**, set `draft_revision_id`, audit | All of it | Guard/commit/envelope | Importer follows with `save_draft`. |
| Save draft (`revisions.py::save_draft`) | `course_for(lock="share")`, `load_lesson(lock=True)`, `check_file_resources`, version-token handling, replace resources, audit | All of it | `DraftIn` binding, envelope, commit | Existing-draft and `version` rules are part of the service contract; import update treats a stale draft as conflict. |
| Publish draft (`publish_draft`) | `require_publish`, `publish_problems`, supersede → publish → swap pointers (flush between steps), audit | All of it | Envelope/commit | Importer **never calls it** in v1 (drafts only); kept extractable for completeness. |
| Store a course file (`files.py` declare/part/complete) | Three handlers: declare (limits, type, `_purge_stale`), parts (idempotent, sha), complete (assemble via `storage.compose`, magic-byte check, sha, status, audit) | New `store_course_file(ctx, storage, course_id, filename, chunks)` using `put_stream`, same type/size/magic checks, writes `content_files` row `ready` | The three HTTP endpoints | Needs `Settings` and `ObjectStorage` passed in, not `Request`. |
| Course audience / publish (`assignments.py`, `courses.py::publish_course`) | Audience and publication | **Not extracted**; import never publishes | Untouched | |
| Assignment create / rubric (`coursework.py`) | Coursework authoring | **Not extracted in this plan** | Untouched | Out of package v1 scope. |

### 4.3 Passing tenant context and authorisation safely
- **Keep `AuthContext` as the service context.** [VERIFIED] The lms helpers use only `ctx.db`, `ctx.tenant_id`, `ctx.user_id`, `ctx.authz` and `ctx.meta` (audit); `ctx.session_id` is used once, in `files.py:547` (signed-URL token binding), which the import path does not call.
- **Add a job-context builder** (new, beside `api/deps.py`): `build_job_context(session, tenant, user_id, meta, redis, settings)`. It (1) uses a worker session already bound with `bind_tenant`; (2) re-validates that the user's membership and account are **active at execution time** (a variant of `load_active_member` that does not require a login session); (3) builds the `Authorizer` with `build_authorizer(...)`; (4) fills `AuthContext` with the job id as the synthetic `session_id`.
- Consequences: permission and scope checks (`course_for`, `check_placement_scope`, scoped `batch.view`) run **as the importing user** inside the worker, so a campus-scoped admin cannot import outside their scope, and a user suspended mid-import stops the job. No service takes a tenant id from a payload.
- The job stores `created_by`; the tenant comes from the worker's explicit per-tenant loop.

### 4.4 Transactions, audit and idempotency
- **Transactions**: services `flush()` and never `commit()`. API handlers keep `ctx.db.commit()` exactly where it is today. The import job commits **per item or per course** (small transactions), so a failure leaves earlier items intact and the job resumable. Locks (`course_for(lock=True)`) are released at each commit, consistent with today.
- **Audit**: services keep calling `audit(ctx, ...)` so API behaviour is unchanged. The import engine passes a service-level flag (or a context field) to suppress per-entity events and writes **one** `import.course.committed` event with counts per course and one per job. This avoids thousands of audit/outbox rows (F8). Refusals keep their existing audit behaviour.
- **Idempotency**: stays HTTP-only in handlers (`idem.begin`/`guard.save`). The engine's idempotency is the `(tenant, kind, external_id)` key table, the manifest hash on confirm, and per-item status in `content_import_items`.
- **Regression net**: the existing integration suite (`tests/integration/test_lms_courses.py`, `test_lms_structure.py`, `test_lms_revisions.py`, `test_lms_files.py`, `test_lms_stabilization.py`, `test_lms_learning.py`, `test_tenant_isolation_golden.py`) must pass unchanged after Phase 1. They need the `lms_test` database and Redis db 15 (CLAUDE.md). They were not run here.

### 4.5 Extraction rules
1. One operation per commit; no behaviour change; no signature change on public routes or response bodies.
2. Move code verbatim first, tidy later.
3. Services do not import FastAPI `Request`, `Response` or `Depends`.
4. Services receive `Settings`/`ObjectStorage` as arguments.
5. Route handlers keep the `require_permission` marker and rate-limit dependency (the route-marker test depends on them).

---

## 5. Recommendations for the seven open decisions

| # | Decision | Recommended option | Reason | Security / operational impact | Blocks Phase 1? | Owner approval? |
|---|---|---|---|---|---|---|
| 1 | Platform roles (author, reviewer, publisher) | Add a `platform_admin_roles (admin_id, role)` table (many roles per admin) with `library_author`, `library_reviewer`, `library_publisher`; backfill every existing admin with all three so nothing changes today. Rules: a version's reviewer ≠ its author; its publisher ≠ its author. Enforce in handlers beside `require_platform_admin`, which stays the single route marker. | A table scales to more roles without altering `platform_admins`; backfill avoids lock-out. | New platform migration; role check must be server-side and audited in `platform_audit_events`. | **No** (needed for Phase 3) | **Yes** |
| 2 | Licence policy and commercial redistribution | Start with an allow-list: CC0, CC-BY-4.0, and AgnoHire-owned or commissioned content with a recorded written grant. Exclude NC and ND. Treat SA, GPL-family and "all rights reserved without grant" as **not publishable** until legal review decides. Publishing is blocked without licence, attribution and source URL. | The platform is a multi-tenant commercial service; NC/ND clearly conflict, SA needs a legal reading of derivative copies. This is a product/legal decision, not an engineering one. | Wrong licence = redistribution liability; snapshot at install protects tenant records. | **No** (needed for Phase 3 publish and Phase 7) | **Yes, plus legal review** |
| 3 | Default visibility of newly submitted datasets | Submitted/in-review/draft are **always platform-only**. On publish, default visibility = `selected` (entitled institutions), widened to `all` by an explicit platform action. | Allows pilot institutions first and per-tenant licensed (commissioned) content; costs one small entitlement table. | Fewer accidental exposures; entitlement rows are tenant-readable only for the tenant's own id. | **No** (needed for Phase 3) | **Yes** |
| 4 | Customised-item conflict handling | Never overwrite. Untouched copies: offer update as a **new draft revision** after explicit confirm. Customised copies: default "keep mine"; alternative "add upstream as a separate new draft lesson"; no automatic merge in v1. Course metadata and structure follow the same hash rule. | Matches the immutable-revision model and protects institution edits. | Prevents silent loss of institution content; keeps update safe by construction. | **No** (needed for Phase 5) | Yes (policy), low risk |
| 5 | Migration order and dependencies | `0018` tenant import tracking (no library FKs), `0019` platform library + roles + entitlements, `0020` installations + real FKs from tenant tables to library tables. One linear chain, each revising the previous (`0017 → 0018 → 0019 → 0020`). | Phase 2 can ship without any library table; FKs added only when both sides exist; avoids a branch. | Each migration is hand-written SQL with RLS, composite FKs, grants. Rehearse on a restored copy as `0011b` was. | **No** (needed before Phase 2 starts) | Informational (technical), confirm numbering |
| 6 | Production storage for platform library files | Before any real library content: mount a persistent volume (same `lms_files` family, platform prefix) into `backend` **and `worker`**, back it up with the database, and document it in `GO_LIVE.md`. Keep S3 as a later, separately approved project. | Local disk is the only adapter; the worker lacks the mount today (finding F2/3.4). | Data loss risk without backup; worker without mount cannot install. | **No** (needed from Phase 2 for the worker mount; production before Phase 7) | **Yes** (infrastructure/cost) |
| 7 | Institutions contributing content back | **No** for v1. Revisit as a separate, explicit design (copy-out with platform review, never automatic). | Contribution crosses the tenant boundary and licence ownership; nothing in the current schema supports it. | Prevents accidental cross-tenant exposure and unlicensed content. | **No** | **Yes** (confirm out of scope) |

None of these has been decided; they are recommendations for the project owner.

---

## 6. Migration dependency analysis

### 6.1 Verified lineage
`0001 → 0002 → 0003 → 0004a → 0004b → 0004c → 0004d → 0005 → 0006 → 0007 → 0008 → 0009 → 0010 → 0011 → 0011a → 0011b → 0012 → 0013 → 0014 → 0015 → 0016 → 0017` (read from each file's `revision` / `down_revision`). Linear, single head `0017`. [VERIFIED]
- Revision ids are strings and file prefixes match; `0011a`/`0011b` are real revisions, so `0018` must use `down_revision = "0017"`.
- **`0018` is not present**; no `import_external_keys`, `content_imports`, `content_import_items`, `content_provenance`, `dataset_installations` or `library_*` object exists anywhere in `alembic/versions` or `app`. [VERIFIED]
- `alembic/proposed/` is a review area only (backend start-up and tests run `versions/`); a migration enters `versions/` only after review.

### 6.2 Proposed sequence [PROPOSED]
| Revision | Contents | Depends on | Notes |
|---|---|---|---|
| `0018` | `content_imports` (kind, status, package key/size/sha256, manifest hash, plan jsonb, summary jsonb, created_by), `content_import_items`, `import_external_keys`, `content_provenance`. `library_*_id` columns are plain nullable `uuid`, no FK | `0017` | Tenant tables: `tenant_id`, `UNIQUE(tenant_id,id)`, composite FKs, `ENABLE`+`FORCE` RLS, `app_tenant_id()` policy, explicit `lms_app` grants, `updated_at` trigger (copy the `0002` helper loop). |
| `0019` | `library_categories`, `library_licences` (+ seed), `library_datasets`, `library_dataset_versions`, `library_dataset_items`, `library_dataset_files`, `library_review_events`, `library_dataset_entitlements`, platform role table | `0018` | Global tables: `ENABLE`+`FORCE` RLS; write policies `app_is_platform()`; tenant `SELECT` only on published, visible rows; immutability triggers for published versions/items/files. |
| `0020` | `dataset_installations` (tenant table), real FKs from `0018` columns to library tables (`ON DELETE RESTRICT`) | `0019` | Library versions are never deleted, only `withdrawn`. |

### 6.3 Safety requirements
- **RLS**: tenant tables identical to existing ones; library tables follow `platform_settings` (`REVOKE ALL` then explicit grants, write policy `app_is_platform()`). Add the new tenant tables to the golden isolation suite; library tables get a dedicated test file (and are excluded from the "every `tenant_id` table" loop, as `tenant_domains` is).
- **Grants**: no DELETE for `lms_app` on any new table by default; if staging purge is wanted, a narrow DELETE grant on the staging tables only (like `0011a`, which named its tables explicitly).
- **Upgrade**: additive only. No `ALTER` of `courses`, lesson tables, `import_jobs` or `credential_deliveries`. Provenance lives in a side table.
- **Downgrade**: drop only the new objects. Imported courses, lessons and files are real tenant content and are not removed by a migration; storage objects are never deleted by a migration (as `0012` downgrade documents).
- **Rehearsal**: apply to a restored copy of the development database before environments, as done for `0011b`.
- **Do not** put these files in `alembic/versions/` until reviewed, since start-up and the test suite run everything in that folder.

---

## 7. Phase-by-phase implementation roadmap

Question-bank and coding-exercise features are **not** part of any phase; they are separate future modules, and no table for them is introduced.

### Phase 1 — Extract reusable LMS business services
- **Objective**: callable, request-agnostic services for course create/update, module/section/lesson create, draft save/publish, and storing a course file; behaviour unchanged.
- **Files (change)**: `lms/courses.py`, `lms/structure.py`, `lms/lessons.py`, `lms/revisions.py`, `lms/files.py`.
- **Files (add)**: `lms/service/course.py`, `structure.py`, `lesson.py`, `revision.py`, `file_store.py`; `authz/job_context.py` (job-context builder).
- **Database**: none.
- **API/service/UI**: no API change; no UI change.
- **Security**: authorisation moves with the code (still `course_for` + `ctx.authz`); job context re-validates the user at execution time; no commit inside services.
- **Dependencies/blockers**: none; owner decisions not required.
- **Deliverable**: refactored handlers plus services; the existing LMS integration tests and the isolation suite pass unchanged (to be run by the implementer, not run in this review).

### Phase 2 — Institution content-import foundation
- **Objective**: import engine for institution-owned packages, with academic-structure CSV as the first, smallest importer, then the course package.
- **Add**: `alembic/versions/0018_*.py`; `modules/imports/{models,router,service,staging,report,hashing,provenance}.py`; `modules/imports/parsers/{zip_reader,schema,structure_csv,course_package}.py`; `workers/imports.py` (+ registration in `workers/settings.py`); generic chunk-upload service for the package; `core/storage.py::platform_key` (used from Phase 3, may land here).
- **Change**: `api/v1/router.py`; `authz/permissions.py`, `system_roles.py` (`data.import`); `workers/inapp_notifications.py` (`import.*` notices); `docker-compose.yml` and `docker-compose.prod.yml` (mount `lms_files` into `worker`); `db/registry.py`.
- **Database**: migration `0018` (tenant tables, no library FKs).
- **API/service/UI**: `POST /imports` (create), `PUT /imports/{id}/package/parts/{n}`, `POST /imports/{id}/validate`, `GET /imports/{id}` (plan/report), `POST /imports/{id}/confirm` (manifest hash + Idempotency-Key), `GET /imports`; worker jobs `import_validate`, `import_commit`.
- **Security**: strict schemas (`extra="forbid"`), packages carrying a tenant id or row ids rejected; ZIP safety limits; references resolved against rows visible to the importing user; one active import per tenant (advisory lock); drafts only; per-course small transactions; summary audit.
- **Dependencies**: Phase 1; worker volume mount; `data.import` catalogue edit then `sync_system_roles`.
- **Deliverable**: institutions can validate, preview, confirm and review import results for their own packages; history and error report available.

### Phase 3 — Platform shared-library foundation
- **Objective**: platform-only catalogue, versions, files, licences, review and publish workflow.
- **Add**: `alembic/versions/0019_*.py`; `modules/library/{models,router,schemas,service,workflow,licences}.py`; platform role handling in `modules/platform/`; `tests/integration/test_library_*.py`.
- **Change**: `modules/platform/{models,deps,router}.py`; `core/storage.py` (`platform_key`); `docker-compose.prod.yml` (persistent platform storage, backup note in `GO_LIVE.md`).
- **Database**: migration `0019`.
- **API/service/UI**: `/platform/library/...` (datasets, versions, upload, validate, submit, approve, publish, withdraw, licences, categories, entitlements). Validation reuses the Phase 2 validator.
- **Security**: write policies `app_is_platform()`; four-eyes rules; published versions immutable; platform audit on every step; token TTL vs upload duration handled (section 8).
- **Dependencies**: Phase 2 validator; owner decisions 1, 2, 3, 6.
- **Deliverable**: platform admins can author, review and publish a dataset version that tenants cannot yet see or install.

### Phase 4 — Shared-library installation and provenance
- **Objective**: tenant browse, search, install as an independent copy, with provenance and licence snapshot.
- **Add**: `alembic/versions/0020_*.py`; `modules/library/{catalog,install}.py` (tenant side, `/library/...`); installation handling in `modules/imports/installations.py`.
- **Change**: `authz/permissions.py`, `system_roles.py` (`library.browse`, `library.install`); `workers/imports.py` (library source).
- **Database**: migration `0020` (installations, real FKs).
- **API/service/UI**: `GET /library/datasets`, `GET /library/datasets/{id}` (published, visible only), `POST /library/datasets/{id}/install` → creates a `content_imports` row, same preview/confirm path as Phase 2. Files are stream-copied into `tenants/<tenant>/lms/files/<id>` with size, sha256, type and magic-byte checks re-run.
- **Security**: tenant read policy limited to published and entitled; install runs under `bind_tenant` and the importing user's context; platform bytes never served to tenants; licence/attribution snapshot stored in `content_provenance`; install blocked for withdrawn versions.
- **Dependencies**: Phases 2 and 3.
- **Deliverable**: institutions can install a published dataset as an editable draft course with provenance recorded.

### Phase 5 — Version updates and conflict management
- **Objective**: offer new library versions without overwriting customised content.
- **Add**: `modules/imports/{update_plan,conflicts}.py`, `workers/library_updates.py` (update check + notification).
- **Change**: `modules/imports/hashing.py` (normalised hashes), `dataset_installations` status handling.
- **Database**: none beyond `0020` (status values), unless owner decisions add fields.
- **API/service/UI**: update preview (unchanged / untouched-changed / customised conflict / new / removed), apply as **new draft revisions only**, detach, withdrawn-upstream notice, in-app notification.
- **Security**: never overwrites; refuses archived courses with a clear status; existing tenant draft is a conflict; metadata updates only when hash-equal.
- **Dependencies**: Phase 4; owner decision 4.
- **Deliverable**: update-available flow with explicit, reversible, draft-only application.

### Phase 6 — Platform and institution UI
- **Objective**: screens for all of the above.
- **Add**: `frontend/src/features/library/` (browse, detail, install wizard, installation updates), `features/imports/` (upload, preview, report, history), `features/platform/library/` (datasets, versions, review queue, licences, categories, entitlements), `components/app/Attribution.tsx`.
- **Change**: `router.tsx`, `navigation/nav.ts`, `lib/permissions.ts`, `lib/platformApi.ts`, `layouts/PlatformLayout.tsx`, `features/lms/` course screens (provenance badge).
- **Database**: none.
- **Security**: UI is cosmetic; API enforces. Error text follows the existing `errorMessage` rule (no raw server errors).
- **Dependencies**: matching backend phase for each screen (institution Imports UI can ship after Phase 2).
- **Deliverable**: complete staff and platform UI. Note: UI work should follow each backend phase rather than wait for Phase 6.

### Phase 7 — Dataset preparation and initial content population
- **Objective**: prepare real content and load it through the platform workflow.
- **Add**: no code; dataset manifests, licence records, review checklist; optionally a read-only package linter script.
- **Database**: none (data only, through the Phase 3 workflow).
- **Security**: only licence-cleared content; provenance and attribution recorded per item; no student data; reviewed by a second person.
- **Dependencies**: Phases 3–4 working and tested; owner decisions 2, 3, 6; production storage and backups in place.
- **Deliverable**: a first approved, published dataset installed in a pilot institution.

---

## 8. Security and tenant-isolation risks

| Risk | Where | Mitigation |
|---|---|---|
| Tenant id or row ids inside a package | Importers | Reject (not ignore) any `tenant*`/id fields; `extra="forbid"`; tenant from the job's bound session only |
| Library write exposure through the shared runtime role | `0019` | `WITH CHECK (app_is_platform())` plus SQL tests as `lms_app` without the flag; no tenant write path |
| Draft/withdrawn/unentitled library rows visible to tenants | `0019` | Policy limited to published + visible; reviewer notes in platform-only table; visibility tests |
| Platform bytes reachable by tenants | Storage | Separate `platform/` prefix; never served; install copies, re-verifies sha256 |
| Cross-tenant leakage via installs/imports | Tenant tables | Forced RLS, composite FKs, tenant-prefixed storage, golden-suite coverage |
| ZIP attacks (zip-slip, bomb, symlink, nested/encrypted) | `zip_reader.py` | Path rules, entry/size/ratio caps, stream reads, no extraction by supplied names |
| Importer escalates privileges | Worker | Job context re-validates membership; permission and scope checks run as the importing user; suspended user stops job |
| Audit/outbox flood | Import commit | Summary audit; service-level suppression of per-entity events |
| Platform token expiry during large uploads (30 min, no refresh) | Platform UI | Decide: chunk upload resumable across re-login, or longer/refreshable platform token; owner/engineering decision before Phase 3 uploads |
| Worker cannot reach file storage | Compose | Mount volume in `worker` (Phase 2) |
| Update overwrites tenant edits | Phase 5 | Draft-only writes; hash-gated; conflicts never auto-merged |
| Licence misuse | Publishing | Block without licence/attribution/source; allow-list; snapshot on copy; withdrawal notice |
| Archived/locked course during update | Phase 5 | Fail the item with `COURSE_ARCHIVED`, keep job resumable |
| Concurrent imports and edits | Engine | One active import per tenant; course row locks as today; per-course transactions |
| Route without marker | New routes | Use existing markers; extend the route-marker test run |

---

## 9. Exact files proposed to add or change

Nothing below exists or has been changed. Paths are repo-relative.

**Backend — add**
- `backend/alembic/versions/0018_content_import_tracking.py`, `0019_shared_content_library.py`, `0020_dataset_installations.py`
- `backend/app/authz/job_context.py`
- `backend/app/modules/lms/service/{course,structure,lesson,revision,file_store}.py`
- `backend/app/modules/imports/{__init__,models,router,schemas,service,staging,report,hashing,provenance,installations,update_plan,conflicts}.py`
- `backend/app/modules/imports/parsers/{__init__,zip_reader,schema,structure_csv,course_package}.py`
- `backend/app/modules/library/{__init__,models,router,schemas,service,workflow,licences,catalog,install}.py`
- `backend/app/workers/{imports,library_updates}.py`
- `backend/tests/integration/{test_import_foundation,test_import_course_package,test_library_platform,test_library_install,test_library_updates,test_library_isolation}.py`, `backend/tests/test_zip_reader.py`

**Backend — change**
- `backend/app/modules/lms/{courses,structure,lessons,revisions,files}.py` (thin handlers over services)
- `backend/app/api/v1/router.py` (include new routers)
- `backend/app/authz/{permissions,system_roles}.py`
- `backend/app/core/storage.py` (`platform_key`)
- `backend/app/modules/platform/{models,deps,router,service}.py`
- `backend/app/workers/{settings,inapp_notifications}.py`
- `backend/app/db/registry.py`
- `docker-compose.yml`, `docker-compose.prod.yml` (worker volume; production platform storage), `GO_LIVE.md` (backup note)

**Frontend — add**
- `frontend/src/features/library/*`, `frontend/src/features/imports/*`, `frontend/src/features/platform/library/*`, `frontend/src/components/app/Attribution.tsx`

**Frontend — change**
- `frontend/src/router.tsx`, `router.student.tsx` (none expected), `navigation/nav.ts`, `lib/permissions.ts`, `lib/platformApi.ts`, `layouts/PlatformLayout.tsx`, course screens under `features/lms/` (provenance badge)

**Must remain untouched**: `import_jobs` and its migration, `credential_deliveries`, all existing migrations, lesson-revision immutability triggers, the people import module, `public_endpoint`/marker semantics.

---

## 10. Project-owner approval checklist

- [ ] Confirm the architecture amendments in section 2.2 (especially F1: packages staged outside `content_files`; F2: generic upload service).
- [ ] **Decision 1**: platform roles table, three roles, four-eyes rules, backfill of existing admins.
- [ ] **Decision 2**: licence allow-list; exclusion of NC/ND; SA and "all rights reserved" pending legal review. Legal reviewer named.
- [ ] **Decision 3**: draft/in-review always platform-only; published default `selected`, widened by explicit action.
- [ ] **Decision 4**: conflict policy (never overwrite; keep mine; add upstream as separate draft; no auto-merge).
- [ ] **Decision 5**: migration order `0018 → 0019 → 0020` and tables per section 6.
- [ ] **Decision 6**: production persistent volume (backend **and worker**) and backup; S3 stays out of scope.
- [ ] **Decision 7**: no institution contribution back in v1.
- [ ] Assignments and rubrics excluded from package v1.
- [ ] Category handling on install (map only, or create with `course.category.manage`).
- [ ] Platform token lifetime/refresh approach for large uploads.
- [ ] Approval to modify compose files (worker mount).
- [ ] Approval to run the integration suite and a restored-copy migration rehearsal as part of each phase.

---

## 11. Recommended first implementation task

**Phase 1, step 1: extract `create_course` and `create_lesson` plus `save_draft` into services, and add the job-context builder, with no behaviour change.**

Why first:
- It removes the biggest risk (F5, F6, section 4) without any database or API change.
- It needs no owner decision.
- The existing integration tests (`test_lms_courses`, `test_lms_structure`, `test_lms_revisions`, `test_lms_stabilization`) are the regression net.

Suggested acceptance for that task:
1. `create_course`, `create_module`, `create_section`, `create_lesson`, `save_draft` handlers call services; services never commit and never touch `Request`.
2. Responses, status codes, audit actions and idempotency behaviour are byte-identical.
3. `authz/job_context.py` builds an `AuthContext` for a given user inside a worker session and refuses inactive members.
4. The LMS integration suite and the golden isolation suite pass unchanged (run by the implementer).

In parallel (no code risk), the owner can answer decisions 1, 2, 3 and 6, which gate Phase 3.
