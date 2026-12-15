"""HTML-101 Module 8: Semantic HTML5 Elements."""

from h import A, C, L, MOD, Q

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
    "Why Semantics Matter: div and span Versus Meaningful Elements",
    40,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- explain what "semantic HTML" means and why it matters for people and software,
- tell when `div` and `span` are the right choice,
- replace generic containers with meaningful elements,
- read a page's landmarks using the accessibility tree.

## Meaning, not appearance

Semantic HTML means choosing the element that describes **what the content is**. A `<nav>` is navigation, a `<button>` is
something you press, a `<table>` is data. Browsers, search engines, screen readers and other programs understand these names
and give you features for free: buttons are focusable and respond to Enter and Space; `nav` becomes a landmark a screen-reader user can jump to.

The alternative is "div soup": `<div class="button" onclick="...">` that looks like a button but has no keyboard support, no role and no
meaning. You would have to rebuild everything the browser already provides.

## div and span

`<div>` is a generic block container and `<span>` a generic inline container. Both carry **no meaning**. They are right when
nothing else fits: a wrapper to apply CSS layout or to group elements for a script. Before using one, ask: "is there an element
with the right meaning?" (`header`, `nav`, `main`, `section`, `article`, `aside`, `footer`, `figure`, `time`, `ul`, ...).

| Content | Generic | Semantic |
|---|---|---|
| Site menu | `<div class="menu">` | `<nav>` |
| Page title area | `<div id="top">` | `<header>` |
| Standalone news story | `<div class="post">` | `<article>` |
| Press-to-act control | `<div onclick>` | `<button>` |
| Price list | `<div>` rows | `<table>` |

## The accessibility tree

Browsers build an accessibility tree from the DOM: each element gets a role (navigation, main, button), a name and states.
Screen readers read this tree. In Chrome open DevTools, *Elements*, then the *Accessibility* pane to see the role the browser assigns to the selected element.

## Step by step: refactor div soup

1. Start with a page made only of `div` elements with class names such as `top`, `menu`, `content`.
2. Replace each with the element that matches its job.
3. Check that the page looks the same (default styles are small) and has the same text.
4. Look at the landmark roles in the Accessibility pane.

## Real-world connection

Teams that refactor "div soup" often see better search rankings and fewer accessibility complaints, and developers
find the markup easier to read because element names document the structure.

## Key takeaways

