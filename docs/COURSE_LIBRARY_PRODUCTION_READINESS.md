# Centralized Course Library: production deployment readiness

Date: 12 December 2026 · Status: **PREPARED, NOT DEPLOYED, AWAITING OWNER APPROVAL.** Nothing in this document has been executed against the live database or live configuration. Production readiness is NOT claimed; it can only be claimed after the live evidence in sections 8 and 9 exists.

## 1. Pre-deployment inspection (facts verified 12 Dec 2026)
| Check | Result |
|---|---|
| Live database revision | `0024`; library tables absent |
| Proposed migration | `backend/alembic/proposed/0025_course_library.py`, `revision 0025`, `down_revision 0024`, SHA-256 `a2f290ee2d84de8467516159388002f584b9b5b8f036f293c26c30ce264f07a5` |
| 0025 present in `alembic/versions`? | **No** (0 files). Alembic is configured with `script_location = alembic` and no `version_locations`, so the `proposed/` folder is never scanned |
| What would run it | Only `alembic upgrade head` (the backend start-up command, `docker-compose.yml` line 148 and `docker-compose.prod.yml` line 139, and manual runs) AFTER a copy of the file exists in `alembic/versions`. Therefore 0025 cannot run before the file is moved; that step is gated by section 3 |
| Compatibility with Dataset Setup | 0025 adds tables only; it does not alter `dataset_setup*`, `content_imports`, `courses` or any existing table. The library import calls the existing Dataset Setup functions unchanged (`schedule_default_courses`, `save_config`) |
| Library code already on the live host | The development compose mounts the source, so the library routes and screens are already served by the live stack. Until 0025 is applied the institution API answers 503 `LIBRARY_NOT_READY` and the platform API fails on the missing tables; the "Course library" menu entries exist but show an error. This is safe (no data path) and is the expected state before approval. Verify in step 3 of section 3 |
| Moodle | Unaffected; `MOODLE_UPLOAD_MODE` stays `disabled` |

## 2. Migration safety review (every object in 0025)
| Object | Review |
|---|---|
| `library_providers` | key unique and pattern-checked; type and status CHECKs; `created_by` FK to `platform_admins`; RLS SELECT: platform or `status='active'`; INSERT/UPDATE only `app_is_platform()`; grants SELECT/INSERT/UPDATE (no DELETE) |
| `library_courses` | slug unique; FK provider; CHECKs on status/course type; index `(status, subject, level, language)`; RLS SELECT: platform or `status='published'`; INSERT/UPDATE platform only |
| `library_course_versions` | unique `(course_id, version_label)`; partial unique index: one published per course; unique `(dataset_key, package_sha256)` (a package belongs to one release; intentional); sha format CHECK; published requires `published_at`; RLS SELECT: platform or (published/superseded AND course published) |
| `library_licence_evidence` | append-only: trigger refuses UPDATE/DELETE/TRUNCATE; no UPDATE policy or grant; SELECT for platform or published courses; INSERT platform only |
| `library_selections` | the only tenant table: `tenant_id` FK, `UNIQUE (tenant_id, id)`, `UNIQUE (tenant_id, course_id)`, forced RLS `tenant_id = app_tenant_id()` both USING and WITH CHECK, grants SELECT/INSERT/UPDATE |
| Triggers | `updated_at` triggers on four mutable tables (uses existing `set_updated_at()`); append-only trigger function is the existing `dataset_governance_append_only()` from 0022 (dependency verified present in live) |
| Dependencies | needs `platform_admins`, `tenants`, `app_is_platform()`, `app_tenant_id()`, `set_updated_at()`, `dataset_governance_append_only()`: all exist at 0024 |

