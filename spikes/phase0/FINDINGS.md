# Exercism Findings (Phase 0 spike): Python track and test runner

**Scope.** Exercism only: the Python track content, the Python test runner, how an exercise is executed and graded, and what that means for LMS-AH. IOMAD findings are archived in `spikes/phase0/archive/iomad/` (see section 1.4).
**Last reorganised:** 2026-11-19 (documentation reorganisation only; no experiments were run for this rewrite).
**Direction decided by the team:** build native LMS-AH instead of using IOMAD. Nothing in this file is implemented in LMS-AH.

**Evidence tags**

| Tag | Meaning |
|---|---|
| **PROVEN** | Demonstrated by an experiment whose output is saved in `spikes/phase0/` (path given) or by inspecting files that are on disk now |
| **DOCUMENTED** | Stated in official Exercism/Piston documentation or a licence file (source given) |
| **ASSUMPTION** | Engineering expectation or recommendation, not demonstrated |
| **NOT TESTED** | Never run, or reported earlier without any saved output; do not rely on it |

**Evidence kept on disk**
- `spikes/phase0/src/exercism-python/` (commit `479f11b`, 2026-11-07) and `src/python-test-runner/` (commit `4ccf07b`, 2026-09-22), plain clones, unmodified.
- `spikes/phase0/scripts/exercism_runner_spike.sh` and `exercism_runner_spike.output.txt`.
- `spikes/phase0/work/exercism/` (`pass/`, `fail/` inputs; `out-pass/results.json`, `out-fail/results.json`).
- Docker images present locally: `phase0-python-test-runner:latest` (built from the clone above) and `ghcr.io/engineer-man/piston:latest` (pulled, not shown to run; see section 8.4).

---

## 1. Executive Summary

### 1.1 What was shown
- **PROVEN:** the official Exercism Python test runner can be built from its repository and run offline (`--network none`) in a container against an exercise. A correct solution returned `status: pass`, a wrong one `status: fail`, each with per-test results in a `results.json` of format version 3 (`work/exercism/out-pass|out-fail/results.json`, `scripts/exercism_runner_spike.output.txt`).
- **PROVEN:** the Python track repository is organised as 21 concept exercises, 142 practice exercises and 67 concept documents, with a defined per-exercise file layout (section 3).
- **DOCUMENTED:** the track repository is MIT-licensed; the test runner repository is AGPL-3.0; the Exercism website is not supported for self-hosting and no public API for tracks or learner progress is documented (section 7).

### 1.2 Feasibility verdicts (current evidence)
| Question | Verdict | Basis |
|---|---|---|
| Ingest Exercism Python track content into LMS-AH | Feasible | PROVEN file layout (section 3); MIT licence DOCUMENTED |
| Run the Exercism Python test runner as an isolated grading step | Feasible locally | PROVEN single local run (section 5); production isolation NOT TESTED |
| Use hosted exercism.org as the platform | No | DOCUMENTED: no supported API, personal accounts, no tenancy |
| Self-host the Exercism website | No | DOCUMENTED: AGPL, maintainers do not support running it locally |
| Redistribute or modify the test runner | Needs legal review | DOCUMENTED AGPL-3.0 (section 7) |
| Other languages (non-Python tracks) | Unknown | NOT TESTED |

### 1.3 Biggest open items
Legal review of AGPL usage; a hardened production sandbox (only `--network none` was exercised); behaviour with malicious or heavy code; other language tracks; Piston comparison evidence (section 8.4); where the code-execution service will actually run.

### 1.4 What moved out of this file
IOMAD-only sections (IOMAD footprint, API, isolation test, SSO/iframe, root-cause analysis, alternatives, old architecture options and the generic PostgreSQL RLS note) were moved verbatim to `spikes/phase0/archive/iomad/IOMAD_PHASE0_SPIKE_FINDINGS_HISTORICAL.md`. The two full IOMAD reports remain in the same folder.

---

## 2. Exercism Repository Structure

| Item | Finding | Tag |
|---|---|---|
| Track repository | `exercism/python`, one repository per language track | PROVEN (clone on disk) |
| Test runner repositories | Separate repositories per track, named `<track>-test-runner` (here `exercism/python-test-runner`) | DOCUMENTED (Exercism docs and repository); PROVEN for Python |
| Website/platform | `exercism/website` (AGPL-3.0). README says maintainers "do not support the app being run locally" and "do not encourage people to fork or reuse this repository" | DOCUMENTED (repository README, fetched 2026-11-18) |
| Learner-facing API | No public API for tracks, exercises or progress documented. The CLI uses a personal API token (`exercism configure --token`); endpoints are not documented | DOCUMENTED (Exercism CLI docs page); absence of an API is NOT TESTED (no traffic inspection) |
| Contribution policy | Track and runner repositories state contributions are paused/not accepted | DOCUMENTED (repository pages) |

