# Moodle integration and Dataset Setup: development freeze and production handover

Status date: 10 Dec 2026. **Not approved for production.** Everything below was verified with synthetic data on throwaway databases only.

## 1. Verified state (read-only checks, 10 Dec 2026)

| Item | Result |
|---|---|
| Live `lms` migration | `alembic_version = 0023` |
| `moodle_submissions` table in live `lms` | absent (migration 0024 NOT applied) |
| `dataset_quarantines` in live `lms` | present (0023) |
| Running backend `MOODLE_UPLOAD_MODE` | not set, so the default `disabled` applies |
| `MOODLE_D6_APPROVAL_REFERENCE` | not set |
| `DATASET_CLASSIFICATION_STRICT` | `false` |
| `MALWARE_SCANNER` | `clamd` |
| `lms_files.tar.gz`, `infra/caddy/root.crt` | untouched (root.crt was already modified before this work) |
| Uncommitted work | 17 modified + 44 untracked paths, all intact; nothing committed or pushed |

## 2. Verified features (synthetic only)

* Moodle `.mbz` upload pipeline behind the D6 gate: quarantine storage, hardened extraction, server clamd scan, offline converter, package validation.
* Platform review (`/platform/moodle-review`): scan, approve, reject, revoke; decision bound to the package SHA-256 and the review-record digest; history append-only.
* Tenant-scoped import of an approved package as a **Draft** course only; separate `course.publish` authorization; nothing publishes automatically.
* Dataset Setup redesign: overview header, five real-data stat cards, catalogue grid with search, filters, chips and sort, details dialog, multi-select, preview, import, progress, per-item Retry, institution-scoped history.

## 3. Test evidence

| Suite | Result | Where |
|---|---|---|
| Backend (isolated `lms_test`, 16 files incl. Moodle, history, governance, golden isolation, RLS, platform admin) | 129 passed / 0 failed / 0 skipped | `/tmp/runtests.sh`; output `scratchpad/be2.out` (session scratchpad) |
| Moodle panel | 12/12 | `e2e/evidence-moodle-ui-run4-final/` |
| Closed-gate upload | 1/1 | `e2e/evidence-moodle-upload-disabled/` |
| Moodle review workflow | 5/5 | `e2e/evidence-moodle-review-final/` (earlier run: `evidence-moodle-review/`) |
| Dataset Setup redesign | 7/7 | `e2e/evidence-dataset-setup-final/` (earlier: `evidence-dataset-setup-redesign/`) |
| Dataset Retry | 4/4 | `e2e/evidence-dataset-retry/` |
| Frontend node tests | 46/46 | `frontend/src/features/{lms,platform}/*.test.mjs` |
| TypeScript | clean | `tsc -b --noEmit` in the frontend container |

Older evidence folders (`evidence-moodle*`, `-ui-run1..4`) are preserved. The failed import in the Retry test is **seeded**; the retry path after it is real.

## 4. Migration status and dependencies

* Live: 0023. Next in `alembic/versions/`: none pending.
* **0024** (`backend/alembic/proposed/0024_moodle_submissions.py`): table `moodle_submissions` (forced RLS, `lms_app` SELECT/INSERT/UPDATE, composite FK to `content_imports`, unique `import_id`). Reviewed on an isolated database (upgrade, RLS, cross-tenant refusal, `original_state` lock, downgrade, re-upgrade) and applied by the test suite to `lms_test` only. Until applied, the tenant API answers 503 `MOODLE_SUBMISSIONS_NOT_READY`.
* Before applying to production: take a verified `pg_dump` as `postgres`; copy the file into `alembic/versions/` with `down_revision = "0023"`; apply to a restored copy first; keep the old file in `proposed/`. Never downgrade on a live database.

## 5. Production deployment checklist (do NOT run until section 7 is signed)

1. Owner approvals in section 7 recorded with references.
2. Verified database dump and `lms_files` volume backup.
3. Migration 0024 rehearsed on a restored copy.
4. Build and roll `backend` and `worker` images from the reviewed commit (the worker imports the new job modules; rebuild if dependencies changed).
5. DONE (11 Dec 2026 work, section 10): the Moodle variables are now in **both** compose files with the safe default `disabled`.
6. DONE: both workers mount `./datasets` read-only, which carries the converter (`CONVERTER_TOOLS_DIR=/srv/datasets/tools`). Recreate the backend and worker containers to load it (`docker compose up -d --no-deps backend worker`).
7. ClamAV: confirm the `clamav` service is healthy and definitions are current (`check_scanner_health`, `scanner_selftest`); first start takes minutes and about 3 GB memory. The scan is fail-closed.
8. Storage: the S3 adapter is not built; the `lms_files` volume must be shared by backend and worker and be backed up.
9. Restart the worker so the new ARQ jobs load (`process_moodle_submission`, `run_moodle_submission_import`).
10. Smoke test with synthetic fixtures in `synthetic_test` mode on staging only, then set the mode for the approved window.
11. Rollback: restore the dump and volume; set `MOODLE_UPLOAD_MODE=disabled` and restart.

### Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `MOODLE_UPLOAD_MODE` | `disabled` | `disabled` / `synthetic_test` (dev and test only) / `enabled` |
| `MOODLE_D6_APPROVAL_REFERENCE` | empty | required for `enabled`; reference to the written D6 decision |
| `MOODLE_UPLOAD_MAX_MB` | 200 | upload size cap |
| `CONVERTER_TOOLS_DIR` | `/srv/datasets/tools` | converter package location inside the container |
| `MALWARE_SCANNER` | `clamd` (compose) | `clamav` / `clamd` / `disabled`; never `disabled` in production |
| `MALWARE_CLAMD_HOST` / `_PORT` | `clamav` / 3310 | scanner address |
| `MALWARE_SCAN_TIMEOUT_SECONDS` | 600 | scan timeout |
| `DATASET_CLASSIFICATION_STRICT` | `false` | strict source classification (owner decision) |
| `DEFAULT_DATASET_DIR` | `/srv/datasets` | shared catalogue (read-only mount) |
| `IMPORT_MAX_VIDEO_MB`, `IMPORT_ALLOW_HTTP_LINKS` | 50, `false` | package policy |
| `STORAGE_LOCAL_ROOT` | `./var/storage` | shared object storage path |

