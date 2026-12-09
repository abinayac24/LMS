# Coding datasets and Exercism: where they plug into Dataset Setup

Status: design note only. No code, migration or dependency is added by this document.

## Existing seams (already in place, tenant-neutral)

| Seam | Where | What it already guarantees |
|---|---|---|
| Domain registry | `services/dataset_catalog.py`: `DOMAINS = (COURSES, CODING)`, `alist_catalog(settings, domain)` | The catalogue is platform-wide and keyed by `(domain, key)`. `coding` returns `[]` until a provider exists. No institution is named anywhere. |
| Per-institution state | `dataset_setup_items` (`UNIQUE (tenant_id, domain, dataset_key)`), `dataset_setup_runs` (0021) | `domain` already allows `coding`; duplicate guard, retry and history are domain-agnostic. |
| Selection | `keys` on start/retry, `POST /dataset-setup/preview` | Selection is by catalogue key, so single and combined entries behave the same. |
| Processing | ARQ jobs `run_dataset_setup_item`, `run_dataset_update_run` | Tenant-bound session, forced RLS, audit rows. |

## Combined datasets

A combined dataset is ONE catalogue entry (`<key>/dist/*.zip` plus sidecar) whose manifest holds several modules, or several entries imported together through the multi-select. Both paths use the same importer; a course is created once per entry, never duplicated.

## What a coding provider must add (nothing else changes)

1. **Provider:** a module that implements `alist_catalog(settings, "coding")` from its OWN source (a folder of exercise-set packages or a synced Exercism track index). The core catalogue must only call this interface; it must not import Exercism code.
2. **Package kind:** extend `content_imports.kind` (currently only `course_package`) with a coding kind, with its own validator and importer. This needs a migration; it is NOT part of the current scope.
3. **Mapping to LMS objects:** one exercise set becomes one LMS course (draft); each exercise becomes a lesson (instructions as Markdown) plus an assignment (`course.content.manage`, existing assignment tables) carrying the exercise slug, language track and test-file reference as metadata. Student submissions reuse the existing assignment submission flow; automated test execution needs a sandbox, which does not exist and is a separate decision.
4. **Exercism specifics:** keep track/exercise slugs and the upstream licence/attribution in the package manifest, not in core tables. Importing is read-only from a vendored or mirrored copy; the LMS never calls Exercism at student time.

## Open decisions (not blockers for the current catalogue)

* Where coding packages are stored and who builds them.
* Test execution: external runner vs. sandbox service vs. manual evaluation.
* Whether coding sets get their own `content_imports.kind` or ride on `course_package` with an exercise block type.
