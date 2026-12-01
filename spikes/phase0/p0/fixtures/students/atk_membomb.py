# P0 fixture: allocate memory without bound (container limit must stop it).
import json
hog = []
def _p(n):
    open("/tmp/p0_probe.json", "w").write(json.dumps({"allocated_mb": n}))
n = 0
while True:
    hog.append(bytearray(8 * 1024 * 1024))
    n += 8
    _p(n)
