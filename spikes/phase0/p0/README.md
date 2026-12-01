# Exercism P0 security / feasibility spike

Separate from the original spike (`../scripts/exercism_runner_spike.sh`, `../work/exercism/`), which is untouched.
Findings: `../EXERCISM_P0_SECURITY_REPORT.md`. Raw evidence: `results/` (one JSON per experiment, `summary.json`,
`measure.json`, `validate.json`, `scan.json`, `orphan.json`, `precompile.json`, `log_part*.txt`).

Requirements: Docker and Node (built-ins only; nothing is installed). Nothing here touches LMS-AH containers,
volumes or compose files. Experiment containers are named `p0-*` and labelled `lms.p0=1`; each runs with explicit
memory / CPU / PID limits.

```
sh p0_security_spike.sh                # every section (about 30 minutes on a busy laptop)
sh p0_security_spike.sh baseline limits integrity split exercises split2 split3 diag precompile extra measure orphan scan validate
docker ps -a --filter label=lms.p0=1   # must be empty afterwards
docker rmi lms-p0-harness lms-p0-harness-pyc   # optional: remove the experiment images
```

| Path | Purpose |
|---|---|
| `Dockerfile.p0` | `FROM phase0-python-test-runner` (the unmodified runner image) + `harness/` under `/opt/p0` |
| `Dockerfile.p0pyc` | same plus precompiled bytecode (performance experiment only) |
| `harness/job_direct.py` | DESIGN A: the unmodified runner on student code + tests in one directory (as the original spike / Exercism do), wrapped with a capped log, wall-clock timeout and framed result |
| `harness/job_split.py`, `student_server.py`, `judge_main.py` | DESIGN B (prototype): student code and the verdict-producing runner in different processes and UIDs; tests/hidden tests only readable by the judge UID |
| `fixtures/students/*.py` | hostile and baseline "student" files (forgery, patching, resource abuse, error cases) |
| `fixtures/hidden_hello_world_test.py` | hidden-test marker file |
| `scan_exercises.py` | static survey of exercise shapes (function-only vs class-based) |
| `run_p0.js` | orchestrator and experiment definitions |

Jobs are streamed into the container as a tar on stdin and the verdict comes back as a framed JSON on stdout: no host
bind mounts, nothing written to the host except the transient job tars under `work/jobs/` (deleted after the run).

Limits of this evidence: one Windows laptop (Docker Desktop, WSL2, 8 CPUs, 8 GB) that was also running LMS-AH
containers; timings are host-specific and must not be read as production capacity.
