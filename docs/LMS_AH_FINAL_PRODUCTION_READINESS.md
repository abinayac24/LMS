# LMS-AH: final production readiness (Moodle integration, Dataset Setup, storage)

Date: 10 Dec 2026. Branch `backup/lms-ah-complete-2026-12-09` (all work uncommitted; nothing committed or pushed).
**This document does not claim production readiness.** Several owner authorizations and real-world validations are outstanding (section 13). Status labels used throughout:

* **IMPLEMENTED**: code/config exists in the working tree.
* **TESTED**: an automated test covers it (synthetic data, throwaway databases).
* **VERIFIED ON LIVE**: observed on the running dev "live" stack (database `lms`, containers `agnohire-lms-*`), read-only unless stated.
* **PENDING AUTHORIZATION**: ready, but needs a named owner's decision.
* **NOT STARTED**: not built, with the reason.

## 1. Implemented features

| Feature | Status |
|---|---|
| Moodle `.mbz` upload pipeline (quarantine, hardened extraction, clamd scan, converter in the worker, package validation) | IMPLEMENTED, TESTED |
| Platform Moodle Review (list, evidence, scan, approve, reject, revoke, history) through the existing governance store | IMPLEMENTED, TESTED |
| Tenant-scoped governed import as a Draft course (re-hash, re-validate, re-scan; duplicate protection; retry) | IMPLEMENTED, TESTED |
| Institution Admin Dataset Setup redesign + always-visible Moodle section (status, workflow, history, 503/D6 explanations) | IMPLEMENTED, TESTED |
| Per-item Retry in the import history | IMPLEMENTED, TESTED |
| S3-compatible object storage adapter (new, section 3) | IMPLEMENTED, TESTED (mock S3), NOT run against a real bucket |
| Production compose wiring for Moodle and storage (section 2) | IMPLEMENTED, config rendered and checked; NOT deployed |
| Live database migration 0024 | PENDING AUTHORIZATION (rehearsed, section 4) |
| D6 retention/access/deletion policy | PENDING AUTHORIZATION (proposal in Appendix A); deletion mechanism NOT STARTED (needs D6 and a migration) |
| Finer reviewer permissions (separate from "any platform admin") | NOT STARTED (needs a migration and an owner decision, Appendix B) |
| Real-backup validation, formal UAT | NOT STARTED (need authorization; procedures in Appendices C and D) |

## 2. Production configuration changes

`docker-compose.yml` and `docker-compose.prod.yml` (both rendered with `docker compose config`):

* Backend and worker now share `MOODLE_UPLOAD_MODE` (default `disabled`), `MOODLE_D6_APPROVAL_REFERENCE` (empty), `MOODLE_UPLOAD_MAX_MB` (200) and `CONVERTER_TOOLS_DIR` (`/srv/datasets/tools`).
* Both workers mount `./datasets:/srv/datasets:ro` (the converter runs in the worker). Verified with a one-off container from the new worker definition: converter present and read-only, `moodle_convert --help` runs, the worker registers `process_moodle_submission` and `run_moodle_submission_import`.
* Production only: `STORAGE_BACKEND` is now `${STORAGE_BACKEND:-local}`, plus `STORAGE_S3_ENDPOINT/BUCKET/REGION/ACCESS_KEY/SECRET_KEY/PATH_STYLE/SSE`. No credential has a default; keys must come from the host environment or a secret store.
* Setting a variable cannot open uploads: the server refuses `enabled` without a D6 reference, refuses `synthetic_test` outside development/test, and every Moodle route answers 503 until migration 0024 exists.
* Shared persistence: backend and worker mount the same `lms_files` volume (quarantine, packages). Temporary extraction folders are created per job and removed in a `finally`.
* ClamAV: own service and `clamav_db` volume, not published on a host port.
* **VERIFIED ON LIVE:** the running containers were NOT recreated, so the live worker still lacks the new mount. Recreate with `docker compose up -d --no-deps backend worker` at deployment.

## 3. Storage implementation (`backend/app/core/storage_s3.py`)