- Choose elements for meaning; `div` and `span` are the last resort.
- Semantic elements bring behaviour and accessibility for free.
- The accessibility tree shows how assistive technology sees your page.
""",
    code=[
        C(
            "From div soup to semantic elements, with a landmark report",
            pg("Semantic refactor", """  <header id="top"><h1>Community News</h1>
    <nav id="menu" aria-label="Main"><a href="#news">News</a> <a href="#about">About</a></nav>
  </header>
  <main id="content">
    <article id="news"><h2>Library extends hours</h2><p>The library now opens until 8 pm.</p></article>
    <section id="about"><h2>About us</h2><p>A volunteer newsletter.</p></section>
  </main>
  <footer id="foot"><p><small>&copy; 2027 Community News</small></p></footer>
  <ul id="report"></ul>
  <script>
    const roles = { HEADER: 'banner', NAV: 'navigation', MAIN: 'main', ARTICLE: 'article', FOOTER: 'contentinfo' };
    document.querySelectorAll('header, nav, main, article, footer').forEach(function (el) {
      const li = document.createElement('li');
      li.textContent = el.tagName.toLowerCase() + ' -> ' + roles[el.tagName];
      document.getElementById('report').appendChild(li);
    });
  </script>"""),
            "A heading with a menu, a news article, an About section and a footer, followed by a list that reports each landmark element and its role: header -> banner, nav -> navigation, main -> main, article -> article, footer -> contentinfo.",
            "The report is generated from a lookup table of default roles. In DevTools' Accessibility pane the same roles appear (a `header` is a `banner` only when it is not inside `article` or `section`).",
            expect=[
                "document.querySelectorAll('#report li').length === 5",
                "document.querySelector('#report li:nth-child(2)').textContent === 'nav -> navigation'",
                "document.querySelectorAll('main').length === 1",
                "document.querySelector('main > article') && document.querySelector('main > section')",
                "document.querySelector('header > nav[aria-label=Main]') !== null",
            ],
            responsive=True,
        ),
        C(
            "A div that looks like a button versus a real button",
            pg("Real button", """  <h1>Buttons</h1>
  <div id="fake" style="display:inline-block;padding:.4rem .8rem;border:1px solid #333">Save (div)</div>
  <button id="real" type="button">Save (button)</button>
  <p id="msg"></p>
  <script>
    document.getElementById('real').addEventListener('click', function () {
      document.getElementById('msg').textContent = 'Saved with a real button';
    });
  </script>"""),
            "A bordered \"Save (div)\" box and a normal \"Save (button)\" button. Press Tab: only the real button receives focus. Pressing Enter or Space on it shows \"Saved with a real button\".",
            "The `div` cannot be focused with the keyboard unless you add `tabindex`, a role and key handlers yourself. The `button` does all of it.",
            expect=[
                "document.getElementById('real').tabIndex === 0 && document.getElementById('fake').tabIndex === -1",
                "document.getElementById('real').click(); return document.getElementById('msg').textContent === 'Saved with a real button'",
                "document.getElementById('real').type === 'button' && document.getElementById('real').matches('button')",
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Using `div` with a click handler instead of `button` (or `a` for navigation).
- Using heading elements to make text big.
- Repeating the same semantic element many times for decoration, e.g. 10 `header`s.

## Check your understanding

1. Name three things a real `button` gives you that a `div` does not.
2. When is `div` the correct choice?
""",
    links=[(MDN + "Glossary/Semantics", "Semantics (MDN Web Docs glossary)"),
           (MDN + "Learn_web_development/Core/Structuring_content/Structuring_documents", "Structuring documents (MDN Web Docs)")],
)

