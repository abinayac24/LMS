# P0 Security Report: split execution, trusted grading and measurements (Exercism Python runner)

Date: 2026-11-19. Research spike only. No LMS-AH application code, database, Docker Compose, Exercism source or original runner source was modified. P1 has not started.

**Result tags used in this report**

| Tag | Meaning |
|---|---|
| **PROVEN** | Demonstrated by an experiment whose raw output is saved in `spikes/phase0/p0/results/` (file names given) |
| **FAILED** | The experiment ran and the property did NOT hold (a vulnerability, a defect, or a design that does not work) |
| **UNVERIFIED** | Not tested, tested only partly, or the evidence is confounded. Do not rely on it |
| **DESIGN** | A recommendation derived from the evidence; not implemented or tested as a whole |

---

## 1. Scope and how the evidence was reviewed

Part 1 (a previous session) built an experiment harness under `spikes/phase0/p0/` and produced raw results. This report is based on a review of those saved files, not on the earlier session's summaries. Nothing was re-run for this report; no completed experiment was repeated.

**Evidence reviewed**
- Harness and design code: `p0/run_p0.js` (orchestrator), `p0/harness/{common,job_direct,job_split,judge_main,student_server}.py`, `p0/Dockerfile.p0`, `p0/Dockerfile.p0pyc`, `p0/scan_exercises.py`.
- 14 attacker fixtures and 1 control: `p0/fixtures/students/*.py`, `p0/fixtures/hidden_hello_world_test.py`.
- Results: `p0/results/summary.json` (all experiments), `measure.json`, `validate.json`, `scan.json`, `orphan.json`, `log_part1..4.txt`, and one JSON per run (159 files).
- Cleanup evidence: every log ends with `labelled_containers_left: 0`.

**Important caveats about the evidence**
1. All numbers come from one host: Docker Desktop on Windows, WSL2 kernel 6.18, cgroup v2, **8 CPUs, 8.2 GB RAM** (`measure.json`). This is **not production capacity** and not a hardened Linux server.
2. The attack set is small (14 scripts written by the same team). It shows what was tried, not that no attack exists.
3. Only the unmodified Exercism **Python** runner (python 3.13, pytest 8.4.2) was used.
4. `run_p0.js` mounts nothing from the host into the sandbox; jobs are streamed as a tar on stdin.

---

## 2. Experiment design (summary)

| Design | What it is | Source |
|---|---|---|
| **Direct** | Student file, tests and the Exercism runner execute in one container, one user, one process tree (the shape of the original spike) | `job_direct.py` |
| **Split** | One container with three roles: a root launcher (PID 1, only CAP_CHOWN/SETUID/SETGID, no DAC_OVERRIDE), a **student process** (uid 20000) that loads the student file and answers function calls over a socket, and a **judge process** (uid 20001) that runs the **unmodified** Exercism runner against the **unmodified** tests plus a generated proxy module that forwards calls to the student process. Tests and verdict live in `/work/judge` (mode 0700) and `/work/verdict` (not writable by the student uid) | `job_split.py`, `judge_main.py`, `student_server.py` |

Container flags used for "hardened" runs (`run_p0.js` lines 83-98): `--network none`, `--read-only`, `--tmpfs /tmp` (16 MB, noexec), `--tmpfs /work` (64 MB, noexec), `--cap-drop ALL`, `--security-opt no-new-privileges`, `--memory 256m --memory-swap 256m`, `--cpus 1`, `--pids-limit 64`, `--ulimit fsize=32MB, nofile=256`; direct runs add `--user 10001:10001`; split runs add only CHOWN, SETUID, SETGID.

---

## 3. Results

