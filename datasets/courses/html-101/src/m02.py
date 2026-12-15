"""HTML-101 Module 2: HTML Document Structure and Basic Elements."""

from h import A, C, L, MOD, Q

MDN = "https://developer.mozilla.org/en-US/docs/"

L1 = L(
    "The Document Skeleton: Doctype, html, head and body",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- write the five-part skeleton of every HTML page from memory and explain the job of each part,
- explain what the doctype does and what "quirks mode" is,
- decide what belongs in `<head>` and what belongs in `<body>`,
- explain why `lang` and `charset` matter for real users,
- predict the document tree the browser builds when you leave optional tags out.

## Why a skeleton at all?

In module 1 you wrote small pages and they worked. They worked because browsers are extremely forgiving: if you leave
something out, the parser guesses. A professional page does not rely on guesses. The skeleton below is the same for a
two-line page and for a bank's online portal, and every part of it exists for a reason you can name.

```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Notice Board - Greenfield High School</title>
</head>
<body>
  ...visible content...
</body>
</html>
```

Read it as a sentence: *"This is an HTML5 document, written in English; its settings are text encoding, mobile
scaling and a title; its visible content follows."*

## The doctype

`<!DOCTYPE html>` is not an element and not a tag you can style. It is an instruction to the browser: "interpret this
file with the modern, standardised rules." Browsers carry two rendering modes. **Standards mode** follows the current
specifications. **Quirks mode** imitates the bugs of browsers from the late 1990s, so that ancient pages keep
working: box sizes are calculated differently, some table and image behaviours change, and CSS you copy from a modern
tutorial can behave in surprising ways. A page without a doctype lands in quirks mode. In JavaScript you can read the
mode from `document.compatMode`: `"CSS1Compat"` means standards mode and `"BackCompat"` means quirks mode.

The doctype must be the very first thing in the file (a comment before it is allowed by the spec, but a stray
character or a blank line holding text is not). The modern form is short, case-insensitive and has no version number:
HTML5 is a "living standard" and the same declaration is used for all of it.

## The html element and the lang attribute

`<html>` is the **root element**: every other element is its descendant. Give it a `lang` attribute whose value is a
language code such as `en`, `en-GB`, `hi` or `fr`. This single attribute is easy to forget and has real consequences:

- **Screen readers** choose the pronunciation rules. A French page read with an English voice is almost unintelligible.
- **Browsers** offer translation only when they know the source language, pick hyphenation dictionaries, choose
  correct quotation marks and run the right spell checker.
- **Search engines** use it to serve the page to the right audience.
- **Automated accessibility checks** (WCAG success criterion 3.1.1) fail a page whose language is not declared.

If one passage is in another language, put `lang` on that element only (`<span lang="fr">bonjour</span>`), which you
will practise in the next lesson.

## The head: information about the page

Everything in `<head>` is **metadata**: information *about* the document, not part of what the visitor reads. The head
can contain `<meta>`, `<title>`, `<link>`, `<style>`, `<script>` and `<base>`, and nothing else. In particular it
cannot contain a heading or a paragraph: if you put one there, the browser quietly closes the head and starts the body.
The two settings you should always write first are:

- `<meta charset="utf-8">` says how the bytes of the file are turned into characters. UTF-8 can represent every
  writing system, which is why it is the only encoding you should use. Without the declaration (and without a matching
  HTTP header) a browser may guess an old encoding, and the word "café" appears as "cafÃ©". Put it within the first
  1024 bytes of the file, before any text such as the title.
- `<meta name="viewport" content="width=device-width, initial-scale=1">` tells phone browsers to use the real screen
  width instead of pretending to be a 980-pixel desktop and shrinking everything. Without it a responsive design
  does not work on mobile. Module 2's next lesson goes through the other metadata.

`<title>` is required. It appears in the browser tab, in bookmarks, in history, in the window list and, most
importantly, as the blue headline of a search result. Screen reader users hear it first when a page loads, so it must be
specific: *"Notice Board - Greenfield High School"*, not *"Untitled"* or *"index"*.

## The body: what people see

`<body>` holds everything that is displayed: text, images, links, forms, tables. There is exactly one body per
document. Throughout the rest of the course almost every element you meet goes here.

## Optional tags and the tree the browser builds

The HTML specification lets you leave out some tags. You may omit the `<head>` and `<body>` start and end tags and the
`</html>` end tag because the parser **infers** them from the content. The result is exactly the same tree. Examples in
older books omit them; this course always writes them in full, because explicit structure is easier to read, easier to
review and never depends on the parser's reasoning. But you must understand the inference, because it explains
odd results: a stray `<p>` before the title will start the body early, and a `<title>` written after it ends up inside
the body.

The tree for the skeleton above is: `html` (root) has two children, `head` (with `meta`, `meta`, `title`) and `body`.
That tree is the **DOM**, and the *Elements* panel of your developer tools shows it. A reliable habit when a page
misbehaves is to look at the DOM rather than at your source: the DOM is what the browser actually believes.

## Step-by-step demonstration

1. Create `notice-board.html` and type the skeleton from memory, without copying. Use lower-case names and indent
   children by two spaces.
2. Open it and press `F12`. In the *Console* type `document.compatMode`; it must answer `"CSS1Compat"`.
3. Type `document.characterSet`; it should print `"UTF-8"`. Then delete the `<meta charset>` line, add the word
   "café" to the body, save and reload: depending on how you open the file you may see damaged characters. Restore the line.
4. Delete the first line (the doctype), reload and run `document.compatMode` again: it now prints `"BackCompat"`.
   Restore the doctype.
5. Remove the `<title>` and look at the tab: the browser shows the file name instead. Restore it.

## Real-world connection

When a content team audits a college website, "missing language attribute", "page has no title" and "page is in quirks
mode" are three of the most common findings, and each one is fixed by one line in a shared template. The skeleton
you write today is the template that a CMS such as WordPress, or a framework such as Next.js, generates for every page
on the site. A developer who can read it, and who can tell which part is at fault when a page shows garbled
characters or a phone shows a tiny desktop layout, is immediately useful on a real team.

## Key takeaways

- Every page has a doctype, an `html` root with `lang`, a `head` for metadata and a `body` for visible content.
- The doctype keeps the browser in standards mode; `document.compatMode` shows which mode is active.
- `charset` and `viewport` belong at the top of the head; the `title` must describe the page.
- The browser repairs and infers structure, so always check the DOM, not just your source.
""",
    code=[
        C(
            "A complete skeleton for a school notice board",
            """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Notice Board - Greenfield High School</title>
</head>
<body>
  <h1>Greenfield High School</h1>
  <p>Notice board for the week of 12 October.</p>
  <h2>Today</h2>
  <p>Parent-teacher meetings start at 2 pm in the main hall.</p>
</body>
</html>""",
            "The tab is titled \"Notice Board - Greenfield High School\". The page shows the school name as a large heading, a one-line paragraph, a smaller heading \"Today\" and the meeting announcement. Nothing from the head is displayed in the page.",
            "Only the body is rendered. The head holds three metadata items: the encoding, the viewport instruction and the title. The doctype keeps the page in standards mode.",
            expect=[
                "document.doctype !== null && document.doctype.name === 'html'",
                "document.compatMode === 'CSS1Compat'",
                "document.documentElement.lang === 'en'",
                "document.characterSet === 'UTF-8'",
                "document.head.children.length === 3 && document.head.children[0].tagName === 'META'",
                "document.querySelector('meta[name=viewport]').content === 'width=device-width, initial-scale=1'",
                "document.title === 'Notice Board - Greenfield High School'",
                "document.body.firstElementChild.tagName === 'H1'",
                "getComputedStyle(document.head).display === 'none'",
            ],
            responsive=True,
        ),
        C(
            "Quirks mode: the same page without a doctype",
            """<html lang="en">
<head>
  <meta charset="utf-8">
  <title>No doctype</title>
</head>
<body>
  <h1>Greenfield High School</h1>
  <p>This page has no doctype, so the browser uses quirks mode.</p>
</body>
</html>""",
            "It looks almost identical to a normal page, which is why the mistake goes unnoticed. The difference is internal: the browser reports quirks mode, so layout rules from the 1990s are applied.",
            "Open the console and type `document.compatMode`. The text is the same, but the rendering rules are not. Always start with the doctype.",
            expect=[
                "document.doctype === null",
                "document.compatMode === 'BackCompat'",
                "document.querySelector('h1').textContent === 'Greenfield High School'",
            ],
            responsive=True,
        ),
        C(
            "Leaving the optional tags out: what the parser infers",
            """<!DOCTYPE html>
<html lang="en">
<meta charset="utf-8">
<title>Inferred structure</title>
<h1>Where did head and body go?</h1>
<p>The parser inserted them for us.</p>""",
            "A heading and a paragraph are displayed, exactly as in a fully written page. In the developer tools the DOM contains a head with the meta and title elements and a body with the heading and paragraph, although none of those tags was typed.",
            "The parser starts the body at the first element that cannot live in the head (the `h1`). Writing the tags yourself removes any doubt about where the head ends.",
            expect=[
                "document.head !== null && document.head.querySelector('title') !== null",
                "document.head.querySelector('meta[charset]') !== null",
                "document.body.children.length === 2",
                "document.body.firstElementChild.tagName === 'H1'",
                "document.documentElement.children.length === 2",
                "document.documentElement.children[0] === document.head",
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Starting the file with text or an HTML comment that contains the word "doctype", or typing `<!DOCTYPE html5>`: the plain `<!DOCTYPE html>` is the correct and only form you need.
- Putting visible content (a heading, a paragraph) inside `<head>`: the browser ends the head early and your metadata that follows ends up in the body.
- Omitting `lang`, or writing the wrong code (`lang="english"`): use a real code such as `en`.
- Writing the `<title>` as "Home" on every page of a site: tabs, bookmarks and search results become indistinguishable.
- Typing text before `<meta charset>`, or saving the file in an encoding other than UTF-8.

## Check your understanding

1. A colleague says "the page looks fine without the doctype". What could still be wrong, and how would you prove it in the console?
2. Which three things in the head make a page work correctly on a phone and show the right characters?
3. If you write `<p>hello</p>` directly after `<title>` and before `<body>`, where does the paragraph end up and why?
""",
    links=[(MDN + "Web/HTML/Guides/Quirks_mode_and_standards_mode", "Quirks mode and standards mode (MDN Web Docs)"),
           (MDN + "Web/HTML/Reference/Elements/html", "The html element (MDN Web Docs)"),
           ("https://web.dev/learn/html/document-structure", "Document structure (web.dev Learn HTML)")],
)

