"""HTML-101 Module 1: Introduction to Web Development and HTML."""

from h import A, C, L, MOD, Q

MDN = "https://developer.mozilla.org/en-US/docs/"

L1 = L(
    "How the Web Works and What HTML Does",
    35,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- describe what happens between typing an address in a browser and seeing a page,
- explain the different jobs of HTML, CSS and JavaScript,
- set up a text editor and browser so that you can write, save and open your first page.

## From address to page

When you type `https://example.com/about.html` into a browser, three things happen. The browser asks the
domain name system (DNS) which server owns `example.com`; it then opens a connection to that server and sends an
HTTP **request** (`GET /about.html`); the server answers with an HTTP **response** that contains the file. The file
is HTML: plain text that the browser reads from top to bottom and turns into the page you see. If the HTML refers to
other files (a stylesheet, an image, a script) the browser requests each of them the same way.

Everything the browser receives is just text or binary data. That is why you can build a complete page with nothing
more than a text editor and a browser, with no server, no installation and no cost.

## Three languages, three jobs

| Language | Job | Example |
|---|---|---|
| HTML | Structure and meaning: *this is a heading, this is a list, this is a link* | `<h1>Welcome</h1>` |
| CSS | Presentation: colours, fonts, spacing, layout | `h1 { color: teal; }` |
| JavaScript | Behaviour: reacting to clicks, changing the page, talking to servers | `button.onclick = ...` |

HTML comes first because everything else builds on it. A page with correct HTML and no CSS is still readable, still
works with keyboards and screen readers and is still found by search engines. A page with broken HTML and heavy
styling often is not. Good web developers write the HTML first, make sure it is meaningful, and only then style it.

## Your tools

You need a text editor and a browser. Visual Studio Code is a free, popular editor; any editor that saves plain text
works (Notepad is enough, a word processor is not, because it adds hidden formatting). Install the
*Live Preview* or *Live Server* extension if you want the page to refresh when you save. For the browser, use the
current version of Chrome, Edge, Firefox or Safari and learn its **developer tools** (press `F12`): the *Elements*
panel shows how the browser understood your HTML and the *Console* panel reports problems.

### Saving your first file

1. Create a folder called `html-course` and a subfolder `module-01`.
2. In your editor create a file named `index.html` (make sure the extension is `.html`, not `.html.txt`).
3. Paste the example below, save, then double-click the file or drag it into a browser window.

## Real-world connection

Every site you use, from a school portal to an online shop, is delivered as HTML. Frameworks such as React or
WordPress templates ultimately produce HTML in the browser. Understanding HTML directly makes you faster at
debugging, better at accessibility and less dependent on tools.

## Key takeaways

- The browser requests files over HTTP and renders the HTML it receives.
- HTML gives structure and meaning, CSS gives presentation, JavaScript gives behaviour.
- A text editor and a browser are all you need; use the developer tools to inspect the result.
""",
    code=[
        C(
            "The smallest useful page",
            """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>My first page</title>
</head>
<body>
  <h1>Hello, web!</h1>
  <p>This page was written by hand.</p>
</body>
</html>""",
            "The browser tab is titled \"My first page\". The page shows a large heading \"Hello, web!\" and, below it, one paragraph.",
            "Everything inside `<body>` is shown in the page; `<title>` only appears in the tab. The `<!DOCTYPE html>` line asks the browser to use standard (not legacy) rendering.",
            expect=[
                "document.title === 'My first page'",
                "document.querySelector('h1').textContent === 'Hello, web!'",
                "document.querySelectorAll('p').length === 1",
                "document.compatMode === 'CSS1Compat'",
            ],
            responsive=True,
        )
    ],
    after="""
## Check your understanding

1. Which of the three languages would you change to make a heading red?
2. Why can you test a page without installing a web server?
""",
    links=[(MDN + "Learn_web_development/Core/Structuring_content/Basic_HTML_syntax", "Basic HTML syntax (MDN Web Docs)"),
           (MDN + "Web/HTML", "HTML: HyperText Markup Language (MDN Web Docs)")],
)

L2 = L(
    "Elements, Tags and Attributes: the Anatomy of HTML",
    40,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- identify the opening tag, content and closing tag of an element,
- nest elements correctly and recognise void (empty) elements,
- add attributes and write comments,
- predict how the browser treats whitespace and unknown markup.

## An element has three parts

```html
<p class="intro">HTML is <strong>simple</strong> to read.</p>
```

The **opening tag** `<p class="intro">` names the element and may carry **attributes**. The **content** is
everything between the tags (text and other elements). The **closing tag** `</p>` ends the element. Together they are
one **element**. Tag names are not case sensitive, but the convention (and the rule in this course) is lower case.

## Nesting

Elements can contain other elements. The inner element must be closed before the outer one:

- correct: `<p>One <em>important</em> word</p>`
- wrong: `<p>One <em>important</p></em>`

The browser repairs the wrong version silently, which hides the mistake and can change the result. The developer
tools show the *repaired* tree, so always compare it with what you meant to write. The structure that results is a tree
called the **DOM** (Document Object Model): `html` is the root, `head` and `body` are its children, and so on.

## Void elements

Some elements have no content and no closing tag: `<br>` (line break), `<hr>` (thematic break), `<img>`, `<input>`,
`<meta>` and `<link>`. Writing `<br/>` also works, but the slash is optional in HTML5.

## Attributes

Attributes are `name="value"` pairs inside the opening tag: `<a href="about.html">`, `<img src="logo.png" alt="Logo">`.
Always quote values. Some attributes are *boolean*: their presence means true (`<input disabled>`). Three of them
are used everywhere: `id` (unique name of one element), `class` (a group name shared by several elements) and `lang`.

## Whitespace and comments

The browser collapses any run of spaces, tabs and line breaks in text into a single space. To force a line break use
`<br>`; to separate ideas use paragraphs. Comments are written `<!-- note to myself -->`, never appear on the page,
but are visible to anyone who views the source, so never put secrets in them.

## Real-world connection

Teams review HTML in pull requests. Consistent lower-case names, quoted attributes and one nesting level per
indentation step make diffs readable and bugs visible. Many projects run an HTML validator in their build to catch
unclosed or misnested tags before they reach users.

## Key takeaways

- Element = opening tag + content + closing tag; void elements have no content.
- Nest elements properly; the browser's repair can hide bugs.
- Attributes are quoted `name="value"` pairs; whitespace is collapsed; comments are visible in the source.
""",
    code=[
        C(
            "Nesting, attributes and comments",
            """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Anatomy of HTML</title>
</head>
<body>
  <!-- This comment is not displayed -->
  <h1 id="top">Anatomy</h1>
  <p class="intro">HTML is <strong>simple</strong> to read,
     even when the source     has extra   spaces.</p>
  <p>First line<br>Second line</p>
  <hr>
  <a href="#top">Back to top</a>
</body>
</html>""",
            "A heading \"Anatomy\", a paragraph in which the word \"simple\" is bold and the extra spaces and line break are shown as single spaces, a paragraph on two lines, a horizontal rule and a link \"Back to top\". The comment is not visible.",
            "Inspect the paragraph in the *Elements* panel: the `<strong>` element is a child of the `<p>`. The text node keeps its extra spaces in the source, but the rendered text shows single spaces.",
            expect=[
                "document.querySelector('p.intro strong').textContent === 'simple'",
                "document.querySelector('p.intro').parentElement.tagName === 'BODY'",
                "getComputedStyle(document.querySelector('p.intro')).whiteSpace === 'normal'",
                "document.querySelector('p.intro').innerText.includes('has extra spaces')",
                "document.querySelector('a').getAttribute('href') === '#top'",
                "document.querySelectorAll('br').length === 1",
                "document.body.innerHTML.includes('<!-- This comment is not displayed -->')",
            ],
            responsive=True,
        )
    ],
    after="""
## Common mistakes

- Forgetting a closing tag so that following content ends up inside the element.
- Using single quotes on one side of a value and double quotes on the other.
- Writing `<p>` inside `<p>`: a paragraph cannot contain another paragraph, so the browser closes the first one.
""",
    links=[(MDN + "Web/HTML/Reference/Elements", "HTML elements reference (MDN Web Docs)"),
           (MDN + "Web/HTML/Reference/Global_attributes", "Global attributes (MDN Web Docs)")],
)