L2 = L(
    "Page Landmarks: header, nav, main, footer and aside",
    40,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- build a page skeleton with `header`, `nav`, `main`, `aside` and `footer`,
- explain which landmarks may appear once and which may repeat,
- label repeated landmarks,
- avoid common nesting mistakes.

## The page skeleton

HTML5 added elements for the regions of a page. Assistive technology exposes them as **landmarks** so a visitor can jump
straight to "main" or "navigation".

| Element | Role | Notes |
|---|---|---|
| `<header>` | Introductory content: logo, title, nav | Page `header` is a banner landmark; inside `article`/`section` it is just a heading group |
| `<nav>` | Major navigation block | Label it when there are several |
| `<main>` | The central content unique to this page | Exactly one visible `main` per page |
| `<aside>` | Related but separate content (sidebar, tips) | Complementary landmark |
| `<footer>` | Closing information: copyright, contacts | Page `footer` is the contentinfo landmark |

A typical skeleton:

```html
<body>
  <header>...site name and nav...</header>
  <main>
    <h1>Page title</h1>
    <article>...</article>
    <aside>...</aside>
  </main>
  <footer>...</footer>
</body>
```

## Rules to remember

- One `main` per page, never inside `header`, `footer`, `nav`, `article` or `aside`.
- `header` and `footer` can be used inside `article` and `section` for that part's own heading or author information.
- Do not put `main` content outside `main`: every visitor who jumps to "main" should find the real content.
- `aside` is about *relevance*, not position: a sidebar of links to other sections belongs in `nav`, an author's note belongs in `aside`.

## Step by step: build the skeleton of a school page

1. Write `header` with a site name and `nav aria-label="Main"`.
2. Open `main` with the page's `h1`.
3. Add an `aside` with "Quick facts" inside `main` after the primary content.
4. Add `footer` with contact details and a copyright line.
5. Open DevTools, Accessibility pane, and confirm the landmark roles.

## Real-world connection

Accessibility auditors check for exactly one `main`, one banner and one contentinfo. Content management systems
generate this skeleton for you in the theme's template so editors only fill in `main`.

## Key takeaways

- `header`, `nav`, `main`, `aside`, `footer` give a page navigable landmarks.
- One `main` per page; label repeated landmarks.
- Choose by meaning, not by visual position.
""",
    code=[
        C(
            "A complete page skeleton with a landmark audit script",
            pg("Maple School", """  <a href="#main" id="skip">Skip to main content</a>
  <header><p><strong>Maple School</strong></p>
    <nav aria-label="Main"><a href="#main">Home</a> <a href="#facts">Facts</a></nav>
  </header>
  <main id="main">
    <h1>Welcome to Maple School</h1>
    <p>We teach grades 1 to 10 with small classes and a strong science programme.</p>
    <aside id="facts" aria-labelledby="facts-h"><h2 id="facts-h">Quick facts</h2><ul><li>Founded 1998</li><li>600 students</li></ul></aside>
  </main>
  <footer><p>Contact: <a href="mailto:office@maple.example">office@maple.example</a></p></footer>
  <p id="audit"></p>
  <script>
    const count = (sel) => document.querySelectorAll(sel).length;
    const bad = document.querySelector('main').closest('header, footer, nav, article, aside');
    document.getElementById('audit').textContent =
      'main: ' + count('main') + ', banner: ' + count('body > header') + ', contentinfo: ' + count('body > footer') +
      ', main misplaced: ' + (bad ? 'yes' : 'no');
  </script>"""),
            "A skip link, a header with the school name and menu, a main area with a heading, a paragraph and a boxed list of quick facts, a footer with an email link and an audit sentence \"main: 1, banner: 1, contentinfo: 1, main misplaced: no\".",
            "The audit checks the three landmark counts and that `main` is not nested inside another landmark.",
            expect=[
                "document.getElementById('audit').textContent === 'main: 1, banner: 1, contentinfo: 1, main misplaced: no'",
                "document.querySelector('aside').getAttribute('aria-labelledby') === 'facts-h' && document.getElementById('facts-h')",
                "document.querySelector('main').parentElement === document.body",
                "document.querySelector('#skip').getAttribute('href') === '#main' && document.querySelector('main#main')",
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Two `main` elements (one hidden is allowed with `hidden`, but avoid it).
- Wrapping the whole page in one `<header>`.
- Using `aside` just to float content to the side.

## Check your understanding

1. Which landmark would a visitor jump to to skip repeated menus?
2. Can an `article` have its own `header` and `footer`? Explain.
""",
    links=[(MDN + "Web/HTML/Reference/Elements/main", "The main element (MDN Web Docs)"),
           (MDN + "Web/HTML/Reference/Elements/aside", "The aside element (MDN Web Docs)")],
)