L2 = L(
    "Metadata in the Head: Title, Description, Stylesheets, Scripts and Language",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- write a descriptive `title` and a `meta description` and explain where each one is used,
- link an external stylesheet and a favicon and say why the order of head content matters,
- load a script with `defer` and explain how it differs from a script that blocks the parser,
- declare the language of the page and of a passage inside it, including right-to-left text.

## The head is a control panel

The previous lesson introduced the head as metadata. This lesson goes through what a *real* page puts there. The head
is read by the browser, by search engines, by social-media link previewers, by assistive technology and by other
programs. Visitors never see it directly, yet it decides how fast the page appears, how it is found and how it behaves
on a phone.

## Title and description

The `<title>` is the most important single piece of metadata. Write it for a person scanning a list of twenty open tabs
or search results. A good pattern is *page name first, site name last*: "Fee Payment - Greenfield High School" tells
people more than "Greenfield High School - Fee Payment" when the tab is truncated to a few letters. Keep it under about
60 characters and unique per page.

`<meta name="description" content="...">` is a one- or two-sentence summary (about 150 characters). Search engines often
show it under the title. It is not displayed on the page and does not directly change ranking, but a clear description
earns clicks. Other `name` values you will see are `author`, `theme-color` (colours the browser's toolbar on a phone) and
`robots` (instructions for crawlers, for example `noindex` on a page you do not want listed). Social platforms read
`property="og:title"` and `property="og:description"` (the Open Graph protocol) to build the preview card when a link is
shared; they are optional enhancements.

## Linking other files: link

`<link>` connects the page to an external resource. It is a void element with a `rel` attribute that says what the
relationship is:

| `rel` value | What it does |
|---|---|
| `stylesheet` | Loads a CSS file: `<link rel="stylesheet" href="style.css">` |
| `icon` | The small image in the tab (favicon) |
| `canonical` | Tells search engines the preferred address of the page |
| `preload` | Asks the browser to fetch a critical file early |

A stylesheet in the head is **render-blocking** on purpose: the browser waits for it before painting, so that the
visitor never sees an unstyled flash. Because of this, link only the CSS you need and put it early in the head, after
`charset`, `viewport` and `title`.

A trick worth knowing: browsers ask a server for `/favicon.ico` automatically if no icon is declared, which causes an
error entry in logs and in the console. Declaring `<link rel="icon" href="data:,">` supplies an empty icon and silences
the request. A real site points `href` at an image file instead.

## Scripts: blocking, defer and async

A `<script src="app.js">` in the head normally **blocks the parser**: the browser stops building the page, downloads and
runs the script, and then continues. While it runs, the body does not exist yet, so a script that looks for a heading
finds nothing. Two attributes change that:

- `defer` downloads the file in parallel and runs it **after the document has been parsed**, in the order the scripts
  appear. This is the right choice for scripts that work with the page. Placing `<script defer src="...">` in the
  head is the modern replacement for the old habit of putting scripts at the end of the body.
- `async` runs the script as soon as it has downloaded, in any order. It suits independent scripts such as analytics.

Module scripts (`type="module"`) are deferred automatically. You will not write much JavaScript in this course, but you
must know where a script tag goes and what `defer` means; the example below proves it.

## Language declarations: lang and dir

`lang` is inherited: set on `<html>` it applies to everything, and set on an element it overrides for that element and
its children. A bilingual school page might declare `lang="en"` on the root and `lang="hi"` on a quoted Hindi phrase.
CSS can then target it with the `:lang()` selector, and a screen reader switches voice.

Some languages, such as Arabic, Hebrew and Urdu, are written right to left. The `dir` attribute controls direction:
`dir="rtl"`, `dir="ltr"` or `dir="auto"` (let the browser decide from the first strong character). Use `dir` together with
`lang` on the element that holds the passage. Never use CSS alone to reverse text direction: the direction of text is
*content*, not decoration.

## Step-by-step demonstration

1. Create a folder with `index.html` and `style.css`. In the stylesheet set `body { font-family: sans-serif;
   background: #f4f7fb; }`.
2. In `index.html` write the head in this order: `charset`, `viewport`, `title`, `description`, `theme-color`, the
   stylesheet link, the icon link.
3. Open the page and in the *Elements* panel confirm that the head matches. In *Network* check that `style.css` loaded
   once, and that no request for `favicon.ico` was made.
4. Add `<script defer src="app.js"></script>` with a script that changes the text of an element, then move the
   same tag to the end of the head without `defer` and watch it fail. The error message is the lesson.

## Real-world connection

A hospital appointment site must be reachable by people who read different languages, use screen readers and open pages
over slow mobile connections. The head is where it declares the language, keeps scripts from delaying the first paint and
writes search-result titles that say "Book a Blood Test - City Clinic" instead of "Home". Marketing teams routinely ask
developers to "fix the previews", which usually means checking the title, description and Open Graph tags in the head.

## Key takeaways

- Write a unique, specific title and a short description for every page.
- Link CSS early in the head; it is render-blocking by design.
- Use `defer` for page scripts and `async` only for independent ones; a blocking head script cannot see the body.
- Declare `lang` for the page and for passages in another language; use `dir` for right-to-left text.
""",
    code=[
        C(
            "A production-style head with stylesheet, description and icon",
            """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Fee Payment - Greenfield High School</title>
  <meta name="description" content="Pay term fees online, download receipts and see due dates for every class at Greenfield High School.">
  <meta name="theme-color" content="#0b5fa5">
  <meta property="og:title" content="Fee Payment - Greenfield High School">
  <link rel="canonical" href="https://www.example.com/fees">
  <link rel="icon" href="data:,">
  <link rel="stylesheet" href="style.css">
</head>
<body>
  <h1>Fee Payment</h1>
  <p class="lead">Term 2 fees are due on 30 November.</p>
</body>
</html>""",
            "A page with a pale blue background and a sans-serif font. The heading \"Fee Payment\" is dark blue, and the paragraph beneath it is slightly larger than normal text. None of the meta or link elements is visible; the tab shows the title.",
            "`style.css` is a separate file placed next to the page (it is listed below the example). The browser loads it before painting. The icon is the empty data address, so no `favicon.ico` request is made.",
            extra_files={"style.css": """body {
  font-family: Arial, Helvetica, sans-serif;
  background: #eef4fb;
  color: #1b2733;
  max-width: 40rem;
  margin: 2rem auto;
  padding: 0 1rem;
}
h1 { color: #0b5fa5; }
.lead { font-size: 1.25rem; }"""},
            expect=[
                "document.styleSheets.length === 1",
                "getComputedStyle(document.body).backgroundColor === 'rgb(238, 244, 251)'",
                "getComputedStyle(document.querySelector('h1')).color === 'rgb(11, 95, 165)'",
                "getComputedStyle(document.querySelector('.lead')).fontSize === '20px'",
                "document.querySelector('meta[name=description]').content.startsWith('Pay term fees online')",
                "document.querySelector('meta[name=theme-color]').content === '#0b5fa5'",
                "document.querySelector('link[rel=canonical]').href === 'https://www.example.com/fees'",
                "document.querySelector('link[rel=icon]').getAttribute('href') === 'data:,'",
                "document.head.querySelectorAll('meta').length === 5",
            ],
            responsive=True,
        ),
        C(
            "Blocking script versus defer",
            """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Script loading</title>
  <link rel="icon" href="data:,">
  <script src="blocking.js"></script>
  <script src="deferred.js" defer></script>
</head>
<body>
  <h1>Script loading</h1>
  <p id="report">Waiting for the scripts...</p>
</body>
</html>""",
            "A heading and a paragraph that reads \"Blocking script saw the body: no. Deferred script saw the heading: yes.\" The first script ran before the body existed, the second ran after the page was parsed.",
            "Both scripts are listed in the head. `blocking.js` stops the parser and finds `document.body` still empty (`null`). `deferred.js` waits until parsing is complete, so it can read the heading and write into the paragraph.",
            extra_files={
                "blocking.js": "window.blockingSawBody = document.body !== null;",
                "deferred.js": """const heading = document.querySelector('h1');
const report = document.querySelector('#report');
window.deferredSawHeading = heading !== null;
report.textContent = 'Blocking script saw the body: ' + (window.blockingSawBody ? 'yes' : 'no') +
  '. Deferred script saw the heading: ' + (heading ? 'yes' : 'no') + '.';""",
            },
            expect=[
                "window.blockingSawBody === false",
                "window.deferredSawHeading === true",
                "document.querySelector('#report').textContent === 'Blocking script saw the body: no. Deferred script saw the heading: yes.'",
                "document.querySelector('script[defer]').getAttribute('src') === 'deferred.js'",
                "document.head.querySelectorAll('script').length === 2",
            ],
            responsive=True,
        ),
        C(
            "Declaring language and direction for a multilingual notice",
            """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Welcome in three languages</title>
  <style>
    :lang(hi) { color: #7a2e00; }
    :lang(ar) { color: #0b5f3a; }
  </style>
</head>
<body>
  <h1>Welcome to Greenfield High School</h1>
  <p>Our front desk greets visitors in several languages.</p>
  <p lang="hi">आपका स्वागत है।</p>
  <p lang="ar" dir="rtl">أهلاً وسهلاً بكم</p>
  <p lang="fr">Bienvenue à notre école.</p>
</body>
</html>""",
            "An English heading and sentence, then three greetings. The Hindi greeting is brown, the Arabic greeting is green and is aligned to the right edge of the page because it is read right to left, and the French sentence uses the normal colour and direction.",
            "The page language is English. Each greeting declares its own `lang`; the Arabic one adds `dir=\"rtl\"`. The `:lang()` selector targets paragraphs by language, which would not be possible without the attribute.",
            expect=[
                "document.querySelector('p[lang=hi]').matches(':lang(hi)')",
                "getComputedStyle(document.querySelector('p[lang=hi]')).color === 'rgb(122, 46, 0)'",
                "getComputedStyle(document.querySelector('p[lang=ar]')).direction === 'rtl'",
                "(() => { const r = document.createRange(); r.selectNodeContents(document.querySelector('p[lang=ar]')); return r.getBoundingClientRect().right > document.body.getBoundingClientRect().right - 2; })()",
                "(() => { const r = document.createRange(); r.selectNodeContents(document.querySelector('p[lang=fr]')); return r.getBoundingClientRect().left < document.body.getBoundingClientRect().left + 2; })()",
                "getComputedStyle(document.querySelector('p[lang=fr]')).direction === 'ltr'",
                "document.querySelector('p[lang=fr]').matches(':lang(en)') === false",
                "document.querySelector('h1').matches(':lang(en)')",
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Using the same `title` on every page, or putting the site name first when the page name is what people need.
- Writing a description longer than two sentences, or copying the opening paragraph word for word.
- Putting a script that needs the page in the head without `defer` (or `type="module"`), then wondering why `querySelector` returns `null`.
- Marking a whole page `dir="rtl"` because one phrase is Arabic: set `dir` on the phrase's element only.
- Linking five stylesheets where one would do: each is a separate request that blocks rendering.

## Check your understanding

1. Why does a script in the head without `defer` see `document.body === null`, and what exactly does `defer` change?
2. Which element would you change if a search result showed "Untitled" for your page, and which if it showed the wrong snippet underneath?
3. Why is `dir` an HTML attribute rather than only a CSS property?
""",
    links=[(MDN + "Web/HTML/Reference/Elements/meta", "The meta element (MDN Web Docs)"),
           (MDN + "Web/HTML/Reference/Global_attributes/lang", "The lang global attribute (MDN Web Docs)"),
           ("https://www.w3.org/International/questions/qa-html-language-declarations", "Declaring language in HTML (W3C Internationalization)")],
)

L3 = L(
    "Block and Inline Content, div and span, and Character References",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- tell block-level and inline content apart and say how each behaves in the flow of a page,
- use `div` and `span` as neutral containers, and know when a more meaningful element is better,
- predict how the HTML parser repairs invalid nesting and omitted end tags,
- write special characters with character references and use comments safely.

## Two kinds of content flow

Open any page with no CSS and look at how elements stack. Some, like headings and paragraphs, start on a new line and
stretch across the whole width. Others, like `<strong>` or `<a>`, stay inside a line of text and only take the width
of their content. The first behaviour is **block** and the second is **inline**. Every element has a default `display`
value that decides it, and CSS can change it later.

| Behaviour | Starts a new line | Width | Typical elements |
|---|---|---|---|
| Block | yes | fills the container | `p`, `h1`-`h6`, `div`, `ul`, `li`, `table`, `section` |
| Inline | no | only as wide as its content | `a`, `strong`, `em`, `span`, `img`, `code` |

Blocks are the paragraphs and boxes of a page; inline elements are the words and phrases inside them. That gives the
most useful nesting rule of the beginner's toolbox: **inline elements go inside blocks, not the other way round.** A
`<strong>` inside a `<p>` is natural; a `<p>` inside a `<strong>` is invalid and the browser will not render it the way
you hope. Width and height only apply to blocks (and to replaced inline content such as images); vertical margins on a
plain inline element have no effect. You will return to this in the CSS course.

(The modern specification actually classifies elements by *content categories* such as "flow", "phrasing" and "heading"
content, and the terms block/inline describe default presentation. The nesting rules you need follow the categories,
and they are explained in the reference pages linked below.)

## Generic containers: div and span

Sometimes you need a wrapper that has no meaning of its own, usually to attach a `class` or `id` for styling or script.
HTML provides two:

- `<div>` is the generic **block** container,
- `<span>` is the generic **inline** container.

They are useful and necessary, but they say nothing about the content. A screen reader and a search engine learn nothing
from a `<div>`. Use them when no meaningful element fits, and prefer meaningful ones when one does: a list should be
a `ul`, a page region should be `header`, `nav`, `main` or `footer` (module 8), a highlighted word should be `mark` or
`strong` (module 3). The common phrase for pages made only of divs is "div soup", and it is a sign that semantics were skipped.

## How the parser repairs your mistakes

The HTML parser never refuses a document. When your markup breaks a rule, the parser applies precise recovery algorithms,
and every browser applies the same ones. A few that you will meet:

- **Implied end tags.** `<p>` is closed automatically when another block starts, so `<p>One<p>Two` is two paragraphs.
  The same goes for `<li>` after `<li>`.
- **Blocks inside a paragraph.** A `<div>` cannot sit inside a `<p>`. When the parser meets `<div>`, it closes the
  paragraph first; the later stray `</p>` then creates a new, empty paragraph. The tree is not what you wrote.
- **Missing table body.** In `<table><tr>...` the parser inserts `<tbody>` for you.
- **Unknown elements** are accepted as generic inline elements (they are called "undefined elements" in the spec) and are
  not an error, which is how custom elements can exist at all.

The lesson is not to memorise recovery rules but to adopt a habit: after writing a section, look at the *Elements* panel
and compare what the browser built to what you meant. Run the HTML validator (linked below) to be told exactly what is wrong.

## Character references

Some characters cannot be typed directly in markup because they have a meaning. The `<` starts a tag and `&` starts a
character reference. To show them as text, write a **character reference**:

| You want | Write | Notes |
|---|---|---|
| `<` | `&lt;` | "less than" |
| `>` | `&gt;` | "greater than" |
| `&` | `&amp;` | always escape an ampersand in text, also in URLs inside attributes |
| `"` | `&quot;` | needed inside a double-quoted attribute value |
| a non-breaking space | `&nbsp;` | glues two words together; never use it for layout |
| the copyright sign | `&copy;` | or just type it if the file is UTF-8 |
| the rupee sign | `&#8377;` | numeric reference by Unicode code point |

With a UTF-8 file you can type `é`, `€` or `₹` directly, and that is preferred: it is more readable. References are
necessary for the five characters above and useful for characters that are hard to type or invisible.
A non-breaking space is the classic example: `10&nbsp;kg` keeps the number and its unit on the same line.

## Comments

`<!-- like this -->` is a comment. It is not displayed but it is part of the file everyone can download, so never place
passwords, private notes or staff names in one. A comment is for explaining *why* ("fee table is generated by the
finance system") not *what*. Comments do not nest: the first `-->` ends the comment, whatever came before it.

## Step-by-step demonstration

1. In a new page write two paragraphs, a `div` with a class `box` that contains a paragraph and a `span` inside that
   paragraph. Open the DOM tree in the *Elements* panel and note which of them is displayed as block and which as inline.
2. Write `<p>Intro<div>Box</div></p>`, save and look at the DOM: count the paragraphs. You should find two, one of them empty.
3. Write the HTML sentence "Use the <p> element for paragraphs & the <div> element for boxes." with the correct references.
   Check that it shows `<p>` and `&` as text.
4. Add `Price: ₹500` and `500&nbsp;g`. Resize the window so the line wraps near "500 g" and notice that it never breaks there.

## Real-world connection

A student-fee page shows prices with a rupee sign, a quoted rule such as "fees are non-refundable" and a copyright line
in the footer. A developer who knows block/inline and character references produces that page correctly in any language
and any encoding, and the one who knows how the parser repairs markup can read a bug report ("the box appears below an
empty gap") and immediately suspect a `div` inside a `p`.

## Key takeaways

- Block elements start a new line and fill the width; inline elements flow inside text. Put inline inside block.
- `div` and `span` are neutral containers: use them only when no semantic element fits.
- The parser repairs invalid markup in defined ways: check the DOM and run a validator.
- Escape `<`, `>` and `&` with character references; use `&nbsp;` to glue words, never for spacing.
""",
    code=[
        C(
            "Block and inline behaviour with div and span",
            """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Block and inline</title>
  <style>
    .box { border: 2px solid #0b5fa5; padding: 0.5rem; }
    .tag { background: #fff3c4; }
  </style>
</head>
<body>
  <h1>Library news</h1>
  <p id="intro">The library opens at <span class="tag">8 am</span> and closes at <span class="tag">6 pm</span> on weekdays.</p>
  <div class="box">
    <p>Members may borrow <strong>five</strong> books at a time.</p>
  </div>
</body>
</html>""",
            "A heading, a sentence in which the two times have a pale yellow background and stay in the line of text, and below it a paragraph inside a box with a blue border. The box spans the full width of the page.",
            "The `span` elements sit inside the sentence; the `div` and the paragraphs each take a line and the full width of the body.",
            expect=[
                "getComputedStyle(document.querySelector('#intro')).display === 'block'",
                "getComputedStyle(document.querySelector('.tag')).display === 'inline'",
                "getComputedStyle(document.querySelector('.box')).display === 'block'",
                "getComputedStyle(document.querySelector('strong')).display === 'inline'",
                "Math.abs(document.querySelector('.box').getBoundingClientRect().width - document.body.getBoundingClientRect().width) < 1",
                "document.querySelectorAll('.tag')[0].getBoundingClientRect().top === document.querySelectorAll('.tag')[1].getBoundingClientRect().top",
                "document.querySelector('#intro').getBoundingClientRect().bottom <= document.querySelector('.box').getBoundingClientRect().top",
                "document.querySelector('.tag').getBoundingClientRect().width < 100",
            ],
            responsive=True,
        ),
        C(
            "Reading what the parser built",
            """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Parser repair</title>
</head>
<body>
  <h1>What the browser built</h1>
  <section id="t1"><p>One<p>Two</section>
  <section id="t2"><p>Intro<div>Box</div></p></section>
  <section id="t3"><ul><li>Apple<li>Mango</ul></section>
  <section id="t4"><table><tr><td>Cell</td></tr></table></section>
</body>
</html>""",
            "Four short sections of plain text: \"One\" and \"Two\", \"Intro\" and \"Box\", \"Apple\" and \"Mango\" and \"Cell\". You cannot see the repairs, but the DOM shows them: two paragraphs in the first section, a paragraph then a div then an empty paragraph in the second, two list items in the third, and a table body inserted into the fourth.",
            "None of the sections contains an error message, which is the danger: the browser quietly fixes the markup. Open the *Elements* panel to see the repaired tree.",
            expect=[
                "document.querySelectorAll('#t1 > p').length === 2",
                "document.querySelectorAll('#t2 > *').length === 3",
                "document.querySelector('#t2 > p:last-child').textContent === ''",
                "document.querySelector('#t2 > div').parentElement.id === 't2'",
                "document.querySelectorAll('#t3 li').length === 2",
                "document.querySelector('#t4 table > tbody > tr > td').textContent === 'Cell'",
            ],
            responsive=True,
        ),
        C(
            "Character references and comments",
            """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Fee notice</title>
</head>
<body>
  <!-- Fee amounts come from the finance office -->
  <h1>Library &amp; Laboratory Fee</h1>
  <p>Type the &lt;p&gt; tag for a paragraph and &lt;div&gt; for a box.</p>
  <p id="price">Fee: &#8377;500 for 10&nbsp;kg of materials.</p>
  <p>She said, &quot;Fees are not refundable.&quot;</p>
  <p>&copy; 2026 Greenfield High School</p>
</body>
</html>""",
            "The heading reads \"Library & Laboratory Fee\". The first paragraph shows the literal text <p> and <div> instead of creating elements. The price line shows the rupee sign and keeps \"10 kg\" together. The next line shows quotation marks and the last line begins with the copyright sign. The comment is not displayed.",
            "A character reference is replaced by the character it names while the page is parsed, so the page's text contains the real characters, not the reference.",
            expect=[
                "document.querySelector('h1').textContent === 'Library & Laboratory Fee'",
                "document.querySelectorAll('p')[0].textContent === 'Type the <p> tag for a paragraph and <div> for a box.'",
                "document.querySelectorAll('p')[0].children.length === 0",
                "document.querySelector('#price').textContent.includes('\\u20B9500')",
                "document.querySelector('#price').textContent.includes('10\\u00A0kg')",
                "document.querySelectorAll('p')[2].textContent === 'She said, \"Fees are not refundable.\"'",
                "document.querySelectorAll('p')[3].textContent === '\\u00A9 2026 Greenfield High School'",
                "(() => { const w = document.createTreeWalker(document.body, NodeFilter.SHOW_COMMENT); const n = w.nextNode(); return n !== null && n.nodeValue.trim() === 'Fee amounts come from the finance office'; })()",
                "document.body.innerText.includes('Fee amounts') === false",
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Putting a `<div>` or a heading inside a `<p>`: the paragraph is closed early and an empty one appears afterwards.
- Using `<br><br>` or a run of `&nbsp;` to create vertical or horizontal space: spacing is a CSS job.
- Using a `div` with a bold style instead of a heading, or a `span` instead of `strong`: it looks right but means nothing.
- Writing a raw `&` in text or in a URL (`?a=1&b=2`): write `&amp;`, or the browser may mis-read what follows.
- Leaving a secret ("test password: ...") in a comment.

## Check your understanding

1. Why does `<p>Intro<div>Box</div></p>` produce three elements in the DOM and not two?
2. A designer asks for the price "never to wrap between ₹ and the number". Which character reference or technique would you use, and why is it not a layout tool?
3. When is `div` the right choice, and when would a more specific element serve better?
""",
    links=[(MDN + "Web/HTML/Guides/Content_categories", "Content categories (MDN Web Docs)"),
           (MDN + "Web/HTML/Reference/Elements/div", "The div element (MDN Web Docs)")],
)

PRACTICE = L(
    "Practice: Skeletons, Heads and Repairs (Three Levels)",
    55,
    r"""
## How to use this lesson

Create each page in your `module-02` folder, open it, check the DOM in the *Elements* panel, and only then compare with
the solution. Each solution is a complete page that has been checked in a real browser.

## Level 1 - Beginner: a cafe landing page skeleton

Write `cafe.html` for "Sunrise Cafe". Use the complete skeleton with `lang="en"`, `charset`, `viewport`, a unique
`title` ("Sunrise Cafe - Breakfast and Coffee"), a `meta description` and a body with one `h1` (the cafe name), one
paragraph with the opening hours and an `<h2>Menu</h2>` heading followed by one paragraph.

**Success criteria:** doctype, `lang`, three head items beyond the description, one `h1` and one `h2`, a description of at
most about 160 characters, and the DOM shows standards mode.

## Level 2 - Intermediate: a library page with a stylesheet and a deferred script

Create `library.html` and two more files. `library.css` sets the body background to `#f7f3ea` and the colour of the `h1`
to `#7a3e00`. `library.js` (loaded with `defer`) writes the current year into a `<span id="year">` in the footer
paragraph, as in "(c) 2026 City Library". Add an empty icon so the page makes no `favicon.ico` request.

**Success criteria:** the stylesheet is linked in the head, the script has `defer`, the span's text is the current
four-digit year, the icon is declared and the console is empty.

## Level 3 - Advanced: repair a broken page without losing content

The page below has six faults: no doctype, no `lang`, a `<title>` in the body, a heading inside `<head>`, a `<div>`
inside a `<p>`, and a raw `&` in text. Rewrite it correctly and keep every word of the visible content.

```html
<html>
<head>
  <meta charset="utf-8">
  <h1>Riverside Clinic</h1>
</head>
<body>
  <title>Riverside Clinic</title>
  <p>Open daily 9 am - 5 pm <div>Walk-ins & appointments welcome</div></p>
</body>
</html>
```

**Success criteria:** doctype and `lang` present, the title in the head, the `h1` in the body, the `div` outside the
`p` (use two paragraphs or a div that contains a paragraph), `&amp;` used, and no empty paragraph in the DOM.
""",
    code=[
        C(
            "Level 1 solution: Sunrise Cafe skeleton",
            """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Sunrise Cafe - Breakfast and Coffee</title>
  <meta name="description" content="Sunrise Cafe serves fresh breakfast, filter coffee and baked snacks every morning from 7 am.">
</head>
<body>
  <h1>Sunrise Cafe</h1>
  <p>Open every day from 7 am to 3 pm.</p>
  <h2>Menu</h2>
  <p>Idli, dosa, fresh bread, filter coffee and seasonal fruit juices.</p>
</body>
</html>""",
            "The heading \"Sunrise Cafe\", an opening-hours paragraph, a \"Menu\" subheading and one paragraph listing the food. The tab shows the full title.",
            expect=[
                "document.compatMode === 'CSS1Compat'",
                "document.documentElement.lang === 'en'",
                "document.title === 'Sunrise Cafe - Breakfast and Coffee'",
                "document.querySelectorAll('h1').length === 1 && document.querySelectorAll('h2').length === 1",
                "document.querySelector('meta[name=description]').content.length <= 160",
                "document.querySelector('meta[name=viewport]') !== null && document.characterSet === 'UTF-8'",
            ],
            responsive=True,
        ),
        C(
            "Level 2 solution: library page with stylesheet and deferred script",
            """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Opening Hours - City Library</title>
  <meta name="description" content="Opening hours, borrowing rules and membership information for City Library.">
  <link rel="icon" href="data:,">
  <link rel="stylesheet" href="library.css">
  <script src="library.js" defer></script>
</head>
<body>
  <h1>City Library</h1>
  <p>Open Monday to Saturday, 9 am to 7 pm.</p>
  <p>&copy; <span id="year">year</span> City Library</p>
</body>
</html>""",
            "A cream-coloured page with a brown heading \"City Library\", the opening hours and a footer line that shows the copyright sign followed by the current year and the library name.",
            extra_files={
                "library.css": "body { background: #f7f3ea; font-family: Georgia, serif; }\nh1 { color: #7a3e00; }",
                "library.js": "document.querySelector('#year').textContent = String(new Date().getFullYear());",
            },
            expect=[
                "document.styleSheets.length === 1",
                "getComputedStyle(document.body).backgroundColor === 'rgb(247, 243, 234)'",
                "getComputedStyle(document.querySelector('h1')).color === 'rgb(122, 62, 0)'",
                "document.querySelector('script[defer]').getAttribute('src') === 'library.js'",
                "document.querySelector('#year').textContent === String(new Date().getFullYear())",
                "/^[0-9]{4}$/.test(document.querySelector('#year').textContent)",
                "document.querySelector('link[rel=icon]').getAttribute('href') === 'data:,'",
            ],
            responsive=True,
        ),
        C(
            "Level 3 solution: the repaired clinic page",
            """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Riverside Clinic</title>
</head>
<body>
  <h1>Riverside Clinic</h1>
  <p>Open daily 9 am - 5 pm</p>
  <div>
    <p>Walk-ins &amp; appointments welcome</p>
  </div>
</body>
</html>""",
            "The heading \"Riverside Clinic\", the opening hours and, below, the sentence \"Walk-ins & appointments welcome\". No content is lost and the DOM has no empty paragraph.",
            expect=[
                "document.compatMode === 'CSS1Compat'",
                "document.documentElement.lang === 'en'",
                "document.head.querySelector('title').textContent === 'Riverside Clinic'",
                "document.head.querySelector('h1') === null && document.body.querySelector('h1') !== null",
                "document.body.querySelector('title') === null",
                "[...document.querySelectorAll('p')].every(p => p.textContent.trim() !== '')",
                "document.querySelector('div > p').textContent === 'Walk-ins & appointments welcome'",
                "document.querySelectorAll('p').length === 2",
            ],
            responsive=True,
        ),
    ],
    links=[(MDN + "Web/HTML/Reference/Elements/head", "The head element (MDN Web Docs)")],
)

ASSESS = L(
    "Module 2 Quiz and Assignment: Clinic Information Page",
    50,
    r"""
## About this assessment

The quiz checks the structure and metadata ideas of this module; the assignment asks you to build a complete, well-formed
page with a proper head. Attempt both before opening the answer key and the reference solution, and run your page
through the W3C Nu HTML Checker at the end: a page with no errors is part of the grading.
""",
    quiz=[
        Q("mcq", "What does `document.compatMode` return for a page that has no doctype?", 1,
          "Without a doctype the browser uses quirks mode, reported as `BackCompat`. Standards mode is `CSS1Compat`.",
          options=["\"CSS1Compat\"", "\"BackCompat\"", "\"HTML5\"", "undefined"]),
        Q("mcq", "Which attribute on the root element helps screen readers choose the right pronunciation?", 2,
          "`lang` declares the language of the document; the others are not valid for this purpose.",
          options=["`charset`", "`dir`", "`lang`", "`title`"]),
        Q("multi", "Which of these elements can be placed directly inside `<head>`?", [0, 1, 3],
          "`title`, `meta` and `link` are metadata. A heading is visible content and belongs in the body.",
          options=["<title>", "<meta>", "<h1>", "<link>"]),
        Q("truefalse", "A script in the head without `defer` can safely read `document.body` and the elements inside it.", False,
          "A blocking script runs while the page is still being parsed, so the body does not exist yet."),
        Q("short", "Which meta tag makes a page use the real screen width on a phone? Give the `name` value.", "viewport",
          "`<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">`."),
        Q("mcq", "How does the parser treat `<p>One<div>Two</div></p>`?", 2,
          "A `div` cannot be inside a `p`: the paragraph is closed at the `div`, and the extra `</p>` creates an empty paragraph.",
          options=["It shows an error", "It nests the div inside the paragraph", "It closes the paragraph early and later creates an empty one", "It ignores the div"]),
        Q("fill", "To show a literal less-than sign in text you write `____`.", "&lt;",
          "`&lt;` is the character reference for `<`."),
        Q("output", "What does `document.querySelectorAll('p').length` print for `<p>A<p>B<p>C</section>` inside a section?", "3",
          "Each `<p>` start tag implicitly closes the previous paragraph, so there are three."),
        Q("debug", "A page shows `cafÃ©` instead of `café`. Which line is most likely missing from the head?", "<meta charset=\"utf-8\">",
          "Without a declared UTF-8 encoding the browser may decode the bytes with an older encoding, so the accent turns into two odd characters."),
    ],
    assignment=A(
        "Build a clinic information page with a complete head",
        "Create `clinic.html` (plus `clinic.css`) for the fictional Riverside Clinic. The page must be a well-formed, accessible document that a search engine and a screen reader can understand, using only the elements of modules 1 and 2.",
        ["Start with the doctype and `html lang=\"en\"`; the head must contain charset, viewport, a unique title (under 60 characters) and a meta description of 80 to 160 characters.",
         "Link an external stylesheet `clinic.css` that sets a background colour and the colour of the `h1`, and declare an empty icon (`data:,`).",
         "The body has one `h1`, two `h2` sections (Opening hours, Contact), at least three paragraphs and no more than one empty line of whitespace between them.",
         "Include one `span` that wraps a phone number and one passage in another language marked with its own `lang` attribute (for example a Hindi greeting).",
         "Use character references for an ampersand, a less-than sign shown as text and a non-breaking space between a number and its unit (for example 20&nbsp;minutes).",
         "Add one comment explaining a structural choice. The page must produce no console error and the W3C Nu HTML Checker must report no errors."],
        [("Document skeleton, doctype and lang", 20), ("Head: title, description, viewport, charset", 20), ("Stylesheet link and icon", 15),
         ("Body structure and headings", 15), ("Language attribute and character references", 20), ("Valid markup, comment, no console errors", 10)],
        ["Write the head first and check the DOM before adding body content.",
         "For the description count characters: about two short sentences is enough.",
         "`&nbsp;` is written between the number and the unit with no spaces around it."],
        C(
            "Assignment reference solution: Riverside Clinic",
            """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Opening Hours and Contact - Riverside Clinic</title>
  <meta name="description" content="Opening hours, walk-in times and contact details for Riverside Clinic, your neighbourhood family doctor.">
  <link rel="icon" href="data:,">
  <link rel="stylesheet" href="clinic.css">
</head>
<body>
  <!-- Two h2 sections under one h1 keep the page outline simple -->
  <h1>Riverside Clinic</h1>
  <p>A family clinic for check-ups, vaccinations &amp; minor treatments. The typical wait is under 20&nbsp;minutes.</p>
  <p lang="hi">आपका स्वागत है।</p>

  <h2>Opening hours</h2>
  <p>Monday to Saturday, 9 am to 5 pm. Closed on public holidays.</p>

  <h2>Contact</h2>
  <p>Call us on <span class="phone">022 5550 1234</span> or write &lt;care@example.com&gt; for an appointment.</p>
</body>
</html>""",
            "A pale page with a dark teal heading \"Riverside Clinic\", an introduction that shows \"&\" and keeps \"20 minutes\" together, a Hindi welcome line, an \"Opening hours\" section and a \"Contact\" section with the phone number highlighted and the address shown inside angle brackets as text.",
            extra_files={"clinic.css": """body {
  font-family: Arial, Helvetica, sans-serif;
  background: #f1f8f7;
  color: #17302c;
  max-width: 42rem;
  margin: 2rem auto;
  padding: 0 1rem;
}
h1 { color: #0d5c55; }
.phone { font-weight: bold; background: #ffe9a8; }"""},
            expect=[
                "document.compatMode === 'CSS1Compat' && document.documentElement.lang === 'en'",
                "document.title.length < 60",
                "document.querySelector('meta[name=description]').content.length >= 80 && document.querySelector('meta[name=description]').content.length <= 160",
                "document.querySelector('meta[name=viewport]') !== null && document.characterSet === 'UTF-8'",
                "document.styleSheets.length === 1 && getComputedStyle(document.body).backgroundColor === 'rgb(241, 248, 247)'",
                "getComputedStyle(document.querySelector('h1')).color === 'rgb(13, 92, 85)'",
                "document.querySelector('link[rel=icon]').getAttribute('href') === 'data:,'",
                "document.querySelectorAll('h1').length === 1 && document.querySelectorAll('h2').length === 2",
                "document.querySelectorAll('p').length >= 3",
                "document.querySelector('.phone').tagName === 'SPAN'",
                "document.querySelector('p[lang=hi]').matches(':lang(hi)')",
                "document.body.textContent.includes('&') && document.body.textContent.includes('<care@example.com>')",
                "document.body.textContent.includes('20\\u00A0minutes')",
                "(() => { const w = document.createTreeWalker(document.body, NodeFilter.SHOW_COMMENT); return w.nextNode() !== null; })()",
            ],
            responsive=True,
        ),
    ),
)

MODULE = MOD(
    "HTML Document Structure and Basic Elements",
    "The anatomy of a complete page: doctype, root element, head metadata, body content, block and inline flow, parser behaviour and character references.",
    [L1, L2, L3], PRACTICE, ASSESS,
)