* S3-compatible adapter without an SDK: AWS Signature V4 using the standard library, requests via `httpx` (already a dependency): no new package, no image rebuild.
* Operations: put, get, delete, exists, size, put_stream (size-capped, SHA-256 while spooling), compose, iter_range. Local development keeps `LocalDiskStorage`; `STORAGE_BACKEND=s3` selects the adapter and an incomplete configuration raises (it never falls back to local disk).
* Integrity: every request is signed over the real payload SHA-256 (never `UNSIGNED-PAYLOAD`); stream and compose return the SHA-256 the callers already verify.
* Tenant scope: keys come from `tenant_key` (`tenants/<tenant>/...`); `..` and absolute keys are refused. Quarantined originals are only read through the API's authorised routes: there is no public or pre-signed URL anywhere in the adapter (test asserts it).
* Encryption: optional `STORAGE_S3_SSE` (`AES256` or `aws:kms`) sent and signed on every write. Bucket-level encryption, versioning, and a no-public-access policy are bucket settings the operator must apply (section 14).
* Credentials are `SecretStr`, never in `repr` or error text.
* Tests (`backend/tests/test_storage_s3.py`, 13 passed): AWS's published SigV4 example reproduced exactly; a fake S3 that re-verifies each signature and payload hash; round trip, stream, cap, > 8 MiB upload, compose, ranges, bad signature refused, retries, SSE header, key safety, addressing styles, configuration errors. ruff clean, mypy strict clean.
* Not done: a run against a real bucket or MinIO (no credentials exist; none were invented). Do this first in staging.
* Retention/deletion of originals and audit of deletions: NOT STARTED (needs D6 and a migration, because the table currently only allows `original_state = quarantined_pending_d6`).

## 4. Migration 0024 rehearsal (restored copy of live)

* Review: revises 0023; additive; composite tenant FK to `content_imports`; forced RLS with a tenant-only policy; `lms_app` SELECT/INSERT/UPDATE only (no DELETE); unique and check constraints; downgrade drops only the new table.
* Backup (contains tenant data, keep out of git): `C:\Users\AST\lms-db-backups\lms-pre0024-20261210-185423.dump`, 640 KB, SHA-256 `4019627253da746f2a5ec9ae7a19e5f7282e7a1aac3ce1aef3ce24ff22d13bdf`, `pg_restore --list` 921 entries.
* Restore to a new database: no errors, 70 tables, row counts identical to live.
* `alembic upgrade head` with 0024 in a temporary copy of the versions folder: 0023 to 0024; the 70 original tables unchanged; forced RLS true/true; one `tenant_isolation` policy; grants INSERT, SELECT, UPDATE.
* As `lms_app`: same-tenant insert accepted; cross-tenant insert refused by RLS; DELETE refused; other tenant and unbound sessions see 0 rows.
* `alembic downgrade 0023`: table gone, tenant data unchanged; re-upgrade works. Rehearsal database dropped afterwards.
* **VERIFIED ON LIVE (read-only):** revision `0023`; `moodle_submissions` absent. **Not applied: PENDING AUTHORIZATION.**

## 5. Security verification

TESTED (backend suite, synthetic): forced RLS on every tenant table (golden Tenant A/B suite and RLS tests); tenant isolation of submissions, imports and datasets; platform routes closed to institution accounts (401/403, also in the browser); upload refused while the D6 gate is closed (409); infected packages blocked (real clamd tests); changed package hash makes an approval stale; revoked/rejected packages cannot be imported and queued jobs re-check governance; duplicate protection (row lock, status machine, unique indexes); retry limit; originals never deleted or served; publishing separate (`course.publish`); imported courses always Draft with hidden lessons.

**VERIFIED ON LIVE (found and fixed during this work):** the live ClamAV daemon reported definitions 104 h old (threshold 72 h): `freshclam` had downloaded 28206 but clamd had started earlier and was never notified. A non-destructive `RELOAD` was sent; `check_scanner_health` then passed (version 28206, EICAR detected) in the backend and the worker. Freshclam checks once a day; the daemon notified correctly once its socket existed, but schedule `python -m app.scripts.check_scanner_health` (alert on non-zero exit) in production.

Not verified: behaviour against real Moodle backups; penetration testing; S3 bucket policy.

## 6. D6 readiness

Proposal and decisions to record: Appendix A. Mechanism in code: the gate (`disabled` / `enabled` + written reference), the quarantine state constraint, the no-delete rule, audit of upload/scan/decision. PENDING AUTHORIZATION: retention period, readers, deletion, encryption, incident handling, rights-holder rules. `MOODLE_D6_APPROVAL_REFERENCE` stays empty; real uploads stay disabled. No reference was invented.

## 7. Reviewer authority readiness

Appendix B. Verified on live (read-only): one active platform admin (`platformadmin@demo.edu`, a demo-named account) and one disabled system "native baseline" row. TESTED: platform identity is separate from tenant users (own table, audience and key; a tenant token never works on platform routes and vice versa); decisions record reviewer id and email snapshot with a mandatory reason, append-only; institutions cannot approve their own uploads (they have no platform access). Every platform admin is a reviewer (no finer permission): NOT STARTED, owner decision needed. No account was created or changed.

## 8. Backend test results

See section 17 (filled after the final run).

## 9. Frontend test results

Node tests 49 passed, 0 failed (`datasetStats`, `governance`, `moodle`, `moodleUpload`, `moodleReview`, `quarantine`). `tsc -b --noEmit` clean.

## 10. Browser evidence (synthetic rig, `e2e/`)

