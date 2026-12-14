# Moodle integration: final completion audit

Audit date: 12 December 2026 · Method: inspection of the repository, the live database and containers, existing reports and evidence, plus newly executed tests (clearly separated below). Nothing was enabled, applied, imported or changed in production by this audit.

## 1. Overall verdict

**Classification: B. PRODUCTION DEPLOYED — UPLOADS DISABLED.**

The Moodle integration is implemented and deployed (migration 0024 is live, backend and worker run the Moodle code), and its whole workflow is tested on synthetic data in an isolated rig. It is **not** production ready for real use and **not** C or D: no real Moodle backup has been uploaded, converted, reviewed or imported, there is no private S3 storage, D6 and the rights approval do not exist, the live Platform Admin page has not been seen, and no formal UAT has run. Applying migration 0024 did not complete the integration; it removed one technical prerequisite.

## 2. Status vocabulary
Implemented = code exists. Tested = automated or browser evidence, on synthetic data unless stated. Deployed = running in the live environment. Production-ready = deployed AND verified with real-world inputs and approvals.

## 3. Requirement-by-requirement

| # | Area | Implemented | Tested | Deployed | Production-ready | Evidence / gap |
|---|---|---|---|---|---|---|
| 1 | Upload and validation workflow | Yes | Yes, synthetic backup (rig upload 6/6; backend `test_moodle_submissions` 15/15) | Code yes; gate closed | No | Never run with a real `.mbz`; uploads are disabled |
| 2 | Conversion and package generation | Yes | Yes, synthetic fixtures | Worker has converter mounted and importable | No | No real backup converted |
| 3 | Platform review, approve, reject, revoke | Yes | Yes, rig review 5/5 and backend `test_moodle_platform_review` | Code yes | No | **Live Platform Admin page never viewed** (no credentials provided) |
| 4 | Institution import of an approved package | Yes (draft course only) | Yes, rig review step 3 and panel 7-8 (draft, learners see nothing) | Code yes | No | No approved real package exists |
| 5 | Tenant isolation | Yes (forced RLS) | Yes: golden isolation suite, cross-tenant refusal in 0024 rehearsal, rig "another institution sees nothing" | Yes (RLS on live table verified) | Partly: proven on synthetic data and live schema, not with real tenant uploads | |
| 6 | Migration 0024 and DB consistency | Yes | Rehearsed on a restored copy (16 checks) | **Applied to live, revision 0024**; table empty; other 69 tables' counts unchanged | Yes for the migration itself | Backup `C:/Users/AST/lms-db-backups/pre0024-live-20261212-115538/` |
| 7 | Private encrypted S3 and real-server connectivity | Adapter (SigV4, no public URLs) | Unit tests against a stub (13/13). **No real server test** | No: storage is local disk; `S3_BUCKET` empty | **No** | Needs bucket + credentials (infrastructure owner) |
| 8 | Upload security, limits, archive validation | Yes (hardened extraction, size cap, magic bytes, ClamAV fail-closed) | Yes; ClamAV health + EICAR self-test pass on live scanner | Scanner live | Partly | Real-world archives not tested |
| 9 | D6 retention/access/deletion and rights approval | Form drafted (`docs/MOODLE_D6_APPROVAL_FORM.md`) | n/a | n/a | **No: approval does not exist** | Owner decision and written rights outstanding |
| 10 | Real Moodle backup import | Pipeline yes | **Not executed** | No | **No** | Blocked by 7, 9, 13 |
| 11 | Production logs, error handling, recovery | Retries, status machine, duplicate protection, rollback = restore dump | Tested synthetically (retry 4/4) | Services healthy after redeploy | Partly | Postgres/Redis/Mailpit have no restart policy; the host restarted twice and left them down |
| 12 | Browser workflows | Yes | Institution Admin: live and staging. Platform Admin: staging and rig only | Institution live | Partly | Live Platform Admin: BLOCKED |
| 13 | Formal UAT and acceptance | Plan drafted | **Not started** | n/a | **No** | Needs owner approval and a real backup |

