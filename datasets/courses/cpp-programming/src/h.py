"""Small helpers that keep the module files readable. Plain data only."""


def L(title, minutes, body, code=None, after=None, quiz=None, assignment=None, links=None):
    lesson = {"title": title, "minutes": minutes, "body": body}
    if code:
        lesson["code"] = code
    if after:
        lesson["after"] = after
    if quiz:
        lesson["quiz"] = quiz
    if assignment:
        lesson["assignment"] = assignment
    if links:
        lesson["links"] = links
    return lesson


def C(name, source, output, explain=None, **extra):
    code = {"name": name, "source": source, "output": output}
    if explain:
        code["explain"] = explain
    code.update(extra)
    return code


def Q(kind, q, answer, explain, options=None, code=None):
    item = {"type": kind, "q": q, "answer": answer, "explain": explain}
    if options is not None:
        item["options"] = options
    if code is not None:
        item["code"] = code
    return item


def A(title, brief, requirements, rubric, hints, solution, starter=None):
    a = {"title": title, "brief": brief, "requirements": requirements, "rubric": rubric,
         "hints": hints, "solution": solution}
    if starter:
        a["starter"] = starter
    total = sum(p for _, p in rubric)
    if total != 100:
        raise SystemExit(f"rubric of '{title}' totals {total}, not 100")
    return a


def M(title, description, concepts, practice, assessment, concepts_title="Concepts",
      concepts_desc="Core ideas of this module with runnable examples."):
    return {"title": title, "description": description, "sections": [
        {"title": concepts_title, "description": concepts_desc, "lessons": concepts},
        {"title": "Practice", "description": "Graded exercises, a debugging task and a real-world scenario.",
         "lessons": practice},
        {"title": "Assessment", "description": "Quiz with answer key and a graded assignment.",
         "lessons": assessment},
    ]}