## 6. Known limitations to carry forward

* Never run with a real Moodle backup; no real conversion has happened.
* The manual upload path (`/import-packages`) has no governance check or malware scan (pre-existing).
* Only the `native_course` provider imports; coding datasets are listed only.
* Original `.mbz` files stay `quarantined_pending_d6`: nothing deletes or expires them.
* No dark theme exists in the design tokens.
* The seeded-failure approach in the Retry test does not exercise a natural worker crash.

## 7. Owner approval checklist (each needs a name, date and reference)

- [ ] **D6**: retention period, who may read original backups, deletion and expiry rules, and the reference to enter in `MOODLE_D6_APPROVAL_REFERENCE`.
- [ ] **Migration 0024** on live `lms`: approval to apply, backup confirmed, rehearsal result accepted, maintenance window.
- [ ] **Strict classification** (`DATASET_CLASSIFICATION_STRICT=true`): run `python -m app.scripts.check_strict_readiness`, review its output, accept that unclassified packages will be blocked; native packages must first be pinned with `register_native_datasets --apply`.
- [ ] **Real-backup validation**: which backup, who owns the rights, privacy review, which institution, acceptance criteria (`docs/MOODLE_REAL_BACKUP_ACCEPTANCE_CHECKLIST.md`).
- [ ] Platform reviewers named (every platform admin is a reviewer today; no finer permission exists).
- [ ] Production storage decision (local volume versus the unbuilt S3 adapter).

## 8. Formal UAT readiness (UAT NOT started)

Prerequisites, all currently open:

- [ ] Section 7 items D6 and migration 0024 approved and applied in the UAT environment (not necessarily production).
- [ ] UAT environment isolated from production data, with its own database, Redis, storage and ClamAV.
- [ ] Named UAT institutions, institution admins, platform reviewer and one student account.
- [ ] Written UAT plan and pass/fail criteria accepted (`docs/MOODLE_CONTROLLED_UAT_PLAN.md`).
- [ ] Test backup(s) approved, with documented rights; evidence collection folder and retention agreed.
- [ ] Rollback and incident contact defined.
- [ ] Scanner health and definition freshness verified the same day.
- [ ] Browser rig specs re-run green on the exact commit to be tested.
- [ ] Sign-off roles: business owner, platform reviewer, security reviewer.

## 10. Work completed after the freeze (10 Dec 2026)

**Compose (dev and prod).** `MOODLE_UPLOAD_MODE` (default `disabled`), `MOODLE_D6_APPROVAL_REFERENCE` (empty), `MOODLE_UPLOAD_MAX_MB` and `CONVERTER_TOOLS_DIR` are passed to the backend and worker; the worker now mounts `./datasets` read-only. Setting a variable does not open uploads: the server code refuses `enabled` without a D6 reference, refuses `synthetic_test` outside development/test, and every Moodle route answers 503 until migration 0024 exists. Verified with a one-off container from the new worker definition: converter folder present and read-only, `moodle_convert --help` runs, ARQ registers `process_moodle_submission` and `run_moodle_submission_import`, mode `disabled`, scanner `clamd`. The containers that were already running were NOT recreated.

**Migration 0024 rehearsal (isolated copy of live, database dropped afterwards).**
* Backup: `C:\Users\AST\lms-db-backups\lms-pre0024-20261210-185423.dump` (custom format, 640 KB, 921 catalogue entries; SHA-256 `4019627253da746f2a5ec9ae7a19e5f7282e7a1aac3ce1aef3ce24ff22d13bdf`). It contains tenant data: keep it outside git and protect it.
* Restore into a new database: no errors; 70 public tables, row counts identical to live.
* `alembic upgrade head` (0024 added to a temporary copy of the versions folder): 0023 to 0024; all 70 original tables unchanged; `moodle_submissions` has ENABLE + FORCE RLS, one `tenant_isolation` policy, `lms_app` SELECT/INSERT/UPDATE only, the unique/check/composite-FK constraints.
* As `lms_app`: same-tenant insert accepted, cross-tenant insert refused by row-level security, DELETE refused, other tenant and unbound sessions see 0 rows.
* `alembic downgrade 0023`: table gone, all tenant data unchanged; re-upgrade to 0024 works.
* Live `lms` was not touched: revision still 0023, no `moodle_submissions` table.

**Approval request for the database owner (not yet given, so NOT applied).** "Authorize applying migration 0024 (`backend/alembic/proposed/0024_moodle_submissions.py`) to the live `lms` database during a stated window. Evidence: backup above, restore and rehearsal results above, automated tests. Procedure: stop writes if required, take a fresh `pg_dump` as `postgres`, copy the file to `alembic/versions/` with `down_revision = '0023'`, run `alembic upgrade head` once, confirm revision 0024, the table, forced RLS and the tenant API no longer answering `MOODLE_SUBMISSIONS_NOT_READY`. Rollback: restore the fresh dump (a downgrade drops the table and its history)."

**Still blocked on the owner:** that approval; D6 (retention, access, deletion) and its reference; real-backup validation; strict classification; formal UAT. Uploads remain disabled.
