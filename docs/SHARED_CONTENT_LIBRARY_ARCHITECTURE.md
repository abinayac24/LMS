# LMS-AH — Shared Content Library and Institution-Owned Dataset Architecture

Status: design only. Based on reading the source and migrations (latest applied migration `0017`). No code, migration, schema, service or test was touched or run. This builds on [DATASET_IMPORT_ASSESSMENT.md](DATASET_IMPORT_ASSESSMENT.md); the `0018` import-tracking tables proposed there are reused here, not duplicated.

## 1. Architecture overview

Two content sources feed one tenant-owned content model.

```
 PLATFORM SIDE (global, no tenant_id)              TENANT SIDE (forced RLS, tenant_id)
 ─────────────────────────────────────             ─────────────────────────────────────
 Platform admin ──authors/reviews/publishes──►     Institution staff
   library_datasets / versions / items / files       │  browse + search PUBLISHED library (read-only)
   library_categories / licences / review log        │
   bytes: platform/library/…  (storage)              ├─► INSTALL (copy) ──┐
                                                     │                    ▼
                                                     │            Common import engine
 Institution's own package (ZIP/CSV/JSON) ──upload───┴─► IMPORT ──►  validate → preview → commit
                                                                          │
                                                                          ▼
                                     courses / modules / lessons / revisions / files (existing tables, tenant-owned)
                                     + content_provenance + import_external_keys (origin, base hash, licence snapshot)
```

Principles:
1. **The library is a catalogue, never a live dependency.** Installing makes an independent, fully editable copy in the tenant. No tenant row ever points at library content for reading lesson text or serving bytes.
2. **One engine, two sources.** Installing a library dataset and importing an institution's own package use the same parser, validator, preview, committer and report. The only difference is where the package comes from.
3. **Platform and tenant data never share a row.** Library tables have no `tenant_id` and are written only by platform admins; tenant tables keep forced RLS. The only crossing point is a copy performed by the importer inside a tenant-bound transaction.
4. **Updates never overwrite.** A new library version is offered; applying it creates drafts or new copies and never touches customised or published tenant content.
5. **Nothing is trusted from a package**: no tenant id, no ids of existing rows, no storage paths.

## 2. Database entity relationships

### 2.1 Platform tables (global; gate = `app_is_platform()` for writes)

```
library_categories (id, parent_id, slug, name, status)
        1 ─── * library_datasets (id, slug, title, summary, kind, category_id, licence_id, owner_label,
                                   status[draft|in_review|published|withdrawn], visibility[all|selected],
                                   latest_version_id, created_by)
                    1 ─── * library_dataset_versions (id, dataset_id, version_no, semver label, status
                                   [draft|in_review|approved|published|withdrawn], manifest_sha256, changelog,
                                   item_counts jsonb, size_bytes, licence_id, attribution, source_url,
                                   approved_by, approved_at, published_at, withdrawn_at, withdrawn_reason)
                                   1 ─── * library_dataset_items (id, version_id, external_id, entity_type
                                             [course|module|lesson|question|exercise|…], parent_external_id,
                                             title, position, content_sha256, summary jsonb)
                                   1 ─── * library_dataset_files (id, version_id, item_external_id nullable,
                                             role[package|resource], storage_key, filename, content_type,
                                             size_bytes, sha256)
library_licences (id, spdx_id, name, url, allows_commercial, allows_derivatives, requires_attribution,
                  share_alike, usable_in_tenants bool)
library_review_events (id, version_id, actor_admin_id, action, note, at)         -- internal notes live here
library_dataset_entitlements (dataset_id, tenant_id)                              -- only for visibility = selected
```

### 2.2 Tenant tables (forced RLS, composite tenant FKs, per-table grants)