L3 = L(
    "Sectioning Content: article, section, figure and Heading Structure",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- choose between `article`, `section` and `div`,
- nest articles and sections with a sensible heading hierarchy,
- use `address`, `time`, `figure` and `hgroup` appropriately,
- decide whether a block deserves a heading.

## article versus section

- **`<article>`**: self-contained content that would make sense on its own or in a feed: a blog post, a news story, a forum
  comment, a product card.
- **`<section>`**: a thematic group of content that usually has a heading: "Features" and "Pricing" on a landing page.
- **`<div>`**: when neither fits and you only need a styling or scripting wrapper.

Test: "could this be syndicated or posted elsewhere by itself?" Then it is an `article`. "Is it one part of a larger
document with its own heading?" Then it is a `section`. A `section` without a heading is almost always a `div`.

## Headings inside sections

Each `article` or `section` normally starts with its own heading one level below its parent's. A news page with an `h1`
for the page may have `h2` for each article, and an article's sub-parts use `h3`. Do not reset to `h1` inside articles:
browsers do not implement the "outline algorithm", so levels must be correct by hand.

## Supporting elements

- `<address>` marks contact information for its nearest `article` or the page owner (not any postal address).
- `<time datetime>` gives machine-readable dates, which feeds, search engines and calendars use.
- `<figure>` and `<figcaption>` wrap an illustration with its caption.
- `<hgroup>` groups a heading with a subtitle or tagline so that the subtitle is not read as a separate heading.

## Step by step: a news page

1. `main` with the page `h1` "Campus news".
2. Three `article` elements, each with an `h2`, a `time`, a paragraph and a `footer` with the author.
3. A `section` titled "Archive" with a list of links.
4. Check heading order with the outline script from module 3.

## Real-world connection

RSS readers, search engines and "reader mode" detect `article` elements to extract the main text. Landing-page templates
are built from `section`s so that editors can reorder blocks.

## Key takeaways

- `article` stands alone; `section` is a headed theme; `div` is generic.
- Headings inside articles and sections continue the page hierarchy.
- `address`, `time`, `figure` and `hgroup` add meaning to small pieces.
""",
    code=[
        C(
            "A news page with articles, a section and heading-order check",
            pg("Campus news", """  <header><h1>Campus news</h1></header>
  <main>
    <article id="a1">
      <header><h2>Robotics club wins regional round</h2><p>By <a href="#">Meera Das</a>, <time datetime="2027-02-10">10 February 2027</time></p></header>
      <p>The robotics club beat 14 teams with a line-following robot built in the school lab.</p>
      <h3>What comes next</h3>
      <p>The national round takes place in April.</p>
      <footer><address>Contact the editor: <a href="mailto:news@campus.example">news@campus.example</a></address></footer>
    </article>
    <article id="a2">
      <header><h2>Library opens late on Fridays</h2><p><time datetime="2027-02-08">8 February 2027</time></p></header>
      <p>Starting this month the library stays open until 8 pm.</p>
    </article>
    <section id="archive" aria-labelledby="arch-h">
      <h2 id="arch-h">Archive</h2>
      <ul><li><a href="#">January 2027</a></li><li><a href="#">December 2026</a></li></ul>
    </section>
  </main>
  <p id="check"></p>
  <script>
    const levels = [...document.querySelectorAll('h1,h2,h3,h4,h5,h6')].map(h => Number(h.tagName[1]));
    let ok = true; for (let i = 1; i < levels.length; i++) if (levels[i] > levels[i - 1] + 1) ok = false;
    document.getElementById('check').textContent = 'Headings: ' + levels.join('') + (ok ? ' (no skipped levels)' : ' (skipped levels)');
  </script>"""),
            "A page title, two news articles (each with its own heading, date and text; the first with a sub-heading, author link and a footer containing a contact address) and an \"Archive\" section with two links. The last line reads \"Headings: 12322 (no skipped levels)\".",
            "The headings in document order are h1, h2, h3, h2, h2: the script prints them joined as `12322`.",
            expect=[
                "document.getElementById('check').textContent === 'Headings: 12322 (no skipped levels)'",
                "document.querySelectorAll('article').length === 2 && document.querySelector('article > header > h2')",
                "document.querySelector('section').getAttribute('aria-labelledby') === 'arch-h'",
                "document.querySelectorAll('time[datetime]').length === 2",
                "document.querySelector('article footer address a').href.startsWith('mailto:')",
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Using `section` as a styling wrapper without a heading.
- Using `h1` in every article.
- Using `address` for any postal address in the text (it is for contact information of the page or article owner).

## Check your understanding

1. A product card in a shop grid: `article`, `section` or `div`? Why?
2. Why must you manage heading levels yourself inside `article`?
""",
    links=[(MDN + "Web/HTML/Reference/Elements/article", "The article element (MDN Web Docs)"),
           (MDN + "Web/HTML/Reference/Elements/section", "The section element (MDN Web Docs)")],
)

