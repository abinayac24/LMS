"""HTML-101 Module 9: HTML Attributes and Global Attributes."""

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
    "Attribute Syntax, Types and the Most Used Global Attributes",
    40,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- write attributes correctly (name, value, quoting, boolean attributes),
- distinguish global attributes from element-specific attributes,
- use `id`, `class`, `title`, `lang`, `dir`, `hidden` and `style` appropriately,
- read and change attributes from a script.

## What an attribute is

An attribute adds information to an element's opening tag: `<a href="about.html" class="nav-link">`. There are three
kinds of value:

| Kind | Example | Notes |
|---|---|---|
| Text or URL | `alt="Logo"`, `href="a.html"` | Quote the value |
| Keyword (enumerated) | `type="email"`, `method="post"` | Only certain words are valid |
| Boolean | `disabled`, `checked`, `required`, `hidden` | Present = true; absent = false. `disabled="false"` is still **true** |

## Global attributes

Global attributes are valid on **every** element. The most useful:

- **`id`**: a unique name within the page. It is a fragment target (`#id`), a label target and a hook for CSS and scripts.
  Use letters, digits, hyphens; never reuse an id.
- **`class`**: one or more space-separated group names. Many elements may share a class; this is what CSS mostly uses.
- **`title`**: a tooltip with advisory text. Do not rely on it: touch and keyboard users often never see it.
- **`lang`**: the language of the element's content (`lang="hi"` on a Hindi quotation inside an English page).
- **`dir`**: text direction: `ltr`, `rtl` (Arabic, Hebrew) or `auto`.
- **`hidden`**: removes the element from display and the accessibility tree.
- **`style`**: inline CSS. Fine for a quick experiment, but prefer stylesheets (CSS course).

## Element-specific attributes

Others belong to particular elements: `href` on `a`, `src`/`alt` on `img`, `type`/`name`/`value` on `input`, `colspan` on `td`. The
reference pages on MDN list, for each element, which attributes are valid.

## Reading attributes from JavaScript

`element.getAttribute('href')`, `element.setAttribute('class', 'x')`, `element.hasAttribute('hidden')` and the shortcuts
`element.id`, `element.className`, `element.hidden` read and write attributes. The `classList` object adds and removes class names.

## Step by step

1. Create a page with a heading that has `id="top"` and two paragraphs sharing `class="note"`.
2. Add `lang="hi"` to a paragraph containing a Hindi phrase and `dir="rtl"` to an Arabic one.
3. Add a `hidden` paragraph and reveal it with the console: `document.querySelector('[hidden]').hidden = false`.
4. Add `title` to an abbreviation and hover over it.

## Real-world connection

Multilingual sites mark each language switch with `lang` so that screen readers pronounce text correctly; design systems
depend on consistent `class` names; QA scripts find elements by stable `id`s or attributes.

## Key takeaways

