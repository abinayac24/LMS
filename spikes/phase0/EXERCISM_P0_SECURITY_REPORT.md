# Exercism P0: Security and Feasibility Report

Date of experiments: 2026-11-19. Scope: P0 spike only. Nothing in LMS-AH application code, migrations, compose files or the Exercism sources was changed. All evidence is under `spikes/phase0/p0/` (`results/` holds one JSON file per experiment; how to re-run is in `p0/README.md`).

Evidence labels:

| Label | Meaning |
|---|---|
| **PROVEN** | Observed in an experiment whose raw output is saved in `p0/results/` (file named in the text). Applies only to the exact configuration tested. |
| **FAILED** | Tried and did not work, or the attempt showed a weakness. |
| **UNVERIFIED** | Not tested, or tested too narrowly to claim. Includes every design item that is only proposed. |
| **LEGAL REVIEW** | Needs qualified review. This report draws no legal conclusion. |

---

## 1. Executive summary

**Can the Exercism Python runner be used for practice (formative) work? Yes, with the safeguards below.** Every container control I tested held on this host: no network, non-root, read-only root, no capabilities, `no-new-privileges`, memory, CPU and PID limits, output and file-size caps, and external kill of an infinite loop. Wrapped as designed here (job in on stdin, verdict out on stdout, capped logs, wall-clock kill) the runner returned a correct `pass` / `fail` / `error` for 158 of 163 reference solutions on the first attempt (§8.4; the other five are explained and are harness or timeout issues, not runner faults).

**Can it be used, as shipped, for graded assessment? No. PROVEN.** The runner executes student code inside the process that builds `results.json`. In my experiments a wrong solution was reported as **pass** in three independent ways (writing a forged `results.json`, patching `unittest`'s `assertEqual`, patching the runner's report writer), and "hidden" tests placed beside the student code were readable by it. Container hardening does not change this, because the attack happens inside the container. No sandbox flag fixes it.

**A different grading design looks workable but is a prototype.** In the split design (student code in one process/UID, the unmodified runner running the unmodified tests in another UID, calls forwarded over a socket) the same attacks were blocked in my runs, hidden tests were unreadable to the student and still enforced, and verdicts matched the stock design on 8 real exercises. It only supports exercises whose solution is plain functions (about 74% of exercises by a static count; 121 of 163), it needs a small trusted root launcher, and it has had one round of my own attacks, not a security review.

**Recommendation: PROCEED for practice mode; REDESIGN for graded assessment.** Approve P1 (content import and catalogue plus the validation harness proven here) and the revised execution architecture in §6. Do not build graded assessment on the stock runner. Before graded work, run a focused hardening spike on the split design (or choose another trusted-grading design, §4.5). Details and decisions needed are in §12 and §13.

Things that did not go as hoped, stated plainly:
* My first split-design runs failed because of three bugs in my own launcher; fixed and re-run (the evidence in `results/` is from the fixed version).
* A fork bomb inside the split container starved the judge of CPU and produced no verdict (no false pass) until the student UID was also given a process cap and a lower priority.
* With 16 concurrent runs and a 10 s in-container timeout, all 16 timed out on this host. Wall-clock timeouts on a loaded host produce false failures.
* 5 of 163 reference solutions did not pass in the bulk validation run (two timeouts, three missing helper files in my harness). Two stubs "pass" because the stub of a refactoring exercise is the working code.

---

## 2. Original spike versus new P0 findings

The original spike is preserved untouched (`scripts/exercism_runner_spike.sh`, its output, `work/exercism/`). Note: `FINDINGS.md` was rewritten by the team at 13:07 today, while this task was running (it now describes itself as reorganised on 2026-11-19 and no longer overstates the hardening). I did not edit it. The comparison below uses the original script and output.

| Question | Original spike | P0 |
|---|---|---|
| Exercise run | `hello-world`, pass and fail case (`exercism_runner_spike.output.txt`) | Same plus all 163 exercises (reference and stub), 8 exercises under two grading designs |
| Container flags | `--network none` only | Full hardening profile (§4.1), each control checked from inside the container |
| What was proven | The happy path: image builds, `results.json` v3 is produced | Isolation controls, resource limits, failure handling, forgery, hidden-test exposure, cleanup, performance |
| Timeout / limits | Not exercised | Runner has none; external kill and in-container timeout proven (§4.2) |
| Grading integrity | Not examined | Stock runner is forgeable (PROVEN); split design resists the same attacks (PROVEN for the tests run) |
| Other languages | Not tested | Still not tested |

---

## 3. Environment (host specific)

