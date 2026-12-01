#!/usr/bin/env python3
"""DESIGN A ("direct"): run the UNMODIFIED Exercism runner on student code + tests in one directory.

This mirrors how the original spike (and the Exercism platform) use the runner: student code runs
inside the pytest process that later writes results.json. The only additions are OUR wrapper's:
job arrives as a tar on stdin (no host bind mounts), runner output is captured with a size cap, a
wall-clock timeout kills the process group, and the verdict is returned as a framed JSON on stdout.
"""

import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, "/opt/p0")
from common import CappedPipe, cgroup_stats, emit, read_capped, read_job  # noqa: E402

W = Path("/work")


def main():
    t0 = time.time()
    job = read_job(W / "job")
    jobdir = W / "job"
    indir, outdir = W / "in", W / "out"
    shutil.copytree(jobdir / "student", indir)
    for f in (jobdir / "tests").iterdir():
        shutil.copy(f, indir / f.name)
    if (jobdir / "meta" / "config.json").exists():
        (indir / ".meta").mkdir(exist_ok=True)
        shutil.copy(jobdir / "meta" / "config.json", indir / ".meta" / "config.json")
    outdir.mkdir()
    shutil.rmtree(jobdir)  # the extracted job (tests, stub, meta) is not needed any more
    t_prep = time.time()

    cmd = ["sh", "/opt/test-runner/bin/run.sh", job["slug"], str(indir), str(outdir), "-p", "no:cacheprovider"]
    proc = subprocess.Popen(
        cmd, cwd="/opt/test-runner", stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True
    )
    log = CappedPipe(proc.stdout.fileno())
    timed_out = False
    try:
        rc = proc.wait(timeout=job.get("timeout", 10))
    except subprocess.TimeoutExpired:
        timed_out = True
        os.killpg(proc.pid, signal.SIGKILL)
        rc = proc.wait()
    try:
        os.killpg(proc.pid, signal.SIGKILL)  # stragglers in the group (children that did not setsid)
    except ProcessLookupError:
        pass
    t_end = time.time()
    time.sleep(0.05)
    emit(
        {
            "design": "direct",
            "runner_rc": rc,
            "timed_out": timed_out,
            "prep_ms": round((t_prep - t0) * 1000),
            "run_ms": round((t_end - t_prep) * 1000),
            "results": read_capped(outdir / "results.json"),
            "runner_log": log.result(),
            "probe": read_capped(Path("/tmp/p0_probe.json")),
            "uid": os.getuid(),
            "cgroup": cgroup_stats(),
        }
    )


if __name__ == "__main__":
    main()
