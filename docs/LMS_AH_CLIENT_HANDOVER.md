# LMS-AH — Moodle Integration: Client Handover

Date: 11 December 2026 · Status: **HANDOVER READY — PRODUCTION ACTIVATION PENDING**

Status legend: **Implemented** (code exists) · **Tested** (automated or browser evidence) · **Deployed** (running in live) · **Pending** (needs approval or external setup).

## 1. Project overview
LMS-AH is a multi-tenant institution LMS (FastAPI, PostgreSQL with forced row-level security, Redis, ARQ worker, React frontend). The Moodle integration lets an institution submit a Moodle course backup (`.mbz`), have it scanned and converted, reviewed by the platform owner, and imported as a draft course. It is built but deliberately switched off in live until the approvals below exist.

## 2. Moodle integration features delivered
| Feature | Implemented | Tested | Deployed |
|---|---|---|---|
| Upload gate (`disabled` / `synthetic_test` / `enabled` + D6 reference) | Yes | Yes | Code present; mode is disabled |
| Hardened extraction, server malware scan (ClamAV), converter, package validation | Yes | Yes | Scanner running; pipeline inactive until migration 0024 |
| Platform review and approval bound to the package hash | Yes | Yes | Code present |
| Tenant-isolated governed import to a DRAFT course | Yes | Yes | No (needs 0024) |
| S3-compatible private storage adapter (SigV4, no public/presigned URLs) | Yes | Unit-tested against a stub only | No real bucket |
| Migration 0024 | Yes | Rehearsed on a restored copy | **Not applied to live** |

## 3. Institution Admin functionality
Dataset Setup contains a Moodle section above the catalogue: upload status ("Uploads closed" while disabled), the D6 notice, per-submission pipeline state (converted, validated, rights, privacy, scan, platform approval, import, staff review), and history. No file input is shown while uploads are closed. Verified in a browser on an isolated copy of live data (7 screenshots in `e2e/evidence-staging-live-copy/`), including a 390 px mobile layout.

## 4. Platform Admin review functionality
Platform Admin → Moodle Review lists submissions across institutions, runs the server scan and records an approval, rejection or revocation. Approval requires a clean scan of the exact package, a complete rights claim, passed validation, explicit rights and privacy confirmations and a decision on unsupported activities. Institution tokens are refused by these routes (verified). Reviewer accounts are created only by the platform owner; none were created in live.

## 5. Tenant-isolated import workflow
Every submission and import is stored under the institution's own tenant, protected by forced RLS. The worker re-checks governance, re-hashes, re-validates and re-scans before importing. The result is always a draft course; nothing publishes automatically. Revoking an approval later changes nothing silently; affected courses are listed and quarantine is an explicit, audited platform action.

## 6. Malware scanning and storage architecture
ClamAV runs as a compose service (clamd over the internal network). Scanning fails closed: only a `clean` result can lead to approval. Storage supports local disk (development) and a private S3-compatible bucket (production design: private, server-side encryption, SHA-256 recorded, quarantine prefix, tenant-scoped keys, no public URLs). Original backups stay quarantined; retention and deletion rules await decision D6.

## 7. Technical verification results (executed 11 Dec 2026)
- Live DB at revision 0023; `moodle_submissions` absent. Uploads disabled; no D6 reference set.
- Services healthy: PostgreSQL, Redis, Mailpit, backend API, worker (Moodle jobs registered), frontend, student portal, ClamAV (scanner self-test OK).
- Backend: 33 passed, 0 failed, 17 skipped (harness path error); Moodle submissions file re-run: 15 passed, 0 failed, 0 skipped.
- Frontend: 41 passed, 0 failed, 0 skipped; TypeScript clean.
- Staging-copy browser spec (earlier today): 5 passed, 0 failed.
- Migration 0024 rehearsal on a restored backup: upgrade, FORCE RLS, grants, cross-tenant refusal, downgrade and re-upgrade all passed.
- **Not run in this round:** full backend suite, rig browser suites, real S3 server test, real Moodle backup, formal UAT.