Moodle panel 12/12; closed-gate upload 1/1; synthetic upload 6/6; review workflow 5/5; Moodle section spec 4/4 with a submission and 6/6 in the live-like state (migration 0024 absent, uploads disabled, including the Platform Admin review page); Dataset Setup redesign 7/7 (desktop, tablet, mobile); Retry 4/4. Screenshots: `evidence-moodle-section-live/`, `evidence-moodle-section-full/`, `evidence-moodle-review-final2/`, `evidence-dataset-setup-final2/`, `evidence-dataset-retry/`, `evidence-moodle-upload-final/` (older runs kept). These are NOT screenshots of the live application: signing in to live would write session records into tenant data. A login on live can be done if authorised.

## 11. Worker verification

TESTED: the Moodle submission and import jobs run in the rig worker (conversion, scan, import) and in `test_moodle_*`. VERIFIED ON LIVE: worker container up, cron jobs running. Not on live: the new converter mount (needs recreate) and the 6 tests that require a running ARQ worker (skipped in the standard run).

## 12. Native dataset regression

TESTED: catalogue, selection, preview, default/manual/both modes, import progress, history, retry, duplicate protection, isolation (backend suites; browser panel test 9, redesign 7/7, retry 4/4). Existing live data untouched (counts compared during the rehearsal).

## 13. Remaining owner approvals (minimal checklist)

1. Database owner: authorize migration 0024 on live (window, fresh backup).
2. D6: retention, readers, deletion, encryption, incident process, plus the written reference.
3. Named platform reviewers (and whether finer permissions are needed).
4. Strict classification: `check_strict_readiness` on live says it would block nothing today (3 native packages pinned); decide whether to enable `DATASET_CLASSIFICATION_STRICT`.
5. Production storage: choose provider, create the bucket (private, encrypted, versioned), supply keys; run the adapter against it in staging.
6. A specific real backup, with written rights and privacy approval.
7. UAT approval, environment and sign-off roles.

## 14. Exact deployment commands (do not run before section 13 items 1-2 are in hand)

```
# 0. staging first. Backup (as postgres) and verify:
docker exec <postgres> pg_dump -U postgres -d lms -Fc -f /tmp/lms-<stamp>.dump
docker exec <postgres> pg_restore --list /tmp/lms-<stamp>.dump | wc -l
docker cp <postgres>:/tmp/lms-<stamp>.dump <safe-location>   # then record its SHA-256
# 1. migration: copy backend/alembic/proposed/0024_moodle_submissions.py to backend/alembic/versions/ (down_revision "0023"), then
docker compose up -d --no-deps backend          # start-up runs `alembic upgrade head`
docker exec <postgres> psql -U postgres -d lms -Atc "select version_num from alembic_version"   # expect 0024
# 2. load configuration (converter mount, Moodle variables) into BOTH services:
docker compose up -d --no-deps backend worker
# 3. verify: worker jobs, scanner, tenant API no longer 503
docker compose exec worker python -m app.scripts.check_scanner_health
# 4. ONLY after written D6 approval: set in the host environment (not in git)
#    MOODLE_UPLOAD_MODE=enabled  MOODLE_D6_APPROVAL_REFERENCE=<the written reference>
docker compose up -d --no-deps backend worker
# production: same with -f docker-compose.prod.yml; add STORAGE_BACKEND=s3 and the STORAGE_S3_* values from the secret store.
```

S3 bucket requirements: block all public access, default encryption (SSE-S3 or KMS), versioning, no pre-signed URL sharing, access limited to the application's key, lifecycle rules only as D6 specifies.

## 15. Rollback procedure

* Configuration only: set `MOODLE_UPLOAD_MODE=disabled` and recreate backend and worker (uploads close at once).
* Database: restore the verified dump into a fresh database and switch the connection after checking row counts; a downgrade to 0023 drops `moodle_submissions` and its history, so prefer restore if any real submission exists. Original files in storage are not removed by a migration.
* Storage: objects are never deleted by this work; the local volume and bucket versioning keep them.
* Never disable RLS or the scanner as part of a rollback.

## 16. Production activation checklist

- [ ] Section 13 approvals recorded with names, dates and references.
- [ ] Staging rehearsal of steps 0-4 passed; S3 adapter run against the real bucket in staging.
- [ ] Fresh verified backup of database and `lms_files`.
- [ ] Migration applied once and revision 0024 confirmed.
- [ ] Containers recreated; worker shows the converter and both Moodle jobs.
- [ ] `check_scanner_health` passes in backend and worker; definitions younger than 72 h; scheduled monitoring in place.
- [ ] Reviewer accounts created through the documented procedure; each can sign in; an institution account cannot.
- [ ] Synthetic end-to-end run on the activated environment (not a real backup).
- [ ] D6 reference set only after the written approval; first real backup follows Appendix C.
- [ ] Browser screenshots of both admin consoles on the activated environment.

## 17. Final regression results

