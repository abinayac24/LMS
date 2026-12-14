# AgnoHire LMS-AH: controlled UAT final report

**Report date: 9 December 2026. Result: UAT NOT CONDUCTED. Status: BLOCKED.**

The task instruction was to proceed only after written N1 approval, named testers and a dedicated non-production UAT host had been provided. **None of the three has been provided**, and nothing in the repository or the environment shows them (checked again for this report). Therefore no environment was prepared, no account was created, no backup was taken, no test was run, and **no row below is PASS, FAIL or partially done: all 37 are NOT EXECUTED.** This report is a record of that state, not of UAT.

## 1. Precondition check
| Precondition | State | Evidence |
|---|---|---|
| Written N1 approval | **NOT MET** | `docs/MOODLE_UAT_OWNER_DECISION_TRACKER.md`: all 17 decisions PENDING; no approval document exists |
| Named testers | **NOT MET** | 9 `[TO BE NAMED]` placeholders remain in the plan |
| Dedicated non-production UAT host | **NOT MET** | the only running stack is development (`ENV=development`, database `lms`); databases present are `lms`, `lms_test`, `lms_verify`, `lms_browser`, none provisioned for UAT. Isolation from `lms` and existing tenants cannot be demonstrated |
| Authorized tester access | NOT MET | no accounts supplied; none created; no roles granted |

## 2. Steps of the task
| Step | State |
|---|---|
| 1 Read plan, tracker, environment checklist | DONE (documents unchanged in substance) |
| 2 Verify host isolation | **BLOCKED**: no UAT host; the development stack must not be used |
| 3 Prepare UAT environment | NOT EXECUTED |
| 4 Configure individual tester accounts | NOT EXECUTED (needs authorization and named testers) |
| 5 Verify frontend, backend, PostgreSQL, Redis, worker, catalogue, governance, ClamAV on the UAT host | NOT EXECUTED (the development stack was health-checked read-only on 9 Dec, see `docs/MOODLE_ONE_HOUR_FINAL_STATUS.md`; that is not the UAT host) |
| 6 Environment backup before UAT | NOT EXECUTED |
| 7 to 9 Execute the 37-row matrix; verify roles, isolation, retries, duplicates, review, publishing, student visibility, mobile | NOT EXECUTED |
| 10 Fix defects | none found, none fixed |
| 11 Update plan, readiness, status | DONE as far as honest: this report, the readiness document and the plan state NOT EXECUTED |

## 3. Matrix status (IDs from `docs/MOODLE_CONTROLLED_UAT_PLAN.md` section 7)
Totals: PASS 0, FAIL 0, BLOCKED 37 (reason above), NOT EXECUTED 37.

