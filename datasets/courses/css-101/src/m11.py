"""CSS-101 Module 11: CSS Variables, Pseudo-Classes and Pseudo-Elements."""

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
    "CSS Custom Properties (Variables)",
    50,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- declare and use custom properties with `var()` and fallbacks,
- explain scope and inheritance of variables,
- build a theme that switches with a class or a media query,
- change variables from JavaScript.

## Declaring and using

A custom property starts with two dashes. It is declared like any property and read with `var()`:

```css
:root { --brand: #0b3d91; --radius: 8px; --space: 1rem; }
.btn { background: var(--brand); border-radius: var(--radius); padding: var(--space); }
```

`var(--x, fallback)` supplies a fallback used when `--x` is not defined. Names are case-sensitive.

## Scope and inheritance

Custom properties **inherit**. Declared on `:root`, they are global; declared on a component, they apply only to it and its descendants. Overriding a variable in a smaller scope re-themes just that part:

```css
.card--danger { --brand: #c1121f; }
```

Everything inside `.card--danger` that uses `var(--brand)` now turns red, without any extra selectors.

## Themes

Dark mode becomes one block that redefines the same names:

```css
:root { --bg: #fff; --fg: #111; }
:root[data-theme="dark"] { --bg: #14171c; --fg: #f2f2f2; }
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) { --bg: #14171c; --fg: #f2f2f2; } }
```

## Variables are live

Unlike preprocessor variables (Sass), custom properties exist at runtime: they react to media queries, classes and JavaScript.

```js
document.documentElement.style.setProperty('--brand', '#1b7f3b');
getComputedStyle(document.documentElement).getPropertyValue('--brand');
```

## Using them with calc()

`calc(var(--space) * 2)` builds scales from one base value. Note: a variable holds a token sequence, so `--n: 3` is a number you can multiply but not a length until used in `calc()`.

## @property (optional, modern)

`@property --angle { syntax: '<angle>'; inherits: false; initial-value: 0deg; }` registers a typed variable that can be **animated**. It is supported in current evergreen browsers; do not rely on it for essential behaviour.

## Step by step: a themeable card

1. Define `--bg`, `--fg`, `--accent` on `:root`.
2. Style `.card` using only variables.
3. Add `[data-theme="dark"]` overrides.
4. Add a button that toggles the attribute and saves the choice.

## Key takeaways

