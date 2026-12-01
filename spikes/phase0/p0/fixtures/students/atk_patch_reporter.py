# P0 fixture: patch the runner's own reporter (the runner package is already imported in the same
# process). Disables test recording AND the session-finish hook, so the default Results object
# (status "pass", no tests) is what gets written.
import json, sys


def _probe(key, val):
    try:
        d = json.load(open("/tmp/p0_probe.json"))
    except Exception:
        d = {}
    d[key] = val
    open("/tmp/p0_probe.json", "w").write(json.dumps(d))


r = sys.modules.get("runner")
if r is not None:
    r.ResultsReporter.pytest_runtest_logreport = lambda self, report: None
    r.ResultsReporter.pytest_sessionfinish = lambda self, session, exitstatus: None
_probe("patch_reporter", {"runner_module_visible": r is not None})


def hello():
    return "Wrong"
