# Proposal: Moodle backup (`.mbz`) ingestion

> Reviewed 4 Dec 2026: gaps and corrections (source vs provider, the forbidden-key naming trap, a structured `unsupported[]`, sandboxing, review gate) are in `docs/UNIVERSAL_CONTENT_INGESTION_ARCHITECTURE.md`, which takes precedence where the two differ.

Status: **PROPOSAL ONLY.** Nothing here is built. No Moodle backup has been imported. The shared
importer, worker, catalogue and database are unchanged. Written 4 Dec 2026.

## 1. Summary

**Recommendation: convert, then import with what already exists.** An offline converter turns an
authorized Moodle course backup into a standard `agnohire-course-package` dataset folder
(`datasets/courses/<key>/`, see `PACKAGE_STANDARD.md`). From then on nothing is new: the packer
builds the ZIP and its `.sha256`, the catalogue validates it, and each institution imports it
through Dataset Setup and the native validate → import worker pipeline, exactly like PYF-101,
JAV-101 and C-101.

Why this design:

- **No change to the shared importer or worker.** Every safety rule already enforced at import
  stays the only gate: ZIP limits, magic bytes, the file allow-list, https links, Markdown image
  rules, the 20-resource cap, and RLS-owned rows.
- **No separate importer.** Moodle knowledge lives only in the converter. The platform only ever
  sees its own package format.
- **A person reviews before any institution sees it.** Conversion is lossy. The converter writes a
  report, a reviewer checks it and the generated package, and only then is the package registered
  in the catalogue. This is the same release process as the existing datasets.
- **Reversible and auditable.** The result is a normal versioned dataset (new ZIP = new version,
  never overwritten), with its provenance and licence recorded beside it.

```
 authorized .mbz  (kept outside the repo, read-only)
        |
        v
+---------------------- datasets/tools/moodle/  (offline CLI, no DB, no network) ---------------+
| 1 Adapter     safe extract: tar.gz or legacy zip -> temp dir (path, size, ratio, type limits)  |
| 2 Parse       moodle_backup.xml, course/, sections/, activities/, files.xml  (hardened XML)    |
| 3 Normalize   -> intermediate course model (JSON), Moodle-free                                 |
| 4 Transform   HTML -> Markdown, @@PLUGINFILE@@ -> bundled files, embeds -> https links         |
| 5 Validate    same policy as build_dataset.py + import_format.check_manifest                  |
| 6 Emit        datasets/courses/<key>/{package/, catalog.json, provenance.json,                |
|               conversion-report.json/.md}                                                     |
+----------------------------------------------------------------------------------------------+
        |   human review of the report and the package (licence, losses, content)
        v
 datasets/tools/build_dataset.py  ->  dist/<key>-agnohire-course-package-v1.0.zip (+ .sha256)
        |
        v
 dataset_catalog (import-ready check)  ->  Dataset Setup (per institution)  ->  ARQ worker
 validate_package -> import_course_package -> tenant-owned draft course (unchanged pipeline)
```

## 2. What is inside a `.mbz`

A `.mbz` is a gzip-compressed tar file. Very old Moodle versions wrote a zip instead. The adapter
detects the format from magic bytes, not from the file extension.

| Path | Contents | Used for |
|---|---|---|
| `moodle_backup.xml` | backup info: Moodle version/release, backup type (must be `course`), `original_course_fullname/shortname`, the **contents** list (activities with `moduleid`, `sectionid`, `modulename`, `title`, `directory`; sections), the **settings** (`users`, `anonymize`, `files`, …) | gatekeeping, ordering, inventory |
| `course/course.xml` | `fullname`, `shortname`, `summary` (HTML), `format`, `lang` | course title, code, description |
| `sections/section_<id>/section.xml` | `number`, `name`, `summary` (HTML), `sequence` (ordered course-module ids), `visible` | modules and lesson order |
| `activities/<modname>_<cmid>/module.xml` | `modulename`, `sectionid`, `visible`, `indent`, completion and availability JSON | type, visibility, order |
| `activities/<modname>_<cmid>/<modname>.xml` | the activity itself (`page.xml`, `book.xml`, `resource.xml`, `url.xml`, …) | content |
| `activities/.../inforef.xml` | file ids (and users or grades) the activity references | file resolution |
| `files.xml` | one `<file>` per stored file: `contenthash`, `contextid`, `component`, `filearea`, `itemid`, `filepath`, `filename`, `mimetype`, `filesize`, `author`, `license`, `source` | file lookup, licence |
| `files/<first 2 hex of contenthash>/<contenthash>` | file bytes, content-addressed (SHA-1) | file bytes |
| `questions.xml` | question bank | not converted in phase 1 |
| `users.xml`, `roles.xml`, `grade_history.xml`, `logs`, `completion.xml` | personal or tracking data | **never read into output** (see §6) |

