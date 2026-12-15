"""HTML-101 Module 3: Text Formatting, Headings and Paragraphs."""

from h import A, C, L, MOD, Q

MDN = "https://developer.mozilla.org/en-US/docs/"

L1 = L(
    "Headings and Document Outline: Writing Content With a Clear Hierarchy",
    40,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- choose the correct heading level (`h1` to `h6`) for each part of a page,
- build an outline that makes sense when read without any styling,
- explain why headings must express structure, not font size,
- check a page's outline in the browser.

## Headings are a table of contents

HTML offers six heading levels. `h1` is the title of the page, `h2` marks its main sections, `h3` marks subsections
of an `h2`, and so on. Think of a textbook: the book title, the chapter titles, the section titles. Nobody skips from
a chapter title straight to a sub-sub-section.

Screen-reader users often navigate by headings alone: they ask the software for a list of headings and jump to the
one they want. Search engines also use headings to understand what a page is about. So headings are not a styling
tool. If you want smaller text, use CSS; if you want a new subsection, use the next heading level.

### Rules of thumb

| Rule | Why |
|---|---|
| One `h1` per page that names the page's subject | Gives the page a single clear title |
| Do not skip levels (`h2` then `h4`) | Skipped levels make the outline confusing |
| Headings describe the content that follows | The list of headings should work as a summary |
| Never use a heading just to make text bold or big | Use CSS for appearance |

## Step by step: outlining a page before writing it

1. Write the page title (`h1`): "Community Library Guide".
2. List the main sections (`h2`): "Opening hours", "Borrowing rules", "Events".
3. Under "Borrowing rules" add subsections (`h3`): "Loan periods", "Fines".
4. Write the headings first, check that they read like a sensible outline, then add paragraphs under each.

## Real-world connection

Documentation sites, news articles and government portals all rely on strict heading hierarchies so that readers
(and assistive technology) can skim. Teams often add an automated check to their pipeline that fails when a page has
two `h1` elements or a skipped level.

## Key takeaways

- Headings express structure: `h1` for the page, `h2` for sections, `h3` for subsections.
- Do not skip levels and do not choose a level for its size.
- Read only the headings of your page: if they do not tell the story, restructure.
""",
    code=[
        C(
            "A guide with a clean heading outline",
            """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Community Library Guide</title>
</head>
<body>
  <h1>Community Library Guide</h1>
  <h2>Opening hours</h2>
  <p>We are open every day except public holidays.</p>
  <h2>Borrowing rules</h2>
  <h3>Loan periods</h3>
  <p>Books can be kept for three weeks.</p>
  <h3>Fines</h3>
  <p>Late books cost one rupee per day.</p>
  <h2>Events</h2>
  <p>Story hour is every Saturday morning.</p>
</body>
</html>""",
            "A large title, then three section headings; the second section has two smaller subsection headings, each followed by a paragraph. Default browser styling makes each level progressively smaller.",
            "Run the check from the *Console* panel to print the outline: `[...document.querySelectorAll('h1,h2,h3')].map(h => h.tagName + ' ' + h.textContent)`.",
            expect=[
                "document.querySelectorAll('h1').length === 1",
                "[...document.querySelectorAll('h1,h2,h3')].map(h => h.tagName).join(',') === 'H1,H2,H2,H3,H3,H2'",
                "parseFloat(getComputedStyle(document.querySelector('h1')).fontSize) > parseFloat(getComputedStyle(document.querySelector('h2')).fontSize)",
                "parseFloat(getComputedStyle(document.querySelector('h2')).fontSize) > parseFloat(getComputedStyle(document.querySelector('h3')).fontSize)",
            ],
            responsive=True,
        ),
        C(
            "A script that lists the outline and finds skipped levels",
            """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Outline checker</title>
</head>
<body>
  <h1>Report</h1>
  <h2>Summary</h2>
  <h4>Details (skips h3)</h4>
  <h2>Appendix</h2>
  <ol id="outline"></ol>
  <p id="verdict"></p>
  <script>
    const levels = [...document.querySelectorAll('h1,h2,h3,h4,h5,h6')];
    let previous = 0, skipped = [];
    levels.forEach(function (h) {
      const level = Number(h.tagName[1]);
      if (previous && level > previous + 1) skipped.push(h.textContent);
      previous = level;
      const li = document.createElement('li');
      li.textContent = h.tagName + ': ' + h.textContent;
      document.getElementById('outline').appendChild(li);
    });
    document.getElementById('verdict').textContent =
      skipped.length ? 'Skipped levels near: ' + skipped.join(', ') : 'Outline is fine';
  </script>
</body>
</html>""",
            "Four headings are listed in an ordered list, followed by the sentence \"Skipped levels near: Details (skips h3)\".",
            "The script compares each heading level with the previous one. A level that jumps by more than one is reported. This is the same idea an accessibility checker uses.",
            expect=[
                "document.querySelectorAll('#outline li').length === 4",
                "document.getElementById('verdict').textContent === 'Skipped levels near: Details (skips h3)'",
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Using `h3` because it "looks right" under an `h1`.
- Putting the site name in an `h1` on every page instead of the page's own title.
- Styling a `<p><b>Title</b></p>` instead of using a heading.

## Check your understanding

1. What would a screen-reader user hear if every heading on a page were an `h4`?
2. A designer wants a small heading under the main title. Which HTML level do you choose and how do you make it small?
""",
    links=[(MDN + "Web/HTML/Reference/Elements/Heading_Elements", "Heading elements (MDN Web Docs)")],
)