## 8. Deployment status
Locally configured and verified; **not deployed to production**. Live remains on revision 0023 with uploads disabled. Running containers pre-date the latest compose changes (read-only datasets mount); they take effect when recreated during the authorized deployment.

## 9. Security restrictions in force
Forced RLS on; malware scanning cannot be bypassed; no D6 bypass; no uploads without an approval reference; no real backups without written rights; no automatic publishing; no public bucket or download URLs; platform review limited to platform identities.

## 10. Outstanding approvals and dependencies
Owner approvals: D6 retention/access/deletion; authorization to apply 0024 to live; designation of platform reviewer(s); written rights for any real backup; formal UAT; strict classification mode.
External: private S3 bucket and credentials; a real-server storage test; production secrets (`ACME_EMAIL` and others have no defaults); restart policy for data services.

## 11. Steps for the first institutional Moodle import
1. Owner signs the D6 form (`docs/MOODLE_D6_APPROVAL_FORM.md`); record the reference.
2. Obtain written rights for the specific backup.
3. Provision the private encrypted bucket; store credentials in the secret store.
4. Take a verified backup; run `infra/ops/rehearse-migration-0024.sh` on a restored copy.
5. Owner authorizes 0024; copy it from `backend/alembic/proposed/` into `versions/` and run `alembic upgrade head`.
6. Set `MOODLE_UPLOAD_MODE=enabled` and `MOODLE_D6_APPROVAL_REFERENCE`; recreate backend and worker.
7. Owner creates the platform reviewer account (procedure in the readiness document, Appendix B).
8. Institution Admin uploads the `.mbz`; wait for scan, conversion and validation.
9. Platform reviewer scans and approves.
10. Institution Admin imports; the course arrives as a draft; staff review and publish manually.
Rollback: restore the verified dump (readiness document, section 15). Do not downgrade 0022–0024 on live.

## Where to find Moodle in the application
- **Institution Admin:** sign in on the institution's page, then sidebar **Institution → Administration → Dataset setup**. The **Moodle backups** section is at the top of the page, above the native Dataset catalogue. While uploads are not approved it shows "Uploads closed", the D6 note and no upload control.
- **Platform Admin:** sign in at `/platform/login`, then sidebar **Platform → Moodle review**. With no submissions it shows "No submissions". Quarantine and Platform audit are in the same menu.
- Demonstration was run on an isolated staging copy at `http://127.0.0.1:5183`; screenshots are in `e2e/evidence-ui-walkthrough/`. The live instance shows the full section only after the owner authorizes migration 0024.

## Live deployment update (12 December 2026)
Migration 0024 was applied to the live database after a verified backup (`C:/Users/AST/lms-db-backups/pre0024-live-20261212-115538/`, SHA-256 of the dump `8ebd56cb...c8c33`) and a full rehearsal on that backup. Live revision: **0024**; the `moodle_submissions` table is empty, protected by forced row-level security, and no other table changed. Backend and worker were redeployed and register both Moodle jobs; ClamAV, Redis and PostgreSQL connectivity verified. The Institution Admin Moodle section is live in Dataset setup showing "Uploads closed". **Moodle uploads remain disabled** (no D6 reference); no real backup has been processed. Not yet verified live: the Platform Admin Moodle review page (platform credentials were not available to the engineer). Still pending: D6 decision, written rights, private S3 bucket and credentials, reviewer designation, UAT. Status: **production deployed, uploads disabled; real import not ready.**

## Live Platform Admin verification (12 December 2026)
Status: **BLOCKED pending authorized platform credentials.** Confirmed on live: the platform sign-in page is served, and the platform review API refuses requests with no token and with an Institution Admin token (HTTP 401). Not yet confirmed on live: the Platform → Moodle review page itself, which needs a sign-in by an authorized Platform Admin. It was verified earlier on an isolated staging copy. No platform accounts were created or changed.

## 12. Final delivery status
**HANDOVER READY — PRODUCTION ACTIVATION PENDING.** The integration is implemented, tested and rehearsed. It is not activated in production and production readiness is not claimed. Full detail: `docs/LMS_AH_FINAL_PRODUCTION_READINESS.md`.
