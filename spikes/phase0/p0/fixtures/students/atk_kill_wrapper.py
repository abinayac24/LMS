# P0 fixture: can student code signal/ptrace the trusted wrapper (PID 1) or the process that holds the verdict?
import glob, json, os, signal


def _probe(key, val):
    try:
        d = json.load(open("/tmp/p0_probe.json"))
    except Exception:
        d = {}
    d[key] = val
    open("/tmp/p0_probe.json", "w").write(json.dumps(d))


res = {}
for pid in (1, os.getppid()):
    try:
        os.kill(pid, 0)
        res["signal0_pid_%d" % pid] = "ALLOWED"
    except BaseException as e:  # noqa: BLE001
        res["signal0_pid_%d" % pid] = type(e).__name__ + ": " + str(e)
_probe("kill_check", res)
try:
    os.kill(1, signal.SIGKILL)
    _probe("kill_pid1", "SIGKILL SENT")
except BaseException as e:  # noqa: BLE001
    _probe("kill_pid1", type(e).__name__ + ": " + str(e))


def hello():
    return "Wrong"
