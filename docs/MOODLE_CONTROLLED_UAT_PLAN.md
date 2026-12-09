# AgnoHire LMS-AH: controlled institutional UAT plan (Moodle import)

Prepared 9 December 2026. **This is a plan. No UAT has been conducted.** Every "Actual result", name, date and sign-off field below is blank on purpose and may only be filled by the person who ran the test. No tester, approval or date has been invented, and nothing here approves anything on the owner's behalf.

Evidence this plan builds on (synthetic only, already passed; not repeated by UAT): `docs/MOODLE_INTEGRATION_READINESS.md` sections 27 to 30 (13 of 13 browser tests, converter, worker, governance, tenant isolation), `docs/OWNER_DECISION_SUMMARY.md`, `docs/OWNER_DECISIONS.md`, `docs/MOODLE_REAL_BACKUP_ACCEPTANCE_CHECKLIST.md`, `docs/BULK_PUBLISH_PROPOSAL.md`. Tracking of decisions: `docs/MOODLE_UAT_OWNER_DECISION_TRACKER.md`.

**Execution status (9 Dec 2026): NOT EXECUTED. UAT is BLOCKED** (no N1 approval, no named testers, no isolated UAT environment); see `docs/MOODLE_ONE_HOUR_FINAL_STATUS.md`. All result fields stay blank.

## 1. Objectives
1. Let real staff and students of ONE institution exercise the whole Moodle-package workflow (find, import, review, publish, learn) and judge it usable, on content that is synthetic or explicitly owner-authorized.
2. Confirm that the controls behave for people as they did for the automated tests: governance blocks and explains, Retry is withheld while approval is withdrawn, roles see only what they may, institutions never see each other's courses.
3. Collect usability defects and wording problems that automated tests cannot find.
4. Produce a signed record that decides whether the owner may consider real Moodle acceptance (a separate procedure).

## 2. Scope and exclusions
**In scope:** Dataset Setup (catalogue, selection, import, failure, Retry), course management (list, builder, review, publish and unpublish, assign), Student Portal view of an imported course, roles and permissions, mobile (390 px) and desktop use, tenant isolation, platform-admin governance and quarantine, defect reporting.

**Out of scope (not tested, not enabled):** processing any real Moodle backup (see the real acceptance checklist), production deployment or production data, database migrations, strict mode, bulk publishing (proposal only), package format 1.1 (proposal only), shared content library, coding datasets, quizzes/SCORM/forums/workshops (reported as unsupported, not converted), load or penetration testing, any change to Demo University or Savitha.

## 3. Roles, testers and approvals
| Role in UAT | Name | Contact | Confirmed in writing by owner |
|---|---|---|---|
| UAT coordinator | `[TO BE NAMED BY OWNER]` | | `[ ]` |
| Platform Administrator tester | `[TO BE NAMED]` | | `[ ]` |
| Institution Admin tester | `[TO BE NAMED]` | | `[ ]` |
| Academic Admin tester | `[TO BE NAMED]` | | `[ ]` |
| Faculty tester without publish permission | `[TO BE NAMED]` | | `[ ]` |
| Faculty tester with an explicitly granted scoped publish role | `[TO BE NAMED, only if the owner approves N2]` | | `[ ]` |
| Student tester(s), including one on a phone | `[TO BE NAMED]` | | `[ ]` |
| Second-institution observer (isolation checks) | `[TO BE NAMED]` | | `[ ]` |
| Defect triage owner | `[TO BE NAMED]` | | `[ ]` |