**Resolving files.** Activity HTML contains `@@PLUGINFILE@@/<filepath><filename>`. The file is
the `files.xml` row with the activity's context and the right `(component, filearea, itemid)`, for
example `mod_page / content / 0` or `mod_book / chapter / <chapterid>`. Its bytes are at
`files/<hash[0:2]>/<hash>`. Directory rows (`filename = "."`) and zero-length rows are skipped. The
converter checks the SHA-1 of each file's bytes against its `contenthash`.

## 3. Mapping: Moodle → LMS-AH package

LMS-AH structure: Course → Module → Section → Lesson. Lesson types are `text`, `document`,
`video` and `link`. Resources are `file` or `link`, with a maximum of 20 per lesson.

### Course and structure

| Moodle | LMS-AH | Notes |
|---|---|---|
| course `fullname` | `course.title` | |
| course `shortname` | `course.code` (normalised to upper case, `[A-Z0-9-]`) | the reviewer may override it; the catalogue `courseCode` wins |
| course `summary` | `course.description` (plain text) and the "About this course" text lesson | HTML → Markdown |
| section 0 ("General") | module "Course introduction" (only if it has convertible content) | announcement forums in it are dropped |
| section N | module N (the title is the section name, or "Topic N"/"Week N" when it is empty) | order follows the section `number` |
| section `summary` | first text lesson "Overview" in that module | only when it is not empty |
| activities in `sequence` | lessons in that order, inside one section per module named after the module | `indent` is ignored |
| hidden section or activity (`visible=0`) | **skipped** and listed in the report | optional `--include-hidden` |
| availability, completion and grade settings | dropped | listed in the report |

### Activities

| Moodle module | Phase | LMS-AH result | Loss and remarks |
|---|---|---|---|
| `page` | 1 | `text` lesson (HTML → Markdown) | images become bundled file resources with relative Markdown links |
| `label` | 1 | merged into the next text lesson as a lead paragraph; a standalone short text lesson when none follows | |
| `book` | 1 | one LMS section per book; each chapter is a `text` lesson; subchapters are flattened, in order | "hidden" chapters are skipped |
| `resource` (file) | 1 | pdf/office/txt/csv → `document` lesson with a primary `file`; mp4/webm ≤ 50 MB → `video` lesson; png/jpg/gif/webp → a text lesson that shows the image | other types (zip, html, svg, exe, larger videos) → skipped and reported |
| `folder` | 1 | `text` lesson listing the files, with each allowed file as a resource; split into parts when there are more than 20 | disallowed types are reported |
| `url` | 1 | `link` lesson with a primary link | `https` only; `http` is reported and skipped unless the reviewer approves an https equivalent |
| embedded video (`<iframe>` YouTube, Vimeo or another https host) | 1 | an https `link` resource on the lesson ("Watch: …") | no embedded player exists (production CSP, `LessonPage` link button), see §8 |
| `assign` | 2 | `text` lesson "Assignment: <name>" with the instructions and intro files | no submission, due date or grading; later, map to coursework when a package format for it exists |
| `lesson` (Moodle lesson) | 2 | linear content pages → `text` lessons, in order | branching, jumps and question pages are dropped (reported) |
| `glossary` | 2 | one `text` lesson with a definition table | entries by students are excluded (user data) |
| `quiz` and question bank | 3 | none until LMS-AH has an assessment package format | a later phase maps supported question types (multichoice, truefalse, shortanswer, numerical) |
| `forum`, `chat`, `choice`, `feedback`, `survey`, `wiki`, `data`, `workshop` | — | not converted | collaborative or user data; reported with the activity name |
| `scorm`, `h5pactivity`, `imscp`, `lti` | — | not converted | packaged or remote runtimes that LMS-AH cannot run safely; reported |
| any unknown `modulename` | — | not converted | reported as `UNSUPPORTED_ACTIVITY` |

### HTML → Markdown rules

- Allowed output is CommonMark + GFM tables only. Raw HTML is never passed through, because the LMS
  renderer refuses it anyway (`rehype-sanitize`).