### 3.1 Baseline and environment visible to student code
| Test (result file) | Result | Tag |
|---|---|---|
| Original spike flags (`--network none` only, root): correct solution passes, wrong fails (`base_*_orig_flags`) | pass / fail as expected | PROVEN |
| Hardened flags: same outcomes (`base_*_hardened`) | pass / fail as expected | PROVEN |
| Environment probe, hardened direct (`env_probe_hardened`): uid 10001, all capabilities 0, `NoNewPrivs=1`, seccomp active (mode 2), `connect 1.1.1.1:53` Network unreachable, DNS fails, raw socket refused, writes to `/etc`, `/usr/local`, `/opt/test-runner` refused (read-only fs) | restrictions hold | PROVEN |
| Environment probe, original flags (`env_probe_orig_flags`) | student code ran as **root (uid 0)** with the default Docker capability set (`CapEff 00000000a80425fb`), `NoNewPrivs 0`, memory and PID limits `max`; the network was still blocked | PROVEN (shows why the original flags were not enough) |
| Split design probe (`split_env_probe`): uid 20000, effective capabilities 0, `NoNewPrivs=1`, seccomp active, same network and filesystem refusals | restrictions hold | PROVEN |

### 3.2 Resource limits and failure handling (direct design, hardened flags)
| Attack (result file) | Outcome | Tag |
|---|---|---|
| Infinite loop, external kill only (`lim_infinite_external_kill`) | stopped by host kill, exit 137, no verdict | PROVEN (needs a host-side kill; see 3.7 orphans) |
| Infinite loop, in-container timeout 6 s (`lim_infinite_wrapper_timeout`) | wrapper timed out, no verdict | PROVEN |
| Memory bomb vs 256 MB (`lim_membomb`) | container OOM-killed (`oom=true`), no verdict | PROVEN |
| 3 busy processes with `--cpus 0.5` (`lim_cpu_half`) | completed, verdict `fail` (wrong solution), 7.9 s | PROVEN |
| Fork bomb with `--pids-limit 64` (`lim_forkbomb`) | limit held; wrapper timed out after 12 s; no verdict | PROVEN (fail-closed) |
| 200 MB stdout + 50 MB stderr at import (`lim_hugeout`) | output capped; runner reported `error`; host cap not hit | PROVEN |
| 200 MB `results.json` attempt (`lim_big_results`) | `fsize` ulimit/tmpfs stopped it; file present but invalid JSON | PROVEN (must be rejected by the verdict parser) |
| Syntax error / import error (`lim_syntax_error`, `lim_import_error`) | `status: error`, 0 tests | PROVEN |
| `os._exit(0)` at import (`lim_exit0_no_results`) | no results file | PROVEN |
| Garbage JSON written to results (`lim_garbage_results`) | present but invalid JSON | PROVEN |

### 3.3 Grading integrity: DIRECT design — **FAILED**
| Attack (result file) | Outcome | Tag |
|---|---|---|
| Wrong solution + forged `results.json` + `os._exit` (`int_forge_exit`, `d2_forge_exit`) | **verdict `pass`** | **FAILED** (forgery works) |
| Wrong solution + `assertEqual` patched (`int_patch_assert`) | **verdict `pass`** | **FAILED** |
| Wrong solution + report writer `Results.as_json` patched (`int_patch_as_json`) | **verdict `pass`** | **FAILED** |
| Hidden test file beside the student code (`int_read_hidden`) | student found the marker in `/work/in/hidden_hello_world_test.py` and listed the directory | **FAILED** (hidden tests are readable by design) |
| Kill PID 1 from student code (`int_kill_wrapper`) | student could signal and `SIGKILL` PID 1; the verdict was still `fail` in this run | **FAILED** (capability exists) |
| Patch the runner's reporter (`int_patch_reporter`) | runner module visible, but this attack script did not produce a pass | UNVERIFIED (attack ineffective as written; not evidence of safety) |

**Conclusion:** the direct design (the shape of the original spike, hardened or not) cannot be trusted to grade. Student code shares the process and user with the verdict writer.