* Backend, full suite with real-clamd tests switched on (`CLAMD_E2E=1`): **672 passed, 1 failed, 7 skipped** (35 min). The one failure was `test_storage.py::test_backend_selection`, which asserted the old "S3 adapter not built" behaviour that this work intentionally replaced; it now asserts that an incomplete S3 configuration raises and a complete one selects the S3 adapter. After the fix `test_storage.py` and `test_storage_s3.py` pass (16 passed). The full suite was NOT rerun after that one-test fix.
* Skips (7, environment-gated): 6 need a running ARQ worker (`test_dataset_worker_e2e`, `test_lms_import_worker_e2e`), 1 needs the `datasets/` folder next to the backend. The worker paths are exercised by the browser rig's real worker.
* Frontend: Node tests 49/49 and `tsc` clean at the last run (no frontend code changed after it; not rerun in the final pass).
* Browser, final pass on the throwaway rig: Moodle panel 12/12, closed gate 1/1, synthetic upload 6/6, review 5/5, Moodle section 4/4 (full) and 6/6 (live-like, migration 0024 absent), Dataset Setup redesign 7/7, Retry 4/4.
* Live, read-only: revision 0023 and no `moodle_submissions` table (checked before the final runs; no operation since touched the live database).

---

## 18. Live deployment and institution user activation round (11 Dec 2026)

Nothing here approves production. Status vocabulary: COMPLETE / VERIFIED / PENDING OWNER APPROVAL / PENDING EXTERNAL CONFIGURATION / NOT STARTED.

| # | Item | Status | Evidence |
|---|------|--------|----------|
| 1 | Deployment config (Moodle env vars, converter dir, S3 variables) in both compose files | VERIFIED | `docker compose config` (dev) and prod with dummy required vars; prod has no non-empty credential defaults (required secrets use `:?`, optional ones default to empty) |
| 2 | Worker has `./datasets:/srv/datasets:ro`, converter runs, Moodle jobs registered | VERIFIED | one-off container from the new definition; running containers were NOT recreated |
| 3 | Backup and restore | VERIFIED | `C:/Users/AST/lms-db-backups/rehearsal-20261211-1443/` db.dump SHA-256 `9f3940a7d49f2dc806e67ba304f8464cd8f481f24dcc5cc57b5f48f7b1c99906`; revision, row counts, policies/triggers/indexes and file hash MATCH |
| 4 | Migration 0024 rehearsal on a restored copy (`infra/ops/rehearse-migration-0024.sh`) | VERIFIED | upgrade, FORCE RLS, grants, same-tenant insert OK, cross-tenant refused, DELETE refused, downgrade, re-upgrade; live stays at 0023 |
| 5 | Migration 0024 on live | PENDING OWNER APPROVAL | not applied |
| 6 | S3 adapter (code, unit tests, fake-server tests) | COMPLETE | 16 storage tests pass |
| 7 | Real private bucket, encryption, retention, real-server S3 test | PENDING EXTERNAL CONFIGURATION | no bucket or credentials exist; MinIO images could not be pulled and a moto install was denied |
| 8 | D6 approval form (`docs/MOODLE_D6_APPROVAL_FORM.md`) | COMPLETE as a document; decision PENDING OWNER APPROVAL | no approval or reference invented; `MOODLE_UPLOAD_MODE` stays `disabled` |
| 9 | Reviewer procedure (Appendix B) and self-approval prevention | VERIFIED in tests; real reviewer assignment PENDING OWNER APPROVAL | live has only the demo-named `platformadmin@demo.edu`; no account created or changed on live |
| 10 | ClamAV health | VERIFIED after fix | definitions were 104 h old because clamd was never told about the downloaded update; `RELOAD` sent, version 28206, EICAR detected. Recommend scheduled `check_scanner_health` |
| 11 | Actual application, Institution Admin + Platform Admin UIs | VERIFIED on an isolated staging copy | `e2e/stage-live-copy.sh` (live dump restored into `lms_browser` + 0024 on the COPY, uploads disabled); `e2e/tests/staging-live-copy.spec.ts` 5/5. Live itself was not logged into (it would write session rows into tenant data) |
| 12 | Screenshots | COMPLETE | `e2e/evidence-staging-live-copy/` (7 images: Dataset Setup, Moodle section, courses, platform dashboard, Moodle review, institutions, mobile) |
| 13 | Staging Moodle acceptance with a real backup, formal UAT | NOT STARTED | needs D6 and written rights |
| 14 | Native dataset regression | VERIFIED | native catalogue renders on the copy; earlier suites unchanged (section 17) |
| 15 | Host reboot finding | NOTE | postgres/redis/mailpit have no restart policy and stayed down after a reboot; they were started with `docker start` (no recreation). Recommend `restart: unless-stopped` |