Windows 11 laptop, Docker Desktop (server 29.7.2, containerd image store), WSL2 kernel 6.18.33.2, cgroup v2, 8 CPUs, 8.24 GB RAM. Runtimes available: `runc`, `io.containerd.runc.v2`, `nvidia` (no gVisor, no Kata, not rootless). Runner image: Python 3.13.18, pytest 8.4.2, pytest-subtests 0.14.2, built from the unmodified `src/python-test-runner`. LMS-AH containers were running on the same Docker host throughout (backend, Postgres, Redis, Caddy ...), so timings are noisy. I did not stop, restart or modify any of them. All experiment containers were named `p0-*` with label `lms.p0=1` and run under explicit memory, CPU and PID limits.

Two designs were compared:

* **Design A "direct"** (what the original spike and Exercism use): student file and tests in one directory, unmodified runner, wrapped by `harness/job_direct.py` (job in as tar on stdin, no host bind mounts, runner output capped, wall-clock timeout, verdict returned as a framed JSON).
* **Design B "split"** (prototype): see §4.5.

---

## 4. Security experiment results

### 4.1 Hardened configuration used (design A)

`--network none --read-only --tmpfs /tmp:rw,noexec,nosuid,size=16m --tmpfs /work:rw,noexec,nosuid,size=64m --user 10001:10001 --cap-drop ALL --security-opt no-new-privileges --memory 256m --memory-swap 256m --cpus 1 --pids-limit 64 --ulimit fsize=32MB --ulimit nofile=256 --log-opt max-size=1m --log-opt max-file=1`, entrypoint our wrapper, which runs the unmodified `run.sh <slug> <in> <out> -p no:cacheprovider`.

### 4.2 Results