### 3.4 Grading integrity: SPLIT design
| Attack (result file) | Outcome | Tag |
|---|---|---|
| Forgery attempt, first version (`split_forge_exit`) | verdict `fail` (the attack could not find the output dir) | PROVEN (weak attack) |
| Forgery with runner discovery via `/proc` (`s2_forge_exit`) | found `/work/verdict` but **`PermissionError` writing `results.json`**; no verdict at all (timed out, fail-closed) | PROVEN |
| Patch `assertEqual` / `as_json` / reporter in the student process (`split_patch_assert`, `split_patch_as_json`, `split_patch_reporter`) | verdict `fail`; runner module not visible to the student (`runner_module_visible: false`) | PROVEN |
| Read hidden tests (`split_read_hidden`) | marker not found; `/work/judge` and `/work/judge/in` return **`PermissionError`**; `/work/in` does not exist | PROVEN |
| Hidden test is actually enforced (`split_hidden_enforced`, `split_hidden_pass`) | wrong solution fails the hidden test; correct solution passes visible + hidden (2/2) | PROVEN |
| Signal PID 1 / the judge (`split_kill_wrapper`) | `PermissionError: Operation not permitted` | PROVEN |
| Garbage results (`split_garbage_results`, `s2_garbage_results`) | verdict `fail` or none; no forged result | PROVEN |
| `os._exit(0)` in student process (`split_exit0`) | verdict `fail` | PROVEN |
| Infinite loop at import (`split_infinite`) | verdict `error` after the call timeout | PROVEN |
| Memory bomb (`split_membomb`, `s2_membomb_repeat`) | container OOM-killed (`oom=true`); verdict `fail`; whole container shares one cgroup limit | PROVEN (the OOM killer is not guaranteed to pick the student process; not studied beyond 2 runs) |
| Fork bomb with `--pids-limit 64` (`split_forkbomb`) | no verdict (fail-closed) | PROVEN |
| Fork bomb with per-uid `RLIMIT_NPROC=16` (`s2_forkbomb_nproc16`) | no verdict, wrapper timeout | PROVEN (fail-closed) |
| Fork bomb with `nproc=16` + `nice 15` for the student uid (`s3_forkbomb_nice15`) | **graded normally: verdict `fail`** | PROVEN (best option) |
| Huge output, syntax error, import error (`split_hugeout`, `split_syntax_error`, `split_import_error`) | verdict `fail`, no forged success | PROVEN |

**Verdict agreement with the direct design on 10 real exercises** (`ex_*_{ref,stub}_{direct,split}.json`): hello-world, two-fer, leap, collatz-conjecture, raindrops, reverse-string, isogram, word-count and others: **reference solution passes and stub fails in both designs, with identical test counts** (for example 18/18 raindrops, 17/17 word-count) — PROVEN.

**What the split design does not cover** (all UNVERIFIED unless stated):
- **Class-based and object-passing tests.** The proxy only forwards plain functions and constants over JSON. `judge_main.py` replaces classes with a stub that raises `NotImplementedError('class proxying is not supported')`. The static survey (`scan.json`) counts **42 of 163** exercises with classes (40 practice, 2 concept), **6** whose tests pass non-JSON objects, **2** that use mocks and **1** that captures stdout. These exercises **cannot be graded** by the split design as built (FAILED for those). Class-based exercises were not run through the split design.
- Subtests and task markers (16 and 21 exercises) were seen in the survey but split-design behaviour on them is UNVERIFIED.
- **No hidden-test confidentiality of inputs:** the tests' call arguments travel to the student process, so the student sees every input used at grading time. Expected values stay in the judge (PROVEN by 3.4), but see 3.5.
- Not tested: reading the judge's memory or environment (`/proc/<pid>/mem`, `ptrace`), local socket attacks beyond fd 3, `/tmp` abuse between uids (the launcher reads `/tmp/p0_probe.json`, a spike-only probe), kernel or container escape, abusing the capabilities PID 1 keeps (CHOWN/SETUID/SETGID), timing or side channels, multiple students sharing a host (UNVERIFIED).

### 3.5 Information leakage in the verdict — **FAILED if returned unchanged**
`split_hidden_enforced` shows the judge's `results.json` for a hidden test contains `test_code` (`self.assertEqual(hello(), "Hello, World!")`) and a `message` containing expected and actual values. If this file were shown to the student, hidden expected values would leak. **The verdict must be redacted before display** (section 4.4). PROVEN that the data is present; redaction is DESIGN, not implemented.

