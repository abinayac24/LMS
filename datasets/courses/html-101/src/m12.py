"""HTML-101 Module 12: HTML Best Practices and Complete Website Development."""

from h import A, C, L, Q

MDN = "https://developer.mozilla.org/en-US/docs/"


def pg(title, body, extra=""):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>{extra}
</head>
<body>
{body}
</body>
</html>"""


L1 = L(
    "HTML Best Practices: Validity, Maintainability, Performance and Security",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- apply a checklist of HTML best practices to any page,
- validate markup and interpret validator messages,
- organise files and names so a team can maintain a site,
- avoid common performance and security mistakes in HTML.

## A professional checklist

**Document basics.** Every page starts with `<!DOCTYPE html>`, `<html lang>`, `<meta charset="utf-8">`, the viewport meta tag and a unique, descriptive `<title>`.

**Valid and well-formed.** Close every element that needs closing, nest correctly, quote attributes, use lower-case names and unique ids. Run your pages through
the W3C Nu HTML Checker or an editor extension: a validator finds unclosed tags, duplicate ids, invalid children (for example a `div` inside a `p`) and missing required attributes
long before a visitor does.

**Semantic and accessible.** Landmarks (`header`, `nav`, `main`, `footer`), one `h1`, a logical heading order, `alt` on every image, labelled form controls,
visible focus and descriptive link text. Test with the keyboard only.

**Maintainable.** One page per file with a clear name (`admissions.html`, not `page2 final NEW.html`), folders for `images`, `css` and `js`, consistent indentation (two spaces), comments for non-obvious decisions, and
class names that describe purpose (`card-title`) not appearance (`big-red`).

**Performance.** Size images properly and use modern formats; give `img` a `width` and `height`; use `loading="lazy"` below the fold; load scripts with `defer`; avoid
needless wrappers and inline styles; keep the page's HTML small.

**Security.** Never put secrets in comments or hidden fields; use `rel="noopener"` with `target="_blank"` links; escape user-supplied text before inserting it into HTML (use `textContent`, not `innerHTML`);
use HTTPS for every external resource; and remember that all client-side validation can be bypassed.

## Using a validator

Copy the page into https://validator.w3.org/nu/ or use its "Check by file upload". Read messages from the top: one early error (a missing closing tag) can cause dozens of later ones.
Errors must be fixed; warnings deserve a look.

## Step by step: audit a page

1. Open the page and press Tab through the whole page: is the order logical and the focus visible?
2. Check the heading outline and the landmarks.
3. Check every image for `alt` and size.
4. Validate with the Nu checker and fix errors from the top.
5. Open DevTools: no console errors, no failed requests.

## Real-world connection

Agencies and in-house teams include these checks in a "definition of done". Automated tools (html-validate, axe, Lighthouse) run on every pull request and block a merge when a page regresses.

## Key takeaways

- Start with a correct skeleton, validate, test by keyboard.
- Name files, folders and classes for purpose; indent consistently.
- Optimise images and scripts, escape user content and never trust client-side checks.
""",
    code=[
        C(
            "A script that audits a page against the checklist",
            pg("Page audit", """  <header><h1>Audit target</h1><nav aria-label="Main"><a href="#m">Home</a></nav></header>
  <main id="m">
    <img src="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='10' height='10'%3E%3C/svg%3E" alt="" width="10" height="10">
    <img id="noalt" src="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='10' height='10'%3E%3C/svg%3E" width="10" height="10">
    <label for="q">Search</label><input id="q" name="q">
    <input id="unlabelled" name="x">
    <a href="https://example.com" target="_blank">External</a>
    <div id="dup"></div><div id="dup"></div>
  </main>
  <footer>Footer</footer>
  <ul id="report"></ul>
  <script>
    const checks = [
      ['html has lang', !!document.documentElement.lang],
      ['title present', document.title.trim().length > 0],
      ['exactly one h1', document.querySelectorAll('h1').length === 1],
      ['every img has alt', [...document.images].every(i => i.hasAttribute('alt'))],
      ['every input labelled', [...document.querySelectorAll('input')].every(i => i.labels.length > 0)],
      ['target=_blank has rel', [...document.querySelectorAll('a[target=_blank]')].every(a => /noopener/.test(a.rel))],
      ['ids are unique', new Set([...document.querySelectorAll('[id]')].map(e => e.id)).size === document.querySelectorAll('[id]').length],
      ['one main landmark', document.querySelectorAll('main').length === 1]
    ];
    checks.forEach(function (c) {
      const li = document.createElement('li');
      li.textContent = (c[1] ? 'PASS' : 'FAIL') + ': ' + c[0];
      document.getElementById('report').appendChild(li);
    });
  </script>"""),
            "A small page followed by a list of eight checks. Four fail (\"every img has alt\", \"every input labelled\", \"target=_blank has rel\" and \"ids are unique\"); the other four pass.",
            "The target page is deliberately flawed so that the audit has something to find. Fix each flaw and reload to watch every line turn PASS.",
            expect=[
                "document.querySelectorAll('#report li').length === 8",
                "[...document.querySelectorAll('#report li')].filter(l => l.textContent.startsWith('FAIL')).map(l => l.textContent.slice(6)).join('|') === 'every img has alt|every input labelled|target=_blank has rel|ids are unique'",
                "document.querySelector('#report li').textContent === 'PASS: html has lang'",
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Ignoring the validator because "it looks fine in my browser".
- Naming classes after appearance (`red-text`), which breaks when the design changes.
- Using `innerHTML` with text typed by visitors.

## Check your understanding

1. Why should you fix validator errors from the top of the list?
2. Give two reasons not to rely on client-side validation alone.
""",
    links=[(MDN + "Learn_web_development/Core/Structuring_content/Structuring_documents", "Structuring documents (MDN Web Docs)"),
           (MDN + "Web/HTML/Guides/Viewport_meta_element", "Viewport meta element (MDN Web Docs)")],
)

L2 = L(
    "Planning a Complete Website: Sitemap, Shared Layout and File Organisation",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- turn a brief into a sitemap and a list of pages,
- design one shared page layout used by every page,
- organise files and relative links for a multi-page site,
- test that every internal link resolves.

## From brief to sitemap

A website project starts with questions: who are the visitors, what do they need to do, which pages support that? For a college site the answer might be: find programmes, check fees, apply and
contact the office. The **sitemap** lists the pages and how they connect:

```
Home (index.html)
├── Programmes (programmes.html)   <- table of programmes and fees
├── Admissions (admissions.html)   <- enquiry / application form
└── Contact (contact.html)         <- address, hours, map link
```

Keep it flat for a small site and name files after the page (lower case, hyphens, no spaces).

## One layout, many pages

Every page shares the same skeleton: skip link, `header` with the site name and `nav`, `main` with the page's own `h1`, and `footer`. Copy the skeleton into each page and change only the
`title`, the `main` content and the `aria-current` link. (Static sites avoid copying with templates or includes; plain HTML repeats the markup, which is why consistency matters.)

## Folder layout

```
riverside/
  index.html
  programmes.html
  admissions.html
  contact.html
  css/styles.css
  images/
```

Use relative links (`programmes.html`, `css/styles.css`). Because they are relative, the whole folder can be moved to any server without edits.

## Testing the structure

Write down the list of internal links and click each, or use a small script that fetches every `href` and reports failures. Check that every page links back to Home and that the current page is marked.

## Step by step

1. Write the brief in three sentences and list the visitors' tasks.
2. Draw the sitemap and name each file.
3. Build the shared layout once in `index.html`; copy it to the other files.
4. Fill each page's `main` with its content and set a unique `title` and `h1`.
5. Run the audit script from the previous lesson on every page.

## Real-world connection

Every agency starts with a sitemap and a shared layout, then builds pages from it. Content migrations, search-engine optimisation and navigation design all depend on that first plan.

## Key takeaways

- Plan pages from visitor tasks and draw a sitemap.
- Reuse one layout; change title, heading, content and current-page marker per page.
- Use relative links and a tidy folder structure; test every link.
""",
    code=[
        C(
            "A tiny site map checker for a two-page site",
            pg("Sitemap check", """  <nav aria-label="Main"><a href="index.html">Home</a> <a href="programmes.html">Programmes</a> <a href="missing.html">Missing</a></nav>
  <ul id="report"></ul>
  <script>
    const links = [...document.querySelectorAll('nav a')];
    Promise.all(links.map(function (a) {
      return fetch(a.getAttribute('href'), { method: 'HEAD' }).then(function (r) { return a.getAttribute('href') + ': ' + (r.ok ? 'OK' : 'BROKEN'); });
    })).then(function (lines) {
      lines.forEach(function (t) { const li = document.createElement('li'); li.textContent = t; document.getElementById('report').appendChild(li); });
    });
  </script>""", ""),
            "A menu with three links and a report listing \"index.html: OK\", \"programmes.html: OK\" and \"missing.html: BROKEN\".",
            "The check requests each target with `fetch`; this works on a local web server (and in this verified example), not from a plain `file://` page. The deliberately broken link makes the browser console log one 404, which is the point of the example.",
            extra_files={"programmes.html": "<!DOCTYPE html><html lang=\"en\"><head><meta charset=\"utf-8\"><title>Programmes</title></head><body><h1>Programmes</h1></body></html>"},
            expect=["await new Promise(r => setTimeout(r, 800)); return document.querySelectorAll('#report li').length === 3",
                    "await new Promise(r => setTimeout(r, 800)); return [...document.querySelectorAll('#report li')].map(l => l.textContent).join('|') === 'index.html: OK|programmes.html: OK|missing.html: BROKEN'"],
            responsive=True,
            expect_fail=True,  # the deliberately broken link makes the browser log one 404
        ),
    ],
    after="""
## Common mistakes

- Different layouts and menu order on each page.
- Folder names with spaces or capitals that break on case-sensitive servers.
- Linking to files by absolute computer paths.

## Check your understanding

1. Why are relative links better than absolute ones for your own pages?
2. Which parts of the page change from one page to the next?
""",
    links=[(MDN + "Learn_web_development/Getting_started/Your_first_website/Creating_the_content", "Creating the content (MDN Web Docs)")],
)

PRACTICE = L(
    "Practice: Planning and Auditing a Site (Three Levels)",
    50,
    r"""
## How to use this lesson

Work through the levels, then compare with the solutions.

## Level 1 - Beginner: write the skeleton

Write the complete valid skeleton (doctype, lang, charset, viewport, title) plus header, nav, main with `h1` and footer.

**Success criteria:** all skeleton parts present.

## Level 2 - Intermediate: audit and fix

The page below has five problems. Fix them: missing `alt`, `div` instead of `nav`, duplicate id, missing label, and a heading skip.

## Level 3 - Advanced: a reusable audit

Write a script that reports the number of landmarks, headings by level and images without `alt`, printed in a list.

**Success criteria:** report matches the page.
""",
    code=[
        C(
            "Level 1 solution",
            pg("Skeleton", """  <a class="skip" href="#main">Skip to main content</a>
  <header><p>Site name</p><nav aria-label="Main"><a href="index.html" aria-current="page">Home</a></nav></header>
  <main id="main"><h1>Welcome</h1><p>Content goes here.</p></main>
  <footer><p><small>&copy; 2027</small></p></footer>"""),
            "A minimal complete page.",
            expect=["document.documentElement.lang === 'en' && document.title.length > 0 && document.querySelector('meta[name=viewport]') && document.characterSet === 'UTF-8'",
                    "document.querySelector('header nav') && document.querySelector('main h1') && document.querySelector('footer')"],
            responsive=True,
        ),
        C(
            "Level 2 solution: the repaired page",
            pg("Repaired page", """  <header><h1>Club page</h1>
    <nav aria-label="Main"><a href="#about">About</a></nav>
  </header>
  <main>
    <h2 id="about">About</h2>
    <h3>History</h3>
    <img src="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='10' height='10'%3E%3C/svg%3E" alt="Club badge" width="10" height="10">
    <label for="email">Email</label> <input id="email" name="email" type="email">
  </main>"""),
            "The fixed page: nav element, no duplicate id, labelled input, alt on the image and correct heading order.",
            expect=["document.querySelector('nav') && [...document.images].every(i => i.alt) && document.querySelector('#email').labels.length === 1",
                    "[...document.querySelectorAll('h1,h2,h3')].map(h => h.tagName).join() === 'H1,H2,H3'",
                    "new Set([...document.querySelectorAll('[id]')].map(e => e.id)).size === document.querySelectorAll('[id]').length"],
            responsive=True,
        ),
        C(
            "Level 3 solution: a reusable audit script",
            pg("Reusable audit", """  <header><h1>Report target</h1></header>
  <main><h2>One</h2><h3>Two</h3><h2>Three</h2>
    <img src="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='10' height='10'%3E%3C/svg%3E" width="10" height="10" id="x"></main>
  <footer>End</footer>
  <ul id="r"></ul>
  <script>
    const lines = [];
    lines.push('landmarks: ' + document.querySelectorAll('header, nav, main, aside, footer').length);
    for (let n = 1; n <= 6; n++) { const c = document.querySelectorAll('h' + n).length; if (c) lines.push('h' + n + ': ' + c); }
    lines.push('images without alt: ' + [...document.images].filter(i => !i.hasAttribute('alt')).length);
    lines.forEach(function (t) { const li = document.createElement('li'); li.textContent = t; document.getElementById('r').appendChild(li); });
  </script>"""),
            "A list: landmarks: 3, h1: 1, h2: 2, h3: 1, images without alt: 1.",
            expect=["[...document.querySelectorAll('#r li')].map(l => l.textContent).join('|') === 'landmarks: 3|h1: 1|h2: 2|h3: 1|images without alt: 1'"],
            responsive=True,
        ),
    ],
)

# ---------------------------------------------------------------- final project

SHARED_CSS = """body { font-family: system-ui, sans-serif; margin: 0; line-height: 1.5; color: #1b1b1b; }
.skip { position: absolute; left: -999px; }
.skip:focus { left: 0; background: #fff; padding: .5rem; }
header, main, footer { padding: 1rem; max-width: 60rem; margin: 0 auto; }
header { border-bottom: 3px solid #0b5394; }
nav ul { list-style: none; display: flex; flex-wrap: wrap; gap: 1rem; padding: 0; margin: .5rem 0 0; }
nav a { color: #0b5394; }
nav a[aria-current="page"] { font-weight: 700; text-decoration: none; color: #1b1b1b; }
table { border-collapse: collapse; width: 100%; }
th, td { border: 1px solid #555; padding: .4rem .6rem; text-align: left; }
th { background: #e8eef7; }
label { display: block; font-weight: 600; margin-top: .75rem; }
input, select, textarea { font: inherit; max-width: 100%; }
.error { color: #b00020; }
.table-scroll { overflow-x: auto; }
footer { border-top: 1px solid #aaa; margin-top: 2rem; }
"""


def site_page(title, current, main, extra_body=""):
    def a(href, text):
        cur = ' aria-current="page"' if href == current else ""
        return f'<li><a href="{href}"{cur}>{text}</a></li>'
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title} - Riverside Community College</title>
  <meta name="description" content="Riverside Community College: programmes, fees, admissions and contact details.">
  <link rel="stylesheet" href="styles.css">
</head>
<body>
  <a class="skip" href="#main">Skip to main content</a>
  <header>
    <p><strong>Riverside Community College</strong></p>
    <nav aria-label="Main">
      <ul>
        {a("index.html", "Home")}
        {a("programmes.html", "Programmes")}
        {a("admissions.html", "Admissions")}
        {a("contact.html", "Contact")}
      </ul>
    </nav>
  </header>
  <main id="main">
{main}
  </main>
  <footer>
    <p><small>&copy; 2027 Riverside Community College. <a href="contact.html">Contact the office</a>.</small></p>
  </footer>
{extra_body}</body>
</html>"""


HOME = site_page("Home", "index.html", """    <h1>Learn skills that last</h1>
    <p>Riverside Community College offers practical two-year programmes in computing, electronics and business.</p>
    <section aria-labelledby="why">
      <h2 id="why">Why study here</h2>
      <ul>
        <li>Small classes with a mentor for every student</li>
        <li>Modern laboratories and a public library</li>
        <li>Placement support in the final year</li>
      </ul>
    </section>
    <section aria-labelledby="news">
      <h2 id="news">Latest news</h2>
      <article>
        <h3>Applications open for 2027</h3>
        <p><time datetime="2027-01-15">15 January 2027</time></p>
        <p>Applications for the new academic year are open until 30 April. <a href="admissions.html">Apply online</a>.</p>
      </article>
    </section>""")

PROGRAMMES = site_page("Programmes", "programmes.html", """    <h1>Programmes and fees</h1>
    <p>Choose the programme that fits your goals. All fees are per year.</p>
    <div class="table-scroll" role="region" aria-labelledby="pt" tabindex="0">
      <table>
        <caption id="pt">Programmes, duration and annual fees</caption>
        <thead><tr><th scope="col">Programme</th><th scope="col">Duration</th><th scope="col">Seats</th><th scope="col">Annual fee (rupees)</th></tr></thead>
        <tbody>
          <tr><th scope="row">Diploma in Computing</th><td>2 years</td><td>60</td><td>45000</td></tr>
          <tr><th scope="row">Diploma in Electronics</th><td>2 years</td><td>40</td><td>48000</td></tr>
          <tr><th scope="row">Diploma in Business</th><td>2 years</td><td>80</td><td>38000</td></tr>
        </tbody>
        <tfoot><tr><th scope="row">Total seats</th><td></td><td>180</td><td></td></tr></tfoot>
      </table>
    </div>
    <details>
      <summary>Scholarships</summary>
      <p>Merit scholarships cover up to half of the annual fee for the top ten applicants of every programme.</p>
    </details>""")

ADMISSIONS = site_page("Admissions", "admissions.html", """    <h1>Admission enquiry</h1>
    <p id="status" role="alert" tabindex="-1"></p>
    <form id="enquiry" action="thanks.html" method="post" novalidate>
      <fieldset>
        <legend>Your details</legend>
        <label for="name">Full name</label>
        <input id="name" name="name" required minlength="3" autocomplete="name" aria-describedby="name-error">
        <span id="name-error" class="error"></span>
        <label for="email">Email</label>
        <input id="email" name="email" type="email" required autocomplete="email" aria-describedby="email-error">
        <span id="email-error" class="error"></span>
      </fieldset>
      <fieldset>
        <legend>Your interest</legend>
        <label for="programme">Programme</label>
        <select id="programme" name="programme" required aria-describedby="programme-error">
          <option value="">Choose a programme</option>
          <option>Diploma in Computing</option>
          <option>Diploma in Electronics</option>
          <option>Diploma in Business</option>
        </select>
        <span id="programme-error" class="error"></span>
        <label for="message">Questions (optional)</label>
        <textarea id="message" name="message" rows="4" maxlength="500"></textarea>
      </fieldset>
      <p><label><input type="checkbox" name="consent" required aria-describedby="consent-error"> I agree to be contacted about my enquiry</label>
         <span id="consent-error" class="error"></span></p>
      <button type="submit">Send enquiry</button>
    </form>""", """  <script>
    const f = document.getElementById('enquiry');
    f.addEventListener('submit', function (e) {
      let first = null, n = 0;
      [...f.elements].filter(function (el) { return el.name && document.getElementById((el.id || el.name) + '-error'); }).forEach(function (el) {
        const err = document.getElementById((el.id || el.name) + '-error');
        const bad = !el.checkValidity();
        el.setAttribute('aria-invalid', String(bad));
        err.textContent = bad ? el.validationMessage : '';
        if (bad) { n++; if (!first) first = el; }
      });
      if (n) { e.preventDefault(); document.getElementById('status').textContent = n + ' fields need attention'; first.focus(); }
    });
  </script>
""")

CONTACT = site_page("Contact", "contact.html", """    <h1>Contact the college</h1>
    <address>
      Riverside Community College<br>
      12 River Road<br>
      Coimbatore 641001
    </address>
    <h2>Office hours</h2>
    <dl>
      <dt>Monday to Friday</dt><dd>9:00 to 17:00</dd>
      <dt>Saturday</dt><dd>9:00 to 13:00</dd>
    </dl>
    <p>Email: <a href="mailto:office@riverside.example">office@riverside.example</a><br>
       Phone: <a href="tel:+914222000000">+91 422 200 0000</a></p>
    <figure>
      <svg role="img" aria-labelledby="map-title" width="240" height="120" viewBox="0 0 240 120">
        <title id="map-title">Sketch map: the college stands next to the river, two blocks from the bus station</title>
        <rect width="240" height="120" fill="#e8eef7"/><path d="M0 90 Q60 60 120 90 T240 80" stroke="#0b5394" stroke-width="12" fill="none"/>
        <rect x="150" y="20" width="40" height="30" fill="#c1121f"/>
      </svg>
      <figcaption>Sketch map of the campus.</figcaption>
    </figure>""")

STARTER = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>TODO: page title - Site name</title>
  <meta name="description" content="TODO: one sentence of 70 to 160 characters">
  <link rel="stylesheet" href="styles.css">
</head>
<body>
  <a class="skip" href="#main">Skip to main content</a>
  <header>
    <p><strong>TODO: site name</strong></p>
    <nav aria-label="Main">
      <ul>
        <li><a href="index.html" aria-current="page">Home</a></li>
        <!-- TODO: add the other pages -->
      </ul>
    </nav>
  </header>
  <main id="main">
    <h1>TODO: page heading</h1>
  </main>
  <footer><p><small>&copy; 2027 TODO</small></p></footer>
</body>
</html>"""

FINAL = L(
    "Final Project: Build the Riverside Community College Website",
    120,
    r"""
## The brief

Riverside Community College needs a small public website. You will build a **four-page, semantic, accessible and responsive-ready** site
using only HTML plus one shared stylesheet that is supplied (`styles.css`, listed below; it is provided so that your focus stays on the HTML).

### Pages

| File | Purpose | Required content |
|---|---|---|
| `index.html` | Home | `h1`, introduction, "Why study here" list, news `article` with `time` |
| `programmes.html` | Programmes | Accessible data table (caption, `thead`, `tbody`, `tfoot`, `scope`), scroll wrapper, `details` for scholarships |
| `admissions.html` | Enquiry | Form with `fieldset`/`legend`, labels, native validation, accessible error messages, consent checkbox |
| `contact.html` | Contact | `address`, description list of hours, `mailto:` and `tel:` links, figure with an inline SVG map and caption |

### Requirements

1. Every page has the full skeleton: doctype, `lang`, charset, viewport, unique `title`, meta description and stylesheet link.
2. Every page shares the same skip link, `header`, labelled `nav` with `aria-current="page"` on the current page, `main` and `footer`.
3. Exactly one `h1` per page and no skipped heading levels.
4. All internal links are relative and work; every image/graphic has a text alternative.
5. The form works without JavaScript (action and method present) and shows accessible errors when scripting is on.
6. No console errors; the pages are valid HTML.

### Expected result

A visitor can move between four pages using the menu or the skip link, find the fees in a table that scrolls instead of breaking the layout on a phone, send an enquiry with clear error messages
and read the contact details. A screen-reader user hears landmarks, a labelled menu, a captioned table and described form errors.

### Evaluation (100 points)

| Criterion | Points |
|---|---|
| Valid skeleton and metadata on all pages | 15 |
| Semantic structure and landmarks | 20 |
| Navigation, links and current-page marker | 15 |
| Table, form and media accessibility | 25 |
| Content quality, headings and text | 10 |
| Responsive-readiness, file organisation and no errors | 15 |

### How to proceed

1. Start from the starter skeleton (also available as a download).
2. Build `index.html`, check it, then copy the layout to the other pages.
3. Test with keyboard only and validate every page.

## Reference solution

The complete reference solution follows: four pages and the shared `styles.css`. Build your own first, then compare.
""",
    code=[
        C("Starter skeleton for every page", STARTER,
          "A skeleton with TODO markers; it opens as an empty page with a skip link.",
          "Replace each TODO. The stylesheet is the one printed with the reference solution.",
          extra_files={"styles.css": SHARED_CSS},
          expect=["document.querySelector('.skip') && document.querySelector('main#main h1')"], responsive=True),
        C("Reference solution: index.html (Home)", HOME,
          "Home page with a heading, a list and a news article.",
          "All pages use the same `styles.css` (shown after the pages).",
          file="index.html",
          extra_files={"styles.css": SHARED_CSS, "programmes.html": PROGRAMMES, "admissions.html": ADMISSIONS, "contact.html": CONTACT},
          also=["programmes.html", "admissions.html", "contact.html"],
          expect=[
              "document.querySelectorAll('h1').length === 1 && document.querySelector('nav[aria-label=Main] [aria-current=page]').textContent === 'Home'",
              "document.querySelector('article time').dateTime === '2027-01-15'",
              "document.title.endsWith('Riverside Community College') && document.querySelector('meta[name=description]').content.length >= 70",
              {"js": "return document.querySelectorAll('h1').length === 1 && document.querySelector('[aria-current=page]').textContent === 'Programmes' && document.querySelectorAll('tbody tr').length === 3",
               "file": "programmes.html"},
              {"js": "const w = document.querySelector('.table-scroll'); return getComputedStyle(w).overflowX === 'auto' && w.tabIndex === 0 && w.getAttribute('role') === 'region' && document.querySelector('caption').id === w.getAttribute('aria-labelledby')",
               "file": "programmes.html"},
              {"js": "return document.documentElement.scrollWidth <= window.innerWidth", "file": "programmes.html", "at": "mobile"},
              {"js": "document.getElementById('enquiry').requestSubmit(); return document.getElementById('status').textContent === '4 fields need attention' && document.activeElement === document.getElementById('name')",
               "file": "admissions.html"},
              {"js": "const f = document.getElementById('enquiry'); f.name.value = 'Asha Rao'; f.email.value = 'asha@example.com'; f.programme.value = 'Diploma in Computing'; f.consent.checked = true; return f.checkValidity() && f.getAttribute('action') === 'thanks.html' && f.method === 'post'",
               "file": "admissions.html"},
              {"js": "return document.querySelectorAll('fieldset > legend').length === 2 && [...document.querySelectorAll('input:not([type=checkbox]), select, textarea')].every(c => c.labels.length === 1)",
               "file": "admissions.html"},
              {"js": "return document.querySelector('address') && document.querySelector('a[href^=mailto]') && document.querySelector('a[href^=tel]') && document.querySelector('figure svg title') && document.querySelector('figcaption')",
               "file": "contact.html"},
              {"js": "return [...document.querySelectorAll('nav a')].every(a => !a.getAttribute('href').startsWith('http') && !a.getAttribute('href').startsWith('/'))", "file": "contact.html"},
          ],
          responsive=True),
    ],
    after="""
## Submission checklist

- Four pages with the same layout, correct titles and `aria-current`.
- Table, form and media meet the accessibility requirements.
- Validator reports no errors; the console is clean.
- Keyboard-only test passed.
""",
    links=[(MDN + "Learn_web_development/Core/Structuring_content/Structuring_documents", "Structuring documents (MDN Web Docs)"),
           (MDN + "Learn_web_development/Core/Accessibility/HTML", "HTML: a good basis for accessibility (MDN Web Docs)")],
)

FINAL_QUIZ = [
    Q("mcq", "Which of these should every HTML page start with?", 0, "The doctype puts the browser in standards mode.", options=["<!DOCTYPE html>", "<html5>", "<?xml?>", "<head>"]),
    Q("mcq", "Which element holds the page's unique central content?", 2, "`main`.", options=["<article>", "<section>", "<main>", "<div>"]),
    Q("truefalse", "`<br><br>` is the right way to create space between paragraphs.", False, "Use separate `p` elements and CSS spacing."),
    Q("mcq", "Which attribute provides text for an image that fails to load?", 1, "`alt`.", options=["title", "alt", "caption", "name"]),
    Q("mcq", "What goes in the `href` of a link to a page in the same folder?", 3, "A relative path such as `about.html`.", options=["C:\\about.html", "www.about.html", "/about/", "about.html"]),
    Q("multi", "Which are valid list elements?", [0, 1, 3], "`ul`, `ol` and `dl`.", options=["<ul>", "<ol>", "<li-group>", "<dl>"]),
    Q("short", "Which element should hold a table's title?", "caption", "`caption` is the first child of `table`."),
    Q("mcq", "Which attribute connects a label to an input?", 0, "`for` matches the input's `id`.", options=["for", "name", "href", "id"]),
    Q("truefalse", "`<input disabled=\"false\">` is enabled.", False, "Presence of a boolean attribute means true."),
    Q("mcq", "Which element is a navigation landmark?", 1, "`nav`.", options=["<menu>", "<nav>", "<ul>", "<aside>"]),
    Q("fill", "The attribute `aria-____` marks the link of the current page in a menu (`aria-current`).", "current", "Use `aria-current=\"page\"`."),
    Q("mcq", "Which tag pair should wrap a long quotation from another source?", 2, "`blockquote`.", options=["<q>", "<cite>", "<blockquote>", "<quote>"]),
    Q("multi", "Which help prevent layout shift when images load?", [0, 1], "Width and height attributes, and responsive sizing with proper dimensions.", options=["width and height attributes", "aspect-ratio-aware sizing", "autoplay", "alt text"]),
    Q("mcq", "What does `loading=\"lazy\"` do?", 3, "It defers loading until the image is near the viewport.", options=["Compresses the image", "Hides the image", "Adds a caption", "Defers loading until near the viewport"]),
    Q("short", "Which element groups a figure with its caption?", "figure", "`figure` and `figcaption`."),
    Q("mcq", "Which `type` gives a numeric input with up and down arrows?", 1, "`type=\"number\"`.", options=["tel", "number", "range-input", "digits"]),
    Q("truefalse", "Client-side validation is a replacement for server-side validation.", False, "It only improves the experience; servers must validate."),
    Q("mcq", "Which API call reports every reason a field is invalid?", 2, "`validity` flags and `validationMessage` tell why.", options=["field.errors", "field.status", "field.validity", "field.check"]),
    Q("mcq", "A custom element must have a name that ...", 0, "It contains a hyphen.", options=["contains a hyphen", "starts with a digit", "is upper case", "ends with -el"]),
    Q("short", "Which attribute stores custom data on an element (prefix)?", "data-", "`data-*` attributes read through `dataset`."),
    Q("mcq", "Which is the first rule of ARIA?", 1, "Use a native element if it exists.", options=["Always add role", "Use native HTML when possible", "Avoid labels", "Hide everything"]),
    Q("output", "How many `h1` elements should a normal page have?", "1", "One."),
    Q("mcq", "Which element is best for an optional, expandable detail without JavaScript?", 2, "`details` with `summary`.", options=["<aside>", "<dialog>", "<details>", "<fieldset>"]),
    Q("debug", "A page opens a link with `target=\"_blank\"` and no `rel`. What should be added?", "rel=\"noopener\"", "It prevents the new page controlling the opener."),
    Q("mcq", "Which meta tag makes a page scale correctly on phones?", 0, "The viewport meta tag.", options=["viewport", "description", "charset", "robots"]),
    Q("multi", "Which of these belong in the document `head`?", [0, 2, 3], "`title`, `meta` and `link` belong in `head`; `main` does not.", options=["<title>", "<main>", "<meta>", "<link>"]),
    Q("mcq", "Which attribute lets one `srcset` choose by image width?", 2, "`w` descriptors with `sizes`.", options=["media", "type", "srcset with w descriptors", "poster"]),
    Q("truefalse", "A `div` with an onclick handler is as accessible as a `button`.", False, "It lacks focus, keyboard activation and a role."),
    Q("short", "Which element marks contact information for an article or page owner?", "address", "`address`."),
    Q("mcq", "Which tool reports unclosed tags and duplicate ids in your markup?", 1, "An HTML validator such as the W3C Nu checker.", options=["A spell checker", "An HTML validator", "A screen magnifier", "A image optimiser"]),
]

FINAL_ASSESS = L(
    "Final Assessment: HTML-101 Comprehensive Quiz",
    60,
    r"""
## About the final assessment

Thirty questions cover all twelve modules. Allow about an hour, answer without notes first, then check the answer key and revisit the modules for any you missed.
A score of 24 or more (80 percent) shows that you can build semantic, accessible pages and are ready for the CSS-101 course.
""",
    quiz=FINAL_QUIZ,
)

NOTES = L(
    "Course Notes, Quick Reference and Further Resources",
    40,
    r"""
## How to use these notes

These are the compact notes for HTML-101. A longer, downloadable cheat sheet (text) is attached to this lesson together with the starter files of the final project.

## Module summaries

1. **Introduction.** The browser requests files over HTTP and renders HTML; HTML = structure, CSS = presentation, JavaScript = behaviour.
2. **Document structure.** Doctype, `html lang`, `head` (charset, viewport, title, meta, link), `body`; elements, attributes, nesting, comments.
3. **Text.** Headings `h1`-`h6` for the outline; `p`, `br`, `blockquote`, `q`, `cite`, `pre`, `code`, `kbd`, `abbr`, `time`, `del`, `ins`, `sub`, `sup`, `mark`, `small`; character references.
4. **Links, navigation and lists.** `a href` (absolute, relative, fragment, `mailto:`, `tel:`), `ul`, `ol`, `dl`, `nav`, `aria-current`, breadcrumbs, skip links.
5. **Media.** `img` with `alt`, `width`, `height`; `figure`; `srcset`, `sizes`, `picture`; `loading=lazy`; `audio`, `video`, `track`, `source`.
6. **Tables.** `table`, `caption`, `thead`, `tbody`, `tfoot`, `tr`, `th scope`, `td`, `colspan`, `rowspan`, `colgroup`; scroll wrapper; `details`.
7. **Forms.** `form`, `label`, `input` types, `select`, `textarea`, `button`, `fieldset`, `legend`, validation attributes, `autocomplete`.
8. **Semantics.** `header`, `nav`, `main`, `article`, `section`, `aside`, `footer`, `address`, `figure`; one `main` per page.
9. **Attributes.** Global attributes (`id`, `class`, `lang`, `dir`, `hidden`, `tabindex`, `data-*`), boolean attributes, ARIA basics.
10. **Accessibility and SEO.** Text alternatives, keyboard access, contrast, landmarks, titles, meta description, canonical, Open Graph, structured data.
11. **Advanced forms and components.** Constraint Validation API, `setCustomValidity`, `FormData`, custom elements, shadow DOM, template/slot.
12. **Best practices and website.** Validation, file organisation, sitemap, shared layout, performance, security, multi-page project.

## Pre-launch checklist

- Every page: doctype, lang, charset, viewport, unique title and description.
- One `h1`, logical headings, landmarks, skip link, labelled navigation.
- All images have `alt` and size; all controls have labels.
- Validator clean, console clean, links tested, keyboard test passed.

## Common mistakes to avoid

Missing `alt`; `click here` links; heading levels chosen for size; tables for layout; `div` for buttons; duplicate ids; no `lang`; missing viewport tag; relying only on client-side validation.

## Where to go next

Continue with **CSS-101 CSS Styling and Layout** to style these pages, then **BST-101 Bootstrap Responsive Web Development** to build responsive interfaces faster.
""",
    links=[(MDN + "Web/HTML", "HTML: HyperText Markup Language (MDN Web Docs)"),
           (MDN + "Web/HTML/Reference/Elements", "HTML elements reference (MDN Web Docs)"),
           (MDN + "Web/HTML/Reference/Global_attributes", "Global attributes (MDN Web Docs)"),
           (MDN + "Learn_web_development/Core/Accessibility/HTML", "HTML: a good basis for accessibility (MDN Web Docs)"),
           ("https://validator.w3.org/nu/", "Nu HTML Checker (W3C)")],
)

MODULE = {
    "title": "HTML Best Practices and Complete Website Development",
    "description": "Best practices, planning a website, a practice lesson, the multi-page final project, a final assessment and course notes.",
    "sections": [
        {"title": "Best practices and planning", "description": "A professional checklist and how to plan a complete site.", "lessons": [L1, L2]},
        {"title": "Practice", "description": "Graded exercises at three difficulty levels, with solutions.", "lessons": [PRACTICE]},
        {"title": "Final project", "description": "A four-page semantic and accessible college website.", "lessons": [FINAL]},
        {"title": "Final assessment", "description": "Comprehensive quiz covering the whole course.", "lessons": [FINAL_ASSESS]},
        {"title": "Course notes and references", "description": "Summary notes, checklists and further resources.", "lessons": [NOTES]},
    ],
}

DOWNLOADS = [
    {"module": 12, "lesson": -1, "path": "files/notes/html-101-course-notes.txt", "title": "HTML-101 course notes and cheat sheet (text)",
     "text": """HTML-101 CHEAT SHEET
====================

DOCUMENT SKELETON
  <!DOCTYPE html>
  <html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Page title - Site name</title>
    <meta name="description" content="70 to 160 characters">
    <link rel="stylesheet" href="styles.css">
  </head>
  <body> ... </body>
  </html>

TEXT
  h1..h6            headings: one h1, no skipped levels
  p                 paragraph (one idea each)
  br                line break inside addresses/poems only
  blockquote [cite] long quotation;  q short quotation;  cite title of a work
  pre / code / kbd  preformatted text / code / keyboard input
  strong / em       importance / stress emphasis
  mark small del ins sub sup abbr[title] time[datetime]

LINKS AND LISTS
  <a href="page.html">           relative (own site)
  <a href="https://...">         absolute (other site)
  <a href="#id">                 fragment (same page)
  <a href="mailto:x@y.z">  <a href="tel:+91...">  <a href="file.pdf" download>
  target="_blank" rel="noopener" (use rarely, warn the visitor)
  ul/ol/li  lists; ol start, reversed;  dl/dt/dd  term and description
  nav aria-label="..."  with ul of links;  aria-current="page"

MEDIA
  <img src alt width height loading="lazy" srcset sizes>
  alt="" for decorative images
  <figure><img ...><figcaption>...</figcaption></figure>
  <picture><source media srcset><img ...></picture>
  <video controls poster preload><source src type><track kind="captions" src srclang label></video>
  <audio controls><source src type></audio>

TABLES
  table > caption, thead/tbody/tfoot > tr > th[scope=col|row] / td
  colspan, rowspan, colgroup/col; wrap wide tables in an overflow-x:auto region

FORMS
  form[action method novalidate]
  label[for] + input[id name type required minlength maxlength min max step pattern autocomplete placeholder]
  types: text email url tel number date time range color password search file checkbox radio
  select > option / optgroup, textarea[rows maxlength], button[type]
  fieldset > legend for groups of related controls
  Constraint Validation: validity, validationMessage, checkValidity(), reportValidity(), setCustomValidity()

SEMANTICS
  header nav main aside footer article section address figure details/summary hgroup
  one main per page; label repeated landmarks (aria-label / aria-labelledby)

GLOBAL ATTRIBUTES
  id (unique) class lang dir hidden title tabindex (0/-1 only) data-* contenteditable inert translate style

ARIA (native HTML first)
  aria-label  aria-labelledby  aria-describedby  aria-expanded  aria-controls
  aria-live / role="status"  aria-hidden (never on focusable elements)  aria-invalid

ACCESSIBILITY CHECK
  keyboard only | headings outline | landmarks | alt text | labels | contrast 4.5:1 | focus visible

BEFORE LAUNCH
  validate (validator.w3.org/nu) | console clean | links tested | images sized | titles unique
"""},
    {"module": 12, "lesson": -1, "path": "files/project/html-101-final-project-starter.txt", "title": "Final project starter files (text)",
     "text": "HTML-101 FINAL PROJECT STARTER\n==============================\n\nSave each block under the file name shown.\n\n=== skeleton for every page (index.html, programmes.html, admissions.html, contact.html) ===\n" + STARTER + "\n\n=== styles.css (shared by all pages) ===\n" + SHARED_CSS},
]