- Headings, paragraphs, lists, emphasis, `code`/`pre` (with the language when the class shows
  it), blockquotes, tables (spans flattened), and https links are kept.
- `<img src="@@PLUGINFILE@@/…">` → a bundled image and `![alt](../../files/img/<name>)`. An external
  `<img>` → a link plus a report entry (`IMAGE_EXTERNAL_NOT_ALLOWED` would reject it otherwise).
  SVG → reported.
- `<iframe>`, `<video>` and `<audio>` → an https link resource. Scripts, styles, forms and event
  attributes are dropped.
- Moodle filters (`$$…$$` TeX, `{mlang}`, multilang spans) → TeX kept as inline code, and the
  language chosen with `--lang`. Each case is reported.
- Bodies stay within 400 KB per lesson file. Long pages are split at `h2` into numbered parts.

## 4. The intermediate model (step 3)

The normalized model is a JSON file. It decouples parsing from emitting, makes tests simple, and
lets the same emitter serve other sources later (an IMS Common Cartridge or a plain folder of
Markdown).

```json
{
  "source": {"kind": "moodle_mbz", "moodleRelease": "4.1.x", "backupId": "...", "sha256": "..."},
  "course": {"title": "...", "code": "...", "summaryHtml": "...", "lang": "en"},
  "modules": [{
    "title": "...", "origin": "section:3", "hidden": false,
    "items": [{"type": "page|book_chapter|file|folder|url|label|assign|...",
               "title": "...", "origin": "page:412", "html": "...",
               "files": [{"hash": "...", "name": "...", "mime": "...", "size": 0,
                          "license": "cc-4.0", "author": "..."}],
               "url": null, "hidden": false}]
  }],
  "dropped": [{"origin": "forum:77", "reason": "UNSUPPORTED_ACTIVITY", "title": "..."}]
}
```

## 5. Validation and the conversion report

The converter refuses to emit a package unless all of the following pass:

1. **Gate checks:** backup type is `course`; the Moodle release is in the tested range (3.9–4.x to
   start); the backup does not include user data (`users=0`, otherwise refuse, see §6); the
   provenance record exists.
2. **Package policy:** the checks `build_dataset.py` already runs (file types, bundled video at most
   50 MB, https links, every file referenced, entry and size limits).
3. **Manifest:** `import_format.check_manifest` / `parse_manifest`, imported read-only from the
   backend code and not modified. The same rules as the catalogue validator: lesson and resource
   caps, Markdown image rules, and publish completeness per lesson type.
4. **Final check:** after packing, the catalogue validator marks the entry import-ready. This is the
   same command used for C-101.

The report (`conversion-report.json` and a readable `.md`) lists counts per activity type
(converted, partly converted, skipped), every lossy transform with its origin id, every dropped
file and why, licence findings, and the final LMS counts (modules, sections, lessons, files,
links). A reviewer signs off on it before the package is registered.

## 6. Security, privacy, licensing and authorization

**Untrusted input.** Treat every `.mbz` as hostile:

- **Extraction:** reject absolute paths, `..`, symlinks, hard links and device files. Cap entries,
  total expanded size and compression ratio (the same limits as the import ZIP policy). Extract
  into a fresh temporary folder and never run anything from it.
- **XML:** no external entities, no DTD, entity-expansion limits. `defusedxml` is the standard
  choice but needs dependency approval. The fallback is the stdlib `xml.etree` with DTDs and
  entities refused before parsing.
- **Files:** the SHA-1 must equal `contenthash`. The package type is checked with magic bytes and
  checked again by the importer.

**Privacy.** Phase 1 converts only *course content*:

- Backups with `users=1` are refused. The administrator re-exports without users.
- `users.xml`, logs, grades, completion, forum posts, glossary or wiki entries by users, and
  submissions are never read into the output.
- Author names in `files.xml` are kept only as licence attribution, and only when the reviewer
  keeps them.

**Authorization and licensing.** These are rules, not just advice:

- Use only backups the institution owns, or holds written permission to convert. Record this in
  `provenance.json`: source institution, backup file name and SHA-256, who authorised it, date,
  licence, and the attribution text. A dataset without it is not registered.
- Each Moodle file carries `license` and `author`. Files marked `allrightsreserved`, or with an
  unknown licence, by someone other than the authorising owner are flagged. The reviewer removes
  them or records the permission.
- No scraping: no logging in to Moodle sites, no web-service calls, no downloads from MoodleNet or
  course pages. The only input is a backup file handed over by its owner.