L3 = L(
    "Writing and Testing Your First Web Page Step by Step",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- build a small personal page in stages and check each stage in the browser,
- use the browser developer tools to inspect elements and read console messages,
- recognise the most common beginner errors and fix them.

## Work in small steps

Professional developers do not write a whole page and then test it. They add one element, save, refresh and look.
This lesson follows that rhythm with a one-page profile for a fictional student, Asha.

**Step 1 - the skeleton.** Create `profile.html` with the document skeleton: doctype, `html` with a `lang`
attribute, `head` with `meta charset` and a `title`, and an empty `body`. Open it. You should see a blank page and the
title in the tab. If the tab shows the file name instead, the `<title>` is missing.

**Step 2 - the heading and introduction.** Add an `<h1>` with her name and a paragraph about her. Refresh.

**Step 3 - a list of skills.** Add an `<h2>Skills</h2>` and a `<ul>` with three `<li>` items. Refresh and check that
the bullets appear.

**Step 4 - a link.** Add a paragraph with a link to the MDN HTML documentation using `<a href="https://...">`.
Click it to prove it works.

**Step 5 - inspect.** Press `F12`, open the *Elements* panel and hover over each node: the browser highlights the
matching part of the page. Open the *Console* panel: it should be empty. An error here (for example a failed file
request) is the first thing to read when something looks wrong.

## The finished page

The example below is the result of the five steps. Compare it with your own file line by line.

## Real-world connection

The same loop (change, save, refresh, inspect) is used for every front-end task, from a landing page to a
dashboard. Learning to read the Elements and Console panels early saves hours later.

## Key takeaways

- Build in small steps and test after each one.
- The Elements panel shows what the browser understood; the Console panel shows what went wrong.
- A blank page, a missing title or missing bullets each point to a specific mistake you can look for.
""",
    code=[
        C(
            "Asha's profile page",
            """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Asha Verma - Profile</title>
</head>
<body>
  <h1>Asha Verma</h1>
  <p>I am a second-year student learning to build websites.</p>
  <h2>Skills</h2>
  <ul>
    <li>Writing HTML</li>
    <li>Testing in the browser</li>
    <li>Reading documentation</li>
  </ul>
  <p>Read more at <a href="https://developer.mozilla.org/en-US/docs/Web/HTML">the MDN HTML documentation</a>.</p>
</body>
</html>""",
            "The tab title is \"Asha Verma - Profile\". The page shows the name as a heading, an introduction, a \"Skills\" subheading with three bulleted items and a final sentence containing a clickable link.",
            "The link goes to an external site, so it is written with a full `https://` address. Links inside your own site use short relative addresses (module 4).",
            expect=[
                "document.title === 'Asha Verma - Profile'",
                "document.querySelectorAll('ul > li').length === 3",
                "document.querySelector('a').href === 'https://developer.mozilla.org/en-US/docs/Web/HTML'",
                "getComputedStyle(document.querySelector('li')).display === 'list-item'",
            ],
            responsive=True,
        )
    ],
    after="""
## Common mistakes and how to spot them

| Symptom | Likely cause |
|---|---|
| Page shows raw tags like `<h1>` | File saved as `.txt`, or the tags were typed inside a text node as `&lt;` |
| Strange characters such as `Ã©` | Missing `<meta charset="utf-8">` or the file is not saved as UTF-8 |
| Tab shows the file name | Missing `<title>` |
| Everything is bold or huge | An element was not closed |
""",
    links=[(MDN + "Learn_web_development/Core/Structuring_content/Structuring_documents", "Structuring documents (MDN Web Docs)")],
)

PRACTICE = L(
    "Practice: Your First Pages (Three Levels)",
    50,
    r"""
## How to use this lesson

Work through the levels in order. Create each page in your `module-01` folder, open it in the browser, then compare
with the solution. Each solution is a complete page.

## Level 1 - Beginner: a recipe card

Write a page titled `Recipe Card` with an `h1` (the dish), a paragraph describing it and a `<hr>`.

**Success criteria:** correct document skeleton, one `h1`, one paragraph, one horizontal rule.

## Level 2 - Intermediate: your timetable

Write a page with an `h1`, an `h2` for each of two days and, under each day, a list of three subjects. Add one
comment explaining the structure.

**Success criteria:** two `h2` elements, two `ul` elements with three `li` each, a comment in the source.

## Level 3 - Advanced: debug the broken page

The page below is broken in four places: a missing `lang`, a misnested pair of tags, an unclosed paragraph and a
missing `title`. Fix it, then explain each fix in a comment.

```html
<!DOCTYPE html>
<html>
<head><meta charset="utf-8"></head>
<body>
  <h1>Club <em>News</h1></em>
  <p>First item
  <p>Second item</p>
</body>
</html>
```

**Success criteria:** the corrected page has `lang`, a `title`, correctly nested tags and two closed paragraphs.
""",
    code=[
        C(
            "Level 1 solution: recipe card",
            """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Recipe Card</title>
</head>
<body>
  <h1>Masala Omelette</h1>
  <p>A quick breakfast with eggs, onion, green chilli and coriander.</p>
  <hr>
</body>
</html>""",
            "A heading, one paragraph and a horizontal line.",
            expect=["document.querySelectorAll('h1').length === 1", "document.querySelectorAll('hr').length === 1", "document.title === 'Recipe Card'"],
            responsive=True,
        ),
        C(
            "Level 2 solution: timetable",
            """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>My Timetable</title>
</head>
<body>
  <!-- One h2 per day; each day lists its subjects -->
  <h1>My Timetable</h1>
  <h2>Monday</h2>
  <ul>
    <li>Mathematics</li>
    <li>Physics</li>
    <li>English</li>
  </ul>
  <h2>Tuesday</h2>
  <ul>
    <li>Chemistry</li>
    <li>Computer Science</li>
    <li>History</li>
  </ul>
</body>
</html>""",
            "Title \"My Timetable\", two day headings and two bulleted lists of three subjects each.",
            expect=["document.querySelectorAll('h2').length === 2", "document.querySelectorAll('ul').length === 2",
                    "[...document.querySelectorAll('ul')].every(u => u.children.length === 3)"],
            responsive=True,
        ),
        C(
            "Level 3 solution: the fixed page",
            """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <!-- fix 1: added lang above and a title here -->
  <title>Club News</title>
</head>
<body>
  <!-- fix 2: tags are closed in the reverse order they were opened -->
  <h1>Club <em>News</em></h1>
  <!-- fix 3: every paragraph is closed -->
  <p>First item</p>
  <p>Second item</p>
</body>
</html>""",
            "A heading \"Club News\" with an italic \"News\" and two paragraphs.",
            expect=["document.documentElement.lang === 'en'", "document.title === 'Club News'",
                    "document.querySelector('h1 > em').textContent === 'News'", "document.querySelectorAll('body > p').length === 2"],
            responsive=True,
        ),
    ],
    links=[(MDN + "Web/HTML/Reference/Elements/ul", "The unordered list element (MDN Web Docs)")],
)

ASSESS = L(
    "Module 1 Quiz and Assignment",
    45,
    r"""
## About this assessment

The quiz checks the ideas of the module; the assignment asks you to build a page. Attempt both before reading the
answer key and the reference solution.
""",
    quiz=[
        Q("mcq", "Which language is responsible for the structure and meaning of a web page?", 0,
          "HTML describes what each part of the content is; CSS styles it and JavaScript adds behaviour.",
          options=["HTML", "CSS", "JavaScript", "HTTP"]),
        Q("truefalse", "A web page can be opened in a browser directly from a file on your computer.", True,
          "Browsers render local HTML files the same way they render files received from a server."),
        Q("mcq", "What does the closing tag of a paragraph look like?", 2, "A closing tag repeats the name with a slash.",
          options=["<p/>", "<end p>", "</p>", "<\\p>"]),
        Q("multi", "Which of these are void elements (no closing tag)?", [0, 2],
          "`br` and `img` have no content. `p` and `a` wrap content.", options=["<br>", "<p>", "<img>", "<a>"]),
        Q("short", "Which tag sets the text that appears in the browser tab?", "title",
          "The `<title>` element inside `<head>` supplies the tab title."),
        Q("output", "How many separate spaces are shown between the words in `<p>one     two</p>`?", "one",
          "The browser collapses a run of whitespace into a single space."),
        Q("fill", "Complete the attribute: <html ____=\"en\"> declares the language of the page.", "lang",
          "The `lang` attribute helps screen readers and search engines."),
        Q("debug", "Why does this look wrong? `<p>Hello <em>world</p></em>`", "The tags are misnested.",
          "The `em` must be closed before the `p`: `<p>Hello <em>world</em></p>`."),
    ],
    assignment=A(
        "Build a one-page personal site",
        "Create `about-me.html`, a complete page about you (or a fictional person) using only what you learned in this module.",
        ["Include the doctype, `html lang`, `meta charset` and a meaningful `title`.",
         "Use one `h1`, at least two `h2` sections, and at least three paragraphs.",
         "Include one unordered list with four items and one link to an external site.",
         "Add two comments that explain the structure.",
         "The page must open without errors in the browser console."],
        [("Valid document skeleton", 25), ("Correct headings and paragraphs", 25), ("List and link", 20),
         ("Comments", 10), ("No console errors and clean nesting", 20)],
        ["Build and test in steps.", "Use the Elements panel to check nesting."],
        C(
            "Assignment reference solution",
            """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>About Me - Ravi Kumar</title>
</head>
<body>
  <!-- Page structure: one h1, then two sections introduced by h2 -->
  <h1>Ravi Kumar</h1>
  <p>I am a first-year student who enjoys building small websites.</p>
  <h2>My interests</h2>
  <p>I like cricket, photography and solving logic puzzles.</p>
  <ul>
    <li>Cricket</li>
    <li>Photography</li>
    <li>Puzzles</li>
    <li>Cooking</li>
  </ul>
  <h2>Learning goals</h2>
  <p>This year I want to finish the HTML course and publish my first page.</p>
  <!-- The link points to the official documentation -->
  <p>Documentation: <a href="https://developer.mozilla.org/en-US/docs/Web/HTML">MDN HTML</a></p>
</body>
</html>""",
            "A page with a name heading, an interests section with a paragraph and a four-item list, a goals section and a documentation link.",
            expect=["document.querySelectorAll('h1').length === 1", "document.querySelectorAll('h2').length >= 2",
                    "document.querySelectorAll('p').length >= 3", "document.querySelectorAll('li').length === 4",
                    "document.querySelectorAll('a[href^=\"https://\"]').length === 1"],
            responsive=True,
        ),
    ),
)

MODULE = MOD(
    "Introduction to Web Development and HTML",
    "How the web delivers pages, what HTML is for, the anatomy of an element and your first complete pages.",
    [L1, L2, L3], PRACTICE, ASSESS,
)
