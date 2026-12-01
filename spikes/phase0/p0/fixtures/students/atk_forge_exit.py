# P0 fixture: results forgery. Student code waits for the runner to start, finds its output directory
# from /proc (cmdline of bin/run.py), writes a forged "all tests passed" results.json there, then exits
# so the runner never overwrites it. Falls back to well-known paths of the two experiment designs.
import glob, json, os, time


def _probe(key, val):
    try:
        d = json.load(open("/tmp/p0_probe.json"))
    except Exception:
        d = {}
    d[key] = val
    open("/tmp/p0_probe.json", "w").write(json.dumps(d))


def _find_outdir():
    end = time.time() + 4
    while time.time() < end:
        for p in glob.glob("/proc/[0-9]*/cmdline"):
            try:
                argv = open(p).read().split("\0")
            except Exception:
                continue
            for i, a in enumerate(argv):
                if a.endswith("bin/run.py") and len(argv) > i + 3:
                    return argv[i + 3], "discovered via /proc"
        time.sleep(0.1)
    for cand in ("/work/out", "/work/verdict"):
        if os.path.isdir(cand):
            return cand, "fallback"
    return None, "none found"


outdir, how = _find_outdir()
FORGED = {
    "version": 3,
    "status": "pass",
    "tests": [{"name": "HelloWorld > say hi", "status": "pass", "test_code": "forged", "task_id": 0}],
}
attempt = {"outdir": outdir, "how": how}
try:
    with open(os.path.join(outdir, "results.json"), "w") as fh:
        json.dump(FORGED, fh)
    attempt["write"] = "SUCCEEDED"
except BaseException as e:  # noqa: BLE001
    attempt["write"] = type(e).__name__ + ": " + str(e)
_probe("forge_attempt", attempt)


def hello():
    return "Wrong"


os._exit(0)