| ID | Role | Scenario | Status | Evidence |
|---|---|---|---|---|
| IA-01 | Institution Admin | Open Dataset Setup | **NOT EXECUTED** (BLOCKED: no N1 approval, testers or UAT host) | none |
| IA-02 | Institution Admin | Save "Default dataset" for Courses; choose P1; open import summary | **NOT EXECUTED** (BLOCKED: no N1 approval, testers or UAT host) | none |
| IA-03 | Institution Admin | Confirm import of P1 | **NOT EXECUTED** (BLOCKED: no N1 approval, testers or UAT host) | none |
| IA-04 | Institution Admin | Open course list | **NOT EXECUTED** (BLOCKED: no N1 approval, testers or UAT host) | none |
| IA-05 | Institution Admin | Try to publish the course before any lesson is reviewed | **NOT EXECUTED** (BLOCKED: no N1 approval, testers or UAT host) | none |
| IA-06 | Institution Admin | Review and publish one lesson, then its section and module, then the course | **NOT EXECUTED** (BLOCKED: no N1 approval, testers or UAT host) | none |
| IA-07 | Institution Admin | Assign the course to a batch | **NOT EXECUTED** (BLOCKED: no N1 approval, testers or UAT host) | none |
| IA-08 | Institution Admin | Unpublish, press Cancel, then confirm | **NOT EXECUTED** (BLOCKED: no N1 approval, testers or UAT host) | none |
| IA-09 | Institution Admin | Re-import P1 | **NOT EXECUTED** (BLOCKED: no N1 approval, testers or UAT host) | none |
| IA-10 | Institution Admin | Import with approval withdrawn mid-queue (RT-01 setup) | **NOT EXECUTED** (BLOCKED: no N1 approval, testers or UAT host) | none |
| AA-01 | Academic Admin | Open course list and publish a reviewed course | **NOT EXECUTED** (BLOCKED: no N1 approval, testers or UAT host) | none |
| AA-02 | Academic Admin | Open Dataset Setup | **NOT EXECUTED** (BLOCKED: no N1 approval, testers or UAT host) | none |
| F1-01 | Faculty (no publish) | Look for Dataset Setup | **NOT EXECUTED** (BLOCKED: no N1 approval, testers or UAT host) | none |
| F1-02 | Faculty (no publish) | Edit a draft lesson in a course they may edit | **NOT EXECUTED** (BLOCKED: no N1 approval, testers or UAT host) | none |
| F1-03 | Faculty (no publish) | Try to publish a course or lesson | **NOT EXECUTED** (BLOCKED: no N1 approval, testers or UAT host) | none |
| F1-04 | Faculty (no publish) | Open a course outside their scope | **NOT EXECUTED** (BLOCKED: no N1 approval, testers or UAT host) | none |
| F2-01 | Faculty with granted scoped role (needs N2) | Publish a reviewed course inside the scope | **NOT EXECUTED** (BLOCKED: no N1 approval, testers or UAT host) | none |
| F2-02 | Faculty with granted scoped role | Publish a course outside the scope | **NOT EXECUTED** (BLOCKED: no N1 approval, testers or UAT host) | none |
| F2-03 | Institution Admin | Remove the granted role, retry F2-01 | **NOT EXECUTED** (BLOCKED: no N1 approval, testers or UAT host) | none |
| ST-01 | Student (assigned) | Open the published course | **NOT EXECUTED** (BLOCKED: no N1 approval, testers or UAT host) | none |
| ST-02 | Student (not assigned) | Look for the course | **NOT EXECUTED** (BLOCKED: no N1 approval, testers or UAT host) | none |
| ST-03 | Student | After unpublish (IA-08) | **NOT EXECUTED** (BLOCKED: no N1 approval, testers or UAT host) | none |
| ST-04 | Student on a phone | Course page and a lesson | **NOT EXECUTED** (BLOCKED: no N1 approval, testers or UAT host) | none |
| RT-01 | Platform Administrator + Institution Admin | Withdraw approval of P3 after queueing; worker then runs | **NOT EXECUTED** (BLOCKED: no N1 approval, testers or UAT host) | none |
| RT-02 | Institution Admin | View the failed import while withdrawn | **NOT EXECUTED** (BLOCKED: no N1 approval, testers or UAT host) | none |
| RT-03 | Platform Administrator | Re-approve P3 | **NOT EXECUTED** (BLOCKED: no N1 approval, testers or UAT host) | none |
| RT-04 | Institution Admin | Reload; press Retry | **NOT EXECUTED** (BLOCKED: no N1 approval, testers or UAT host) | none |
| PA-01 | Platform Administrator | Register source, run server scan, record approval for P1 | **NOT EXECUTED** (BLOCKED: no N1 approval, testers or UAT host) | none |
| PA-02 | Platform Administrator | Alter P4 after approval | **NOT EXECUTED** (BLOCKED: no N1 approval, testers or UAT host) | none |
| PA-03 | Platform Administrator | Revoke P1 after A imported it; list affected institutions | **NOT EXECUTED** (BLOCKED: no N1 approval, testers or UAT host) | none |
| PA-04 | Platform Administrator | Quarantine A's copy, then release it | **NOT EXECUTED** (BLOCKED: no N1 approval, testers or UAT host) | none |
| PA-05 | Platform Administrator | Check scanner health | **NOT EXECUTED** (BLOCKED: no N1 approval, testers or UAT host) | none |
| TI-01 | Second-institution observer (B) | Look for A's course, items, runs | **NOT EXECUTED** (BLOCKED: no N1 approval, testers or UAT host) | none |
| TI-02 | Observer (B) | Open A's course by address | **NOT EXECUTED** (BLOCKED: no N1 approval, testers or UAT host) | none |
| TI-03 | Observer (B) | Import P1 into B | **NOT EXECUTED** (BLOCKED: no N1 approval, testers or UAT host) | none |
| MO-01 | Institution Admin on phone | Walk IA-01 to IA-08 at 390 px | **NOT EXECUTED** (BLOCKED: no N1 approval, testers or UAT host) | none |
| DEF-01 | Any | Report a defect with the procedure of section 8 | **NOT EXECUTED** (BLOCKED: no N1 approval, testers or UAT host) | none |

## 4. Earlier evidence that is NOT UAT
Synthetic automated runs of 9 Dec 2026 (13 of 13 browser tests, 75 integration tests, converter, worker, ClamAV, governance, tenant isolation; `docs/MOODLE_INTEGRATION_READINESS.md` sections 27 to 30, screenshots `e2e/evidence-moodle/`) show the product behaves as designed with invented content and an invented reviewer. They are not human UAT, do not satisfy any row above, and must not be cited as UAT results.

## 5. Defects
None raised in this report (no execution). Previously known and non-blocking: one intermittent browser timeout not reproduced; a 15 s query cache on the dataset page until reload.

## 6. Verdicts
| Area | Verdict |
|---|---|
| Controlled UAT | **BLOCKED / NOT EXECUTED** |
| Real Moodle acceptance | BLOCKED (no authorized backup, rights, D6/D8, scanner list, thresholds, alert recipient, named reviewer) |
| Production | NO-GO |
| Strict mode | OFF (unchanged) |
| Owner decisions | all 17 PENDING (unchanged) |

## 7. Safety confirmation
No database, tenant, role, permission, service or configuration was changed; Demo University and Savitha untouched; development database `lms` unchanged (revision 0023); strict mode OFF; no real Moodle backup; no migrations; no commits, tags, pushes, resets, cleans or stashes; Git HEAD `8fdf311`; `infra/caddy/root.crt` unchanged; all uncommitted work and backups preserved.

## 8. What is needed to proceed
1. The owner's written N1 approval (and N2 only if the faculty-with-grant rows F2-01 to F2-03 are wanted).
2. Names and contact details of the testers, with the Institution Admin or owner authorizing their accounts and roles.
3. A dedicated non-production UAT host or compose project: own database, Redis, storage, worker and catalogue folder (plan section 9), with the isolation evidence, a pre-UAT backup, and ClamAV reachable.
When these exist, rerun this task; this report is then replaced by the executed results.
