"""P0 spike helpers shared by job_direct.py and job_split.py (runs INSIDE the experiment container).

Not LMS-AH application code. Nothing here modifies the Exercism runner.
"""

import io
import json
import os
import sys
import tarfile
import threading

MARK_B = "\n@@P0-FRAME-BEGIN@@\n"
MARK_E = "\n@@P0-FRAME-END@@\n"
MAX_TAR = 8 * 1024 * 1024
LOG_CAP = 64 * 1024
RESULT_CAP = 1024 * 1024


def read_job(dest):
    """Read a tar job from stdin and extract it (regular files and directories only)."""
    data = sys.stdin.buffer.read(MAX_TAR + 1)
    if len(data) > MAX_TAR:
        raise SystemExit("job too large")
    with tarfile.open(fileobj=io.BytesIO(data)) as tf:
        total = 0
        for member in tf:
            if not (member.isfile() or member.isdir()):
                raise SystemExit("unsupported tar member: " + member.name)
            total += member.size
        if total > MAX_TAR:
            raise SystemExit("job too large")
        tf.extractall(str(dest), filter="data")
    with open(os.path.join(str(dest), "job.json")) as fh:
        return json.load(fh)


def emit(obj):
    sys.stdout.write(MARK_B + json.dumps(obj) + MARK_E)
    sys.stdout.flush()


def read_capped(path, cap=RESULT_CAP):
    try:
        size = os.path.getsize(path)
        with open(path, "rb") as fh:
            raw = fh.read(cap)
        return {"present": True, "size": size, "truncated": size > cap, "text": raw.decode("utf-8", "replace")}
    except FileNotFoundError:
        return {"present": False}
    except OSError as exc:
        return {"present": False, "error": repr(exc)}


def cgroup_stats():
    out = {}
    for key, path in (
        ("memory_peak_bytes", "/sys/fs/cgroup/memory.peak"),
        ("memory_max", "/sys/fs/cgroup/memory.max"),
        ("pids_max", "/sys/fs/cgroup/pids.max"),
        ("cpu_max", "/sys/fs/cgroup/cpu.max"),
    ):
        try:
            out[key] = open(path).read().strip()
        except OSError:
            pass
    try:
        for line in open("/sys/fs/cgroup/cpu.stat"):
            name, _, value = line.partition(" ")
            if name in ("usage_usec", "user_usec", "system_usec", "nr_throttled", "throttled_usec"):
                out[name] = int(value)
    except OSError:
        pass
    try:
        for line in open("/sys/fs/cgroup/memory.events"):
            name, _, value = line.partition(" ")
            out["memevents_" + name] = int(value)
    except OSError:
        pass
    return out


class CappedPipe:
    """Drain a pipe fd in a thread, keeping at most ``cap`` bytes and counting the rest."""

    def __init__(self, fd, cap=LOG_CAP):
        self.fd, self.cap, self.buf, self.total = fd, cap, bytearray(), 0
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _run(self):
        while True:
            try:
                chunk = os.read(self.fd, 65536)
            except OSError:
                return
            if not chunk:
                return
            self.total += len(chunk)
            if len(self.buf) < self.cap:
                self.buf += chunk[: self.cap - len(self.buf)]

    def result(self):
        return {"bytes_total": self.total, "head": bytes(self.buf).decode("utf-8", "replace")}