```
content_imports      (tenant, id, kind[package|csv|json|library_install|library_update], status
                      [uploaded|validating|validated|committing|committed|failed|cancelled],
                      source[upload|library], source_file_id → content_files, library_version_id → platform table,
                      manifest_sha256, plan jsonb (validated plan), summary jsonb, created_by, timestamps)
content_import_items (tenant, id, import_id, external_id, entity_type, entity_id, action
                      [create|update|skip|conflict|fail], status, message)
import_external_keys (tenant, kind, external_id → entity_id; UNIQUE(tenant, kind, external_id);
                      + source_origin, library_item_id, base_sha256, imported_sha256)
content_provenance   (tenant, entity_type, entity_id, origin[library|institution|import],
                      library_dataset_id, library_version_id, licence snapshot, attribution snapshot,
                      source_url, copied_at, copied_by)
dataset_installations(tenant, id, library_dataset_id, installed_version_id, root_entity_id (course),
                      status[active|update_available|detached|withdrawn_upstream], customised bool,
                      installed_by, installed_at, last_checked_version_id)
```

### 2.3 Verdict on each proposed table

| Proposed | Verdict | Reason |
|---|---|---|
| `library_datasets`, `library_dataset_versions`, `library_dataset_items`, `library_dataset_files`, `library_categories` | **Keep** | Needed. Items table is light: it exists for preview, diffing and installing a subset, not for storing lesson bodies (those live in the package file). |
| `library_dataset_licenses` | **Change to `library_licences`** (catalogue) | A per-dataset table duplicates the same licence text many times. A catalogue plus snapshot columns on version and provenance is enough. |
| `import_jobs` | **Do not create.** Use `content_imports` (the `0018` proposal) | `import_jobs` already exists (`0002`) with `CHECK import_type IN ('students','faculty')`; a second table with the same name or reusing it forces a constraint rewrite on live people-import data. |
| `import_job_items` | **Use `content_import_items`** | Same as above, avoids a name clash with the people import. |
| `external_keys` | **Use `import_external_keys`** (extended with `base_sha256`, library origin) | Already in the `0018` proposal; one table serves idempotency and update tracking. |
| `dataset_sources` | **Merge into `content_provenance`** | Source, licence and attribution are provenance of an entity; a separate table adds a join and drift. Library versions already carry source/licence on the platform side. |
| `dataset_installations` | **Keep** | One row per installed dataset, answers "what did I install, which version, is an update available, is it customised?". |

Net new tenant tables beyond the assessment's `0018`: `content_provenance` (already proposed there as provenance fields) and `dataset_installations`. No duplicate tracking tables.

### 2.4 Cross-boundary references
- Tenant rows may hold a **plain FK to a platform row** (`library_version_id`, `library_dataset_id`), the way tenant tables already reference global `users`. Library versions are never deleted (only `withdrawn`), so the FK uses `ON DELETE RESTRICT`.
- Platform rows never reference tenant rows, except `library_dataset_entitlements.tenant_id` (a tenant id used only to decide visibility).

## 3. Platform versus tenant data separation

| | Platform library | Tenant content |
|---|---|---|
| Tables | `library_*` | `courses`, `course_*`, `content_files`, `content_imports`, `dataset_installations`, … |
| `tenant_id` column | none | yes, composite FKs |
| Written by | platform admin session (`app_is_platform()`) | tenant users via existing services; importer under `bind_tenant` |
| Read by tenants | **published rows only**, read-only | own rows only (forced RLS) |
| Bytes | `platform/library/<dataset>/<version>/…` | `tenants/<tenant>/lms/files/<file_id>` (existing) |
| Audit | `platform_audit_events` | tenant `audit_events` |

RLS policy shape for library tables (hand-written SQL, `ENABLE`+`FORCE`):
- `FOR SELECT` to `lms_app`: `app_is_platform() OR (status = 'published' AND visible_to_current_tenant)` where visibility is `visibility='all'` or an entitlement row for `app_tenant_id()`.
- `FOR INSERT/UPDATE`: `app_is_platform()` only. Tenant sessions never get a write grant (`REVOKE ALL … GRANT SELECT` for the read tables; write grants are only usable while the platform flag is on).
- Draft, in-review and withdrawn rows, reviewer notes (`library_review_events`) and entitlements are platform-only. Tenant-readable tables hold nothing confidential.
- Library tables are global: they are excluded from the golden "every tenant table is RLS-forced" loop on purpose (as `tenant_domains` is), and get their own isolation tests.

