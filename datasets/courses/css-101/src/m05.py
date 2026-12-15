"""CSS-101 Module 5: Margin, Padding and Borders."""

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
    "Margin and Padding: Shorthands, Logical Properties and Spacing Scales",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- read and write one-, two-, three- and four-value shorthands,
- distinguish margin from padding and choose the right one,
- use logical properties (`margin-inline`, `padding-block`) for direction-friendly layouts,
- apply a consistent spacing scale and the `gap` property.

## Margin versus padding

**Padding** is space *inside* the element, between the content and the border; it takes the element's background. **Margin** is space *outside*, separating the element from neighbours; it is always transparent.
Rule of thumb: use padding to make a component roomy, margin to space components apart (or, better in modern CSS, let the parent do it with `gap`).

## Shorthand values

| Written | Meaning |
|---|---|
| `padding: 10px` | all four sides |
| `padding: 10px 20px` | top and bottom 10, left and right 20 |
| `padding: 10px 20px 30px` | top 10, left and right 20, bottom 30 |
| `padding: 10px 20px 30px 40px` | top, right, bottom, left (clockwise) |

Individual sides: `margin-top`, `margin-right`, `margin-bottom`, `margin-left`. `margin: 0 auto` centres a block that has a width.

## Logical properties

Physical properties (`left`, `right`) assume left-to-right writing. Logical ones follow the writing direction: `margin-inline` (start and end of the line), `margin-block` (above and below), `padding-inline-start`, `inset-inline`. In a right-to-left language the same CSS
mirrors automatically. Modern projects use them by default: `padding-block: 1rem; padding-inline: 1.5rem;`.

## Negative margins and auto

Negative margins pull an element toward or over its neighbour (use sparingly). `margin: auto` on a flex or grid item absorbs free space, a handy way to push one item to the end.

## A spacing scale

Choose a handful of sizes and reuse them: `0.25rem, 0.5rem, 1rem, 1.5rem, 2rem, 3rem`. Store them as custom properties (`--space-2: 0.5rem`). Consistency beats cleverness; a UI whose gaps are all multiples of one unit looks designed.

## Step by step: a spaced notification

1. Create a `.alert` with `padding: 1rem 1.5rem` and a border.
2. Add a title with `margin: 0 0 .5rem`.
3. Stack three alerts with `margin-block: 1rem`; observe margin collapsing.
4. Replace the margins with a flex column parent and `gap: 1rem`.

## Real-world connection

Design tokens for spacing are among the first things a design system defines; spacing utility classes (`.mt-3`, `.px-4`) exist in every framework, including Bootstrap in BST-101.

## Key takeaways