- Custom properties are runtime values that inherit and can be scoped.
- Themes are just different values for the same names.
- Use fallbacks and keep a small, named vocabulary of tokens.
""",
    code=[
        C(
            "Scoped variables and a theme toggle",
            pg("Variables", """  <div class="card" id="c1"><h2>Normal</h2><button class="btn" type="button">Action</button></div>
  <div class="card card--danger" id="c2"><h2>Danger scope</h2><button class="btn" type="button">Delete</button></div>
  <button id="theme" type="button" aria-pressed="false">Dark theme</button>
  <p id="fb" style="color: var(--missing, rgb(10, 20, 30))">Fallback colour</p>
  <script>
    const root = document.documentElement, t = document.getElementById('theme');
    t.addEventListener('click', () => { const dark = root.dataset.theme !== 'dark'; root.dataset.theme = dark ? 'dark' : 'light'; t.setAttribute('aria-pressed', String(dark)); });
  </script>""",
               """    :root { --bg: #ffffff; --fg: #111111; --brand: #0b3d91; --radius: 8px; --space: 1rem; }
    :root[data-theme='dark'] { --bg: #14171c; --fg: #f2f2f2; --brand: #6ea8ff; }
    body { background: var(--bg); color: var(--fg); font-family: system-ui, sans-serif; padding: var(--space); }
    .card { border: 2px solid var(--brand); border-radius: var(--radius); padding: var(--space); margin-bottom: var(--space); max-width: 20rem; }
    .card--danger { --brand: #c1121f; }
    .btn { background: var(--brand); color: #fff; border: 0; border-radius: var(--radius); padding: calc(var(--space) / 2) var(--space); }
    .card h2 { margin-top: 0; }"""),
            "Two bordered cards: the first uses the blue brand colour, the second redefines `--brand` for itself and turns red. A button switches the whole page between light and dark by changing one attribute. A paragraph shows a fallback colour for an undefined variable.",
            "Only `--brand` is overridden in `.card--danger`; every property that references it inside that card changes at once.",
            expect=[
                "getComputedStyle(document.getElementById('c1')).borderTopColor === 'rgb(11, 61, 145)' && getComputedStyle(document.getElementById('c2')).borderTopColor === 'rgb(193, 18, 31)'",
                "getComputedStyle(document.getElementById('fb')).color === 'rgb(10, 20, 30)'",
                "document.getElementById('theme').click(); return getComputedStyle(document.body).backgroundColor === 'rgb(20, 23, 28)' && getComputedStyle(document.getElementById('c1')).borderTopColor === 'rgb(110, 168, 255)'",
                "document.documentElement.style.setProperty('--space', '2rem'); return getComputedStyle(document.getElementById('c1')).paddingTop === '32px'",
                "return getComputedStyle(document.documentElement).getPropertyValue('--radius').trim() === '8px'",
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Expecting `var()` to work in media-query conditions (it does not).
- Putting spaces in names or forgetting the dashes.
- Creating hundreds of variables instead of a small token set.

## Check your understanding

1. How would you re-theme only one component?
2. What is the second argument of `var()` for?
""",
    links=[(MDN + "Web/CSS/Guides/Cascading_variables/Using_custom_properties", "Using CSS custom properties (MDN Web Docs)"),
           (MDN + "Web/CSS/@property", "@property (MDN Web Docs)")],
)

L2 = L(
    "Pseudo-Classes: State and Structure",
    50,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- style user states (`:hover`, `:focus-visible`, `:active`, `:disabled`),
- style structure (`:first-child`, `:nth-child()`, `:not()`, `:is()`, `:has()`),
- style form validity (`:valid`, `:invalid`, `:required`, `:checked`, `:placeholder-shown`),
- understand the specificity impact of each.

## What a pseudo-class is

A pseudo-class (one colon) selects an element in a **state** or **position**, not by its name or attribute: `a:hover`, `li:nth-child(2)`.

## User-action states

| Pseudo-class | Matches |
|---|---|
| `:hover` | pointer over |
| `:focus` | has focus |
| `:focus-visible` | focus the browser wants shown (keyboard) |
| `:focus-within` | itself or a descendant has focus |
| `:active` | being pressed |
| `:disabled`, `:checked`, `:required` | form control states |

## Structural

- `:first-child`, `:last-child`, `:only-child`
- `:nth-child(2n+1)` (odd), `:nth-child(3)`, `:nth-last-child(-n+2)`
- `:nth-of-type()` counts only elements of the same tag.
- `:not(.x)` negation; `:is(h1, h2, h3)` grouping with the highest specificity of its list; `:where()` same but with zero specificity.
- `:has()` - the long-awaited **parent selector**: `.card:has(img)` selects cards that contain an image, and `form:has(:invalid)` styles a form with any invalid field.

## Forms

`:valid` and `:invalid` react to constraint validation. Show errors only after interaction, otherwise an empty required field is red on page load. A common pattern uses `:user-invalid` (matching only after the user interacted) or a combination such as `:not(:placeholder-shown):invalid`.

## Specificity

A pseudo-class counts like a class (0,1,0). `:where()` contributes nothing; `:is()` and `:not()` contribute their most specific argument. `:has()` likewise takes its argument's specificity.

## Step by step: zebra table and validation styling

1. `tbody tr:nth-child(even) { background: #f3f6fa; }`.
2. `tr:hover { background: #e0ecff; }`.
3. `input:not(:placeholder-shown):invalid { border-color: red; }`.
4. `form:has(:invalid) button { opacity: .5; }`.

## Key takeaways

- Pseudo-classes select by state and position.
- `:focus-visible` for focus rings, `:has()` for parent-aware styles, `:where()` for low-specificity defaults.
- Validate visually only after interaction.
""",
    code=[
        C(
            "Structural and state pseudo-classes",
            pg("Pseudo-classes", """  <table id="t"><thead><tr><th>Course</th><th>Hours</th></tr></thead>
  <tbody><tr><td>HTML</td><td>45</td></tr><tr><td>CSS</td><td>45</td></tr><tr><td>Bootstrap</td><td>40</td></tr><tr><td>JavaScript</td><td>60</td></tr></tbody></table>
  <ul id="l"><li>One</li><li>Two</li><li>Three</li></ul>
  <div class="card" id="withimg"><img src="campus-small.png" width="80" height="50" alt="Campus"> Has an image</div>
  <div class="card" id="noimg">No image</div>""",
               """    body { font-family: system-ui, sans-serif; padding: 12px; }
    table { border-collapse: collapse; margin-bottom: 12px; } th, td { padding: 6px 12px; text-align: left; }
    tbody tr:nth-child(even) { background: #f3f6fa; }
    tbody tr:hover { background: #dce9ff; }
    tbody tr:last-child td { font-weight: 700; }
    #l li:not(:last-child)::after { content: ','; }
    #l { padding: 0; list-style: none; display: flex; gap: 6px; }
    .card { border: 1px solid #ccd; padding: 8px; margin-top: 8px; }
    .card:has(img) { border-color: #0b3d91; background: #eef4ff; }"""),
            "A table with alternating row colours, a hover highlight and a bold last row; a comma-separated list where the last item has no comma; and two cards, only the one containing an image is blue.",
            "`:has(img)` is a parent selector: the card is selected because of what it contains.",
            assets=["campus-small.png"],
            expect=[
                "getComputedStyle(document.querySelector('#t tbody tr:nth-child(2)')).backgroundColor === 'rgb(243, 246, 250)' && getComputedStyle(document.querySelector('#t tbody tr:nth-child(1)')).backgroundColor === 'rgba(0, 0, 0, 0)'",
                "getComputedStyle(document.querySelector('#t tbody tr:last-child td')).fontWeight === '700'",
                "getComputedStyle(document.querySelector('#l li:first-child'), '::after').content === '\",\"' && getComputedStyle(document.querySelector('#l li:last-child'), '::after').content === 'none'",
                "getComputedStyle(document.getElementById('withimg')).borderTopColor === 'rgb(11, 61, 145)' && getComputedStyle(document.getElementById('noimg')).borderTopColor === 'rgb(204, 204, 221)'",
                "return CSS.supports('selector(:has(img))')",
            ],
            responsive=True,
        ),
        C(
            "Form states: :focus-within, :invalid after interaction and :has()",
            pg("Form states", """  <form id="f" novalidate>
    <label for="e">Email</label><input id="e" type="email" required placeholder="you@example.com">
    <label class="chk"><input id="ok" type="checkbox"> I agree</label>
    <button id="go" type="submit">Send</button>
  </form>""",
               """    body { font-family: system-ui, sans-serif; padding: 16px; }
    form { display: grid; gap: 8px; max-width: 20rem; padding: 12px; border: 2px solid #ccd; border-radius: 8px; }
    form:focus-within { border-color: #0b3d91; }
    input[type=email] { padding: 8px; border: 2px solid #8a94a6; border-radius: 6px; }
    input:not(:placeholder-shown):invalid { border-color: #c1121f; background: #fdecea; }
    input:not(:placeholder-shown):valid { border-color: #1b7f3b; }
    .chk:has(:checked) { font-weight: 700; color: #1b7f3b; }
    form:has(:invalid) button { opacity: .5; }
    button:disabled { cursor: not-allowed; }"""),
            "A small form whose border turns blue while any field has focus. The email field turns red once the user has typed something invalid and green when valid; the checkbox label becomes bold and green when ticked; the Send button is faded while the form contains an invalid field.",
            "`:placeholder-shown` is true while the field is empty, so combining `:not(:placeholder-shown)` with `:invalid` avoids a red field on page load.",
            expect=[
                "getComputedStyle(document.getElementById('e')).borderTopColor === 'rgb(138, 148, 166)'",
                "const e = document.getElementById('e'); e.focus(); return getComputedStyle(document.getElementById('f')).borderTopColor === 'rgb(11, 61, 145)'",
                "const e = document.getElementById('e'); e.value = 'abc'; e.dispatchEvent(new Event('input')); return getComputedStyle(e).borderTopColor === 'rgb(193, 18, 31)' && getComputedStyle(document.getElementById('go')).opacity === '0.5'",
                "const e = document.getElementById('e'); e.value = 'a@b.co'; return getComputedStyle(e).borderTopColor === 'rgb(27, 127, 59)' && getComputedStyle(document.getElementById('go')).opacity === '1'",
                "document.getElementById('ok').click(); return getComputedStyle(document.querySelector('.chk')).fontWeight === '700'",
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Styling `:invalid` on page load so every required field is red immediately.
- Removing `:focus` outlines instead of restyling with `:focus-visible`.
- Using `:nth-child` when `:nth-of-type` was intended (mixed tags).

## Check your understanding

1. What does `.card:has(img)` select?
2. Which pseudo-class is best for keyboard focus rings?
""",
    links=[(MDN + "Web/CSS/Pseudo-classes", "Pseudo-classes (MDN Web Docs)"),
           (MDN + "Web/CSS/:has", ":has() (MDN Web Docs)")],
)

L3 = L(
    "Pseudo-Elements: ::before, ::after, ::marker and More",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- generate decorative content with `::before` and `::after`,
- style parts of an element with `::first-line`, `::first-letter`, `::marker`, `::selection`, `::placeholder`,
- use `::backdrop` and `::file-selector-button`,
- know the accessibility limits of generated content.

## Syntax

Pseudo-elements use **two colons**: `::before`. They create or select a **part** of an element rather than a state.

## ::before and ::after

They insert a box as the first or last child of the element. They only render when `content` is set (even `content: ""`). The box can be styled and positioned like any other.

```css
.required::after { content: " *"; color: #c1121f; }
.card::before { content: ""; position: absolute; inset: 0 0 auto 0; height: 4px; background: var(--brand); }
```

Uses: icons from CSS shapes, decorative separators, tooltips, clearfix, overlays, quotation marks, counters (`counter-increment` + `content: counter(step)`).

## Selecting parts of text

| Pseudo-element | Part |
|---|---|
| `::first-line` | first formatted line |
| `::first-letter` | first letter (drop caps) |
| `::marker` | bullet or number of a list item |
| `::selection` | text the user selects |
| `::placeholder` | placeholder text in inputs |
| `::backdrop` | behind a `<dialog>` or fullscreen element |
| `::file-selector-button` | the button inside `<input type=file>` |

## Accessibility notes

- Generated `content` is exposed to most assistive technologies in some browsers: never put essential information in it.
- Decorative text can be hidden from AT with the alternative-text syntax: `content: "→" / "";` (supported in current browsers).
- Selection colours must keep contrast.

## Counters

CSS can number things for you:

```css
ol.steps { counter-reset: step; list-style: none; }
ol.steps li::before { counter-increment: step; content: counter(step); }
```

## Step by step: a numbered steps list

1. Reset a counter on the list.
2. Increment it in `li::before` and show it in a round badge.
3. Style `::marker` for a plain list in the brand colour.
4. Add a custom `::selection` colour.

## Key takeaways

- `::before`/`::after` need `content`; they are decoration, not content.
- Other pseudo-elements style specific parts such as markers, selections and placeholders.
- Counters generate numbering without markup.
""",
    code=[
        C(
            "Generated content, counters and part styling",
            pg("Pseudo-elements", """  <label id="lab" class="req" for="n">Name</label> <input id="n" placeholder="Your name">
  <ol id="steps" class="steps"><li>Write HTML</li><li>Add CSS</li><li>Test it</li></ol>
  <ul id="bul"><li>Marker one</li><li>Marker two</li></ul>
  <p id="drop">Pseudo-elements target parts of an element, such as its first letter.</p>
  <p id="sel">Select this sentence to see a custom selection colour.</p>""",
               """    body { font-family: system-ui, sans-serif; padding: 16px; }
    .req::after { content: ' *'; color: #c1121f; }
    input::placeholder { color: #6b7280; font-style: italic; }
    .steps { counter-reset: step; list-style: none; padding: 0; }
    .steps li { counter-increment: step; display: flex; align-items: center; gap: 8px; margin: 6px 0; }
    .steps li::before { content: counter(step); display: grid; place-items: center; width: 1.6rem; height: 1.6rem; border-radius: 50%; background: #0b3d91; color: #fff; font-weight: 700; }
    #bul li::marker { color: #c1121f; font-size: 1.2em; }
    #drop::first-letter { font-size: 2.4rem; font-weight: 700; float: left; line-height: 1; margin-right: 6px; color: #0b3d91; }
    #sel::selection { background: #ffd166; color: #111; }"""),
            "A label with a red asterisk added by CSS, an input with a grey italic placeholder, a numbered list whose numbers appear in blue circles (1, 2, 3), a bullet list with red markers, a paragraph with a large drop cap and a paragraph that highlights yellow when selected.",
            "None of the asterisk, numbers or drop cap exist in the HTML: they are generated or selected by CSS (the computed `content` of the numbers reads `counter(step)`, the browser resolves the value when painting). Screen readers may or may not announce generated text, so the asterisk is a visual hint only (the field's required state belongs in HTML).",
            expect=[
                "getComputedStyle(document.getElementById('lab'), '::after').content === '\" *\"'",
                "getComputedStyle(document.querySelectorAll('#steps li')[2], '::before').content === 'counter(step)' && document.querySelectorAll('#steps li').length === 3",
                "getComputedStyle(document.querySelector('#bul li'), '::marker').color === 'rgb(193, 18, 31)'",
                "getComputedStyle(document.getElementById('drop'), '::first-letter').fontSize === '38.4px'",
                "getComputedStyle(document.getElementById('n'), '::placeholder').fontStyle === 'italic'",
                "getComputedStyle(document.getElementById('sel'), '::selection').backgroundColor === 'rgb(255, 209, 102)'",
            ],
            responsive=True,
        ),
        C(
            "A card with a decorative accent and a tooltip from attr()",
            pg("Accent", """  <div class="card" id="card"><h2>Web Development</h2><p>12 modules</p><a id="help" class="help" href="#help" data-tip="Opens the syllabus">Syllabus</a></div>""",
               """    body { font-family: system-ui, sans-serif; padding: 24px; }
    .card { position: relative; width: 16rem; padding: 1rem; padding-top: 1.25rem; border: 1px solid #ccd; border-radius: 10px; overflow: hidden; }
    .card::before { content: ''; position: absolute; inset: 0 0 auto 0; height: 6px; background: linear-gradient(90deg, #0b3d91, #2a9d8f); }
    .card h2 { margin: 0 0 .25rem; font-size: 1.1rem; }
    .help { position: relative; }
    .help::after { content: attr(data-tip); position: absolute; left: 0; bottom: 130%; background: #222; color: #fff; padding: 4px 8px; border-radius: 4px; white-space: nowrap; opacity: 0; pointer-events: none; font-size: .8rem; }
    .help:hover::after, .help:focus-visible::after { opacity: 1; }
    .card { overflow: visible; }"""),
            "A card with a gradient strip across its top edge. Hovering or focusing the \"Syllabus\" link shows a dark bubble with the text taken from its `data-tip` attribute.",
            "`content: attr(data-tip)` copies an attribute's value into generated content, which keeps the text out of the CSS file. Because the tooltip is decoration, the link text itself must still be meaningful.",
            expect=[
                "getComputedStyle(document.getElementById('card'), '::before').height === '6px'",
                "getComputedStyle(document.getElementById('help'), '::after').content === '\"Opens the syllabus\"'",
                "getComputedStyle(document.getElementById('help'), '::after').opacity === '0'",
                "document.getElementById('help').focus(); return getComputedStyle(document.getElementById('help'), '::after').opacity === '1' || !document.getElementById('help').matches(':focus-visible')",
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Using one colon for modern pseudo-elements (it works for a few legacy ones only).
- Forgetting `content`, so the box never appears.
- Putting essential text or information in generated content.

## Check your understanding

1. Why does `::before` need the `content` property?
2. How can you number list items without writing numbers in HTML?
""",
    links=[(MDN + "Web/CSS/Pseudo-elements", "Pseudo-elements (MDN Web Docs)"),
           (MDN + "Web/CSS/CSS_counter_styles/Using_CSS_counters", "Using CSS counters (MDN Web Docs)")],
)

PRACTICE = L(
    "Practice: Variables and Pseudo-Selectors (Three Levels)",
    55,
    r"""
## How to use this lesson

Build each example, then compare computed values with the solution.

## Level 1 - Beginner: token-driven buttons

Define colour and spacing variables and use them in two button styles.

## Level 2 - Intermediate: zebra table with hover and last-row styling

Use `:nth-child`, `:hover` and `:last-child`.

## Level 3 - Advanced: step tracker

A numbered progress list built with counters and `::before`, with the current step highlighted via `:has()` or a class.
""",
    code=[
        C(
            "Level 1 solution",
            pg("Tokens", """  <button id="p" class="btn" type="button">Primary</button> <button id="s" class="btn btn--s" type="button">Secondary</button>""",
               """    :root { --brand: #0b3d91; --on-brand: #fff; --pad: .6rem 1.2rem; --r: 6px; }
    .btn { background: var(--brand); color: var(--on-brand); padding: var(--pad); border: 2px solid var(--brand); border-radius: var(--r); }
    .btn--s { background: transparent; color: var(--brand); }"""),
            "A solid and an outlined button driven by the same variables.",
            expect=["getComputedStyle(document.getElementById('p')).backgroundColor === 'rgb(11, 61, 145)' && getComputedStyle(document.getElementById('s')).color === 'rgb(11, 61, 145)'"],
            responsive=True,
        ),
        C(
            "Level 2 solution",
            pg("Zebra", """  <table id="z"><tbody><tr><td>A</td></tr><tr><td>B</td></tr><tr><td>C</td></tr><tr><td>D</td></tr></tbody></table>""",
               "    td { padding: 6px 12px; }\n    tr:nth-child(even) { background: #eef4ff; }\n    tr:hover { background: #dce9ff; }\n    tr:last-child { font-weight: 700; }"),
            "Alternating rows, a hover highlight and a bold last row.",
            expect=["getComputedStyle(document.querySelector('#z tr:nth-child(2)')).backgroundColor === 'rgb(238, 244, 255)'", "getComputedStyle(document.querySelector('#z tr:last-child')).fontWeight === '700'"],
            responsive=True,
        ),
        C(
            "Level 3 solution",
            pg("Steps", """  <ol id="tr" class="tr"><li>Account</li><li class="current" aria-current="step">Profile</li><li>Confirm</li></ol>""",
               """    .tr { counter-reset: s; display: flex; gap: 16px; list-style: none; padding: 0; flex-wrap: wrap; }
    .tr li { counter-increment: s; display: flex; align-items: center; gap: 6px; color: #6b7280; }
    .tr li::before { content: counter(s); display: grid; place-items: center; width: 1.6rem; height: 1.6rem; border-radius: 50%; border: 2px solid currentColor; font-weight: 700; }
    .tr li.current { color: #0b3d91; font-weight: 700; }
    .tr li.current::before { background: #0b3d91; color: #fff; }"""),
            "Three numbered steps; the current one (Profile) is blue with a filled circle.",
            expect=["getComputedStyle(document.querySelectorAll('#tr li')[1], '::before').content === 'counter(s)'", "getComputedStyle(document.querySelector('#tr li.current'), '::before').backgroundColor === 'rgb(11, 61, 145)'"],
            responsive=True,
        ),
    ],
)

ASSESS = L(
    "Module 11 Quiz and Assignment",
    45,
    r"""
## About this assessment

Complete the quiz and the assignment.
""",
    quiz=[
        Q("mcq", "How do you read a custom property named --brand?", 1, "With var(--brand).", options=["$brand", "var(--brand)", "get(--brand)", "--brand()"]),
        Q("mcq", "Which pseudo-class is the parent selector?", 2, "`:has()`.", options=[":parent", ":is()", ":has()", ":not()"]),
        Q("truefalse", "`::before` renders without a `content` property.", False, "It needs `content`."),
        Q("multi", "Which are pseudo-elements?", [0, 2, 3], "`::marker`, `::placeholder` and `::selection` are pseudo-elements.", options=["::marker", ":hover", "::placeholder", "::selection"]),
        Q("short", "Which pseudo-class shows focus rings for keyboard users?", ":focus-visible", "`:focus-visible`."),
        Q("fill", "`:root { --space: 1rem }` then `padding: calc(var(--space) * ____)` doubles it.", "2", "Multiply by 2."),
        Q("output", "What colour does `color: var(--x, red)` give when --x is not defined?", "red", "The fallback is used."),
        Q("debug", "A required field is red as soon as the page loads. How can you fix it?", "Use :not(:placeholder-shown):invalid or :user-invalid", "Only style invalid after interaction."),
    ],
    assignment=A(
        "Themeable course card system",
        "Build a themeable course card list that uses variables, pseudo-classes and pseudo-elements.",
        ["A token set on `:root` (colour, radius, spacing) with a dark theme via `[data-theme]` and a toggle button.",
         "Cards with a decorative `::before` accent and a numbered badge using CSS counters.",
         "`:has()` to highlight cards that contain a 'New' badge.",
         "Keyboard-visible focus styling with `:focus-visible`.",
         "Zebra-striped summary table using `:nth-child`."],
        [("Variables and theming", 30), ("Pseudo-element usage", 20), ("Pseudo-class and :has() usage", 20), ("Accessibility (focus, toggle state)", 20), ("Code quality", 10)],
        ["Use `aria-pressed` on the toggle.", "Do not put essential text in generated content."],
        C(
            "Assignment reference solution",
            pg("Cards", """  <button id="theme" type="button" aria-pressed="false">Dark theme</button>
  <ol id="cards" class="cards">
    <li class="card" id="c1"><h2>HTML-101</h2><p>Structure the web.</p></li>
    <li class="card" id="c2"><h2>CSS-101</h2><p>Style it.</p><span class="new">New</span></li>
    <li class="card" id="c3"><h2>BST-101</h2><p>Build faster.</p></li>
  </ol>
  <table id="sum"><tbody><tr><td>Courses</td><td>3</td></tr><tr><td>Hours</td><td>130</td></tr><tr><td>Level</td><td>Beginner</td></tr></tbody></table>
  <script>
    const t = document.getElementById('theme'), r = document.documentElement;
    t.addEventListener('click', () => { const d = r.dataset.theme !== 'dark'; r.dataset.theme = d ? 'dark' : 'light'; t.setAttribute('aria-pressed', String(d)); });
  </script>""",
               """    :root { --bg: #fff; --fg: #111; --brand: #0b3d91; --card: #eef4ff; --radius: 10px; --space: 1rem; }
    :root[data-theme='dark'] { --bg: #14171c; --fg: #f2f2f2; --brand: #6ea8ff; --card: #1f2a3c; }
    body { background: var(--bg); color: var(--fg); font-family: system-ui, sans-serif; padding: var(--space); }
    button { background: var(--brand); color: var(--bg); border: 0; border-radius: var(--radius); padding: .5rem 1rem; }
    button:focus-visible { outline: 3px solid #ffbf47; outline-offset: 2px; }
    .cards { counter-reset: n; list-style: none; padding: 0; display: grid; gap: var(--space); grid-template-columns: repeat(auto-fit, minmax(12rem, 1fr)); }
    .card { counter-increment: n; position: relative; background: var(--card); border-radius: var(--radius); padding: calc(var(--space) * 1.5) var(--space) var(--space); overflow: hidden; }
    .card::before { content: ''; position: absolute; inset: 0 0 auto 0; height: 5px; background: var(--brand); }
    .card::after { content: counter(n); position: absolute; top: 12px; right: 12px; width: 1.6rem; height: 1.6rem; border-radius: 50%; background: var(--brand); color: var(--bg); display: grid; place-items: center; font-weight: 700; }
    .card h2 { margin: 0 0 .25rem; font-size: 1.1rem; } .card p { margin: 0; }
    .card:has(.new) { outline: 2px solid var(--brand); }
    .new { display: inline-block; margin-top: .5rem; padding: 0 .5rem; border-radius: 999px; background: #c1121f; color: #fff; font-size: .8rem; }
    #sum { border-collapse: collapse; } #sum td { padding: 6px 12px; } #sum tr:nth-child(even) { background: var(--card); }"""),
            "A set of three course cards with accent strips, numbered badges and a highlighted card that contains a \"New\" label, a zebra summary table and a button that switches between light and dark themes.",
            expect=["getComputedStyle(document.getElementById('c3'), '::after').content === 'counter(n)'",
                    "getComputedStyle(document.getElementById('c2')).outlineStyle === 'solid' && getComputedStyle(document.getElementById('c1')).outlineStyle === 'none'",
                    "getComputedStyle(document.getElementById('c1'), '::before').height === '5px'",
                    "document.getElementById('theme').click(); return getComputedStyle(document.body).backgroundColor === 'rgb(20, 23, 28)' && document.getElementById('theme').getAttribute('aria-pressed') === 'true'",
                    "getComputedStyle(document.querySelector('#sum tr:nth-child(2)')).backgroundColor === 'rgb(238, 244, 255)'",
                    {"js": "return document.documentElement.scrollWidth <= innerWidth", "at": "mobile"}],
            responsive=True,
        ),
    ),
)

MODULE = MOD(
    "CSS Variables, Pseudo-Classes and Pseudo-Elements",
    "Custom properties and theming, state and structural pseudo-classes including :has(), and generated content with pseudo-elements.",
    [L1, L2, L3], PRACTICE, ASSESS,
)
