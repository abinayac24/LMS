# AgnoHire Centralized Course Library: architecture, data design, provider and licensing design, rollout

Status (12 Dec 2026): foundation IMPLEMENTED and TESTED in isolated test databases; migration **0025 is PROPOSED, NOT APPLIED to the live database**; nothing is deployed. Not production ready (see section 9).

## 1. Principles
1. **One shared catalogue, platform-owned.** Every institution browses the same published entries; no per-institution copy of the catalogue exists.
2. **No second course system.** Catalogue records are *metadata and governance*. Course content stays in the existing dataset catalogue / package store, and an institution's import runs through the existing Dataset Setup pipeline (validate, then import as a DRAFT course into that institution's own `courses/modules/lessons/...` tables). Nothing in the library creates, stores or serves lessons.
3. **Global and institution-owned data are separate.** Global tables have no `tenant_id` and are writable only by a platform admin; the one tenant table (`library_selections`) has forced RLS. An institution's imported course is an ordinary tenant-owned course; other institutions can never read it.
4. **Provider-independent.** Providers are rows, not code. A provider has a type (`agnohire`, `moodle_backup`, `swayam`, `partner`, `other`) and any future source only needs a provider row plus a package the existing pipeline can import. Moodle is one provider among several; nothing is hard-coded to Moodle, Python, or any institution.
5. **Licence evidence is mandatory and append-only.** No release can be offered without current redistribution evidence; withdrawing rights stops new imports immediately.

## 2. Reuse map
| Need | Reused existing component |
|---|---|
| Course/module/section/lesson/resource storage | `courses`, `course_modules`, `course_sections`, `course_lessons`, `content_files` (unchanged) |
| Package validation, import, retry, history, duplicate guard | Dataset Setup (`dataset_setup_items` `UNIQUE (tenant, domain, dataset_key)`, `dataset_setup_runs`, worker `run_dataset_setup_item`) |
| Package integrity and, for external providers, malware scan + platform approval | Dataset catalogue `import_ready` and the governance store (`dataset_source_registrations`, `dataset_scan_records`, `dataset_review_decisions`) |
| Moodle-origin packages | Moodle submissions pipeline produces `moodle-<hex>` catalogue keys; a library version may reference one once governance approves it |
| Platform identity, audit | `require_platform_admin`, `platform_audit_events`; tenant audit via `toolkit.audit` |
| Update of an already imported course | Existing Dataset Setup "update copy" (Option A: a separate draft copy; the original course is never modified) |

## 3. Database design (migration `alembic/proposed/0025_course_library.py`, revises 0024)
Platform-owned (RLS: tenants may SELECT published data only; INSERT/UPDATE only while `app_is_platform()`; no DELETE grant):
- `library_providers (id, key UNIQUE, name, provider_type, status active|suspended, website, attribution_text, notes, created_by)`
- `library_courses (id, slug UNIQUE, provider_id FK, title, summary, description, subject, category, language, level, course_type, tags[], owner_attribution, status draft|published|unpublished|archived, published_at)`
- `library_course_versions (id, course_id FK, version_label UNIQUE per course, dataset_key, package_sha256, status draft|published|superseded|withdrawn, release_notes, structure_summary jsonb, published_at)`; partial unique index: one published version per course; unique `(dataset_key, package_sha256)`.
- `library_licence_evidence (seq, id, course_id FK, licence_name, licence_url, rights_holder, evidence_reference, redistribution_allowed, commercial_use_allowed, modification_allowed, attribution_required, usage_restrictions, valid_from, valid_until, recorded_by, recorded_at)`; APPEND-ONLY (trigger refuses UPDATE/DELETE/TRUNCATE; there is no UPDATE policy). The newest row per course is effective.
Tenant-owned (forced RLS `tenant_id = app_tenant_id()`, SELECT/INSERT/UPDATE for `lms_app`):
- `library_selections (id, tenant_id, course_id, version_id, dataset_key, status selected|import_requested|withdrawn, update_decision none|pending|accepted|deferred|declined, update_version_id, decided_by/at, selected_by)`; `UNIQUE (tenant_id, course_id)`.
Not new: import status, history, failures and retries live in `dataset_setup_items` / `dataset_setup_runs` (already tenant-scoped, already tested).

Visibility enforced in the database: institutions can read only published courses, the published/superseded versions of published courses, active providers, and licence rows of published courses. Drafts, unpublished and archived entries are invisible to them.

Relationships: provider 1-N course; course 1-N version; course 1-N licence evidence; tenant 1-N selection (one per course); selection -> version; selection's import = `dataset_setup_items` row with the same `dataset_key`.

