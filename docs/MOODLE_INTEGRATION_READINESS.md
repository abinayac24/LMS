# Moodle integration readiness

Status of this document: **assessment and proposal, written 7 Dec 2026.** It changes no code, schema, dataset or
container. Nothing in it is approved by the project owner; every decision in section 13 is **pending**.

> **Current status (8 Dec 2026): read sections 19 to 33 first (33 = UAT execution request: preconditions unmet, nothing executed; 32 = one-hour run: UAT BLOCKED, preflight only; 31 = controlled UAT preparation and owner decision tracking, docs only; 30 = controlled UAT final hardening: retry UX, admin mobile, faculty permission matrix, regression; 28 = Phase 2 acceptance gate and status classification; 29 = UAT polish: failure/retry, faculty, mobile, performance, owner decision summary, real-backup checklist); the owner sheet is docs/OWNER_DECISIONS.md; 22 is the release gate, 23 the release-candidate validation, 24 the production authorization record (runbook: docs/PRODUCTION_DEPLOYMENT_RUNBOOK.md).** Sections 1-18 are the historical assessment and the
> phase notes; where they say that no scanner is installed, that classification is not protected, or that no
> quarantine exists, they are **superseded** by sections 19-20 (ClamAV is deployed and was run for real; the
> classification, approval, revocation and quarantine controls are implemented and tested). Sections 13-14 (owner
> decisions, real-backup gate) are still current.

Labels used throughout:

| Label | Meaning |
|---|---|
| **Implemented** | present in the repository |
| **Verified** | covered by a passing test or a recorded check (synthetic data only unless stated) |
| **Proposed** | a design, not built |
| **Blocked** | cannot proceed until an input or an approval arrives |
| **Unsupported** | deliberately not handled; reported, not converted |

Sources reviewed: `docs/UNIVERSAL_CONTENT_INGESTION_ARCHITECTURE.md`, `datasets/MOODLE_INGESTION_PROPOSAL.md`,
`datasets/tools/moodle_converter/README.md`, and (read-only) the catalogue, Dataset Setup, import and worker code under
`backend/app/modules/lms/` and `backend/app/workers/`.

## 0. Summary

