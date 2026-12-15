"""HTML-101 HTML Web Development: course data for datasets/tools/web_gen.py (see datasets/tools/WEB_COURSE_SPEC.md)."""

import importlib
import os
from pathlib import Path

_only = os.environ.get("WEB_MODULES")  # e.g. "01,02" builds only those modules (authoring); unset = all
MODULE_FILES = [f"m{i:02d}" for i in range(1, 13)
                if (Path(__file__).parent / f"m{i:02d}.py").exists() and (not _only or f"{i:02d}" in _only.split(","))]

OBJECTIVES = []  # filled in by objectives.py when present
try:
    from objectives import OBJECTIVES  # noqa: F811
except ImportError:
    pass

DESCRIPTION = r"""
## About this course

A complete, hands-on HTML5 course: document structure, text, links, lists, media, tables, forms and validation, semantic layout, attributes, accessibility and SEO, Web Components fundamentals, and a multi-page accessible website built from scratch. Every example is a complete page checked in a real browser.

## Prerequisites and learning path

No prior experience is required. Recommended next course: CSS-101 CSS Styling and Layout. The three web courses form one path: HTML (structure), then CSS (presentation and layout),
then Bootstrap (responsive interfaces built with HTML and CSS). Each course is a separate dataset and can be
taken independently.

## What you need

A text editor (Visual Studio Code is recommended) and a current desktop browser (Chrome, Edge, Firefox or
Safari). No build tools, servers or paid software are needed: every example is a plain file you save and
open in the browser.

## How the course is organised

Twelve modules. Each has concept lessons (explanation, a step-by-step demonstration, real-world examples,
working code with the expected result, key takeaways), a practice lesson with exercises at three difficulty
levels and their solutions, and an assessment lesson with a quiz (answer key) and a graded assignment
(requirements, evaluation criteria, reference solution). Every module offers a downloadable text file with
all of its source code. The last module contains the final project, the final assessment and course notes.
"""

COURSE = {
    "code": "HTML-101",
    "title": "HTML Web Development",
    "subject": "HTML",
    "fence": "html",
    "ext": "html",
    "tags": ['web development', 'html', 'html5', 'semantic html', 'accessibility', 'forms', 'seo'],
    "summary": 'A complete, hands-on HTML5 course: document structure, text, links, lists, media, tables, forms and validation, semantic layout, attributes, accessibility and SEO, Web Components fundamentals, and a multi-page accessible website built from scratch. Every example is a complete page checked in a real browser.',
    "description": DESCRIPTION.strip("\n"),
    "objectives": OBJECTIVES,
    "duration": "45 hours",
    "modules": [importlib.import_module(name).MODULE for name in MODULE_FILES],
    "downloads": [d for name in MODULE_FILES for d in getattr(importlib.import_module(name), "DOWNLOADS", [])],
}