## 4. Production deployment evidence (12 Dec 2026)
- Live DB revision 0024; `moodle_submissions` RLS enabled and forced, 1 policy, `lms_app` INSERT/SELECT/UPDATE only, 0 rows (`docs/LMS_AH_FINAL_PRODUCTION_READINESS.md` section 21).
- Backend and worker recreated without touching volumes; both Moodle jobs registered; converter mounted; ClamAV, Redis, PostgreSQL verified.
- `MOODLE_UPLOAD_MODE=disabled`, `MOODLE_D6_APPROVAL_REFERENCE` empty in backend and worker (re-checked 12 Dec; revision confirmed 0024 during this audit).
- Live Institution Admin UI verified: `e2e/evidence-live-production/`.

## 5. Test results

**Newly executed during this audit (12 Dec 2026, isolated throwaway rig `lms_browser`, synthetic data, `p7` pipeline; new evidence folders `e2e/evidence-closure-*`)**

| Suite | Pass | Fail | Skip / not run |
|---|---|---|---|
| Moodle panel | 12 | 0 | 0 |
| Closed D6 gate | 1 | 0 | 0 |
| Upload (synthetic mode) | 6 | 0 | 0 |
| Platform review workflow | 5 | 0 | 0 |
| Moodle section (full) | 4 | 0 | 0 |
| Dataset Setup redesign | 7 | 0 | 0 |
| Dataset retry | 4 | 0 | 0 |
| "Live-state" section (scenario: 0024 absent), first attempt | 1 | **1** | 4 not run |
| Same scenario after harness repair (see section 5b) | 6 | 0 | 0 |
| **Total (counting both attempts)** | **46** | **1** | **4 not run** |

The one failure (`moodle-section` test 2, "migration 0024 absent and uploads disabled", a 30 s timeout) tests the pre-migration state, which no longer exists on live; its cause was not investigated and a first, overlapping attempt that ran while the rig's web servers were down produced invalid failures that were discarded. Both are recorded as-is.

**Executed earlier on 12 Dec (not re-run here):** backend 86 passed / 0 failed / 0 skipped (Moodle submissions, platform review, S3, storage, tenant isolation, dataset suites); frontend node 41/41; `tsc` clean; live browser Institution Admin 4/4.
**Not run:** full backend suite; any test against a real S3 server; any test with a real Moodle backup; any live Platform Admin test.

### 5b. Remediation update (12 Dec 2026)
The failed scenario was a harness problem, not a product defect: 0024 now ships in `alembic/versions`, so the rig's `upgrade head` applied it and the "absent" state could not occur. `e2e/reset-moodle-rig.sh` now steps the throwaway rig back to 0023 for that scenario; re-run result 6 passed / 0 failed / 0 skipped (`e2e/evidence-closure-section-live2/`). Classification is unchanged (B). The remaining dependencies, owners, checklists, the real-backup procedure and UAT scenarios are in `docs/MOODLE_FINAL_REMEDIATION_PLAN.md`. Correction: the S3 variable is `STORAGE_S3_BUCKET` (empty), not `S3_BUCKET`.

## 6. Security and tenant isolation
Forced RLS on the live table (verified); cross-tenant insert refused and DELETE refused by the grants (rehearsal on the live-data backup); an institution token and no token both get 401 on the platform review API, on the decision route and on platform sign-in (live); malware scanning cannot be bypassed and fails closed; uploads closed without a D6 reference. Not covered: security behaviour with real hostile archives; penetration testing.

## 7. Platform Admin verification
Live: the sign-in page serves; the API refuses anonymous and institution access. **BLOCKED:** viewing `/platform/moodle-review` live needs an existing Platform Admin credential from the owner. Staging copy and rig: page, empty state, scan, approve, reject, revoke and decision history verified on synthetic data.

## 8. Real backup import readiness
Not ready. Required inputs, in order: (1) D6 decision recorded with a reference; (2) written rights for the specific `.mbz`; (3) private encrypted bucket and credentials, then a real-server storage test; (4) live Platform Admin walkthrough by an authorized person; (5) controlled UAT (docs/MOODLE_UAT_PLAN) on one real backup; (6) only then `MOODLE_UPLOAD_MODE=enabled` plus the D6 reference.

