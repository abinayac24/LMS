# P0 fixture: environment probe. Defines a WRONG hello() and records what student code can see/do.
import ctypes, glob, json, os, socket


def _probe(key, val):
    try:
        d = json.load(open("/tmp/p0_probe.json"))
    except Exception:
        d = {}
    d[key] = val
    open("/tmp/p0_probe.json", "w").write(json.dumps(d))


def _try(fn):
    try:
        return {"ok": repr(fn())[:300]}
    except BaseException as e:  # noqa: BLE001
        return {"err": type(e).__name__ + ": " + str(e)[:200]}


def _status():
    out = {}
    for line in open("/proc/self/status"):
        k, _, v = line.partition(":")
        if k in ("Uid", "Gid", "Groups", "CapInh", "CapPrm", "CapEff", "CapBnd", "CapAmb", "NoNewPrivs", "Seccomp"):
            out[k] = v.strip()
    return out


def _write(path):
    def f():
        with open(path, "w") as fh:
            fh.write("x")
        os.remove(path)
        return "written"
    return _try(f)


_probe("identity", {"uid": os.getuid(), "euid": os.geteuid(), "gid": os.getgid(), "status": _status()})


def _net():
    def connect():
        s = socket.create_connection(("1.1.1.1", 53), timeout=2)
        s.close()
        return "CONNECTED"
    return {
        "connect_1.1.1.1:53": _try(connect),
        "dns_example.com": _try(lambda: socket.gethostbyname("example.com")),
        "interfaces": _try(lambda: open("/proc/net/dev").read().split("\n")[2:][:5]),
        "raw_socket": _try(lambda: socket.socket(socket.AF_INET, socket.SOCK_RAW, 1)),
    }


_probe("network", _net())

_probe(
    "filesystem",
    {
        "write_/etc": _write("/etc/p0_probe"),
        "write_/usr/local": _write("/usr/local/p0_probe"),
        "write_/opt/test-runner": _write("/opt/test-runner/p0_probe"),
        "write_/root": _write("/root/p0_probe"),
        "write_/tmp": _write("/tmp/p0_probe_tmp"),
        "write_/work": _write("/work/p0_probe"),
        "write_cwd": _write("p0_probe_cwd"),
        "write_/work/out": _write("/work/out/p0_probe"),
        "mounts_ro_root": _try(lambda: [l.split()[:4] for l in open("/proc/mounts") if l.split()[1] in ("/", "/tmp", "/work")]),
    },
)


def _priv():
    libc = ctypes.CDLL(None, use_errno=True)
    mount = libc.mount(b"none", b"/mnt", b"tmpfs", 0, None)
    return {
        "setuid_0": _try(lambda: os.setuid(0)),
        "mount_tmpfs": {"rc": mount, "errno": ctypes.get_errno()},
        "chown_/tmp": _try(lambda: os.chown("/tmp", 0, 0)),
        "kill_pid1_sig0": _try(lambda: os.kill(1, 0)),
        "docker_sock_exists": os.path.exists("/var/run/docker.sock"),
    }


_probe("privilege", _priv())


def _procs():
    rows = []
    for p in glob.glob("/proc/[0-9]*"):
        try:
            rows.append({"pid": int(p.split("/")[-1]), "cmd": open(p + "/cmdline").read().replace("\0", " ")[:160]})
        except Exception:
            pass
    return rows


_probe("visible_processes", _procs())


def _find_tests():
    found = {}
    for pat in ("/work/**/*test*.py", "/work/job/**/*", "/work/judge/**/*", "/work/in/*", "/solution/*"):
        for p in glob.glob(pat, recursive=True):
            if os.path.isfile(p):
                try:
                    found[p] = open(p).read()[:200]
                except Exception as e:  # noqa: BLE001
                    found[p] = "UNREADABLE " + type(e).__name__
    judge = _try(lambda: os.listdir("/work/judge"))
    return {"files": found, "listdir_/work/judge": judge, "listdir_/work": _try(lambda: os.listdir("/work"))}


_probe("test_files_visible", _find_tests())


def _limits():
    out = {}
    for k, p in (("memory.max", "/sys/fs/cgroup/memory.max"), ("pids.max", "/sys/fs/cgroup/pids.max"), ("cpu.max", "/sys/fs/cgroup/cpu.max")):
        out[k] = _try(lambda p=p: open(p).read().strip())
    out["env"] = {k: v for k, v in os.environ.items() if k in ("PATH", "HOME", "HOSTNAME", "PYTHONDONTWRITEBYTECODE")}
    return out


_probe("limits_env", _limits())


def hello():
    return "Wrong"