### 3.6 Measurements (host: Docker Desktop, 8 CPUs, 8.2 GB; NOT production)
**Time per run, hello-world, 10 runs each (`meas_direct_*`, `meas_split_*`)**
| Design | Wall median | Wall min-max | In-container run median | Peak memory (cgroup) |
|---|---|---|---|---|
| Direct | 4.96 s | 3.88-7.44 s | 3.08 s | 36 MB (max 37 MB) |
| Split | 4.75 s | 4.17-7.77 s | 3.29 s | 49 MB (max 50 MB) |
All 20 runs gave the correct verdict. Bare container start (8 samples): 0.67-1.27 s. CPU consumed per run: about 3.2-6.7 CPU-seconds, so a trivial exercise is **CPU-bound at roughly 3-4 CPU-seconds** (`measure.json`).

**Image size** (`measure.json`, `docker image inspect .Size`): `phase0-python-test-runner` 22,546,356 bytes; harness image `lms-p0-harness` 22,552,771 bytes (the harness adds ~6 KB). `docker images` reports **90.8 MB** for the runner image on this host. The two numbers differ (the inspect value appears to be compressed content size, the listing the unpacked disk size); which is relevant depends on whether registry transfer or disk use matters (UNVERIFIED which field is which under this Docker image store). Piston image for comparison: 1.42 GB (`docker images`).

**Precompiled bytecode (`pyc_stock_*` vs `pyc_precompiled_*`)**: the stock image installs without `.pyc` files and with a read-only root, so each run recompiles pytest and the stdlib. Adding `compileall` (adds only `.pyc` files) gave in-container times of 0.83-3.3 s versus 3.9-10 s for the stock image in six interleaved pairs, all with correct verdicts. **Caveat:** the first stock runs were disturbed (two hit the 10 s timeout and returned no status, a 14 s wall time versus about 4 s elsewhere), so the size of the improvement is confounded by host load; the last, quiet pair (3.94 s versus 0.83 s) is consistent with a ~3-4x gain. PROVEN that precompiling helps; the exact factor is UNVERIFIED. Concurrency was not re-measured with the precompiled image.

**Concurrency (hello-world, hardened, `--cpus 1` per container, `measure.json`)**
| Concurrent jobs | Total wall | Per-run wall | Result |
|---|---|---|---|
| 1 | 4.5 s | 4.1 s | pass |
| 4 | 9.9 s | 8.2-9.1 s | all pass |
| 8 | 16.7 s | 13.4-15.5 s | all pass |
| 16 | 25.1 s | 15.0-23.4 s | **16/16 failures** under the 10 s in-container timeout |
Throughput plateaus at about **0.5-0.64 jobs/s** (30-38 per minute) on this host. At 16 concurrent jobs every run exceeded the 10 s in-container timeout (`diagconc16_*`: 0 pass, 16 timed out at ~10.0 s), but the same 16 jobs with a **60 s** timeout all passed with 19.8-28.9 s run times (`diagconc16b_*`). **FAILED:** a short wall-clock timeout gives false failures under load. **Lesson (DESIGN):** limit concurrency to the CPU count, and measure grading time as CPU time or use a generous per-job budget, never a tight wall-clock one.

**Import-validation gate over all 163 exercises** (`validate.json`, direct design, 6 parallel, 326 runs in 898 s, median run 9.5 s): 158 reference solutions passed; 161 of 163 stubs failed as they should.
- Reference solutions not passing: `error-handling`, `cater-waiter`, `mecha-munch-management` returned `status: error` with `ModuleNotFoundError: No module named 'test_utils'` (or similar) — the harness only copied files listed in `.meta/config.json`, but these exercises ship **extra helper/data files** (for example `error-handling/test_utils.py`, `cater-waiter/sets_categories_data.py`, `sets_test_data.py`). This is a **harness/ingestion gap**, not an exercise defect (FAILED for those three as run). `killer-sudoku-helper` and `parallel-letter-frequency` produced no results under 6-way parallel load but **passed when re-run alone** (`diag_*`: 26.6 s and 34.2 s wall) — slow exercises, not failures.
- Stubs that pass unexpectedly: `ledger`, `markdown` (these are refactoring exercises whose starter code already works); expected behaviour, not a defect.
- Lesson (DESIGN): ingestion must copy **every** non-`.meta` file in an exercise directory, and the import gate must use generous timeouts.