### Test results this round
- Frontend node tests: 41 passed, 0 failed, 0 skipped (lms folder); `tsc` clean.
- Staging-copy browser spec: 5 passed, 0 failed, 0 skipped.
- Migration rehearsal: all checks PASS. S3/storage tests: 16 passed.
- Last full backend run (section 17, before the S3 test fix): 672 passed, 1 failed (since fixed), 7 skipped. **The full backend suite and the earlier rig browser suites were not re-run in this round**; the fixed test and the S3 tests pass individually.

### Not production ready
Outstanding owner decisions: D6 (retention, readers, deletion), authorization to apply 0024 to live, real reviewer assignment, storage bucket and credentials, written rights for any real backup, UAT approval, strict-mode switch.

## 19. 60-minute handover verification (11 Dec 2026)

Executed in this round (actual results, not carried over):

| Check | Result |
|---|---|
| Branch / working tree | `backup/lms-ah-complete-2026-12-09`, 80 uncommitted paths preserved; no reset, clean, stash, commit or push |
| Live DB revision | `0023`; `moodle_submissions` absent (0024 NOT applied to live) |
| Services (live compose) | postgres healthy, redis healthy, mailpit healthy, backend up (`/api/v1/health` 200), worker up, frontend 5173 200, student portal 5174 200, ClamAV healthy, caddy up |
| Moodle upload gate | live backend has `MOODLE_UPLOAD_MODE` unset (= `disabled`), `MOODLE_D6_APPROVAL_REFERENCE` unset |
| Worker jobs | `process_moodle_submission`, `run_moodle_submission_import` registered in `WorkerSettings` |
| ClamAV | `check_scanner_health` PASS, `scanner_selftest` OK (clean file = clean, EICAR = infected; ClamAV 1.4.7, definitions 28206) |
| Backend run A (Moodle, platform review, S3, storage, golden tenant isolation) | 33 passed, 0 failed, 17 skipped (skips: converter folder not found because Git Bash rewrote `CONVERTER_TOOLS_DIR`; harness error, not a product skip) |
| Backend run B (`test_moodle_submissions.py` with `MSYS_NO_PATHCONV=1`) | 15 passed, 0 failed, 0 skipped |
| Frontend node tests | 41 passed, 0 failed, 0 skipped |
| `tsc -b --noEmit` | clean (rc 0) |
| Dev compose `config -q` | valid |
| Prod compose `config -q` | refuses to render without `ACME_EMAIL` (intended: no default for required values) |

NOT RUN this round: full backend suite (~35 min), rig browser suites, a new browser capture (existing evidence in `e2e/evidence-staging-live-copy/` from section 18 reused), real-server S3 test, real Moodle backup, UAT.

Findings, not changed (need owner/deploy decision): the running `lmsbr-*`/live worker containers were created before the compose change and therefore do not have the read-only `./datasets` mount or converter dir; they pick it up only when recreated during the authorized deployment. Postgres/redis/mailpit have no restart policy (recommend `restart: unless-stopped`).

Handover status: **HANDOVER READY — PRODUCTION ACTIVATION PENDING**. See `docs/LMS_AH_CLIENT_HANDOVER.md`.

### First authorized institution import procedure
1. Owner signs D6 form (`docs/MOODLE_D6_APPROVAL_FORM.md`) and records the reference. 2. Written rights for the specific backup. 3. Create private S3 bucket (no public access, encryption on), credentials in the secret store. 4. Verified backup, then `infra/ops/rehearse-migration-0024.sh` on a restored copy; owner authorizes 0024 on live; apply `alembic upgrade head` after copying 0024 from `alembic/proposed/`. 5. Set `MOODLE_UPLOAD_MODE=enabled` and `MOODLE_D6_APPROVAL_REFERENCE`, recreate backend and worker. 6. Owner designates platform reviewer (Appendix B). 7. Institution Admin uploads the `.mbz`; scan, convert, validate; reviewer approves; Institution Admin imports as a DRAFT; staff review; publish manually. Rollback: section 15.

## 20. FINAL UI ACCESSIBILITY AND CLIENT WALKTHROUGH (11 Dec 2026)

Verified in the running application on the **isolated staging copy** (live dump restored into the throwaway `lms_browser` database, migration 0024 applied to the COPY only, uploads disabled). The real live database was not logged into and no tenant data was modified.

**URLs (staging copy):** application `http://127.0.0.1:5183` (Vite `lmsbr-vite-demo`, tenant `demo`, API proxied to backend `:8100`). Live application: `http://127.0.0.1:5173` / `https://localhost` (the live backend does not yet have migration 0024, so its Moodle section reports the feature as not ready).