- Quote attribute values; a boolean attribute is true when present.
- `id` is unique, `class` is shared, `lang` and `dir` describe language and direction.
- Attributes can be read and changed from scripts.
""",
    code=[
        C(
            "Global attributes at work",
            pg("Attributes", """  <h1 id="top">Attributes</h1>
  <p class="note">First note.</p>
  <p class="note important">Second note, also important.</p>
  <p id="hi" lang="hi">नमस्ते, दुनिया</p>
  <p id="ar" lang="ar" dir="rtl">مرحبا بالعالم</p>
  <p id="secret" hidden>This paragraph is hidden until a script reveals it.</p>
  <p><abbr title="HyperText Markup Language">HTML</abbr> has global and specific attributes.</p>
  <button id="reveal" type="button">Reveal</button>
  <script>
    document.getElementById('reveal').addEventListener('click', function () {
      document.getElementById('secret').hidden = false;
      document.querySelector('.note').classList.add('seen');
    });
  </script>""", """
  <style> .important { font-weight: 700; } .seen { background: #fff3cd; } </style>"""),
            "A heading, two notes (the second in bold), a Hindi greeting, an Arabic greeting aligned to the right, an abbreviation and a Reveal button. The hidden paragraph is not visible until you press the button, which also highlights the first note.",
            "The browser aligns the Arabic text to the right because `dir=\"rtl\"` sets the direction. The hidden paragraph is not just invisible: it is absent from the accessibility tree.",
            expect=[
                "document.querySelectorAll('.note').length === 2 && document.querySelector('.note.important') !== null",
                "document.getElementById('hi').lang === 'hi' && document.getElementById('ar').dir === 'rtl'",
                "getComputedStyle(document.getElementById('ar')).direction === 'rtl'",
                "document.getElementById('secret').hidden && getComputedStyle(document.getElementById('secret')).display === 'none'",
                "document.getElementById('reveal').click(); return !document.getElementById('secret').hidden && document.querySelector('.note').classList.contains('seen')",
                "document.querySelector('abbr').title === 'HyperText Markup Language'",
                "getComputedStyle(document.querySelector('.important')).fontWeight >= 600",
            ],
            responsive=True,
        ),
        C(
            "Boolean attributes: presence is what counts",
            pg("Boolean attributes", """  <input id="a" type="text" disabled>
  <input id="b" type="text" disabled="false">
  <input id="c" type="text">
  <p id="out"></p>
  <script>
    const state = ['a', 'b', 'c'].map(function (id) { return id + ':' + document.getElementById(id).disabled; });
    document.getElementById('out').textContent = state.join(', ');
  </script>"""),
            "Three text boxes: the first two are greyed out, the third is editable. The text below reads \"a:true, b:true, c:false\".",
            "`disabled=\"false\"` does not turn the attribute off: only removing it does.",
            expect=["document.getElementById('out').textContent === 'a:true, b:true, c:false'"],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Using the same `id` twice.
- Writing `disabled="false"` or `checked="no"`.
- Using `title` as the only label of an icon button.

## Check your understanding

1. Which attribute would you set to make a screen reader pronounce a French quotation correctly?
2. How do you make a hidden paragraph visible from a script?
""",
    links=[(MDN + "Web/HTML/Reference/Global_attributes", "Global attributes (MDN Web Docs)"),
           (MDN + "Web/HTML/Reference/Attributes", "HTML attribute reference (MDN Web Docs)")],
)

L2 = L(
    "Custom Data with data-* Attributes and Making Elements Interactive",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- store small pieces of custom information on elements with `data-*` attributes,
- read them in JavaScript with `dataset` and in CSS with attribute selectors,
- control focus order with `tabindex`,
- use `contenteditable`, `draggable`, `spellcheck` and `inert` knowingly.

## data-* attributes

You may invent your own attributes **as long as they start with `data-`**: `data-price="450"`, `data-category="books"`. They
carry information for scripts and styles that has no visible representation. In JavaScript the value is read from `element.dataset`, where
`data-product-id` becomes `dataset.productId` (camelCase). The value is always a string.

```html
<li data-price="450" data-category="books">Python Basics</li>
```

CSS can use them too: `li[data-category="books"] { color: navy; }`.

Use `data-*` for *non-essential* behaviour data (filters, identifiers), not for content users must read, which belongs in text.

## tabindex and focus

Elements such as links, buttons and form controls are focusable by default. `tabindex="0"` adds an element to the tab order in
its natural position; `tabindex="-1"` makes it focusable by script only (used for moving focus to a heading or a dialog). Avoid positive values (`tabindex="3"`)
because they create a confusing custom order.

## More global attributes

| Attribute | Effect |
|---|---|
| `contenteditable="true"` | The user can edit the text in place |
| `draggable="true"` | The element can be dragged (needs drag events) |
| `spellcheck="false"` | Turn off spelling check, e.g. for codes |
| `translate="no"` | Stop browser translation of brand names |
| `inert` | Makes an element and its descendants unfocusable and unclickable |
| `autofocus` | Focus an element at load (use rarely) |
| `accesskey` | Keyboard shortcut (conflicts with assistive tools; avoid) |

## Step by step: a filterable list

1. Create a list of six products, each with `data-category` and `data-price`.
2. Add three buttons "All", "Books", "Stationery", each with `data-filter`.
3. On click, show only the items whose `dataset.category` matches.
4. Add a total price paragraph computed from `dataset.price`.

## Real-world connection

Product grids, tabs, dashboards and analytics all use `data-*`: front-end frameworks read them, and test suites use `data-testid` to find elements reliably.

## Key takeaways

- `data-*` stores custom strings; read with `dataset` or attribute selectors.
- Use `tabindex="0"` or `-1`, not positive numbers.
- Global attributes like `contenteditable`, `inert` and `translate` change behaviour; use them deliberately.
""",
    code=[
        C(
            "A filterable product list driven by data attributes",
            pg("Shop filter", """  <h1>Campus shop</h1>
  <p>
    <button type="button" data-filter="all">All</button>
    <button type="button" data-filter="books">Books</button>
    <button type="button" data-filter="stationery">Stationery</button>
  </p>
  <ul id="items">
    <li data-category="books" data-price="450">Python Basics</li>
    <li data-category="books" data-price="380">Web Design</li>
    <li data-category="stationery" data-price="60">Notebook</li>
    <li data-category="stationery" data-price="25">Pen</li>
  </ul>
  <p id="total"></p>
  <script>
    const items = [...document.querySelectorAll('#items li')];
    function show(filter) {
      let sum = 0;
      items.forEach(function (li) {
        const visible = filter === 'all' || li.dataset.category === filter;
        li.hidden = !visible;
        if (visible) sum += Number(li.dataset.price);
      });
      document.getElementById('total').textContent = 'Total of shown items: Rs ' + sum;
    }
    document.querySelectorAll('[data-filter]').forEach(function (b) {
      b.addEventListener('click', function () { show(b.dataset.filter); });
    });
    show('all');
  </script>""", "\n  <style> li[data-category=\"books\"] { color: navy; } </style>"),
            "A heading, three buttons and four products. Initially all four show and the total reads \"Total of shown items: Rs 915\". Clicking \"Books\" hides the stationery and shows \"Rs 830\"; \"Stationery\" shows \"Rs 85\".",
            "The book items are navy because the CSS attribute selector matches `data-category=\"books\"`.",
            expect=[
                "document.getElementById('total').textContent === 'Total of shown items: Rs 915'",
                "document.querySelector('[data-filter=books]').click(); return document.getElementById('total').textContent === 'Total of shown items: Rs 830' && document.querySelectorAll('#items li:not([hidden])').length === 2",
                "document.querySelector('[data-filter=stationery]').click(); return document.getElementById('total').textContent === 'Total of shown items: Rs 85'",
                "document.querySelector('li').dataset.category === 'books' && Number(document.querySelector('li').dataset.price) === 450",
                "getComputedStyle(document.querySelector('li[data-category=books]')).color === 'rgb(0, 0, 128)'",
            ],
            responsive=True,
        ),
        C(
            "tabindex, contenteditable and inert",
            pg("Focus and editing", """  <h1 id="title" tabindex="-1">Focus lab</h1>
  <p id="edit" contenteditable="true" spellcheck="false">Edit this text.</p>
  <div id="panel"><button id="b1" type="button">Panel button</button></div>
  <button id="lock" type="button">Lock panel</button>
  <script>
    document.getElementById('lock').addEventListener('click', function () {
      document.getElementById('panel').inert = true;
    });
  </script>"""),
            "A heading, an editable sentence, a button inside a panel and a \"Lock panel\" button. After pressing Lock panel the panel button can no longer be focused or clicked.",
            "A heading with `tabindex=\"-1\"` is not in the Tab order but can receive focus from a script, which is useful when moving the visitor after navigation.",
            expect=[
                "document.getElementById('title').tabIndex === -1 && document.getElementById('edit').isContentEditable",
                "document.getElementById('edit').spellcheck === false",
                "document.getElementById('lock').click(); document.getElementById('b1').focus(); return document.activeElement !== document.getElementById('b1') && document.getElementById('panel').inert === true",
                "document.getElementById('title').focus(); return document.activeElement === document.getElementById('title')",
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Putting text visitors must read only in a `data-*` attribute.
- Using `tabindex="5"` to force a custom order.
- Forgetting that `dataset` values are strings (`'450' + 1` is `'4501'`).

## Check your understanding

1. What does `data-product-id="7"` become in `dataset`?
2. When would you use `tabindex="-1"`?
""",
    links=[(MDN + "Web/HTML/Guides/Use_data_attributes", "Using data attributes (MDN Web Docs)"),
           (MDN + "Web/HTML/Reference/Global_attributes/tabindex", "tabindex (MDN Web Docs)")],
)

L3 = L(
    "Element-Specific Attributes and a First Look at ARIA Attributes",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- recognise the key attributes of common elements and what they control,
- explain the purpose of ARIA and the first rule of ARIA,
- use `aria-label`, `aria-labelledby`, `aria-describedby`, `aria-expanded` and `role` correctly,
- inspect element attributes with a script as a documentation aid.

## Attributes you will keep meeting

| Element | Important attributes |
|---|---|
| `a` | `href`, `target`, `rel`, `download` |
| `img` | `src`, `alt`, `width`, `height`, `srcset`, `loading` |
| `input` | `type`, `name`, `value`, `placeholder`, `required`, `min`, `max`, `pattern`, `autocomplete` |
| `form` | `action`, `method`, `novalidate`, `enctype` |
| `button` | `type`, `disabled`, `form` |
| `label` | `for` |
| `meta` | `charset`, `name`, `content`, `property` |
| `link` | `rel`, `href`, `type` |
| `script` | `src`, `defer`, `async`, `type` |
| `td`/`th` | `colspan`, `rowspan`, `scope`, `headers` |

When unsure, look up the element on MDN: each page has an attributes table.

## ARIA: Accessible Rich Internet Applications

ARIA is a set of attributes that adds accessibility information when native HTML cannot express it. The **first rule of
ARIA**: *if a native element already does the job, use it instead*. A `<button>` is better than `<div role="button">` because it
comes with keyboard behaviour. ARIA changes only what assistive technology is told; it never adds behaviour or style.

Common attributes:

- `aria-label="Close"`: a text name for an element whose visible content is an icon.
- `aria-labelledby="id"`: the name comes from another element's text.
- `aria-describedby="id"`: extra description (hint or error message).
- `aria-expanded="true|false"`: whether a controlled section is open.
- `aria-controls="id"`: which element a button controls.
- `aria-hidden="true"`: hide decorative content from assistive technology (never on focusable elements).
- `aria-live="polite"` / `role="status"`: announce updates, e.g. "3 results".
- `role="..."`: override the semantics; use sparingly.

## Step by step: an accessible disclosure button

1. Add a `button` with `aria-expanded="false"` and `aria-controls="panel"`.
2. Add a `div id="panel" hidden`.
3. On click toggle `hidden` and update `aria-expanded`.
4. Test with the keyboard: Tab to the button, press Enter.

## Real-world connection

FAQ accordions, dropdown menus and tab bars are built with exactly this pattern; modern UI libraries (including Bootstrap in BST-101)
implement it for you, but you need to understand the attributes to test and debug them.

## Key takeaways

- Learn the key attributes per element from the MDN tables.
- Native HTML first, ARIA second; ARIA changes semantics only.
- Keep `aria-expanded` and `hidden` in sync.
""",
    code=[
        C(
            "An accessible disclosure and a named icon button",
            pg("ARIA basics", """  <h1 id="h">Help</h1>
  <button id="toggle" type="button" aria-expanded="false" aria-controls="panel">Show help</button>
  <div id="panel" hidden><p>Press Tab to move and Enter to activate.</p></div>
  <p><button id="close" type="button" aria-label="Close help"><span aria-hidden="true">&times;</span></button></p>
  <p role="status" id="status"></p>
  <script>
    const t = document.getElementById('toggle'), p = document.getElementById('panel');
    t.addEventListener('click', function () {
      const open = t.getAttribute('aria-expanded') === 'true';
      t.setAttribute('aria-expanded', String(!open));
      p.hidden = open;
      t.textContent = open ? 'Show help' : 'Hide help';
      document.getElementById('status').textContent = open ? 'Help hidden' : 'Help shown';
    });
  </script>"""),
            "A heading, a \"Show help\" button, a close button showing a multiplication sign (named \"Close help\" for screen readers) and an empty status line. Clicking the first button shows the help text, changes the label to \"Hide help\" and announces \"Help shown\".",
            "The `&times;` symbol is hidden from assistive technology with `aria-hidden`; the button's accessible name comes from `aria-label`.",
            expect=[
                "const t = document.getElementById('toggle'); return t.getAttribute('aria-expanded') === 'false' && document.getElementById('panel').hidden && t.getAttribute('aria-controls') === 'panel'",
                "const t = document.getElementById('toggle'); t.click(); return t.getAttribute('aria-expanded') === 'true' && !document.getElementById('panel').hidden && t.textContent === 'Hide help' && document.getElementById('status').textContent === 'Help shown'",
                "const t = document.getElementById('toggle'); t.click(); t.click(); return t.getAttribute('aria-expanded') === 'false' && document.getElementById('panel').hidden",
                "document.getElementById('close').getAttribute('aria-label') === 'Close help' && document.querySelector('#close span').getAttribute('aria-hidden') === 'true'",
                "document.getElementById('status').getAttribute('role') === 'status'",
            ],
            responsive=True,
        ),
        C(
            "Listing every attribute of an element",
            pg("Attribute inspector", """  <a id="link" class="nav-link" href="about.html" target="_blank" rel="noopener" data-track="about">About</a>
  <ul id="out"></ul>
  <script>
    const a = document.getElementById('link');
    [...a.attributes].forEach(function (attr) {
      const li = document.createElement('li');
      li.textContent = attr.name + ' = ' + attr.value;
      document.getElementById('out').appendChild(li);
    });
  </script>"""),
            "A link followed by a list of its six attributes: id, class, href, target, rel and data-track, each with its value.",
            "Opening the *Elements* panel shows the same attributes; the script uses the `attributes` collection of the element.",
            expect=["document.querySelectorAll('#out li').length === 6",
                    "[...document.querySelectorAll('#out li')].map(l => l.textContent.split(' = ')[0]).join() === 'id,class,href,target,rel,data-track'"],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Using ARIA where a native element exists (`<div role="button">`).
- Putting `aria-hidden="true"` on something focusable.
- Changing `hidden` without updating `aria-expanded` (or the other way round).

## Check your understanding

1. State the first rule of ARIA in your own words.
2. Which attribute names an icon-only button?
""",
    links=[(MDN + "Web/Accessibility/ARIA", "ARIA (MDN Web Docs)"),
           (MDN + "Web/Accessibility/ARIA/Reference/Attributes/aria-expanded", "aria-expanded (MDN Web Docs)")],
)

PRACTICE = L(
    "Practice: Working With Attributes (Three Levels)",
    50,
    r"""
## How to use this lesson

Create each page, test it in the browser and compare with the solution.

## Level 1 - Beginner: multilingual greetings

Write a page with greetings in English, Hindi (`lang="hi"`) and Arabic (`lang="ar" dir="rtl"`) and an abbreviation with `title`.

**Success criteria:** correct `lang`/`dir`, `abbr[title]`.

## Level 2 - Intermediate: a data-driven list

Build a list of four courses with `data-level` ("beginner", "advanced"). Add a button that hides all advanced items.

**Success criteria:** `dataset.level` used, `hidden` toggled by script.

## Level 3 - Advanced: accessible accordion

Build two accordion items (button + panel) with `aria-expanded`, `aria-controls` and `hidden` kept in sync; only one open at a time.

**Success criteria:** state sync, only one panel open, buttons are real `button` elements.
""",
    code=[
        C(
            "Level 1 solution",
            pg("Greetings", """  <p lang="en">Hello</p>
  <p id="hi" lang="hi">नमस्ते</p>
  <p id="ar" lang="ar" dir="rtl">مرحبا</p>
  <p><abbr title="Cascading Style Sheets">CSS</abbr> styles pages.</p>"""),
            "Three greetings and an abbreviation.",
            expect=["document.getElementById('hi').lang === 'hi'", "document.getElementById('ar').dir === 'rtl'", "document.querySelector('abbr[title]')"],
            responsive=True,
        ),
        C(
            "Level 2 solution",
            pg("Courses", """  <ul id="l">
    <li data-level="beginner">HTML basics</li>
    <li data-level="advanced">Web components</li>
    <li data-level="beginner">CSS basics</li>
    <li data-level="advanced">Accessibility audit</li>
  </ul>
  <button id="b" type="button">Hide advanced</button>
  <script>
    document.getElementById('b').addEventListener('click', function () {
      document.querySelectorAll('#l li').forEach(function (li) { if (li.dataset.level === 'advanced') li.hidden = true; });
    });
  </script>"""),
            "Four courses; pressing the button hides the two advanced ones.",
            expect=["document.getElementById('b').click(); return document.querySelectorAll('#l li:not([hidden])').length === 2"],
            responsive=True,
        ),
        C(
            "Level 3 solution",
            pg("Accordion", """  <div id="acc">
    <h2><button type="button" id="t1" aria-expanded="false" aria-controls="p1">Fees</button></h2>
    <div id="p1" hidden><p>Fees are paid in two instalments.</p></div>
    <h2><button type="button" id="t2" aria-expanded="false" aria-controls="p2">Hostel</button></h2>
    <div id="p2" hidden><p>Hostel rooms are allotted in June.</p></div>
  </div>
  <script>
    const buttons = [...document.querySelectorAll('#acc button')];
    buttons.forEach(function (b) {
      b.addEventListener('click', function () {
        const wasOpen = b.getAttribute('aria-expanded') === 'true';
        buttons.forEach(function (o) {
          o.setAttribute('aria-expanded', 'false');
          document.getElementById(o.getAttribute('aria-controls')).hidden = true;
        });
        if (!wasOpen) { b.setAttribute('aria-expanded', 'true'); document.getElementById(b.getAttribute('aria-controls')).hidden = false; }
      });
    });
  </script>"""),
            "Two headings that are buttons. Opening one closes the other.",
            expect=["document.getElementById('t1').click(); return !document.getElementById('p1').hidden && document.getElementById('p2').hidden",
                    "document.getElementById('t1').click(); document.getElementById('t2').click(); return document.getElementById('p1').hidden && !document.getElementById('p2').hidden && document.getElementById('t1').getAttribute('aria-expanded') === 'false'",
                    "document.getElementById('t1').click(); document.getElementById('t1').click(); return document.querySelectorAll('#acc [hidden]').length === 2"],
            responsive=True,
        ),
    ],
)

ASSESS = L(
    "Module 9 Quiz and Assignment",
    45,
    r"""
## About this assessment

Complete the quiz and then the assignment.
""",
    quiz=[
        Q("mcq", "Which attribute must be unique within a page?", 0, "`id` identifies one element.", options=["id", "class", "lang", "title"]),
        Q("truefalse", "`<input disabled=\"false\">` is enabled.", False, "A boolean attribute is true whenever it is present."),
        Q("mcq", "How do you read `data-product-id=\"7\"` in JavaScript?", 2, "Hyphenated names become camelCase.", options=["el.data.product-id", "el.getData('productId')", "el.dataset.productId", "el.productId"]),
        Q("multi", "Which values of tabindex are good practice?", [0, 1], "`0` and `-1` are safe; positive numbers create a confusing order.", options=["0", "-1", "5", "10"]),
        Q("short", "Which attribute gives an icon-only button an accessible name?", "aria-label", "`aria-label` supplies the name."),
        Q("fill", "The first rule of ARIA says to use a ____ HTML element if one exists.", "native", "Native elements bring role and behaviour."),
        Q("output", "What does `el.dataset.price + 1` give if `data-price=\"450\"`?", "4501", "`dataset` values are strings, so `+` concatenates."),
        Q("debug", "A script sets `panel.hidden = false` but the button still says aria-expanded=\"false\". What is wrong?", "The aria-expanded attribute was not updated", "Keep the state attribute and the visibility in sync."),
    ],
    assignment=A(
        "Build an accessible FAQ page",
        "Create `faq.html` with a data-driven FAQ and correct attributes.",
        ["Four FAQ items, each with a `button` (`aria-expanded`, `aria-controls`) and a `hidden` panel.",
         "Each item has `data-topic` (\"fees\", \"admissions\" or \"hostel\"); topic filter buttons show only matching items.",
         "A `role=\"status\"` line announces how many items are visible.",
         "The page sets `lang`; one item contains a phrase in another language with its own `lang`.",
         "An icon-only \"Reset\" button with `aria-label`.",
         "No duplicate ids; no console errors."],
        [("ARIA state handling", 30), ("data-* filtering", 25), ("Status announcement", 15), ("Language attributes", 15), ("Correct native elements and ids", 15)],
        ["Test with the keyboard.", "Update the status line after every filter."],
        C(
            "Assignment reference solution",
            pg("FAQ", """  <h1>College FAQ</h1>
  <p>
    <button type="button" data-filter="all">All</button>
    <button type="button" data-filter="fees">Fees</button>
    <button type="button" data-filter="admissions">Admissions</button>
    <button type="button" data-filter="hostel">Hostel</button>
    <button type="button" id="reset" aria-label="Reset filters"><span aria-hidden="true">&#8635;</span></button>
  </p>
  <p id="status" role="status"></p>
  <div id="faq">
    <section data-topic="fees"><h2><button type="button" aria-expanded="false" aria-controls="a1">When are fees due?</button></h2><div id="a1" hidden><p>Fees are due on 1 July.</p></div></section>
    <section data-topic="admissions"><h2><button type="button" aria-expanded="false" aria-controls="a2">Which form do I need?</button></h2><div id="a2" hidden><p>Use the online form. In Hindi: <span lang="hi">फ़ॉर्म</span>.</p></div></section>
    <section data-topic="hostel"><h2><button type="button" aria-expanded="false" aria-controls="a3">Is a hostel available?</button></h2><div id="a3" hidden><p>Yes, for first-year students.</p></div></section>
    <section data-topic="fees"><h2><button type="button" aria-expanded="false" aria-controls="a4">Can I pay in instalments?</button></h2><div id="a4" hidden><p>Yes, in two instalments.</p></div></section>
  </div>
  <script>
    const sections = [...document.querySelectorAll('#faq section')];
    function filter(topic) {
      let n = 0;
      sections.forEach(function (s) { const show = topic === 'all' || s.dataset.topic === topic; s.hidden = !show; if (show) n++; });
      document.getElementById('status').textContent = n + ' questions shown';
    }
    document.querySelectorAll('[data-filter]').forEach(function (b) { b.addEventListener('click', function () { filter(b.dataset.filter); }); });
    document.getElementById('reset').addEventListener('click', function () { filter('all'); });
    document.querySelectorAll('#faq h2 button').forEach(function (b) {
      b.addEventListener('click', function () {
        const open = b.getAttribute('aria-expanded') === 'true';
        b.setAttribute('aria-expanded', String(!open));
        document.getElementById(b.getAttribute('aria-controls')).hidden = open;
      });
    });
    filter('all');
  </script>"""),
            "A FAQ with four questions that open and close, topic filter buttons, an icon-only reset button and a status line like \"4 questions shown\".",
            expect=["document.getElementById('status').textContent === '4 questions shown'",
                    "document.querySelector('[data-filter=fees]').click(); return document.getElementById('status').textContent === '2 questions shown' && document.querySelectorAll('#faq section:not([hidden])').length === 2",
                    "const b = document.querySelector('#faq h2 button'); b.click(); return b.getAttribute('aria-expanded') === 'true' && !document.getElementById(b.getAttribute('aria-controls')).hidden",
                    "document.querySelector('[data-filter=hostel]').click(); document.getElementById('reset').click(); return document.getElementById('status').textContent === '4 questions shown'",
                    "document.getElementById('reset').getAttribute('aria-label') && document.querySelector('[lang=hi]')",
                    "new Set([...document.querySelectorAll('[id]')].map(e => e.id)).size === document.querySelectorAll('[id]').length"],
            responsive=True,
        ),
    ),
)

MODULE = MOD(
    "HTML Attributes and Global Attributes",
    "Attribute syntax, global attributes, data attributes, focus and editing attributes, element-specific attributes and ARIA basics.",
    [L1, L2, L3], PRACTICE, ASSESS,
)