PRACTICE = L(
    "Practice: Refactoring and Building Semantic Pages (Three Levels)",
    55,
    r"""
## How to use this lesson

Build each page, check the landmarks in the Accessibility pane and compare with the solution.

## Level 1 - Beginner: label the regions

Rewrite a page made of `div`s (header area, menu, content, footer) using the correct semantic elements.

**Success criteria:** `header`, `nav`, `main`, `footer`, no `div`.

## Level 2 - Intermediate: a blog page

A blog index with two `article` elements (each with `h2`, `time` and paragraph) and an `aside` of "Popular tags".

**Success criteria:** two articles, one aside inside main, valid heading order.

## Level 3 - Advanced: a landing page

A landing page with `header`, labelled `nav`, `main` containing three `section` elements with headings, a `figure` with caption and a `footer`.

**Success criteria:** exactly one `main`; every `section` has a heading; `figure` with `figcaption`.
""",
    code=[
        C(
            "Level 1 solution",
            pg("Refactored", """  <header><h1>Zen Cafe</h1></header>
  <nav aria-label="Main"><a href="#m">Menu</a> <a href="#v">Visit</a></nav>
  <main id="m"><p>Fresh coffee and snacks every day.</p></main>
  <footer><p>Open 8 am to 8 pm</p></footer>"""),
            "The same cafe page with landmarks.",
            expect=["document.querySelector('header') && document.querySelector('nav') && document.querySelector('main') && document.querySelector('footer')",
                    "document.querySelectorAll('div').length === 0"],
            responsive=True,
        ),
        C(
            "Level 2 solution",
            pg("Blog", """  <header><h1>Code Notes</h1></header>
  <main>
    <article><h2>Learning HTML</h2><p><time datetime="2027-03-01">1 March 2027</time></p><p>Start small and test often.</p></article>
    <article><h2>Why alt text matters</h2><p><time datetime="2027-03-05">5 March 2027</time></p><p>It helps everyone who cannot see the image.</p></article>
    <aside aria-labelledby="tags"><h2 id="tags">Popular tags</h2><ul><li>html</li><li>accessibility</li></ul></aside>
  </main>"""),
            "A blog with two posts and a tag list.",
            expect=["document.querySelectorAll('main > article').length === 2", "document.querySelector('main > aside') !== null",
                    "document.querySelectorAll('article time[datetime]').length === 2"],
            responsive=True,
        ),
        C(
            "Level 3 solution",
            pg("Learn Web", """  <header><h1>Learn Web</h1>
    <nav aria-label="Main"><a href="#features">Features</a> <a href="#pricing">Pricing</a></nav>
  </header>
  <main>
    <section id="features" aria-labelledby="f-h"><h2 id="f-h">Features</h2>
      <figure><img alt="Illustration of a browser window" width="200" height="120" src="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='200' height='120'%3E%3Crect width='200' height='120' fill='%230b5394'/%3E%3C/svg%3E"><figcaption>A browser window.</figcaption></figure>
    </section>
    <section id="pricing" aria-labelledby="p-h"><h2 id="p-h">Pricing</h2><p>Free for students.</p></section>
    <section aria-labelledby="c-h"><h2 id="c-h">Contact</h2><p>Write to us.</p></section>
  </main>
  <footer><p><small>&copy; 2027 Learn Web</small></p></footer>"""),
            "A landing page with three sections and a captioned picture.",
            expect=["document.querySelectorAll('main').length === 1", "[...document.querySelectorAll('section')].every(s => s.querySelector('h2'))",
                    "document.querySelector('figure figcaption')"],
            responsive=True,
        ),
    ],
)