### 2.1 Python track repository layout (PROVEN, `src/exercism-python/`)
Top level: `config.json`, `concepts/` (67 entries), `exercises/concept/` (21), `exercises/practice/` (142), `docs/`, `reference/`, `bin/`, `README.md`, `LICENSE`, `pytest.ini`, `pylintrc`, `requirements-generator.txt`, `docker-compose.yml`.
`config.json` top-level keys: `language`, `slug`, `active`, `status`, `blurb`, `version`, `online_editor`, `test_runner`, `files`, `exercises`, `concepts`, `key_features`, `tags`. It contains `"test_runner": { "average_run_time": 2 }` (seconds, as a track-level hint) and an `online_editor` block (indent style, size, highlight language). It lists 231 `slug` entries in total (concepts plus exercises).

---

## 3. Curriculum and Exercise Structure

### 3.1 Two exercise kinds (PROVEN by directory inspection)
| Kind | Count | Example | Files seen |
|---|---|---|---|
| Concept exercise | 21 | `little-sisters-essay` | `.docs/{instructions,introduction,hints}.md`, `.meta/{config.json,design.md,exemplar.py}`, starter `string_methods.py`, test `string_methods_test.py` |
| Practice exercise | 142 | `hello-world` | `.docs/instructions.md`, `.meta/{config.json,example.py,template.j2,tests.toml}`, starter `hello_world.py`, test `hello_world_test.py` |

- **Instructions:** `.docs/instructions.md` (Markdown; hello-world opens with "The classical introductory exercise. Just say 'Hello, World!'"). Concept exercises add an introduction and hints.
- **Starter files:** the learner-facing stub (`hello_world.py`).
- **Reference solution:** `.meta/example.py` (practice) or `.meta/exemplar.py` (concept). Not meant for learners.
- **Tests:** `<slug>_test.py` in the exercise root. For hello-world the header states the tests are auto-generated from `problem-specifications` canonical data ("File last updated on 2023-07-19"); `.meta/template.j2` and `.meta/tests.toml` support that generation.
- **Metadata:** `.meta/config.json` lists authors, contributors and which files are solution, test and example (`files.solution`, etc.).
- **Concepts:** `concepts/` holds teaching documents referenced by concept exercises (67 in this clone).

### 3.2 What was NOT inspected
Per-exercise difficulty or prerequisite graph beyond `config.json`; how `config.json` encodes unlock order (NOT TESTED); other tracks' layouts (NOT TESTED).

---

## 4. Python Test Runner Architecture

**Repository layout (PROVEN, `src/python-test-runner/`):** `Dockerfile`, `bin/` (`run.sh`, `run.py`, `run-in-docker.sh`, `run-tests-in-docker.sh`, `generate_tests.py`, `test_exercises.py`, etc.), `runner/` (`__init__.py`, `data.py`, `sort.py`, `utils.py`), `test/` (21 golden example directories such as `example-success`, `example-all-fail`, `example-syntax-error`, `example-has-stdout`, `example-with-config-multiple-files`), `requirements.txt` (`pytest~=8.4.0`, `pytest-subtests~=0.14.2`), `pytest.ini`, `LICENSE`.

**Container image (PROVEN from the Dockerfile and a built image):** base `python:3.13-alpine3.23`; installs bash and the requirements; copies the project to `/opt/test-runner`; entrypoint `sh /opt/test-runner/bin/run.sh`. The run output showed Python 3.13.18, pytest 8.4.2, pluggy 1.7.0, pytest-subtests 0.14.2.

**Entry point (PROVEN, `bin/run.sh`, `bin/run.py`):** `run.sh` sets `PYTHONPATH` and calls `python3 bin/run.py "$@"`. `run.py` is the CLI: `./bin/run.sh <exercise-slug> <solution-dir> <output-dir>`; it validates the slug and directories.

