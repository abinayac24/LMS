"""CSS-101 Module 2: CSS Selectors and Specificity."""

from h import A, C, L, MOD, Q

MDN = "https://developer.mozilla.org/en-US/docs/"


def pg(title, body, style="", extra=""):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>{extra}
  <style>
{style}
  </style>
</head>
<body>
{body}
</body>
</html>"""


L1 = L(
    "Basic Selectors: Type, Class, ID, Universal and Grouping",
    40,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- select elements by tag, class, id and with the universal selector,
- group selectors to share declarations,
- combine a type and a class in one compound selector,
- choose between classes and ids for styling.

## The selector is the question; the block is the answer

A selector picks the elements a rule applies to. Four basic kinds:

| Selector | Example | Matches |
|---|---|---|
| Type | `p` | Every `<p>` |
| Class | `.note` | Every element with `class="note"` (including among several classes) |
| ID | `#logo` | The one element with `id="logo"` |
| Universal | `*` | Every element |

A **compound selector** has no spaces and means "all of these at once": `p.note` is a paragraph that also has the class `note`; `a.btn.primary` needs both classes.
A **selector list** uses commas to apply one block to several selectors: `h1, h2, h3 { font-family: Georgia; }`.

## Classes for styling, ids for hooks

A class can be reused on any number of elements and combined (`class="card featured"`), which makes it the main styling tool. An id must be unique. Styling by id works but its
high specificity (next lesson) makes it hard to override later; most teams style with classes and reserve ids for fragment links, labels and script hooks.

## Naming classes

Name classes for **what the element is**, not what it looks like: `.card`, `.warning`, `.nav-link`, not `.red-box`. Use lower case with hyphens (or a convention such as BEM: `.card__title`, `.card--featured`).
A class called `.red` is a bug waiting for a redesign.

## Step by step: style a notice board

1. Write a page with three paragraphs; give two the class `notice` and one `notice urgent`.
2. Style `p` with a base font, `.notice` with a border and `.urgent` with a red border.
3. Group `h1, h2` into one rule.
4. Use `*` to set `box-sizing: border-box` (module 4 explains why).
5. Inspect an urgent paragraph: it matches `p`, `.notice` and `.urgent`.

## Real-world connection

A design system is a set of classes: `.btn`, `.btn-primary`, `.card`. When a new page is built, developers apply existing classes rather than writing new CSS.

## Key takeaways

- Type, class, id and `*` are the building blocks; compound selectors need all conditions.
- Commas group selectors; spaces mean something else (next lesson).
- Style with reusable, purpose-named classes.
""",
    code=[
        C(
            "A notice board styled with basic selectors",
            pg("Notice board", """  <h1>Notice board</h1>
  <h2>This week</h2>
  <p id="p1" class="notice">Library closes early on Friday.</p>
  <p id="p2" class="notice urgent">Fee deadline is tomorrow!</p>
  <p id="p3">An ordinary paragraph.</p>""",
               """    * { box-sizing: border-box; }
    h1, h2 { font-family: Georgia, serif; color: #0b3d91; }
    p { font-family: Arial, sans-serif; margin: .5rem 0; }
    .notice { border: 2px solid #888; padding: .5rem; }
    p.urgent { border-color: #c1121f; background: #fdecea; }
    #p3 { font-style: italic; }"""),
            "A serif blue heading pair, two bordered notices (the second with a red border and a pink background) and an italic plain paragraph without a border.",
            "The urgent notice matches `p`, `.notice` and `p.urgent`; its border colour comes from the most specific of those rules.",
            expect=[
                "getComputedStyle(document.querySelector('h1')).color === 'rgb(11, 61, 145)' && getComputedStyle(document.querySelector('h2')).fontFamily.startsWith('Georgia')",
                "getComputedStyle(document.getElementById('p1')).borderTopColor === 'rgb(136, 136, 136)'",
                "getComputedStyle(document.getElementById('p2')).borderTopColor === 'rgb(193, 18, 31)' && getComputedStyle(document.getElementById('p2')).backgroundColor === 'rgb(253, 236, 234)'",
                "getComputedStyle(document.getElementById('p3')).borderTopWidth === '0px' && getComputedStyle(document.getElementById('p3')).fontStyle === 'italic'",
                "getComputedStyle(document.body).boxSizing === 'border-box' && getComputedStyle(document.getElementById('p1')).boxSizing === 'border-box'",
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Writing `p .note` (a descendant) when you mean `p.note` (both on one element).
- Using an id for several elements.
- Naming classes after colours.

## Check your understanding

1. What does `a.btn.primary` select?
2. Why are classes usually better than ids for styling?
""",
    links=[(MDN + "Learn_web_development/Core/Styling_basics/Basic_selectors", "Basic CSS selectors (MDN Web Docs)"),
           (MDN + "Web/CSS/CSS_selectors", "CSS selectors (MDN Web Docs)")],
)

L2 = L(
    "Combinators, Attribute Selectors and Modern Selectors",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- select by relationship with descendant, child, adjacent and general sibling combinators,
- target elements by attribute,
- use `:is()`, `:where()`, `:not()` and `:has()`,
- select structurally with `:first-child`, `:last-child` and `:nth-child()`.

## Combinators

| Combinator | Syntax | Meaning |
|---|---|---|
| Descendant | `nav a` | Any `a` anywhere inside `nav` |
| Child | `ul > li` | `li` that is a direct child of `ul` |
| Adjacent sibling | `h2 + p` | The `p` immediately after an `h2` |
| General sibling | `h2 ~ p` | Every `p` after the `h2`, same parent |

Use the narrowest relationship that does the job: `ul > li` leaves nested lists alone, `nav a` does not.

## Attribute selectors

`[type="email"]` matches an exact value; `[href^="https"]` starts with; `[href$=".pdf"]` ends with; `[class*="icon"]` contains; `[lang|="en"]` equals or starts with "en-"; `[disabled]` has the attribute. Add `i` for case-insensitive: `[type="EMAIL" i]`.

```css
a[href$=".pdf"]::after { content: " (PDF)"; }
a[target="_blank"] { font-style: italic; }
```

## Structural pseudo-classes

`:first-child`, `:last-child`, `:only-child`, `:nth-child(2)`, `:nth-child(odd)`, `:nth-child(3n + 1)`, `:nth-of-type(2)`. They are how zebra-striped tables and "no margin on the last item" rules are written.

## Modern functional selectors

- `:is(h1, h2, h3)` matches any in the list: shorter than repeating a long prefix. Specificity is that of the most specific argument.
- `:where(...)`: same, but **zero** specificity: ideal for resets that anything can override.
- `:not(.x)` excludes: `li:not(:last-child)`.
- `:has(...)`: the "parent selector": `.card:has(img)` styles a card only if it contains an image; `form:has(:invalid)` styles a form with an invalid field.

## Step by step: style a navigation list

1. Write a nested menu: `ul` with items and one sub-`ul`.
2. Style only top-level items with `.menu > li`.
3. Remove the right margin of the last item with `li:last-child`.
4. Mark external links using `a[href^="https"]`.
5. Highlight cards that contain an image with `:has(img)`.

## Real-world connection

Large stylesheets use attribute selectors for icons by file type, `:not()` for exceptions and `:has()` to avoid extra classes that JavaScript would otherwise add.

## Key takeaways

- Combinators select by relationship; prefer the child combinator when nesting.
- Attribute selectors match on presence or part of a value.
- `:is`, `:where`, `:not` and `:has` make selectors shorter and smarter.
""",
    code=[
        C(
            "Combinators, attributes, structure and :has()",
            pg("Selectors in context", """  <nav id="nav">
    <ul class="menu">
      <li><a href="index.html">Home</a></li>
      <li><a href="https://example.com/guide.pdf">Guide</a>
        <ul id="sub"><li><a href="a.html">Sub item</a></li></ul>
      </li>
      <li><a href="contact.html">Contact</a></li>
    </ul>
  </nav>
  <h2 id="h">Notes</h2>
  <p id="p1">Right after the heading.</p>
  <p id="p2">Another sibling.</p>
  <div class="card" id="c1"><img alt="" width="10" height="10" src="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='10' height='10'%3E%3C/svg%3E">Card with image</div>
  <div class="card" id="c2">Card without image</div>""",
               """    .menu > li { display: inline-block; margin-right: 1rem; vertical-align: top; }
    .menu > li:last-child { margin-right: 0; }
    #sub li { display: block; }
    a[href^="https"] { color: darkred; }
    a[href$=".pdf"]::after { content: " (PDF)"; }
    h2 + p { font-weight: 700; }
    h2 ~ p { color: #444; }
    .card { border: 1px solid #999; padding: .5rem; margin: .5rem 0; }
    .card:has(img) { background: #eef6ff; }
    li:not(:last-child) > a { text-decoration: none; }"""),
            "A horizontal menu of three items (the middle one has a sub-list below it), the external PDF link in dark red followed by \" (PDF)\", a heading with a bold first paragraph and a grey second paragraph, and two cards; only the one containing an image has a pale blue background.",
            "`.menu > li` styles only the three top-level items, not the nested `li`. The `h2 + p` rule bolds the first paragraph only, while `h2 ~ p` colours both.",
            expect=[
                "getComputedStyle(document.querySelector('.menu > li')).display === 'inline-block' && getComputedStyle(document.querySelector('#sub li')).display === 'block'",
                "getComputedStyle(document.querySelector('.menu > li:last-child')).marginRight === '0px' && getComputedStyle(document.querySelector('.menu > li')).marginRight === '16px'",
                "getComputedStyle(document.querySelector('a[href$=\".pdf\"]'), '::after').content === '\" (PDF)\"'",
                "getComputedStyle(document.querySelector('a[href^=https]')).color === 'rgb(139, 0, 0)'",
                "getComputedStyle(document.getElementById('p1')).fontWeight === '700' && getComputedStyle(document.getElementById('p2')).fontWeight === '400'",
                "getComputedStyle(document.getElementById('p2')).color === 'rgb(68, 68, 68)'",
                "getComputedStyle(document.getElementById('c1')).backgroundColor === 'rgb(238, 246, 255)' && getComputedStyle(document.getElementById('c2')).backgroundColor === 'rgba(0, 0, 0, 0)'",
            ],
            responsive=True,
        ),
        C(
            "Zebra striping and :nth-child formulas",
            pg("Zebra table", """  <table id="t"><tbody>
    <tr><td>Row 1</td></tr><tr><td>Row 2</td></tr><tr><td>Row 3</td></tr><tr><td>Row 4</td></tr><tr><td>Row 5</td></tr><tr><td>Row 6</td></tr>
  </tbody></table>""",
               "    td { padding: .3rem 1rem; }\n    tr:nth-child(even) { background: #eee; }\n    tr:nth-child(3n + 1) td { font-weight: 700; }\n    tr:first-child td { border-top: 2px solid #000; }"),
            "A six-row table: even rows are grey, rows 1 and 4 are bold and the first row has a top border.",
            "`3n + 1` counts 1, 4, 7, ... so rows 1 and 4 match.",
            expect=[
                "[...document.querySelectorAll('#t tr')].map(r => getComputedStyle(r).backgroundColor === 'rgb(238, 238, 238)').join() === 'false,true,false,true,false,true'",
                "[...document.querySelectorAll('#t td')].map(d => getComputedStyle(d).fontWeight === '700').join() === 'true,false,false,true,false,false'",
                "getComputedStyle(document.querySelector('#t td')).borderTopWidth === '2px'",
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Using a descendant selector (`ul li`) and accidentally styling nested lists.
- Forgetting quotes inside attribute selectors with special characters.
- Overusing `:has()` on large pages in ways that slow styling.

## Check your understanding

1. What is the difference between `h2 + p` and `h2 ~ p`?
2. How does `:where()` differ from `:is()`?
""",
    links=[(MDN + "Learn_web_development/Core/Styling_basics/Combinators", "Combinators (MDN Web Docs)"),
           (MDN + "Web/CSS/:has", ":has() (MDN Web Docs)")],
)

L3 = L(
    "Specificity: Calculating Which Selector Wins",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- compute a selector's specificity as three numbers,
- predict the winner among competing selectors,
- structure CSS so specificity stays low and predictable,
- debug a rule that "does not apply".

## The specificity score

Specificity is written as three counts, `(ids, classes, types)`, compared left to right:

| Component | Counts |
|---|---|
| **A** (ids) | each `#id` |
| **B** (classes) | each `.class`, `[attribute]` and `:pseudo-class` |
| **C** (types) | each element name and `::pseudo-element` |

Examples: `p` = (0,0,1); `.note` = (0,1,0); `p.note` = (0,1,1); `#logo` = (1,0,0); `nav ul li a:hover` = (0,1,4); `#nav .item` = (1,1,0).
Compare A first, then B, then C: `(0,1,0)` beats `(0,0,9)`: ten types never equal one class. The universal selector and combinators add nothing; `:where()` adds nothing; `:is()` and `:not()` take their most specific argument. Inline styles beat all selectors; `!important` beats inline.

## Worked example

```css
#menu a      { color: red; }     /* (1,0,1) */
.nav .link   { color: green; }   /* (0,2,0) */
a.link:hover { color: blue; }    /* (0,2,1) */
```
For `<nav id="menu" class="nav"><a class="link">`, the first rule wins: `(1,0,1)` has an id, and one id outranks any number of classes.

## Keeping specificity low

- Style with single classes: `(0,1,0)`.
- Avoid ids in selectors and long chains (`div.page .content ul li a`).
- Order rules from generic to specific.
- Use `:where()` for resets so any later rule can override them.
- Never use `!important` except for utility classes that must always win.

## Debugging "my rule does not apply"

1. Select the element in DevTools; find your rule in the Styles pane. Is it crossed out? Something more specific (or later) won; the pane shows the winner.
2. Is the selector correct (typo, wrong class)? A greyed rule means no match.
3. Is the stylesheet loaded and in the right order?
4. Is the property valid? Invalid values are shown with a warning icon.

## Step by step: predict the winner

1. Write four rules for one link that differ in specificity.
2. Compute each score on paper.
3. Predict the colour, then check with the Styles pane.
4. Rewrite the winner to be less specific, keeping the same result.

## Real-world connection

On large teams the biggest CSS bugs are specificity wars: someone adds an id selector and everyone else needs `!important`. Conventions such as BEM exist to keep every selector at `(0,1,0)`.

## Key takeaways

- Count ids, classes (and attributes, pseudo-classes) and types; compare left to right.
- Inline and `!important` sit above selector specificity.
- Keep selectors low and flat; debug with the Styles pane.
""",
    code=[
        C(
            "A specificity scoreboard computed by a script and confirmed by the browser",
            pg("Specificity", """  <nav id="menu" class="nav"><a id="link" class="link" href="#">Link</a></nav>
  <table id="score"><tbody></tbody></table>
  <script>
    const rules = [
      ['#menu a', 1, 0, 1, 'red'],
      ['.nav .link', 0, 2, 0, 'green'],
      ['a.link', 0, 1, 1, 'blue'],
      ['nav a', 0, 0, 2, 'orange']
    ];
    rules.sort(function (a, b) { return b[1] - a[1] || b[2] - a[2] || b[3] - a[3]; });
    rules.forEach(function (r) {
      const tr = document.createElement('tr');
      tr.innerHTML = '<td>' + r[0] + '</td><td>(' + r[1] + ',' + r[2] + ',' + r[3] + ')</td><td>' + r[4] + '</td>';
      document.querySelector('#score tbody').appendChild(tr);
    });
    document.getElementById('score').dataset.winner = rules[0][4];
  </script>""",
               """    #menu a { color: red; }
    .nav .link { color: green; }
    a.link { color: blue; }
    nav a { color: orange; }
    td { padding: .2rem .8rem; border: 1px solid #aaa; }"""),
            "A link whose text is red and a four-row table listing each selector, its score and its colour, sorted from strongest to weakest: #menu a (1,0,1) red; .nav .link (0,2,0) green; a.link (0,1,1) blue; nav a (0,0,2) orange.",
            "The table is computed by hand-written scores; the link's actual colour is produced by the browser. They agree because the browser applies exactly this comparison.",
            expect=[
                "getComputedStyle(document.getElementById('link')).color === 'rgb(255, 0, 0)'",
                "document.getElementById('score').dataset.winner === 'red'",
                "[...document.querySelectorAll('#score tr')].map(r => r.cells[1].textContent).join(' ') === '(1,0,1) (0,2,0) (0,1,1) (0,0,2)'",
            ],
            responsive=True,
        ),
        C(
            "Lowering specificity with :where() and fixing a fight",
            pg("Where", """  <p id="a" class="x">Base rule uses :where, so one class overrides it.</p>
  <p id="b">Ordinary paragraph.</p>""",
               "    :where(p) { color: gray; }\n    .x { color: teal; }\n    #b { color: crimson; }"),
            "The first paragraph is teal and the second crimson; the gray reset loses to both.",
            "`:where(p)` has specificity (0,0,0), so even a type selector later would beat it.",
            expect=["getComputedStyle(document.getElementById('a')).color === 'rgb(0, 128, 128)'", "getComputedStyle(document.getElementById('b')).color === 'rgb(220, 20, 60)'"],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Thinking the number of rules or their length matters; only specificity and order do.
- Adding ids to selectors "to make it work".
- Using `!important` on component rules, so nothing can ever override them.

## Check your understanding

1. Which wins, `.a.b` or `#c`?
2. What is the specificity of `ul li:first-child a`?
""",
    links=[(MDN + "Web/CSS/CSS_cascade/Specificity", "Specificity (MDN Web Docs)"),
           (MDN + "Learn_web_development/Core/Styling_basics/Handling_conflicts", "Handling conflicts (MDN Web Docs)")],
)

PRACTICE = L(
    "Practice: Selecting and Winning Conflicts (Three Levels)",
    55,
    r"""
## How to use this lesson

Create each page and check the Styles pane. Compare with the solutions.

## Level 1 - Beginner: class and type selectors

Style a product list: headings in one colour, `.price` in bold green, `.sale` with a red border.

## Level 2 - Intermediate: relationships

Style a nested list so only top-level items have a bottom border, zebra-stripe a table and mark PDF links.

## Level 3 - Advanced: refactor specificity

A stylesheet uses `#sidebar .widget ul li a` for link colour and a later `.link-alt` rule cannot override it. Rewrite with single classes and `:where()` so `.link-alt` works without `!important`.
""",
    code=[
        C(
            "Level 1 solution",
            pg("Products", """  <h1>Products</h1><ul><li class="product">Notebook <span class="price">Rs 60</span></li><li class="product sale">Pen <span class="price">Rs 20</span></li></ul>""",
               "    h1 { color: #0b3d91; }\n    .price { color: green; font-weight: 700; }\n    .sale { border: 2px solid red; }"),
            "A blue heading, two products with bold green prices; the second has a red border.",
            expect=["getComputedStyle(document.querySelector('.price')).color === 'rgb(0, 128, 0)'", "getComputedStyle(document.querySelector('.sale')).borderTopColor === 'rgb(255, 0, 0)'"],
            responsive=True,
        ),
        C(
            "Level 2 solution",
            pg("Relations", """  <ul id="l"><li>One<ul><li>Nested</li></ul></li><li>Two</li></ul><a id="pdf" href="doc.pdf">Syllabus</a>""",
               "    #l > li { border-bottom: 1px solid #999; }\n    a[href$=\".pdf\"]::after { content: \" (PDF)\"; }"),
            "Top-level items are underlined by a border; the nested one is not. The link shows (PDF).",
            expect=["getComputedStyle(document.querySelector('#l > li')).borderBottomWidth === '1px'", "getComputedStyle(document.querySelector('#l li li')).borderBottomWidth === '0px'",
                    "getComputedStyle(document.getElementById('pdf'), '::after').content.includes('PDF')"],
            responsive=True,
        ),
        C(
            "Level 3 solution",
            pg("Refactor", """  <div id="sidebar"><div class="widget"><ul><li><a id="l1" href="#">Normal</a></li><li><a id="l2" class="link-alt" href="#">Alternative</a></li></ul></div></div>""",
               "    :where(#sidebar .widget ul li a) { color: navy; }\n    .link-alt { color: darkorange; }"),
            "Normal link navy; the alternative link orange without !important.",
            expect=["getComputedStyle(document.getElementById('l1')).color === 'rgb(0, 0, 128)'", "getComputedStyle(document.getElementById('l2')).color === 'rgb(255, 140, 0)'"],
            responsive=True,
        ),
    ],
)

ASSESS = L(
    "Module 2 Quiz and Assignment",
    45,
    r"""
## About this assessment

Complete the quiz and then the assignment.
""",
    quiz=[
        Q("mcq", "What does `ul > li` select?", 1, "`li` elements that are direct children of `ul`.", options=["All li anywhere", "Direct child li of ul", "The li after ul", "ul inside li"]),
        Q("mcq", "What is the specificity of `#nav a.active`?", 2, "One id, one class, one type: (1,1,1).", options=["(0,1,1)", "(1,0,1)", "(1,1,1)", "(0,0,3)"]),
        Q("truefalse", "`.a.b` selects elements that have both classes.", True, "A compound selector requires all conditions."),
        Q("multi", "Which selectors match `<a href=\"report.pdf\">`?", [0, 2], "`[href$=\".pdf\"]` and `a[href]` match; `[href^=\"https\"]` does not.", options=["a[href$=\".pdf\"]", "a[href^=\"https\"]", "a[href]", "a.pdf"]),
        Q("short", "Which pseudo-class selects a parent that contains a certain child?", ":has", "`:has()`."),
        Q("fill", "Which function lowers a selector's specificity to zero? :____()", "where", "`:where()` has zero specificity."),
        Q("output", "Rules: `p {color:red}` then `p {color:blue}`. Colour of a paragraph?", "blue", "Same specificity, later wins."),
        Q("debug", "A rule `.btn {background: green}` is crossed out in DevTools because `#form .btn {background: grey}` exists. How do you fix it cleanly?", "Lower the other selector's specificity", "Refactor rather than using !important."),
    ],
    assignment=A(
        "Style a course catalogue with selectors only",
        "Style a catalogue page using classes, combinators, attribute selectors and pseudo-classes. Do not add inline styles or ids to selectors.",
        ["A list of six courses; zebra-stripe them with `:nth-child`.",
         "Mark courses with `data-level=\"advanced\"` using an attribute selector.",
         "Style external links (`https`) differently and add \" (PDF)\" after PDF links.",
         "Highlight a card with an image using `:has(img)`.",
         "Keep every selector at specificity (0,2,1) or lower; no `!important`."],
        [("Selector variety and correctness", 35), ("Specificity discipline", 25), ("Structure and naming", 20), ("Visible result matches requirements", 20)],
        ["Use DevTools to confirm the winning rule.", "Name classes by meaning."],
        C(
            "Assignment reference solution",
            pg("Catalogue", """  <h1>Course catalogue</h1>
  <ul class="courses">
    <li class="course" data-level="beginner">HTML basics</li>
    <li class="course" data-level="beginner">CSS basics</li>
    <li class="course" data-level="advanced">Web components</li>
    <li class="course" data-level="beginner">Git basics</li>
    <li class="course" data-level="advanced">Accessibility audit</li>
    <li class="course" data-level="beginner">Bootstrap</li>
  </ul>
  <p><a class="ref" href="https://example.com/handbook">Online handbook</a> | <a class="ref" href="syllabus.pdf">Syllabus</a></p>
  <div class="card" id="withimg"><img alt="" width="10" height="10" src="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='10' height='10'%3E%3C/svg%3E"> Featured</div>
  <div class="card" id="noimg">Plain</div>""",
               """    .courses { list-style: none; padding: 0; }
    .course { padding: .4rem .8rem; }
    .course:nth-child(odd) { background: #f1f4f9; }
    .course[data-level="advanced"] { border-left: 4px solid #c1121f; font-weight: 700; }
    .ref[href^="https"] { color: darkred; }
    .ref[href$=".pdf"]::after { content: " (PDF)"; }
    .card { border: 1px solid #999; padding: .5rem; margin-top: .5rem; }
    .card:has(img) { background: #eef6ff; }"""),
            "A catalogue with zebra striping, advanced courses in bold with a red left bar, an external link in dark red, a PDF link followed by (PDF) and a pale-blue featured card.",
            expect=["[...document.querySelectorAll('.course')].map(c => getComputedStyle(c).backgroundColor === 'rgb(241, 244, 249)').join() === 'true,false,true,false,true,false'",
                    "[...document.querySelectorAll('.course[data-level=advanced]')].every(c => getComputedStyle(c).borderLeftWidth === '4px' && getComputedStyle(c).fontWeight === '700')",
                    "getComputedStyle(document.querySelector('.ref[href^=https]')).color === 'rgb(139, 0, 0)' && getComputedStyle(document.querySelector('.ref[href$=\".pdf\"]'), '::after').content.includes('PDF')",
                    "getComputedStyle(document.getElementById('withimg')).backgroundColor === 'rgb(238, 246, 255)' && getComputedStyle(document.getElementById('noimg')).backgroundColor === 'rgba(0, 0, 0, 0)'",
                    "![...document.querySelectorAll('[style]')].length && !document.querySelector('style').textContent.includes('!important') && !/#/.test(document.querySelector('style').textContent.replace(/#[0-9a-fA-F]{3,6}/g, ''))"],
            responsive=True,
        ),
    ),
)

MODULE = MOD(
    "CSS Selectors and Specificity",
    "Basic selectors, combinators, attribute and modern selectors, and computing specificity.",
    [L1, L2, L3], PRACTICE, ASSESS,
)
