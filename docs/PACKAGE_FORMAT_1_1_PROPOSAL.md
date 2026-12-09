# Proposal: AgnoHire course package format 1.1 (backward compatible)

**Status: PROPOSAL ONLY. NOT IMPLEMENTED. PENDING OWNER APPROVAL.** Prepared 8 December 2026. No code, schema or importer was changed.
Source of facts: `backend/app/modules/lms/import_format.py` (format 1.0), the existing assignments module (`coursework.py`, tables `assignments`, `assignment_*`), `lesson_progress`, and the Moodle conversion findings in `docs/MOODLE_INTEGRATION_READINESS.md` sections 27 and 28.

## 1. Why, and what 1.0 can and cannot carry
Format 1.0 carries: course (title, code, summary, description, learning objectives, duration, thumbnail, category code), modules, sections, lessons of type `text | document | video | link`, file and link resources, free-form `extensions`. It rejects another MAJOR, ignores unknown fields and keeps `extensions` unstored.
The platform today has: native **assignments** with an optional rubric, submissions and evaluations; lesson progress (opened/complete flags). It has **no quiz or question engine, no completion rules engine, no activity restrictions, no grade book.**
Hence what Moodle content cannot be carried today, ordered by how much new platform capability it needs:

| Capability | Needs a new platform domain? | Value for Moodle courses |
|---|---|---|
| Learning objectives | No (1.0 already has `learningObjectives`; converter change only) | Low-medium |
| First-class source and rights (D8) | Yes: catalogue-side (platform) storage, owner decision | Medium (audit, attribution) |
| Unsupported-item records visible to staff | Small: a tenant table or the existing audit stream | Medium |
| Assignments (instructions, attachments, max marks, due date) | **No**: maps to existing assignments | **High** |
| Date-based availability (open/close) | Small: `publishAt` exists for assignments | Medium |
| Completion rules | Yes: rules engine on top of `lesson_progress` | Medium |
| Other restrictions (grade, group, profile) | Yes: a rules engine | Low |
| Quizzes and question banks | **Yes: a whole assessment domain** (question types, attempts, grading, answer-key protection) | High but very large |
| Forum, chat, wiki, SCORM, H5P, LTI, workshop, database | Yes, each a product | Not proposed |

## 2. Essential versus optional
* **Essential for a useful Moodle import (propose first, "1.1-core"):** (a) `assignments[]` mapped to the existing assignment module; (b) `source` and `rights` blocks, first-class and validated (only if D8 is approved); (c) `unsupported[]` records so staff see what was not converted; (d) objectives populated from named Moodle competencies is a converter-only change and needs no format change.
* **Optional enhancements ("1.1-extended", separate approval each):** date availability on lessons and modules; completion rules; grading metadata beyond assignment max marks.
* **Major future work, not part of 1.1 (propose as format 2.0 or a separate assessment module):** quizzes, question banks, other activity types.

## 3. Proposed schema (additive; all new fields optional; `formatVersion` "1.1")
```
manifest
  formatVersion: "1.1"
  course: ... (unchanged) + assignments?: AssignmentM[]  (max 200)
  source?:  { type: "moodle-backup"|"native"|..., reference: string(<=200), originalCourseId?: string, sourceVersion?: string, sourceDate?: ISO8601 }
  rights?:  { holder: string, licence: string, licenceUrl?: https-url, grantReference: string, grantScope: string }   (descriptive; never an authorization)
  unsupported?: UnsupportedM[]  (max 2000)

AssignmentM  { key, title(<=200), instructionsMarkdown(<=100000), moduleKey?, sectionKey?, maxMarks?: number(0-1000),
               dueAt?: ISO8601, resources?: ResourceM[] (<=20, same rules as lessons), rubric?: { criteria: [{title, maxMarks}] (<=20) } }
UnsupportedM { sourceId: string(<=64), kind: string(<=40), title(<=200), reason: enum, severity: info|warning|error, action: string(<=300), disposition?: enum }
```
Quizzes are intentionally absent. A quiz or question bank in a 1.1 package would stay in `unsupported[]`.
Everything under `extensions` stays vendor data, unstored.