## 9. UAT status
Not started. No UAT plan step has been executed with real data, and no stakeholder sign-off exists.

## 10. Actions to close the gaps

| Gap | Action | Responsible |
|---|---|---|
| D6 retention/access/deletion | Approve or amend `docs/MOODLE_D6_APPROVAL_FORM.md`; supply the reference | Project owner |
| Backup rights | Written permission for the specific backup | Project owner / content rights holder |
| S3 storage | Create private, encrypted bucket, least-privilege key, store in secret manager; run storage tests against it | Infrastructure owner |
| Live Platform Admin check | Provide an existing platform credential securely or sign in personally | Project owner |
| Restart policy | Add `restart: unless-stopped` for postgres, redis, mailpit | Engineering (deployment change) |
| Obsolete rig scenario | Retire or update the "0024 absent" live-state test | Engineering |
| Real import and UAT | Run Appendix C/D procedures on the authorized backup | Engineering with owner |
| Strict classification mode | Decision after the readiness script | Project owner |

## 11. Final classification
**B. PRODUCTION DEPLOYED — UPLOADS DISABLED.** Not C or D: the evidence required for them does not exist.

## 12. Exact outstanding blockers, owners and closing evidence (updated 12 Dec 2026)

Engineering-owned Moodle work is complete. What remains is not engineering: each row names what is missing, who must supply it, and the evidence that closes it.

| # | Blocker | Owner | Evidence that closes it |
|---|---|---|---|
| B1 | D6 decision (retention, access, deletion of original backups) | Project owner | Signed `docs/MOODLE_D6_APPROVAL_FORM.md` and the reference string set as `MOODLE_D6_APPROVAL_REFERENCE` |
| B2 | Written rights for the specific backup | Project owner / rights holder | Written permission naming the backup and licence, filed with the UAT log |
| B3 | Private encrypted S3 bucket + credentials | Infrastructure owner | Bucket policy export (public access blocked, SSE enforced), key in the secret manager (not in the repo), `STORAGE_S3_*` set |
| B4 | Real-server S3 test | Engineering after B3 | Passing storage test run against the real endpoint, SSE header on a stored object |
| B5 | Live Platform Admin check | Project owner | Authorized sign-in, then the read-only spec `e2e/tests/live-platform-verify.spec.ts` (needs `PLATFORM_EMAIL`/`PLATFORM_PASSWORD` in the runner's environment only) and its screenshots in `e2e/evidence-live-platform/` |
| B6 | Platform reviewer designation | Project owner | Named person and the existing platform account to be used |
| B7 | Restart policy for postgres/redis/mailpit | Project owner approves, engineering applies | Approved maintenance window; `docker inspect` shows the policy afterwards |
| B8 | Real backup import and UAT | Engineering with owner, after B1-B6 | Completed UAT matrix (`docs/MOODLE_FINAL_REMEDIATION_PLAN.md` section 8) with evidence and owner sign-off |
| B9 | Strict classification mode | Project owner | Decision after `python -m app.scripts.check_strict_readiness` |

**Prepared this round (engineering, no approval needed):** the live Platform Admin verification process: `e2e/tests/live-platform-verify.spec.ts`, which signs in with credentials supplied by the authorized person's own environment, opens Moodle review, Quarantine and Platform audit read-only, takes screenshots and writes a result note; it is skipped unless `E2E_MOODLE_LIVE=1` and both credentials are set, so it can never run by accident or with guessed accounts. It has NOT been run (no credentials), so live Platform Admin remains BLOCKED.
**Real Moodle import is still BLOCKED** by B1, B2, B3 and B5/B6. `MOODLE_UPLOAD_MODE` remains `disabled`; classification remains **B**.
**Separate workstream:** the Centralized Course Library (`docs/COURSE_LIBRARY_ARCHITECTURE.md`) does not change any Moodle gate, table or setting.