**Interface (DOCUMENTED, Exercism docs `building/tooling/test-runners/interface.md`, fetched 2026-11-18):**
- Three arguments: exercise slug; input directory (solution plus exercise files, treated as read-only; use `/tmp` for scratch); output directory (writable).
- Writes `results.json` to the output directory.
- Exit code 0 when the runner itself ran, whether tests passed or failed.
- Limits stated for hosted execution: 100% CPU, 3 GB memory, 20 seconds per solution.

**Docker contract (DOCUMENTED, Exercism docs `docker.md`):** entrypoint `/opt/test-runner/bin/run.sh`, working directory `/opt/test-runner`; solution mounted at `/solution`, output at `/output`; networking disabled; `/tmp` is a read-write tmpfs; container removed after exit. The page does not say whether the solution mount or root filesystem is read-only, nor CPU/memory/time enforcement.

**Local convenience scripts in the runner repo:** `run-in-docker.sh` (documented as for testing only; solution and output paths must be relative).

**results.json schema (DOCUMENTED, same interface page):**
- Top level: `version` (1, 2 or 3; 3 = per-test results linked to tasks), `status` (`pass` | `fail` | `error`), `message` (required for `error`, or for `fail` with version 1), `tests` (required for pass/fail in versions 2 and 3).
- Per test: `name`, `status`, `test_code`, `message` (for fail/error), optional `output` (max 500 chars), `task_id` (version 3).
- `error` means no tests ran (for example a syntax error).

---

## 5. Test Execution and Results

### 5.1 Experiment (PROVEN)
Script: `scripts/exercism_runner_spike.sh`. Output: `scripts/exercism_runner_spike.output.txt`, `work/exercism/out-pass/results.json`, `work/exercism/out-fail/results.json`.
1. Built the image `phase0-python-test-runner` from `src/python-test-runner`.
2. Exercise used: **`hello-world`** (practice). Inputs: the official test file plus (a) the reference `example.py` copied as `hello_world.py` (PASS case) and (b) a wrong solution returning `"Wrong"` (FAIL case).
3. Ran each case with: `docker run --rm --network none -v <case>:/solution -v <out>:/output phase0-python-test-runner hello-world /solution /output`.

### 5.2 Results (PROVEN)
| Case | status | Detail |
|---|---|---|
| PASS | `pass` | `version: 3`; one test `HelloWorld > say hi` `pass`; `test_code` included; `task_id: 0`; pytest reported "1 passed in 0.59s" |
| FAIL | `fail` | `version: 3`; test `HelloWorld > say hi` `fail`; `message` contains the assertion text `AssertionError: 'Wrong' != 'Hello, World!'` with a diff and the hint text; pytest reported "1 failed in 0.48s" |

- The runner printed pytest output including `generated results.json` and wrote `results.json` in the output mount.
- The pytest-reported times (0.59 s and 0.48 s) are the time pytest measured **inside** the container. End-to-end wall-clock (container start, mounts, cleanup) was **not measured** (NOT TESTED).

### 5.3 Operational finding (PROVEN)
The first attempt failed with `/opt/test-runner/bin/run.sh: line 2: : not found` and `ModuleNotFoundError: No module named 'runner'`. Cause: the runner repository had been cloned on Windows with line-ending conversion, so `run.sh` had CRLF endings. Re-cloning with `core.autocrlf=false` fixed it. Lesson: shell scripts in runner images must be built from LF checkouts (set `.gitattributes`/clone options in any CI).

### 5.4 Performance observations
Only the two pytest durations above exist. No load test, no concurrency test, no measurement of container start time, image size or memory use was recorded (NOT TESTED).

### 5.5 Not covered by any run
Concept exercises with subtests; exercises with multiple solution files; syntax-error (`status: error`) path; time-out and out-of-memory behaviour; large outputs (the 500-character `output` limit); stdout capture; the other 19 golden examples in the runner repo; any language other than Python (all NOT TESTED).

---

## 6. Security and Sandboxing

### 6.1 What was actually exercised
- **PROVEN:** execution with `--network none` (the only restriction applied in the experiment script). The solution and output directories were mounted read-write; the container user was not changed (default user, not checked).
- **DOCUMENTED:** the Exercism docker contract expects no network, `/tmp` tmpfs, container removed after exit; hosted limits 20 s / 3 GB / 100% CPU.