**Rehearsal on a restored copy of live (new, 12 Dec 2026):** `infra/ops/rehearse-migration-0025.sh` against a fresh live dump `C:/Users/AST/lms-db-backups/rehearsal-0025-20261212-161645/db.dump` (SHA-256 `d0084b9fdf62ba0ea9fce785e834093228f9009d0ec8571ceccc9c3485c0dccc`, output saved beside it in `rehearsal-output.txt`): all checks PASS: restore; copy at 0024; upgrade to 0025; the row counts of all 71 existing tables unchanged; ENABLE+FORCE RLS on all five tables; lms_app grants exactly as designed with no DELETE anywhere; a tenant sees the published course but not the draft; same-tenant selection accepted; cross-tenant selection and a global-table insert refused by RLS; DELETE refused; tenant cannot update the catalogue or the licence evidence; other tenant and unbound sessions see 0 selections; evidence is append-only; downgrade removes only the library tables and leaves existing data identical; re-upgrade works. The scratch database was dropped; live was not touched.
**Application tests (12 Dec 2026, isolated databases):** library backend 6/6, dataset setup/selection/catalogue 28/28, golden tenant isolation + authorization + route markers + RLS 50/50, rig browser 4/4, frontend node 41/41, `tsc` clean.

**Risks and mitigations**
| Risk | Assessment / mitigation |
|---|---|
| Data loss on upgrade | None: additive, no existing object altered (row counts verified identical) |
| Data loss on rollback | `downgrade` drops the library tables, including any catalogue entries, licence evidence and institution selections created after deployment. Acceptable only before real use; afterwards roll back by restoring the verified dump instead |
| Old code + new schema or new code + old schema | New code on the old schema answers 503 (current state); old code ignores the new tables. No ordering hazard |
| A package registered under one entry cannot be reused for another | Intentional; documented for seeding |
| Selecting/importing turns on Default dataset mode for the institution | Audited; documented in the UI text and UAT |
| Unpublished course disappears from an institution's library list | Known limitation; import history remains in Dataset Setup |
| Lock/outage | `CREATE TABLE` only; sub-second; no table rewrite. Run in a quiet period anyway |
| Accidental early execution | Prevented: file stays in `proposed/` until approval |

## 3. Production procedure (PowerShell). DO NOT RUN until approval (section 10)
Run from `C:\LMS-AH-New`. Each step lists the expected result; stop and report on any deviation. Container names are those of the current host.

**Step 0: confirm the starting state**
```powershell
docker exec agnohire-lms-postgres-1 psql -U postgres -d lms -Atc "select version_num from alembic_version; select coalesce(to_regclass('public.library_courses')::text,'absent')"
(Get-ChildItem backend\alembic\versions -Filter '0025*').Count
git branch --show-current
```
Expected: `0024`, `absent`, `0`, and the backup branch name.

