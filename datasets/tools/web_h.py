"""Shared builders for the web-development courses (HTML-101, CSS-101, BST-101).

Plain data helpers, imported by each course's ``src/mNN.py`` through its ``src/h.py``.
See ``WEB_COURSE_SPEC.md`` for the data format and ``web_gen.py`` / ``web_verify.mjs`` for how it is used.
"""

BS_VERSION = "5.3.9"
BS_CSS = f"https://cdn.jsdelivr.net/npm/bootstrap@{BS_VERSION}/dist/css/bootstrap.min.css"
BS_JS = f"https://cdn.jsdelivr.net/npm/bootstrap@{BS_VERSION}/dist/js/bootstrap.bundle.min.js"
BS_CSS_SRI = "sha384-yEPZ7jP9S0QKiUQ0m3jjsO4ProIW7wvR9gXkI7JOGa2XVsw53Yke2bsdkBbjmmiX"
BS_JS_SRI = "sha384-WyOxWvTyr1QaMPfiPJSv76iReVthorl5uWlFtZPyK0IEB0hGzo9y5Bp9mYanr8Bu"
BS_HEAD = (f'<link href="{BS_CSS}" rel="stylesheet" integrity="{BS_CSS_SRI}" crossorigin="anonymous">')
BS_SCRIPT = (f'<script src="{BS_JS}" integrity="{BS_JS_SRI}" crossorigin="anonymous"></script>')


def C(name, source, output, explain="", file="index.html", extra_files=None, expect=(), also=(), responsive=False, **kw):
    """A runnable browser example.

    source       complete HTML document (or the main file's text)
    output       what the learner sees (a description of the rendered result / console result)
    expect       JS assertions run in the real browser: strings (expression, or a body with ``return``) or
                 {"js": str, "at": "desktop|tablet|mobile", "file": "other.html"}
    also         other HTML files of a multi-page example that must also load without errors
    responsive   True = the page must not scroll horizontally at the mobile width
    """
    d = {"name": name, "source": source, "output": output, "explain": explain, "file": file,
         "expect": list(expect), "also": list(also), "responsive": responsive}
    if extra_files:
        d["extra_files"] = extra_files
    d.update(kw)
    return d


def L(title, minutes, body, code=(), after="", links=(), quiz=None, assignment=None):
    d = {"title": title, "minutes": minutes, "body": body, "code": list(code), "links": list(links)}
    if after:
        d["after"] = after
    if quiz:
        d["quiz"] = quiz
    if assignment:
        d["assignment"] = assignment
    return d


def Q(type, q, answer, explain, options=None, code=None):
    d = {"type": type, "q": q, "answer": answer, "explain": explain}
    if options is not None:
        d["options"] = options
    if code is not None:
        d["code"] = code
    return d


def A(title, brief, requirements, rubric, hints, solution, starter=None):
    assert sum(p for _, p in rubric) == 100, f"rubric of {title} must total 100"
    d = {"title": title, "brief": brief, "requirements": requirements, "rubric": rubric,
         "hints": hints, "solution": solution}
    if starter:
        d["starter"] = starter
    return d


def MOD(title, description, concepts, practice, assessment, concepts_title="Concepts", concepts_desc=""):
    """Standard module shape: Concepts (2-3 lessons), Practice (1), Assessment (1: quiz + assignment)."""
    return {
        "title": title,
        "description": description,
        "sections": [
            {"title": concepts_title, "description": concepts_desc or f"Core ideas of {title.lower()}.",
             "lessons": list(concepts)},
            {"title": "Practice", "description": "Graded exercises at three difficulty levels, with solutions.",
             "lessons": [practice]},
            {"title": "Assessment", "description": "Knowledge check, graded assignment, solution and evaluation criteria.",
             "lessons": [assessment]},
        ],
    }


def page(title, body, head="", lang="en", bs=False, script=""):
    """Small helper that wraps ``body`` in a complete, valid HTML5 document."""
    extra = (BS_HEAD + "\n  ") if bs else ""
    js = (BS_SCRIPT + "\n") if bs else ""
    return (f'<!DOCTYPE html>\n<html lang="{lang}">\n<head>\n  <meta charset="utf-8">\n'
            f'  <meta name="viewport" content="width=device-width, initial-scale=1">\n'
            f'  <title>{title}</title>\n  {extra}{head}\n</head>\n<body>\n{body}\n{js}{script}</body>\n</html>\n')
