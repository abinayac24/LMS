"""Small helpers so the module files stay readable. Plain data only (see datasets/tools/COURSE_SPEC.md)."""


def C(name, source, output=None, explain="", **kw):
    """One example program. `output` is the exact expected stdout; kw: stdin, args, check, norun, file."""
    d = {"name": name, "source": source.strip("\n"), "explain": explain.strip("\n")}
    if output is not None:
        d["output"] = output.strip("\n")
    d.update(kw)
    return d


def Q(qtype, q, answer, explain, options=None, code=None):
    d = {"type": qtype, "q": q.strip(), "answer": answer, "explain": explain.strip()}
    if options is not None:
        d["options"] = options
    if code is not None:
        d["code"] = code.strip("\n")
    return d


def L(title, minutes, body, code=None, after=None, links=None, quiz=None, assignment=None):
    d = {"title": title, "minutes": minutes, "body": body.strip("\n")}
    if code:
        d["code"] = code
    if after:
        d["after"] = after.strip("\n")
    if links:
        d["links"] = links
    if quiz:
        d["quiz"] = quiz
    if assignment:
        d["assignment"] = assignment
    return d


def S(title, description, lessons):
    return {"title": title, "description": description, "lessons": lessons}


def M(title, description, sections):
    return {"title": title, "description": description, "sections": sections}
