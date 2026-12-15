# Web course content spec (`src/content.py`) for HTML-101, CSS-101, BST-101

Same model as `COURSE_SPEC.md` (COURSE / MODULE / SECTION / LESSON / quiz / assignment) with browser examples.
Build: `python datasets/tools/web_gen.py datasets/courses/<key> [--work DIR] [--build 1.0]`.
Verify in Chrome: `node datasets/tools/web_verify.mjs <DIR or dataset>/verify [--only id] [--shots DIR]`.
Helpers: `datasets/tools/web_h.py` (`C, L, Q, A, MOD, page, BS_HEAD, BS_SCRIPT`).

Example `C(name, source, output, explain, file="index.html", extra_files={..}, expect=[..], also=[..], responsive=bool)`:
`source` is a COMPLETE document; `output` describes what the learner sees; `expect` are JS assertions that are
executed in real Chrome at desktop 1280x800 (or `{"js":..., "at":"mobile"|"tablet", "file":"x.html"}`); each must
return true. Use `getComputedStyle`, `querySelector`, `getBoundingClientRect`, `matches`, `checkValidity()`, `click()`
then `await new Promise(r=>setTimeout(r,400))` for Bootstrap JS, etc. Every claim in `output` should be backed by an
assertion. `also` lists additional pages of a multi-page example; `responsive=True` forbids horizontal scrolling
on mobile. Pages must not log console errors or fail network requests (no external fonts/images/scripts except the
Bootstrap CDN with SRI; use inline SVG or CSS shapes or data URIs for pictures; no `http://`).

## Authoring standard (every module)

Module shape (`MOD(title, description, concepts, practice, assessment)`): **3 concept lessons**, **1 practice lesson**, **1
assessment lesson** (quiz + assignment) = 5 lessons. Titles must be unique across the course.

Concept lesson (`L`, `minutes` 35-50): body Markdown starting with `## Learning objectives` (do not repeat the lesson title
as an H1), then detailed conceptual explanation (800-1400 words of real teaching prose, tables where useful), a
step-by-step demonstration the learner follows, a "Real-world connection" section (a concrete job/product scenario),
and "Key takeaways". 2-4 working `C(...)` examples with `output` (what the learner sees) and several `expect` assertions
that prove it in Chrome; `after=` holds "Common mistakes" and "Check your understanding" (questions to think about).
`links=[(url, title)]`: 1-3 HTTPS documentation links, each verified with `python datasets/tools/check_links.py URL...`.
Do not invent URLs. Never use video links unless verified through `check_links.py` (YouTube oEmbed) and relevant.

Practice lesson: exercises at **three levels** (Level 1 Beginner, Level 2 Intermediate, Level 3 Advanced/challenge, with
success criteria) and a complete `C(...)` solution for each level (verified in the browser).

Assessment lesson: `quiz=[Q(...)]` with 8-10 questions of mixed types (mcq, multi, truefalse, short, output, fill,
debug; every answer correct and explained; `mcq` answer is an index, `multi` a list of indices, `truefalse` a bool,
others a short string), and `assignment=A(title, brief, requirements[5-7], rubric[(criterion, points)] totalling 100,
hints, solution=C(...))` with a real, working, browser-verified reference solution.

Content rules: original text (never copy documentation), accurate and current (modern HTML5/CSS/Bootstrap 5.3.9),
practical and professional (realistic scenarios: school portal, clinic, cafe, event, shop, dashboard), accessible by
default (lang, alt, labels, landmarks, contrast). No placeholder text such as lorem ipsum in the PAGE content of
solutions where a realistic sentence is better. No external images, fonts or scripts (inline SVG, CSS shapes or data
URIs only); the only external resources allowed are the Bootstrap 5.3.9 CDN files with SRI (`BS_HEAD`, `BS_SCRIPT`,
`page(..., bs=True)` in `web_h.py`). Every claim in `output` must be backed by `expect` assertions.
Bundled downloadable source is automatic (one `.txt` per module with every example).

## Building and verifying ONLY your modules (never write into the dataset's package/verify folders)

```
export WEB_VERIFY_CACHE=<scratch>/cdn
WEB_MODULES=02,03 python datasets/tools/web_gen.py datasets/courses/<key> --work <your own work dir>
node datasets/tools/web_verify.mjs <your own work dir>/verify          # must end with "failed 0"
```
Run both after finishing every module and fix every failure. Use `--only id` to re-test one example.