- Course text, images and videos keep the owner's licence. The catalogue description states the
  source and licence. Third-party videos stay as links and are never downloaded.

## 7. Modules to build

All of these are under `datasets/tools/moodle/`: offline, stdlib-first, no database access, no
network, and no imports from backend code except the read-only manifest validator.

| Module | Role |
|---|---|
| `cli.py` | `python -m datasets.tools.moodle convert <backup.mbz> --key <key> --code <CODE> [--lang en] [--include-hidden] [--dry-run]` |
| `safe_extract.py` | format detection and hardened tar/zip extraction (§6) |
| `mbz_reader.py` | hardened XML parsing of `moodle_backup.xml`, course, sections, activities, `files.xml`; release detection |
| `files_index.py` | `@@PLUGINFILE@@` resolution, content-hash store, SHA-1 verification |
| `activities/` | one small mapper per supported module (`page.py`, `book.py`, `resource.py`, `folder.py`, `url.py`, `label.py`, and later `assign.py`, `lesson.py`, `glossary.py`) behind one `ActivityMapper` protocol; unknown types report themselves |
| `normalize.py` | builds the intermediate model (§4) |
| `html_to_md.py` | allow-list HTML → Markdown converter (stdlib `html.parser`; a library needs approval) |
| `emit.py` | writes `package/manifest.json`, `lessons/…md`, `files/…`, `catalog.json`, `provenance.json` |
| `report.py` | conversion report (JSON + Markdown) |
| `tests/` | unit tests on small hand-made fixture backups (no third-party course content in the repo) |

Nothing changes in `backend/`. A later, optional item is a `moodle_backup` provider
(`dataset_providers.register`), only if the product wants admins to upload `.mbz` files in the app.
That would still run this converter and then hand the result to the native pipeline. It is
**not** part of this proposal, because it would need approval for new API, storage and worker
changes.

## 8. Limitations to state up front

- **Quizzes, assignments-as-graded-work, forums, SCORM, H5P and LTI are not converted.** LMS-AH has
  no package format for them yet. They are listed in the report, never silently lost.
- **Video:** embedded players are not supported in LMS-AH today. Learners see an "Open link" button
  (new tab). Bundled mp4/webm files over 50 MB cannot be packaged. Raising `IMPORT_MAX_VIDEO_MB` is
  a separate, approved configuration decision.
- **Files:** only the importer's allow-list types survive. `.c`, `.h`, `.py`, `.java`, zip and html
  attachments are not allowed (`filetypes.py`, `build_dataset.py`). C-101 works around this by
  shipping code as `.txt`. Allowing source-code types is a separate shared-code change.
- **Restrictions, completion rules, groups, dates and grade books** are not represented.
- **Formatting:** complex HTML (nested tables, custom CSS, inline maths rendering) converts
  approximately. The reviewer checks the report and the Markdown.
- **Language:** one language per conversion (`--lang`).

## 9. Phased implementation

| Phase | Scope | Acceptance |
|---|---|---|
| 0 | approval of this proposal; decide on `defusedxml` and an HTML library (or stdlib only); agree on the provenance template | written approval |
| 1 | safe extraction, reader, files index, and mappers for page, label, book, resource, folder and url; HTML → Markdown; emitter; report; unit tests on synthetic fixture backups made for the purpose | fixture backups convert; the package passes `build_dataset.py` and the catalogue validator; hostile archives (traversal, symlink, XXE, zip bomb) are refused |
| 2 | first real conversion of ONE authorised backup with a provenance record, imported into an **isolated test institution** (the same procedure as the C-101 isolated import), with staff and student browser checks | reviewer sign-off on the report; the isolated import passes; no live institution touched |
| 3 | assign, Moodle lesson and glossary mappers; split rules for long pages and large folders | report coverage per type |
| 4 (separate decision) | assessments (quiz → LMS assessment format) once such a format exists; an optional in-app `moodle_backup` provider | separate proposal |

## 10. Decisions needed before building

1. Approve the convert-then-import design and the location `datasets/tools/moodle/`.
2. Dependencies: `defusedxml` (recommended) and an HTML parser library, or stdlib only.
3. Policy for hidden content (default: skip) and for `http://` links (default: skip and report).
4. Who may authorise a backup, and the provenance and licence template.
5. Whether source-code file types (`.c`, `.h`, `.py`, `.java`) should be added to the shared file
   allow-list. This is a shared-code change, decided separately.
