# LMS-AH — Universal Content Ingestion Architecture and Decision Brief

Status: **design only, for project-owner approval.** No application code, schema, database,
dataset package, container, volume or Redis state was changed to produce this document. Written
4 Dec 2026.

How this was produced: the current code and the existing documents were read. Each finding is
tagged:

- **[VERIFIED]** read in the current source (file given). Code-reading only; nothing was executed
  for this document.
- **[OBSERVED]** seen during the isolated C-101 import of 4 Dec 2026 (evidence in
  `c:\LMS backup\backups\c101-evidence\`).
- **[PROPOSED]** new design that does not exist yet.
- **[OWNER]** needs a decision by the project owner.

This document builds on, and does not replace:

- `datasets/PACKAGE_STANDARD.md`: the current package standard
- `datasets/MOODLE_INGESTION_PROPOSAL.md`: the first Moodle proposal; §3 lists its gaps
- `docs/CONTENT_IMPORT_EXECUTION_READINESS.md`: the package format specification that
  `import_format.py` refers to
- `docs/SHARED_CONTENT_LIBRARY_ARCHITECTURE.md` and `..._IMPLEMENTATION_BLUEPRINT.md`: the platform
  library, licence catalogue and `content_provenance` design. This document reuses their licence
  policy and provenance tables rather than inventing parallel ones.

---

## 1. Executive summary

1. **One pipeline, many sources.** Every source becomes the same standard package, through an
   offline adapter: internal authoring (as for JAV-101, PYF-101 and C-101), Moodle `.mbz`, and
   later IMS Common Cartridge or plain Markdown folders. The tenant import path stays the only path
   into an institution: catalogue → Dataset Setup → worker → `validate_package` →
   `import_course_package`. It does not change.
2. **Keep "source" and "provider" apart.** `provider` (in `catalog.json` and `dataset_providers.py`)
   says *how the platform imports* an entry. A converted Moodle course is an ordinary native
   package, so its provider stays `native_course`. *Where the content came from* is a new `source`
   block in the package. The first proposal mixed the two (its optional `moodle_backup` provider).
   That would have created a second import path.
3. **Package format 1.1 is additive, so the three existing packages keep working.** The importer
   ignores unknown fields (`extra="ignore"`). New optional fields (source, rights, descriptions,
   provider, original filename, checksums, unsupported content) can be added in a minor version
   without touching the importer, and 1.0 packages stay valid. **One trap:** the importer rejects
   any key named `owner`, `permission(s)`, `authorization`, `user`, `role`, `token` or `secret`
   *anywhere* in the manifest. Licence and authorization metadata must therefore use other names
   (§4.3).
4. **Today the metadata is lossless in the package and lossy in the database.** The original ZIP is
   kept in tenant storage. The database stores neither resource descriptions, providers, licences
   nor source references. Persisting them is a deliberate, approved importer change (Phase 3), not
   a side effect.
5. **A person must approve before publication.** A converted package reaches the catalogue only
   with a review record bound to the exact ZIP SHA-256. Unsupported content is never dropped
   silently: it is listed in the manifest and in the conversion report, and the reviewer records a
   decision for each item.

---

## 2. Current architecture (as built)

```
 datasets/ (repo, mounted read-only at /srv/datasets in backend only)
   courses/<key>/{catalog.json, package/, dist/<zip>, dist/<zip>.sha256, src/}
        |  read per request, cached by (path, size, mtime)
        v
 dataset_catalog.py  -- import-ready = 1 ZIP + matching sidecar SHA-256 + inspect_archive +
        |               parse_manifest + check_manifest (read-only)              [VERIFIED]
        v
 Dataset Setup API (course.create / course.content.manage)                    [VERIFIED]
   preview -> start/retry -> dataset_setup_items (UNIQUE tenant,domain,key) + dataset_setup_runs
        |  ARQ job payload = tenant id + item id only
        v
 worker: bind_tenant -> copy ZIP to tenants/<t>/lms/imports/<id>/package.zip
         -> validate_package -> import_course_package (draft course)          [VERIFIED/OBSERVED]
        v
 tenant rows (forced RLS): courses, course_modules, course_sections, course_lessons,
   course_lesson_revisions (draft), course_lesson_resources, content_files, content_imports.report
 bytes: tenants/<t>/lms/files/<file_id> (+ previews/<file_id>.pdf on first preview)
        v
 student portal: published revisions only, signed file URLs, links as "Open link" (new tab)
```

| Element | Today | Source |
|---|---|---|
| Package format | `agnohire-course-package` 1.x; one supported major; unknown fields ignored; `extensions` "stored nowhere, never interpreted" | `lms/import_format.py` |
| Structure | Course → Module → (optional Section) → Lesson; keys `^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$`, unique per level | `import_format.py`, `check_manifest` |
| Lesson types | `text`, `document`, `video`, `link`. No activity, assessment or "required" flag in the manifest (imported lessons get the DB default `is_required = true`) | `import_format.LessonM`, `models.CourseLesson` |
| Resource fields | `kind`, `path` or `url`, `title`, `primary`, `downloadable`. Anything else is silently dropped | `import_format.ResourceM` |
| Package metadata | `package.title/description/generator/exportedAt` is recorded only in the import report (warning `PACKAGE_METADATA_NOT_STORED`) | `services/import_course.py` |
| Integrity | ZIP SHA-256 sidecar (catalogue and copy step), `content_imports.sha256` and `manifest_sha256`, `content_files.sha256` per file | `dataset_catalog.py`, `models.py` |
| Stable ids | module, section and lesson `key` → DB ids in the import report's idMap (used by the update diff) | `dataset_setup` updates |
| File types | pdf, doc(x), ppt(x), xls(x), txt, csv, png, jpg/jpeg, gif, webp, mp4, webm; magic-byte checked; served `nosniff` | `lms/filetypes.py`, `build_dataset.py` |
| Previews | LibreOffice for doc/docx/ppt/pptx/xls/xlsx/txt/csv, cached per file | `lms/previews.py` |
| External video | link resource; learners get an "Open link" button. Production CSP: `default-src 'self'` with no `frame-src`, so no third-party player can load | `infra/caddy/Caddyfile.prod`, `LessonPage.tsx` |
| Assessments | Coursework assignments and rubrics exist (migrations 0015/0016) but cannot be imported from a package. No quiz or question-bank tables exist | `alembic/versions`, `models.py` |
| Catalogue metadata | `catalog.json` fields read field by field; unknown fields ignored; no licence, source or review fields | `dataset_catalog._read_meta` |
| Providers | registry with capabilities; only `native_course` can import | `services/dataset_providers.py` |
| Package limits | 200 MB ZIP, 2000 entries, 1 GB expanded, ratio ≤ 100, 100 MB per file, 50 MB bundled video, 20 resources per lesson, 400 KB body file, 500 lessons per course | `PACKAGE_STANDARD.md`, `content_rules.py` |

The isolated C-101 import confirmed this pipeline end to end: 17/51/69, 25 files, 32 links, RLS,
duplicate protection, and desktop and mobile rendering **[OBSERVED]**.

---

## 3. Confirmed gaps

### 3.1 Gaps in the platform

| # | Gap | Impact | Source |
|---|---|---|---|
| G1 | No source, licence, attribution or rights-grant fields in the manifest or `catalog.json` | Provenance cannot travel with content; licence compliance cannot be checked | `import_format.py`, `dataset_catalog.py` [VERIFIED] |
| G2 | Resource `description` and `provider` (and anything else extra) are **silently dropped** | Authors believe they are stored. C-101 lost its video descriptions and providers this way | `ResourceM` `extra="ignore"` [VERIFIED/OBSERVED] |
| G3 | The database has no provenance: no source reference, licence, attribution or original reference on courses, lessons, resources or files. `content_provenance` is designed but not built | Attribution cannot be shown to learners; nothing can be audited later | `models.py`; `SHARED_CONTENT_LIBRARY_ARCHITECTURE.md` §8 [VERIFIED] |
| G4 | The catalogue's import-ready rule ignores licence and human review | Any well-formed ZIP placed in `datasets/` is offered to every institution | `dataset_catalog.py` [VERIFIED] |
| G5 | **Forbidden-key collision.** `owner`, `permission`, `permissions`, `authorization`, `user`, `role`, `token` and `secret` are rejected anywhere in a manifest, including inside `extensions` | A naive licence block (`"owner": …`, `"permission": …`) makes the existing importer refuse the package | `import_format.FORBIDDEN_KEYS`, `find_forbidden_keys` [VERIFIED] |
| G6 | Every file in the ZIP must be referenced by the manifest, and JSON is not an allowed file type | Provenance or report files cannot be shipped *inside* the ZIP; they belong in the manifest or in the dataset folder | `check_manifest`, `filetypes.py` [VERIFIED] |
| G7 | No activity or assessment types in the format; no quiz tables | Moodle quiz, assignment and question-bank content can only be described, not imported | `LessonM`, migrations [VERIFIED] |
| G8 | No "optional lesson" flag in the manifest | Placeholder lessons for unsupported content would count towards learner progress | `LessonM` vs `course_lessons.is_required` [VERIFIED] |
| G9 | No source-code file types | Code ships as `.txt` (C-101 workaround) | `filetypes.py`, `build_dataset.py`, `previews.py` [VERIFIED] |
| G10 | No embedded video; the CSP forbids third-party frames | Learners always leave the portal to watch | `Caddyfile.prod`, `LessonPage.tsx` [VERIFIED] |
| G11 | No content version separate from the package version (version comes from `catalog.json` or the ZIP name) | Cannot tell a repackaging (same content) from a content change | `dataset_catalog.py` [VERIFIED] |
| G12 | No review or approval record; the catalogue folder is the library | No four-eyes check before every institution sees a package | — |

### 3.2 Gaps in `MOODLE_INGESTION_PROPOSAL.md`

| # | Gap or error | Correction in this document |
|---|---|---|
| P1 | Suggests an optional `moodle_backup` *provider* | Source ≠ provider; converted content stays `native_course` (§1.2, §5.1) |
| P2 | Puts `provenance.json` and the report only beside the package, with no manifest-level fields | Provenance is first-class in manifest 1.1 (§4); the folder holds the full report |
| P3 | Does not mention the forbidden-key collision | §4.3 naming rules |
| P4 | Unsupported content lives only in the report | Structured `unsupported[]` in the manifest + report + reviewer decision for each item (§6.6) |
| P5 | Converter would import backend code directly | Validation runs in the backend image, read-only (as for C-101); no import coupling (§5.3) |
| P6 | Extraction runs on the host | Disposable container, no network, read-only input, resource limits (§6.1) |
| P7 | Assessments are "later" with no data-handling rule | Question banks and answer keys are kept out of the shipped package, in a restricted source-artifact store (§6.4) |
| P8 | No review state machine bound to a checksum | `review.json` bound to the ZIP SHA-256 and the report SHA-256 (§7) |
| P9 | No reproducibility requirement | Deterministic conversion: same input + converter version → same ZIP SHA-256 (§5.3) |
| P10 | Size limits not addressed (Moodle courses are often > 200 MB) | Splitting rules plus "host and link" for large media (§6.3) |
| P11 | No scrubbing of credentials embedded in content | URL and token scrubbing step (§6.5) |
| P12 | No Moodle-version test matrix or limits on synthetic fixtures | Phase 1 acceptance (§9) |

---

## 4. Universal content standard: package format 1.1 [PROPOSED]

### 4.1 Compatibility contract

- `formatVersion` "1.1". All new fields are **optional**. A 1.0 package stays valid. The current
  importer reads 1.1 packages and **ignores** the new fields, which stay in the retained ZIP
  (`tenants/<t>/lms/imports/<id>/package.zip`) and in the dataset folder.
- No existing field changes meaning. No required field is added within major 1.
- JAV-101, PYF-101 and C-101 v1.0 are untouched. They may gain 1.1 metadata only as **new
  versions** (a new ZIP and sidecar), never by editing a released ZIP.

### 4.2 Fields (all optional)

```jsonc
{
  "format": "agnohire-course-package",
  "formatVersion": "1.1",
  "package": {
    "title": "...", "description": "...", "generator": "agnohire-moodle-converter/1.0.0",
    "exportedAt": "2026-12-04T00:00:00Z",
    "packageVersion": "1.0.0",          // release of this ZIP (semver)
    "contentVersion": 3,                // increases only when learner-visible content changes
    "contentSha256": "...",             // hash over normalized manifest + file hashes (not the ZIP bytes)
    "source": {
      "type": "moodle_mbz",             // native | moodle_mbz | imscc | markdown_folder | ...
      "id": "mbz:sha256:<hash of original backup>",
      "reference": "backup-moodle2-course-17-cs101-20261201.mbz",
      "sourceVersion": "Moodle 4.1.9 (Build: ...)",
      "convertedAt": "2026-12-04T00:00:00Z",
      "converter": {"name": "agnohire-moodle-converter", "version": "1.0.0"}
    },
    "rights": {                         // see §4.3 for names
      "licence": "CC-BY-4.0",           // SPDX id, or "LicenseRef-Proprietary-Grant"
      "licenceUrl": "https://creativecommons.org/licenses/by/4.0/",
      "rightsHolder": "Example College",
      "attribution": "© Example College, CC BY 4.0",
      "grantReference": "GRANT-2026-014",  // recorded written grant (no personal data)
      "grantScope": "all-institutions"     // all-institutions | named-institutions | internal-only
    },
    "conversion": {
      "reportSha256": "...",            // conversion-report.json in the dataset folder
      "warnings": 12, "unsupported": 4, "lossy": 7
    },
    "files": [                          // integrity index (one row per file in the ZIP)
      {"path": "files/img/x.png", "sha256": "...", "size": 1234,
       "originalFilename": "Diagram 1.PNG", "mediaType": "image/png"}
    ]
  },
  "course": {
    "...existing fields...": "",
    "source": {"type": "moodle_mbz", "id": "course:17"},
    "rights": {"...": "only when it differs from package.rights"},
    "modules": [{
      "...existing...": "",
      "source": {"id": "section:3"},
      "unsupported": [                  // §6.6: never silently dropped
        {"id": "quiz:88", "sourceType": "quiz", "title": "Week 3 quiz",
         "reason": "ASSESSMENT_NOT_SUPPORTED", "disposition": "excluded",
         "summary": "10 questions (8 multichoice, 2 essay)"}
      ],
      "sections": [{"...": "", "lessons": [{
        "...existing...": "",
        "description": "One-line summary shown in lists",
        "source": {"id": "page:412", "reference": "Introduction to arrays"},
        "rights": null,
        "resources": [{
          "kind": "link", "url": "https://www.youtube.com/watch?v=...", "title": "...",
          "description": "Why this video is useful",
          "provider": "youtube",        // youtube | vimeo | institution | documentation | ...
          "resourceType": "video",      // video | reading | reference | diagram | code-example | dataset
          "rights": {"licence": "LicenseRef-Third-Party-Link", "attribution": "Channel name"}
        }, {
          "kind": "file", "path": "files/code/m01.txt", "title": "...",
          "originalFilename": "hello.c", "mediaType": "text/plain",
          "resourceType": "code-example"
        }]
      }]}]
    }]
  }
}
```

### 4.3 Naming rules (compatibility with the forbidden-key scan)

These names are **banned** as JSON keys anywhere in the manifest, because the importer refuses
them: `owner`, `ownerId`, `permission`, `permissions`, `authorization`, `user`, `userId`, `role`,
`roles`, `token`, `password`, `secret`, `tenant`, `tenantId`, `institutionId`, `createdBy`,
`updatedBy`, `membership`. The standard uses `rightsHolder`, `grantReference`, `grantScope` and
`reviewRef` instead. The packer (`build_dataset.py`) must run the same scan, so authors learn this
before the catalogue does. Reviewer identity never appears in the manifest. It lives only in
`review.json` in the dataset folder (§7).

### 4.4 Files around the package (dataset folder; not inside the ZIP, because of G6)

```
datasets/courses/<key>/
  catalog.json               + "source", "licence", "rightsHolder", "review" summary (additive)
  package/                   the 1.1 manifest, lessons, files
  dist/<key>-...-v<x.y>.zip  + .sha256
  provenance.json            full source and rights record (the grant document stays outside the repo)
  conversion-report.json     machine report (§6.7) + conversion-report.md (readable)
  review.json                review record bound to the ZIP and report SHA-256 (§7)
```

Source backups (`.mbz`) and question-bank extracts are **never** committed to the repo (§6.4).

### 4.5 What this gives each requirement

| Requirement | Where it is held |
|---|---|
| Source type, identifier, original reference | `package.source`; `source` on course, module, lesson and resource |
| Structure (course/module/section/lesson/activity) | existing tree + `unsupported[]` for activities with no LMS equivalent; activity types later in format 1.2 (§6.4) |
| Resource title, description, provider, type | `title` (existing) + `description`, `provider`, `resourceType` |
| Original filename and format | `originalFilename`, `mediaType`, and `package.files[]` |
| Copyright, licence, attribution, grant | `rights` (package default, overridable per course, lesson or resource) |
| Conversion history, warnings, unsupported | `package.conversion` counts + `conversion-report.json` + `unsupported[]` |
| Package version, content version, checksums | `packageVersion`, `contentVersion`, `contentSha256`, `files[].sha256`, ZIP sidecar |

---

## 5. Recommended universal ingestion architecture [PROPOSED]

### 5.1 Layers

```
 SOURCES (offline, platform staff only)
   native authoring (src/*.py generators: JAV-101, PYF-101, C-101)
   Moodle .mbz | IMS Common Cartridge (later) | Markdown folder (later)
        |
        v
 ADAPTERS  datasets/tools/adapters/<source>/   one per source, same interface:
           extract (sandboxed) -> parse -> to_cim()           -> dropped[], warnings[]
        v
 COMMON INTERMEDIATE MODEL (CIM)  JSON, source-neutral, versioned (cim 1.0)
        v
 EMITTER   datasets/tools/emit/   CIM -> package 1.1 + provenance.json + conversion-report
        v
 PACKER + VALIDATOR   build_dataset.py (policy + forbidden-key scan) ->
                      backend image, read-only: parse_manifest + check_manifest
        v
 HUMAN REVIEW   review.json bound to ZIP SHA-256 + report SHA-256
        v
 CATALOGUE (platform-wide)  -- Phase 2: rights + review gate for non-native sources
        v
 DATASET SETUP -> WORKER -> validate_package -> import_course_package     (UNCHANGED)
        v
 Phase 3 (approved separately): persist provenance (content_provenance) + learner attribution line
```

### 5.2 Rules

- **One tenant path.** No adapter writes to the database, talks to the API or produces tenant rows.
  Only the existing worker creates tenant content.
- **Adapters are untrusted-input processors.** They run in a disposable sandbox (§6.1) and emit
  only CIM JSON and bytes that have been checked.
- **The emitter is the only writer of packages.** New sources add an adapter, never a new emitter
  or importer.
- **The provider registry is for platform import capabilities** (for example a future coding
  provider). It does not represent content origins.

### 5.3 Engineering requirements

- **Deterministic:** sorted entries, fixed ZIP timestamps (already done by `build_dataset.py`), and
  stable key derivation (`m03`, `m03-s02`, `m03-l05` from source order, with the source id in
  `source.id`). Same input + same converter version → identical ZIP SHA-256. Review binds to that
  hash.
- **Validation in the backend image** (read-only mount, placeholder environment, as done for C-101).
  The converter never imports backend modules into its own environment.
- **Stdlib-first** for the converter. Any dependency is pinned, hash-checked and listed in
  `datasets/tools/requirements-tools.txt`, separate from the backend's `pyproject.toml`
  **[OWNER]**.

---

## 6. Moodle conversion architecture [PROPOSED]

### 6.1 Extraction and security boundary

```
 host: authorized .mbz in a restricted folder outside the repo (read-only)
   └─ docker run --rm --network none --read-only --user 65534 --cap-drop ALL
        --security-opt no-new-privileges --pids-limit 128 --memory 2g --cpus 2
        -v <backup>:/in/backup.mbz:ro  -v <tmpfs>:/work  -v <out>:/out
        converter-image  convert /in/backup.mbz --out /out
```

| Control | Rule |
|---|---|
| Format | magic bytes: gzip+tar (current) or zip (legacy); anything else is refused |
| Members | regular files and directories only; refuse symlinks, hard links, devices, FIFOs, absolute paths, `..`, NUL, names > 255 bytes, Unicode-normalization and case collisions (Windows-safe) |
| Bombs | caps on entry count, total expanded size and ratio (start with the import ZIP policy ×5, since backups carry unused data), streamed with running totals |
| XML | no DTD, no entities, no external fetch; size cap per XML file; depth cap (see decision D1) |
| Files | SHA-1 of the bytes must equal `files.xml` `contenthash`; then the package allow-list + magic bytes; the importer checks again |
| Execution | nothing from the backup is executed, rendered or opened by an office suite during conversion |
| Network | none: no link checking from inside the sandbox; link reachability is a separate, opt-in step on the emitted URL list |
| Clean-up | the work dir is tmpfs; output contains only CIM, package and report |

### 6.2 Structure mapping

| Moodle | CIM / package 1.1 | Notes |
|---|---|---|
| `course.xml` fullname, shortname, summary | course `title`, `code` (normalized `[A-Z0-9-]`, overridable), `description`; `source.id = course:<id>` | |
| section 0 | module "Course introduction" (only with convertible content) | news forum is unsupported (§6.6) |
| section N (topic or week) | module; title = name, or "Topic N"/"Week N" | ordered by `number`; `source.id = section:<id>` |
| section summary | first text lesson "Overview" | only when not empty |
| `sequence` | lesson order inside one LMS section per module | `indent` ignored (reported once) |
| hidden (`visible=0`) | excluded by default and listed in `unsupported[]` with reason `HIDDEN_IN_SOURCE` | opt-in `--include-hidden` |
| availability, completion, groups, dates | not represented → report (`RULE_NOT_SUPPORTED`) | |

### 6.3 Content mapping

| Moodle | Package result | Loss and notes |
|---|---|---|
| page | `text` lesson | HTML → Markdown (§6.5); images → bundled file resources + relative Markdown images |
| label | merged into the next text lesson; otherwise a short text lesson | |
| book | one LMS section per book; chapter → `text` lesson; subchapters flattened | hidden chapters → `unsupported[]` |
| resource (file) | pdf/office/txt/csv → `document` lesson (primary file); mp4/webm ≤ 50 MB → `video` lesson; image → text lesson showing it | other types → `unsupported[]` (`FILE_TYPE_NOT_ALLOWED`); `originalFilename` kept |
| folder | text lesson + files as resources; split at 20 per lesson ("Part 1/2") | disallowed files listed |
| url | `link` lesson (primary link); `provider` derived from the host | `http://` → `unsupported[]` (`INSECURE_LINK`) unless the reviewer supplies an https equivalent |
| embedded video (iframe YouTube/Vimeo/https) | link resource, `resourceType: video`, `provider` set | playback depends on decision D4 |
| large media (> 50 MB video, > 100 MB file, or a package over 200 MB) | not bundled; reported as `MEDIA_TOO_LARGE` with the instruction "host and link via https" | package split by modules when needed |
| Moodle lesson (linear pages) | text lessons in order | branching and question pages → `unsupported[]` |
| glossary (teacher entries) | one text lesson with a definition table | student entries are excluded (user data) |

### 6.4 Assessments, assignments and the question bank

| Moodle | Now (format 1.1) | Later (needs an approved format 1.2 + target feature) |
|---|---|---|
| assign | text lesson "Assignment: <name>" with instructions and intro files; settings (max grade, submission types) in `unsupported[]` | `activities[]` of type `assignment` → a **draft** coursework assignment (existing tables 0015/0016); dates never imported; staff schedule them |
| quiz | `unsupported[]` with a structural summary (question count by type, no question text) | type `quiz` → a future assessment module (none exists today) |
| question bank (`questions.xml`) | **not shipped.** If the owner allows (D5), the converter writes a normalized extract to a restricted source-artifact store outside the repo and outside the package | import supported types (multichoice, truefalse, shortanswer, numerical, matching) into the assessment module |

Answer keys must never enter a learner-visible package. A future 1.2 assessment payload needs its
own staff-only storage rule.

### 6.5 Transforms

- **HTML → Markdown:** CommonMark + GFM tables only; raw HTML is never emitted (the renderer
  refuses it anyway); `<script>`, `<style>`, forms and event attributes are dropped; `<iframe>`,
  `<video>` and `<audio>` become link resources; external `<img>` becomes a link + warning; SVG is
  unsupported; TeX is kept as code; multilang filtered by `--lang`; bodies are split at `h2` when
  over 400 KB.
- **Credential scrubbing:** URLs containing `token=`, `wstoken=`, `sesskey=`, `key=`, `signature=`
  or `X-Amz-` are removed and reported (`URL_CREDENTIAL_REMOVED`). `lti.xml`, `users.xml`, logs,
  grades and completion are never parsed.
- **Link normalization:** `clean_http_url` rules (absolute http(s) only); `javascript:` and `data:`
  are dropped; tracking parameters (`utm_*`) are removed.

### 6.6 Unsupported content policy: never silent

Each item that cannot be represented produces a **structured `unsupported[]` entry** on its module:
`id`, `sourceType`, `title`, `reason` code, `disposition` and a short structural summary without
personal data. It also produces a **report row** with the original path and the reason.

**Reviewer disposition per item.** Every item needs one before approval:

- `excluded` (accepted loss)
- `summarised` (replaced with a text lesson written by the reviewer)
- `blocking` (the dataset is not approved until resolved)

Reason codes: `ASSESSMENT_NOT_SUPPORTED`, `COLLABORATIVE_ACTIVITY`, `PACKAGED_RUNTIME` (SCORM,
H5P, IMS CP), `REMOTE_TOOL` (LTI), `FILE_TYPE_NOT_ALLOWED`, `MEDIA_TOO_LARGE`, `INSECURE_LINK`,
`HIDDEN_IN_SOURCE`, `RULE_NOT_SUPPORTED`, `UNKNOWN_ACTIVITY`, `USER_DATA_EXCLUDED`.

Learner-visible placeholder lessons are **off by default**: the manifest has no "optional" flag, so
placeholders would lower progress percentages (G8). See decision D5.

### 6.7 Conversion report (`conversion-report.json`)

The report contains:

- source facts: release, backup settings, original SHA-256
- counts per activity type: converted, partial, unsupported
- every lossy transform with its `source.id`
- dropped files with the reason
- licence findings from `files.xml` (`license` and `author` per file)
- scrubbed URLs (host only)
- the final LMS counts
- the converter version and the input/output SHA-256

### 6.8 Privacy and user-data exclusion

- Refuse backups with `users=1` (moodle_backup.xml settings) or a non-empty `users.xml`. Re-export
  without users. Anonymised backups are still refused in phase 1, because anonymisation does not
  remove user-authored content.
- Never read logs, grades, completion, forum posts, submissions, or student glossary, wiki or
  database entries.
- Author names from `files.xml` are carried only into `rights.attribution`, and only if the reviewer
  keeps them.
- Phase 1–2 use **synthetic backups only**, generated by a fixture builder script from invented
  content. Real backups need the owner's written approval and the D2 provenance record.

### 6.9 Licence and authorization requirements

- **Input:** only a backup handed over by its rights holder, with a written grant recorded as
  `grantReference`. No scraping, no logging in to Moodle sites, no web-service or MoodleNet
  automation.
- **Licence policy:** reuse the allow-list recommended in
  `SHARED_CONTENT_LIBRARY_IMPLEMENTATION_BLUEPRINT.md` §5 #2: CC0, CC-BY-4.0, and owned or
  commissioned content with a written grant. Exclude NC and ND. SA and "all rights reserved without
  grant" are blocked until legal review **[OWNER + legal]**.
- **Per-file licences:** files whose licence differs from the package licence or is missing are
  flagged. The reviewer removes each one or records its grant.
- **Third-party links** (videos, documentation) are links only, never downloaded. Their `rights`
  is `LicenseRef-Third-Party-Link` with the channel or site in `attribution`.

---

## 7. Human review and approval before catalogue publication [PROPOSED]

```
 converted --(validator passes)--> in_review --(reviewer approves)--> approved --(committed to datasets/)--> listed
                                       |                                   |
                                       +--(changes requested)--> converted +--(new ZIP)--> review invalid
```

`review.json` (dataset folder) holds:

- `zipSha256`, `reportSha256`, `contentSha256`
- reviewer name and role, a separate approver (four-eyes), dates
- the disposition of every `unsupported[]` item
- the licence check result
- the reference to the written grant

Any change to the ZIP invalidates the review because the hash differs. Until the platform library
tables exist, this file is the approval record, and committing it is the publication step.
**Phase 2 adds the catalogue gate:** an entry whose `package.source.type` is not `native` is
import-ready only when `review.json` matches the current ZIP and `rights` is present. Native
entries keep today's rule, so JAV-101, PYF-101 and C-101 are unaffected.

---

## 8. Decisions for the project owner [OWNER]

None of these is decided by this document. Each recommendation can be reversed until the phase
that needs it starts.

### D1. Approve `defusedxml`?

| | |
|---|---|
| Recommendation | **Approve for the offline converter only** (pinned, hash-checked, in `datasets/tools/requirements-tools.txt`, run in the sandbox image). Do **not** add it to the backend runtime until an in-app upload feature exists (none is proposed). |
| Benefits | Small, widely used, pure-Python wrapper that refuses DTDs, entity expansion and external references by default, with explicit errors, so security does not rely on reviewers remembering parser flags. |
| Risks | One more dependency to track; slow release cadence; it wraps the stdlib parsers, so stdlib/expat behaviour still matters. |
| Alternative | Stdlib only: refuse any `<!DOCTYPE` before parsing, use `xml.etree` with size and depth caps. Viable, but hand-made guards are easier to get wrong. |
| Compatibility | None for the backend or existing datasets (tool-only). Blocks Phase 1 only in the sense of choosing one of the two options. |

### D2. Provenance and licence metadata requirements

| | |
|---|---|
| Recommendation | **Mandatory for every non-native source and for any third-party material**: `package.source` (type, id, reference, converter), `package.rights` (licence, rightsHolder, attribution, grantReference, grantScope), `review.json`. Optional but encouraged for native datasets: add `rights` to the *next* version of JAV-101, PYF-101 and C-101, never to the released v1.0 ZIPs. |
| Benefits | Licence compliance can be checked; an audit trail from tenant course back to the source backup; enables learner attribution later. |
| Risks | More authoring work; a wrong licence entry creates liability, which is why legal review of the allow-list is needed. |
| Compatibility | Additive (format 1.1; the importer ignores the fields). Enforcement is a catalogue change in Phase 2, for non-native sources only. Storing provenance in tenant rows is an importer change in Phase 3 (separate approval). Field names must follow §4.3. |

### D3. Programming file extensions (`.c`, `.h`, `.py`, `.java`)

| | |
|---|---|
| Recommendation | **Approve as download-only text types**: category `other`, `text/plain; charset=utf-8`, `inline=False`, the existing UTF-8 text sniff, preview by converting as plain text, Download only when marked downloadable. Start with these four; `.cpp`, `.js`, `.ts`, `.sql` and others need a separate request. |
| Benefits | Authentic course material (real `hello.c`), correct filenames when downloaded, no `.txt` workaround. |
| Risks | Low: text served `nosniff` + attachment cannot execute in the browser. Note that the same shared allow-list may also govern coursework submission uploads, so allowing source files there is an extra (likely welcome) effect to confirm. Previews need a mapping (LibreOffice selects filters by extension). |
| Affected | `lms/filetypes.py` (`_TYPES`), `lms/previews.py` (`PREVIEW_EXTENSIONS` + convert-as-txt), `datasets/tools/build_dataset.py` (`ALLOWED_EXT`), frontend upload `accept` lists, `PACKAGE_STANDARD.md`, tests. Existing packages unaffected; C-101 could ship `.c` only as a **new version** (v1.1). |

### D4. Embedded external video playback

| | |
|---|---|
| Recommendation | **Opt-in per institution, off by default.** Render a player only from structured resource data (`provider` + video id parsed from an approved URL pattern), never from HTML or Markdown iframes. Trusted hosts: `www.youtube-nocookie.com` and `player.vimeo.com` only. Use a click-to-load facade, so nothing contacts the third party before the learner chooses to play. Keep "Open link" as the fallback. |
| Benefits | Learners stay in the portal; progress context is kept; works for every existing link resource with no package change. |
| Risks | Third-party tracking and cookies (privacy and consent obligations); CSP widening (`frame-src` for two hosts; `img-src` for thumbnails, or use a local placeholder); availability and upstream changes (removed or ad-supported videos); networks that block YouTube. |
| Affected | `infra/caddy/Caddyfile.prod` CSP (`frame-src https://www.youtube-nocookie.com https://player.vimeo.com`), the matching dev Caddy configuration, `LessonPage.tsx` / a new `VideoEmbed` component, an institution setting (registry entry in `institution/settings.py`, no migration), privacy notice text. |
| Compatibility | No package or importer change. Fully reversible by turning the setting off. |

### D5. Representing and reviewing unsupported Moodle activities

| | |
|---|---|
| Recommendation | **Structured `unsupported[]` in the manifest + report + a reviewer disposition for every item (§6.6). No learner-visible placeholders by default.** Optionally allow reviewer-written "summarised" text lessons. Question-bank extraction to restricted storage only with explicit approval. |
| Benefits | Nothing is lost silently; reviewers decide with full information; learner progress is not distorted (G8). |
| Risks | Staff in an institution do not see `unsupported[]` until the catalogue details show it (Phase 2 UI). Until then they see only the curated course. |
| Alternative | Placeholder lessons ("This quiz was not imported"). Visible, but they count towards progress until the manifest gains an `isRequired` field (a format 1.1 + importer change). |
| Compatibility | `unsupported[]` is ignored by today's importer; showing it is a catalogue/UI change only. |

### Further decisions

- D6: whether to keep original `.mbz` files after conversion (recommended: an encrypted store
  outside the repo, a retention period, and deletion on grant expiry).
- D7: malware scanning of extracted files before packaging (recommended for Phase 5, for example a
  ClamAV container in the sandbox pipeline).
- D8: whether provenance is persisted in tenant rows (`content_provenance`, as in the
  shared-library design) and shown to learners as an attribution line. This is an importer change
  (Phase 3).

---

## 9. Phased implementation plan [PROPOSED]

### Phase 0: architecture and security approval

| | |
|---|---|
| Scope | Review this document; decide D1–D8; confirm the licence allow-list with legal; agree on the provenance and grant template; name the reviewers (four-eyes). |
| Dependencies | none |
| Affected files | documents only (`docs/UNIVERSAL_CONTENT_INGESTION_ARCHITECTURE.md`, `datasets/MOODLE_INGESTION_PROPOSAL.md`, later `PACKAGE_STANDARD.md`) |
| Risks | Decisions left open block later phases; licence policy needs legal input. |
| Acceptance | Written approval of §4 (format 1.1 fields and naming rules), §6.1 (sandbox), §6.6 (unsupported policy), §7 (review), and a recorded answer for D1–D5. |

### Phase 1: offline Moodle converter on synthetic backups

| | |
|---|---|
| Scope | Fixture builder (generates synthetic `.mbz` files from invented content for Moodle 3.9, 3.11, 4.0, 4.1 LTS, 4.3 and 4.4/4.5 layouts); sandboxed extractor; hardened XML reader; files index; mappers for page, label, book, resource, folder, url, and assign-as-text; `unsupported[]` generation for everything else; HTML → Markdown; credential scrubbing; CIM; emitter (format 1.1); report; deterministic output. |
| Dependencies | Phase 0 (D1, D5); a converter image (based on the existing Python image, no network). |
| Affected files | new `datasets/tools/adapters/moodle/*`, `datasets/tools/cim/*`, `datasets/tools/emit/*`, `datasets/tools/fixtures/moodle/*` (builder script, not real backups), `datasets/tools/tests/*`, `datasets/tools/requirements-tools.txt`. **No backend file.** |
| Risks | Moodle XML variations between versions; HTML edge cases; underestimating size limits. |
| Acceptance | (1) Every fixture converts; the emitted package passes `build_dataset.py` and the backend-image `parse_manifest` + `check_manifest`. (2) Hostile fixtures are refused with a specific code: traversal, symlink, hard link, device, case collision, zip/gzip bomb, XXE, billion laughs, oversize XML. (3) A backup with users is refused. (4) Two runs produce the same ZIP SHA-256. (5) Every non-converted activity in the fixtures appears in `unsupported[]` and in the report (100% accounted for). (6) No network access during conversion (verified with `--network none`). |

### Phase 2: standard package 1.1 and catalogue integration

| | |
|---|---|
| Scope | Publish the format 1.1 specification; packer checks (forbidden-key scan, `files[]` hashes, `contentSha256`, rights and source presence for non-native sources); `review.json` tooling; catalogue: read `source`, `licence` and review summary from `catalog.json`/manifest, new problem codes `RIGHTS_MISSING`, `REVIEW_MISSING`, `REVIEW_STALE` **for non-native sources only**; catalogue details show source, licence, attribution and the `unsupported[]` summary. |
| Dependencies | Phase 1; D2. |
| Affected files | `docs/CONTENT_IMPORT_EXECUTION_READINESS.md` and `datasets/PACKAGE_STANDARD.md` (spec), `datasets/tools/build_dataset.py`, `backend/app/modules/lms/services/dataset_catalog.py` (`_read_meta`, `CatalogEntry`, problems), `backend/app/modules/lms/catalog_api.py` (response fields), `frontend/src/features/lms/DatasetCatalogPanel.tsx`, tests `test_dataset_catalog_units.py` / `test_dataset_catalog_api.py`. **Importer unchanged.** |
| Risks | Accidentally changing the import-ready status of existing entries (mitigation: a regression test that JAV-101, PYF-101 and C-101 stay import-ready with identical problem lists). |
| Acceptance | Existing three datasets: identical catalogue status and checksums. A synthetic Moodle dataset is listed and **not** import-ready without `review.json`; becomes import-ready with a matching one; becomes `REVIEW_STALE` after any ZIP change. The full catalogue and Dataset Setup test suites pass. |

### Phase 3: isolated tenant import and student experience

| | |
|---|---|
| Scope | Import the synthetic Moodle dataset into a **new isolated institution**, using the same procedure and evidence as the C-101 run (backup, isolated stack, staff and student browser checks on desktop and mobile, isolation, duplicate protection, live-unchanged comparison). Optional, separately approved (D3/D4/D8): source-code file types; embedded video behind the institution setting; provenance persistence (additive migration `content_provenance`, importer writes it, learner attribution line). |
| Dependencies | Phase 2; D3, D4 and D8 for the optional parts. |
| Affected files | evidence only for the core; for the options: `lms/filetypes.py`, `lms/previews.py`, `Caddyfile.prod` + dev Caddy, `LessonPage.tsx`, `institution/settings.py`, a new migration (next after `0021`), `services/import_course.py`, tests. |
| Risks | Importer change (D8) touches every future import, so it needs a regression run against JAV-101, PYF-101 and C-101 in isolated tenants; CSP change (D4) affects the whole portal. |
| Acceptance | Synthetic course: counts match the report; every lesson renders; links open; nothing from `unsupported[]` leaks into learner pages; no cross-tenant access; re-import is refused; live data unchanged. Options: each has its own regression proof (the three existing datasets re-imported in isolated tenants with identical counts). |

### Phase 4: additional source adapters

| | |
|---|---|
| Scope | IMS Common Cartridge 1.3 (web content, weblinks, files; QTI recorded as unsupported until assessments exist); Markdown/folder adapter for internal authors (it could replace the per-course `src/*.py` generators); optional SCORM *metadata* only (`PACKAGED_RUNTIME` entries). Each adapter emits CIM, so emitter, review, catalogue and import are reused unchanged. In a separate track, coding datasets via `dataset_providers` (see `DATASET_CODING_AND_EXERCISM_READINESS.md`) and assessments (format 1.2 `activities[]`) once an assessment module is approved. |
| Dependencies | Phases 1–3; for assessments, an approved assessment feature. |
| Affected files | new `datasets/tools/adapters/<source>/*` + fixtures; no backend change for content adapters. |
| Risks | Spreading effort across formats; QTI/assessment expectations. |
| Acceptance | Each adapter passes the Phase 1 acceptance set (security fixtures, determinism, 100% accounted-for content) with its own synthetic fixtures; no change to emitter, catalogue or importer is needed. |

### Phase 5: production readiness and operational hardening

| | |
|---|---|
| Scope | Pinned converter image with an SBOM; fuzzing of the extractor and XML reader; malware scanning (D7); encrypted, retention-limited store for original backups (D6); persistent production storage mounted into **backend and worker** (the shared-library blueprint's decision #6); operating runbook (convert → review → publish → withdraw); monitoring of import failures; audit of review and publication; disaster-recovery test of the dataset folder + storage + database together; capacity limits for large courses. |
| Dependencies | Phases 1–3 in use; infrastructure approval. |
| Affected files | converter `Dockerfile` under `datasets/tools/`, `docker-compose.prod.yml` (volume, with approval), `GO_LIVE.md`/runbooks, CI configuration. |
| Risks | Operational cost; storage growth; legal changes to licence policy. |
| Acceptance | Fuzzing runs without crash or escape for an agreed time budget; restore drill passes; runbook dry run by someone other than its author; withdrawal of a dataset tested (no new installs; existing tenant copies untouched). |

---

## 10. Safety statement for this change

This document is new. The only other edit is a one-line status pointer at the top of
`datasets/MOODLE_INGESTION_PROPOSAL.md`; its content is otherwise unchanged. Nothing else was
modified:

- no application code, schema or migration
- no database (live `lms` or `lms_test`) and no Redis
- no container, volume or storage
- no `.env` or Compose file
- no dataset package: JAV-101, PYF-101 and C-101 ZIPs and sidecars are untouched
- no dependency installed
- no commit