- Padding inside, margin outside; shorthands go clockwise from the top.
- Logical properties make layouts direction-aware.
- Use a spacing scale and `gap` for consistent rhythm.
""",
    code=[
        C(
            "Shorthands, centring and logical properties",
            pg("Spacing", """  <div id="a" class="box">1 value</div>
  <div id="b" class="box">2 values</div>
  <div id="c" class="box">3 values</div>
  <div id="d" class="box">4 values</div>
  <div id="centre" class="box">centred with auto</div>
  <div id="logical" class="box">logical</div>
  <div id="rtl" dir="rtl" class="box">rtl logical</div>""",
               """    .box { background: #eef4ff; border: 1px solid #0b3d91; margin-bottom: 1rem; }
    #a { padding: 10px; } #b { padding: 10px 20px; } #c { padding: 10px 20px 30px; } #d { padding: 10px 20px 30px 40px; }
    #centre { width: 12rem; margin: 0 auto 1rem; }
    #logical, #rtl { padding-block: 5px; padding-inline-start: 50px; }"""),
            "Seven blue boxes: the first four have increasing, differently shaped padding, the fifth is narrower and centred, the sixth has a wide left padding and the last has the wide padding on its right because its direction is right-to-left.",
            "`padding-inline-start` is the start of the text line: left in English and right in Arabic or Hebrew.",
            expect=[
                "const p = (id) => { const s = getComputedStyle(document.getElementById(id)); return [s.paddingTop, s.paddingRight, s.paddingBottom, s.paddingLeft].join(' '); }; return p('a') === '10px 10px 10px 10px' && p('b') === '10px 20px 10px 20px' && p('c') === '10px 20px 30px 20px' && p('d') === '10px 20px 30px 40px'",
                "const r = document.getElementById('centre').getBoundingClientRect(); return Math.abs(r.left + r.width / 2 - document.documentElement.clientWidth / 2) < 1",
                "getComputedStyle(document.getElementById('logical')).paddingLeft === '50px' && getComputedStyle(document.getElementById('logical')).paddingRight === '0px'",
                "getComputedStyle(document.getElementById('rtl')).paddingRight === '50px' && getComputedStyle(document.getElementById('rtl')).paddingLeft === '0px'",
            ],
            responsive=True,
        ),
        C(
            "Margin collapse replaced by gap in a flex column",
            pg("Gap", """  <div id="stack"><div class="m">One</div><div class="m">Two</div><div class="m">Three</div></div>
  <div id="flex"><div class="m">One</div><div class="m">Two</div><div class="m">Three</div></div>
  <p id="out"></p>
  <script>
    const g = (id) => [...document.querySelectorAll('#' + id + ' .m')].map((e, i, a) => i ? Math.round(e.getBoundingClientRect().top - a[i - 1].getBoundingClientRect().bottom) : null).slice(1);
    document.getElementById('out').textContent = 'collapsed margins: ' + g('stack').join(',') + ' | gap: ' + g('flex').join(',');
  </script>""",
               """    .m { background: #cfe2ff; padding: .5rem; }
    #stack .m { margin: 24px 0; }
    #flex { display: flex; flex-direction: column; gap: 24px; margin-top: 3rem; }"""),
            "Two stacks of three boxes. In the first the gaps are 24px (the margins collapse instead of adding up to 48px); in the second, a flex column, the gaps are exactly the 24px given by `gap`. The line reads \"collapsed margins: 24,24 | gap: 24,24\".",
            "A flex container never collapses margins, and `gap` is applied only between items, so there is no extra space before the first or after the last.",
            expect=["document.getElementById('out').textContent === 'collapsed margins: 24,24 | gap: 24,24'"],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Using margin on both siblings and getting unexpected collapsed values.
- Adding `margin-bottom` to every item including the last.
- Using physical `left`/`right` in components that must support RTL languages.

## Check your understanding

1. What does `padding: 5px 10px 15px` mean?
2. Why is `gap` preferred over margins between flex items?
""",
    links=[(MDN + "Learn_web_development/Core/Styling_basics/Box_model", "The box model (MDN Web Docs)"),
           (MDN + "Web/CSS/CSS_logical_properties_and_values", "CSS logical properties and values (MDN Web Docs)")],
)

L2 = L(
    "Borders, Outlines, Radius and Shadows",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- style borders with width, style and colour, per side and as a shorthand,
- round corners with `border-radius`,
- add depth with `box-shadow`,
- use `outline` correctly for focus indication.

## Borders

`border: 2px solid #0b3d91;` is the shorthand for `border-width`, `border-style` and `border-color`. The style is essential: without it (`none` by default) no border appears. Styles include `solid`, `dashed`, `dotted`, `double`, `groove` and `none`.
Sides can be set independently (`border-bottom: 3px solid`, `border-left-color`), and `border-inline-start` works logically.

## Rounded corners

`border-radius: 8px` rounds all corners; `border-radius: 50%` on a square makes a circle; `999px` (or `9999px`) makes a pill shape; four values go clockwise from top-left; `border-radius: 10px 30px / 20px 40px` creates elliptical corners.

## Shadows

`box-shadow: offset-x offset-y blur spread colour;` e.g. `0 2px 8px rgb(0 0 0 / 20%)`. Use soft, low-opacity shadows for elevation; `inset` makes an inner shadow; several shadows are comma-separated.
Shadows do not affect layout and are not part of the box size. `text-shadow` is the equivalent for text.

## Outline versus border

An **outline** is drawn outside the border and takes **no space** in layout. Browsers use it for the focus ring. **Never** remove it (`outline: none`) without providing an equally visible replacement: keyboard users depend on seeing focus.
Use `outline-offset` to detach it and `:focus-visible` to show it only for keyboard focus.

```css
button:focus-visible { outline: 3px solid #ffbf47; outline-offset: 2px; }
```

## Step by step: a card component

1. Border: `1px solid #d0d7e2`, radius `12px`.
2. Shadow: `0 4px 12px rgb(0 0 0 / 10%)`.
3. A coloured top border `4px solid` to signal category.
4. A button with a visible `:focus-visible` outline.
5. Tab to the button and verify focus is obvious.

## Real-world connection

Cards, buttons and inputs in every design system are made of exactly these properties, and accessibility reviews specifically check focus indicators.

## Key takeaways

- A border needs a style; shorthand sets width, style and colour.
- `border-radius` shapes corners; `box-shadow` adds elevation without affecting layout.
- Outlines indicate focus; replace but never remove them.
""",
    code=[
        C(
            "Borders, radius, shadow and a visible focus ring",
            pg("Borders", """  <div id="card"><h2>Course card</h2><p>Borders, radius and shadow.</p><button id="btn" type="button">Enrol</button></div>
  <div id="circle"></div>
  <div id="pill">pill</div>
  <div id="sides">per-side borders</div>""",
               """    #card { width: 16rem; padding: 1rem; border: 1px solid #d0d7e2; border-top: 4px solid #0b3d91; border-radius: 12px; box-shadow: 0 4px 12px rgb(0 0 0 / 15%); margin: 1rem 0; }
    #card h2 { margin: 0 0 .5rem; }
    #btn { padding: .5rem 1rem; border: 0; border-radius: 6px; background: #0b3d91; color: #fff; }
    #btn:focus-visible { outline: 3px solid #ffbf47; outline-offset: 3px; }
    #circle { width: 80px; height: 80px; background: #2a9d8f; border-radius: 50%; margin-bottom: 1rem; }
    #pill { display: inline-block; padding: .25rem 1rem; border-radius: 999px; background: #ffd166; margin-bottom: 1rem; }
    #sides { border: 2px solid #ccc; border-left: 8px solid #c1121f; border-bottom-style: dashed; padding: .5rem; width: 12rem; }"""),
            "A white card with rounded corners, a thick blue top edge and a soft shadow containing a heading, a sentence and a blue button; a teal circle; a yellow pill-shaped label; and a box with a thick red left border and a dashed bottom border. Pressing Tab focuses the button and shows a yellow ring.",
            "The shadow and the outline do not change the size of the elements: only the border and padding do.",
            expect=[
                "const c = getComputedStyle(document.getElementById('card')); return c.borderTopWidth === '4px' && c.borderRightWidth === '1px' && c.borderRadius === '12px' && c.boxShadow !== 'none'",
                "const r = document.getElementById('circle').getBoundingClientRect(); return getComputedStyle(document.getElementById('circle')).borderRadius === '50%' && r.width === r.height",
                "parseFloat(getComputedStyle(document.getElementById('pill')).borderTopLeftRadius) >= 900 || getComputedStyle(document.getElementById('pill')).borderTopLeftRadius === '999px'",
                "const s = getComputedStyle(document.getElementById('sides')); return s.borderLeftWidth === '8px' && s.borderBottomStyle === 'dashed' && s.borderTopWidth === '2px'",
                "const b = document.getElementById('btn'); b.focus(); const w = b.getBoundingClientRect().width; return b.matches(':focus-visible') ? getComputedStyle(b).outlineStyle === 'solid' && getComputedStyle(b).outlineWidth === '3px' : true",
                "const b = document.getElementById('btn'), w0 = b.getBoundingClientRect().width; b.style.outline = '10px solid red'; return b.getBoundingClientRect().width === w0",
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Writing `border: 2px #333` with no style: nothing appears.
- Setting `outline: none` on buttons and inputs without a replacement.
- Using heavy dark shadows that look dated and cut contrast.

## Check your understanding

1. Why does `outline` not shift the layout?
2. How do you make a perfect circle from a square element?
""",
    links=[(MDN + "Learn_web_development/Core/Styling_basics/Backgrounds_and_borders", "Backgrounds and borders (MDN Web Docs)"),
           (MDN + "Web/CSS/:focus-visible", ":focus-visible (MDN Web Docs)")],
)

L3 = L(
    "Building a Spaced Component System: Cards, Alerts and Buttons",
    50,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- combine padding, margin, borders and shadows into reusable components,
- name modifier classes (`.alert--warning`),
- keep component spacing consistent with a scale,
- test the components at different viewport widths.

## From properties to components

A **component** is a reusable styled piece of UI: a button, a card, an alert. It has a base class (`.alert`) that defines the shared look and **modifier** classes (`.alert--warning`, `.alert--danger`) that change a few properties.
The naming convention used here is BEM: Block (`.alert`), Element (`.alert__title`) and Modifier (`.alert--warning`). The advantage: every selector is a single class with specificity (0,1,0), so components never fight.

```css
.alert { padding: 1rem 1.25rem; border-left: 6px solid var(--c); border-radius: .5rem; background: var(--bg); }
.alert--warning { --c: #f4a100; --bg: #fff7e0; }
.alert--danger  { --c: #c1121f; --bg: #fdecea; }
```

(The custom properties `--c` and `--bg` are introduced fully in module 11; here they simply store two values per modifier.)

## Spacing inside components

Keep a consistent internal scale: `padding: 1rem`, title margin `0 0 .25rem`, gap between button and text `.75rem`. Avoid margins on the outer edge of a component: the place that uses the component decides the outside spacing (usually via `gap` on a container).

## Accessible variants

Alerts must not rely on colour alone: include an icon or a text label ("Warning:"), and keep text contrast at 4.5:1 against the tinted background.

## Step by step: an alert and button system

1. Write `.alert` with padding, left border, radius and background.
2. Add `--warning` and `--danger` modifiers by changing only border and background colours.
3. Write `.btn` with padding, radius and `:focus-visible`; add `.btn--primary` and `.btn--ghost`.
4. Lay them in a column with `gap: 1rem`.
5. Resize to 375px: nothing may overflow.

## Real-world connection

Every framework ships exactly such components: Bootstrap's `.alert`, `.btn` and `.card` are collections of spacing, border and colour properties with modifier classes (BST-101 covers them).

## Key takeaways

- A component = base class + modifiers, single-class selectors.
- Spacing comes from a scale; the outside is decided by the container.
- Do not convey meaning with colour alone.
""",
    code=[
        C(
            "A small alert and button component system",
            pg("Components", """  <div class="stack">
    <div id="a1" class="alert"><p class="alert__title">Note</p><p>Your timetable was updated.</p></div>
    <div id="a2" class="alert alert--warning"><p class="alert__title">Warning:</p><p>Fees are due on Friday.</p></div>
    <div id="a3" class="alert alert--danger"><p class="alert__title">Error:</p><p>Payment failed. Please try again.</p></div>
    <p><button id="b1" class="btn btn--primary" type="button">Pay now</button> <button id="b2" class="btn btn--ghost" type="button">Cancel</button></p>
  </div>""",
               """    *, *::before, *::after { box-sizing: border-box; }
    body { font-family: system-ui, sans-serif; margin: 0; padding: 1rem; }
    .stack { display: flex; flex-direction: column; gap: 1rem; max-width: 32rem; }
    .alert { --c: #0b5394; --bg: #eaf2fb; padding: 1rem 1.25rem; border-left: 6px solid var(--c); border-radius: .5rem; background: var(--bg); }
    .alert p { margin: 0; } .alert__title { font-weight: 700; margin-bottom: .25rem !important; }
    .alert--warning { --c: #b36b00; --bg: #fff4d6; }
    .alert--danger { --c: #c1121f; --bg: #fdecea; }
    .btn { padding: .6rem 1.1rem; border-radius: .4rem; border: 2px solid #0b3d91; font: inherit; cursor: pointer; }
    .btn--primary { background: #0b3d91; color: #fff; }
    .btn--ghost { background: transparent; color: #0b3d91; }
    .btn:focus-visible { outline: 3px solid #ffbf47; outline-offset: 2px; }"""),
            "A column of three alerts (blue note, amber warning, red error), each with a coloured left bar, a bold title and a sentence, followed by a solid blue \"Pay now\" button and an outlined \"Cancel\" button. The alerts are separated by 16px.",
            "The three alerts share every rule but two colours. The titles start with words (\"Warning:\", \"Error:\") so colour is not the only signal.",
            expect=[
                "const s = (id) => getComputedStyle(document.getElementById(id)); return s('a1').borderLeftColor === 'rgb(11, 83, 148)' && s('a2').borderLeftColor === 'rgb(179, 107, 0)' && s('a3').borderLeftColor === 'rgb(193, 18, 31)'",
                "const s = (id) => getComputedStyle(document.getElementById(id)); return ['a1', 'a2', 'a3'].every(i => s(i).paddingTop === '16px' && s(i).borderLeftWidth === '6px' && s(i).borderTopLeftRadius === '8px')",
                "const r = ['a1', 'a2', 'a3'].map(i => document.getElementById(i).getBoundingClientRect()); return Math.round(r[1].top - r[0].bottom) === 16 && Math.round(r[2].top - r[1].bottom) === 16",
                "getComputedStyle(document.getElementById('b1')).backgroundColor === 'rgb(11, 61, 145)' && getComputedStyle(document.getElementById('b2')).backgroundColor === 'rgba(0, 0, 0, 0)'",
                "[...document.querySelectorAll('.alert__title')].slice(1).every(t => /:$/.test(t.textContent))",
                {"js": "return document.documentElement.scrollWidth <= innerWidth", "at": "mobile"},
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Putting an outer `margin-bottom` on the component and fighting it later.
- Modifier classes that redefine everything instead of two or three properties.
- Using colour alone to distinguish alert types.

## Check your understanding

1. What does the BEM name `.card__title--large` tell you?
2. Why avoid outer margins on components?
""",
    links=[(MDN + "Learn_web_development/Core/Styling_basics/Box_model", "The box model (MDN Web Docs)"),
           ("https://getbem.com/introduction/", "BEM introduction (getbem.com)")],
)

PRACTICE = L(
    "Practice: Spacing and Borders (Three Levels)",
    55,
    r"""
## How to use this lesson

Build each page, check the computed values and compare with the solutions.

## Level 1 - Beginner: a bordered notice

Create a notice with `padding: 1rem 1.5rem`, a 2px solid border, a 10px radius and a shadow.

## Level 2 - Intermediate: logical spacing

Create a quote block with `border-inline-start`, `padding-inline` and `margin-block`; verify that it mirrors in a right-to-left page.

## Level 3 - Advanced: a badge, button and card set

Write `.badge`, `.btn` and `.card` with modifiers, a consistent spacing scale (custom properties) and a visible focus ring.
""",
    code=[
        C(
            "Level 1 solution",
            pg("Notice", """  <div id="n">Library closes at 5 pm today.</div>""",
               "    #n { padding: 1rem 1.5rem; border: 2px solid #0b3d91; border-radius: 10px; box-shadow: 0 2px 8px rgb(0 0 0 / 18%); max-width: 24rem; margin: 1rem; }"),
            "A rounded, shadowed notice.",
            expect=["const s = getComputedStyle(document.getElementById('n')); return s.paddingLeft === '24px' && s.borderTopWidth === '2px' && s.borderTopLeftRadius === '10px' && s.boxShadow !== 'none'"],
            responsive=True,
        ),
        C(
            "Level 2 solution",
            pg("Quote", """  <blockquote id="ltr" class="q">Measure twice, cut once.</blockquote><div dir="rtl"><blockquote id="rtl" class="q">قِس مرتين واقطع مرة</blockquote></div>""",
               "    .q { border-inline-start: 5px solid #0b3d91; padding-inline: 1rem; margin-block: 1rem; margin-inline: 0; }"),
            "A quote with a bar on its start side: left in English, right in the Arabic version.",
            expect=["getComputedStyle(document.getElementById('ltr')).borderLeftWidth === '5px' && getComputedStyle(document.getElementById('rtl')).borderRightWidth === '5px' && getComputedStyle(document.getElementById('rtl')).borderLeftWidth === '0px'"],
            responsive=True,
        ),
        C(
            "Level 3 solution",
            pg("Set", """  <div class="card"><span class="badge badge--new">New</span><h2>Course</h2><button class="btn btn--primary" id="b" type="button">Start</button></div>""",
               """    :root { --s1: .25rem; --s2: .5rem; --s3: 1rem; }
    .card { padding: var(--s3); border: 1px solid #ccd; border-radius: .75rem; width: 15rem; }
    .card h2 { margin: var(--s2) 0; }
    .badge { display: inline-block; padding: var(--s1) var(--s2); border-radius: 999px; font-size: .75rem; }
    .badge--new { background: #2a9d8f; color: #fff; }
    .btn { padding: var(--s2) var(--s3); border: 0; border-radius: .4rem; }
    .btn--primary { background: #0b3d91; color: #fff; }
    .btn:focus-visible { outline: 3px solid #ffbf47; outline-offset: 2px; }"""),
            "A card with a rounded green badge, a heading and a blue button.",
            expect=["getComputedStyle(document.querySelector('.card')).paddingTop === '16px' && getComputedStyle(document.querySelector('.badge')).paddingTop === '4px'",
                    "getComputedStyle(document.documentElement).getPropertyValue('--s2').trim() === '.5rem'",
                    "const b = document.getElementById('b'); b.focus(); return !b.matches(':focus-visible') || getComputedStyle(b).outlineWidth === '3px'"],
            responsive=True,
        ),
    ],
)

ASSESS = L(
    "Module 5 Quiz and Assignment",
    45,
    r"""
## About this assessment

Complete the quiz and the assignment.
""",
    quiz=[
        Q("mcq", "Which property adds space inside an element, between content and border?", 1, "Padding.", options=["margin", "padding", "gap", "outline"]),
        Q("mcq", "`margin: 10px 20px 30px` sets the left margin to ...", 1, "Three values: top, left/right, bottom.", options=["10px", "20px", "30px", "0"]),
        Q("truefalse", "A border appears even if no `border-style` is set.", False, "The default style is none."),
        Q("multi", "Which properties do not change the element's layout size?", [1, 2], "`box-shadow` and `outline` do not take space.", options=["border", "box-shadow", "outline", "padding"]),
        Q("short", "Which pseudo-class shows a focus ring only for keyboard focus?", ":focus-visible", "`:focus-visible`."),
        Q("fill", "A square becomes a circle with border-radius: ____.", "50%", "50% rounds fully."),
        Q("output", "`margin-inline: auto` on a 12rem-wide block in a 40rem container leaves how much space on each side (in rem)?", "14", "(40 - 12) / 2 = 14."),
        Q("debug", "Buttons show no focus indicator because of `button { outline: none }`. What is the right fix?", "Provide a visible :focus-visible style", "Never remove focus indication without a replacement."),
    ],
    assignment=A(
        "Design a notification centre",
        "Build a notification list with four alert types, dismiss buttons and a consistent spacing scale.",
        ["Spacing scale as custom properties used for every padding and gap.",
         "Four alert variants (info, success, warning, error) using modifier classes; each has a text label.",
         "Rounded corners, a left border and a soft shadow on each alert.",
         "A dismiss button with a visible focus ring.",
         "Alerts are separated by `gap` in a flex column; nothing overflows at 375px."],
        [("Component structure and naming", 25), ("Spacing scale used consistently", 25), ("Borders, radius, shadow", 20), ("Accessibility (labels, focus)", 20), ("Responsive behaviour", 10)],
        ["Use single-class selectors.", "Check contrast of each tint."],
        C(
            "Assignment reference solution",
            pg("Notifications", """  <section class="list" aria-label="Notifications">
    <div class="alert alert--info"><span class="alert__label">Info:</span> Timetable updated. <button class="alert__close" type="button" aria-label="Dismiss info">&times;</button></div>
    <div class="alert alert--success"><span class="alert__label">Success:</span> Fees received. <button class="alert__close" type="button" aria-label="Dismiss success">&times;</button></div>
    <div class="alert alert--warning"><span class="alert__label">Warning:</span> Library closes early. <button class="alert__close" type="button" aria-label="Dismiss warning">&times;</button></div>
    <div class="alert alert--error"><span class="alert__label">Error:</span> Upload failed. <button class="alert__close" type="button" aria-label="Dismiss error">&times;</button></div>
  </section>""",
               """    :root { --space-1: .25rem; --space-2: .5rem; --space-3: 1rem; --space-4: 1.5rem; }
    *, *::before, *::after { box-sizing: border-box; }
    body { font-family: system-ui, sans-serif; margin: 0; padding: var(--space-3); }
    .list { display: flex; flex-direction: column; gap: var(--space-3); max-width: 36rem; }
    .alert { --c: #0b5394; --bg: #eaf2fb; display: flex; align-items: center; gap: var(--space-2); padding: var(--space-3) var(--space-4); border-left: 6px solid var(--c); border-radius: var(--space-2); background: var(--bg); box-shadow: 0 2px 6px rgb(0 0 0 / 12%); }
    .alert__label { font-weight: 700; }
    .alert__close { margin-left: auto; border: 0; background: transparent; font-size: 1.5rem; line-height: 1; padding: var(--space-1) var(--space-2); border-radius: var(--space-1); cursor: pointer; }
    .alert__close:focus-visible { outline: 3px solid #1a1a1a; outline-offset: 2px; }
    .alert--success { --c: #1b7f3b; --bg: #e8f6ec; }
    .alert--warning { --c: #b36b00; --bg: #fff4d6; }
    .alert--error { --c: #c1121f; --bg: #fdecea; }"""),
            "A column of four labelled alerts (Info, Success, Warning, Error) with coloured left bars, soft shadows and round dismiss buttons at the far right; they are separated by 16px.",
            expect=["document.querySelectorAll('.alert').length === 4 && [...document.querySelectorAll('.alert')].every(a => getComputedStyle(a).boxShadow !== 'none' && getComputedStyle(a).borderLeftWidth === '6px')",
                    "[...document.querySelectorAll('.alert')].map(a => getComputedStyle(a).borderLeftColor).join('|') === 'rgb(11, 83, 148)|rgb(27, 127, 59)|rgb(179, 107, 0)|rgb(193, 18, 31)'",
                    "getComputedStyle(document.querySelector('.list')).rowGap === '16px'",
                    "[...document.querySelectorAll('.alert__label')].every(l => /:$/.test(l.textContent)) && [...document.querySelectorAll('.alert__close')].every(b => b.getAttribute('aria-label'))",
                    "!document.querySelector('style').textContent.includes('outline: none')",
                    {"js": "return document.documentElement.scrollWidth <= innerWidth", "at": "mobile"}],
            responsive=True,
        ),
    ),
)

MODULE = MOD(
    "Margin, Padding and Borders",
    "Margin and padding shorthands and logical properties, borders, outlines, radius and shadows, and a small component system.",
    [L1, L2, L3], PRACTICE, ASSESS,
)
