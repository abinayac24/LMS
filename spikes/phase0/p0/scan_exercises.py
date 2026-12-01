"""P0: static survey of Exercism Python exercises (runs inside a container; reads the exercises read-only).

Question: how many exercises could the "split" grading design (function-call proxy) support, and how
many use constructs (classes, mocks, stdout capture) that a proxy cannot represent faithfully?
"""
import ast
import json
import os
import re
import sys

root = sys.argv[1]
out = []
for kind in ("practice", "concept"):
    for slug in sorted(os.listdir(os.path.join(root, kind))):
        d = os.path.join(root, kind, slug)
        try:
            cfg = json.load(open(os.path.join(d, ".meta", "config.json")))
            stub_name = cfg["files"]["solution"][0]
            stub = open(os.path.join(d, stub_name)).read()
            tests = "\n".join(open(os.path.join(d, t)).read() for t in cfg["files"]["test"])
        except Exception as exc:  # noqa: BLE001
            out.append({"slug": slug, "kind": kind, "error": repr(exc)})
            continue
        tree = ast.parse(stub)
        funcs = [n.name for n in tree.body if isinstance(n, ast.FunctionDef)]
        classes = [n.name for n in tree.body if isinstance(n, ast.ClassDef)]
        consts = [t.id for n in tree.body if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name)]
        flags = {
            "uses_mock": bool(re.search(r"\bmock\b|\bpatch\b|MagicMock", tests)),
            "captures_stdout": bool(re.search(r"redirect_stdout|capsys|sys\.stdout|StringIO", tests)),
            "uses_subtests": "subTest" in tests,
            "uses_task_marker": "pytest.mark.task" in tests,
            "tests_call_with_objects": bool(re.search(r"\bset\(|frozenset|\bdatetime\b|\bnamedtuple\b|complex\(", tests)),
        }
        if classes:
            category = "has_class"
        elif funcs or consts:
            category = "functions_only"
        else:
            category = "no_symbols"
        out.append({"slug": slug, "kind": kind, "category": category, "functions": len(funcs), "classes": len(classes), "constants": len(consts), **flags})

summary = {}
for r in out:
    key = (r["kind"], r.get("category", "error"))
    summary[str(key)] = summary.get(str(key), 0) + 1
extra = {k: sum(1 for r in out if r.get(k)) for k in ("uses_mock", "captures_stdout", "uses_subtests", "uses_task_marker", "tests_call_with_objects")}
print(json.dumps({"summary": summary, "flags": extra, "exercises": out}, indent=1))