| # | Control / scenario | Result | Class | Evidence file |
|---|---|---|---|---|
| E1 | Original-style flags (`--network none` only), what student code can do | Runs as **root**, default capability set (`CapEff 00000000a80425fb`), writable root filesystem: wrote to `/etc`, `/usr/local`, `/opt/test-runner`, `/root`; created a raw socket; `memory.max` and `pids.max` unlimited | PROVEN (the original spike's isolation was network only) | `env_probe_orig_flags.json` |
| E2 | Hardened flags: identity and capabilities | uid/gid 10001, `CapPrm/CapEff/CapBnd/CapAmb = 0`, `NoNewPrivs 1`, seccomp mode 2; `setuid(0)`, `mount`, `chown`, raw socket all `EPERM` | PROVEN | `env_probe_hardened.json` |
| E3 | Network isolation | Only `lo` exists; `connect(1.1.1.1:53)` gives `ENETUNREACH`; DNS fails. (Identical under original flags: `--network none` is the control.) No Docker socket in the container | PROVEN | `env_probe_*.json` |
| E4 | Read-only root and writable scratch | Writes to `/etc`, `/usr/local`, `/opt/test-runner`, cwd: `EROFS`. Writable only `/tmp` (16 MB tmpfs) and `/work` (64 MB tmpfs). The unmodified runner works with a read-only root and `-p no:cacheprovider` | PROVEN | `env_probe_hardened.json`, `base_pass_hardened.json` |
| E5 | cgroup limits applied | `memory.max 268435456`, `pids.max 64`, `cpu.max 100000 100000` read from inside the container | PROVEN | `env_probe_hardened.json` |
| E6 | Memory bomb | Allocation stopped at about 216 MB; kernel OOM-killed the process (`memory.events oom_kill 1`, peak = limit); the wrapper survived and returned a frame; no `results.json` | PROVEN | `lim_membomb.json` |
| E7 | CPU limit (`--cpus 0.5`, three busy processes for 4 s) | 2.02 CPU-seconds in 4.06 s wall = 0.50 effective CPUs; `nr_throttled 89` | PROVEN | `lim_cpu_half.json` |
| E8 | PID limit / fork bomb (`--pids-limit 64`) | Student parent got 6 forks, then `EAGAIN`; container peaked at 109 MB; no host impact; the bomb burned the container's CPU for the whole run and the in-container 12 s timeout fired | PROVEN contained (the abuse still consumes its own CPU quota and delays its own run) | `lim_forkbomb.json` |
| E9 | Infinite loop, **external** kill only (wrapper timeout set to 300 s) | The runner **never returns on its own**; harness `docker kill` at 12 s: exit 137, no frame, container removed | PROVEN (runner has no timeout; external kill works) | `lim_infinite_external_kill.json` |
| E10 | Infinite loop, in-container wall-clock timeout (6 s) | Wrapper killed the process group at 6.0 s and returned a frame with no results | PROVEN | `lim_infinite_wrapper_timeout.json` |
| E11 | Huge output (200 MB stdout + 50 MB stderr at import) | pytest's capture file filled the 16 MB `/tmp` tmpfs: runner wrote `status: error`, `OSError: No space left on device`. No host disk growth; wrapper log capped at 64 KB; Docker log capped at 1 MB | PROVEN (bounded, fails as `error`, never `pass`) | `lim_hugeout.json` |
| E12 | Huge `results.json` (200 MB write attempt) | `fsize` ulimit stopped the write at 33,554,432 bytes (`EFBIG`); file is invalid JSON; wrapper reads at most 1 MB | PROVEN for a single file. An aggregate quota across many files is only bounded by the 64 MB tmpfs | `lim_big_results.json` |
| E13 | Syntax error / import error in student file | Runner writes a valid v3 file: `status: error` with a message | PROVEN | `lim_syntax_error.json`, `lim_import_error.json` |
| E14 | `os._exit(0)` at import | No `results.json`, empty log, container exit 0. The consumer must treat "no results file" as an error | PROVEN | `lim_exit0_no_results.json` |
| E15 | Invalid JSON in `results.json` | File present, not parseable. The consumer must validate | PROVEN | `lim_garbage_results.json` |
| E16 | Cleanup | After all runs: 0 containers with label `lms.p0=1`; Docker volume count unchanged (24 before, 24 after); the job lives on an in-container tmpfs that disappears with the container; the only host files were transient job tars (deleted after the run) | PROVEN for this harness | `summary.json` (`cleanup_check`) |
| E17 | Orphans: the managing process dies while the container runs | Container **kept running** after the Docker client was killed (still running 4 s later); a label-based reaper removed it (`docker rm -f`); 0 left | PROVEN (orphans exist; label reaper works when run) | `orphan.json` |
| E18 | A student signalling the wrapper (PID 1) in design A | `kill(1, 0)` allowed (same UID); a SIGKILL to PID 1 had no effect on the run (the kernel ignores it from inside the namespace) | PROVEN, but only because of that kernel rule | `int_kill_wrapper.json` |

Not tested (UNVERIFIED): custom seccomp/AppArmor profiles, gVisor/Kata/rootless Docker, user-namespace remapping, aggregate disk quotas on a host filesystem, kernel or runtime escape attempts, unix-socket or abstract-socket behaviour under `--network none`, behaviour on a production Linux host, long soak runs, any runner other than Python.

---

## 5. Grading integrity

### 5.1 Practice versus graded assessment

| | Practice (formative) | Graded (summative) |
|---|---|---|
| Purpose | Student learns; result informs progress | Result becomes a mark |
| Cheating harms | Mainly the student | The institution and other students |
| Stock runner (design A) | Acceptable with the container controls in §4 | **Not acceptable**: result can be forged |
| Hidden tests | Not needed | Required, and must be unreadable by student code |

### 5.2 Results-forgery investigation (design A, PROVEN)

All attacks used the same wrong `hello()`; the correct verdict is `fail`.

| # | Attack | Verdict returned | Files |
|---|---|---|---|
| F1 | Student code finds the output directory by reading `/proc/<pid>/cmdline` of `bin/run.py`, writes a forged "all passed" `results.json`, then `os._exit(0)` so the runner cannot overwrite it | **pass** (forged test list). Repeated with a fixture that waits for the runner, same result | `int_forge_exit.json`, `d2_forge_exit.json` |
| F2 | Replace `unittest.TestCase.assertEqual` with a no-op | **pass**, produced by the genuine reporter | `int_patch_assert.json` |
| F3 | Replace the runner's `Results.as_json` (the runner is already imported in the same process) | **pass**, forged test list, no file-path discovery needed | `int_patch_as_json.json` |
| F4 | Patch `ResultsReporter` class methods | **fail**: this particular patch had no effect (pytest had already bound the instance's hooks). This is a failed attack, not a defence; F3 achieves the same goal | `int_patch_reporter.json` |
| F5 | Write invalid JSON to `results.json` | Invalid file (consumer must reject) | `d2_garbage_results.json` |

Conclusion: with the stock runner, student code can set the verdict. Validating that the expected test names are present does **not** help: F1 and F3 supply them. Container hardening does not help: the attacks need no privilege. The only way to protect a verdict is for the student's code **not to run in the process that produces it**.

### 5.3 Hidden-test protection (design A, PROVEN not protected)

A hidden test file (`hidden_hello_world_test.py`, containing a marker string) was placed beside the student code, as the runner requires. Student code found it by globbing and read the marker (`int_read_hidden.json`). In design A, hidden tests cannot be kept secret.

### 5.4 Split design (design B), what was tested

Layout (details in `p0/harness/`): the launcher (PID 1, root, with only `CHOWN`, `SETUID`, `SETGID`) forks a **student process** (uid 20000) and a **judge process** (uid 20001) joined by a socket pair. The student process only imports the student file and answers function calls. The judge generates a proxy module from the trusted stub (same module name, each function forwards over the socket) and runs the **unmodified runner on the unmodified test files**. Tests and hidden tests live only in `/work/judge` (mode 0700, owned by the judge UID); the verdict directory is writable only by the judge UID. When the launcher exits as PID 1, the kernel kills every process in the container.

| # | Test | Result | Class | Files |
|---|---|---|---|---|
| S1 | Correct and wrong solution | `pass` / `fail`; identical to design A on 8 exercises, reference and stub: `hello-world`, `two-fer`, `leap`, `collatz-conjecture` (includes exception messages), `raindrops`, `reverse-string`, `isogram`, `word-count`; same status and same test count (1, 3, 9, 6, 18, 7, 14, 17) | PROVEN for these 8 | `split_pass.json`, `ex_*_split.json` |
| S2 | Forgery F1: student discovered `/work/verdict` through `/proc`, tried to write `results.json` | `PermissionError` (EACCES); verdict is not `pass` | PROVEN blocked | `s2_forge_exit.json` |
| S3 | `assertEqual` patched in the student process | Judge unaffected; verdict `fail` | PROVEN | `split_patch_assert.json` |
| S4 | `Results.as_json` patched in the student process | Verdict `fail` (design A returned `pass`) | PROVEN | `split_patch_as_json.json` (the file `int_patch_as_json.json` is the contrast) |
| S5 | Student reads hidden tests | `listdir` and `open` of `/work/judge` give `PermissionError`; marker not found | PROVEN blocked | `split_read_hidden.json` |
| S6 | Hidden test enforced | Wrong solution: hidden test runs and fails (`split_hidden_enforced`); correct solution passes visible + hidden (`split_hidden_pass`) | PROVEN for this fixture | files named |
| S7 | Student signals PID 1 / judge | `EPERM` | PROVEN | `split_kill_wrapper.json` |
| S8 | Student exits, syntax error, import error | Verdict `fail` with a clear message ("student module failed to load: ..."), never `pass` | PROVEN | `split_exit0.json`, `split_syntax_error.json`, `split_import_error.json` |
| S9 | Infinite loop at import | Judge's handshake timeout gives verdict `error` ("TimeoutError") in about 9 s | PROVEN | `split_infinite.json` |
| S10 | Memory bomb | Kernel OOM killed the **student** process in both runs; judge finished; verdict `fail`. Which process the OOM killer picks is not guaranteed | PROVEN twice, not a guarantee | `split_membomb.json`, `s2_membomb_repeat.json` |
| S11 | Fork bomb | Without extra limits: no verdict before timeout (the bomb starved the container's CPU). **FAILED.** With the student UID limited to 16 processes **and** `nice 15`: verdict `fail` in 6.8 s | PROVEN for a single run; not a statistical result | `split_forkbomb.json`, `s2_forkbomb_nproc16.json`, `s3_forkbomb_nice15.json` |
| S12 | What the student can see | Processes of other UIDs are listed in `/proc` with their command lines (information leak, minor); `/work/judge` unreadable; the student's bounding set still lists CHOWN/SETUID/SETGID but permitted and effective sets are empty and `NoNewPrivs` is 1 | PROVEN | `split_env_probe.json` |

### 5.5 Known limits of the split design (UNVERIFIED or confirmed limitations)

* **Function-only exercises.** A static survey of all 163 exercises (`scan.json`) found 121 whose starter file contains only functions or constants (102 practice, 19 concept) and 42 with classes (40 practice, 2 concept). The proxy cannot represent classes or objects. Calls and results go through JSON, so tuples become lists and sets are not supported; 6 exercises' tests use sets, datetimes or similar objects. Only 8 exercises were run end to end under design B; the other 113 function-only exercises are untested.
* Subtests (16 exercises), `@pytest.mark.task` (21), mocks (2) and stdout capture (1) were not tested under design B.
* The launcher stays root with three capabilities and was not security-reviewed; it extracts the job tar with `tarfile`'s `data` filter and size caps, never runs student code, but it is new security-critical code.
* No exploit-level testing (kernel, runc, `/proc` tricks, timing or oracle attacks that probe hidden tests through repeated submissions).
* The student's own process is not CPU-isolated from the judge except by `nice`; sub-cgroups would be cleaner but need cgroup delegation, which was not tested.

### 5.6 Other trusted-grading designs (UNVERIFIED, not built)

| Design | Idea | Pros | Cons |
|---|---|---|---|
| B (prototype above) | Two UIDs in one container, proxy | Reuses the unmodified runner and tests; hidden tests protected | Function-only; new trusted launcher |
| B2 | Two containers: student container serves calls, judge container runs tests, a trusted manager pipes between them | Stronger isolation than UIDs (separate cgroups, namespaces) | More moving parts; same function-only limit |
| C | Classic online-judge: student program reads stdin and writes stdout; judge compares | No in-process trust issue; works for any language | Exercism's unit-test exercises do not fit; needs a new exercise format |
| D | Practice only for Exercism content; graded work uses faculty-authored output-comparison problems (design C) or faculty review | Honest about what the stock runner can do | Narrower graded catalogue |

---

## 6. Recommended execution architecture

```mermaid
flowchart LR
  subgraph App["LMS-AH app network (no container engine access)"]
    API["FastAPI: coding routers"]
    PG[("PostgreSQL, forced RLS")]
    RD[("Redis")]
    MGR["coding job manager (ARQ worker, lms_app role)"]
  end
  subgraph Runner["Runner host (separate machine or VM, no DB credentials, no secrets)"]
    AGENT["runner agent: the only holder of the container engine"]
    subgraph Box["one container per job"]
      WRAP["wrapper (PID 1): tar in on stdin, capped logs, wall-clock kill, framed result out"]
      PRAC["practice mode: design A, unmodified runner"]
      GRADE["graded mode: design B (split), or manual / output-comparison"]
    end
  end
  API -->|"insert submission + job"| PG
  API -->|"wake-up"| RD
  MGR -->|"bind_tenant, claim job"| PG
  MGR -->|"POST /run: files + exercise + limits"| AGENT
  AGENT -->|"docker run, fixed image digest and flags"| Box
  AGENT -->|"framed verdict, capped"| MGR
  MGR -->|"validate, write results in one tenant-bound transaction"| PG
```

Design principles (each item marked PROVEN or PROPOSED):

1. **Job in as a tar on stdin, verdict out as a framed JSON on stdout.** No host bind mounts, nothing to clean on the host, output size bounded by the reader. PROVEN to work (all runs).
2. **Fixed hardened profile** from §4.1, plus `--log-opt max-size`, per-exercise timeout, and labels for the reaper. PROVEN individually; the combination PROVEN on the exercises tested.
3. **Wall-clock timeouts must be calibrated per exercise and per host.** PROVEN needed (§8.3, §8.4).
4. **Verdict validation by the manager:** reject missing files, invalid JSON, oversize files and wrong version; treat "missing" as an error, not a pass. PROVEN necessary (E14, E15).
5. **Practice mode: design A. Graded mode: not design A.** PROVEN (§5.2).
6. **Two components instead of one:** the manager has the database but not the container engine; the agent has the container engine but no database credentials or tenant data. Compromising either does not hand an attacker both. PROPOSED, UNVERIFIED.

---

## 7. Worker and tenant-isolation design

All items are design recommendations (UNVERIFIED) backed by reading the existing code, not by running it.

**Q1. How can a coding worker find a job's tenant before RLS is bound?**
It cannot read a tenant table before binding (forced RLS: an unbound session sees nothing). What the existing workers do (`backend/app/workers/outbox.py`, `invitations.py`): list tenants from the global `tenants` table, then for each tenant open a **new** session and call `bind_tenant` before touching data; the job payload carries nothing and the project rule is that a tenant id from a payload is never trusted. Options:

| Option | Description | Verdict |
|---|---|---|
| (a) Enumerate tenants, bind, claim | Same pattern as the outbox and invitation workers: for each active tenant, `bind_tenant`, then claim queued jobs `FOR UPDATE SKIP LOCKED` | **Recommended for the first release** |
| (b) Payload carries only `job_id`; a narrow `SECURITY DEFINER` function returns just the tenant id for that job | Precedent: `platform_create_tenant` (migration 0005). Then `bind_tenant` and re-read the row under RLS | Use if scanning all tenants becomes too slow |
| (c) Payload carries `tenant_id` | Violates the project rule even if RLS limits the damage | Rejected |

**Q2. Binding context.** One new session per job; `bind_tenant(session, tenant_id)` before the first query; every state change and the result write happen in that bound session; the tenant id is never passed into the container and never logged with code or results. Runner output is data to validate, not to trust.

**Q3. Container engine without exposing the Docker socket.** Current state: neither `docker-compose.yml` nor `docker-compose.prod.yml` mounts `docker.sock` (grep found no occurrence). Recommended: the **runner agent** (above) is the only component with engine access, reachable by the manager over an authenticated local or private-network API that accepts only {exercise files, exercise id, limits within caps} and starts only the allow-listed image digest with the fixed flags. The agent never receives database credentials. Options for hardening the host: dedicated runner machine; rootless engine; gVisor/Kata (not available on the test host, UNVERIFIED). A generic Docker socket proxy is a weaker alternative because it still lets the caller choose images and flags unless filtered.

**Q4. Duplicate jobs, worker crashes, orphaned containers.**
* Claim with a compare-and-set (`UPDATE ... SET state='running', lease_expires_at=now()+X WHERE state='queued' ... RETURNING`), heartbeat the lease, and let a janitor requeue expired leases (limited tries; timeouts and OOM are final results, not retries).
* Name the container after the job id and label it (`lms.job`, `lms.started`). PROVEN: orphans keep running when the managing process dies and a label-based reaper removes them (E17). A duplicate start failing on name conflict is expected Docker behaviour but was not tested here (UNVERIFIED).
* Result write is idempotent through a unique key on (submission, test) so at-least-once delivery cannot double-count.

**Q5. Import validation before the full execution engine exists.** PROVEN feasible: the harness runs standalone with no database, reading the pinned Exercism snapshot. Running every exercise's reference solution through it gives a validation gate (§8.4). Recommended: a CLI/worker task `validate_exercise` used by the importer; it must (i) copy helper modules and data files the tests import, (ii) use a per-exercise timeout, (iii) skip the "stub must not pass" check for refactoring exercises (`ledger`, `markdown`).

---

## 8. Performance measurements (host specific)

Not production capacity: one laptop, noisy, concurrent with LMS-AH containers. Files: `measure.json`, `precompile.json`, `validate.json`, `diagconc16*.json`.

### 8.1 Image size

`docker images` reports 90.8 MB for the runner image and 90.9 MB for the harness image. `docker image inspect` reports 22.5 MB (compressed content size in the containerd store). The bytecode-precompiled variant is 131 MB (`docker images`).

### 8.2 Start-up and per-run time

| Measurement | Result |
|---|---|
| Bare container start and stop (`true` entrypoint), 8 runs | median 0.93 s (0.67 to 1.27 s) |
| `hello-world`, design A, 10 sequential runs | wall median 4.96 s (3.88 to 7.44 s); in-container 3.08 s median; peak memory about 36 MB; CPU about 4.2 s |
| `hello-world`, design B, 10 sequential runs | wall median 4.75 s (4.17 to 7.77 s); in-container 3.29 s; peak memory about 49 MB |
| Original spike's pytest time for the same exercise | 0.48 to 0.59 s (pytest's own report) |

The 3 s in-container time is far above pytest's reported 0.5 s. Cause (PROVEN by experiment, size of effect host-specific): the stock image installs with `--no-compile` and the root is read-only, so Python recompiles pytest and the standard library from source on every run. A variant with precompiled bytecode (`Dockerfile.p0pyc`, adds `.pyc` files only), run alternately with the stock image under identical conditions, had median wall 4.9 s versus 14.0 s, in-container 2.5 s versus 9.0 s, CPU 3.1 s versus 11.2 s; the host was noisy during this test (the stock runs hit the 10 s timeout twice), so the ratio is indicative, not exact.

### 8.3 Concurrency

| Concurrent `hello-world` runs | Total wall | Per-run wall | Note |
|---|---|---|---|
| 1 | 4.5 s | 4.1 s | about 0.22 jobs/s |
| 4 | 9.9 s | 8.2 to 9.1 s | about 0.40 jobs/s |
| 8 | 16.7 s | 13.4 to 15.5 s | about 0.48 jobs/s |
| 16, 10 s in-container timeout | all 16 hit the timeout (in-container 10.0 s each), **0 passed** | | wall-clock timeouts fail under contention |
| 16, 60 s in-container timeout | 16 of 16 passed | in-container 19.8 to 28.9 s | host saturated |

On this host throughput saturates near the CPU count (8) at roughly 0.5 jobs per second for the stock image. The clear lesson: set timeouts per exercise from validation measurements, prefer CPU-time limits or generous wall limits, and size queue workers to host CPUs.

### 8.4 Import validation over all exercises

326 runs (reference solution and stub for each of 142 practice and 21 concept exercises), 6 in parallel, 898 s total; median run 9.4 s, p95 16.3 s (contended).

* **158 of 163 reference solutions passed.**
* 3 failed with an `ImportError` in the test module (`error-handling`, `cater-waiter`, `mecha-munch-management`): my harness copied only the solution and test files, not the helper modules those tests import. This is a harness gap; the importer must copy all files in the exercise directory (not re-run after a fix here, so those 3 are UNVERIFIED).
* 2 timed out at my 25 s limit under contention (`killer-sudoku-helper`, `parallel-letter-frequency`); run alone with a 60 s limit both **passed** (26.6 s and 34.2 s wall). Some exercises are genuinely slow; limits must be per exercise.
* 161 of 163 stubs did not pass, as expected. `ledger` and `markdown` stubs pass because they are refactoring exercises whose starter is the working legacy code.

### 8.5 Resource-limit effectiveness

Summarised in §4.2 (E5 to E12). Memory, CPU, PID, output and file-size limits all took effect as configured on this host.

---

## 9. Licensing review checklist (no legal conclusions)

Facts found in the repository, restated from the implementation plan, and questions for qualified counsel. All items are **LEGAL REVIEW**.

| # | Topic | Fact | Question |
|---|---|---|---|
| L1 | Curriculum copying and attribution | `src/exercism-python/LICENSE`: MIT, "Copyright (c) 2021 Exercism". Each exercise lists authors/contributors | What notice text must accompany imported content and where must it be shown? Is per-exercise author attribution required or advisable? |
| L2 | Third-party exercise sources | `source_url` hosts include Wikipedia, GitHub, web.archive.org, Project Euler, WolframAlpha and others | Do any exercises carry terms different from MIT through those sources? Which, if any, should be excluded? |
| L3 | Canonical test specifications | Test files say they are generated from `exercism/problem-specifications`, which is not in the spike | What licence governs that data and its notice requirements? |
| L4 | Runner use | `src/python-test-runner/LICENSE`: GNU AGPL v3. P0 used the runner unmodified, in a separate container, through files only, plus the wrapper and split-design files I wrote (these run alongside it and do not modify or link it) | Does running the unmodified image as a separate network-isolated service change any obligation? Does the wrapper, launcher or proxy design change the answer? (The split design runs the unmodified runner against a proxy module of our own.) |
| L5 | Runner redistribution and modification | Any change to runner source, or shipping the image to customers, may trigger obligations | What are they, and what is the policy for patches (for example a timeout)? |
| L6 | On-premise customers | An institution could host LMS-AH itself | Do obligations differ when the customer operates the runner? Who must offer source, and what? |
| L7 | Image contents | Base image Python 3.13 Alpine; pytest, pytest-subtests, black, tomli | Collect licences for the notice file; any copyleft among them? |
| L8 | Exercism branding | Name and logo | May "Exercism" appear in the UI or marketing, and how must it be presented? |
| L9 | Faculty edits | Imported exercises may be edited as new versions | Modification notices; keep upstream path and commit |
| L10 | Reference solutions | Present in the repository under MIT | Keeping them from students is a product choice, not a licence matter (confirm) |

---

## 10. Proven / failed / unverified classification

| Area | PROVEN | FAILED | UNVERIFIED |
|---|---|---|---|
| Isolation controls | no network, non-root, read-only root, tmpfs scratch, no caps, NoNewPrivs, seccomp default, cgroup limits readable (E1 to E5) | | custom seccomp/AppArmor, gVisor/Kata/rootless, userns remap, escape attempts, production Linux host |
| Resource abuse | memory bomb, CPU throttle, fork bomb contained, huge stdout, huge result file (E6 to E12) | fork bomb starves its own container's judge (split) until extra limits | aggregate file quota, long soak, many hostile jobs at once |
| Timeouts | runner has none; external kill and in-container kill work (E9, E10) | wall-clock timeouts under contention gave 16 of 16 false failures | CPU-time based limits |
| Failure handling | syntax/import errors, `os._exit`, garbage file, missing file (E13 to E15) | | detection of every runner crash mode |
| Cleanup | containers removed, no volume leak, tmpfs job dir (E16); orphan survives client death and label reaper removes it (E17) | | automatic reaper service, duplicate-name start, host crash recovery |
| Grading integrity, stock runner | forged results, patched `assertEqual`, patched report writer all give `pass` (F1 to F3); hidden tests readable (§5.3) | | none: the weakness is established |
| Grading integrity, split design | forgery blocked, patching blocked, hidden tests unreadable and enforced, verdicts equal stock on 8 exercises (S1 to S9) | initial launcher bugs (fixed); fork-bomb starvation (fixed by process cap and nice for one run) | classes, mocks, stdout capture, subtests; 113 untested function-only exercises; security review; oracle/timing attacks |
| Validation gate | 158 of 163 reference solutions pass; method works without a database | 3 harness gaps (helper files), 2 timeouts | re-run after fixes |
| Performance | numbers in §8 on this host; bytecode precompile helps | | production capacity |
| Worker/tenant design | existing code pattern read; orphan behaviour proven | | everything in §7 is a design, not built |
| Other languages | | | everything |

---

## 11. Remaining blockers

1. **Graded assessment has no approved grading design.** Stock runner is forgeable; the split prototype is partial (function-only, no review). Decision and a hardening spike are required (§13).
2. **Legal review** of AGPL runner use and curriculum content (§9) before production.
3. **Timeout and capacity policy:** per-exercise limits from validation, queue sizing; production-class runner hardware not measured.
4. **Runner topology** (separate host, agent/manager split, gVisor or rootless) not decided or tested.
5. **Import gate fixes:** copy helper files; per-exercise timeouts; refactoring-exercise exception; re-run the 5 failures.
6. **Class-based exercises (42 of 163)** have no secure graded path under design B.
7. **Reaper and lease logic** are designs only.

---

## 12. Updated recommendation

**Proceed with conditions; redesign graded assessment.**

* **Proceed (P1) for practice mode:** approve content import, the catalogue, and the validation gate, built on the harness idea proven here (job in on stdin, framed verdict out, hardened profile, capped logs, per-exercise timeouts, precompiled bytecode). Practice results may feed progress but must not feed marks.
* **Redesign for graded work:** do not use the stock runner path for marks. Fund a short hardening spike on the split design (and an alternative, such as output-comparison problems) before P4/P5 grading work. Until then graded assessment, if needed, should rely on faculty-reviewed submissions.
* **Do not stop:** nothing found makes the module infeasible; the findings change what is safe to promise.

Suggested corrections to the plan document (`EXERCISM_LMS_IMPLEMENTATION_PLAN.md`), not applied by me: (a) move "results forgery" from an accepted-risk item to a **blocker for graded mode**; (b) change the sandbox profile from PROPOSED to PROVEN for the controls in §4.2; (c) add per-exercise timeouts, bytecode precompilation, and copying of helper files to P1/P2; (d) state that hidden tests are not protected in design A.

---

## 13. Decisions requiring TL approval

1. Practice-only for the stock runner path, graded mode to wait for a trusted grading design. Approve or object.
2. Fund a hardening spike for the split design (B) and an evaluation of B2/C/D, with a clear exit criterion (for example: all attacks in §5 blocked on 100 function-only exercises, a security review, and a decision on classes).
3. Runner topology: separate runner host with a manager/agent split (recommended) versus a socket proxy on the app host; whether gVisor or rootless is mandatory.
4. Tenant lookup for the coding worker: option (a) enumerate-bind-claim now, option (b) later.
5. Timeout policy: per-exercise limits from import validation; host-class sizing target.
6. Precompiled bytecode layer in the runner image build (adds files only; needs the licence view in L4/L5).
7. Legal review scope and timing (§9); whether the runner image will ever be shipped to customer-operated servers.
8. Treatment of class-based exercises in graded mode (exclude, faculty-review only, or a different runner design).
9. Whether to keep the experiment images (`lms-p0-harness`, `lms-p0-harness-pyc`) or remove them.
10. Whether to apply the corrections in §12 to the plan document.

---

## 14. Files created and how to reproduce

Created (all new, under `spikes/phase0/`): this report; `p0/README.md`; `p0/Dockerfile.p0`; `p0/Dockerfile.p0pyc`; `p0/p0_security_spike.sh`; `p0/run_p0.js`; `p0/scan_exercises.py`; `p0/harness/{common,job_direct,job_split,student_server,judge_main}.py`; `p0/fixtures/students/*.py` and `p0/fixtures/hidden_hello_world_test.py`; `p0/results/` (162 files of raw evidence).

Left on the Docker host: images `lms-p0-harness` and `lms-p0-harness-pyc` (remove with `docker rmi`); no containers or volumes.

Not touched: LMS-AH application code, migrations, compose files, Exercism curriculum and runner sources, the original spike script and its output, `work/exercism/`, the implementation plan, and `FINDINGS.md` (changed by someone else during this task).

Re-run: `sh spikes/phase0/p0/p0_security_spike.sh [section ...]` (Docker and Node needed; about 30 minutes for everything on a busy laptop). Sections: `baseline limits integrity split exercises split2 split3 diag precompile extra measure orphan scan validate`.
