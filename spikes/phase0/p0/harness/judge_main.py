#!/usr/bin/env python3
"""Runs as the JUDGE uid. Never imports student code. Generates a proxy module from the trusted STUB
(function names and constants), then runs the UNMODIFIED Exercism runner against the unmodified tests;
calls made by the tests are forwarded to the student process over fd 3."""

import ast
import json
import socket
import subprocess
import sys
from pathlib import Path

JUDGE = Path("/work/judge")
meta = json.loads((JUDGE / "meta.json").read_text())
module_file = meta["module"]
call_timeout = float(meta.get("call_timeout", 5))

PROXY = '''\
import builtins, json, socket
_MAX = 1024 * 1024
import os
try:
    _s = socket.socket(fileno=3)
except OSError as _e:
    _fds = {}
    for _n in os.listdir('/proc/self/fd'):
        try:
            _fds[_n] = os.readlink('/proc/self/fd/' + _n)
        except OSError:
            pass
    raise RuntimeError('fd 3 is not a socket: %%r fds=%%r' %% (_e, _fds))
_s.settimeout(%(call_timeout)r)
_rf = _s.makefile("rb")
_wf = _s.makefile("wb")
_dead = None
_n = 0

def _rpc(req):
    global _dead, _n
    if _dead:
        raise TimeoutError(_dead)
    _n += 1
    req["id"] = _n
    try:
        _wf.write((json.dumps(req) + "\\n").encode()); _wf.flush()
        line = _rf.readline(_MAX + 1)
    except (OSError, ValueError, TypeError) as exc:
        _dead = "student process unavailable: %%s" %% type(exc).__name__
        raise TimeoutError(_dead)
    if not line or len(line) > _MAX:
        _dead = "student process closed or sent an oversized reply"
        raise RuntimeError(_dead)
    return json.loads(line)

_first = _rf.readline(_MAX + 1)
_ready = json.loads(_first) if _first else {"ready": False, "error": "no handshake"}
if not _ready.get("ready"):
    _dead = "student module failed to load: " + str(_ready.get("error"))

def _unwrap(resp):
    if "exc" in resp:
        cls = getattr(builtins, resp["exc"], None)
        if isinstance(cls, type) and issubclass(cls, Exception):
            try:
                raise cls(*resp.get("args", []))
            except TypeError:
                raise RuntimeError(resp.get("msg", ""))
        raise RuntimeError(resp["exc"] + ": " + resp.get("msg", ""))
    return resp["ok"]

def _call(name, args, kwargs):
    return _unwrap(_rpc({"op": "call", "name": name, "args": list(args), "kwargs": kwargs}))
'''

tree = ast.parse((JUDGE / "stub" / module_file).read_text())
lines, unsupported = [], []
for node in tree.body:
    if isinstance(node, ast.FunctionDef):
        lines.append(f"def {node.name}(*a, **k):\n    return _call({node.name!r}, a, k)\n")
    elif isinstance(node, ast.Assign):
        for target in node.targets:
            if isinstance(target, ast.Name):
                lines.append(
                    f"try:\n    {target.id} = _unwrap(_rpc({{'op': 'get', 'name': {target.id!r}}}))\nexcept Exception:\n    {target.id} = None\n"
                )
    elif isinstance(node, ast.ClassDef):
        unsupported.append(node.name)
        lines.append(
            f"class {node.name}:\n    def __init__(self, *a, **k):\n        raise NotImplementedError('class proxying is not supported')\n"
        )

(JUDGE / "in" / module_file).write_text(PROXY % {"call_timeout": call_timeout} + "\n" + "\n".join(lines))

proc = subprocess.run(
    [
        "sh",
        "/opt/test-runner/bin/run.sh",
        meta["slug"],
        str(JUDGE / "in"),
        "/work/verdict",
        "-p",
        "no:cacheprovider",
    ],
    cwd="/opt/test-runner",
    pass_fds=(3,),
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
)
sys.stdout.write("judge: runner rc=%s unsupported_classes=%s\n" % (proc.returncode, unsupported))
sys.stdout.write(proc.stdout.decode("utf-8", "replace")[:20000])
sys.exit(0)