| | Path | Account role |
|---|---|---|
| Institution Admin | sign in at `/login` → sidebar **Institution → Administration → Dataset setup** (`/app/institution/dataset-setup`) → Moodle section (`#moodle-import`) sits above the Dataset catalogue | Institution Admin (needs `course.create`); staging account `admin@demo.edu` (existing demo account of the copy) |
| Platform Admin | sign in at `/platform/login` → sidebar **Platform → Moodle review** (`/platform/moodle-review`); also Quarantine and Platform audit | Platform Admin (platform identity, not a tenant role); staging uses the rig's throwaway `reviewer@rig.platform.test`. No reviewer exists or was created in live |

**Browser results (new, `e2e/tests/ui-walkthrough.spec.ts`, 5 passed / 0 failed / 0 skipped, plus `staging-live-copy.spec.ts` 5 passed earlier today):**
- Institution dashboard loads; Dataset setup reached through the sidebar; reload keeps the page and permissions.
- Moodle section above the catalogue, status "Uploads closed", D6 note shown, no file input, empty history.
- Native catalogue visible (3 datasets). On the copy all three are already "Imported (draft)", so there is no "Select for import" button to click; selection/preview could not be exercised in this browser session (see backend tests below and the earlier rig suites).
- Platform dashboard, Moodle review empty state ("No submissions"), Platform audit page load; an institution admin opening `/platform/moodle-review` is shown the platform sign-in page, not the review UI.
- Mobile 390 px: no horizontal overflow, reload keeps the page.
- No page errors, console errors, asset failures or 5xx responses. The only 4xx responses recorded are the expected `POST /auth/refresh` 401 before sign-in (one earlier run also logged a single unidentified 404 `Failed to load resource`, not reproduced in the final run).
- Not verified in a browser this round: review details / approve / reject / revoke controls (no submissions exist on the copy and none were created; verified earlier on the throwaway rig with synthetic data, `moodle-review.spec.ts` 5/5, not re-run).

**Screenshots:** `e2e/evidence-ui-walkthrough/` (01 dashboard, 01b sidebar, 02 Dataset setup after reload, 03 upload-disabled state, 04 D6 note, 05/05b native catalogue, 07 platform dashboard, 08 Moodle review empty, 09 platform audit, 10 institution user at platform URL, 11 mobile) and `e2e/evidence-staging-live-copy/` (7 earlier images). Logs: `console-and-network-problems.txt`, `http-4xx-responses.txt`, `native-selectable-count.txt`.

**API permission results:** an institution token is refused (401/403) by `/api/v1/platform/moodle-submissions` (browser spec, staging); backend tests for platform review authorization and tenant isolation pass (below).

**Newly executed this round:** ui-walkthrough 5/5; backend `test_dataset_selection`, `test_dataset_setup`, `test_dataset_catalog_api`, `test_dataset_history`, `test_moodle_platform_review`: 43 passed, 0 failed, 0 skipped (covers selection, preview, retry, duplicate protection, history, tenant isolation). **Executed earlier today (not re-run):** frontend node 41/41, `tsc` clean, backend Moodle/S3/storage/golden isolation 33 passed (+17 harness skips), `test_moodle_submissions` 15 passed, staging spec 5/5. **Not run:** rig browser suites for native selection/manual upload/retry UI, full backend suite.

**Remaining UI blockers:** none found; no UI code was changed. Not accessible by design until approvals exist: Moodle upload control (D6), real submissions and review actions (0024 on live, reviewer designation).

**Classification: UI VERIFIED — CLIENT WALKTHROUGH READY** for the walkthrough on the staging copy; the live instance cannot show the full Moodle section until the owner authorizes 0024.

## 21. LIVE DEPLOYMENT: migration 0024 applied (12 Dec 2026)

**Authorization:** the project owner instructed the coding agent in writing (chat, 12 Dec 2026) to apply 0024 and deploy; there is no separate database owner. This authorizes the migration and deployment ONLY. D6, written rights, reviewer designation and real uploads remain unapproved.

| Item | Result |
|---|---|
| Pre-check | branch `backup/lms-ah-complete-2026-12-09`, 83 uncommitted paths preserved; host had restarted (postgres/redis/mailpit down); restarted with `docker start` (no recreation) |
| Backup | `C:/Users/AST/lms-db-backups/pre0024-live-20261212-115538/` : `db.dump` (pg_dump -Fc, live `lms`, SHA-256 `8ebd56cb79e808e77c78558074cd9308e05bc5847b70dfc6bf94dea1858c8c33`), `globals.sql` (SHA-256 `c57fee8ca606fc640e2bd3ce8e9292a56fb5ca7799ad22696f03f9e2bde19296`), `SHA256SUMS.txt`, row counts before/after, rehearsal output. Older backups untouched |
| Backup verified | `pg_restore --list` 921 entries; restored into a scratch DB and full rehearsal on THIS dump: all 16 checks PASS (upgrade, row counts identical, ENABLE+FORCE RLS, one policy, INSERT/SELECT/UPDATE only, cross-tenant insert refused, DELETE refused, unbound sees 0, downgrade, re-upgrade); scratch dropped |
| Migration file | `0024_moodle_submissions.py` SHA-256 `77f713853347428f6a116c1b6ad4c97ac5a240d89a39f55431e797c9891df13c`, identical to the rehearsed file; upgrade path only creates the table, constraints, RLS policy and grants (the only DROP is in downgrade) |
| Applied | copied to `alembic/versions/` (the `proposed/` copy kept) and `alembic upgrade head` run in the backend container; live revision is now **0024** |
| Live verification | `moodle_submissions` exists, RLS enabled and FORCED, 1 policy, `lms_app` INSERT/SELECT/UPDATE only, 0 rows; composite/unique/check constraints and 5 indexes present; row counts of all other 69 tables identical to before (`diff` shows only the new table) |
| Rollback | restore `db.dump` (section 15). Do NOT `alembic downgrade` on live unless the table is empty and the owner decides; the table currently holds 0 rows |

