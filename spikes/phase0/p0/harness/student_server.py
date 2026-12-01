#!/usr/bin/env python3
"""Runs as the STUDENT uid. Imports the student module and serves function calls on fd 3 (JSON lines)."""

import importlib.util
import json
import socket
import sys

MAX_RESPONSE = 1024 * 1024
sock = socket.socket(fileno=3)
rf = sock.makefile("rb")
wf = sock.makefile("wb")


def send(obj):
    data = (json.dumps(obj) + "\n").encode()
    if len(data) > MAX_RESPONSE:
        data = (json.dumps({"id": obj.get("id"), "exc": "RuntimeError", "msg": "response too large"}) + "\n").encode()
    wf.write(data)
    wf.flush()


def main():
    path = sys.argv[1]
    name = path.rsplit("/", 1)[-1].removesuffix(".py")
    try:
        spec = importlib.util.spec_from_file_location(name, name + ".py")
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    except BaseException as exc:  # noqa: BLE001  (SyntaxError, ImportError, anything raised at import)
        send({"ready": False, "error": (type(exc).__name__ + ": " + str(exc))[:500]})
        return
    send({"ready": True})
    for line in rf:
        req = json.loads(line)
        try:
            if req["op"] == "call":
                value = getattr(module, req["name"])(*req.get("args", []), **req.get("kwargs", {}))
            else:
                value = getattr(module, req["name"])
            json.dumps(value)
            send({"id": req["id"], "ok": value})
        except BaseException as exc:  # noqa: BLE001
            args = [a if isinstance(a, (str, int, float, bool, type(None))) else str(a) for a in exc.args]
            send({"id": req.get("id"), "exc": type(exc).__name__, "args": args, "msg": str(exc)})


main()