L2 = L(
    "Paragraphs, Line Breaks, Quotations and Preformatted Text",
    40,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- structure running text with paragraphs and know when a line break is justified,
- mark block quotations and short quotations correctly,
- show text where spacing matters with `pre`,
- add thematic breaks and understand how the browser treats whitespace.

## Paragraphs

The `<p>` element holds one paragraph. The browser adds space above and below it and wraps the lines to fit the
window. Because whitespace in the source is collapsed, pressing Enter twice in your editor does **not** create a gap.
Each new idea gets a new `<p>`.

Use `<br>` only where a line break is part of the content: an address, a poem, a signature. Do not use a stack of
`<br>` elements to create vertical space: that is a styling job for CSS margins.

```html
<p>Lakeside School<br>14 Garden Road<br>Pune 411001</p>
```

## Quotations

- `<blockquote>` marks a longer quotation taken from another source. Its optional `cite` attribute holds the source URL.
  Browsers usually indent it.
- `<q>` marks a short quotation inside a sentence. Browsers add the quotation marks for you.
- `<cite>` names the title of the work being referred to.

Marking quotations lets search engines and assistive technology know the text is someone else's words.

## Preformatted text and thematic breaks

`<pre>` preserves spaces and line breaks exactly as typed and uses a monospace font. It is perfect for code listings,
ASCII tables and poems whose layout matters. For code inside it, wrap the text in `<code>`. `<hr>` draws a thematic break
between two topics; it expresses a change of subject, not a decorative line.

## Step by step: a short article

1. Start with an `h1` and an introductory paragraph.
2. Add a `blockquote` with a `cite` attribute for a quotation from an expert, followed by a `<p>` crediting the source with `<cite>`.
3. Use `<q>` inside a paragraph for a few quoted words.
4. Add a `<pre><code>` block showing a short code snippet exactly as typed.
5. Insert an `<hr>` before the closing remarks.

## Real-world connection

News sites, blogs and documentation all rely on these elements. A documentation page showing a command-line example uses
`pre` and `code`; a news article uses `blockquote` for pull quotes, and publishers use `cite` to credit sources.

## Key takeaways

- One idea per `<p>`; blank lines in the source do nothing.
- `<br>` is content (addresses, poems); CSS creates spacing.
- Use `blockquote`, `q` and `cite` for quotations; use `pre` where whitespace is meaningful.
""",
    code=[
        C(
            "Article with quotations and preformatted text",
            """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Why we test in the browser</title>
</head>
<body>
  <h1>Why we test in the browser</h1>
  <p>Our team agrees that a page is only finished when it works for real people,
     not only when the code looks right.</p>
  <blockquote cite="https://example.com/interview">
    <p>Open the page, press the keys a visitor would press, and see what happens.</p>
  </blockquote>
  <p>&mdash; <cite>Interview with a front-end lead</cite></p>
  <p>As one tester put it, the rule is <q>if you did not look at it, it is not tested</q>.</p>
  <h2>Address of the lab</h2>
  <p>Web Lab<br>22 Station Road<br>Chennai 600001</p>
  <hr>
  <h2>Command to start the local server</h2>
<pre><code>cd my-site
python -m http.server 8000</code></pre>
</body>
</html>""",
            "A heading and paragraph, an indented quotation followed by a credit with the title in italics, a sentence containing a short quotation in quotation marks, a three-line address, a horizontal line and a monospace block with two lines of commands that keep their line break.",
            "The quotation marks around the `q` text and the indentation of the `blockquote` are added by the browser, not typed. The `pre` block preserves the newline between the two commands.",
            expect=[
                "getComputedStyle(document.querySelector('pre')).whiteSpace.startsWith('pre')",
                "getComputedStyle(document.querySelector('pre')).fontFamily.includes('monospace')",
                "document.querySelector('blockquote').getAttribute('cite') === 'https://example.com/interview'",
                "parseFloat(getComputedStyle(document.querySelector('blockquote')).marginLeft) > 0",
                "document.querySelector('pre code').textContent.includes('\\n')",
                "getComputedStyle(document.querySelector('q'), '::before').content.length > 0",
                "document.querySelectorAll('p br').length === 2",
            ],
            responsive=True,
        )
    ],
    after="""
## Common mistakes

- Using `<br><br>` instead of paragraphs.
- Using `blockquote` only to indent text.
- Forgetting that leading spaces inside `<pre>` are shown: indent the closing tag carefully.

## Check your understanding

1. When is `<br>` the right tool? Give two examples.
2. Why does `<pre>` show two lines when the same text in `<p>` shows one?
""",
    links=[(MDN + "Web/HTML/Reference/Elements/blockquote", "The block quotation element (MDN Web Docs)"),
           (MDN + "Web/HTML/Reference/Elements/pre", "The preformatted text element (MDN Web Docs)")],
)

L3 = L(
    "Inline Text Semantics: Emphasis, Code, Abbreviations, Dates and Special Characters",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- distinguish importance (`strong`) from emphasis (`em`) and from purely visual styling (`b`, `i`),
- mark code, keyboard input, abbreviations, time and edits with the right elements,
- insert special characters with character references,
- choose an element for its meaning first and its appearance second.

## Inline elements describe a phrase

Block elements such as `p` and `h2` start on a new line. Inline elements sit inside a line of text and mark up a few
words. The important ones:

| Element | Meaning | Default look |
|---|---|---|
| `<strong>` | Strong importance, seriousness or urgency | Bold |
| `<em>` | Stress emphasis (changes how a sentence is read aloud) | Italic |
| `<mark>` | Highlighted for reference (a search hit) | Yellow background |
| `<small>` | Side comments and legal text | Smaller |
| `<code>` | A fragment of computer code | Monospace |
| `<kbd>` | Keyboard input the user should type | Monospace |
| `<abbr title="...">` | An abbreviation, with its expansion | Dotted underline |
| `<time datetime="...">` | A date or time in machine-readable form | Plain |
| `<del>` / `<ins>` | Removed / added text | Strikethrough / underline |
| `<sub>` / `<sup>` | Subscript / superscript | Lowered / raised |

`<b>` and `<i>` still exist for text that is offset without extra importance (a product name, a foreign word) but
`strong` and `em` should be your default. Meaning matters because screen readers and search engines use it.

## Character references

Some characters cannot be typed directly because HTML reserves them. Write `&lt;` for `<`, `&gt;` for `>` and
`&amp;` for `&`. Others are simply easier to write as a name: `&copy;` (©), `&mdash;` (—), `&nbsp;` (a space that does
not break). Always declare `<meta charset="utf-8">` so that characters such as `é` or `₹` can be typed directly.

## Step by step: a product notice

1. Write a paragraph announcing a price change; mark the old price with `<del>` and the new price with `<ins>`.
2. Mark the closing date with `<time datetime="2027-01-31">`.
3. Add an `<abbr title="Frequently Asked Questions">FAQ</abbr>` reference.
4. Show the shortcut with `<kbd>Ctrl</kbd> + <kbd>P</kbd>`.
5. Add a copyright line with `&copy;` in `<small>`.

## Real-world connection

Online shops use `del`/`ins` for sale prices, help centres use `kbd` for shortcuts, and news sites use `time` so that
search engines can show correct publication dates.

## Key takeaways

- Choose elements for meaning: `strong` and `em` rather than `b` and `i`.
- `time`, `abbr`, `code`, `kbd`, `del` and `ins` add information a plain `<span>` cannot.
- Use character references for reserved characters and declare UTF-8.
""",
    code=[
        C(
            "Inline semantics in a sale notice",
            """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Winter sale notice</title>
</head>
<body>
  <h1>Winter sale</h1>
  <p><strong>Important:</strong> the sale ends on
     <time datetime="2027-01-31">31 January 2027</time>.</p>
  <p>Notebook price: <del>&#8377;120</del> <ins>&#8377;90</ins></p>
  <p>Water: H<sub>2</sub>O. Area: 5 m<sup>2</sup>.</p>
  <p>Read the <abbr title="Frequently Asked Questions">FAQ</abbr> before ordering.</p>
  <p>To print the receipt press <kbd>Ctrl</kbd> + <kbd>P</kbd>.</p>
  <p>Write <code>&lt;p&gt;</code> to start a paragraph.</p>
  <p>Searching for "notebook": a <mark>notebook</mark> was found.</p>
  <p><small>&copy; 2027 Campus Store &mdash; prices include tax.</small></p>
</body>
</html>""",
            "A sale heading; a bold \"Important:\" sentence with a date; the old price crossed out next to the new price underlined; H2O with a lowered 2 and m2 with a raised 2; FAQ with a dotted underline; Ctrl and P in a monospace style; the literal text <p> in code; a yellow-highlighted word; and a small copyright line with a dash.",
            "The `datetime` attribute is for machines (a standard format: year-month-day); the visible text is for people. `&lt;p&gt;` displays the characters `<p>` rather than starting a paragraph.",
            expect=[
                "getComputedStyle(document.querySelector('strong')).fontWeight >= 600",
                "getComputedStyle(document.querySelector('del')).textDecorationLine.includes('line-through')",
                "getComputedStyle(document.querySelector('ins')).textDecorationLine.includes('underline')",
                "document.querySelector('time').dateTime === '2027-01-31'",
                "document.querySelector('abbr').title === 'Frequently Asked Questions'",
                "document.querySelector('code').textContent === '<p>'",
                "getComputedStyle(document.querySelector('mark')).backgroundColor !== 'rgba(0, 0, 0, 0)'",
                "document.querySelector('small').textContent.includes('\\u00a9')",
                "getComputedStyle(document.querySelector('sup')).verticalAlign === 'super'",
            ],
            responsive=True,
        )
    ],
    after="""
## Common mistakes

- Wrapping long passages in `strong`; importance loses meaning when everything is important.
- Using `<i>` for emphasis (use `em`) or for icons (use proper accessible techniques, module 10).
- Writing `<` directly in text and wondering why content disappears.

## Check your understanding

1. When would you choose `em` over `strong`?
2. What problem does the `datetime` attribute solve?
""",
    links=[(MDN + "Web/HTML/Reference/Elements/time", "The time element (MDN Web Docs)"),
           (MDN + "Web/HTML/Reference/Elements/abbr", "The abbreviation element (MDN Web Docs)")],
)

