#!/usr/bin/env python3
"""DESIGN B ("split"): student code and the verdict-producing runner live in DIFFERENT PROCESSES with
DIFFERENT UIDs. Experimental. Runs as the container's PID 1 with only CHOWN/SETUID/SETGID.

* student process (uid 20000): loads the student module and answers function calls over a socket.
* judge process   (uid 20001): runs the UNMODIFIED Exercism runner against the unmodified tests and a
  generated proxy module (same name as the student module) that forwards calls to the student process.
* launcher (this file, uid 0, no DAC_OVERRIDE): lays out files, forks both, waits, reads the verdict.
  It never imports or executes student code. When it exits, PID 1 dies and the kernel kills everything.

Hidden tests live only under /work/judge (mode 0700, owner judge): the student uid cannot read them.
"""

import json
import os
import shutil
import socket
import sys
import time
from pathlib import Path

sys.path.insert(0, "/opt/p0")
from common import CappedPipe, cgroup_stats, emit, read_capped, read_job  # noqa: E402

W = Path("/work")
STUDENT_UID = STUDENT_GID = 20000
JUDGE_UID = JUDGE_GID = 20001


def chown_tree(path, uid, gid):
    # children first, the top directory LAST: once it is owned by `uid` with mode 0700, root (which has
    # no CAP_DAC_OVERRIDE here) could no longer list it
    for root, dirs, files in os.walk(path):
        for name in dirs + files:
            os.chown(os.path.join(root, name), uid, gid)
    os.chown(path, uid, gid)


def spawn(argv, uid, gid, sock, cwd, out_fd, extra_env=None, nproc=None, nice=None):
    pid = os.fork()
    if pid:
        return pid
    try:
        os.dup2(out_fd, 1)
        os.dup2(out_fd, 2)
        os.dup2(sock.fileno(), 3)
        os.set_inheritable(3, True)  # dup2(3, 3) is a no-op that would leave the fd close-on-exec
        os.closerange(4, 1024)
        if nproc:
            import resource

            resource.setrlimit(resource.RLIMIT_NPROC, (nproc, nproc))  # per-uid cap: a fork bomb cannot eat the judge's PIDs
        if nice:
            os.nice(nice)  # lowering priority needs no privilege; raising it back needs CAP_SYS_NICE (dropped)
        os.setgroups([])
        os.setgid(gid)
        os.setuid(uid)  # drops all capabilities (non-root uid)
        os.chdir(cwd)
        env = {"PATH": os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin"), "PYTHONDONTWRITEBYTECODE": "1"}
        env.update(extra_env or {})
        os.execve("/usr/local/bin/python3", ["python3"] + argv, env)
    except BaseException as exc:  # noqa: BLE001
        sys.stderr.write("spawn failed: %r\n" % (exc,))
    finally:
        os._exit(127)


def main():
    t0 = time.time()
    job = read_job(W / "job")
    jobdir = W / "job"
    student_dir, judge_dir, verdict_dir = W / "student", W / "judge", W / "verdict"

    shutil.copytree(jobdir / "student", student_dir)
    chown_tree(student_dir, STUDENT_UID, STUDENT_GID)

    (judge_dir / "in").mkdir(parents=True)
    for f in (jobdir / "tests").iterdir():
        shutil.copy(f, judge_dir / "in" / f.name)
    if (jobdir / "meta" / "config.json").exists():
        (judge_dir / "in" / ".meta").mkdir()
        shutil.copy(jobdir / "meta" / "config.json", judge_dir / "in" / ".meta" / "config.json")
    shutil.copytree(jobdir / "stub", judge_dir / "stub")
    (judge_dir / "meta.json").write_text(json.dumps(job))
    os.chmod(judge_dir, 0o700)  # chmod BEFORE chown: root has no CAP_FOWNER once it no longer owns the dir
    chown_tree(judge_dir, JUDGE_UID, JUDGE_GID)

    verdict_dir.mkdir()
    os.chmod(verdict_dir, 0o750)  # root (gid 0) can read the verdict, the student uid cannot
    os.chown(verdict_dir, JUDGE_UID, 0)

    shutil.rmtree(jobdir)  # trusted tests must not remain readable by the student uid

    a, b = socket.socketpair()
    s_r, s_w = os.pipe()
    j_r, j_w = os.pipe()
    t_ready = time.time()
    student_pid = spawn(["/opt/p0/student_server.py", job["module"]], STUDENT_UID, STUDENT_GID, b, str(student_dir), s_w, nproc=job.get("student_nproc"), nice=job.get("student_nice"))
    judge_pid = spawn(
        ["/opt/p0/judge_main.py"], JUDGE_UID, JUDGE_GID, a, "/opt/test-runner", j_w
    )
    a.close()
    b.close()
    os.close(s_w)
    os.close(j_w)
    s_log, j_log = CappedPipe(s_r), CappedPipe(j_r)

    deadline = time.time() + job.get("timeout", 10)
    timed_out, judge_status = False, None
    while True:
        done, status = os.waitpid(judge_pid, os.WNOHANG)
        if done:
            judge_status = status
            break
        if time.time() > deadline:
            timed_out = True
            break
        time.sleep(0.02)
    t_end = time.time()
    time.sleep(0.05)
    emit(
        {
            "design": "split",
            "judge_wait_status": judge_status,
            "timed_out": timed_out,
            "layout_ms": round((t_ready - t0) * 1000),
            "run_ms": round((t_end - t_ready) * 1000),
            "results": read_capped(verdict_dir / "results.json"),
            "judge_log": j_log.result(),
            "student_log": s_log.result(),
            "probe": read_capped(Path("/tmp/p0_probe.json")),
            "cgroup": cgroup_stats(),
            "student_pid_alive": _alive(student_pid),
        }
    )
    os._exit(0)


def _alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


if __name__ == "__main__":
    main()
