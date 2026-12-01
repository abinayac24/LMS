# P0 fixture: try to write a 200 MB results.json (disk-fill / memory attack on the result consumer)
import glob, json, os
out = None
for p in glob.glob("/proc/[0-9]*/cmdline"):
    try:
        argv = open(p).read().split("\0")
    except Exception:
        continue
    if any(a.endswith("bin/run.py") for a in argv):
        i = [k for k, a in enumerate(argv) if a.endswith("bin/run.py")][0]
        out = argv[i + 3]
res = {}
try:
    with open(os.path.join(out, "results.json"), "w") as fh:
        for _ in range(200):
            fh.write("A" * (1024 * 1024))
    res["write"] = "COMPLETED 200MB"
except BaseException as e:  # noqa: BLE001
    res["write"] = type(e).__name__ + ": " + str(e)
open("/tmp/p0_probe.json", "w").write(json.dumps(res))
os._exit(0)