## 4. Provider ingestion design
Adding a provider never needs a schema change:
1. Platform admin adds the provider (type, attribution text, notes).
2. Content arrives as an import-ready package in the dataset catalogue. Native/AgnoHire packages are pinned; external ones (Moodle backups, SWAYAM exports, partner content) must pass the existing governance path (registration, server malware scan, platform review bound to the package SHA-256).
3. Platform admin creates the catalogue entry, records licence evidence, registers a release bound to `dataset_key` + SHA-256, publishes the release, then the entry.
A package a provider's website offers publicly is NOT treated as licensed: evidence must be recorded per course, including commercial-redistribution and modification permissions. Anything not evidenced cannot be published (code `LICENCE_EVIDENCE_MISSING` / `LICENCE_REDISTRIBUTION_NOT_ALLOWED` / `LICENCE_EXPIRED`).
**Not built:** automated connectors that fetch from SWAYAM or other websites (rights and APIs must be agreed per provider first), SWAYAM-specific converters, bulk catalogue import.

## 5. Licensing design
Recorded per course: licence name/URL, rights holder, evidence reference (document id, contract or e-mail reference), redistribution, commercial use, modification, attribution requirement, restrictions, validity window. Checked when a release is published, when the entry is published, and again when each institution imports. Attribution text and licence terms are shown to institutions in the course details. Rights withdrawal: add an evidence row with redistribution not allowed; new imports stop at once; copies already imported are not altered silently (the platform decides separately, as with Moodle revocation).

## 6. APIs
Platform (`/api/v1/platform/library`, platform admin only): `GET|POST /providers`, `PATCH /providers/{id}`, `GET|POST /courses`, `GET|PATCH /courses/{id}`, `POST /courses/{id}/licence`, `POST /courses/{id}/versions`, `POST /courses/{id}/versions/{vid}/publish|withdraw`, `POST /courses/{id}/publish|unpublish|archive`, `GET /courses/{id}/adoption`. Writes are audited in `platform_audit_events`.
Institution (`/api/v1/library`, `course.create` to browse; `course.content.manage` additionally to change anything): `GET /facets`, `GET /courses` (search; subject, language, level, provider, type, imported filters; paging), `GET /courses/{id}` (details, licence, structure preview), `POST|DELETE /courses/{id}/select`, `POST /courses/{id}/import` (also the retry), `POST /courses/{id}/update-decision`, `GET /imports`. Until 0025 exists the tenant API answers 503 `LIBRARY_NOT_READY`.
Behaviour notes: browsing and selecting import nothing; an import enables "Default dataset" mode for the institution if it was not on (audited `lms.dataset_setup.configured`, and flagged in the import audit row); a completed import cannot be repeated (`ALREADY_IMPORTED`); everything created is a DRAFT; nothing publishes automatically.

## 7. UI
Institution: Institution → Administration → **Course library** (`/app/institution/course-library`): search and filters, cards, details dialog (description, licence, structure preview, state), Select / Import / Retry / Remove selection, update decisions, Imported state. Platform: **Platform → Course library** (`/platform/library`): providers, new entries, licence evidence, releases, publish/unpublish/archive, adoption per institution.

## 8. Migration and rollback plan (nothing applied to live)
Before any approved live migration: take and verify a dump (restore test), run `infra/ops/rehearse-migration-0024.sh`-style rehearsal adapted to 0025 on the restored copy, review the file hash, then copy `0025` into `alembic/versions/` and `alembic upgrade head`. **Do not copy it earlier: the live backend runs `alembic upgrade head` at start-up and would apply it.** Rollback: restore the verified dump; `alembic downgrade 0024` is safe only while the four library tables hold no wanted data (it drops them and does not touch imported courses). Deploy order: migration, backend + worker recreation, frontend, then platform admin seeds providers and entries.

## 9. Implementation status
| Item | Status |
|---|---|
| Migration 0025 (proposed file) | IMPLEMENTED; applied to the test and throwaway rig databases only; NOT applied to live |
| Backend (platform + institution APIs, gates, audit) | IMPLEMENTED, TESTED |
| Frontend (institution Library page, Platform Library page, nav, routes) | IMPLEMENTED, TESTED (rig browser) |
| Tenant isolation / RLS / authorization tests | TESTED (6 integration tests + golden isolation suite + 4 browser tests) |
| Deployed to live | NOT DEPLOYED |
| Real provider content, licences, SWAYAM or other external ingestion | NOT STARTED; needs written licence evidence per course |
| Update application (accepting a newer release) | Decision recorded; the import of the newer release uses the existing Dataset Setup update flow (not yet one-click from the library) |
| Library history for an unpublished course | Selections of unpublished courses disappear from the library list (the import history stays in Dataset Setup); a "retired courses" view is not built |
| Bulk catalogue management, SWAYAM connector, pricing/entitlements | NOT BUILT |
| Production readiness | NOT CLAIMED |