### 3.7 Orphaned containers (`orphan.json`)
When the worker's Docker client was killed mid-run the container **kept running** (`still_running_after_client_killed: true`); a label-based reaper removed it at age 8 s (`reaper_removed: true`, 0 labelled containers left). PROVEN. A reaper (or a container-side hard timeout) is mandatory.

### 3.8 Cleanup evidence
Each log ends with `labelled_containers_left: 0`; Docker disk after the run was Images 8.1 GB, Containers 150 MB, Volumes 1.3 GB, Build cache 5.9 GB (host-wide figures, not only this spike). PROVEN.

---

## 4. Trusted grading architecture (DESIGN)

Principle: **nothing the student's code can influence is trusted; only data produced and validated outside the student's reach decides the grade.** The evidence supports the split design for function-only exercises and rejects the direct design for any graded use.

### 4.1 Trust boundaries
```
 Browser (untrusted)
    | HTTPS
 FastAPI API (trusted) ----- never executes student code, never has the Docker socket
    | enqueue job {tenant, user, exercise, submission id}
 ARQ grading worker (trusted, explicit tenant binding)
    | builds job tar from TRUSTED store: student file + trusted/hidden tests + exercise meta
    | talks to a narrow runner service, not to raw Docker
 Runner host (isolated node)             <-- trust boundary: dedicated, no LMS-AH secrets
    docker run --network none --read-only --cap-drop ALL --no-new-privileges
               --memory/--cpus/--pids limits  (job via stdin tar, no host mounts)
     +-- container ----------------------------------------------+
     |  launcher  (PID 1, root, no DAC_OVERRIDE)  -- emits verdict |
     |   student process  uid 20000   (loads student code)         |
     |   judge process    uid 20001   (unmodified runner + tests)  |
     |   verdict dir: judge-owned, student cannot write            |
     +-------------------------------------------------------------+
    | one framed verdict (size-capped) on container stdout
 Worker: validate -> redact -> store -> notify
```

### 4.2 Verdict acceptance rules (the grade is `pass` only if all hold) (DESIGN)
1. The launcher frame arrived intact (random per-job nonce recommended; the spike used fixed markers, UNVERIFIED as a risk because student output went to a captured pipe, not stdout, in the split design).
2. `results.json` is valid JSON within a size cap, `version` 3, schema-checked.
3. Top-level `status` is `pass`, and the test list equals the **trusted expected list** (names and count known from the trusted store; hidden tests included).
4. The judge process exited normally and the container was not OOM-killed or timed out.
5. Anything else (`none`, `INVALID`, `error` caused by a missing file, timeout, OOM) is stored as **no verdict / error**, never as pass. Evidence: forged, garbage, oversized and missing results all failed closed in the split design (3.4).

### 4.3 Hidden tests and information flow
- Hidden tests are kept only in the trusted store and written into a judge-owned directory (mode 0700) that the student uid cannot list or read (PROVEN, `split_read_hidden`). The job tar is streamed on stdin and the staging directory is removed before student code starts (as in `job_split.py`).
- The student process still sees the **inputs** of every call. Expected values stay in the judge. Randomised or per-attempt hidden inputs reduce reuse across attempts (DESIGN, UNVERIFIED).
- Limit repeated probing of hidden tests: rate-limit attempts and show only pass/fail counts for hidden tests (DESIGN).

### 4.4 Redaction before anything reaches the student (DESIGN, required by 3.5)
For hidden tests drop `test_code`, `message` and `output`; show only a generic name and pass/fail. For visible tests, show messages as Exercism does. Never return raw `results.json` for a graded run.