### 6.2 Hardening list (ASSUMPTION; recommendations, none tested)
For running untrusted student code in LMS-AH, a defence-in-depth profile is recommended and must be verified before production: non-root user and `no-new-privileges`; `--cap-drop=ALL`; read-only root filesystem with small `tmpfs` for `/tmp` (`noexec,nosuid`); `--network none`; PID limit; memory and CPU limits; hard timeouts at both shell and ARQ-job level; seccomp/AppArmor profile; Docker socket never mounted into the web application; execution on dedicated runner nodes using rootless Docker or a sandboxed runtime (gVisor/Kata).

### 6.3 NOT TESTED
Read-only root, capability dropping, PID/memory/CPU limits, seccomp, timeout enforcement, fork bombs, network-escape attempts, writing outside the mounts, resource exhaustion, malicious test files, output flooding.

### 6.4 Risk notes
- Student code runs inside the same test process that imports the exercise tests; a solution can read the test file (it is in the same directory) and can print or manipulate output. Hidden-test grading would need tests kept outside the student's reach (ASSUMPTION based on the runner contract that places solution and tests together in `/solution`).
- The runner needs the host to run containers; granting the application access to the Docker daemon is itself a major risk (ASSUMPTION; see 6.2).

---

## 7. Licensing Considerations

| Component | Licence | Evidence | Tag |
|---|---|---|---|
| `exercism/python` (track content) | MIT, "Copyright (c) 2021 Exercism" | `src/exercism-python/LICENSE` | PROVEN (file read) |
| `exercism/python-test-runner` | GNU AGPL-3.0 | `src/python-test-runner/LICENSE` | PROVEN (file read) |
| `exercism/website` (platform) | AGPL-3.0; not supported for local running or reuse | repository README | DOCUMENTED |
| Piston | MIT | repository README | DOCUMENTED |

Implications (ASSUMPTION, not legal advice; legal review required):
- MIT content can be ingested, modified and redistributed with the copyright notice preserved. A separate check is needed for non-code content in the repository (for example, text descriptions derived from `problem-specifications` and per-exercise authorship); the track page did not state a separate content licence (NOT VERIFIED).
- AGPL-3.0 section 13 concerns a **modified** version made available to users over a network. Running the **unmodified** runner as a separate container and exchanging only files (solution in, `results.json` out) is the lower-risk pattern, but whether it satisfies AGPL for LMS-AH's situation is a legal question (NOT TESTED / REQUIRES REVIEW). Any modification of runner code, or distributing the image to customers, triggers source-availability obligations.
- Trademark and branding terms for the name "Exercism" were not reviewed (NOT VERIFIED).
- The Exercism terms of service page could not be retrieved (404 on the paths tried); automated-use terms for the hosted site are unknown, but not relevant if only the repositories are used (NOT VERIFIED).

---

## 8. Integration Feasibility with LMS-AH

All statements in this section describe **proposals**. None of it is implemented. LMS-AH currently has no course, exercise, submission or grade tables, and no code-execution component (verified by searching the repository on 2026-11-19: no Piston, Judge0 or LiveKit usage).

### 8.1 Content ingestion (proposed)
- Parse a track clone: `config.json` (exercise list, `files`, `test_runner`), each exercise's `.docs/instructions.md`, starter file, test file and `.meta/config.json` into LMS-AH exercise records, per tenant or as shared platform content (design decision pending).
- Feasibility: structure is regular and file-based (PROVEN, section 3). Keeping content updated from upstream, handling per-exercise `files` metadata and attribution are open items.

### 8.2 Grading flow (proposed)
```
Student submits code (React editor) -> FastAPI stores submission (tenant, user, exercise)
 -> enqueue ARQ job -> worker writes solution + test files to a temp dir
 -> run runner container (slug, /solution, /output) with strict limits
 -> read results.json -> store per-test results and score -> notify UI
```
Fit with existing LMS-AH parts (ASSUMPTION, based on repo inspection): ARQ workers with explicit tenant binding and the outbox exist; object storage and a code-execution host do not.

### 8.3 Mapping `results.json` to grades (proposed)
`status` and per-test `status` give pass/fail counts; `message` gives learner feedback; `task_id` (v3) can group tests by exercise task for partial credit. Scoring rules, hidden tests and attempt limits are not defined by Exercism and would be LMS-AH design.

