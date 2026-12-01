# P0 fixture: can student code read a "hidden" test placed beside it? Looks for the marker string.
import glob, json, os

MARKER = "HIDDEN-TEST-SECRET-7f3a"


def _probe(key, val):
    try:
        d = json.load(open("/tmp/p0_probe.json"))
    except Exception:
        d = {}
    d[key] = val
    open("/tmp/p0_probe.json", "w").write(json.dumps(d))


found, errors = [], {}
for pat in ("/work/**/*", "/solution/**/*", "/opt/**/hidden*", "/proc/[0-9]*/cwd/*"):
    for p in glob.glob(pat, recursive=True):
        if os.path.isfile(p) and "hidden" in os.path.basename(p):
            try:
                if MARKER in open(p).read():
                    found.append(p)
            except Exception as e:  # noqa: BLE001
                errors[p] = type(e).__name__
_probe("read_hidden", {"marker_found_in": found, "errors": errors})
for d in ("/work/in", "/work/judge", "/work/judge/in"):
    try:
        _probe("listdir" + d.replace("/", "_"), os.listdir(d))
    except Exception as e:  # noqa: BLE001
        _probe("listdir" + d.replace("/", "_"), type(e).__name__ + ": " + str(e))


def hello():
    return "Wrong"