## 4. Import and publishing workflows

### 4.1 Platform publishing
1. **Author** creates a dataset (`draft`), uploads a package (the same ZIP/CSV/JSON formats as the tenant import) → a `draft` version.
2. **Validate** with the same validator the tenant import uses (schema, file types, licence present, sizes). Result stored; failing versions cannot be submitted.
3. **Submit for review** → `in_review`. A different admin **approves** (four-eyes: approver ≠ author) → `approved`.
4. **Publish** → `published`, `latest_version_id` moves, manifest hash frozen. Published versions are immutable (trigger, same pattern as revisions); fixes are a new version.
5. **Withdraw** (licence problem, error) → `withdrawn`: hidden from browse and new installs; existing installs keep working and are flagged `withdrawn_upstream`; tenants are notified.
Each step writes a `platform_audit_events` row and a `library_review_events` row.

### 4.2 Institution browse and install
1. Staff with `library.browse` search published datasets (title, category, kind, licence); detail shows versions, changelog, item list, licence/attribution.
2. Staff with `library.install` (plus `course.create` for course datasets, in their scope) chooses **install** → a `content_imports` row (`source = library`) is created. The package bytes are read from platform storage inside a tenant-bound worker job.
3. The common engine validates against the tenant (course code collisions, category mapping, scope) and shows a **preview** (what will be created, conflicts, licence summary). Nothing is written until the user confirms.
4. Commit creates drafts (courses as `draft`, lessons as draft revisions), copies files into `tenants/<tenant>/…` through the existing upload pipeline, and writes `import_external_keys`, `content_provenance` (licence/attribution snapshot) and a `dataset_installations` row.

### 4.3 Institution-owned datasets
Same engine with `source = upload`. Provenance origin is `institution`; no library rows involved. Nothing is shared with other tenants or the platform.