ASSESS = L(
    "Module 8 Quiz and Assignment",
    45,
    r"""
## About this assessment

Complete the quiz, then build the assignment.
""",
    quiz=[
        Q("mcq", "Which element should wrap the unique central content of a page?", 1, "`main`, once per page.", options=["<section>", "<main>", "<article>", "<div>"]),
        Q("truefalse", "A `div` conveys the same meaning as `nav`.", False, "`div` has no meaning; `nav` is a landmark."),
        Q("mcq", "A self-contained blog post is best marked up as ...", 2, "An `article` could stand alone.", options=["<section>", "<aside>", "<article>", "<span>"]),
        Q("multi", "Which of these are landmark elements?", [0, 1, 3], "`header`, `nav` and `footer` are landmarks; `span` is not.", options=["<header>", "<nav>", "<span>", "<footer>"]),
        Q("short", "Which element groups a figure with its caption?", "figure", "`figure` with `figcaption`."),
        Q("fill", "The element for related but separate content such as a sidebar is called ____.", "aside", "`aside` is the complementary landmark."),
        Q("output", "How many `main` elements should a page have?", "1", "Exactly one visible main."),
        Q("debug", "A page has `<div onclick=\"save()\">Save</div>`. Which element should replace the div?", "button", "A `button` brings focus, keyboard use and role."),
    ],
    assignment=A(
        "Build the semantic structure of a news portal",
        "Create `portal.html`, a news portal front page with correct semantic structure.",
        ["Page `header` with site name and a labelled `nav` (at least four links).",
         "Exactly one `main` containing the page `h1`.",
         "At least three `article`s, each with an `h2`, a `time` with `datetime` and a paragraph.",
         "One `section` with its own heading listing the archive links.",
         "One `aside` with \"Most read\" (a list).",
         "A page `footer` with an `address` and a copyright line; a working skip link."],
        [("Landmarks used correctly", 30), ("Articles and sections", 25), ("Heading hierarchy", 15), ("Accessibility details (skip link, labels)", 20), ("No console errors", 10)],
        ["Sketch the regions before coding.", "Use the Accessibility pane to confirm landmarks."],
        C(
            "Assignment reference solution",
            pg("The Daily Campus", """  <a class="skip" href="#main">Skip to main content</a>
  <header><p><strong>The Daily Campus</strong></p>
    <nav aria-label="Main"><ul><li><a href="#main">Home</a></li><li><a href="#sports">Sports</a></li><li><a href="#arts">Arts</a></li><li><a href="#archive">Archive</a></li></ul></nav>
  </header>
  <main id="main">
    <h1>Today on campus</h1>
    <article><h2>Science fair opens</h2><p><time datetime="2027-03-10">10 March 2027</time></p><p>Forty projects are on show in the main hall.</p></article>
    <article id="sports"><h2>Football final on Friday</h2><p><time datetime="2027-03-11">11 March 2027</time></p><p>The match starts at 4 pm.</p></article>
    <article id="arts"><h2>Drama club announces auditions</h2><p><time datetime="2027-03-12">12 March 2027</time></p><p>Everyone is welcome.</p></article>
    <section id="archive" aria-labelledby="ah"><h2 id="ah">Archive</h2><ul><li><a href="#">February 2027</a></li><li><a href="#">January 2027</a></li></ul></section>
    <aside aria-labelledby="mr"><h2 id="mr">Most read</h2><ol><li>Science fair opens</li><li>Football final on Friday</li></ol></aside>
  </main>
  <footer><address>Editor: <a href="mailto:editor@campus.example">editor@campus.example</a></address><p><small>&copy; 2027 The Daily Campus</small></p></footer>"""),
            "A news front page with a menu, three dated articles, an archive section, a most-read aside and a footer with the editor's address.",
            expect=["document.querySelectorAll('body > header').length === 1 && document.querySelector('body > header nav[aria-label]')",
                    "document.querySelectorAll('main').length === 1 && document.querySelector('main > h1')",
                    "document.querySelectorAll('main > article').length >= 3 && [...document.querySelectorAll('article')].every(a => a.querySelector('h2') && a.querySelector('time[datetime]'))",
                    "document.querySelector('main > section h2') && document.querySelector('main > aside h2')",
                    "document.querySelector('footer address') && document.querySelector('footer small')",
                    "document.querySelector('.skip').getAttribute('href') === '#main'"],
            responsive=True,
        ),
    ),
)

MODULE = MOD(
    "Semantic HTML5 Elements",
    "Semantics versus generic containers, page landmarks, article and section, and a semantic news portal.",
    [L1, L2, L3], PRACTICE, ASSESS,
)
