"""HTML-101 Module 4: Links, Navigation and Lists."""

from h import A, C, L, MOD, Q

MDN = "https://developer.mozilla.org/en-US/docs/"


def pg(title, body, extra=""):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>{title}</title>{extra}
</head>
<body>
{body}
</body>
</html>"""


L1 = L(
    "Hyperlinks: Absolute, Relative and In-Page Links",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- create links with the `a` element and the `href` attribute,
- tell absolute URLs, relative paths and fragment links apart and choose between them,
- open links safely in a new tab and write link text that makes sense on its own,
- link to email addresses, phone numbers and downloadable files.

## The anchor element

A link is written `<a href="destination">link text</a>`. The `href` (hypertext reference) says where to go and the
content between the tags is what the visitor clicks. The web is simply documents connected by these elements.

### Three kinds of destination

| Kind | Example | Use it for |
|---|---|---|
| Absolute URL | `https://developer.mozilla.org/en-US/docs/Web/HTML` | Pages on another website |
| Relative path | `about.html`, `docs/guide.html`, `../index.html` | Pages inside your own site |
| Fragment | `#contact` | A place on the current page (an element with `id="contact"`) |

A relative path is resolved against the location of the current file. `about.html` means "in the same folder",
`docs/guide.html` means "in the folder docs next to me" and `../index.html` means "go up one folder, then index.html".
Relative paths keep working when you move the whole site to another server; hard-coded absolute addresses to your own
pages break.

## Writing good link text

Screen-reader users can pull up a list of all links on a page, so "click here" or "read more" is useless on its
own. Write link text that describes the destination: "Download the 2027 timetable (PDF)". Never make a whole paragraph a link.

## Opening in a new tab

`target="_blank"` opens a new tab. It should be rare (it removes the visitor's choice), and when you use it add
`rel="noopener"` (modern browsers imply it, but it documents intent) and tell the visitor in the text, for example
"(opens in a new tab)".

## Other schemes

- `mailto:office@example.com` opens the mail program; `tel:+911234567890` offers a call on phones.
- Add `download` to a link to a file: `<a href="timetable.pdf" download>Download the timetable</a>`.

## Step by step: link two pages together

1. Create `index.html` and `about.html` in the same folder.
2. In `index.html` add `<a href="about.html">About our school</a>`.
3. In `about.html` add a link back: `<a href="index.html">Back to the home page</a>`.
4. Add a heading with `id="contact"` at the bottom of `about.html` and a link `<a href="#contact">Jump to contact details</a>` near the top.

## Real-world connection

Every navigation menu, breadcrumb and footer is made of links. Broken links are among the most common problems on real
sites; teams run link checkers before every release, which only work well when paths are relative and consistent.

## Key takeaways

- `href` holds the destination; the content is the link text.
- Use relative paths for your own pages and absolute URLs for other sites; use `#id` for in-page jumps.
- Write descriptive link text, and use `target="_blank"` sparingly with a warning to visitors.
""",
    code=[
        C(
            "Absolute, relative, fragment, mail and download links",
            pg("Link types", """  <a class="skip" href="#details">Skip to details</a>
  <h1>Link types</h1>
  <ul>
    <li><a id="abs" href="https://developer.mozilla.org/en-US/docs/Web/HTML" target="_blank" rel="noopener">HTML documentation (opens in a new tab)</a></li>
    <li><a id="rel" href="about.html">About our school</a></li>
    <li><a id="up" href="../index.html">Back to the site home</a></li>
    <li><a id="mail" href="mailto:office@example.com">Email the office</a></li>
    <li><a id="tel" href="tel:+911234567890">Call the office</a></li>
    <li><a id="dl" href="timetable.txt" download>Download the timetable</a></li>
  </ul>
  <h2 id="details">Details</h2>
  <p>You jumped here with an in-page link.</p>"""),
            "A heading, a list of six links with descriptive text, a \"Details\" heading and a sentence. Clicking the first link opens a new tab; the first link of the page jumps to \"Details\".",
            "The `skip` link at the top is a fragment link to `#details`. Hover over each link and read the address in the status bar to see how relative paths are resolved.",
            expect=[
                "document.getElementById('abs').protocol === 'https:' && document.getElementById('abs').target === '_blank' && document.getElementById('abs').rel.includes('noopener')",
                "document.getElementById('rel').getAttribute('href') === 'about.html' && document.getElementById('rel').href.endsWith('/about.html')",
                "document.getElementById('up').href.endsWith('/index.html') && !document.getElementById('up').href.includes('/../')",
                "document.getElementById('mail').protocol === 'mailto:' && document.getElementById('tel').protocol === 'tel:'",
                "document.getElementById('dl').hasAttribute('download')",
                "document.querySelector('.skip').click(); return location.hash === '#details'",
            ],
            extra_files={"timetable.txt": "Mon: Maths\nTue: Science\n"},
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Linking with `href="www.example.com"` (no `https://`): the browser treats it as a relative path.
- Using "click here" as link text.
- Absolute paths such as `C:\\\\site\\\\about.html` that only work on your computer.

## Check your understanding

1. Which path goes from `blog/post.html` to `index.html` in the parent folder?
2. Why does `rel="noopener"` appear with `target="_blank"`?
""",
    links=[(MDN + "Web/HTML/Reference/Elements/a", "The anchor element (MDN Web Docs)"),
           (MDN + "Learn_web_development/Core/Structuring_content", "Structuring content with HTML (MDN Web Docs)")],
)

L2 = L(
    "Lists: Unordered, Ordered and Description Lists",
    40,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- choose between `ul`, `ol` and `dl` for different kinds of content,
- nest lists to show hierarchy,
- use the `type`, `start`, `reversed` and `value` attributes of ordered lists,
- explain why a list is a better structure than a series of paragraphs.

## Why lists matter

A list tells assistive technology "here are four related items": a screen reader announces "list of four items" and lets
the visitor move between them. Search engines also treat list content as grouped information. So whenever you have items
that belong together, use a list element, not line breaks or hyphens typed by hand.

| Element | Use it when | Marker |
|---|---|---|
| `<ul>` | The order does not matter (ingredients, features) | Bullets |
| `<ol>` | The order matters (steps, rankings) | Numbers |
| `<dl>` | Terms with descriptions (glossary, metadata) | None |

Items of `ul` and `ol` are `<li>`. A description list pairs `<dt>` (term) with one or more `<dd>` (description).

## Nesting

A list can sit inside a list item to express hierarchy: the nested `<ul>` must be inside an `<li>`, not directly inside
the parent `<ul>`. Menus and tables of contents are nested lists.

## Ordered-list attributes

`start="5"` begins counting at 5; `reversed` counts down (a top-10 list); `type="a"` uses letters; and `value` on an
`li` sets that item's number. The marker's appearance can also be changed with CSS, but the numbering is a content matter.

## Step by step: a recipe

1. Write an `h1` for the dish and an `h2` "Ingredients" followed by a `ul`.
2. Add an `h2` "Method" followed by an `ol`.
3. Add a sub-list of optional toppings by nesting a `ul` inside one list item.
4. Add a `dl` "Nutrition" listing terms such as Calories and Protein with their values.

## Real-world connection

Course outlines, product feature lists, step-by-step help articles and glossaries are all lists. Navigation menus are
nearly always lists of links (next lesson).

## Key takeaways

- `ul` for unordered, `ol` for ordered, `dl` for term/description pairs.
- Nest a list inside an `li`, never directly inside another list.
- Numbering attributes belong to the content; decoration belongs to CSS.
""",
    code=[
        C(
            "A recipe with ordered, unordered, nested and description lists",
            pg("Vegetable upma", """  <h1>Vegetable upma</h1>
  <h2>Ingredients</h2>
  <ul id="ing">
    <li>1 cup semolina</li>
    <li>1 onion, chopped</li>
    <li>Optional toppings
      <ul id="top">
        <li>Roasted cashews</li>
        <li>Fresh coriander</li>
      </ul>
    </li>
  </ul>
  <h2>Method</h2>
  <ol id="steps">
    <li>Dry roast the semolina and set aside.</li>
    <li>Fry the onion until golden.</li>
    <li>Add water, bring to a boil and stir in the semolina.</li>
  </ol>
  <h2>Top 3 tips</h2>
  <ol id="tips" reversed>
    <li>Stir continuously.</li>
    <li>Use hot water.</li>
    <li>Rest for two minutes.</li>
  </ol>
  <h2>Nutrition</h2>
  <dl id="nut">
    <dt>Calories</dt><dd>210 kcal</dd>
    <dt>Protein</dt><dd>6 g</dd>
  </dl>"""),
            "An \"Ingredients\" bulleted list with a nested list of two toppings, a \"Method\" list numbered 1 to 3, a \"Top 3 tips\" list counting 3, 2, 1, and a \"Nutrition\" list showing each term followed by its indented value.",
            "In the Elements panel the nested `ul` is a child of the third `li`. The browser draws the nested bullets one level deeper.",
            expect=[
                "document.querySelector('#top').parentElement.tagName === 'LI'",
                "document.querySelectorAll('#steps > li').length === 3 && getComputedStyle(document.querySelector('#steps > li')).listStyleType === 'decimal'",
                "document.querySelector('#tips').reversed === true",
                "document.querySelector('#ing').children.length === 3",
                "[...document.querySelectorAll('#nut > dt')].map(d => d.textContent).join() === 'Calories,Protein'",
                "parseFloat(getComputedStyle(document.querySelector('#nut dd')).marginLeft) > 0",
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Typing "1." or "-" by hand instead of using `ol`/`ul`.
- Putting a `<ul>` directly inside a `<ul>` (it must be inside an `li`).
- Using `dl` just to indent text.

## Check your understanding

1. Which list would you use for the steps of a lab experiment, and why?
2. What does a screen reader announce for a list that a visitor would otherwise have to count?
""",
    links=[(MDN + "Web/HTML/Reference/Elements/ol", "The ordered list element (MDN Web Docs)"),
           (MDN + "Web/HTML/Reference/Elements/dl", "The description list element (MDN Web Docs)")],
)

L3 = L(
    "Navigation Menus, Breadcrumbs and Skip Links",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- build a site navigation menu as a list of links inside `nav`,
- mark the current page with `aria-current="page"`,
- create a breadcrumb trail and a skip link,
- label several navigation regions so that assistive technology can tell them apart.

## A menu is a list of links

The `<nav>` element marks a block of major navigation links. Inside it, the links are a list because a menu is a set
of related items. Typical structure:

```html
<nav aria-label="Main">
  <ul>
    <li><a href="index.html" aria-current="page">Home</a></li>
    <li><a href="courses.html">Courses</a></li>
    <li><a href="contact.html">Contact</a></li>
  </ul>
</nav>
```

`aria-current="page"` tells assistive technology which link points to the page the visitor is on. It also gives CSS a
reliable hook for styling the active item (`a[aria-current="page"]`). Do not use `nav` for every group of links: use it
for the main menu, a table of contents or a pagination block.

## Several navs need names

When a page has more than one `nav` (main menu and breadcrumbs) give each an `aria-label` so a screen reader lists
"Main navigation", "Breadcrumb" and so on.

## Breadcrumbs

A breadcrumb shows where the page sits in the site: Home / Courses / HTML. It is an ordered list inside `nav` with the
last item marking the current page. Use `ol` because the order is a path.

## Skip links

A **skip link** is the first focusable element of the page: "Skip to main content". Keyboard users otherwise tab through
the whole menu on every page. It is an ordinary fragment link to the `id` of the main content; CSS may hide it until it receives focus.

## Step by step: build the header of a school site

1. Create a `<header>` with the site name and `<nav aria-label="Main">` containing a list of four links.
2. Mark the link of the current page with `aria-current="page"`.
3. Add a second `<nav aria-label="Breadcrumb">` with an ordered list.
4. Put a skip link before everything else and a `<main id="main">` after the header.
5. Press Tab repeatedly and check the order of focus.

## Real-world connection

Accessibility audits of government and banking sites check for skip links, labelled navigation landmarks and a correct
current-page indicator; missing ones are frequent findings.

## Key takeaways

- A menu is a `nav` containing a list of links.
- `aria-current="page"` identifies the active link; label multiple `nav` landmarks.
- Provide a skip link and a breadcrumb for deep sites.
""",
    code=[
        C(
            "Header with skip link, main menu and breadcrumbs",
            pg("Courses - Riverside College", """  <a class="skip" href="#main">Skip to main content</a>
  <header>
    <p><strong>Riverside College</strong></p>
    <nav aria-label="Main">
      <ul>
        <li><a href="index.html">Home</a></li>
        <li><a href="courses.html" aria-current="page">Courses</a></li>
        <li><a href="admissions.html">Admissions</a></li>
        <li><a href="contact.html">Contact</a></li>
      </ul>
    </nav>
    <nav aria-label="Breadcrumb">
      <ol>
        <li><a href="index.html">Home</a></li>
        <li aria-current="page">Courses</li>
      </ol>
    </nav>
  </header>
  <main id="main">
    <h1>Courses</h1>
    <p>Choose a programme to see its modules.</p>
  </main>""", extra="""
  <style>
    nav ul, nav ol { list-style: none; display: flex; gap: 1rem; padding: 0; }
    nav ol li + li::before { content: "/"; margin-right: .5rem; }
    a[aria-current="page"] { font-weight: 700; text-decoration: none; }
    .skip { position: absolute; left: -999px; }
    .skip:focus { left: 0; }
  </style>"""),
            "A site name, a horizontal main menu where \"Courses\" is bold, a breadcrumb \"Home / Courses\" and a main section with a heading. The skip link is invisible until you press Tab once.",
            "The menu items are list items, but CSS removes the bullets and lays them out in a row. Press Tab and watch the skip link appear in the top-left corner.",
            expect=[
                "document.querySelectorAll('nav').length === 2 && [...document.querySelectorAll('nav')].every(n => n.getAttribute('aria-label'))",
                "document.querySelectorAll('nav[aria-label=Main] li').length === 4",
                "document.querySelector('nav[aria-label=Main] a[aria-current=page]').textContent === 'Courses'",
                "getComputedStyle(document.querySelector('nav ul')).display === 'flex'",
                "getComputedStyle(document.querySelector('nav ul')).listStyleType === 'none'",
                "const s = document.querySelector('.skip'); const hidden = s.getBoundingClientRect().right < 0; s.focus(); return hidden && s.getBoundingClientRect().left >= 0",
                "document.querySelector('.skip').getAttribute('href') === '#main' && document.getElementById('main').tagName === 'MAIN'",
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Building a menu from `div`s or from repeated `<br>`-separated links.
- Hiding the skip link with `display:none` (it can then never receive focus).
- Leaving every link of the menu looking the same, so the visitor cannot see where they are.

## Check your understanding

1. Why must a page with two `nav` elements label them?
2. What happens for a keyboard user if there is no skip link?
""",
    links=[(MDN + "Web/HTML/Reference/Elements/nav", "The navigation section element (MDN Web Docs)"),
           (MDN + "Web/Accessibility/ARIA", "ARIA (MDN Web Docs)")],
)

PRACTICE = L(
    "Practice: Linking a Small Website and Building Menus (Three Levels)",
    50,
    r"""
## How to use this lesson

Create a folder `module-04`. Create each page, test it in the browser and then compare with the solution.

## Level 1 - Beginner: a link list

Write a page "Useful sites" with a `ul` of three links to external sites (absolute URLs). Open one in a new tab with `rel="noopener"`.

**Success criteria:** three links with descriptive text; the new-tab link has `rel="noopener"`.

## Level 2 - Intermediate: a table of contents

Write a page with three `h2` sections, each with an `id`, and a `nav` at the top whose ordered list links to those ids.

**Success criteria:** `nav` with an `ol` of three fragment links, each target exists.

## Level 3 - Advanced: a two-level menu with current page and breadcrumb

Write a page with a skip link, a `nav` containing a nested list (Courses has two sub-items), `aria-current="page"` on the current item and a breadcrumb.

**Success criteria:** nested list inside an `li`, exactly one `aria-current="page"` in the main menu, a labelled breadcrumb `nav`.
""",
    code=[
        C(
            "Level 1 solution: link list",
            pg("Useful sites", """  <h1>Useful sites</h1>
  <ul>
    <li><a href="https://developer.mozilla.org/" target="_blank" rel="noopener">MDN Web Docs (opens in a new tab)</a></li>
    <li><a href="https://www.w3.org/">World Wide Web Consortium</a></li>
    <li><a href="https://web.dev/">web.dev learning resources</a></li>
  </ul>"""),
            "A heading and a list of three descriptive links.",
            expect=["document.querySelectorAll('li a').length === 3", "document.querySelector('a[target=_blank]').rel.includes('noopener')",
                    "[...document.querySelectorAll('a')].every(a => a.textContent.trim().split(/\\s+/).length >= 2)"],
            responsive=True,
        ),
        C(
            "Level 2 solution: table of contents",
            pg("Study guide", """  <h1>Study guide</h1>
  <nav aria-label="Contents">
    <ol>
      <li><a href="#basics">Basics</a></li>
      <li><a href="#practice">Practice</a></li>
      <li><a href="#review">Review</a></li>
    </ol>
  </nav>
  <h2 id="basics">Basics</h2>
  <p>Start with the basics.</p>
  <h2 id="practice">Practice</h2>
  <p>Then practise daily.</p>
  <h2 id="review">Review</h2>
  <p>Finish with a review.</p>"""),
            "A contents list with three numbered links; each jumps to its section.",
            expect=["[...document.querySelectorAll('nav a')].every(a => document.getElementById(a.hash.slice(1)))",
                    "document.querySelectorAll('nav ol > li').length === 3"],
            responsive=True,
        ),
        C(
            "Level 3 solution: two-level menu",
            pg("Python course", """  <a class="skip" href="#main">Skip to main content</a>
  <header>
    <nav aria-label="Main">
      <ul>
        <li><a href="index.html">Home</a></li>
        <li><a href="courses.html" aria-current="page">Courses</a>
          <ul>
            <li><a href="python.html">Python</a></li>
            <li><a href="web.html">Web development</a></li>
          </ul>
        </li>
        <li><a href="contact.html">Contact</a></li>
      </ul>
    </nav>
    <nav aria-label="Breadcrumb">
      <ol><li><a href="index.html">Home</a></li><li aria-current="page">Courses</li></ol>
    </nav>
  </header>
  <main id="main"><h1>Courses</h1><p>Select a course.</p></main>"""),
            "A menu with a nested list under Courses, a breadcrumb and a main section.",
            expect=["document.querySelector('nav[aria-label=Main] li > ul')", "document.querySelectorAll('nav[aria-label=Main] [aria-current=page]').length === 1",
                    "document.querySelector('nav[aria-label=Breadcrumb]') !== null"],
            responsive=True,
        ),
    ],
)

ASSESS = L(
    "Module 4 Quiz and Assignment",
    45,
    r"""
## About this assessment

Do the quiz, then build the assignment. Check the key afterwards.
""",
    quiz=[
        Q("mcq", "Which attribute holds a link's destination?", 1, "`href` is the hypertext reference.", options=["src", "href", "link", "target"]),
        Q("mcq", "Which path leads to a file in the parent folder?", 2, "`../` goes up one level.", options=["./index.html", "/index.html", "../index.html", "index.html/.."]),
        Q("truefalse", "\"Click here\" is good link text.", False, "Link text should describe the destination."),
        Q("multi", "Which of these are list elements?", [0, 2], "`ul` and `dl` are list containers; `li` is an item and `nav` is not a list.", options=["<ul>", "<li>", "<dl>", "<nav>"]),
        Q("short", "Which attribute marks the current page's link in a menu?", "aria-current", "`aria-current=\"page\"` exposes the active link."),
        Q("fill", "To jump to an element with id=\"faq\" the link's href is \"____\".", "#faq", "A fragment link starts with a hash."),
        Q("output", "How many items does `<ol start=\"3\"><li>a</li><li>b</li></ol>` show and what is the first number?", "2 items, starting at 3", "The `start` attribute changes the first number, not the count."),
        Q("debug", "This menu is invalid: `<ul><li>A</li><ul><li>B</li></ul></ul>`. What is wrong?", "The nested ul is not inside an li", "A nested list must be placed inside an `li`."),
    ],
    assignment=A(
        "Build the navigation of a school website",
        "Create `index.html` for a school with a complete navigation system and in-page content links.",
        ["A skip link as the first element, pointing to the `main` element.",
         "A main `nav` with a list of at least four links and `aria-current=\"page\"` on exactly one.",
         "A breadcrumb `nav` (ordered list) with its own label.",
         "A table of contents with fragment links to at least three `h2` sections.",
         "One external link opening in a new tab with `rel=\"noopener\"` and descriptive text, plus one `mailto:` link.",
         "A description list of three terms and a recipe-style ordered list of steps."],
        [("Navigation landmarks and labels", 25), ("Links (relative, fragment, external)", 25), ("Lists used correctly", 25), ("Accessibility (skip link, current page, text)", 15), ("No console errors", 10)],
        ["Test every link by clicking it.", "Check focus order with Tab."],
        C(
            "Assignment reference solution",
            pg("Hillview School", """  <a class="skip" href="#main">Skip to main content</a>
  <header>
    <h1>Hillview School</h1>
    <nav aria-label="Main">
      <ul>
        <li><a href="index.html" aria-current="page">Home</a></li>
        <li><a href="admissions.html">Admissions</a></li>
        <li><a href="clubs.html">Clubs</a></li>
        <li><a href="contact.html">Contact</a></li>
      </ul>
    </nav>
    <nav aria-label="Breadcrumb"><ol><li aria-current="page">Home</li></ol></nav>
  </header>
  <main id="main">
    <nav aria-label="On this page">
      <ol>
        <li><a href="#about">About us</a></li>
        <li><a href="#steps">How to apply</a></li>
        <li><a href="#terms">Key terms</a></li>
      </ol>
    </nav>
    <h2 id="about">About us</h2>
    <p>Hillview School teaches children from grade 1 to 10. Read the
       <a href="https://developer.mozilla.org/en-US/docs/Web/HTML" target="_blank" rel="noopener">HTML guide used in our computer lab (opens in a new tab)</a>
       or <a href="mailto:office@hillview.example">email the school office</a>.</p>
    <h2 id="steps">How to apply</h2>
    <ol>
      <li>Download the form.</li>
      <li>Fill it in.</li>
      <li>Submit it at the office.</li>
    </ol>
    <h2 id="terms">Key terms</h2>
    <dl>
      <dt>Grade</dt><dd>A school year.</dd>
      <dt>Term</dt><dd>A part of the school year.</dd>
      <dt>Elective</dt><dd>A subject chosen by the student.</dd>
    </dl>
  </main>"""),
            "A school page with a skip link, two labelled navigation regions, a table of contents, an external link and an email link, an ordered application procedure and a glossary.",
            expect=["document.querySelector('.skip, a[href=\"#main\"]').getAttribute('href') === '#main' && document.querySelector('main#main')",
                    "document.querySelectorAll('nav[aria-label=Main] li').length >= 4 && document.querySelectorAll('nav[aria-label=Main] [aria-current=page]').length === 1",
                    "document.querySelector('nav[aria-label=Breadcrumb] ol')",
                    "[...document.querySelectorAll('nav[aria-label=\"On this page\"] a')].every(a => document.getElementById(a.hash.slice(1))) && document.querySelectorAll('nav[aria-label=\"On this page\"] a').length >= 3",
                    "document.querySelector('a[target=_blank][rel~=noopener]') && document.querySelector('a[href^=mailto]')",
                    "document.querySelectorAll('dl > dt').length === 3 && document.querySelectorAll('main ol:not(nav ol) > li').length >= 3"],
            responsive=True,
        ),
    ),
)

MODULE = MOD(
    "Links, Navigation and Lists",
    "Hyperlinks and paths, the three list types, navigation menus, breadcrumbs, skip links and the current-page indicator.",
    [L1, L2, L3], PRACTICE, ASSESS,
)