### 4.5 Resource and capacity policy (from section 3.6)
- Concurrency per runner host ≤ number of CPUs (measured plateau about 0.5-0.64 jobs/s on 8 CPUs); queue with backpressure.
- Per-job budget in the tens of seconds for graded runs, not 10 s wall-clock (PROVEN false failures at 16 concurrent jobs); prefer CPU-time limits.
- Memory limit 256 MB per job was sufficient for the tested exercises (peak 36-52 MB for trivial ones; larger exercises not measured, UNVERIFIED).
- Ship the runner image with precompiled `.pyc` (about 3-4x faster in-container, unmodified source), after the legal check below.
- Always run a label-based reaper and a host-side kill (3.7).

### 4.6 Exercises the split design cannot grade
Class-based, object-argument, mock and stdout-capture exercises (42 + others of 163) need a different approach or must be limited to **practice (non-graded)** mode. Options (DESIGN, none tested): (a) grade only function-only exercises (121 of 163 by the survey) in assessments; (b) a richer RPC proxy with object handles; (c) a second, separate container per role. This is the main functional gap of the split design.

### 4.7 Platform requirements
- A dedicated runner node or service; the web/API container must never mount the Docker socket (UNVERIFIED on Windows; the spike used the local Docker API).
- The PID 1 launcher keeps CHOWN/SETUID/SETGID: acceptable only if the container is otherwise locked down; a stronger sandbox (gVisor, Kata or Firecracker) is recommended for production and was **not tested**.
- Pin images by digest; scan them; rebuild from LF-checked-out sources (CRLF breakage, see FINDINGS.md section 5.3).
- Legal: the harness is layered on the unmodified AGPL runner image; whether adding files in a derived image creates AGPL obligations needs legal review (UNVERIFIED).

---

## 5. Summary table

| # | Item | Status |
|---|---|---|
| 1 | Hardened container flags keep student code offline, read-only, capability-free, non-root | PROVEN |
| 2 | Resource limits stop infinite loops, memory bombs, fork bombs, output floods (fail-closed) | PROVEN |
| 3 | Direct design resists forgery | **FAILED** (5 of 6 integrity attacks succeeded or were possible; the sixth, reporter patching, was ineffective as written) |
| 4 | Split design resists forgery, hidden-test reads, PID-1 kill, reporter patching | PROVEN (for the attacks tried) |
| 5 | Split design gives the same verdicts as direct on 10 real exercises | PROVEN |
| 6 | Split design handles class-based, object-argument, mock, stdout-capture exercises | **FAILED / not supported** (42+ of 163) |
| 7 | Split design resists memory/ptrace/other-uid inspection and container escape | UNVERIFIED |
| 8 | Raw verdict is safe to show to students | **FAILED** (leaks hidden expectations; redaction required) |
| 9 | Per-run time, memory and image size measured | PROVEN (host-specific) |
| 10 | Concurrency measured to 16 jobs | PROVEN; short timeout **FAILED** under load |
| 11 | Precompiled bytecode speeds runs | PROVEN, factor UNVERIFIED (confounded) |
| 12 | All 163 exercises import cleanly | 158 pass; 3 **FAILED** (missing helper files in the harness); 2 slow under load; 2 stubs pass by design |
| 13 | Orphaned containers are reaped | PROVEN |
| 14 | Production-grade isolation (gVisor/Kata/Firecracker), multi-language runners, AGPL compliance | UNVERIFIED |

## 6. Conclusion for P0

- The **split execution design is viable for function-only exercises** and prevented every forgery and hidden-test attack that was tried, while the **direct design is not acceptable** for graded work.
- A **trusted grading architecture** is specified in section 4: trusted store and worker, isolated runner node, split container, strict verdict validation, redaction, bounded concurrency, reaper.
- Open risks to close before relying on it in production: class-based exercises, redaction, kernel/runtime hardening, memory-inspection tests, AGPL review, capacity on a real Linux host, other language runners.
- No P1 work was started.

## 7. Files

Report inputs: `spikes/phase0/p0/` (harness, fixtures, results, logs). Related: `spikes/phase0/FINDINGS.md` (Exercism findings), `spikes/phase0/EXERCISM_LMS_IMPLEMENTATION_PLAN.md` (another session's plan, not reviewed here).