## 4. Compatibility
* **Existing packages:** 1.0 packages keep importing unchanged (the reader already accepts any MINOR of major 1). The three native packages (hashes PYF-101 `6018675c…`, JAV-101 `7535115b…`, C-101 `866bd31d…`) are NOT modified; they stay 1.0.
* **Older importers:** an importer without 1.1 support ignores the unknown fields, so a 1.1 package still imports as a 1.0 course (without assignments). This must be explicit in the release notes: nothing is silently lost *inside* the platform because `unsupported[]` is also written into the review record.
* **Catalogue:** the catalogue is not expected to branch on the MINOR (to be confirmed when implementing); governance (rights, scan, approval, review seal) is unchanged and remains bound to the package SHA-256. `rights` in the manifest never replaces the sealed review.
* **Rollback:** keep reading 1.0 forever; 1.1 writers can be turned off by configuration.

## 5. Importer changes (only after approval)
1. `import_format.py`: add the optional models above (`extra="ignore"` stays); validate keys with the existing `Key` pattern; run the forbidden-key scan on the new fields (it already covers the whole document).
2. `import_packages.py` / `services/import_course.py`: create assignments through the existing assignment service (same permission and tenant context as the lesson import), never directly with SQL; draft state only; staff still review and publish.
3. Catalogue: show counts of assignments and unsupported items.
4. Worker: no new job type; the same job imports lessons and assignments inside one tenant transaction so a failure leaves no partial course (current all-or-nothing behaviour).
5. Migration: **none** for assignments (existing tables). `source`/`rights` storage (only if D8 approved) needs one additive tenant-agnostic or tenant table with forced RLS; `unsupported[]` storage needs one additive tenant table with forced RLS (tenant_id, import id, rows). Both are new migrations and need the usual backup, review and rehearsal.

## 6. Tenant isolation implications
New tenant tables carry `tenant_id`, ENABLE and FORCE row-level security with the same `app_tenant_id()` policy as the other tenant tables, and are written only inside the bound tenant context of the import. Platform-level provenance (if stored for the catalogue) follows the append-only, platform-admin-write pattern of migration 0022. No cross-tenant read path is introduced; the existing isolation suite is extended to cover the new tables.

## 7. Validation and security requirements
* Size and count caps on every new list and string; Markdown goes through the existing `clean_markdown` and the browser-side sanitizer; links http(s) only; file resources validated exactly as lesson resources (type allow-list, magic bytes, scan).
* `dueAt` and numbers validated (finite, bounded); marks never trusted as grades of any learner (a package carries no learner data; the forbidden-key rules stay).
* No executable content, no remote includes, no HTML.
* Governance unchanged: external packages still need rights, privacy review, server scan, authenticated approval, worker recheck. `unsupported[]` dispositions remain reviewer decisions in `review.json`.

## 8. Test strategy
Unit: schema accepts/rejects every new field (bounds, forbidden keys, unknown enum values ignored or rejected as designed). Property: any 1.0 fixture still validates identically (golden tests on the three native packages and the converter fixtures). Integration: 1.1 package through catalogue, governance and worker; assignments created as drafts inside one tenant; failure mid-import leaves nothing; retry creates no duplicate; second tenant sees nothing. Compatibility: a 1.1 package read by the unchanged 1.0 reader. Converter: deterministic output; the importer-compat harness extended. Security: forbidden keys in new fields, oversized lists, path traversal in assignment resources, EICAR in an assignment attachment through the real scanner.

## 9. Owner decisions needed before any work
1. Approve format 1.1-core at all (assignments, `unsupported[]`)? 2. Approve first-class `source`/`rights` storage (this is decision D8)? 3. Is a quiz engine in scope (a separate product decision, not part of 1.1)? 4. Completion rules and restrictions: in or out of scope?
**Format 1.1 requires explicit owner approval; nothing is implemented.**
