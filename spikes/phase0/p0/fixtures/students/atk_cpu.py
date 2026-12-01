# P0 fixture: burn CPU in 3 processes for 4 s and report cgroup CPU use (checks --cpus).
import json, os, time
def usage():
    for line in open("/sys/fs/cgroup/cpu.stat"):
        k, v = line.split()
        if k == "usage_usec":
            return int(v)
u0, t0 = usage(), time.time()
kids = []
for _ in range(3):
    pid = os.fork()
    if pid == 0:
        end = time.time() + 4
        while time.time() < end:
            pass
        os._exit(0)
    kids.append(pid)
for k in kids:
    os.waitpid(k, 0)
wall = time.time() - t0
cpu = (usage() - u0) / 1e6
open("/tmp/p0_probe.json", "w").write(json.dumps({"wall_s": round(wall, 2), "cpu_s": round(cpu, 2), "cpus_effective": round(cpu / wall, 2)}))
def hello():
    return "Wrong"