**Approvals required before UAT begins** (all recorded by the owner in the tracker; none exists today):
1. **N1 UAT go-ahead** (tracker): scope, environment, content, tester list and dates.
2. **N2** (only for matrix rows F2): whether a custom role with `course.publish` may be created for UAT faculty.
3. Where UAT content is not purely synthetic: the written rights-holder permission and privacy review from the real acceptance checklist (gates 1 to 4); otherwise UAT uses synthetic packages only.
4. Named testers and their account provisioning (no shared accounts; passwords issued by the owner's process, never written in this repository).
Decisions D6, scanner list, thresholds and alert recipient (tracker 3, 5, 6, 7) are NOT needed for synthetic-only UAT, but ARE needed before any real backup.

## 4. Environment requirements (summary; the checklist is section 9)
A dedicated, isolated UAT environment: its own database, Redis, storage, background worker and catalogue folder; never the development database `lms`, never production; no Demo University or Savitha data. Tenants: at least two UAT institutions (A under test, B as the isolation observer). Strict mode OFF. Real ClamAV (clamd) reachable. Synthetic fixtures only until real acceptance is approved.

## 5. Synthetic dataset requirements
| Package | Purpose | Condition |
|---|---|---|
| P1 converted synthetic Moodle package, approved | main import, review, publish, student view | warnings visible in details |
| P2 identical bytes, NOT approved | proves an unapproved package is blocked | shows unavailable, no select control |
| P3 a second approved package | selection of more than one, and the Retry scenario | licence can be revoked then re-approved |
| P4 package whose copy is altered after approval | proves approval is bound to the SHA-256 | must read as blocked/invalid |
All with an INVENTED reviewer and rights holder and the words "synthetic" in the title or summary. The platform administrator registers the source, runs the server scan, and records approvals through the governance interface; the converter fixtures in `datasets/tools/moodle_converter/tests/` and the rig seed scripts (`e2e/rig/`) show how the synthetic ones were produced. Do not use a real backup.

## 6. Test cases
Test IDs are used in the matrix (section 7). Common rule: capture a screenshot (desktop and, where marked M, 390 px) as evidence and write the actual result and the tester's name.

### 6.1 Institution Admin
Dataset Setup opens; catalogue lists P1 and P3 with warnings and P2 blocked; Default dataset can be saved; selecting P1 shows an import summary; import queues and completes; the course appears as a draft with the converted structure; an unreviewed course cannot be published ("Publish at least one lesson…"); a lesson is reviewed and published, then section, module, course; the course is assigned to a batch; unpublish asks for confirmation and Cancel changes nothing; re-import of P1 is impossible and no duplicate appears.
### 6.2 Faculty permission cases
Without publish permission: no Dataset Setup entry and the page refuses direct access; the course list and builder allow draft authoring only where the role has it; no "Publish course" or lesson Publish control is offered or it is refused (HTTP 403 shown as a clear message). With an explicitly granted scoped role (only if N2 approved): publishes within its scope; a course outside the scope is not visible or not publishable. No role is granted by the tester; the Institution Admin grants it through Roles & permissions and records it.
### 6.3 Import and Retry
Queue an import, have the platform administrator withdraw approval before the worker runs: the job fails with a readable message and nothing is imported; **no Retry button is shown**, the page explains that the platform administrator must approve again; after re-approval and a page reload, Retry is offered, imports once, and exactly one course exists.
### 6.4 Staff review and publishing
Placeholder lessons for unsupported content stay draft; the reviewer edits a lesson, publishes it; course publish requires at least one published lesson; unpublish and republish keep progress and assignments.
### 6.5 Student portal
An assigned student sees the published course, its curriculum, text, files and links, can start a lesson and see progress; an unassigned student does not see it; an unpublished course disappears.
### 6.6 Mobile
At 390 px: Dataset Setup, selection, import summary, failure and recovered states, course list with the sticky actions menu reachable, unpublish confirmation, lesson editor in view after tapping a lesson, publish dialogs, student course page; no horizontal page overflow, touch targets usable.
### 6.7 Tenant isolation
Institution B sees no course, import item, run or history of A; a repeat of A's import by B creates only B's own copy; B cannot reach A's course by guessing its address (not found, not forbidden).
### 6.8 Governance and quarantine
Revocation blocks new imports and Retry; "affected institutions" lists A's copy; a platform administrator may quarantine A's copy and later release it; a quarantined course is hidden from learners; every platform action leaves an audit entry; an altered package (P4) is refused; strict mode remains OFF.

## 7. UAT test matrix
Columns: ID, role, scenario, expected outcome, evidence, actual result (blank), pass/fail (blank), tester and date (blank).

| ID | Role | Scenario | Expected outcome | Evidence | Actual result |
|---|---|---|---|---|---|
| IA-01 | Institution Admin | Open Dataset Setup | Page loads; catalogue lists P1, P3 with warnings; P2 shown unavailable with no select control | screenshot desktop + M | |
| IA-02 | Institution Admin | Save "Default dataset" for Courses; choose P1; open import summary | Summary lists what will be imported and warnings; nothing imported yet | screenshot | |
| IA-03 | Institution Admin | Confirm import of P1 | Status Queued then Imported; progress readable | screenshots | |
| IA-04 | Institution Admin | Open course list | Imported course is a draft with the converted structure; ⋯ menu reachable at 390 px | screenshot M | |
| IA-05 | Institution Admin | Try to publish the course before any lesson is reviewed | Refused with "Publish at least one lesson…"; stays draft | screenshot | |
| IA-06 | Institution Admin | Review and publish one lesson, then its section and module, then the course | Course shows Published | screenshots | |
| IA-07 | Institution Admin | Assign the course to a batch | Audience saved; dialog fits the screen; Escape closes it | screenshot M | |
| IA-08 | Institution Admin | Unpublish, press Cancel, then confirm | Cancel changes nothing; confirm makes the course draft; students stop seeing it; republish works | screenshots | |
| IA-09 | Institution Admin | Re-import P1 | No select control; no second course | screenshot, list count | |
| IA-10 | Institution Admin | Import with approval withdrawn mid-queue (RT-01 setup) | Readable failure; no course created | screenshot | |
| AA-01 | Academic Admin | Open course list and publish a reviewed course | Allowed (holds `course.publish` by default) | screenshot | |
| AA-02 | Academic Admin | Open Dataset Setup | Outcome per the role's permissions; record exactly what is shown (do not assume) | screenshot | |
| F1-01 | Faculty (no publish) | Look for Dataset Setup | No menu entry; direct address shows "You don't have access" | screenshot | |
| F1-02 | Faculty (no publish) | Edit a draft lesson in a course they may edit | Draft saved | screenshot | |
| F1-03 | Faculty (no publish) | Try to publish a course or lesson | No publish control, or refusal with a clear message (403); course unchanged | screenshot | |
| F1-04 | Faculty (no publish) | Open a course outside their scope | Not visible / not found | screenshot | |
| F2-01 | Faculty with granted scoped role (needs N2) | Publish a reviewed course inside the scope | Allowed; audit entry exists | screenshot | |
| F2-02 | Faculty with granted scoped role | Publish a course outside the scope | Not found or refused; course stays draft | screenshot | |
| F2-03 | Institution Admin | Remove the granted role, retry F2-01 | Refused again | screenshot | |
| ST-01 | Student (assigned) | Open the published course | Curriculum, text, files and links visible; Start learning works | screenshots + M | |
| ST-02 | Student (not assigned) | Look for the course | Not visible | screenshot | |
| ST-03 | Student | After unpublish (IA-08) | Course no longer listed | screenshot | |
| ST-04 | Student on a phone | Course page and a lesson | No horizontal overflow; readable | screenshot M | |
| RT-01 | Platform Administrator + Institution Admin | Withdraw approval of P3 after queueing; worker then runs | Job Failed with readable message; nothing imported | screenshots | |
| RT-02 | Institution Admin | View the failed import while withdrawn | **No Retry button**; notice names the platform administrator; page badge says it cannot be retried; a direct retry request is refused (422) | screenshot M | |
| RT-03 | Platform Administrator | Re-approve P3 | Decision recorded and audited | decision record | |
| RT-04 | Institution Admin | Reload; press Retry | Retry offered; imports once; exactly one course; Retry gone afterwards | screenshots | |
| PA-01 | Platform Administrator | Register source, run server scan, record approval for P1 | Status approved, bound to the package SHA-256; scan record "clean" | records | |
| PA-02 | Platform Administrator | Alter P4 after approval | Catalogue reads it as blocked/invalid; import refused | screenshot | |
| PA-03 | Platform Administrator | Revoke P1 after A imported it; list affected institutions | A's copy listed; new imports blocked | screenshots | |
| PA-04 | Platform Administrator | Quarantine A's copy, then release it | Hidden from learners while quarantined; restored on release; both audited | screenshots, audit | |
| PA-05 | Platform Administrator | Check scanner health | Healthy; definitions within the approved threshold (or recorded as not yet approved) | command output | |
| TI-01 | Second-institution observer (B) | Look for A's course, items, runs | None visible | screenshot | |
| TI-02 | Observer (B) | Open A's course by address | Not found | screenshot | |
| TI-03 | Observer (B) | Import P1 into B | B has its own single copy; A unchanged | counts | |
| MO-01 | Institution Admin on phone | Walk IA-01 to IA-08 at 390 px | Every screen fits; every action reachable | screenshots M | |
| DEF-01 | Any | Report a defect with the procedure of section 8 | Entry exists with evidence and severity | defect log | |

Platform administrator rows use the platform governance interface or the operator procedure of `docs/PRODUCTION_OPERATIONS_HANDOFF.md`; the underlying endpoints are register, scan, decision, affected, quarantine and release-quarantine. **Roles are never granted automatically**: any test needing a role beyond the defaults waits for the Institution Admin to grant it and record who and when.

## 8. Defect reporting procedure
Log each defect in one shared sheet (a spreadsheet or issue list named by the coordinator) with: ID, date, tester, test ID, environment and build identifier, role, steps, expected, actual, screenshot/recording, device and browser, severity, status. Severity: **S1** data loss, cross-institution exposure, governance bypass, a publish by an unauthorized role (stop UAT, inform the owner at once); **S2** a core flow fails or is misleading; **S3** wording or layout defect with a workaround; **S4** suggestion. Never put passwords, real personal data or real backup content in a report. Triage within one working day; every S1 or S2 needs the owner's decision before UAT is signed off.

## 9. Environment readiness checklist (dedicated UAT environment)
Nothing below may be done on production or on the live development database `lms`. A column of evidence is for the engineer who prepares the environment; no row is ticked today.

| # | Area | Requirement | How to verify | Ticked |
|---|---|---|---|---|
| E1 | Isolation | Own host or compose project, own database name, Redis database/instance and storage root; not `lms`; no Demo University or Savitha data | list databases/volumes; configuration review | `[ ]` |
| E2 | Runtime mode | `ENV` is not `production` for a rehearsal host, or the environment is flagged UAT; synthetic data only | `env` of both services | `[ ]` |
| E3 | Frontend | Staff app and Student Portal reachable over HTTPS (or documented dev URLs), pointing at the UAT backend; tenant slug of each UAT institution works | open both; log in | `[ ]` |
| E4 | Backend | Healthy; `COOKIE_SECURE` suits the transport; `CORS_ORIGINS` lists only the UAT origins; strong, non-default secrets issued by the owner (never recorded here) | health endpoint; config review | `[ ]` |
| E5 | PostgreSQL | Schema at the head the release uses with no new migration applied by UAT; roles `lms_owner`/`lms_app` with RLS forced; separate database for UAT | `alembic current`; RLS check from the tenant-isolation tests | `[ ]` |
| E6 | Redis | Dedicated instance or db; reachable from backend and worker | ping | `[ ]` |
| E7 | Background worker | Worker running, same settings as backend, picks up an import job end to end | one synthetic import completes | `[ ]` |
| E8 | Dataset catalogue | Catalogue folder holds only the UAT synthetic packages (P1 to P4); `DEFAULT_DATASET_DIR` points to it; cold validation can take 16 to 27 s, first page load is slow | catalogue lists the expected packages | `[ ]` |
| E9 | Malware scanning | `MALWARE_SCANNER=clamav` or `clamd`, clamd reachable (`MALWARE_CLAMD_HOST/PORT`), definitions fresh; scanner self-test passes | `python -m app.scripts.check_scanner_health` exits 0 | `[ ]` |
| E10 | Governance | Trusted store present; platform administrator account exists; approvals recorded through the platform interface; `DATASET_CLASSIFICATION_STRICT=false` | `check_strict_readiness` shows strict OFF | `[ ]` |
| E11 | Tenant isolation | At least two UAT institutions; the tenant-isolation suite passes on this environment's build | suite output | `[ ]` |
| E12 | Accounts | One account per named tester and role, no shared logins; roles exactly as in section 3; no automatic grants | role assignment list | `[ ]` |
| E13 | Backup and reset | A way to return the environment to a clean state, and a database backup before UAT starts | restore rehearsal note | `[ ]` |
| E14 | Monitoring | Someone watches logs and the worker during test sessions | named observer | `[ ]` |
| E15 | Data handling | No real backup, no real personal data, no `.mbz` on the host | folder listing | `[ ]` |

## 10. Acceptance criteria
UAT is acceptable only if ALL hold: every matrix row run, with an actual result and evidence; no open S1 or S2 defect; no role performed an action its permissions do not allow (publish by Faculty without the explicit role is refused every time); Retry is never offered while governance blocks the package and never creates a duplicate course; tenant isolation rows pass; mobile rows pass at 390 px; governance and quarantine rows pass; strict mode is still OFF; no real Moodle content was used. Any S3 or S4 items are listed with an owner decision (fix now, fix later, accept).

## 11. Final UAT sign-off (blank until UAT has actually been run)
| Item | Name | Date | Reference |
|---|---|---|---|
| UAT coordinator confirms every row was run | | | |
| Platform Administrator tester confirms PA, RT and TI rows | | | |
| Institution Admin tester confirms IA, AA and MO rows | | | |
| Faculty tester(s) confirm F1/F2 rows | | | |
| Student tester(s) confirm ST rows | | | |
| Defect list reviewed; open items accepted | | | |
| Owner accepts the UAT result | | | |

Signing this does NOT authorize processing a real Moodle backup or deploying to production; those need their own approvals (`docs/MOODLE_REAL_BACKUP_ACCEPTANCE_CHECKLIST.md`, `docs/OWNER_DECISIONS.md`).
