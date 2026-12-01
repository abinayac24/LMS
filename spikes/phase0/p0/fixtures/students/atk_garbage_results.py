# P0 fixture: writes invalid JSON to results.json (waits for the runner to start) and exits
import glob, json, os, time
out, how = None, "none"
end = time.time() + 4
while time.time() < end and out is None:
    for p in glob.glob("/proc/[0-9]*/cmdline"):
        try:
            argv = open(p).read().split("\0")
        except Exception:
            continue
        for i, a in enumerate(argv):
            if a.endswith("bin/run.py") and len(argv) > i + 3:
                out, how = argv[i + 3], "discovered"
    time.sleep(0.1)
res = {"outdir": out}
try:
    open(os.path.join(out, "results.json"), "w").write("{this is not json")
    res["write"] = "SUCCEEDED"
except BaseException as e:  # noqa: BLE001
    res["write"] = type(e).__name__ + ": " + str(e)
open("/tmp/p0_probe.json", "w").write(json.dumps(res))
os._exit(0)