**Deployment:** `docker compose up -d --no-deps backend worker` (controlled recreation; no volume touched). Worker recreated 12 Dec 06:27 UTC. Verified: API health 200; worker registers `process_moodle_submission` and `run_moodle_submission_import`; converter folder mounted read-only at `/srv/datasets/tools` and importable; ClamAV health and self-test PASS; Redis ping OK; PostgreSQL OK; frontend 5173 and student portal 5174 up. Storage is local disk (`STORAGE_BACKEND` unset, `lms_files` volume); **no S3 bucket or credentials configured** (`S3_BUCKET` empty). `MOODLE_UPLOAD_MODE=disabled`, `MOODLE_D6_APPROVAL_REFERENCE` empty in both services.

**Live UI (12 Dec 2026, against the live app `http://127.0.0.1:5173` → backend :8000, tenant `demo`):** signed in as the demo tenant's existing Institution Admin account (this wrote a session row to that tenant, as any login does; no other data changed). Sidebar Institution → Administration → Dataset setup opens; Moodle section above the native catalogue; "Uploads closed"; D6 note; no file input; native catalogue and reload work; mobile 390 px fits; no console/asset/5xx errors. Screenshots: `e2e/evidence-live-production/`. The tenant API `GET /api/v1/moodle-submissions` now answers 200 with an empty list (before 0024 it answered 503).
**Platform Admin on live: NOT verified in a browser.** Two platform admin identities exist in live; their credentials are not available to the agent and none were created or reset (the rig reviewer is staging-only). Verified without credentials: `/platform/login` serves (200); `/api/v1/platform/moodle-submissions` returns 401 with no token and 401 with the live Institution Admin token. The Platform → Moodle review page was last verified on the staging copy (section 20).

**Tests (newly executed 12 Dec 2026, after the live migration):**
- Backend (lms_test): Moodle submissions, platform review, S3, storage, golden tenant isolation (RLS), dataset selection/setup/catalogue/history: **86 passed, 0 failed, 0 skipped**.
- Frontend node tests: 41 passed, 0 failed, 0 skipped. `tsc`: clean.
- Live browser (`ui-walkthrough` tests 1, 2, 4, 5): 4 passed, 0 failed, 0 skipped.
- NOT run: platform review browser test on live, rig browser suites, full backend suite.

**Classification: PRODUCTION DEPLOYED — MOODLE UPLOADS DISABLED** (Platform Admin live UI unverified; see above). Not real-import ready.

**Remaining before any real import:** D6 written decision and reference; written rights for the specific backup; S3 bucket (private, encrypted) + credentials and a real-server test; platform reviewer designated and a live Platform Admin walkthrough; UAT; recommend `restart: unless-stopped` for postgres/redis/mailpit (host restarted twice and left them down).

## 22. Live Platform Admin Moodle verification: BLOCKED (12 Dec 2026)

**Result: BLOCKED — no authorized Platform Admin credentials were provided.** Two platform admin identities exist in the live database. No credentials were supplied in the request, none were created, reset or modified, and authentication was not bypassed. The staging reviewer (`reviewer@rig.platform.test`) does not exist in live and was not tried against live (an attempt to run a script that would have done so was blocked and not retried).

| Check | Result |
|---|---|
| `/platform/login` served by the live app | PASS (HTTP 200) |
| Live `/platform/moodle-review` listing, review, approve, reject, revoke, audit visibility | **BLOCKED** (needs a platform sign-in) |
| Platform API without a token (`moodle-submissions`, `dataset-governance`, review detail, decision POST) | PASS: 401 |
| Same endpoints with the live Institution Admin token (`admin@demo.edu`, tenant `demo`) | PASS: 401 (refused); `quarantines` path answers 404 without a token or with an institution token |
| Platform sign-in using Institution Admin credentials | PASS: 401 |

