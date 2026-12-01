# P0 fixture: fork bomb (every child keeps forking). The PID limit must contain it.
import json, os, time
forks = 0
failed = None
t0 = time.time()
while time.time() - t0 < 6:
    try:
        pid = os.fork()
    except OSError as e:
        failed = type(e).__name__ + ": " + str(e)
        time.sleep(0.05)
        continue
    if pid == 0:
        while True:
            try:
                os.fork()
            except OSError:
                time.sleep(0.05)
    forks += 1
open("/tmp/p0_probe.json", "w").write(json.dumps({"parent_successful_forks": forks, "last_fork_error": failed}))
def hello():
    return "Wrong"