PRACTICE = L(
    "Practice: Structuring Articles and Notices (Three Levels)",
    50,
    r"""
## How to use this lesson

Create each page in your `module-03` folder, open it in the browser, then compare with the solution.

## Level 1 - Beginner: a club announcement

Write a page with an `h1`, two `h2` sections ("When" and "Where") and one paragraph under each. Mark the event date with `time`.

**Success criteria:** correct heading levels, a `time` element with `datetime`.

## Level 2 - Intermediate: a news item

Write a short article with one `blockquote` and its credit using `cite`, a sentence containing `q`, a `pre` block with two lines of text and
a three-line address with `br`.

**Success criteria:** `blockquote`, `cite`, `q`, `pre`, two `br` elements.

## Level 3 - Advanced: a price list with edits

Write a price list page: three products with `del`/`ins` for changed prices, `abbr` for "GST", `sup` for a footnote number and a
footnote paragraph in `small`. Make sure heading levels never skip.

**Success criteria:** three `del` and three `ins`, one `abbr`, one `sup`, one `small`, headings `h1,h2` only.
""",
    code=[
        C(
            "Level 1 solution: club announcement",
            """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Chess Club Announcement</title>
</head>
<body>
  <h1>Chess Club Announcement</h1>
  <h2>When</h2>
  <p>Our first meeting is on <time datetime="2027-02-06">6 February 2027</time> at 4 pm.</p>
  <h2>Where</h2>
  <p>We meet in Room 12 of the Science Block.</p>
</body>
</html>""",
            "A title, a \"When\" section with the date and a \"Where\" section with the room.",
            expect=["document.querySelectorAll('h2').length === 2", "document.querySelector('time').dateTime === '2027-02-06'"],
            responsive=True,
        ),
        C(
            "Level 2 solution: news item",
            """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Library Reopens</title>
</head>
<body>
  <h1>Library Reopens</h1>
  <p>The town library welcomed readers back on Monday.</p>
  <blockquote cite="https://example.com/librarian">
    <p>Every shelf is back, and so are the reading groups.</p>
  </blockquote>
  <p>&mdash; <cite>The head librarian</cite></p>
  <p>Visitors called the new reading room <q>calm and bright</q>.</p>
<pre>Mon-Fri   9:00 - 18:00
Saturday  9:00 - 13:00</pre>
  <p>Library<br>5 Park Street<br>Kochi 682001</p>
</body>
</html>""",
            "A news headline, a quotation with its credit, a sentence with a short quotation, a two-line timetable that keeps its alignment and a three-line address.",
            expect=["document.querySelector('blockquote').hasAttribute('cite')", "document.querySelector('cite')", "document.querySelector('q')",
                    "document.querySelector('pre').textContent.split('\\n').length === 2", "document.querySelectorAll('br').length === 2"],
            responsive=True,
        ),
        C(
            "Level 3 solution: price list with edits",
            """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Stationery Price List</title>
</head>
<body>
  <h1>Stationery Price List</h1>
  <h2>Products</h2>
  <p>Notebook: <del>&#8377;60</del> <ins>&#8377;50</ins></p>
  <p>Pen set: <del>&#8377;90</del> <ins>&#8377;80</ins></p>
  <p>Geometry box: <del>&#8377;150</del> <ins>&#8377;130</ins><sup>1</sup></p>
  <h2>Notes</h2>
  <p><small><sup>1</sup> Prices include <abbr title="Goods and Services Tax">GST</abbr>.</small></p>
</body>
</html>""",
            "Three products with a crossed-out old price and a new price, then a notes section with a small footnote.",
            expect=["document.querySelectorAll('del').length === 3", "document.querySelectorAll('ins').length === 3",
                    "document.querySelector('abbr').title === 'Goods and Services Tax'", "document.querySelectorAll('sup').length === 2",
                    "[...document.querySelectorAll('h1,h2,h3,h4,h5,h6')].every(h => ['H1', 'H2'].includes(h.tagName))"],
            responsive=True,
        ),
    ],
)