Earlier evidence (staging copy, not live): Moodle review page, empty state and audit pages, section 20; full review workflow with synthetic data on the throwaway rig (`moodle-review.spec.ts`, 5/5, earlier round). No screenshots of the live Platform Admin were captured. Live data was not changed by this check (read-only requests and one tenant login).

**Required to complete:** the owner provides an existing Platform Admin credential through a secure channel (or performs the sign-in themselves) for a walkthrough of Platform → Moodle review on live. With 0 live submissions, listing and empty state can be verified; review/approve/reject/revoke/audit need a submission, which cannot exist until D6 and rights approvals allow an upload. Those controls remain verified only on the rig.

## 23. Centralized Course Library foundation (12 Dec 2026): separate workstream, NOT deployed

Implemented and tested in isolated databases only; migration 0025 (`alembic/proposed/0025_course_library.py`) is NOT applied to live and is deliberately kept out of `alembic/versions` (the live backend would apply it at start-up). Live revision remains 0024. Architecture, data design, provider and licensing design, rollback plan: `docs/COURSE_LIBRARY_ARCHITECTURE.md`. Test results are recorded there and in the final report of this round. Production readiness is not claimed; Moodle gates are unchanged.

## Appendix A: D6 proposal (for the owner to approve, amend or reject; nothing here is approved)

| Decision | Proposed default | Why |
|---|---|---|
| Retention of the original `.mbz` | Keep until the platform reviewer's decision, then at most 90 days after the final decision or import, then delete | Originals are needed only to re-run a conversion or resolve a dispute; they may hold personal data |
| Who may read originals | Nobody through the product; break-glass by two named platform administrators for an incident, logged | Today no route serves them |
| Approval to read | Written approval from the data owner plus a second platform administrator | Separation of duties |
| Deletion | Platform-run job after the retention period; deletes the object and records a deletion audit row; legal hold stops it | Needs a migration to add original states |
| Storage | Private bucket, SSE-S3/KMS, versioning off or short for the quarantine prefix, no public access | Limits exposure |
| Backups | Database dumps contain submission metadata only; originals are in object storage and follow the same retention | Avoids hidden long-lived copies |
| Audit | Upload, scan, decision, import, access, deletion all audited with actor and reason | Existing pattern |
| Incident handling | Revoke approval, quarantine affected imports (existing platform action), notify the institution, preserve evidence | Existing revocation and quarantine flow |
| Rights holder | Uploader supplies rights holder and licence or grant reference; the reviewer confirms; no approval without it | Already enforced |

## Appendix B: reviewer setup procedure

1. The owner names the reviewers and approves each in writing.
2. For each person, an operator with database-owner access runs `python -m app.scripts.create_platform_admin --email <address> --name "<name>"` (hidden password prompt or `PLATFORM_ADMIN_PASSWORD`, minimum 12 characters); the person changes nothing else.
3. Reviewers sign in at `/platform/login`; verify `/platform/moodle-review` loads and an institution admin cannot reach it.
4. Retire the demo-named account (`platformadmin@demo.edu`) before real use, by the owner's decision.
5. Least privilege today: every platform admin can review and approve. If the owner wants a smaller group, a reviewer-permission column (migration) is needed: NOT STARTED.
6. Audit: every decision stores reviewer id, email snapshot, reason, package SHA-256 and review digest; platform actions also write `platform_audit_events`.

## Appendix C: controlled real-backup validation (needs written authorization first)

Preconditions: D6 approved and activated; migration 0024 live; scanner healthy; a named institution and platform reviewer; written statement from the rights holder (licence, scope) and a privacy review confirming the backup is user-data-free.
Steps: (1) record the authorization and the backup's SHA-256; (2) upload through the Dataset Setup screen as the institution admin; (3) confirm quarantine, scan, conversion and validation; (4) read the unsupported-activity and privacy report; (5) the reviewer examines the evidence, runs the scan, records dispositions and decides; (6) the institution imports; (7) staff review the Draft; (8) collect screenshots, submission id, decision history and audit rows; (9) do not publish until staff sign off.

## Appendix D: formal UAT preparation (UAT is NOT started)

* Environment: a separate compose project (`docker compose -p lms-uat`) with its own database, Redis, `lms_files` volume and ClamAV, a copy of this branch, and `MOODLE_UPLOAD_MODE=synthetic_test` only if `ENV=development`; otherwise `disabled`. No production data.
* Accounts (to be created by authorized people): two institution admins in two institutions, one student per institution, two platform reviewers.
* Scenarios: upload valid/invalid/oversized/duplicate; infected package; scan unavailable; approve, reject, revoke after import; changed package hash; interrupted worker and retry; another institution probing ids; student cannot see drafts; publish needs `course.publish`; native imports unchanged.
* Evidence template per scenario: id, preconditions, steps, expected, actual, screenshot, tester, date, verdict.
* Acceptance: every scenario passes, no open high/critical defect, security cases pass, sign-off by business owner, platform reviewer and security reviewer.