**Step 1: backup and verify (section 4)**
```powershell
$ts = Get-Date -Format 'yyyyMMdd-HHmmss'; $dir = "C:\Users\AST\lms-db-backups\pre0025-live-$ts"; New-Item -ItemType Directory $dir | Out-Null
cmd /c "docker exec agnohire-lms-postgres-1 pg_dump -U postgres -d lms -Fc > `"$dir\db.dump`""
cmd /c "docker exec agnohire-lms-postgres-1 pg_dumpall -U postgres --globals-only > `"$dir\globals.sql`""
Get-FileHash "$dir\db.dump","$dir\globals.sql" -Algorithm SHA256 | Tee-Object "$dir\SHA256SUMS.txt"
cmd /c "docker exec -i agnohire-lms-postgres-1 pg_restore -U postgres --list < `"$dir\db.dump`"" | Measure-Object -Line
```
Expected: two non-empty files with recorded hashes; the restore listing has several hundred entries (921 at 0024).

**Step 2: rehearse 0025 on a restored copy of THIS backup (Git Bash)**
```powershell
& 'C:\Program Files\Git\bin\bash.exe' -c "cd /c/LMS-AH-New && bash infra/ops/rehearse-migration-0025.sh '$($dir -replace '\\','/')/db.dump'"
```
Expected: every line `PASS` and the final line `REHEARSAL OK: migration 0025 is safe on a copy of this database. Live was not touched.` Any `FAIL`: stop.

**Step 3: confirm the file is the reviewed one, then approve-gated move**
```powershell
(Get-FileHash backend\alembic\proposed\0025_course_library.py -Algorithm SHA256).Hash
```
Expected: `A2F290EE2D84DE8467516159388002F584B9B5B8F036F293C26C30CE264F07A5` (if the file was changed after this review, re-review and re-rehearse).
```powershell
Copy-Item backend\alembic\proposed\0025_course_library.py backend\alembic\versions\0025_course_library.py   # copy, never move: proposed/ keeps the reviewed original
docker compose exec -T backend alembic upgrade head
```
Expected: log line `Running upgrade 0024 -> 0025`, exit code 0.

**Step 4: verify the live database**
```powershell
docker exec agnohire-lms-postgres-1 psql -U postgres -d lms -Atc "select version_num from alembic_version; select count(*) from pg_class where relname like 'library_%' and relkind='r' and relrowsecurity and relforcerowsecurity; select string_agg(table_name||':'||privilege_type, ',' order by 1) from information_schema.role_table_grants where grantee='lms_app' and table_name like 'library_%'; select (select count(*) from library_courses)+(select count(*) from library_selections)+(select count(*) from library_providers)"
```
Expected: `0025`; `5`; grants list with no DELETE; `0` rows. Then compare row counts of the pre-existing tables with the pre-migration counts (use the same count query as the 0024 round; only the five new tables may differ).

**Step 5: redeploy application services (controlled recreation, no volumes touched)**
```powershell
docker compose up -d --no-deps backend worker
docker compose ps
Invoke-WebRequest http://127.0.0.1:8000/api/v1/health -UseBasicParsing | Select-Object StatusCode
```
Expected: backend and worker `Up`, health `200`. For a production build of the frontend use `docker compose -f docker-compose.yml -f docker-compose.prod.yml build frontend` then `up -d --no-deps frontend` (only if production serves the built image).

**Step 6: smoke checks (read-only)**: the institution API answers 200 with an empty list (an Institution Admin signed in), the platform page `/platform/library` shows "No catalogue entries", `MOODLE_UPLOAD_MODE` is still `disabled`.

## 4. Backup verification procedure and checklist
- [ ] Dump taken as the `postgres` superuser with `pg_dump -Fc` (the owner role fails under forced RLS) plus `pg_dumpall --globals-only`.
- [ ] SHA-256 of both files recorded in `SHA256SUMS.txt` and in the deployment log.
- [ ] `pg_restore --list` succeeds (non-empty, several hundred entries).
- [ ] Restore test: the rehearsal script restores the dump into a scratch database and compares row counts (this is the restorability proof; do not skip it).
- [ ] The `lms_files` volume (uploaded files) is unaffected by this migration; confirm it still exists (`docker volume ls`), do not copy or delete it.
- [ ] `.env` (Fernet and JWT keys) saved separately; the dump does not contain them.
- [ ] Older backups untouched; free disk space checked.
**Rollback (choose by situation)**
1. Before any library data exists (checked by Step 4's zero-row query): `docker compose exec -T backend alembic downgrade 0024`, then remove ONLY the copy `backend\alembic\versions\0025_course_library.py` (the `proposed/` original stays), then `docker compose up -d --no-deps backend worker`. Expected: revision 0024, library tables gone, other data identical (the rehearsal proves this on a copy).
2. After library data exists, or if integrity is in doubt: stop `backend` and `worker`; restore `db.dump` into a NEW database, verify revision 0024 and the row counts, then swap by an approved procedure; never overwrite the live database in place without a second verified copy. Restore uses `pg_restore -U postgres -d <new db> --exit-on-error` and, if `--no-owner` was used, re-assigning objects to `lms_owner`.
3. Application-only problem: recreate backend/worker from the previous configuration; the schema is harmless to old code.

## 5. Platform Admin seeding checklist (no provider, licence or content is invented here)
Every item needs a real, named source supplied by the owner. Do nothing from this list for a provider without the written evidence.
For each PROVIDER
- [ ] Legal name, type (`agnohire` / `moodle_backup` / `swayam` / `partner` / `other`), attribution text required by the provider, contact and website recorded.
- [ ] Written agreement or terms in the owner's records that allow AgnoHire to host and redistribute to institutions.
For each COURSE ENTRY
- [ ] The package already exists in the dataset catalogue and shows `import_ready`; for external packages the platform scan and approval (governance) are complete.
- [ ] Digest check: the SHA-256 typed into the release equals the package's `.sha256` sidecar and the value shown by the catalogue. The system refuses a mismatch (`PACKAGE_DIGEST_MISMATCH`).
- [ ] Licence evidence recorded: licence name and URL, rights holder, **evidence reference** (contract/email/document id that exists in the owner's files), redistribution, commercial use, modification, attribution, restrictions and validity dates. Redistribution must be explicitly "allowed"; "unknown" is not allowed: do not record it as allowed.
- [ ] Metadata complete: title, summary, subject, level, language, type, tags, owner attribution.
- [ ] Release registered (draft), then published; entry published only after the release. A second reviewer confirms licence evidence against the document before publication.
- [ ] After publication: open the institution view with a test institution account and check the licence text and structure preview; confirm nothing is imported by browsing.
Forbidden: publishing any entry whose rights are not evidenced; relying on a public website as proof of licence; importing third-party content "temporarily".

## 6. Live UAT checklist (run by named testers after deployment; each item PASS / FAIL / BLOCKED with evidence)
Automated equivalents already pass in isolated environments (backend `test_course_library.py`, browser `library-ui.spec.ts`); the live run must repeat them manually or with the same specs against a designated test institution.
| ID | Scenario | Expected |
|---|---|---|
| L1 | Platform Admin adds a provider and an entry (draft) | Entry visible in the platform list only; institutions see nothing |
| L2 | Publish a release with no licence evidence | Refused `LICENCE_EVIDENCE_MISSING` |
| L3 | Record evidence with redistribution not allowed, try to publish | Refused `LICENCE_REDISTRIBUTION_NOT_ALLOWED` |
| L4 | Register a release with a wrong digest or unknown package | Refused `PACKAGE_DIGEST_MISMATCH` / `PACKAGE_NOT_IN_CATALOGUE` |
| L5 | Valid evidence, publish release then entry | Entry appears for institutions |
| L6 | Institution browses, searches, filters by subject/language/level/provider/type | Correct results; paging works; empty state when nothing matches |
| L7 | Institution opens details | Licence terms, attribution, structure preview shown; no import yet |
| L8 | Select, then import | Draft course created in that institution only; state "Imported (draft course)"; nothing published; Dataset Setup history shows the run |
| L9 | Import again | Refused `ALREADY_IMPORTED`; no duplicate course |
| L10 | Failed import then retry | Failure shown with code; retry reuses the same package, no duplicate |
| L11 | Second institution | Sees the same catalogue, "Not selected", none of the first institution's course or selection; its own import creates its own separate course |
| L12 | Withdraw licence (new evidence row, redistribution no) | New imports refused; existing copies unchanged |
| L13 | Unpublish the entry | Disappears for institutions; existing imported courses remain; archive is permanent |
| L14 | Publish release 2.0 | Institution that imported 1.0 sees "Update available"; decision recorded; newer release imported only as a separate draft copy via Dataset Setup |
| L15 | Authorization | Institution token refused on `/api/v1/platform/library` (401); student refused on `/api/v1/library` (403) |
| L16 | Audit | Platform audit shows provider/course/licence/release/publish events; institution audit shows select/import/decision events |
| L17 | Regression | Native dataset catalogue and Dataset Setup behave as before; Moodle section still shows "Uploads closed" |
Evidence: screenshots and result log under `e2e/evidence-library-live/` (new folder); never overwrite earlier evidence.

## 7. What is not covered
Real provider content and licences, SWAYAM or other automated connectors, one-click accepting of a release update, a retired-courses view, bulk catalogue management. None are claimed.

## 8. Evidence required before readiness can be claimed
Step 4 verification output, deployment log with hashes, completed UAT table L1-L17, owner sign-off, and the first licensed entry's evidence record.

## 9. Current classification
**PREPARED: NOT DEPLOYED.** Evidence to date: isolated-database tests, a rehearsal on a copy of live data, and rig browser tests. No live library evidence exists.

## 10. Owner approvals required (exact)
1. **Deployment approval (single sentence needed to proceed):** "I authorize applying migration 0025 (`0025_course_library.py`, SHA-256 `a2f290ee…07a5`) to the live database `lms` after the backup in Step 1 is verified, and redeploying the backend, worker and frontend." Without this, nothing is executed.
2. Approval of a maintenance window (short; no table rewrite).
3. Named provider(s) and the written agreement for each (needed before seeding, not before the migration).
4. Named person(s) allowed to publish globally (platform admins; no new accounts are created by engineering).
5. Designated test institution for L1-L17.
6. Written licence evidence for the first course to publish.
7. Sign-off that the Default-dataset side effect of the first import is acceptable (or a request to change it).

## 11. DEPLOYMENT RECORD (12 Dec 2026): migration 0025 applied to live
Authorization: the project owner's written approval sentence of section 10 item 1 (chat, 12 Dec 2026). Only that approval was used; no provider, licence or catalogue entry was created, and no Moodle setting changed.

| Step | Result |
|---|---|
| Start state | revision 0024, library tables absent, no 0025 in `versions/`, file hash matched `a2f290ee...07a5` |
| Backup | `C:/Users/AST/lms-db-backups/pre0025-live-20261212-162506/`: db.dump SHA-256 `46166a89c385f6d567c956875c68f081895bfec62483a3a484774b786761bb2b`, globals.sql SHA-256 `2b5107a287f6e58cad7194f0357076f6eb390afd0f76f92e8da8d9d56d713550`, 935 restore entries, row counts before and after |
| Rehearsal on THIS backup | all checks PASS, `REHEARSAL OK` (`rehearsal-output.txt` beside the dump) |
| Applied | file copied (original kept in `proposed/`), `alembic upgrade head`; live revision **0025** |
| Live verification | 5 library tables with ENABLE + FORCE RLS; `lms_app` grants as designed, no DELETE; 0 library rows; row counts of all pre-existing tables identical (the diff shows only the five new tables) |
| Redeploy | backend and worker recreated (`up -d --no-deps`), API health 200. The `frontend` container could not start: host port 5173 is already held by an existing host Node dev server (not started by this work, not stopped). That server serves the same mounted source, so the library screens are live through it |
| Moodle | `MOODLE_UPLOAD_MODE=disabled`, D6 reference empty (re-checked) |
| Live smoke (existing demo Institution Admin; the login wrote a session row, as any login does) | Course library opens with the empty state; Dataset setup still shows "Uploads closed"; no page errors or 5xx: 1 passed, evidence `e2e/evidence-library-live/` |
| Live API authorization | institution `GET /api/v1/library/courses` returns 200 with an empty list; the platform library API returns 401 with no token and 401 with the institution token |
| Not verified live | Platform Admin Course library page (no platform credentials available); UAT L1-L17 (need a licensed course and owner-named testers) |

**Classification:** library DEPLOYED, EMPTY, NOT UAT-VERIFIED. Not production ready: no provider, licence or course exists and live UAT has not been run. Next approvals: a named provider and written licence evidence for the first course, named publishers, a designated test institution (section 10 items 3-6).