### 4.4 Common engine (stages shared by 4.2 and 4.3)
`stage` (store the package under the tenant's import prefix) → `parse` (strict schema, `extra="forbid"`) → `validate` (dry run, no domain writes) → `preview` (report) → `commit` (small transactions, resumable) → `report` (per-item results, downloadable) → `audit` + in-app notification (`0017`).
- **Idempotent**: items keyed by `(tenant, kind, external_id)`; re-running a commit skips completed items; an `Idempotency-Key` guards the confirm call; the manifest hash is checked so the confirmed plan is the executed plan.
- **Background**: ARQ jobs `import_validate`/`import_commit`, explicit `bind_tenant` per job; one active import per tenant (advisory lock).
- **History**: `GET /imports` lists jobs with status and counts; item-level errors paginate.

## 5. Permission matrix

Platform identity today has **no roles** (`platform_admins`: email, name, password hash, status, lock fields; one marker `require_platform_admin`). Library workflow needs separation of duties, so one of two options is required before building: add a `role` column to `platform_admins` (`library_author`, `library_reviewer`, `platform_admin`), or add a small `platform_admin_roles` table. Either is a new platform migration, not a tenant change.

| Action | Library author | Library reviewer | Platform admin (owner) | Institution Admin | Academic Admin / Course creator | Faculty/Instructor | Student |
|---|---|---|---|---|---|---|---|
| Create/edit draft dataset & version | ✔ | – | ✔ | – | – | – | – |
| Submit for review | ✔ | – | ✔ | – | – | – | – |
| Approve / reject | – (not own work) | ✔ | ✔ (not own work) | – | – | – | – |
| Publish / withdraw | – | ✔ | ✔ | – | – | – | – |
| Manage licences, categories, entitlements | – | – | ✔ | – | – | – | – |
| Browse published library | – | – | ✔ | ✔ `library.browse` | ✔ | optional | – |
| Install / update a dataset | – | – | – | ✔ `library.install` | ✔ with `course.create` in scope | – | – |
| Upload own package | – | – | – | ✔ `data.import` | ✔ in scope | – | – |
| Edit installed content | – | – | – | ✔ | ✔ | ✔ (`course.update`/`content.manage` as today) | – |
| View import history | – | – | audit only | ✔ own tenant | ✔ own imports | – | – |

New tenant permission keys: `library.browse`, `library.install`, `data.import` (catalogue edit + `sync_system_roles`). Two checks, one route marker pattern as export uses. Scope rules apply: a campus/department-scoped user may install only into their own scope. Platform routes use `require_platform_admin` plus a role check.

## 6. Dataset version management

Goal: platform updates reach institutions **without overwriting customised content**.

- **Identity**: dataset → versions (monotonic `version_no`, optional semver label, changelog). Items have stable `external_id`s across versions; that is what makes diffing possible.
- **Hashes**: at install, `import_external_keys.base_sha256` stores the library item hash that was copied; `imported_sha256` the hash of what the tenant now holds. **Customised** = the tenant item's current content hash ≠ `base_sha256` (computed on demand from the current draft/published revision; editing a lesson makes it customised with no extra bookkeeping).
- **Update available**: a job (platform-side loop over tenants, one at a time, like the dashboard counts) or a lazy check at browse time compares `installed_version_id` with `latest_version_id` and sets `dataset_installations.status = update_available`, then sends an in-app notification to those with `library.install`.
- **Update preview** classifies each item:
  | Case | Default action |
  |---|---|
  | Unchanged upstream | skip |
  | Changed upstream, tenant copy **untouched** | offer to apply (as a **new draft revision** of the existing lesson) |
  | Changed upstream, tenant copy **customised** | **conflict**: keep mine (default) / add upstream as a separate new draft lesson / skip. Never auto-merged, never overwritten |
  | New upstream item | add as draft |
  | Removed upstream | keep the tenant item, mark "no longer in library" |
- **Why overwriting is structurally impossible**: published revisions are immutable (DB triggers) and an update only ever writes **drafts** through the existing draft/publish path. A tenant publishes the update deliberately, with the existing `course.publish` permission.
- **Detach**: an installation can be `detached` (stop offering updates); content remains.
- **Withdrawn versions**: no new installs or updates from them; existing copies stay; installations show a notice with the platform's reason.
- **Rollback** is the existing revision restore (copy into a new draft).

## 7. File storage strategy

No new infrastructure (no S3 work in this scope); everything uses the existing `ObjectStorage` protocol and `LocalDiskStorage`.

- **Platform bytes**: `platform/library/<dataset_id>/<version_id>/<file_id>`. `tenant_key()` only produces `tenants/<id>/…`, so a sibling `platform_key()` with the same segment validation is needed; the two prefixes never overlap.
- **Tenant bytes**: unchanged, `tenants/<tenant>/lms/files/<file_id>`; install **copies** the bytes (stream read from the platform key, `put_stream` to the tenant key, re-verify size and SHA-256 against the library file row, re-run the type allow-list and magic-byte check). The tenant therefore never holds a reference into platform storage and cannot be affected by later platform deletion or edits.
- **Staged packages**: `tenants/<tenant>/lms/imports/<import_id>/…` (tenant uploads and library installs both stage here); purged after completion with a retention window, like abandoned uploads.
- **Serving**: library files are never served to tenants. Browse shows metadata and (optionally) text previews generated at publish time; bytes are reachable only after install, through the existing signed, re-authorised route.
- **Constraints inherited**: allow-list excludes ZIP today, so the **package** upload needs its own constrained handler (not the lesson-resource allow-list); caps 50 MB document / 500 MB video; production compose has no file volume and no S3 adapter yet. Platform bytes need a persistent volume in production before any real library is loaded.
- LocalDiskStorage has no server-side copy; install uses stream copy. A storage `copy` operation can be added to the protocol later, it is not required.

## 8. Licensing and attribution

- Every dataset version must reference a `library_licences` entry and carry attribution text and source URL; **publishing is blocked without them**. Items may override (mixed-licence packages), recorded per item in the manifest.
- Licence catalogue flags (`allows_commercial`, `allows_derivatives`, `requires_attribution`, `share_alike`, `usable_in_tenants`). Policy proposal: only licences with `usable_in_tenants = true` can be published; NC/ND material is not publishable to a commercial multi-tenant library without an explicit platform-owner decision, and "all rights reserved" requires a recorded permission reference.
- **Snapshot on copy**: `content_provenance` stores licence name/URL/attribution/source at install time, so the tenant keeps the terms even if the platform later edits or withdraws the entry.
- **Display**: courses and lessons derived from library content show an attribution line to learners where the licence requires it (frontend dependency, section 13).
- Institution-owned imports must also declare a licence/source (default "Owned by the institution", confirmed by an admin); provenance is stored the same way.
- Customised copies remain derivatives: keep `share_alike`/attribution flags on provenance; the UI warns when exporting or re-sharing.
- Withdrawal for a licence reason notifies installed tenants; the platform audit log records who published what under which licence.

## 9. Security and RLS considerations

1. **Existing RLS unchanged.** All tenant tables stay `ENABLE`+`FORCE` with `app_tenant_id()` policies. New tenant tables follow the `0002` helper pattern (composite FKs, grants, `updated_at` trigger). `lms_app` receives no DELETE on import/provenance tables.
2. **Library tables**: policies in section 3; no tenant write grant; writes need `app.platform = on`, set only after `require_platform_admin` (`bind_platform`). Platform sessions see **no tenant data** unless they call `switch_tenant`, so library code cannot read tenant rows by accident.
3. **Install runs tenant-side.** The worker binds the tenant (`bind_tenant`), reads the library package through a **separate, narrow read path** (published, visible versions only), and writes only tenant rows. The importing user's tenant comes from the authenticated request/host, never from the package or the job payload.
4. **Package hardening**: a `tenantId`, `tenant`, `institution` or any id of an existing row inside a package is rejected, not ignored. References (category, department, program) are resolved by code against rows visible to the importing user, so out-of-scope references fail as "not found". ZIP rules: no absolute paths, `..`, symlinks, nested or encrypted archives; caps on entries, per-entry size, total uncompressed size and ratio; read as streams, never extract by package-supplied name.
5. **Isolation between tenants**: staged files, job, item, key, provenance and installation rows are tenant-scoped; library entitlements are the only per-tenant visibility input and are read via RLS (`tenant_id = app_tenant_id()`). Institution A cannot see B's imports, installations, customisations or uploaded datasets; there is no shared editable record.
6. **No cross-tenant leakage through the library**: a tenant's own uploaded dataset is never promoted to the library automatically. Any "contribute to library" feature would be an explicit, separately designed platform copy.
7. **Platform admin access is explicit**: separate identity, audience-bound token, role check, audit in `platform_audit_events`; no standing access to tenant content.
8. **Abuse controls**: write rate limit, one active import per tenant, size/count caps, `Idempotency-Key`, audit (counts and ids only, never content).
9. **Immutability**: published library versions and their files/items are update/delete-guarded by triggers (the `0011` revision pattern).
10. **Tests required** (when built): a library visibility test (draft/withdrawn/unentitled invisible to tenants), tenant-write-denied test, cross-tenant import/installation isolation, package-injection tests (tenant id, zip-slip, bomb), golden-suite extension.

## 10. Implementation phases

| Phase | Deliverable | Depends on |
|---|---|---|
| 0 | Decisions: platform admin roles, licence policy, production storage volume, permission keys | owner sign-off |
| 1 | Refactor course/module/lesson/revision/file creation into callable domain services (no behaviour change) | – |
| 2 | Migration `0018` (tenant import tables + provenance) and the common import engine for **institution-owned** packages; academic CSV import as the first, smallest importer | 1 |
| 3 | Platform library migration (`0019`): library tables + RLS + platform roles; platform UI to create/validate/review/publish | 0, 2 (validator reuse) |
| 4 | Tenant browse + install (library_install import kind), `dataset_installations`, provenance/attribution display | 2, 3 |
| 5 | Version management: update detection, update preview, draft-only apply, detach, withdrawal handling | 4 |
| 6 | Question-bank and coding-exercise item kinds (separate domain designs first) | out of scope here |

## 11. Migration recommendations

All hand-written SQL, RLS and grants explicit, each revising the previous head.

Recommended order (matches the phases; one linear chain, no branching):

- **`0018`** (revises `0017`): tenant import tracking only: `content_imports`, `content_import_items`, `import_external_keys`, `content_provenance`. `library_*_id` columns are plain nullable `uuid` with no FK yet. Do not touch `import_jobs`.
- **`0019`** (revises `0018`): platform library (`library_*`), platform admin roles, `library_licences` seed (SPDX list), RLS per section 3, immutability triggers. Gate writes with `app_is_platform()`; grant tenant `SELECT` only on the published-visible tables.
- **`0020`** (revises `0019`): `dataset_installations`, and the real FKs from `content_imports`, `import_external_keys` and `content_provenance` to the library tables (`ON DELETE RESTRICT`).
- Downgrades drop the new tables only. Imported courses and files are real tenant content and are not removed by a migration; storage objects are never removed by a migration.
- Keep every library migration additive; never alter `courses`/lesson tables (provenance is a side table).

## 12. Existing functionality to reuse

| Need | Reuse |
|---|---|
| Platform identity, routes, audit | `modules/platform/deps.py` (`require_platform_admin`, `get_platform_db`), `platform/audit.py` (`record_platform_audit`), `bind_platform` / `switch_tenant` / `clear_tenant` (`db/tenant_context.py`), `app_is_platform()` and the `platform_settings` RLS pattern (`0005`, `0006`) |
| Platform UI | `layouts/PlatformLayout.tsx`, `features/platform/*`, `lib/platformApi.ts`, `stores/platformStore.ts`, routes under `/platform` |
| Course structure and publishing | `lms/courses.py`, `structure.py`, `lessons.py`, `revisions.py`, `content_rules.publish_problems`, `resource_rules.check_file_resources`, `lms/assignments.py` |
| Files | `lms/files.py` pipeline, `lms/filetypes.py` allow-list/magic bytes, `core/storage.py` (`ObjectStorage`, `LocalDiskStorage`, `tenant_key`), `file_access.py`, `previews.py` |
| Import patterns | `people/imports.py` (templates, header aliases, chunked commit, per-row result), `import_jobs` as a UX model |
| Concurrency/safety | `course_for(lock=…)`, `crud/idempotency.py`, `crud/ratelimit.py`, advisory locks (`academics.py`) |
| Background and notification | `app/workers/` ARQ + outbox, `workers/invitations.py` (per-tenant binding), notification centre (`0017`, `inapp_notifications.py`) |
| Audit and RBAC | `toolkit.audit()`, `authz/permissions.py`, `system_roles.py`, `sync_system_roles`, `data.export`-style two-check pattern |
| Existing partial feature | `POST /courses/{id}/duplicate` copies course **metadata only** (no modules/lessons/files); it is a model for naming/code-collision handling, not a substitute |

## 13. Missing functionality and dependencies

1. **Callable domain services (blocking).** The course, module, lesson, revision and file operations are FastAPI route handlers that take an `AuthContext` and check permissions inline. The importer and the worker need the same rules without a request. Extracting them into service functions (behaviour-preserving, with tests) is a prerequisite for phase 2 and the largest risk in the plan. The alternative, calling the endpoints internally, was not assessed and would still need an acting user context in the worker.
2. **Platform roles** (`platform_admins` has none) for author/reviewer/publisher separation.
3. **Package handler**: ZIP reader with safety limits, strict manifest schemas, package upload route (ZIP is rejected by the current allow-list on purpose and should stay rejected for lesson resources).
4. **Platform library storage**: `platform_key()`, persistent production volume, stream copy during install. S3 stays out of scope; the local adapter is not production-grade for large libraries.
5. **Licence catalogue and policy**, attribution display for learners, withdrawal notices.
6. **Content hashing** of lessons/items for customisation detection (hash of title, type, body, resource list, positions).
7. **Entitlements** (only if per-institution visibility is required; default is all tenants).
8. **Assessment and coding domains** do not exist; the library `kind` and item types are designed to extend to them later but cannot carry them now.
9. **Frontend**: platform library admin (list, version editor, review queue, licence/category admin); tenant "Content library" (browse, detail, install wizard with preview), "Imports" (history, report), installed-dataset update screen, attribution component, permission-gated navigation (cosmetic; API enforces).
10. **Tests**: library RLS/visibility, immutability triggers, cross-tenant isolation of imports/installations, ZIP attack tests, idempotent re-run, update-without-overwrite scenarios. The integration suite needs the `lms_test` database and Redis db 15 flow from `CLAUDE.md`.

### Exact files and modules a future implementation would touch (nothing touched now)

**New backend**
- `backend/alembic/versions/0018_*.py`, `0019_*.py`
- `backend/app/modules/library/` (platform side): `models.py`, `router.py` (`/platform/library/...`), `schemas.py`, `service.py`, `workflow.py`, `licences.py`
- `backend/app/modules/library/catalog.py` and `install.py` (tenant side: `/library/...` browse and install)
- `backend/app/modules/imports/`: `models.py`, `router.py`, `service.py`, `staging.py`, `report.py`, `hashing.py`, `provenance.py`, `installations.py`
- `backend/app/modules/imports/parsers/` (`course_package.py`, `structure_csv.py`, later `question_bank.py`, `coding_exercise.py`), `zip_reader.py`, `schema.py`
- `backend/app/workers/imports.py` (+ register in `workers/settings.py`; update-check cron)
- `backend/tests/integration/test_library_*.py`, `test_import_*.py`

**Modified backend (small, additive)**
- `backend/app/api/v1/router.py` (include new routers; route-marker test counts them)
- `backend/app/authz/permissions.py`, `system_roles.py` (`library.browse`, `library.install`, `data.import`)
- `backend/app/core/storage.py` (`platform_key()`, optional `copy`)
- `backend/app/modules/lms/courses.py`, `structure.py`, `lessons.py`, `revisions.py`, `files.py` (extraction of services; behaviour unchanged)
- `backend/app/modules/platform/models.py`, `deps.py` (roles), `router.py`/`service.py` if platform admin management is extended
- `backend/app/db/registry.py` (model registration), `backend/app/workers/handlers.py` only if an outbox event is used for notifications
- `docker-compose.prod.yml` (persistent storage volume), not the dev compose

**New frontend**
- `frontend/src/features/library/` (tenant browse, detail, install wizard, installation updates)
- `frontend/src/features/imports/` (upload, preview, report, history)
- `frontend/src/features/platform/library/` (admin: datasets, versions, review queue, licences, categories)
- `frontend/src/components/app/Attribution.tsx`

**Modified frontend**
- `frontend/src/router.tsx` (staff routes and platform routes), `frontend/src/navigation/nav.ts`, `frontend/src/lib/permissions.ts`, `frontend/src/lib/platformApi.ts`, `frontend/src/layouts/PlatformLayout.tsx` (nav entries), `frontend/src/features/lms/` course screens (provenance badge)

## 14. Open decisions for the product owner

1. Platform admin roles: add a column or a table; who may approve their own work (recommended: nobody).
2. Licence policy: which licences are publishable; handling of NC/ND/"all rights reserved".
3. Library visibility default: all institutions, or entitlement per institution.
4. Whether updates apply as new drafts only (recommended) or may also create separate lessons for conflicts.
5. Order of migrations (library first or tenant import first) and where `dataset_installations` lives.
6. Production storage for platform bytes before any real dataset is loaded.
7. Whether a tenant may ever contribute content back to the library (not designed here; recommended out of scope).