- The offline converter is **implemented and verified on synthetic backups** (109 offline tests; deterministic within Python 3.12.16; its output passes the importer's own database-free validation).
- It has **never been run on a real Moodle backup**. That validation is **blocked**: no authorised `.mbz` has been supplied (section 14).
- **No Moodle-derived package has been imported into any database, tenant or institution.**
- A converted package is an ordinary **native, format 1.0** package. The existing catalogue, Dataset Setup and tenant import engine can already carry it unchanged. What is missing is not an import path but **governance**: source, rights and review information that the catalogue can show and enforce (sections 9 and 12).
- Not production-ready.

## 1. Converter capabilities and limitations

**Implemented and verified (synthetic):**

- Moodle 2+ whole-course backups (`.mbz`, gzip tar or ZIP) to a format 1.0 ZIP, SHA-256 sidecar and a JSON/Markdown conversion report.
- Mappings for course, sections, page, label, book, resource, folder, url and assign-as-text (section 3).
- Archive and XML hardening (README sections 7 and 8), staged publication with cleanup on failure, exit codes 0 to 4, deterministic output, privacy refusal and redaction, COMPLETE/INCOMPLETE accounting.

**Limitations (observed or known):**

- Real-backup compatibility is **unverified**: Moodle versions and plugin layouts may differ, and the user-data file list was written from the Moodle layout as understood.
- Assessments, forums and other collaborative activities, SCORM/H5P/IMS, LTI and unknown plugins are **unsupported** and only reported.
- Moodle completion, restrictions, dates, grades and groups are not carried over. Multilang spans and Moodle filters are not applied.
- `netguard` is a tripwire, not a sandbox; the container boundary (`--network none`) is the control.
- Redaction covers e-mail addresses only.
- It is an internal tool run by an operator by hand. There is no service, queue or UI.

## 2. Package format 1.0 compatibility

- **Implemented/Verified:** output is format 1.0. Extra metadata lives only in `extensions.agnohireIngestion` (source label `backup-<sha256[:12]>`, converter, rights if supplied, review `pending`, per-lesson and per-file source, unsupported records).
- **Verified:** `tests/test_importer_compat.py` replays the importer's real database-free validation (catalogue `_check_package`, `inspect_archive`, `parse_manifest`, `check_manifest`, extraction and magic-byte checks) on converter output, on the existing PYF-101 package, and rejects four deliberately broken variants. It skips (does not pass) if the backend source is absent.
- **Observed:** the importer **stores nothing** from `extensions` (`import_format.py`: "stored nowhere, never interpreted"). So provenance, rights, review state and unsupported records exist only in the package and the report, never in a tenant row (D8).
- **Blocked:** format 1.1 (first-class `source`, `rights`, `unsupported[]`) is not approved, and would be an importer change.
- The importer rejects keys such as `owner` and `authorization` anywhere, including inside `extensions`, which is why rights use `rightsHolder`, `grantReference` and `grantScope`.

## 3. Moodle to AgnoHire content mapping

| Moodle | Package | Status |
|---|---|---|
| course names, summary | course title, code, description | Implemented, verified (synthetic) |
| section | module; section summary becomes a lesson | Implemented, verified |
| page, label | text lesson; images become file resources | Implemented, verified |
| book | one lesson per visible chapter; hidden chapters excluded and noted | Implemented, verified |
| resource, folder | document / video / text lesson with files attached | Implemented, verified |
| url | link lesson (https only); YouTube/Vimeo become video lessons | Implemented, verified |
| assign | partial: instructions and attachments only | Implemented, verified |
| quiz, question bank | none | **Unsupported** (reported) |
| forum, chat, choice, feedback, survey, wiki, data, workshop, glossary | none | **Unsupported** (reported) |
| scorm, h5pactivity, imscp, lti, bigbluebuttonbn | none | **Unsupported** (reported) |
| lesson, subsection, unknown plugins | none | **Unsupported** (reported) |
| `.c .h .py .java` source files | none | **Blocked** by D3 (refused as `FILE_TYPE_NOT_ALLOWED`) |

Statuses per item are `converted`, `partial` or `unsupported`; the report banner is COMPLETE only when every item is `converted` and there are no structure issues.

## 4. Provenance and copyright requirements

- **Implemented:** rights are recorded only from an operator-supplied `--provenance` JSON and are never invented or verified. Review is always `pending`.
- **Proposed (not approved, D2):** for any non-native source or third-party material, require licence, licence URL, rights holder, attribution, a written grant reference and grant scope, and a named reviewer before the catalogue will list the package.
- **Not provided by the tool:** any statement that a backup may lawfully be reused. Moodle's own author and licence fields are not trusted or copied.
- **Gap:** nothing in the current catalogue reads or enforces rights or review (section 12).

## 5. Privacy and personal data

- **Implemented/Verified:** the converter refuses backups that contain user records (settings, `users.xml`, enrolments, role assignments, user files, and user-data XML files even when `users=0`), redacts plain-text e-mail addresses (policy `2026-12-privacy-1`), keeps documentation domains and e-mail inside code, never copies author names, and keeps the backup file name out of every output.
- **Not covered:** phone numbers and other identifiers are not detected; text inside images or binary files is not inspected; redaction is a pattern match, not a guarantee.
- **Pending owner approval:** the e-mail redaction policy and the phone/identifier policy (section 13).

## 6. Malware scanning

- **Not implemented (D7).** The converter checks file type allow-list and magic bytes only. A package could still carry a malicious but well-formed PDF or Office file.
- **Proposed:** an approved offline scanner (for example ClamAV in the sandbox image) run on extracted files before packaging and again on the package, with its version, signature date and result recorded in the review file. A package with no scan record is not catalogue-eligible.
- **Blocked:** choosing and approving the scanner.

## 7. Unsupported-activity review process (D5)

- **Implemented:** every unsupported or partial item is recorded once in the report and in `extensions`, with reason, severity and recommended action. No learner-visible placeholder is created.
- **Proposed:** a reviewer disposition for each item (`accepted-as-omitted`, `recreate-manually`, `summarised-by-reviewer`), recorded in a `review.json` beside the package, with a named reviewer and date. A package whose report is not COMPLETE needs every item dispositioned before it is eligible.
- **Unsupported:** automatic conversion of quizzes or question banks. Extraction of question content would need separate approval.

## 8. Video providers and institution opt-in (D4)

- **Implemented:** embeds convert to link or video resources, never iframes. Only https links are accepted.
- **Proposed:** rendering a player is opt-in per institution, off by default, from structured data only, with an approved provider list (`youtube-nocookie.com`, `player.vimeo.com` in the architecture document), a click-to-load facade, and matching CSP `frame-src` entries.
- **Blocked:** approval of providers and of the institution setting. No frontend work is part of this milestone.

## 9. Catalogue integration architecture

Target (unchanged, no Moodle-specific import path):

```
Moodle backup -> offline converter -> standard AgnoHire course package (format 1.0)
  -> shared dataset catalogue -> existing Dataset Setup -> existing tenant import engine -> student experience
```

Principles: one package format, one shared catalogue, one import engine, no college-specific code, manual course creation untouched, new sources added as adapters that emit the same package.

**Audit result (read-only, 7 Dec 2026):**

Reusable as-is (**Implemented**):

| Need | Existing component |
|---|---|
| discover packages | `services/dataset_catalog.py` (`_scan`, `_entry`; roots `courses/`, `coding/`, legacy flat) |
| descriptive metadata | optional `catalog.json` (title, courseCode, description, subject, level, version, tags, category, provider, dependencies, package) |
| integrity and validity | sidecar SHA-256 equality plus `_check_package` (`inspect_archive`, `parse_manifest`, `check_manifest`); `import_ready` only when both pass |
| provider extensibility | `services/dataset_providers.py` registry; `native_course` is the only importing provider |
| browse | `catalog_api.py` (`GET /dataset-catalog`, `/{key}`, `/dataset-providers`), `DatasetCatalogPanel.tsx` |
| selection, preview, start, retry | `services/dataset_setup.py`, `dataset_setup.py` router, `services/dataset_selection.py` |
| the import | `workers/dataset_setup.py` calling `validate_package` / `import_course_package` (draft course, manual publish) |
| duplicate prevention | `UNIQUE (tenant, domain, dataset_key)` on `dataset_setup_items`, per-tenant lock, `COURSE_CODE_EXISTS` |
| versions | newer SHA shows `updateAvailable`; `update_copy` runs import the newer package as a separate draft course (`services/dataset_runs.py`, `compare_update`) |
| history and failures | `dataset_setup_runs` (migration 0021), item `error` codes, `PROCESSING_STALLED`, retry from the state reached |
| isolation | tenant-owned rows under forced RLS; catalogue is platform data; the worker binds the tenant first; suspended tenants are refused |
| student visibility | `learning_rules.py`: published course, active student, active enrollment in an assigned batch or section; imports are drafts, so nothing is visible until staff publish and assign |

Genuinely missing (**Proposed**):

1. A **source marker** in `catalog.json` (for example `source: {type: "moodle_backup"}`) so the catalogue knows a package is converted. Provider stays `native_course`.
2. A **review and rights record** the catalogue can read: `review.json` beside the package (reviewer, date, rights fields, scan record, per-item dispositions, report hash).
3. An **eligibility gate**: for a package with a non-native source, `import_ready` also requires an approved `review.json` whose package SHA-256 equals the catalogue package. Today there is no review gate at all; any folder with a valid ZIP and sidecar is offered.
4. **Surfacing** of the conversion report summary (COMPLETE or not, counts of partial and unsupported items, rights, review state) in the catalogue detail and the Dataset Setup preview. Today `extensions` are ignored, so none of it is visible.
5. A **converter handoff step** that writes the folder layout the catalogue expects (`datasets/courses/<key>/dist/` plus sidecar, optional `catalog.json`). Today this is manual via `build_dataset.py` (D2 and D3 interplay).
6. **Persisted provenance in tenant rows** (D8). This is an importer and schema change, needs its own approval, and is not required for the first catalogue integration.

Not needed: a Moodle provider, a Moodle import worker, a new tenant table, or any change to the existing importer.

## 10. Tenant import workflow (proposed end state)

1. Operator converts an authorised, user-data-free backup offline, then reviews the report and package.
2. Reviewer records `review.json` (rights, scan, dispositions). Package, sidecar, `catalog.json` and `review.json` are placed in a new `datasets/courses/<key>/` folder by a human (the converter does none of this).
3. The catalogue lists the entry only if checksum, package validation and, for converted sources, the review gate all pass. The detail view shows source, rights, review state and the unsupported summary.
4. An institution admin (`course.create`, plus `course.content.manage` to start) selects it in Dataset Setup, reviews the preview, and starts the import.
5. The existing worker imports a **draft** course in that institution only. Staff review, publish and assign it as for any course. Students see nothing earlier.
6. A manual course is created exactly as today; nothing here changes it.

**Blocked:** every step after 1 until the owner approves D2, D5 and D7 and the privacy policy.

## 11. Duplicate and version handling

- **Reuse:** one item per tenant, domain and key; a second start is refused or reuses the stored package; a newer SHA is offered as a separate draft copy through `update_copy`; the original course, progress and enrollments are never touched.
- **Requirement for converted sources:** each conversion needs a stable `--key` and version; a re-conversion of the same backup with the same options yields the same SHA-256 (verified in one environment), so an identical re-run is not a "new version". A changed converter version or a changed backup changes the SHA and is a new version.
- **Open question for the owner:** whether a conversion produced by a newer converter from the same backup counts as an update. Proposed: record `converterVersion` in `review.json` and treat it as informational only.

## 12. Required verification before integration is accepted

**Automated (proposed unless stated):**

- **Verified now:** the converter's 109 tests, including importer-compat and PYF-101 control.
- Catalogue unit tests: a converted package without `review.json` is listed but not import-ready; with a mismatching review hash it is not import-ready; with approved review it is; native packages are unaffected (PYF-101 stays import-ready).
- Catalogue API test: source, rights, review state and unsupported summary appear in the detail; no personal data or backup file name appears.
- Integration (database tests on the dedicated test database only): import of a synthetic converted package through the existing Dataset Setup path into two institutions; independent drafts; duplicate start refused; update copy; failure and retry; student cannot see the draft; RLS isolation unchanged.
- Re-run the existing dataset-catalogue, selection, setup and history suites unchanged.

**Browser (proposed):** catalogue card and details dialog show source, review and unsupported counts; Dataset Setup preview shows the INCOMPLETE warning; a non-reviewed entry cannot be selected; desktop and mobile; student view of an imported and published course.

## 13. Outstanding owner approvals (all PENDING, none approved)

| # | Decision | Current behaviour | Recommendation (not a decision) | Impact if approved | Cannot proceed without it |
|---|---|---|---|---|---|
| D1 | `defusedxml` for the offline converter | stdlib parser, DTD refusal confirmed by an expat probe, size/depth limits | approve for the converter only, pinned and hash-checked, or explicitly accept stdlib-only | adds one tool dependency; backend unchanged | nothing; it is a choice between two safe options |
| D2 | provenance, licence and written rights-holder permission | operator-supplied only; never verified; review `pending` | mandatory rights record and grant reference for every non-native source | enforced by the catalogue gate; more authoring work | cataloguing any Moodle-derived package |
| D3 | download-only `.c .h .py .java` | refused (`FILE_TYPE_NOT_ALLOWED`) | approve as download-only text types, four extensions first | changes the shared file allow-list and previews (backend), the packer and the standard | Moodle courses that ship source files |
| D4 | embedded video, institution opt-in, approved providers | links and video resources only, no iframes | opt-in per institution, off by default, two named providers, click-to-load | CSP, a setting, a frontend component | in-portal playback |
| D5 | unsupported-activity reporting and reviewer decisions | reported only; no placeholders | report plus a reviewer disposition per item; no learner placeholders | review gate and UI surfacing | cataloguing an INCOMPLETE conversion |
| D6 | retention and deletion of original backups | the converter never copies, moves or deletes it | store outside the repository and `datasets/`, fixed retention, deletion on grant expiry, never commit | an operating procedure | handling any real backup beyond one conversion |
| D7 | malware scanning | none | approved offline scanner with recorded result | scanner in the sandbox image | any non-synthetic backup entering a shared path |
| D8 | database provenance and rights metadata | not stored (importer ignores `extensions`) | store in a reviewed migration, shown as attribution | importer and schema change; separate approval | learner-visible or tenant-visible attribution |

**Privacy decisions also pending:**

1. **E-mail redaction policy** (`2026-12-privacy-1`): redact plain-text addresses by default; keep documentation domains and addresses inside code; `--email-policy keep` is an operator opt-out that is still reported. Approve, change or reject.
2. **Phone numbers and other personal identifiers:** not detected today. Options: leave undetected with mandatory human review; add detection and accept false positives in teaching text; or refuse backups that contain them. No option is selected.

Silence is not approval. Nothing in this repository treats any of the above as approved.

## 14. Real-backup validation gate

**Status: BLOCKED.** No `.mbz` has been supplied, found or created for this purpose, and none was downloaded.

Conditions to lift the block (all required):

1. The backup's path is named by the owner.
2. The owner states in writing who owns the course and that its use is authorised.
3. The owner states the backup contains no personal or student data, or that it was removed.
4. An offline inspection (archive listing, settings, user-data XML names, e-mail and phone scan of text content) finds no personal data. `users=0` alone is not proof.
5. The conversion runs offline in a container with `--network none`, output outside `datasets/`, original untouched, nothing imported.

If step 4 cannot establish privacy, the backup is not processed.

## 15. File-by-file plan for the next milestone (proposed, requires approval)

Milestone: **catalogue governance for converted packages.** No migration, no importer change, no Moodle import code.

| File | Change |
|---|---|
| `backend/app/modules/lms/services/dataset_catalog.py` | read optional `source` from `catalog.json`; read `review.json`; add `CatalogEntry` fields (`source`, `review`, `unsupported_summary`); add problems `REVIEW_MISSING`, `REVIEW_NOT_APPROVED`, `REVIEW_HASH_MISMATCH`, `RIGHTS_MISSING`; make `import_ready` require an approved matching review when a non-native source is declared; native packages unaffected |
| `backend/app/modules/lms/catalog_api.py` | expose `source`, `review`, rights summary and unsupported summary in list/detail schemas; never the backup name |
| `backend/app/modules/lms/services/dataset_setup.py` | include the INCOMPLETE and unsupported summary in `preview_selection` (read-only); the gate itself is already enforced through `import_ready` |
| `frontend/src/features/lms/DatasetCatalogPanel.tsx` | show source, review state, rights, unsupported counts in cards and details |
| `frontend/src/features/lms/DatasetSetupPage.tsx` | show the INCOMPLETE warning in the review dialog |
| `datasets/PACKAGE_STANDARD.md` | document `catalog.json` `source` and `review.json` (documentation only) |
| `datasets/tools/moodle_converter/` | write a draft `review.json` template (status `pending`, no approvals) next to the report; no change to package format |
| tests | `backend/tests/test_dataset_catalog_units.py` (gate, hash mismatch, native unaffected), `backend/tests/integration/test_dataset_catalog_api.py` (detail fields), a new integration test for importing a synthetic converted package through Dataset Setup, converter tests for the template |

Prerequisites: D2, D5, D7 and the privacy policy approved; at least one real-backup validation (section 14) so the mappings and the user-data file list are checked against reality.

Explicitly **not** in that milestone: D3 file types, D4 video player, D8 schema, any change to `import_course.py` or `import_format.py`, any external provider.

## 16. Integrity statement

This document was written without running the converter, contacting a database, Redis or any container, installing anything, or changing any application, dataset, migration or test file.

## 17. Phase 2: shared catalogue governance and approval gate (implemented, synthetic-tested only)

Status: implemented and tested with SYNTHETIC packages. Not production-ready. No real Moodle backup has been converted or imported, and Moodle compatibility is unverified.

**Contract.** An externally sourced package is blocked from Dataset Setup until a separate `review.json`, bound to the exact package SHA-256, is approved. A package is treated as external (fail closed) when `catalog.json` declares a `source`, when `review.json` exists, or when its manifest carries `extensions.agnohireIngestion`. Native packages (PYF-101, JAV-101, C-101) carry none of these and are exempt and unchanged. Caveat: whoever can write to `datasets/` and strips every marker makes a package look native, so write access to that folder is part of the trust boundary.

**Enforcement.** Server-side, in `services/dataset_catalog.py`: the `GOVERNANCE_*` problem codes make `CatalogEntry.import_ready` false. Every Dataset Setup path (listing as importable, preview, start, retry, update-copy) already consults `import_ready`, so a blocked package cannot be selected or started even by a direct API call. Blocked entries stay listed with readable reasons. The UI only displays the verdict.

**Gates** (each approved, pending or blocked; states only escalate): rights (D2: source id, rights holder, licence, written grant reference, grant scope), malware (D7), privacy, unsupported activities (D5), completeness, integrity. Overall status: `not_required`, `approved`, `pending`, `blocked`, `stale` (review bound to a different ZIP), `invalid` (malformed, tampered or contradictory).

**Review lifecycle.** The converter writes `review.template.json` (all decisions pending, malware pending, no seal) next to the package and can never approve. A human completes it, the operator runs `datasets/tools/governance_review.py scan` (ClamAV) and `seal`, and the file is placed as `review.json` beside the ZIP. Replacing the ZIP makes the review stale; a new review is required. The seal (`integrity.recordSha256`) detects edits after approval. It is an integrity check, not authentication; the reviewer name is free text.

**Malware scanning (operational blocker).** Only ClamAV is on the approved list (a code constant in `dataset_governance.py`; confirming or extending it is an owner decision). No scanner is installed in this environment and none was installed, so no real scan has been run. Until an operator provides ClamAV offline, no external package can pass the malware gate. File-type and magic-byte checks do not count as a scan. Scan evidence is operator-attested.

**Privacy.** Policy `2026-12-privacy-1`: emails redacted by default (documentation domains and code examples kept); `--email-policy keep` is an explicit opt-out that is recorded and must be justified in the review. Phones, national ids (PAN, SSN, Aadhaar-like), payment cards (Luhn) and labelled roll/student/employee numbers are detected and flagged for human review, never auto-deleted, and findings store kind and location, not the value. Detection is heuristic: a missing finding is not proof of no personal data, and unresolved findings block approval.

**Unsupported activities.** Every unsupported activity gets an id (`U001...`) and needs a reviewer disposition (`accepted_limitation` with a note, `remediation_required`, `rejected`); pending items block approval. No learner-facing placeholders.

**Known limits.** A course already copied into a tenant before a review is revoked is not recalled. The catalogue cache key is path, size and mtime (pre-existing). No browser or rendered-component test of the new UI was run (type-check and a pure display-model test only).

**Still pending owner decisions (not implemented):** D3 programming source files, D4 embedded video, D6 backup retention, D8 database provenance storage. D1 is decided: keep the stdlib XML parser.

**Still required:** validation with a real Moodle backup, a real offline scan, and owner confirmation of the scanner list.

## 18. Phase 3: authenticated approval, protected classification, server scan, revocation (implemented 7 Dec 2026)

This section supersedes the parts of section 17 that said the reviewer name is free text, that scan evidence is only operator-attested, and that markers in a writable folder decide whether a package is external.

**What changed.** `review.json` is now only the reviewer's worksheet. A package is importable only when ALL of these hold: every review.json gate is approved, the server holds a CLEAN scan of the exact package SHA-256, and an authenticated platform reviewer's newest decision for the key is an approval bound to that SHA-256 and to the digest of the current review record. Editing either the ZIP or the review after approval makes the approval stale. The seal still detects edits; it is not identity.

**Trusted store (migration 0022, additive).** Three append-only platform tables: `dataset_source_registrations`, `dataset_scan_records`, `dataset_review_decisions`. Forced RLS: anyone may read (the catalogue needs the verdict), INSERT only while the platform flag is set (authenticated platform admin), no UPDATE/DELETE/TRUNCATE for any role (policy absence + trigger). Reviewer id, e-mail snapshot, reason and time are stored on every decision. No tenant data lives there.

**Who may review.** An authenticated platform administrator (the existing platform identity, `require_platform_admin`); tenant users, Institution Admins and students get 401 on every route. There is no finer reviewer role: every platform admin is a reviewer. A separate reviewer permission is a possible later refinement, not built.

**Routes** (`/api/v1/platform/dataset-governance`): `GET ""`, `GET /{key}/history`, `POST /{key}/register`, `POST /{key}/scan`, `POST /{key}/decision` (`approved|rejected|revoked`, reason required), `GET /{key}/affected`, `POST /{key}/quarantine`. Each write is also audited in `platform_audit_events`.

**Operating procedure.** (1) Place the converted package, sidecar and completed, sealed `review.json` in the dataset folder. (2) `register` the key as `external` with source type/reference (permanent). (3) `scan` (needs ClamAV, see below). (4) `decision: approved` with a reason. The package then appears import-ready for every institution. Approving is refused unless the key is registered, the review gates pass and the scan is clean.

**Protected classification.** The registry is authoritative. A registered external key is governed even if its manifest, catalog.json and review marker are all removed; a source declared in review.json or catalog.json that differs from the registered one makes the review invalid. Optional strict mode (`DATASET_CLASSIFICATION_STRICT=true`, default off) blocks any package that is neither registered external nor a registered native SHA-256 pin. Residual risk with strict mode off: a package that was never registered and carries no marker is treated as native, and someone with write access to `datasets/` can create one. Turn strict mode on after registering the native packages (PYF-101, JAV-101, C-101) to close this.

**Malware scanning.** The server extracts the package contents into a temporary directory (path, link, size and entry limits) and runs ClamAV on the extracted files; results are `clean`, `infected`, `failed`, `unavailable` or `inconclusive` and are stored with scanner name, version, counts, evidence and time. Only `clean` can lead to approval. Configuration: `MALWARE_SCANNER` (`clamav`|`disabled`), `MALWARE_SCANNER_BIN`, `MALWARE_SCAN_TIMEOUT_SECONDS`. OPERATIONAL BLOCKER: no ClamAV exists in the backend image or anywhere in this environment, and none was installed (this needs a dependency/image decision and a virus-definition update process). Until then every real scan records `unavailable` and nothing external can be approved. All scanner tests use clearly labelled stand-in executables; no real scan has ever run here.

**Revocation.** A `revoked` decision takes effect on the next catalogue read (nothing is cached; package validation is cached by content hash, not path/mtime). Future selection, preview, start, retry and update-copy are refused. A job queued before the revocation is stopped by the worker (`GOVERNANCE_BLOCKED`), which re-checks the trusted store right before importing and does not need the dataset folder. Copies already imported are never changed silently: `GET /{key}/affected` lists them per institution, Dataset Setup shows "Approval revoked" on those history rows, and `POST /{key}/quarantine` (platform admin, explicit, per institution, reason required, audited) archives that institution's course: learners lose access and publishing is blocked, nothing is deleted. Limitation: institution staff with course permissions can restore an archived course; quarantine is an audited operational control, not a lock.

**Verification status.** Backend unit tests, integration tests (isolated `lms_test`), converter suite, TypeScript, production build, and a real Chrome walkthrough (desktop 1440 px and mobile 390 px) of Dataset Setup against an isolated stack (database `lms_verify`, own Redis, synthetic packages, stand-in scanner) passed. Synthetic only: no real Moodle `.mbz` has been converted, scanned or imported, so Moodle compatibility is NOT verified.

**Database.** Migration 0022 is in `alembic/versions/`. Applied to `lms_test` (rebuilt by the suite) and the isolated `lms_verify` database. The live `lms` database is still at 0021 and gets 0022 the next time the backend container starts; it is additive. Until then the live catalogue treats the registry as empty (native packages unaffected, external ones stay pending).

**Still open:** a real ClamAV deployment and definition-update process; a real `.mbz` run; a dedicated reviewer permission; a persistent quarantine flag that tenant staff cannot lift; owner decisions D3, D4, D6, D8.

## 19. Operational completion (7 Dec 2026)

Status words used here: **implemented** = code exists and automated tests pass; **operationally verified** = it was run for
real in this environment and the evidence is recorded below; **externally blocked** = needs something outside this repository.

### 19.1 ClamAV (operationally verified in the local Docker environment)
* **Service**: `clamav` in `docker-compose.yml` and `docker-compose.prod.yml`, image `clamav/clamav:${CLAMAV_TAG:-1.4}` (the
  maintained official image; clamd + freshclam). Not published on any host port: only containers on the compose network reach
  clamd (3310). Memory limit 3 GB (it loads all signatures); first start takes a few minutes while definitions load.
* **Definitions** persist in the named volume `clamav_db` (`/var/lib/clamav`). **Update process**: freshclam runs inside the
  container (`FRESHCLAM_CONF_Checks=12`, i.e. every two hours); the engine reloads definitions on its own. Check the state with
  `docker compose exec clamav clamdscan --version` (prints `ClamAV <engine>/<definition no.>/<definition date>`). To move to a
  newer engine release change `CLAMAV_TAG` and `docker compose up -d clamav` (the volume is kept).
* **Backend integration** (`services/malware_scanner.py`, `MALWARE_SCANNER=clamd`, `MALWARE_CLAMD_HOST=clamav`,
  `MALWARE_CLAMD_PORT=3310`): the package ZIP is safely extracted (existing limits) and every non-empty extracted file is streamed
  to clamd with INSTREAM over the internal network (no shared filesystem, no scanner binary in the backend image). The scan
  record stores scanner name, `ClamAV <engine>/<definition no>/<definition date>`, files scanned, detections, UTC `scannedAt`.
  The older `clamav` CLI mode and `disabled` remain available through `MALWARE_SCANNER`.
* **Fail closed**: daemon unreachable, wrong banner, error reply (for example "size limit exceeded"), timeout, unsafe archive or a
  scan that did not cover every extracted file is `unavailable` / `failed` / `inconclusive`; only `clean` can lead to an approval.
* **Evidence (real execution, 7 Dec 2026, engine ClamAV 1.4.7)**
  * clean test archive: `clean`, 2 files scanned, definitions 28203 (6 Dec 2026 06:28:47);
  * archive containing the standard EICAR test string (assembled in memory, never stored): `infected`,
    signature `Eicar-Test-Signature`, file `files/test.txt`;
  * with the clamav container stopped: both archives `unavailable` ("scanner daemon is not reachable"), never `clean`;
  * the three real native packages scanned `clean` (C-101: 95 files, JAV-101: 79, PYF-101: 88), definitions 28204
    (7 Dec 2026 06:25:44), i.e. freshclam had already refreshed the definitions inside the volume between runs.
  A clean scan shows that ClamAV found no known signature. It is not proof that a package is harmless.

### 19.2 Real Moodle validation (externally blocked)
No authorised, user-data-free Moodle `.mbz` backup exists on this machine or in the repository (searched Downloads, Desktop,
Documents and the project tree on 7 Dec 2026). Nothing was invented. Real Moodle compatibility is therefore **not claimed**; the
converter has been exercised only on synthetic backups (135 converter tests). To unblock: supply an authorised backup that
contains no learner data (course content only), register it as an external source, run the converter, and review the report.

### 19.3 Native packages and strict classification (operationally verified)
`python -m app.scripts.register_native_datasets` (dry run by default, `--apply` to write, idempotent) pins a native package by the
SHA-256 it computes from the file. A pin is per package version: a new version needs a new reviewed pin. Pins are attributed to a
**disabled, non-login** platform-admin row (`system-native-baseline@agnohire.invalid`, unusable hash); the operator name is in
the reason text. Applied to the live local database on 7 Dec 2026: PYF-101 `6018675c…5cfd`, JAV-101 `7535115b…4b03`,
C-101 `866bd31d…4ef3`. With `DATASET_CLASSIFICATION_STRICT=true`, checked against a migrated copy of the live data: before the pins all
three were blocked (`GOVERNANCE_UNCLASSIFIED`), after the pins all three were import-ready; an unregistered or changed package
stays blocked. Strict mode is still **off** by default; switching it on is an owner decision after every other legitimate native
package has been pinned.

### 19.4 Migrations 0022 and 0023 (applied to the live local database on 7 Dec 2026)
Review notes: both are additive (new tables plus one trigger on `courses`); no existing row is touched; `lms_app` can only
SELECT/INSERT the new tables; update/delete/truncate are refused for every role. Two points to know: (1) the governance tables
have a world-readable SELECT policy (the catalogue must read verdicts inside a tenant request), so the reviewer's e-mail snapshot in a
decision is visible to tenant-side code paths; (2) downgrade drops the tables, which loses review evidence and quarantine history
(tenant data is not touched).
Procedure followed: verified fresh `pg_dump -Fc` (`_ops-backups/20261207-fresh/`, SHA-256 `0bc6df55…0167`, restored into a scratch
database with identical row counts and hashes) → dry-run `alembic upgrade head` on a restored copy (0021 → 0023, then pins) →
`alembic upgrade head` on live → pins → fingerprints of tenants, courses, modules, lessons, users, files and audit identical.
Roll-back: restore the verified dump into a new database and repoint `DATABASE_URL`; do not run `alembic downgrade` on live.

### 19.5 Quarantine permissions (implemented, tested)
Revocation blocks future imports immediately. Content already imported is handled by an explicit platform action, never silently:
`POST /platform/dataset-governance/{key}/quarantine` archives the institution's copy and appends a `quarantined` row to the
append-only `dataset_quarantines` log (migration 0023). A database trigger on `courses` then refuses any change of `status` away
from `archived` while the latest log row is `quarantined`, for every role and every code path (the restore and publish endpoints
also answer 409 `COURSE_QUARANTINED`). Only `POST .../release-quarantine` (platform administrator, written reason) lifts it, and the
course then stays archived until the institution restores it itself. The institution cannot write or erase the log; one
institution never sees another's rows. Nothing is deleted.

### 19.6 Test status (7 Dec 2026)
Backend unit 312 passed; converter 135 passed; frontend `tsc` clean, production build OK, 8 governance tests passed; integration
results are in the final report. Previously failing dataset-folder test: it asserted that `python-fundamentals` was the only
package. `c-programming` (C-101) and `java-basics` (JAV-101) now exist under `datasets/courses/` and are valid, so the test now
pins all three keys, codes, versions and digests exactly (stricter, not weaker).

## 20. Closure record (8 Dec 2026)

Vocabulary: **implemented** = code exists and its automated tests pass; **verified** = executed for real or by a named
test run with the result recorded here; **pending** = not done. Synthetic and real-Moodle evidence are kept apart.

### 20.1 Status

| Area | State |
|---|---|
| Offline converter, package format, catalogue integration | implemented, verified on **synthetic** Moodle backups only (135 converter tests) |
| Governance gates, authenticated approval, protected classification, revocation, quarantine | implemented, verified (unit + integration, see 20.5) |
| ClamAV scanning | implemented, verified in the local Docker environment (section 19.1) |
| Native packages PYF-101, JAV-101, C-101 pinned | verified on the live local database (19.3) |
| Worker end-to-end (real ARQ worker) | verified, repeatable (20.2) |
| Strict classification | implemented, readiness verified; **not enabled** (20.3) |
| **Real Moodle compatibility** | **PENDING** (20.4); no real backup was available, nothing was claimed or fabricated |
| Production release | **not claimed**; blockers in 20.7 |

### 20.2 Worker E2E: repeatable command
`bash infra/test/run-worker-e2e.sh` (extra arguments go to pytest). It starts a dedicated Redis container, a dedicated storage
volume and a dedicated worker built from the project image running `app.workers.settings.WorkerSettings`, all named with a unique
run id and labelled `com.agnohire.lms-e2e=<run id>`. The test database is the isolated `lms_test` on the compose Postgres (the
suite rebuilds it and refuses any other database name). The worker idles until the revocation test writes a marker, so that
test proves the worker re-checks governance for a job queued before the revocation. The script checks the worker's effective
`DATABASE_URL`/`REDIS_URL` and aborts (exit 90/91) unless they are `lms_test` and the dedicated Redis. `IMPORT_E2E_WORKER=1`
is passed only to the pytest container. On any exit (also Ctrl-C) it removes exactly the containers and the volume that carry
its own label; nothing else is touched. Run 8 Dec 2026: 5 passed in 75.7 s, exit 0, no containers or volumes left behind, live
services and volumes untouched. Tests: `test_dataset_worker_e2e.py` (2: revocation recheck; one import, duplicate protection,
isolation) and `test_lms_import_worker_e2e.py` (3: validate, invalid package, import with retry after interruption). They skip
in a plain `pytest` run by design. The repository has no CI configuration, so nothing was wired into CI; the script is
CI-ready (needs Docker and the compose file) when a pipeline exists.

### 20.3 Strict classification: readiness, activation, rollback
State: **off** (`DATASET_CLASSIFICATION_STRICT` defaults to `false` in both compose files). Readiness check (read-only):
`docker compose exec backend python -m app.scripts.check_strict_readiness`. On 8 Dec 2026 against the live trusted store it
printed all three native packages importable now and with strict on (exit 0). Run with an additional unknown, marker-free
package in the folder, it reported `GOVERNANCE_UNCLASSIFIED` for that package and exit 1: unknown packages cannot bypass
strict mode. External packages are unaffected by the flag: they still need registered provenance, a review record bound to the
package SHA-256, an authenticated platform-admin approval and a clean server-side scan (tests in 20.5).
**Activation (owner approval required):** (1) run the readiness check, exit code must be 0; (2) set
`DATASET_CLASSIFICATION_STRICT=true` in the deployment `.env`; (3) `docker compose up -d backend` (recreates only the backend);
(4) confirm in Dataset Setup that PYF-101, JAV-101 and C-101 are still offered. **Rollback:** set the variable to `false` (or
remove it), `docker compose up -d backend`. Nothing is written to the database either way; pins and decisions are untouched.
Every new native package or version must be pinned first (`python -m app.scripts.register_native_datasets`, dry run by default).

### 20.4 Real Moodle backup: status and acceptance procedure
Search of the whole workspace on 8 Dec 2026 (`*.mbz`, `moodle_backup.xml`, names containing moodle/backup): **nothing found**.
No backup was downloaded and no conversion was run. Real Moodle compatibility stays **PENDING**.
Required input: a Moodle course backup `.mbz` (gzip-compressed tar produced by Moodle's "Course backup", Moodle 3.x or 4.x),
made **without user data** (the "Include enrolled users", user-data and logs options off), course content only, whose owner has
confirmed in writing that it may be used (conditions 1-3 of section 14). Acceptance procedure, in order: (1) section 14 offline
privacy inspection finds no personal data; (2) convert offline with `--network none`, output outside `datasets/`; (3) read
the conversion report: counts of modules, sections, lessons and resources against the source, every unsupported activity listed;
(4) a human completes `review.json` (rights, privacy, unsupported items); (5) register the source as external and run the
real-ClamAV scan through the platform API; (6) an authenticated platform admin approves; (7) import into an **isolated test
institution** and verify as a student in a browser (curriculum, text, images, files, links, progress); (8) record the
result here as a separate "real Moodle verification" entry. Until that entry exists, no statement of real compatibility is valid.

### 20.5 Security verification: where the evidence comes from
Run **again on 8 Dec 2026**: governance/authority/foundation/catalog unit tests (150 passed); integration
`test_dataset_governance_authority_api`, `test_dataset_governance_api`, `test_moodle_governed_e2e`,
`test_tenant_isolation_golden` (31 passed, 5 min 7 s); the worker E2E harness (5 passed); a live ClamAV scan (clean archive
clean, EICAR archive infected, definitions 28204; freshclam log shows the update check ran at container start and every
database was up to date). **Not rerun on 8 Dec** (no backend application code changed since): the complete 39-file suite
(316 passed, 3 skipped, 7 Dec 2026, exit 0), backend unit (312 passed, 7 Dec), converter (135, 7 Dec), frontend typecheck,
build and 8 governance tests, and the desktop/mobile Chrome walkthrough (20/20 each, 7 Dec). Mapping: scanner clean/infected
/unavailable (unit with an in-process daemon double, integration with stand-in and unreachable daemon, live ClamAV including
a stopped daemon on 7 Dec); authenticated approval, protected classification, revocation, quarantine (database trigger, 409 in
the API, direct SQL refused, institution cannot write or erase the log), duplicate import prevention, retry, cross-institution
isolation (authority/worker/golden suites); worker governance recheck (worker E2E, real ARQ worker). Quarantine release is a
platform-admin action with a written reason; institution staff cannot restore a quarantined course.

### 20.6 Owner decisions (none made; none implemented)
| ID | Controls | Blocks core Moodle integration? | Blocks production release? | Recommended decision by |
|---|---|---|---|---|
| D3 | download-only `.c .h .py .java` in the shared file allow-list | No (only Moodle courses that ship source files) | No, unless such courses are in the launch catalogue | before the first such course is catalogued |
| D4 | embedded video with per-institution opt-in and approved providers | No (links/video resources work today) | No (in-portal playback only) | before any course needs in-portal embeds; changes the CSP |
| D6 | retention and deletion of original backups | No for synthetic work | **Yes for any real backup** beyond one conversion | before the first real backup is handled |
| D8 | storing provenance and rights in the database (attribution shown to tenants) | No | Only if tenant- or learner-visible attribution is a release requirement | before a release that promises attribution; needs its own reviewed migration |
D1, D2, D5, D7 are covered in section 13 (D7: ClamAV is deployed; the owner still needs to confirm the approved-scanner list).

### 20.7 Production deployment requirements and known limitations
* **Not claimed:** production readiness, real Moodle compatibility.
* Needed before production: owner decisions D6 (and D7 confirmation); a real authorised backup run (20.4); `docker-compose.prod.yml`
  has the `clamav` service and variables but was only syntax-checked, not deployed; provide the clamav memory (3 GB limit) and
  outbound access for freshclam, and monitor that definitions stay current (`clamdscan --version`); decide whether to enable
  strict mode (20.3); back up the `clamav_db` volume is optional (definitions re-download), back up the database and `lms_files`
  as before; migrations 0022/0023 are applied only to the local database, so any other environment gets them at its next start
  (review the procedure in 19.4 first).
* Known limitations: a clean ClamAV result means no known signature was found, not that content is safe; scan and rights evidence
  is attested by authenticated reviewers, not verified against the original rights holder; the converter's coverage of Moodle
  activity types is limited to what the synthetic backups exercise; the platform admin console has no quarantine UI (API only);
  the one live platform admin account predates this work and the baseline-pin actor is a disabled system row.

## 21. Production-readiness hardening (8 Dec 2026)

Same vocabulary as section 20: **implemented**, **verified** (run, with the result recorded), **pending**. Section 21.9 separates tests
run in this session from earlier results and from what has not been run. Nothing here changes section 20; where this section is
newer, it wins.

### 21.1 Technical audit
No application defect was found in the existing implementation during this audit. Gaps found and their state:

| Finding | State |
|---|---|
| The quarantine capability had no screen (API only) | **fixed**: platform console page, section 21.2 |
| The scanner path had no operational self-test an operator can run after a deployment | **fixed**: `python -m app.scripts.scanner_selftest` |
| `.env.production.example` did not list the scanner and strict-mode variables | **fixed** (placeholders only) |
| `GO_LIVE.md` did not mention migrations 0022/0023 or the clamav service | **fixed** (pointer to this section) |
| The production backend runs `alembic upgrade head` when it starts, so a deployment migrates before anyone can look | **safeguard documented**: the backup in 21.4 is mandatory before `up` |
| No automated alert when ClamAV definitions go stale | **pending** (operational): check manually, see 21.4; a monitor needs an ops decision |
| `docker-compose.prod.yml` was never started (syntax and rendering only) | **pending**: first real deployment is the first real test |
| The platform token is kept in memory, so a page reload signs the platform administrator out | existing behaviour, unchanged |
| `release-quarantine` lifts every quarantined copy of that dataset in that institution, not a single course | existing API behaviour; the screen says so in the confirmation text |
| Quarantine is created only through the API (deliberate: a quarantine follows a revocation decision) | unchanged |

Local versus production compose (rendered with placeholder values on 8 Dec; nothing started): backend and worker receive the same
`MALWARE_SCANNER`, `MALWARE_CLAMD_HOST`, `MALWARE_CLAMD_PORT`, `DATASET_CLASSIFICATION_STRICT` (`false`), `STORAGE_LOCAL_ROOT` from
one shared environment block. Only the proxy publishes host ports (80/443); `clamav` publishes none. Differences that are
intended: production uses `restart: always`, four uvicorn workers and no source mounts; development mounts source and uses `--reload`.
The worker mounts no datasets folder in either file (governance is read from the database, not the folder). Neither file makes the
backend wait for ClamAV: until clamd is healthy a scan answers `unavailable`, which blocks approval (fail closed) and affects
no native import.

### 21.2 Quarantine console (implemented, tested)
Platform administrators only: `/platform/quarantine` ("Quarantine" in the platform sidebar). It shows each quarantined or earlier
released institution copy with institution, course, dataset, package digest, course status, the latest actor, time and reason, and an
expandable history (every event, oldest first). **Release** opens a dialog that states what it does and does not do, requires a written
reason (5 to 1000 characters, same rule as the server) and calls the existing `POST /platform/dataset-governance/{key}/release-quarantine`.
It never restores, publishes or deletes a course; after a release the course is still archived and the institution must restore it
itself. The list is read from the new read-only `GET /platform/dataset-governance/quarantines` (same platform-admin gate, one institution
at a time, no new permission, no migration). The screen always refetches when opened. States handled: loading, empty, error with retry,
forbidden ("You do not have access to this"), validation errors, release success. Tenant users and anonymous callers cannot read the
endpoint (401/403, tested). The database lock, append-only log, tenant isolation and audit rows are unchanged.
Verified in real Chrome on the isolated stack (isolated database, not live data): desktop 17/17, mobile 390 px 10/10, including a
release that left the course archived and an append-only log that kept every row. The error and forbidden states were simulated by
intercepting the request.

### 21.3 Strict-mode activation package (strict mode remains OFF)
Prerequisites and commands are in 20.3 (readiness check, `.env` change, backend recreate, rollback). Additions:
* **Pre-activation checks:** `check_strict_readiness` exits 0; `register_native_datasets` dry run reports every native package as
  already pinned; Dataset Setup lists PYF-101, JAV-101 and C-101; no other package is expected to be importable.
* **Post-activation checks:** run `check_strict_readiness` again (it prints the configured value `True`); open Dataset Setup and confirm the
  three packages are still offered; confirm an unpinned test package is shown as blocked (`GOVERNANCE_UNCLASSIFIED`); confirm one
  external package still needs its approval and clean scan.
* **Evidence on 8 Dec 2026:** the three pins match the package digests (`6018675c…`, `7535115b…`, `866bd31d…`); with an unknown marker-free
  package added, the readiness check reported it blocked (exit 1); the unit and integration suites for external packages (provenance,
  reviewer approval bound to the digest, clean server scan) passed again in section 21.9.
* The activation itself stays an explicit, owner-approved operation. It was **not** performed.

### 21.4 Production deployment checklist (nothing below was executed)
**Preflight**
1. Release artefact identified; the owner has approved the release (commits are not made by this work).
2. Host has 3 GB spare memory for `clamav`, disk for the definitions volume and outbound HTTPS to the ClamAV mirrors (freshclam).
3. `.env` (from `.env.production.example`) holds real secrets, `MALWARE_SCANNER=clamd`, `MALWARE_CLAMD_HOST=clamav`, `MALWARE_CLAMD_PORT=3310`,
   `CLAMAV_TAG` pinned, `DATASET_CLASSIFICATION_STRICT=false`. Do not paste secrets into tickets or logs.
4. **Backup, then verify:** `pg_dump -Fc` of the production database as the superuser (forced row-level security hides rows from other roles),
   plus the `lms_files` volume taken at the same time; record the SHA-256 of the dump; restore it into a scratch database and compare row counts
   and hashes of tenants, courses, users and files; record `alembic current`.
5. **Migration rehearsal:** run `alembic upgrade head` against the scratch restore (revisions 0022 then 0023). Both are additive; the only
   behavioural change is the trigger on `courses` that locks quarantined courses.
**Deployment**
6. `docker compose -f docker-compose.prod.yml pull`, then `up -d clamav`; wait until it is healthy (first start loads signatures for several minutes).
7. `up -d backend worker`. The backend applies the migrations at start, which is why step 4 comes first.
8. Pin the native packages: `register_native_datasets` (dry run), then `--apply --operator "<name and date>"`.
**Verification**
9. `/api/v1/health` is 200; `alembic current` is `0023`; `docker compose exec clamav clamdscan --version` prints the engine and definition date.
10. `docker compose exec backend python -m app.scripts.scanner_selftest` prints `SELFTEST OK` (clean clean, EICAR infected).
11. Stop the `clamav` container briefly and confirm the self-test now FAILS (fail closed); start it again and confirm it passes.
12. `check_strict_readiness` exits 0; Dataset Setup lists the three native packages; existing institutions still open their courses.
13. A platform administrator opens `/platform/quarantine` (empty state expected).
**Rollback**
14. Application problem only: redeploy the previous image. The migrations are additive and older code ignores the new tables; the quarantine trigger
    is harmless when nothing is quarantined.
15. Data problem: restore the verified dump into a NEW database and repoint `DATABASE_URL`. Do **not** run `alembic downgrade` in production
    (it drops the governance and quarantine history).
16. ClamAV problem: external packages cannot be approved while it is down; native imports are unaffected. No rollback of data is needed.
**Definition monitoring (pending ops decision):** freshclam checks twelve times a day. At least weekly compare the date printed by
`clamdscan --version` with today; alert if it is older than a few days (a log line `database is up-to-date` only means the check ran).

### 21.5 Worker E2E and CI readiness
The runbook is `infra/test/README.md`: prerequisites, the single command (`bash infra/test/run-worker-e2e.sh`), the environment it sets,
safeguards (worker uses `app.workers.settings.WorkerSettings`; isolated Redis, storage and `lms_test`; the script aborts if the worker
does not point at them; `IMPORT_E2E_WORKER=1` only in the pytest container), failure handling and label-scoped cleanup. Repeatability: the
harness ran from a clean state twice on 8 Dec 2026 (5 passed each time, no leftovers). **CI wiring is pending**: the repository has no CI
platform or configuration, so none was added.

### 21.6 Owner decision register (all four are open; none was made or implemented)
| | D3 download-only `.c .h .py .java` | D4 embedded video | D6 retention of original Moodle backups | D8 provenance stored in the database and shown |
|---|---|---|---|---|
| Decision needed | whether these four text types may be uploaded and served as downloads | whether in-portal video embeds are allowed | where originals live, for how long, who deletes them | whether rights/provenance become tenant data shown to users |
| Options | (a) approve four types, download only; (b) approve and also preview; (c) keep refusing | (a) off for everyone; (b) per-institution opt-in, two named providers, click-to-load; (c) open embeds | (a) store outside the repository with a fixed retention and delete at grant expiry; (b) delete right after conversion; (c) keep indefinitely | (a) not stored (today); (b) store and show as attribution; (c) store, show to staff only |
| Security and privacy | source files are text but are code: serve as download with `nosniff`, never inline; extends the shared allow-list | embeds need CSP changes and send learner data to a third party; opt-in limits exposure | originals may hold personal data; retention must be minimal and access-controlled; never in `datasets/` or Git | attribution text is tenant-visible; needs a reviewed migration and an importer change |
| Operations | packer and standard change; Moodle courses with source files cannot be imported until decided | CSP and a setting; no effect on links | an operating procedure and storage location | importer and schema change, own approval |
| Latest safe deadline | before the first course that ships source files is catalogued | before any course needs in-portal playback | **before any real Moodle backup is handled** | before a release that promises attribution |
| Blocks until decided | importing such courses | in-portal playback | **handling any real backup beyond a single throw-away conversion; real Moodle acceptance (21.8)** | learner- or tenant-visible attribution |
D6 remains a hard blocker for real Moodle work. D1, D2, D5, D7 are in section 13 (D7: ClamAV is deployed; the owner still confirms the approved-scanner list).

### 21.7 Production blockers (summary)
Owner: D6 (and the other three as they apply), the approved-scanner confirmation, the strict-mode decision, the release approval.
External: a real authorised Moodle backup (21.8). Operations: a first real deployment of the production compose, definition monitoring
(21.4), CI wiring if a platform is chosen. Production readiness is **not claimed**.

### 21.8 Real Moodle acceptance readiness: still PENDING
Workspace search repeated on 8 Dec 2026 (`*.mbz`, `moodle_backup.xml`, files named moodle/backup, whole project tree): nothing found.
No backup was downloaded or created and no real conversion result exists. The exact handoff requirements and the acceptance procedure are in
20.4 (a content-only `.mbz` made without user data, written confirmation of ownership and permission, the section 14 privacy inspection,
D6 decided). Real Moodle compatibility is **not claimed**.

### 21.9 Test evidence for this section
**Run in this session (8 Dec 2026):** backend unit suite (312 passed); the targeted integration set `test_platform_admin`,
`test_dataset_governance_authority_api` (7, includes the new quarantine list assertions), `test_dataset_governance_api`, `test_moodle_governed_e2e`,
`test_tenant_isolation_golden`, `test_rls_isolation` (58 passed, 6 min 36 s, exit 0); node tests (`governance.test.mjs` 8 + `quarantine.test.mjs` 4 = 12 passed),
`tsc --noEmit` clean, production build OK, real-Chrome quarantine walkthrough (desktop 17/17, mobile 10/10), scanner self-test (clean clean, EICAR infected).
**Earlier results kept as evidence, not rerun here:** full 39-file integration suite 316 passed / 3 skipped (7 Dec); worker E2E 5 passed (8 Dec, previous task);
converter 135 (7 Dec); Chrome governance walkthrough 20/20 desktop and mobile (7 Dec); fail-closed with a stopped daemon (7 Dec).
**Not run:** the complete integration suite after this session's route addition (only the targeted set above), the worker E2E harness again,
the converter suite, a production-compose deployment, any real Moodle conversion.

## 22. Release gate and go/no-go (8 Dec 2026)

This section is an audit and a decision aid. It adds no feature. "Re-run now" means executed during the release-gate task on 8 Dec 2026;
everything else is an earlier result, kept as evidence and dated. Nothing here is an owner decision.

### 22.1 Implementation audit (read-only checks plus the runs in 22.2)
| Check | Result |
|---|---|
| Moodle conversion produces the existing AgnoHire package format | confirmed: the converter's importer-compatibility tests validate its output with the same validator the importer uses (135 converter tests re-run now) |
| Catalogue and institution imports use the shared workflow | confirmed: no Moodle-specific import path exists in Dataset Setup or its worker; a converted package is catalogued like any other |
| Rights, privacy, unsupported-content, completeness and integrity gates, then server scan and authenticated approval | confirmed in code and by the 150 governance/authority unit tests (re-run now) |
| Strict classification blocks unknown packages | confirmed: readiness check run now against the live trusted store (exit 0; an unknown package is blocked, proven on 8 Dec earlier) |
| Quarantine and release are platform-admin only | confirmed: all 9 platform governance routes use the platform-admin dependency; the only `INSERT INTO dataset_quarantines` statements are in platform code; tenant code only reads the state and refuses restore/publish |
| Worker rechecks governance before importing; tenant isolation | confirmed in code (`import_allowed` in the worker; folder-independent); runtime proof is the worker E2E and the golden isolation suite (not re-run now) |
| The console uses the protected API | confirmed: it calls only `platformApi` (platform token, never a tenant header) |
| Scanner self-test reports accurately and fails closed | re-run now: daemon up gives clean=clean and EICAR=infected (exit 0); daemon stopped gives `unavailable` for both and `SELFTEST FAILED` (exit 1); after restart exit 0 again |
**Defects found: none.** One operational observation: on 8 Dec freshclam downloaded definitions 28205 while clamd still reported 28204; clamd
loads new definitions on its own self-check cycle (ClamAV default 600 s; `SelfCheck` is not overridden in the image config), so "downloaded" and "loaded" can differ for minutes.
At 07:20 UTC on 8 Dec clamd still reported 28204 (freshclam had fetched 28205); a manual reload attempt could not reach the daemon socket in this image, so the load of 28205 was NOT confirmed during this task. Monitoring must read the version that clamd reports (`clamdscan --version`), not only the freshclam log.

### 22.2 Release evidence register
| Capability | Status | Latest evidence (date) | Re-run now? | Limitations | Evidence required before production |
|---|---|---|---|---|---|
| Moodle converter + universal package | implemented | 135 converter tests OK (8 Dec) | **yes** | synthetic Moodle backups only | a real, rights-cleared backup converted and reviewed (22.5) |
| Shared catalogue / Dataset Setup import | implemented | full suite 316 passed, 3 skipped (7 Dec) | no (static audit only) | | full suite on the release candidate |
| Governance gates (rights, privacy, unsupported, completeness, integrity) | implemented | 150 unit tests (8 Dec) | **yes** | reviewer attestations are not verified against the rights holder | none beyond the release-candidate suite |
| Authenticated approval, protected classification | implemented | integration 58 passed (8 Dec, previous task) | no | | release-candidate run |
| ClamAV scanning, fail closed | implemented, operational locally | self-test up / down / up (8 Dec); real scans of 3 native packages clean (7 Dec) | **yes** (self-test) | a clean result means no known signature | self-test on the production host (21.4 step 10-11) |
| Definition updates | operational locally | freshclam update 28204 to 28205 observed (8 Dec) | observed now | loaded vs downloaded lag; no alerting | monitoring (22.6) |
| Revocation, worker recheck | implemented | worker E2E 5 passed (8 Dec, previous task) | no | | harness on the release candidate |
| Quarantine lock and console | implemented | integration 7 passed; Chrome desktop 17/17, mobile 10/10 (8 Dec, previous task) | no (audited statically) | API creates quarantines; console lists and releases | release-candidate run |
| Strict classification | implemented, OFF | readiness exit 0 (8 Dec) | **yes** | activation not performed | owner approval, then 21.3 procedure |
| Native pins PYF-101, JAV-101, C-101 | live, verified | digests and registrations matched on live (8 Dec) | **yes** | pins are per package version | re-check on the production database |
| Tenant isolation | implemented | golden + RLS suites passed (8 Dec, previous task) | no | | release-candidate run |
| Migrations 0022/0023 | applied locally | live apply with verified backup (7 Dec); downgrade/upgrade on isolated DB (7 Dec) | no | never exercised on a production database | rehearsal on a restored production dump (22.4) |
| Worker E2E harness and runbook | implemented | 5 passed twice (8 Dec) | no | no CI platform | harness on the release candidate |
| Frontend (typecheck, build, 12 node tests) | implemented | passed (8 Dec, previous task) | no | no DOM test runner | release-candidate build |
| **Real Moodle compatibility** | **PENDING** | none | n/a | no backup exists | 22.5 |
| Production deployment | PENDING | prod compose rendered, never started | n/a | | 22.4 |
Skipped or unexecuted: 3 worker E2E tests skip in a plain `pytest` run by design; the full integration suite, the worker harness, tenant-isolation suites and
frontend checks were not re-run in this task (no code changed in it); no production deployment; no real Moodle conversion.

### 22.3 Owner approval register (decisions belong to the owner; recommendations are not decisions)
Fill in `Decision / Owner / Date` yourself. "Latest safe" means the last point at which waiting does not block the listed activity.
| # | Decision required | Options | Recommendation (not a decision) | Consequence of each answer | Latest safe | Decision / Owner / Date |
|---|---|---|---|---|---|---|
| D3 | May `.c .h .py .java` be uploaded and served? | approve download-only; approve with preview; keep refusing | download-only, four types first | approving changes the shared allow-list and packer; refusing keeps Moodle courses with source files unimportable | before such a course is catalogued | ______ |
| D4 | May courses embed video in the portal? | off; per-institution opt-in with two named providers, click-to-load; open | off for the first release; opt-in later | opt-in needs CSP and a setting; links keep working meanwhile | before a course needs in-portal playback | ______ |
| **D6** | Where do original Moodle backups live, how long, who deletes them? | outside the repository with a fixed retention and deletion at grant expiry; delete after conversion; keep indefinitely | store outside the repository and `datasets/`, fixed retention (the number is yours), delete at grant expiry, never commit | **no real backup may be handled until this is decided** | **before the first real backup is handled** | ______ |
| D8 | Store provenance and rights in the database and show attribution? | not stored (today); store and show; store for staff only | defer unless attribution is a release promise | storing needs a reviewed migration and importer change | before a release that promises attribution | ______ |
| Scanner list | Is ClamAV the approved scanner list (one entry), and who may extend it? | ClamAV only; add a second scanner later by decision | ClamAV only | the list is a code constant; extending it is a code change plus your approval | before the first external package is approved in production | ______ |
| Strict mode | Switch `DATASET_CLASSIFICATION_STRICT` on in production? | leave off; on after the checks in 21.3 | on, once every native package is pinned and 21.3 passes | on: unknown marker-free packages are blocked until pinned; off: they import as native | before go-live, so the launch behaviour is the intended one | ______ |
| Production release | Approve release of this change set to production? | approve conditionally on 22.4; defer | conditional approval for native-only use (22.7) | approving authorises the deployment steps in 21.4 and 22.4 only | when 22.4 preflight is complete | ______ |

### 22.4 Production release checklist (concise; detail in 21.4; nothing here was executed)
Gate A, owner: items of 22.3 that apply are decided and recorded; D6 decided before any real backup.
Gate B, evidence on the exact release candidate: full backend suite; worker E2E harness; converter suite; frontend typecheck, build and node tests; Chrome smoke of Dataset Setup and the console.
Gate C, preflight on the production host: (1) host has 3 GB spare for `clamav`, disk, outbound HTTPS to the ClamAV mirrors; (2) `.env` has real secrets and the variables of `.env.production.example`, strict `false`;
(3) verified `pg_dump -Fc` as superuser plus the `lms_files` volume taken together, SHA-256 recorded; (4) the dump restored into a scratch database and row counts/hashes compared;
(5) migrations 0022 and 0023 reviewed (additive; one trigger on `courses`) and rehearsed with `alembic upgrade head` on the scratch restore; (6) `alembic current` recorded.
Gate D, deployment: `pull`, `up -d clamav`, wait healthy, then `up -d backend worker` (migrates at start, so Gate C comes first), then `register_native_datasets` dry run and `--apply`.
Gate E, verification: health 200; `alembic current` 0023; `clamdscan --version` date plausible; `scanner_selftest` OK; stop clamav and confirm the self-test FAILS, start it and confirm OK;
native pins and package digests match the repository; `check_strict_readiness` exit 0; backend and worker show the same governance environment (`docker compose exec <svc> env | grep -E "MALWARE|CLASSIFICATION"`); existing institutions open normally; console shows the empty state.
Gate F, rollback and recovery ready: previous image tag kept; verified dump available; procedure 21.4 steps 14-16 (never `alembic downgrade` in production).

### 22.5 Real Moodle acceptance: PENDING; handoff checklist
Workspace searched again on 8 Dec 2026: no `.mbz`, no `moodle_backup.xml`, nothing named moodle/backup. Nothing was downloaded; nothing was processed; no acceptance evidence exists.
To obtain a suitable backup, the owner (or the course owner) must provide ALL of:
1. a Moodle course backup `.mbz` (Moodle 3.x or 4.x) exported with **no user data** (enrolled users, user data and logs off);
2. the course owner's written statement of ownership and permission to use the content, with the licence and any restrictions;
3. a statement that no personal or student data is inside, plus the offline inspection of section 14 finding none;
4. an approved decision on **D6** (storage location, retention, deletion), recorded in 22.3, before the file is copied anywhere;
5. a named person responsible for the original, and a path outside the repository and `datasets/`.
Only then run the procedure of 20.4 (offline conversion with no network, human review, real scan, authenticated approval, import into an isolated test institution, staff and student check, losses recorded as a separate "real Moodle verification" entry).

### 22.6 CI and operations
* **CI platform:** none exists in the repository (no pipeline files for any provider; only package lockfiles). None was invented. `infra/test/run-worker-e2e.sh` and `infra/test/README.md` are reproducible and CI-ready (single command, exit code, label-scoped cleanup).
* **ClamAV definition freshness, manual check (until monitoring exists):** at least weekly, `docker compose exec clamav clamdscan --version`; the date after the second slash must be recent (daily updates are normal); if it is older than three days, check `docker logs <clamav>` for freshclam errors and outbound access. A freshclam log line saying "updated" is not proof that clamd loaded it (see 22.1).
* **Future monitoring requirement:** an alert when the loaded definition date is older than a threshold the operator chooses, and an alert when the `clamav` health check fails for more than a few minutes. Not built; needs an operations decision on the alerting channel.
* **Gaps that genuinely block production:** (1) production compose never started (first deployment is the first test); (2) no definition-freshness alerting (a manual check can stand in only for a first, supervised period); (3) backup and restore of the database plus `lms_files` documented but not exercised on the production host;
(4) owner approvals of 22.3. None of these is an engineering defect.

### 22.7 Go / no-go recommendation
* **Engineering acceptance of the Moodle integration core: GO.** The audit found no defect; the controls are implemented and tested; evidence is dated above.
* **Deploying the governance, ClamAV and quarantine infrastructure with native datasets only and strict mode OFF: CONDITIONAL GO.** Conditions: Gate A (owner production approval and scanner-list confirmation), Gate B on the release candidate, Gate C preflight completed, and a supervised first deployment. Reason: the change is additive, native imports are unaffected when the scanner is down, and rollback by restore is documented.
* **Importing any Moodle-derived package, or claiming Moodle compatibility, in production: NO-GO.** Reasons: no real, rights-cleared backup has ever been converted (compatibility is unproven); D6 is undecided; the approved-scanner list is unconfirmed; the production compose and the monitoring are untested.
* **Enabling strict mode:** not recommended until the owner approves it (22.3); it is optional for the native-only release.
Every outstanding dependency and its owner is in 22.3 (owner decisions), 22.5 (external backup and rights holder) and 22.6 (operations).

## 23. Release-candidate hardening and staging validation (8 Dec 2026)

Labels: **PREV** previously verified (earlier task, not re-run); **NEW** executed during this task on 8 Dec 2026; **DOC** documented, not executed;
**BLOCKED** needs an external dependency. No feature was added. Backup of this document: `C:\LMS backup\_ops-backups\20261208-1253-rc`.

**Correction to the section-22 report:** the repository IS a Git repository (`C:\LMS backup\LMS-AH\.git`, branch `main`, HEAD `8fdf311`). The earlier statement
"no git repository at the working directory" was wrong (the tool's working directory was a different folder). State at the start of this task: 80 modified/untracked paths, no
stashes, `infra/caddy/root.crt` modified (SHA-256 `3e93322e...`) and left untouched. This task added 3 untracked paths (83 total): `backend/app/scripts/check_scanner_health.py`,
`backend/tests/test_scanner_health_units.py`, `infra/ops/`. An empty stray directory `backend;C` (created 1 Dec, a path-mangling artefact) exists and is untracked; left alone.

### 23.1 ClamAV operational readiness
| Item | Status |
|---|---|
| Daemon availability, loaded version, freshness, self-test, backend AND worker views | **NEW**: `python -m app.scripts.check_scanner_health` (new; exit 0 healthy, 1 unavailable, 2 stale/unreadable, 3 self-test failed, 4 not clamd). It reads the version the running daemon reports, never the freshclam log |
| Healthy run | **NEW**: backend and worker both: daemon `ClamAV 1.4.7/28205/Tue Dec 8 06:27:31 2026`, 0.9 h old, clean=clean, EICAR=infected, exit 0 |
| Stale definitions detected | **NEW**: threshold forced to 0.1 h: exit 2 |
| Failure | **NEW**: clamav stopped: backend and worker both exit 1 (`unavailable`); import approvals already fail closed in this state (**PREV**, integration test with unreachable clamd) |
| Recovery | **NEW**: clamav restarted, healthy in about 40 s, worker check exit 0 |
| Earlier open question (28205 downloaded but 28204 loaded) | **NEW**: after the container restart the daemon reports 28205; so a restart loads the newest database. Without a restart, loading depends on clamd's own reload cycle and was not observed in this task |
| Parser unit tests | **NEW**: 2 tests |
| Scheduling and alerting | **DOC**: the script is designed to be run by any scheduler; no alerting platform exists in the repository, none was introduced. **BLOCKED** on an owner/operations choice of scheduler, alert channel and the freshness threshold (72 h is a placeholder default) |
Runbook: `infra/ops/README.md`.

### 23.2 Worker E2E reproducibility
* **NEW**: `bash infra/test/run-worker-e2e.sh` on 8 Dec: 5 passed in 82 s, exit 0; no label-tagged container or volume left behind. The script's own guards (exit 90/91 unless the worker's effective database is `lms_test` and Redis is the dedicated container) passed.
* Covered by those five tests: queue to worker import, invalid package failing cleanly, retry after interruption, revocation after queueing refused by the worker (governance recheck right before import), exactly-once import inside its own institution (tenant isolation).
* Runbook prerequisites checked against the run: accurate. Not changed.
* Observation: ten stopped `lms-verify*` containers and one `lms-verify0021-storage` volume from 2-3 Dec exist on this host (pre-existing, not from this task). They cause a harmless "orphan containers" warning. Cleanup is an owner decision, not done.

### 23.3 Migration 0022 / 0023 review (read-only; nothing executed)
**Order and dependencies.** 0022 revises 0021; 0023 revises 0022; run `alembic upgrade head` once, in that order. They need the existing `platform_admins` table, `tenants`, `courses`, functions `app_is_platform()` and `app_tenant_id()`, and roles `lms_app` / `lms_owner`. 0023 reuses the function `dataset_governance_append_only()` created by 0022.
**Both are additive.** No existing table is altered; no data is rewritten. The only change touching an existing table is one `BEFORE UPDATE OF status` trigger on `courses` (0023). Creating it takes a brief lock that blocks writes to `courses`; do it in a quiet period. The trigger only fires on a status change and only blocks when a course is currently quarantined (there are none at release).
**Compatibility.** The live local database upgraded cleanly (7 Dec, with a verified backup), and the downgrade/upgrade round trip on an isolated database passed (7 Dec). **NEW (read-only against live):** the live object definitions match the migration text (partial unique indexes, 11 triggers, forced RLS on all five tables, policies).
**Downgrade limits.** `downgrade` of 0023 drops the quarantine log and the guard; quarantined courses stay archived but become restorable by institutions. `downgrade` of 0022 destroys all registrations, reviewer decisions and scan evidence (everything external would lose its approval). Never use downgrade as a production rollback: restore the verified backup instead.
**Backup and restore: required before execution** (the production backend runs `alembic upgrade head` at start).
**RLS.** All five tables have forced RLS. Registration, decision and scan tables: everyone may SELECT, INSERT only while `app_is_platform()`. Quarantine table: tenant SELECT and platform INSERT restricted to the bound tenant. No existing policy changes.
**Required environment:** none new for the migrations themselves; scanner variables (`MALWARE_SCANNER=clamd`, host/port) and `DATASET_CLASSIFICATION_STRICT=false` for the application.
**Findings (none blocks; for the owner/operations):**
1. *Low, documentation vs reality.* The migrations `GRANT SELECT, INSERT` to `lms_app`, and the 0022/0023 docstrings say lms_app has only those, but on the live database `lms_app` also holds UPDATE and DELETE on all four tables (default privileges granted to `lms_app` for tables created by `lms_owner`, set in `infra/postgres/init/01-roles.sql`). Append-only is still enforced by the row triggers (every role) and the TRUNCATE triggers; this is a defence-in-depth gap, not an open path. Recommended (owner approval, new migration, not applied): `REVOKE UPDATE, DELETE ON` the four tables FROM `lms_app`; and check the production role setup, which may differ. The applied migrations were not edited.
2. *Low.* The quarantine guard reads `dataset_quarantines` under the caller's RLS, so it only sees rows of the bound tenant. Every real `courses` update is already tenant-bound by courses' own policy, so no gap exists; a future privileged job that updates courses without binding a tenant would see no quarantines. Keep that rule in mind for any such future job.
3. *Operational.* The guard and the 0022 downgrade have no effect on data until used; the first deployment should still run the checks in 22.4.
**Recommended execution order:** verified backup (`infra/ops/backup-restore-rehearsal.sh` pattern on the production host) then scratch restore then `alembic upgrade head` rehearsed on the scratch restore then production start of backend (which migrates) then `register_native_datasets --apply` then health, `check_scanner_health`, `check_strict_readiness`.

### 23.4 Staging validation
* **No dedicated staging environment exists.** The only non-live environments are the isolated test database `lms_test` with dedicated Redis (used by the suites and the worker harness) and per-run throw-away stacks. The live local database was not used for tests and no staging was created on it.
* **NEW** in the isolated environment: worker E2E 5 passed (native-style approved package imported by the real worker; governance recheck; tenant isolation); governance/authority integration tests 18 passed (registration, approval gates, scanner failure and unavailable-daemon refusal, strict mode, quarantine enforcement, authorised release, platform-only controls); backend unit tests 314 passed; scanner health failure and recovery (23.1).
* **NEW** read-only on live: health 200 (`/api/v1/health`), alembic 0023, three native registrations and the package digests matching the repository, strict-readiness exit 0, 0 quarantines, tenant/course counts unchanged (2 / 4).
* **PREV**: Chrome walkthroughs of Dataset Setup and the quarantine console (7-8 Dec); full backend suite 316 passed, 3 skipped (7 Dec).
* **DOC (setup checklist for a real staging):** separate host or Docker project with its own volumes, never sharing production volumes or the production `.env`; `docker-compose.prod.yml` with staging hostnames and placeholder-free secrets; a restored copy of a production backup (rehearsal script 23.5); `alembic upgrade head`; `register_native_datasets --apply`; scanner and worker checks (23.1, 23.2); the browser walkthrough of staff and student flows; quarantine create and release on a throw-away copy; stop clamav and confirm an approval attempt is refused; restart and confirm recovery. **BLOCKED** on the owner providing the host and a decision whether production data may be copied to it.

### 23.5 Backup and recovery readiness
* **NEW (rehearsed, this host, local data):** `bash infra/ops/backup-restore-rehearsal.sh`: `pg_dump -Fc` (SHA-256 recorded) plus tar of `lms_files`, integrity re-verified, restored into a NEW scratch database and NEW scratch volume, then compared with the source: alembic revision 0023, row counts of every public table, policy/trigger/index counts (77/65/278), and the whole file-tree hash all MATCHED; scratch objects removed; live untouched. Evidence copy: `_ops-backups/20261208-1253-rc/rehearsal` (dump SHA-256 `e9c7d33a...`, see `SHA256SUMS` there).
* **DOC, not rehearsed:** restoring over a production database, restore order for the production stack, and secrets recovery. Secrets are part of recovery: `.env`, `JWT_*` secrets, SMTP password; per-institution SMTP passwords in the database are encrypted with `SETTINGS_ENCRYPTION_KEY`, or if that is unset with a key derived from `JWT_REFRESH_SECRET`. **Gap:** `SETTINGS_ENCRYPTION_KEY` is not mentioned in `.env.production.example`, `docker-compose.prod.yml` or `GO_LIVE.md`. Recommendation: the owner decides whether to set it explicitly and record it; either way the key material must be backed up apart from the dump. Not changed here.
* **BLOCKED:** a production-host rehearsal needs the production host.

### 23.6 CI and automation
No CI exists: no `.github`, `.gitlab-ci.yml`, `Jenkinsfile`, `.circleci`, Azure or Bitbucket pipeline files; the only YAML files are the two compose files and lockfiles. Therefore NO security or test check runs automatically (**verified by inspection, NEW**). Nothing was invented or added.
Smallest improvement once the owner chooses a provider (one pipeline, no new tooling): (1) backend unit tests; (2) `tests/integration` against a service Postgres/Redis; (3) `infra/test/run-worker-e2e.sh` (needs Docker); (4) converter tests; (5) frontend typecheck, build and the node tests; (6) a nightly job running `check_scanner_health` against staging. **BLOCKED** on the provider decision.

### 23.7 Remaining operational risks
1. First start of `docker-compose.prod.yml` has never happened (**BLOCKED**: production host).
2. No scheduler or alerting for scanner health or backups (owner/operations).
3. No automated CI, so every release check is manual.
4. Production backup/restore and secret recovery not rehearsed on the production host.
5. Finding 23.3-1 (lms_app UPDATE/DELETE grants) and the missing `SETTINGS_ENCRYPTION_KEY` documentation.
6. Clean scan means no known signature; it is not proof of safety.

### 23.8 Owner approvals still outstanding
Unchanged from 22.3: D3, D4, **D6**, D8, approved scanner list, strict-mode activation, production release approval. New items from this task: the definition-freshness threshold and alert channel; the CI provider; whether to apply the REVOKE migration; whether to set `SETTINGS_ENCRYPTION_KEY` explicitly; whether a staging environment may hold a copy of production data; cleanup of the old `lms-verify*` containers.

### 23.9 Real Moodle acceptance
**BLOCKED / PENDING.** No `.mbz` or Moodle backup exists in the workspace (searched 8 Dec); nothing downloaded or processed. Prerequisites remain 22.5: rights-cleared, no-user-data backup, D6 decided first. All Moodle evidence so far is from synthetic packages.

## 24. Production authorization and deployment readiness (8 Dec 2026)

Labels as in section 23 (PREV, NEW, DOC, BLOCKED). The full owner sheet, host checklist and the 14-step runbook are in `docs/PRODUCTION_DEPLOYMENT_RUNBOOK.md`. Backup of the files changed here: `_ops-backups/20261208-1309-prodauth`.
State: branch `main`, HEAD `8fdf311`, nothing committed; 89 changed paths at the end (80 at the start of the previous task, plus the files added since); `infra/caddy/root.crt` unchanged (`3e93322e...`); no stashes.

### 24.1 Defects found and fixed (small, backend/compose only; no new feature)
1. **SETTINGS_ENCRYPTION_KEY never reached the containers.** Neither compose file passed it, so setting it in `.env` was silently ignored. Both compose files now pass it (empty by default = unchanged behaviour); `.env.example`, `.env.production.example`, `GO_LIVE.md` document it. NEW.
2. **Stored credentials depended on `JWT_REFRESH_SECRET` with no safe migration path to an explicit key.** Decryption now tries the explicit key and then the derived key, so existing credentials stay readable when the explicit key is introduced; writes use the primary key. NEW (3 unit tests).
3. **A failed decryption was invisible.** It now logs `SETTINGS_SECRET_UNDECRYPTABLE` (no token or key) and still fails safe (treated as unset). Verified in the running backend container. NEW.
4. **A malformed key would fail at first use, and a settings validation error echoed every input value (including secrets).** Invalid key now fails at start-up with a message that does not contain it, and `hide_input_in_errors=True` stops pydantic echoing inputs. NEW (unit test).
5. **Production database role passwords were never applied.** `01-roles.sql` creates the roles with development passwords; the template's `LMS_OWNER_PASSWORD` / `LMS_APP_PASSWORD` were consumed by nothing. Added `infra/postgres/init/02-role-passwords.sh` and passed the variables (required) to the production postgres service. NEW: tested on a throw-away postgres container (real passwords log in, development passwords refused, quote characters survive). Applies to a new data directory only. DOC for an existing production volume.
Live data: no stored SMTP password or queued credential exists in the development database (counts 0); no institution setting was modified.

### 24.2 Permission finding (four governance tables)
NEW (read-only): `lms_app` holds INSERT, SELECT, UPDATE, DELETE; cause = default privileges in `01-roles.sql`; append-only triggers refuse UPDATE/DELETE/TRUNCATE for every role, so it is not exploitable; production uses the same init script (expected identical; confirm with `\dp` on the production database). Application code never updates or deletes these rows. Corrective migration 0024 is **proposed, not applied**: `docs/proposals/0024_revoke_dataset_governance_dml.py.proposed`. NEW trial on isolated `lms_test` only: after 0024, `lms_app` = `ar` on all four tables and the governance, authority and quarantine integration tests passed (18 passed, 2 worker tests skipped by design). Owner approval needed to adopt; not required for correctness.

### 24.3 Monitoring specification, host checklist, runbook, owner sheet
DOC: written in the runbook (sections 3.4, 4, 5, 2). No scheduler or alert channel exists and none was assumed; the minimum external setup is a scheduled job on the production host plus a named alert recipient (runbook 3.4). NEW: the health-check script itself was exercised in the previous task and its exit paths again here are unchanged (no code change).

### 24.4 Release-candidate manifest
NEW: `infra/ops/release-manifest.sh` (read-only). Two consecutive runs gave the identical digest `80e8ee42985d3448cfe7aefa854b88538af2b7f972b4e77db677b2250fb48733` (473 lines each). It records HEAD/branch, per-file SHA-256 of all changed and untracked files, source-tree digests, migration head 0023, native digests (python-fundamentals `6018675c...`, java-basics `7535115b...`, c-programming `866bd31d...`, all matching), registration ids, required production variables, worker command, image ids, scanner/definition version.
**Important limitation:** the candidate is uncommitted working-tree state on top of `8fdf311`; HEAD alone is not the release. The owner must commit/tag the candidate (not done here) before deployment; the manifest is then rerun and compared. Production image ids and the frontend production build id do not exist until the images are built on the host.

### 24.5 Tests this task
NEW: backend unit tests 317 passed; governance/authority/quarantine/worker-E2E integration set with 0024 trial 18 passed, 2 skipped by design; credential-email and email-settings integration (see result in the final report); compose files render (`config -q`, dev and prod with the placeholder template); postgres role-password test; manifest reproducibility.
PREV (not re-run): worker harness 5 passed (8 Dec, earlier task), full suite 316/3 (7 Dec), converter 135, browser walkthroughs.
DOC only: everything in the runbook.

### 24.6 Real Moodle acceptance
BLOCKED / PENDING (unchanged): no `.mbz` in the workspace, nothing downloaded or processed, no compatibility claimed; handoff requirements in runbook 3.5.

## 25. Release freeze review and final security review (8 Dec 2026)
Backup before this task: `_ops-backups/20261208-1332-ownergate`. State: branch `main`, HEAD `8fdf311`, no stashes, nothing committed; 91 changed paths (the 89 preserved ones plus `.gitattributes` and `docs/OWNER_DECISIONS.md`); `infra/caddy/root.crt` unchanged (`3e93322e...`); live database 0023 with 2 tenants, 4 courses, 3 native registrations, 0 quarantines.

### 25.1 Candidate integrity (NEW)
* Manifest reproducibility: the script was re-run; the result differs from the 8 Dec 13:3x run ONLY in the files this task and the previous one edited afterwards (GO_LIVE.md, the two readiness/runbook documents, infra/ops/README.md and the `infra` directory digest). No source, migration, compose or dataset file changed. The manifest must be regenerated once more when the candidate is committed; a final digest is meaningful only for a frozen tree. A final run (digest `5f03083f...`, after the last document edit of this task) is stored as `manifest-final.txt` in the backup folder.
* All changed and untracked files are accounted for: every `git status` path appears in the manifest with its SHA-256 (the manifest builds its list from `git status --untracked-files=all`).
* Native package digests unchanged (python-fundamentals `6018675c...`, java-basics `7535115b...`, c-programming `866bd31d...`); live migration head 0023; repository head 0023.
* Secrets: no private-key, cloud-token or API-token pattern in any changed or untracked file; `.env` is Git-ignored and not in the status; production compose and template contain no development password or `change-me` default (all `:?` required). The template holds placeholders only.
* Reconstruction: the tree is reconstructible from HEAD plus the manifest's file hashes only if the files themselves are preserved; Git cannot rebuild it until it is committed. Backups of the working tree files are in `_ops-backups/`. This is why the commit/tag authorization (owner sheet item 14) blocks deployment.
* Added `.gitattributes` (`*.sh text eol=lf`): the repository has no line-ending policy, this machine converts line endings, and a CRLF `02-role-passwords.sh` would fail inside the Linux postgres container.

### 25.2 Focused read-only security review (nothing weakened; no secrets touched)
| Area | Result |
|---|---|
| SETTINGS_ENCRYPTION_KEY propagation | NEW: rendering `docker-compose.prod.yml` with dummy values shows the key reaches both backend and worker; their environment blocks are identical. Behaviour with the key unset is unchanged |
| Database role password initialisation | `02-role-passwords.sh` is executable, LF, passes values as psql variables; the production postgres service requires both variables. Tested last task on a throw-away container (PREV). Limit: new data directory only |
| PostgreSQL production credentials | `lms_app` and `lms_owner` are not superuser and neither has BYPASSRLS (NEW, live roles); no development password in production files |
| ClamAV fail-closed | NEW (code): mode `disabled` returns `unavailable`, unreachable daemon returns `unavailable`; only `clean` can lead to approval. Runtime proof: scanner health down/up and the unreachable-clamd integration test (PREV, 8 Dec) |
| Governance permissions and append-only triggers | NEW: all 9 governance routes depend on the platform-admin identity; forced RLS and 11 append-only/no-truncate triggers present on live. Open item unchanged: `lms_app` still holds UPDATE/DELETE on the four tables (proposal 0024, owner sheet item 9); triggers refuse both |
| Tenant isolation | NEW: 59 tables carry `tenant_id` with ENABLE+FORCE row-level security. The only tenant-keyed table without RLS is `tenant_domains` (hostname to tenant lookup before a tenant is bound): `lms_app` has SELECT only; this is the design from migration 0001, not a new finding. Runtime isolation proofs: golden/RLS suites (PREV) and the worker E2E (PREV) |
| Strict mode | NEW: rendered production configuration has `DATASET_CLASSIFICATION_STRICT=false`; readiness check passes (live) |
| Quarantine and authorized release | PREV and in the 18-test governance set run on 8 Dec: platform-admin only, database guard, release lifts the guard, course stays archived |
| Backend/worker consistency | NEW: identical rendered environment (scanner, governance, key) |
**No new defects.** Hardening change: `.gitattributes`.

### 25.3 Owner decisions and gate
Consolidated in `docs/OWNER_DECISIONS.md`: 13 decisions plus commit/tag authorization, every status PENDING; deployment authorization gate (12 gates), none met today. Moodle-derived imports remain prohibited; real Moodle acceptance PENDING (no `.mbz`, nothing downloaded or processed).

### 25.4 Tests this task
NEW: manifest rerun; rendered-configuration checks; live read-only SQL (roles, RLS coverage, triggers); secret-pattern scan. No product code changed, so no suite was re-run (the previous task's results stand: unit 317, governance/quarantine 18, credential/email 8, all on 8 Dec).

## 26. Owner decision package and operations handoff (8 Dec 2026)
Documentation only; no code, configuration, database or Git change. Backup before this task: `_ops-backups/20261208-1344-handoff`.
* `docs/OWNER_DECISION_PACKAGE.md`: owner-friendly form for all 14 decisions (question, recommendation, consequences, blocking flags, evidence, blank record fields), the recommended initial release profile, the commit/tag freeze checklist (prepared, not executed), the Moodle acceptance checklist and the GO/NO-GO table. Every decision is still PENDING; the authoritative register remains `docs/OWNER_DECISIONS.md`.
* `docs/PRODUCTION_OPERATIONS_HANDOFF.md`: host requirements, variable names (no values), database roles, encryption-key custody, backup and recovery, ClamAV scheduling, startup order, migration approval, health checks and rollback responsibilities, with owner-supplied fields left blank.
* Real Moodle acceptance: PENDING (no `.mbz`, nothing downloaded or processed).

## 27. Moodle import readiness: engineering completion (8 Dec 2026)

Labels: **IMPLEMENTED**, **TESTED** (automated tests), **SYNTHETIC** (verified end to end with synthetic data), **REAL** (verified with a real authorized Moodle backup: NONE).
Scope: engineering only. No production action, no migration, no strict mode, no backup downloaded or processed, no Demo University / Savitha change. Backup before this task: `_ops-backups/20261208-1502-moodle-eng`.

### 27.1 Audit result: what already existed (not rewritten)
Converter (`datasets/tools/moodle_converter/`, about 4,000 lines): archive and XML hardening, privacy refusal and e-mail redaction with identifier flagging, mapping of course, sections, page, label, book, resource, folder, url and assign-as-text, media handling with magic-byte checks, deterministic ZIP plus SHA-256 sidecar, COMPLETE/INCOMPLETE accounting, review template and seal tool. Platform: shared catalogue and Dataset Setup import via the worker, governance gates, trusted store, server scan, authenticated approval, revocation, quarantine, worker recheck, forced RLS. All IMPLEMENTED, TESTED and SYNTHETIC from earlier tasks (sections 17 to 25).

### 27.2 Gaps found and closed in this task
1. **Silent drops.** Moodle completion tracking, access restrictions (date, grade, group...) on activities and sections, and course-level completion criteria, groups, graded items, badges and competencies were not carried and were NOT reported (only a general sentence in the limitations). Now each is reported as a reviewer finding (reason codes `COMPLETION_RULE_NOT_CARRIED`, `ACCESS_RESTRICTION_NOT_CARRIED`; structure issues `COURSE_COMPLETION_NOT_CARRIED`, `GROUPS_NOT_CARRIED`, `GRADEBOOK_NOT_CARRIED`, `BADGES_NOT_CARRIED`, `COMPETENCIES_NOT_CARRIED`, `SECTION_RESTRICTION_NOT_CARRIED`). An affected item is `partial`, the course report is INCOMPLETE, the reviewer must disposition every finding, and no learner-facing placeholder is created. Detection reads presence only; no content is copied (tested). Plain defaults (completion 0, no restriction, a course-only gradebook, empty skeleton files) raise nothing. IMPLEMENTED, TESTED, SYNTHETIC. The element and file names follow the Moodle backup layout as understood; they are **unverified against a real backup**.
2. **Converter output had never gone through the whole platform chain.** The existing platform end-to-end test used a stand-in package. New `backend/tests/integration/test_moodle_converter_e2e.py` runs the converter's real output through review, seal, registration, scan record, authenticated approval, catalogue, Dataset Setup worker import, staff publishing and student view. SYNTHETIC.
Not changed: the package format (1.0), the importer, governance, tenant isolation, the privacy and scanner rules.

### 27.3 Supported and unsupported Moodle content
| Moodle content | Result | Status |
|---|---|---|
| Backup metadata and Moodle version, source identity (backup hash label, original course id), original activity ids | recorded in the package extension and the report; every unsupported item carries its original Moodle id | IMPLEMENTED, TESTED, SYNTHETIC |
| Course names and summary | course title, code, description | same |
| Sections and their order; section summary | modules; summary lesson; source order preserved | same (order checked end to end) |
| Page, label, book (visible chapters, sub-chapters) | text lessons; images embedded as files | same |
| Resource, folder, file descriptions, links | document, video or text lessons with files; https links; YouTube/Vimeo as video lessons | same |
| Assignment | **partial**: instructions and attachments only (no submissions, dates or grades) | same |
| Embedded images and media | files kept after type and magic-byte checks; missing or refused media reported | same |
| Completion rules, access restrictions, course completion criteria, groups, graded items, badges, competencies | **not carried; now reported and reviewer-dispositioned** | IMPLEMENTED, TESTED, SYNTHETIC |
| Quiz, question bank | **unsupported** (reported). Package format 1.0 has no assessment lesson type; question text and answers are never read, to avoid copying assessment content | reported |
| Moodle `lesson` (branching), forum, chat, choice, feedback, survey, wiki, database, workshop, glossary, SCORM, H5P, IMS, LTI, BigBlueButton, subsection, unknown plugins | **unsupported** (reported with a recommended action) | reported |
| Hidden activities, sections and chapters | not converted; reported | reported |
| `.c .h .py .java` source files | refused (`FILE_TYPE_NOT_ALLOWED`) pending D3 | blocked by owner decision |
| Embedded third-party video players | link only (D4) | blocked by owner decision |
| Learning objectives | Moodle has no core equivalent; competencies are reported, not mapped (their backup layout is not verified) | reported |
Quizzes, completion and objectives cannot be carried until the package format gains them (format 1.1, an importer change that needs the owner's approval; not started).

### 27.4 Security and governance requirements (verified unchanged)
Rights holder, licence and written grant reference are required in the sealed review (`review.json`); provenance block mandatory for any external package; registered external source must match the package's own source (a mismatch blocks, observed while building the new test); ClamAV scan by the server (fail closed); authenticated platform-admin approval bound to the package hash and the sealed review; privacy review of every flagged identifier; reviewer disposition for every unsupported item and acknowledgement of an incomplete conversion; revocation and quarantine by platform administrators only; the worker rechecks governance before importing; forced RLS tenant isolation. Strict mode OFF. No real backup may be handled before D6 and rights clearance.

### 27.5 Test evidence (8 Dec 2026)
| Item | Result | Label |
|---|---|---|
| Converter suite (`moodle_converter/tests`) | **149 passed** (135 before; 14 new in `test_unconverted_features.py`) | TESTED (new) |
| New converter tests cover | completion rule, activity and section restrictions, five course features and their negatives (course-only gradebook, empty skeletons), no content copied, original Moodle ids preserved, source order preserved, missing course metadata refused, duplicate module ids | TESTED (new) |
| Already covered by earlier tests (re-run in the 149) | path traversal and malicious archive paths, entity/DTD attacks, depth and size limits, expansion bombs, oversized archives, duplicate and colliding entries, broken and missing file references, unsupported activities, privacy refusal and redaction, deterministic output, manifest and integrity checks, importer-compatibility replay | TESTED |
| New platform test `test_moodle_converter_e2e.py` | **1 passed** (55.5 s): converter output through governance and import | SYNTHETIC (new) |
| Existing governed E2E `test_moodle_governed_e2e.py` | 1 passed in the same run | SYNTHETIC |
| Not re-run in this task | worker E2E harness (5, 8 Dec), governance/quarantine integration set (18, 8 Dec), full suite (316/3, 7 Dec), malware/scanner tests, tenant-isolation golden suites | previous evidence |
Limit of the platform test: the server scan record is inserted directly (the real clamd scan path is covered by the scanner tests and the 8 Dec self-test); no browser was used in this task (the earlier Chrome walkthroughs of Dataset Setup and the console stand).

### 27.6 Synthetic end-to-end acceptance (isolated `lms_test`, dedicated sessions; nothing live)
| # | Step | Result |
|---|---|---|
| 1 | Moodle fixture recognised | the synthetic course (Moodle 4.1 layout) is accepted; report status `converted`, incomplete as expected |
| 2 | Conversion to the universal package | format 1.0 package, SHA-256 sidecar, review template (all decisions pending; the converter cannot approve) |
| 3 | Package validation | converter self-check and the importer's own validator passed |
| 4 | Governance | a start attempt before registration, scan and decision is refused (422); after registration under the converter's recorded source, a clean server scan record and an authenticated approval it is allowed |
| 5 | Catalogue registration | the package is listed and importable |
| 6 | Institution-level import | Dataset Setup worker job completed in the institution |
| 7 | Structure preserved | module titles and order equal the package; lesson titles and order equal the package at the student view |
| 8 | Staff review and publishing | draft until staff publish every lesson, module and the course |
| 9 | Student experience | invisible while a draft; after publishing and batch assignment the enrolled student sees exactly the converted lessons; no placeholder for the quiz, forum, SCORM, H5P, LTI, unknown plugin, hidden page or hidden section |
| 10 | Duplicate protection | a second start and a retry create no second course or setup item |
| 11 | Tenant isolation | the second institution sees no course, outline, learner course list, imports or rows (404/empty; database counts 0) |
This is SYNTHETIC verification. **No real Moodle compatibility is claimed.**

### 27.7 Real Moodle backup: unverified acceptance criteria
Not verified with any real backup: Moodle 3.x / 4.x / 4.5 layout variants, the element names used for completion, restrictions, groups, gradebook, badges and competencies, real file-hash and file-area structures, plugin backups, large courses, real encodings and filters, multilang spans, real personal-data patterns, real licence metadata. Requirements for the real test (all of runbook and package section "Moodle acceptance checklist"): an authorized `.mbz` exported without user data; the rights holder's written permission and licence; D6 decided; D8 recorded; scanner list confirmed; alerting and freshness thresholds approved; production approval for native scope plus a separate Moodle approval. Then readiness section 20.4. Until it is run: not production-ready for Moodle content.

### 27.8 Remaining owner decisions (all PENDING in `docs/OWNER_DECISIONS.md`)
D3 source files, D4 embedded video, **D6 original backup retention**, D8 provenance attribution, scanner list, freshness thresholds and alert channel, plus the release decisions. A new decision the owner may want: whether to approve package format 1.1 (assessments, completion), which would change the importer.

### 27.9 Production blockers for Moodle content
No real backup accepted; D6 undecided; rights clearance absent; the production items of section 22 and `docs/OWNER_DECISIONS.md`. Moodle-derived imports remain prohibited in production.

## 28. Phase 2 acceptance gate: engineering hardening, UI workflow and browser acceptance (8 Dec 2026)

**This is not a production authorization and no real Moodle backup was used.** Every Moodle result below is SYNTHETIC. Status vocabulary: IMPLEMENTED, TESTED, VERIFIED WITH SYNTHETIC DATA, VERIFIED WITH REAL MOODLE BACKUP (nothing is in this class), PENDING OWNER APPROVAL, NOT IMPLEMENTED.

### 28.1 Test results (this task)
| Suite | Result |
|---|---|
| Converter unit tests (`datasets/tools`, 156 tests) | 156 passed |
| Full backend integration suite (`lms_test`, with the converter mounted and `CLAMD_E2E=1`) | **636 passed, 6 skipped, 0 failed** (45 min). The 6 skips are the opt-in tests that need a separate harness (the real ARQ worker tests, `IMPORT_E2E_WORKER=1`); they were run separately, next row |
| Real ARQ worker harness (`infra/test/run-worker-e2e.sh`; dedicated Redis, volume and worker) | **6 passed**: revocation recheck, exactly-once import, **converter-output import through the real worker (new)**, valid package, invalid package, retry after interruption |
| Real ClamAV (`CLAMD_E2E=1`, live `clamav` container, INSTREAM) | 3 passed + the converter E2E: clean package scanned/approved/imported; EICAR inside a converted package detected, approval refused (409/422), import refused (422), 0 courses; scanner outage fails closed |
| Frontend: governance display model (`node --test`) 9 passed; `tsc -b` clean | passed |
| Browser acceptance (Playwright, real Chrome, throwaway rig, 28.3) | 7 steps covering the 10 journey items: all passed on a freshly reset rig (the last run is recorded in 28.3) |

### 28.2 What each test layer really exercises
| Control | Unit | Stand-in scanner | Fake clamd socket | REAL clamd | Real worker | Browser |
|---|---|---|---|---|---|---|
| Rights holder, provenance, licence, privacy, unsupported-item gates (`evaluate()`) | yes | via API | - | - | recheck in worker | shown in Details |
| Server scan record required before approval | yes | yes (`clamscan` script) | yes | **yes** | yes | shown |
| Infected / unavailable scanner blocks approval and import | yes | yes | yes | **yes (EICAR, outage)** | - | - |
| Quarantine, platform-admin-only release | yes | API | - | - | - | - |
| Worker-side governance recheck (revocation after queueing) | - | - | - | - | **yes** | - |
| Forced RLS / tenant isolation | - | - | - | - | **yes** (courses, lessons, setup items, imports all 0 in a second tenant) | **yes** (second institution sees no course, catalogue entry "Not imported") |
| Duplicate protection (second start, repeat after completion) | - | - | - | - | **yes** (1 course, 1 setup item) | **yes** (no select control once Imported; still one course) |
| Email / personal data redaction | yes | - | - | - | - | - |
| Original backup retention (D6) | **NOT IMPLEMENTED** technically; policy pending; `*.mbz` is now Git-ignored | | | | | |

Genuine scanner integration exists only in the "REAL clamd" column. The converter E2E tests that call `grant()` insert the scan record directly (the trusted store is exercised, the scanner is not).

### 28.3 Browser acceptance (synthetic, isolated)
Rig (nothing here touches the development database, Demo University or Savitha): a throwaway database `lms_browser` created in the existing Postgres container and migrated from scratch, a separate backend container and ARQ worker on their own Redis database (14), separate Vite dev servers (staff 5180, student 5181, second institution 5182), real Chrome via Playwright, the live `clamav` container for the platform's scanner settings. Two synthetic institutions; one APPROVED synthetic Moodle-origin package (converter output, **invented reviewer decision**, no real rights holder) and one UNAPPROVED copy; one enrolled synthetic student. Re-run with `e2e/reset-moodle-rig.sh` (needs the scratch seed scripts; see below) then `e2e/run-moodle.sh`; spec: `e2e/tests/moodle-import.spec.ts`; screenshots: `e2e/evidence-moodle/`.

| # | Journey step | Result | Evidence |
|---|---|---|---|
| 1 | Institution Admin opens Dataset Setup (existing page; no Moodle-only page) | PASS | 01-catalogue |
| 2 | Moodle package in the shared catalogue; approved one "Available", unapproved one "Unavailable" with the reasons and **no select control** | PASS | 01-catalogue |
| 3 | Details: source "Moodle course backup (converted)", rights holder, licence, scan, privacy, 16 unsupported items (16 accepted), "Incomplete conversion", approval | PASS | 02-details-warnings |
| 4 | Choose Default dataset, select, Import summary ("3 modules, 11 lessons"), Start import | PASS | 03-import-summary |
| 5 | Real worker completes; card shows Imported | PASS | 04-imported |
| 6 | Course in course management as **Draft**; builder shows the three modules and their sections/lessons, all Hidden/Draft | PASS | 05, 06 |
| 7 | Assign to the batch; **publishing is refused until a lesson is reviewed** ("Publish at least one lesson"); staff publish a lesson, its section and module; then publish the course | PASS | 07a, 07b, 07c |
| 8 | Student Portal: the course appears with the one reviewed lesson only; desktop and 390 px layouts | PASS | 08, 09, 10 |
| 9 | Second institution: no course; catalogue entry "Not imported" there | PASS | 11, 12 |
| 10 | Re-import: package shows Imported, no select control, still exactly one course | PASS | 13 |

Not covered by the browser run (honest list): a **failed import** displayed in the UI and **Retry** in the browser (the UI code and messages exist; the retry/recovery path is verified by the worker harness, `test_import_goes_through_queue_and_worker_and_retry_after_interruption`, and by the earlier integration tests, not by a browser); faculty-role (non-admin) publishing in the browser; the mobile layout of the admin pages (only the student course page was captured at 390 px); permission-restricted views for a non-admin staff role.

### 28.4 UI changes made in this task
* **Source label**: the catalogue Details and the Default-datasets row showed the raw recorded type `moodle_mbz`; they now say "Moodle course backup (converted)" (`sourceLabel()` in `governance.ts`, unit-tested; unknown types are still shown as recorded). Display only; no control changed.
* E2E tooling only: Playwright spec, `run-moodle.sh` (works around a broken pnpm link layout in `e2e/node_modules` by setting `NODE_PATH`), `reset-moodle-rig.sh`, expect timeout 30 s in `playwright.config.ts`.
* Everything else (catalogue, governance panel, summary dialog, progress, publishing) already existed and needed no change: the Moodle path is the existing Dataset Setup path.

### 28.5 Findings and outstanding defects (none hidden)
1. **No bulk review/publish for imported courses (usability, by design today).** Every imported lesson is a draft revision; staff must publish each lesson (and each section and module) one by one before learners see it. Correct as a review gate, slow for an 11-lesson course. Candidate improvement (needs a product decision, not done): "publish all reviewed lessons" with an audit record.
2. **Cold first load of the catalogue is slow** (several seconds with a skeleton; the first scan validates every package). Not an error; consider caching or a progress hint.
3. **Duplicate-looking cards** appear only because the unapproved fixture is a copy of the approved one (same title). Not a product defect.
4. **Unsupported activities are not individually visible in the card**, only counted in Details ("16 item(s): 16 accepted"); the per-item list is in `review.json`/the converter report. Acceptable now; list view is an improvement.
5. The 6 opt-in integration tests are skipped in a plain full run by design; the worker harness and `CLAMD_E2E` must be run explicitly (done here).
6. Seeding of the rig used scratch scripts outside the repository (database creation, tenant/user/enrolment seeding, a granted trusted-store decision with an invented reviewer). They are not product code and must not be reused against any real database.

### 28.6 Institution Admin and student experience (synthetic)
Admin: Dataset setup, Content sources (Courses = Default dataset), catalogue with an availability badge, governance panel and unsupported-content/incomplete-conversion warnings, Select for import, Import summary (modules, lessons, size, hash prefix), Start import, status in the catalogue and Default-datasets list, course appears as a Draft; Content builder to review; Assign to students; Publish. Student: sees only published, assigned content; an imported course shows only the lessons staff reviewed.

### 28.7 Classification of every item
| Item | Status |
|---|---|
| Converter (Moodle 2+ `.mbz` to format 1.0, report, review template, seal tool) | IMPLEMENTED, TESTED, VERIFIED WITH SYNTHETIC DATA |
| Detection of completion, restrictions (incl. pre-2.7 date limits), groups, gradebook, badges, competencies, unsupported modules; version recorded | IMPLEMENTED, TESTED, VERIFIED WITH SYNTHETIC DATA. Official Moodle source confirms the file names only; inner element names are not confirmed by a primary source; nested-record detection is a heuristic. NOT verified with a real backup |
| Undetectable by design: plugin-specific data, group-mode details, completion rules beyond what the XML names | NOT IMPLEMENTED (documented limitation) |
| Governance gates, trusted store, quarantine, platform-admin release, worker recheck, forced RLS | IMPLEMENTED, TESTED (unit, API, real worker, browser for display/gating) |
| Real ClamAV scanning (clamd INSTREAM), EICAR detection, outage fail-closed | IMPLEMENTED, TESTED against the live daemon (synthetic EICAR; not a real Moodle backup) |
| Converter output imported through the real worker, exactly once, tenant-isolated | TESTED, VERIFIED WITH SYNTHETIC DATA |
| Moodle packages through the existing Dataset Setup UI, staff review, publish, student visibility, tenant isolation, no re-import | TESTED, VERIFIED WITH SYNTHETIC DATA (browser) |
| Failed-import display and Retry in the browser | IMPLEMENTED; retry TESTED by integration and worker harness; **browser verification NOT DONE** |
| Source label in plain words | IMPLEMENTED, TESTED (unit) |
| Bulk lesson publish for imported courses | NOT IMPLEMENTED |
| Original `.mbz` retention technical control | NOT IMPLEMENTED; policy D6 PENDING OWNER APPROVAL |
| Package format 1.1 (`docs/PACKAGE_FORMAT_1_1_PROPOSAL.md`) | NOT IMPLEMENTED; **needs owner approval before any implementation** |
| Any import of a REAL Moodle backup | **VERIFIED WITH REAL MOODLE BACKUP: none. Not verified.** |
| All 14 decisions in `docs/OWNER_DECISIONS.md` | PENDING OWNER APPROVAL (no evidence of any recorded decision) |
| Production deployment, strict mode, migrations on real data | NOT DONE; not authorized by this task |

### 28.8 Owner decision checklist (all still PENDING; nothing is approved by this document)
Needs explicit approval: (1) D6 retention period and location for original `.mbz` files; (2) D3 source-file and D4 embedded-video policy; (3) D8 provenance attribution; (4) rights-holder authorization for any real course (a named holder and written grant, per package); (5) scanner policy: scanner list, freshness threshold, alert channel and owner; (6) strict-mode activation; (7) package format 1.1 (proposal only); (8) whether a bulk publish action for imported courses is wanted; (9) the release/production decisions in `docs/OWNER_DECISIONS.md`.

### 28.9 Prerequisites for a real Moodle backup acceptance (none met)
1. Owner decisions D3, D4, D6, D8 recorded; a named rights holder and written permission for the specific course. 2. A backup obtained by the owner under that permission, a course backup without user data, stored per D6. 3. Scanner healthy with current definitions (`check_scanner_health`), alert channel agreed. 4. Converter run, report and `review.json` reviewed by a human; unsupported items dispositioned. 5. Platform admin records the server scan and the authenticated approval; the package is placed in the catalogue. 6. Staging import through the UI and the worker, then a staff review of the structure against the original course, and a record of every difference. 7. Only then can this item be changed to "verified with real Moodle backup". Moodle 3.x/4.x/4.5 layout variants, the real element names for completion, restrictions, groups, gradebook, badges and competencies, and file-area hashes are all unconfirmed until that run.

### 28.10 Honest readiness assessment
Engineering for the synthetic path is complete and verified end to end, including the browser: an institution administrator **can use the finished UI workflow today** to import an approved, converted Moodle-origin package, review and publish it, and students see it, with tenant isolation and governance enforced. That is UI readiness, **not** authorization to import arbitrary real Moodle backups. Real-content readiness is NOT established: no real backup has been processed, no owner decision is recorded, no rights holder is named, and the real Moodle XML layouts are verified only against official file names and synthetic fixtures. Production remains blocked by the items in sections 22 and 24 and `docs/OWNER_DECISIONS.md`.

### 28.11 Final run record and cleanup
Final browser run (9 Dec 2026, after the source-label change, on a freshly reset rig): **7 passed**, 1.2 min, `EXIT=0`. Earlier runs in the same task failed for test or rig reasons only (wrong route, radio selectors, a second-hand rig state after a successful import, a Docker restart that had stopped the dev Postgres/Redis containers, which were started again without data loss); none exposed a product defect. After the run the rig backend/worker containers and the three Vite servers were removed; the throwaway database `lms_browser` remains in the local Postgres container (safe to drop; it holds only synthetic data). Integrity afterwards: Git HEAD unchanged (no commits, no stash), `infra/caddy/root.crt` unchanged, development database at revision 0023 with 2 tenants, 4 courses, 0 quarantines, all owner decisions still PENDING.

## 29. Controlled user acceptance preparation: failure and retry, faculty, mobile, performance (9 Dec 2026)

**Still not a production authorization, and still no real Moodle backup.** Everything below is SYNTHETIC verification on the throwaway rig of section 28.3 (separate database `lms_browser`; Demo University and Savitha untouched; no migration on a real database; strict mode off). New companion documents: `docs/OWNER_DECISION_SUMMARY.md` (all 14 decisions, all PENDING) and `docs/MOODLE_REAL_BACKUP_ACCEPTANCE_CHECKLIST.md` (formal checklist; nothing in it has been carried out).

### 29.1 Result of the full browser run (clean rig, 9 Dec 2026)
`e2e/run-moodle.sh` (specs `moodle-import.spec.ts` and `moodle-uat.spec.ts`): **11 passed, 2.3 min, EXIT 0.** Evidence: `e2e/evidence-moodle/` (screenshots 01 to 27). The rig now seeds three catalogue packages: the main approved package, a second approved package ("Synthetic Retry Lab 202", code SYN-202) for the failure scenario, and an unapproved copy.

| Gap from section 28.3 | Result | How it was verified |
|---|---|---|
| A. Failed import | **PASS** | The worker was stopped, an import was queued in the UI, the platform's approval was then **revoked** (a real trusted-store decision), the worker was restarted. The job failed with `GOVERNANCE_BLOCKED`; no course was created. The UI showed "Import failed", "Approval revoked: The approval of this package was revoked by an authorised reviewer. It cannot be imported until it is reviewed and approved again.", and in the history "The platform no longer approves this package for import ... Nothing was imported; ask the platform administrator. (GOVERNANCE_BLOCKED)" |
| A. Retry and recovery | **PASS** | While the withdrawal stood the card was blocked (no select control). After a new approval, **Retry failed** imported the package; exactly one course with that title exists; the retry control and the select control are gone afterwards (duplicate protection) |
| B. Faculty permissions | **PASS (negative paths)** | A faculty account has no "Dataset setup" link; opening the page shows "You don't have access to this page"; the server refuses `POST /dataset-setup/start` (401/403) and `publish`/`unpublish` (403/404); the Courses page offers no "Publish course" action. Authorized staff publishing (Institution Admin) was verified in section 28.3. A faculty account that has been granted the publish permission was NOT tested |
| C. Mobile (390 x 844, touch) | **PASS after one fix** | Catalogue, selection, import summary dialog, queued, failed (with message) and recovered states all fit the screen with no horizontal scroll (scrollWidth equals the viewport). Admin course pages and the builder were not tested at mobile size |
| D. Catalogue cold-start | **Investigated; no backend change made** | See 29.3 |

### 29.2 UI changes made in this task (display only; no control, permission or governance behaviour changed)
1. **Mobile overflow fix.** The "External source · Moodle course backup (converted)" badge in the Default datasets list could not wrap (badges are `nowrap`), made the page 433 px wide on a 390 px screen and pushed the centred dialogs off screen. The badge now wraps (`max-w-full whitespace-normal break-words`). Found by the new mobile test; my own earlier, longer label had made it worse.
2. **Wording of the revoked notice.** The notice said "withdrew approval of this package after it was imported" even when nothing had been imported (contradicting "Nothing was imported" beside it). It now says "...so it cannot be imported. No course was created; ask your platform administrator." when the item is not completed, and keeps the old text when a course exists.
3. **Loading state.** The Dataset setup page showed a bare skeleton; it now shows "Loading dataset setup and the catalogue…" in an `aria-busy` status region.
Checks: `tsc -b` clean, governance display tests pass (9/9), the browser run above.

### 29.3 Catalogue performance investigation (measured; honest result)
| Measurement (rig, Docker on Windows) | Cold | Warm |
|---|---|---|
| `GET /dataset-catalog` (3 packages) | 1.5 s (first validation in the process) | 0.3 s |
| `GET /dataset-setup` | 0.4 s | 0.4 to 0.6 s |
| Catalogue visible in the browser after navigating to the page | about 2.1 s | about 1.6 s |
| Requests on page open | 6, all needed; the two catalogue queries share query keys (no duplicate fetches) | same |
Profile of one catalogue build: reading the trusted store about 76 ms (a new database connection each time: `dataset_trust` uses a `NullPool`), directory scan about 86 ms, of which most is `stat` calls on the Windows bind mount (a rig artefact; native Linux disks are much faster), hashing and validation cached by content digest.
Conclusions: (a) the earlier "several seconds" first view was mostly the Vite development server compiling the page on first use plus the one-time first validation; a production build has no compile step. (b) **No safe backend optimisation was made**: caching the governance result would break the stated requirement that a revocation applies at once, and replacing the per-request connection with a pool risks event-loop binding problems in tests; neither is justified for tens of milliseconds. (c) The only change is the visible loading message. (d) For many packages the cost grows with package count (every build hashes each file and evaluates every package); if the catalogue grows to hundreds of packages, a bounded per-request cache with an explicit revocation check should be designed and measured then.

### 29.4 New findings (not hidden)
1. **Retry is still offered while the approval is revoked.** "Retry failed" shows "Retry started" and the item stayed Failed and nothing was imported (the worker-side governance recheck holds). Safe but misleading; a better behaviour is to disable Retry with the reason while the card says "Approval revoked". Not changed (needs a small product decision).
2. **Revoked package disappears from the "Default datasets" list** while the catalogue card and the history row explain why; acceptable.
3. Faculty review/publish with an explicitly granted publish permission, and the admin pages other than Dataset setup at mobile size, are not browser-tested.
4. Bulk publish for imported courses is still not implemented (section 28.5 item 1).

### 29.5 What remains before controlled user acceptance with real content
Owner decisions (`docs/OWNER_DECISION_SUMMARY.md`, all PENDING: D6, scanner list, thresholds, alert channel are blocking for real acceptance), a named rights holder with written permission, an authorized user-data-free backup, and then the gates of `docs/MOODLE_REAL_BACKUP_ACCEPTANCE_CHECKLIST.md`. Until that is done the status of real Moodle compatibility is **NOT VERIFIED**.

### 29.6 Classification additions
| Item | Status |
|---|---|
| Failed import display and Retry recovery in the browser | TESTED, VERIFIED WITH SYNTHETIC DATA |
| Faculty denied Dataset setup and publishing (UI and API) | TESTED, VERIFIED WITH SYNTHETIC DATA |
| Mobile layout of Dataset setup (390 px) | TESTED, VERIFIED WITH SYNTHETIC DATA (after fix) |
| Catalogue performance | MEASURED; no code optimisation; loading text IMPLEMENTED |
| Owner decision summary (14 decisions) | IMPLEMENTED as a document; every decision PENDING OWNER APPROVAL |
| Real-backup acceptance checklist | IMPLEMENTED as a document; NOT carried out; VERIFIED WITH REAL MOODLE BACKUP: none |
| Disable Retry while revoked; bulk publish; granted-permission faculty test | NOT IMPLEMENTED |


## 30. Controlled UAT: final product hardening (9 Dec 2026)

**Still not a production authorization. No real Moodle backup was processed; nothing here is verified with real Moodle content.** All results are SYNTHETIC, on the throwaway rig (database `lms_browser`, Redis db 14) and the isolated test database. Sections 27 to 29 and their evidence remain valid and unchanged.

### 30.1 Final Retry behaviour (governance)
| Situation | What staff see | Server behaviour |
|---|---|---|
| Failed import, package still approved and import-ready | "Retry failed" is offered | Retry re-queues the same item; the worker rechecks governance |
| Failed import, platform approval withdrawn (revoked or rejected) | **No Retry button.** A notice says the import cannot be retried until the platform approves the package again and to ask the **platform administrator**; the page badge says the same and that nothing was imported | A retry request is refused with 422 `RETRY_BLOCKED` (previously a keyless retry was a silent no-op); a keyed retry gives 422 `DATASET_NOT_AVAILABLE`. The worker still rechecks (`GOVERNANCE_BLOCKED`) |
| Approval reinstated | Retry returns after the page is reloaded (the page keeps a 15 s query cache) | Retry imports once; exactly one course exists; the Retry control disappears |

The API exposes `retryable` and `retryBlockedReason` (`GOVERNANCE_REVOKED`, `DATASET_MISSING`, `NOT_IMPORTABLE`) per item; the UI is a display aid only, never the control. Tests: `test_dataset_retry_governance.py`, `governance.test.mjs` (10), browser A3 (screenshots 24, 24-refused, 25).

### 30.2 Admin course management at 390 px and desktop (browser, synthetic)
`e2e/tests/moodle-uat2-admin-mobile.spec.ts` (mobile 390x844 touch, desktop 1360x900) covers the course list, row menu, unpublish confirmation, audience dialog, builder, module menu, lesson editor, lesson publish dialog. Evidence: `e2e/evidence-moodle/30` to `37` (each mobile and desktop). Three genuine defects were found and fixed; the enterprise design is unchanged:
1. **Row actions unreachable on mobile**: the menu button was off-screen in the sideways-scrolling table. The actions column is now sticky on the right (`CoursesPage.tsx`).
2. **Unpublish had no confirmation**: it took effect immediately. It now asks first ("Students will stop seeing this course immediately. Content, assignments and progress are kept"), with Cancel changing nothing.
3. **Tapping a lesson showed nothing on small screens**: the editor sits below a long outline. The builder now scrolls the editor into view below 1024 px (`CourseBuilderPage.tsx`).
Known cosmetic point: the sticky header cell of the actions column is slightly lighter than the header band.

### 30.3 Faculty and publishing permission matrix
Investigated in `authz/system_roles.py`, `modules/people/roles.py` and the publish endpoints. **No permission is granted automatically.**
| Role | `course.publish` by default | Notes |
|---|---|---|
| Institution Admin | yes (all permissions) | |
| Academic Admin | yes | |
| Department Head | **no** | create, update, content, archive, assign, instructor management |
| Campus Admin | **no** | view only |
| Faculty (section/course scope) | **no** | view, update, content (draft authoring) |
| Course Instructor (course scope) | **no** | view, update, content (draft authoring) |
| Custom role | only if an administrator explicitly adds `course.publish` | custom roles can be tenant, campus, department, program, batch or section scoped, **not course scope**; an administrator cannot grant a permission they do not hold |

Explicitly authorized faculty publishing **is supported** through such a custom role. A holder scoped to a department that does not contain the course gets 404 (existence hidden) and the course stays draft. Test: `test_course_publish_permission_matrix.py` (faculty, department head and a custom role without publish get 403; a custom role with `course.publish` gets 200 for publish and unpublish; out-of-scope holder refused). Browser B confirms a faculty account has no Dataset setup and no publish control. Whether to create such a role for UAT faculty is an owner decision.

### 30.4 Bulk publishing
Technical proposal only: `docs/BULK_PUBLISH_PROPOSAL.md`. **Not implemented and not approved**; it carries five owner decisions. Package format 1.1 is likewise not implemented (`docs/PACKAGE_FORMAT_1_1_PROPOSAL.md`).

### 30.5 Final regression (9 Dec 2026; sequential, no shared-database concurrency)
| Suite | Result |
|---|---|
| Converter unit tests | 156 OK |
| Backend unit tests | 316 passed, 1 skipped |
| Frontend governance tests / `tsc` | 10 of 10 / clean |
| Integration: dataset setup, selection, combined, history, governance API and authority, catalogue API, retry governance, governed Moodle E2E, tenant isolation golden | **75 passed** (10 min) |
| Converter E2E and real ClamAV scan (`CLAMD_E2E=1`) | 4 passed |
| Worker harness (`run-worker-e2e.sh`) | 6 passed |
| Publish permission matrix | 1 passed |
| Browser acceptance (`e2e/run-moodle.sh`, 13 tests: import 7, UAT A1 to A3 and B, admin mobile and desktop) | **13 passed, 2.6 min** on a clean rig |

Notes: two earlier browser runs failed for test reasons only, now fixed in the specs. The retry-recovery step reused client-side navigation, which served the page's 15 s query cache after re-approval (the spec now reloads). One run also hit an intermittent step 7 menu-item timeout (the row menu item was detached while the list re-rendered; it passed in the next clean runs and was not reproduced). Running the converter suite alongside the browser run overloads cold catalogue validation (16 to 27 s), so heavy suites must not run together. Quarantine has no standalone suite; it is covered by `test_dataset_governance_authority_api.py`, part of the 75 above.

### 30.6 Controlled UAT readiness
**Ready for controlled UAT on a non-production environment with SYNTHETIC or owner-approved content only**, by named testers, with the owner decisions below recorded first. Not ready for production or for real Moodle content.

### 30.7 Remaining owner decisions
The 14 decisions in `docs/OWNER_DECISION_SUMMARY.md` remain **PENDING OWNER APPROVAL**, plus: whether to approve bulk publishing and which review-completion rule applies; whether UAT faculty get an explicit custom publish role; whether to move strict governance mode on after UAT. Nothing was marked approved by this work.

### 30.8 Real Moodle acceptance prerequisites
All steps of `docs/MOODLE_REAL_BACKUP_ACCEPTANCE_CHECKLIST.md`: an owner-approved real backup with documented rights, a named reviewer, the real ClamAV scan with the production signature set, privacy review of converted content, platform-admin approval bound to the package SHA-256, and a non-production target. **VERIFIED WITH REAL MOODLE BACKUP: none.**


## 31. Controlled UAT preparation and owner approval readiness (9 Dec 2026)

**Documentation and planning only. No UAT has been conducted, no real Moodle backup was obtained or processed, nothing was approved, and no engineering behaviour changed.** Git HEAD remained `8fdf311`; nothing was committed.

| Document | Purpose | State |
|---|---|---|
| `docs/MOODLE_CONTROLLED_UAT_PLAN.md` | UAT objectives, scope and exclusions, tester placeholders, required approvals, synthetic dataset requirements, test cases, the 37-row test matrix (Institution Admin, Academic Admin, faculty without and with an explicitly granted scoped role, Student, Platform Administrator, tenant isolation, mobile), defect procedure, environment checklist (15 rows), acceptance criteria, sign-off | WRITTEN; every name, actual result and signature blank |
| `docs/MOODLE_UAT_OWNER_DECISION_TRACKER.md` | The 14 existing decisions with recommendation, owner, status, date, dependencies and what each blocks (UAT, real Moodle, production), plus three new gates: N1 UAT go-ahead, N2 explicit faculty publish role, N3 bulk publishing (with its five sub-decisions) | WRITTEN; all 17 PENDING |
| `docs/MOODLE_REAL_BACKUP_ACCEPTANCE_CHECKLIST.md` | Reviewed against the requested elements; all twelve are covered; a coverage table and two clarifications were appended | REVIEWED; not carried out |

Correction to section 30.7: it listed "strict governance after UAT" as an extra decision. That is existing decision 12 and is not new; the three genuinely new gates are N1, N2 and N3 above.

Status: **controlled UAT can begin only after N1 is approved by the owner in writing** with named testers and a prepared dedicated non-production environment (plan section 9); N2 is needed only for the faculty-with-grant rows. Synthetic-only UAT is not blocked by any of the 14 original decisions. Real Moodle acceptance remains blocked by decisions 3 to 7 (and 1, 2, 10 where relevant) and by the separate written go-ahead. VERIFIED WITH REAL MOODLE BACKUP: none.


## 32. One-hour final readiness run (9 Dec 2026): UAT BLOCKED
Preflight only; full record in `docs/MOODLE_ONE_HOUR_FINAL_STATUS.md`. **Controlled UAT was not conducted**: N1 has no written approval, no testers are named, and no isolated UAT environment exists (the only running stack is development, database `lms`). Verified read-only on the dev stack: backend health, Redis, PostgreSQL (`lms` at 0023), worker, ClamAV (definitions 27.0 h, self-test and EICAR pass), strict mode OFF. No suite was re-run, no defect found, no code changed. All 17 decisions remain PENDING. Real Moodle acceptance BLOCKED; production NO-GO. Next action: owner approves N1, names testers and provides a dedicated UAT environment.


## 33. UAT execution request (9 Dec 2026): preconditions still unmet
A request to set up and execute controlled UAT was received, conditional on written N1 approval, named testers and a dedicated host. None exists, so nothing was prepared or executed; all 37 matrix rows are NOT EXECUTED (0 PASS, 0 FAIL). Record: `docs/MOODLE_CONTROLLED_UAT_FINAL_REPORT.md`. Owner decisions all PENDING; real Moodle BLOCKED; production NO-GO.
