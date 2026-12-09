# Dataset package standard

## Folder layout (read by the catalogue; all three can coexist)

```
datasets/courses/<key>/     course datasets (importable)
datasets/coding/<key>/      coding datasets (listed only, no importer yet)
datasets/<key>/             LEGACY flat layout, read as courses (python-fundamentals)
```

`<key>` is lowercase letters, digits and hyphens, unique across the whole layout (the legacy folder
wins, then `courses/`). A dataset folder:

```
<key>/catalog.json                       registry metadata (optional, see below)
<key>/package/manifest.json              the course (format "agnohire-course-package", 1.x)
<key>/package/lessons/<module>/<n>.md    Markdown lesson bodies (manifest "bodyFile")
<key>/package/files/...                  images, PDFs, documents, bundled videos
<key>/dist/<key>-agnohire-course-package-v<version>.zip   (+ .zip.sha256)
```

Build with `python datasets/tools/build_dataset.py datasets/courses/<key> --version <x.y>`. The
packer checks the policy below and never overwrites an existing ZIP: every release is a NEW version.

## catalog.json

`title, courseCode, description, subject, level, version, tags, package, category, domain,
provider, dependencies` and, for a combined dataset, `"kind": "combined"` with
`"components": [{"key": "...", "version": "..."}]`. A combined dataset has no package of its own;
each component imports, fails and retries independently. Nothing names an institution: every
college sees the same catalogue and chooses for itself.

## Content and resources

| Content | How |
|---|---|
| Markdown lessons | `bodyMarkdown` inline, or `bodyFile` (a `.md` file, at most 400 KB) |
| Images in Markdown | `![alt](path)` to a bundled file the lesson declares (png, jpg, gif, webp; no SVG) |
| External video | a `link` resource with an `https://` URL (plain `http://` is rejected by default) |
| Bundled video | a `file` resource `.mp4` / `.webm`, at most **50 MB** each |
| Documents | pdf, doc(x), ppt(x), xls(x), txt, csv as `file` resources, at most 100 MB each |

## Size and safety policy (enforced by the importer)

Per package: 200 MB ZIP, 2000 entries, 1 GB expanded, compression ratio at most 100. Per file:
100 MB; bundled video 50 MB (`IMPORT_MAX_VIDEO_MB`). Links must be https (`IMPORT_ALLOW_HTTP_LINKS`
relaxes this deliberately). No HTML, SVG, scripts or archives. Every file in the ZIP must be
referenced by the manifest, and magic bytes are checked at import time.

## External sources and review (`review.json`)

Native packages need nothing here. A package that comes from an external source (e.g. a converted Moodle backup) is blocked from import until approved.

- `catalog.json` may declare `"source": {"type": "...", "reference": "..."}`. Declaring a source, shipping a `review.json`, or having `extensions.agnohireIngestion` in the manifest marks the package external.
- `review.json` sits next to the ZIP in `dist/`, is bound to the ZIP's SHA-256 (`package.sha256`), and a changed ZIP makes it stale. Fields: `schemaVersion` 1, `governanceVersion`, `source`, `rights`, `malware`, `privacy`, `unsupported[]`, `conversion`, `review`, `integrity.recordSha256` (seal).
- The converter emits `review.template.json` (unapproved, unsealed). Use `datasets/tools/governance_review.py scan|seal` to add scan evidence and the seal, then save as `review.json`.
- Approval needs: rights holder, licence, grant reference; a clean scan by an approved offline scanner (name, version, time); every privacy finding and unsupported activity dispositioned; incomplete conversions acknowledged; reviewer and time; a valid seal. The format version stays 1.0.

### Approval is not in the package folder

A complete, sealed `review.json` is necessary but no longer sufficient. An externally sourced package becomes importable only after an authenticated platform administrator has registered its source, the server has scanned it clean, and the administrator has approved that exact package and review record (see `docs/MOODLE_INTEGRATION_READINESS.md` section 18). Changing the ZIP or the review afterwards makes the approval stale; a revocation blocks new imports immediately.