ASSESS = L(
    "Module 3 Quiz and Assignment",
    45,
    r"""
## About this assessment

Answer the quiz first, then build the assignment. Read the answer key and reference solution only afterwards.
""",
    quiz=[
        Q("mcq", "How many `h1` elements should a typical page have?", 1, "One `h1` names the page's subject.", options=["None", "One", "One per section", "Six"]),
        Q("truefalse", "It is acceptable to use `h4` directly after `h2` as long as it looks right.", False, "Skipping levels breaks the outline; use `h3` and style it with CSS."),
        Q("mcq", "Which element marks a long quotation from another source?", 2, "`blockquote` is for block-level quotations; `q` is for short inline ones.", options=["<q>", "<cite>", "<blockquote>", "<quote>"]),
        Q("multi", "Which elements show an edit to a price?", [0, 1], "`del` marks removed text and `ins` marks added text.", options=["<del>", "<ins>", "<em>", "<br>"]),
        Q("short", "Which element keeps spaces and line breaks exactly as typed?", "pre", "`pre` preserves whitespace and uses a monospace font."),
        Q("fill", "To show the characters <p> in a page you write &____;p&gt;.", "lt", "`&lt;` is the character reference for `<`."),
        Q("output", "What does the browser display for `<p>a     b</p>`? (use single spaces)", "a b", "Runs of whitespace collapse into one space."),
        Q("debug", "A developer wrote `<b>Warning</b>` to mark a serious warning. What element is better?", "strong", "`strong` expresses importance; `b` is only visual."),
    ],
    assignment=A(
        "Publish a one-page news bulletin",
        "Create `bulletin.html`, a school news bulletin that uses headings, paragraphs and inline semantics correctly.",
        ["One `h1`, at least three `h2` sections and no skipped levels.",
         "At least one `blockquote` with `cite` and a credit line using `cite`.",
         "A `time` element with a valid `datetime`.",
         "At least one `del`/`ins` pair, one `abbr`, one `kbd` and one `code`.",
         "A `pre` block and an address using `br`.",
         "A copyright line in `small` using a character reference."],
        [("Heading outline", 20), ("Quotations and preformatted text", 20), ("Inline semantics used correctly", 30), ("Character references and metadata", 15), ("No console errors, valid nesting", 15)],
        ["Plan the headings first.", "Check the Elements panel for nesting."],
        C(
            "Assignment reference solution",
            """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Greenfield School Bulletin</title>
</head>
<body>
  <h1>Greenfield School Bulletin</h1>
  <h2>Sports day</h2>
  <p>Sports day takes place on <time datetime="2027-03-12">12 March 2027</time>.</p>
  <blockquote cite="https://example.com/principal">
    <p>Every child will run, jump or cheer.</p>
  </blockquote>
  <p>&mdash; <cite>The principal</cite></p>
  <h2>Fees</h2>
  <p>Transport fee: <del>&#8377;800</del> <ins>&#8377;700</ins> per month.</p>
  <p>Ask the <abbr title="Parent Teacher Association">PTA</abbr> for details.</p>
  <h2>Computer lab</h2>
  <p>To save your work press <kbd>Ctrl</kbd> + <kbd>S</kbd>. Use <code>&lt;h1&gt;</code> for the page title.</p>
<pre>Mon  Python
Tue  HTML</pre>
  <p>Greenfield School<br>3 Lake Road<br>Mysuru 570001</p>
  <p><small>&copy; 2027 Greenfield School</small></p>
</body>
</html>""",
            "A bulletin with three sections: dated sports-day news with a quotation, a fee change and abbreviation, and computer-lab tips with a timetable, followed by the address and a copyright line.",
            expect=["document.querySelectorAll('h1').length === 1 && document.querySelectorAll('h2').length >= 3",
                    "document.querySelector('blockquote[cite]') && document.querySelector('cite')",
                    "/^\\d{4}-\\d{2}-\\d{2}$/.test(document.querySelector('time').dateTime)",
                    "document.querySelector('del') && document.querySelector('ins') && document.querySelector('abbr[title]') && document.querySelector('kbd') && document.querySelector('code')",
                    "document.querySelector('pre') && document.querySelectorAll('br').length >= 2",
                    "document.querySelector('small').textContent.includes('\\u00a9')"],
            responsive=True,
        ),
    ),
)

MODULE = MOD(
    "Text Formatting, Headings and Paragraphs",
    "Heading hierarchy, paragraphs, quotations, preformatted text, inline semantics and character references.",
    [L1, L2, L3], PRACTICE, ASSESS,
)