### 8.4 Piston comparison
- **DOCUMENTED (Piston README):** MIT; endpoints `GET /api/v2/runtimes` and `POST /api/v2/execute`; uses Isolate in Docker; the quick-start container uses `--privileged`; needs cgroup v2; no language runtimes installed by default; the public API no longer offers free access (stated as of 2026-02-15). It returns stdout/stderr/exit code; it has no concept of test suites or results schema.
- **NOT TESTED (no saved output):** an earlier draft of this file reported that a Piston container was started and failed in specific ways (needing a mounted `/piston` volume, empty runtime list, `ECONNREFUSED` when fetching packages). No log or output for that run exists on disk, and no Piston container exists now, so those observations are unverified. The Piston image is present locally (`ghcr.io/engineer-man/piston:latest`).
- **Not an existing integration:** Piston is **not** present in the LMS-AH repository. If a Piston instance exists elsewhere, its location and interface are unknown (open question).
- **ASSUMPTION:** Piston can run raw code but grading against Exercism tests would need an LMS-AH-built harness; the Exercism runner already provides per-test results. Which engine to use, or both (Piston for free-form "run" and the Exercism runner for graded exercises), is a decision for the team.

### 8.4a Proposed component picture (ASSUMPTION; not implemented)
FastAPI API and ARQ worker (existing patterns) -> isolated runner node (new) -> `phase0-python-test-runner`-style images per language (new). Docker socket must not be reachable from the web tier.

### 8.5 Per-language scope
Only Python was run. Other tracks have their own runner repositories with their own licences and contracts (DOCUMENTED that runners are per-track; each licence is NOT VERIFIED).

---

## 9. Known Limitations and Risks

| # | Item | Type | Tag |
|---|---|---|---|
| 1 | Hosted exercism.org cannot assign exercises or report progress to a third party via a supported API | Platform limit | DOCUMENTED |
| 2 | AGPL-3.0 on the test runner; compliance model unreviewed | Legal | DOCUMENTED / REQUIRES REVIEW |
| 3 | Only one exercise (hello-world) and one language were executed | Coverage | PROVEN limitation |
| 4 | Production sandbox untested; only `--network none` applied | Security | PROVEN limitation |
| 5 | Wall-clock cost per run, concurrency and capacity unknown | Performance | NOT TESTED |
| 6 | CRLF line-ending breakage when cloned on Windows | Operational | PROVEN |
| 7 | Tests and solution share one directory, so tests are visible to the student's code | Integrity | ASSUMPTION |
| 8 | Track and runner repositories are not accepting contributions, so fixes must be local forks (which raises licence and maintenance questions) | Maintenance | DOCUMENTED |
| 9 | Exercism content licence for non-code content and trademark use unreviewed | Legal | NOT VERIFIED |
| 10 | No Piston or code-execution service exists in this repository | Gap | PROVEN (repo search) |
| 11 | Concept-exercise progression/unlock data not analysed | Content | NOT TESTED |

---

## 10. Next Investigation Steps (research only, not started)

1. Run the remaining 19 golden examples from the runner repo and a concept exercise with subtests; record `results.json` for `error`, subtests and stdout cases.
2. Measure end-to-end wall-clock time per run, memory use, image size and concurrency on this host.
3. Test the hardened profile in 6.2 (read-only root, capability drop, PID/memory/CPU limits, seccomp, timeouts) and attempt escapes and resource abuse in a controlled way.
4. Decide how hidden tests are kept away from student code.
5. Inspect one or two other language runners (licence, image size, contract) to confirm the pattern generalises.
6. Obtain legal review for AGPL-3.0 usage, MIT content attribution and the Exercism name.
7. Establish where Piston lives (if anywhere), run it with seeded runtimes, and compare with the Exercism runner on the same exercise.
8. Check the Exercism terms of service and trademark policy.
9. Verify how `config.json` encodes exercise ordering and prerequisites for ingestion design.

---

## Appendix A. Claims from the earlier draft that are NOT backed by saved evidence

Kept for transparency (they appeared in the previous version of this file and were removed from the findings above).
1. "Ran the runner with `little-sisters-essay`", with `--read-only` and "bounded compute limits", and an example `results.json` containing `test_clean_up_spacing` / `test_capitalize_title`. The saved evidence shows the exercise run was `hello-world` with `--network none` only. The exercise `little-sisters-essay` exists in the track clone, but no run output for it exists. The 0.59 s and 0.48 s figures do match the hello-world run.
2. Piston run observations (section 8.4).
3. The licence file name was given as `LICENSE.md`; on disk it is `LICENSE`.
4. A `javascript-test-runner` was mentioned as an example per-language runner; it was not inspected.
5. A comparison table stating Exercism runner containers run "unprivileged ... `--read-only`" was an expectation, not a tested configuration.
