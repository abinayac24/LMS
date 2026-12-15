"""CSS-101 Module 6: Display, Positioning and Z-Index."""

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
    "The display Property: Block, Inline, Inline-Block and None",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- explain block, inline and inline-block behaviour,
- choose between `display: none` and `visibility: hidden`,
- understand how `display` also selects the inner layout (flow, flex, grid),
- fix common whitespace and sizing surprises.

## Outer and inner display

Every element has an **outer** display type (how it behaves among siblings: `block` or `inline`) and an **inner** type (how its children are laid out: `flow`, `flex`, `grid`). `display: flex` means "block-level outside, flex inside"; `display: inline-flex` means "inline outside, flex inside".

## Block, inline and inline-block

| Value | Starts on new line | Width and height apply | Vertical margin |
|---|---|---|---|
| `block` | yes, fills the line | yes | yes |
| `inline` | no | no | not vertically |
| `inline-block` | no | yes | yes |

Inline elements (`<span>`, `<a>`, `<em>`) flow like words; setting `width` has no effect. `inline-block` flows like a word but has a box you can size - the classic way to make button-like links.

## Hiding things

- `display: none` removes the element from layout and from the accessibility tree.
- `visibility: hidden` hides it but keeps its space (still skipped by assistive technology).
- `opacity: 0` hides it visually but keeps space, focusability and accessibility - rarely what you want alone.
- The HTML `hidden` attribute is `display: none` by default.

## The whitespace gap

Inline-blocks separated by whitespace in the HTML show a small gap (the width of a space). Fix with flex (`display:flex`) instead of inline-blocks, or `font-size: 0` on the parent - modern code simply uses flex or grid.

## Step by step: a tag list

1. Make a `<ul class="tags">` with five `<li>` items.
2. Set `li { display: inline-block; padding: .25rem .75rem; margin: .25rem; border-radius: 999px; }`.
3. Replace by `ul { display: flex; flex-wrap: wrap; gap: .5rem; }` and compare.
4. Add a toggle with `hidden` to show/hide the list.

## Key takeaways

- Block fills the line, inline flows with text, inline-block flows but is sizable.
- `none` removes, `visibility: hidden` reserves space.
- `display` chooses outer and inner layout.
""",
    code=[
        C(
            "Block, inline and inline-block compared",
            pg("Display", """  <div id="blk" class="t">block</div>
  <span id="inl" class="t">inline</span><span id="inl2" class="t">inline</span>
  <span id="ib" class="t ib">inline-block</span><span id="ib2" class="t ib">inline-block</span>
  <p id="hid1">hidden by display:none</p><p id="hid2">hidden by visibility</p><p id="after">after</p>""",
               """    .t { background: #cfe2ff; padding: 8px; margin: 4px; }
    #blk { width: 200px; height: 40px; }
    #inl, #inl2 { width: 300px; height: 80px; }
    .ib { display: inline-block; width: 120px; height: 40px; }
    #hid1 { display: none; } #hid2 { visibility: hidden; }"""),
            "A full-width-line block box 200px wide; two inline boxes that ignore the width and height and sit on one line; two inline-block boxes 120px wide on one line. The `display:none` paragraph leaves no gap, the `visibility:hidden` one leaves an empty gap before the paragraph \"after\".",
            "Compare `offsetWidth`: the inline spans are only as wide as their text, while the inline-blocks are 120px + padding.",
            expect=[
                "getComputedStyle(document.getElementById('blk')).display === 'block' && document.getElementById('blk').offsetWidth === 216",
                "document.getElementById('inl').offsetWidth < 150 && document.getElementById('inl').getBoundingClientRect().top === document.getElementById('inl2').getBoundingClientRect().top",
                "document.getElementById('ib').offsetWidth === 136 && document.getElementById('ib').getBoundingClientRect().top === document.getElementById('ib2').getBoundingClientRect().top",
                "document.getElementById('hid1').offsetParent === null && document.getElementById('hid2').offsetHeight > 0",
                "const a = document.getElementById('after').getBoundingClientRect().top, h = document.getElementById('hid2').getBoundingClientRect().top; return a > h",
            ],
            responsive=True,
        ),
        C(
            "The hidden attribute and a toggle",
            pg("Toggle", """  <button id="t" type="button" aria-expanded="false" aria-controls="panel">Show details</button>
  <div id="panel" hidden><p>Extra details appear here.</p></div>
  <script>
    const b = document.getElementById('t'), p = document.getElementById('panel');
    b.addEventListener('click', () => { const open = p.hidden; p.hidden = !open; b.setAttribute('aria-expanded', String(open)); b.textContent = open ? 'Hide details' : 'Show details'; });
  </script>""", ""),
            "A button \"Show details\". Clicking reveals a paragraph and changes the label to \"Hide details\"; clicking again hides it.",
            "The attribute `hidden` is equivalent to `display: none`, so the panel is not read by screen readers when closed; `aria-expanded` communicates the state.",
            expect=[
                "document.getElementById('panel').offsetParent === null",
                "document.getElementById('t').click(); return document.getElementById('panel').offsetParent !== null && document.getElementById('t').getAttribute('aria-expanded') === 'true' && document.getElementById('t').textContent === 'Hide details'",
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Setting `width` on an inline element and wondering why nothing changes.
- Using `opacity: 0` to hide content that should leave the layout.
- Using `display: none` on a form control that must still submit (it still submits, but is not focusable).

## Check your understanding

1. Which display value lets a link flow inline but accept a width and height?
2. What is the accessibility difference between `display: none` and `opacity: 0`?
""",
    links=[(MDN + "Web/CSS/display", "display (MDN Web Docs)"),
           (MDN + "Web/CSS/visibility", "visibility (MDN Web Docs)")],
)

L2 = L(
    "The position Property: Static, Relative, Absolute, Fixed and Sticky",
    50,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- explain the five position values,
- identify the containing block of an absolutely positioned element,
- build badges, overlays, fixed headers and sticky sidebars,
- avoid common overlap and overflow problems.

## The five values

| Value | Behaviour |
|---|---|
| `static` | default; normal flow; `top/left` ignored |
| `relative` | stays in flow; can be nudged with offsets; becomes a reference for absolute children |
| `absolute` | removed from flow; placed relative to the nearest **positioned** ancestor |
| `fixed` | removed from flow; placed relative to the viewport; stays when scrolling |
| `sticky` | in flow until a scroll threshold (`top: 0`), then sticks within its parent |

## The containing block

An absolutely positioned element looks up the tree for the nearest ancestor whose `position` is not `static`. If none exists it uses the initial containing block (the page). So the standard pattern is a `position: relative` wrapper with an absolutely positioned child:

```css
.card { position: relative; }
.card .badge { position: absolute; top: .5rem; right: .5rem; }
```

## Inset shorthand

`inset: 0` equals `top:0; right:0; bottom:0; left:0` - used to cover the whole containing block (an overlay). `inset-inline-end: 1rem` is the logical form.

## Sticky

`position: sticky; top: 0;` keeps a header visible while its container scrolls. It fails if an ancestor has `overflow: hidden/auto` (the ancestor becomes the scroller) or if the parent is not tall enough.

## Step by step: a card with a corner badge and overlay

1. Give `.card` `position: relative`.
2. Add a `.badge` with `position:absolute; top:8px; right:8px`.
3. Add a `.overlay` with `position:absolute; inset:0` and a translucent background.
4. Confirm the overlay covers only the card.

## Real-world connection

Notification dots, dropdown menus, tooltips, sticky table headers, cookie banners and "back to top" buttons all use positioning.

## Key takeaways

- Absolute positions against the nearest positioned ancestor, fixed against the viewport.
- Use a relative wrapper as the anchor.
- Sticky needs a threshold and a scroll container without overflow clipping.
""",
    code=[
        C(
            "Badge and overlay anchored to a relative card",
            pg("Position", """  <div id="card" class="card"><h2>Course</h2><p>Content text.</p><span id="badge" class="badge">New</span><div id="ov" class="ov"></div></div>
  <div id="far" class="far">outside the card</div>""",
               """    body { margin: 0; padding: 2rem; font-family: system-ui, sans-serif; }
    .card { position: relative; width: 16rem; padding: 1rem; border: 1px solid #aab; }
    .badge { position: absolute; top: 8px; right: 8px; background: #c1121f; color: #fff; padding: 2px 8px; border-radius: 999px; }
    .ov { position: absolute; inset: 0; background: rgb(11 61 145 / 20%); pointer-events: none; }
    .far { position: absolute; top: 0; left: 0; background: #ffd166; padding: 4px; }"""),
            "A bordered card with a red \"New\" badge in its top-right corner and a translucent blue layer over the whole card. A yellow label sits in the top-left corner of the page, because its nearest positioned ancestor does not exist.",
            "The overlay and badge are measured against the card's padding box; `.far` has no positioned ancestor, so the page is its reference.",
            expect=[
                "const c = document.getElementById('card').getBoundingClientRect(), b = document.getElementById('badge').getBoundingClientRect(); return Math.abs(b.top - c.top - 9) <= 1 && Math.abs(c.right - b.right - 9) <= 1",
                "const c = document.getElementById('card').getBoundingClientRect(), o = document.getElementById('ov').getBoundingClientRect(); return Math.abs(o.width - (c.width - 2)) <= 1 && Math.abs(o.height - (c.height - 2)) <= 1",
                "const f = document.getElementById('far').getBoundingClientRect(); return f.top === 0 && f.left === 0",
            ],
            responsive=True,
        ),
        C(
            "Fixed header and sticky section title",
            pg("Sticky", """  <header id="hdr">Fixed site header</header>
  <main><section><h2 id="s1" class="stick">Section A</h2><p class="fill">Lots of text A.</p></section>
  <section><h2 id="s2" class="stick">Section B</h2><p class="fill">Lots of text B.</p></section></main>""",
               """    body { margin: 0; font-family: system-ui, sans-serif; }
    #hdr { position: fixed; inset: 0 0 auto 0; height: 48px; background: #0b3d91; color: #fff; padding: 12px 16px; box-sizing: border-box; z-index: 10; }
    main { padding-top: 48px; }
    .stick { position: sticky; top: 48px; margin: 0; padding: 8px 16px; background: #eaf2fb; }
    .fill { height: 900px; margin: 0; padding: 16px; }"""),
            "A blue header that stays at the top while you scroll. Each section title sticks under the header while its section is in view, then is pushed away by the next title.",
            "`sticky` elements stay inside their parent section; when Section B arrives, its title replaces Section A's.",
            expect=[
                "getComputedStyle(document.getElementById('hdr')).position === 'fixed'",
                "window.scrollTo(0, 400); const r = document.getElementById('s1').getBoundingClientRect(); return Math.round(r.top) === 48 && document.getElementById('hdr').getBoundingClientRect().top === 0",
                "window.scrollTo(0, 1200); const a = document.getElementById('s1').getBoundingClientRect(), b = document.getElementById('s2').getBoundingClientRect(); return b.top <= 49 && a.bottom <= 49 + 1",
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Absolute children flying to the page corner because no ancestor is positioned.
- Sticky not working because an ancestor has `overflow: hidden`.
- Fixed headers covering the content below: add matching `padding-top` or `scroll-margin-top`.

## Check your understanding

1. Relative to what is a `position: fixed` element placed?
2. What makes a `sticky` element stop sticking?
""",
    links=[(MDN + "Web/CSS/position", "position (MDN Web Docs)"),
           (MDN + "Learn_web_development/Core/CSS_layout/Positioning", "Positioning (MDN Web Docs)")],
)

L3 = L(
    "Z-Index, Stacking Contexts and Overlays",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- predict paint order and the effect of `z-index`,
- explain what creates a stacking context,
- debug a "z-index: 9999 does not work" problem,
- build a modal overlay correctly.

## Paint order

Without `z-index`, later elements in the HTML paint over earlier ones, and positioned elements paint over non-positioned ones. `z-index` works only on **positioned** elements (and flex/grid items); higher values paint on top.

## Stacking contexts

A **stacking context** is a self-contained layering group. Inside it, children compare `z-index` only with each other; the whole group is then placed in the parent context as one unit. New contexts are created by: the root element, `position` (absolute/relative/fixed/sticky) with a `z-index` other than `auto`, `opacity < 1`, `transform`, `filter`, `isolation: isolate`, `will-change`, and flex/grid items with `z-index`.

The classic bug: a child with `z-index: 9999` inside a parent whose context has a lower value than a sibling can never rise above that sibling. The cure: fix the parent's value, restructure, or use `isolation: isolate` deliberately to make a boundary.

## A sane z-index scale

Keep a small named scale in custom properties: `--z-dropdown: 100; --z-sticky: 200; --z-modal: 1000; --z-toast: 1100;`. Avoid arbitrary huge numbers.

## Modals

A modal consists of a fixed full-screen backdrop (`position: fixed; inset: 0; background: rgb(0 0 0 / 50%)`) and a centred dialog. The native `<dialog>` element with `showModal()` puts the dialog in the browser's top layer, bypassing stacking-context problems and giving focus management for free.

## Step by step: debug an overlap

1. Two boxes overlap; the second paints on top.
2. Add `position: relative; z-index: 1` to the first: it rises.
3. Wrap the second in a parent with `transform: translateZ(0)`; notice a new stacking context changes the result.
4. Fix by giving the parent the right `z-index` or removing the transform.

## Key takeaways

- `z-index` needs a positioned element and only compares within the same stacking context.
- Transform, opacity and others silently create contexts.
- Use a small scale; prefer `<dialog>` for modals.
""",
    code=[
        C(
            "Paint order and a stacking context trap",
            pg("Z-index", """  <div class="stage">
    <div id="a" class="box a">A z=1</div>
    <div id="b" class="box b">B (later)</div>
  </div>
  <div class="stage two">
    <div id="p" class="parent"><div id="c" class="box c">C z=9999 (inside parent z=1)</div></div>
    <div id="d" class="box d">D z=2</div>
  </div>
  <p id="out"></p>
  <script>
    const topId = (x, y) => document.elementFromPoint(x, y).id;
    const r = (id) => document.getElementById(id).getBoundingClientRect();
    const ab = r('a'), cd = r('c');
    document.getElementById('out').textContent = 'top over A/B overlap: ' + topId(r('b').left + 5, r('b').top + 5) + ' | top over C/D overlap: ' + topId(r('d').left + 5, r('d').top + 5);
  </script>""",
               """    body { margin: 0; padding: 1rem; font-family: system-ui, sans-serif; }
    .stage { position: relative; height: 130px; margin-bottom: 1rem; }
    .box { position: absolute; width: 160px; height: 90px; padding: 6px; box-sizing: border-box; color: #fff; }
    .a { left: 0; top: 0; background: #0b3d91; z-index: 1; }
    .b { left: 80px; top: 30px; background: #c1121f; }
    .parent { position: absolute; left: 0; top: 0; z-index: 1; width: 1px; height: 1px; }
    .c { left: 0; top: 0; background: #1b7f3b; z-index: 9999; }
    .d { left: 80px; top: 30px; background: #6a1b9a; z-index: 2; }"""),
            "Two scenes of overlapping boxes. In the first, A (blue, z-index 1) paints over the later red B. In the second, green C has z-index 9999 yet appears underneath purple D (z-index 2), because C lives inside a parent with z-index 1. The text reports which element is on top at each overlap: \"a\" and \"d\".",
            "`elementFromPoint` reports the topmost element at a point. The parent stacking context (1) is lower than D (2), so C's huge value is irrelevant.",
            expect=["document.getElementById('out').textContent === 'top over A/B overlap: a | top over C/D overlap: d'"],
            responsive=True,
        ),
        C(
            "A native dialog modal",
            pg("Modal", """  <button id="open" type="button">Open dialog</button>
  <dialog id="dlg" aria-labelledby="dt"><h2 id="dt">Confirm</h2><p>Delete this draft?</p><form method="dialog"><button id="ok" value="ok">Delete</button> <button id="no" value="cancel">Cancel</button></form></dialog>
  <p id="state">closed</p>
  <script>
    const d = document.getElementById('dlg');
    document.getElementById('open').addEventListener('click', () => { d.showModal(); document.getElementById('state').textContent = 'open'; });
    d.addEventListener('close', () => { document.getElementById('state').textContent = 'closed: ' + d.returnValue; });
  </script>""",
               "    dialog { border: 0; border-radius: 12px; padding: 1.5rem; max-width: min(24rem, 90vw); }\n    dialog::backdrop { background: rgb(0 0 0 / 55%); }"),
            "A button opens a centred dialog over a dimmed page. \"Delete\" or \"Cancel\" (or the Esc key) closes it and the line below reports how it closed.",
            "`showModal()` places the dialog in the top layer, so no `z-index` is needed; focus moves into it and Esc closes it.",
            expect=[
                "document.getElementById('dlg').open === false",
                "document.getElementById('open').click(); return document.getElementById('dlg').open === true && document.getElementById('state').textContent === 'open'",
                "document.getElementById('open').click(); document.getElementById('ok').click(); return document.getElementById('dlg').open === false && document.getElementById('dlg').returnValue === 'ok'",
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Increasing `z-index` endlessly instead of finding the stacking context.
- Adding `transform` or `opacity` to a wrapper and breaking a dropdown.
- Building a modal without keyboard focus handling (use `<dialog>`).

## Check your understanding

1. Does `z-index` work on `position: static` elements?
2. Name three properties that create a stacking context.
""",
    links=[(MDN + "Web/CSS/CSS_positioned_layout/Understanding_z-index/Stacking_context", "Stacking context (MDN Web Docs)"),
           (MDN + "Web/HTML/Reference/Elements/dialog", "The dialog element (MDN Web Docs)")],
)

PRACTICE = L(
    "Practice: Display and Positioning (Three Levels)",
    55,
    r"""
## How to use this lesson

Build each page, then compare with the solution.

## Level 1 - Beginner: corner badge

Place a "Sale" badge in the top-right corner of a product card.

## Level 2 - Intermediate: tooltip

Create a CSS-only tooltip that appears above a button on hover and keyboard focus, positioned with `position: absolute` and a relative wrapper.

## Level 3 - Advanced: sticky header with a back-to-top button

A sticky page header and a fixed "Top" button in the bottom-right corner that scrolls to the top.
""",
    code=[
        C(
            "Level 1 solution",
            pg("Badge", """  <div id="p" class="p"><span id="sale" class="sale">Sale</span><h2>Headphones</h2></div>""",
               "    .p { position: relative; width: 14rem; padding: 1.5rem 1rem; border: 1px solid #ccd; margin: 1rem; }\n    .sale { position: absolute; top: -10px; right: -10px; background: #c1121f; color: #fff; padding: 4px 10px; border-radius: 999px; }"),
            "A card with a red \"Sale\" pill overlapping its top-right corner.",
            expect=["const p = document.getElementById('p').getBoundingClientRect(), s = document.getElementById('sale').getBoundingClientRect(); return s.top < p.top && s.right > p.right - 1"],
            responsive=True,
        ),
        C(
            "Level 2 solution",
            pg("Tooltip", """  <span class="tip"><button id="b" type="button" aria-describedby="t">Help</button><span id="t" role="tooltip" class="bubble">Opens the help centre</span></span>""",
               """    body { padding-top: 4rem; }
    .tip { position: relative; display: inline-block; }
    .bubble { position: absolute; bottom: 100%; left: 50%; transform: translateX(-50%); margin-bottom: 6px; background: #222; color: #fff; padding: 4px 8px; border-radius: 4px; white-space: nowrap; visibility: hidden; opacity: 0; transition: opacity .15s; }
    .tip:hover .bubble, .tip:focus-within .bubble { visibility: visible; opacity: 1; }"""),
            "Hovering or focusing the Help button shows a dark bubble centred above it.",
            expect=["getComputedStyle(document.getElementById('t')).visibility === 'hidden'",
                    "document.getElementById('b').focus(); return getComputedStyle(document.getElementById('t')).visibility === 'visible'"],
            responsive=True,
        ),
        C(
            "Level 3 solution",
            pg("Header", """  <header id="h">Sticky header</header>
  <main style="height:2000px;padding:16px"><p>Scroll down.</p></main>
  <a id="top" href="#h" class="top">Top</a>""",
               """    body { margin: 0; font-family: system-ui, sans-serif; }
    #h { position: sticky; top: 0; background: #0b3d91; color: #fff; padding: 12px 16px; }
    .top { position: fixed; right: 16px; bottom: 16px; background: #222; color: #fff; padding: 8px 12px; border-radius: 6px; text-decoration: none; }"""),
            "A header that sticks and a dark \"Top\" button fixed in the corner, which jumps back to the header.",
            expect=["window.scrollTo(0, 800); return document.getElementById('h').getBoundingClientRect().top === 0",
                    "const b = document.getElementById('top').getBoundingClientRect(); return Math.round(innerWidth - b.right) === 16 && Math.round(innerHeight - b.bottom) === 16"],
            responsive=True,
        ),
    ],
)

ASSESS = L(
    "Module 6 Quiz and Assignment",
    45,
    r"""
## About this assessment

Complete the quiz and the assignment.
""",
    quiz=[
        Q("mcq", "Which display value flows inline but accepts width and height?", 2, "inline-block.", options=["block", "inline", "inline-block", "none"]),
        Q("mcq", "An absolutely positioned element is placed relative to ...", 1, "The nearest positioned ancestor.", options=["the viewport always", "the nearest positioned ancestor", "its parent always", "the body always"]),
        Q("truefalse", "`visibility: hidden` removes the element's space from the layout.", False, "It keeps the space."),
        Q("multi", "Which of these create a stacking context?", [0, 1, 3], "opacity<1, transform, and positioned+z-index create contexts; plain `color` does not.", options=["opacity: .9", "transform: scale(1)", "color: red", "position: relative; z-index: 1"]),
        Q("short", "Which element and method give you a modal in the browser's top layer?", "dialog showModal", "`<dialog>` with `showModal()`."),
        Q("fill", "`inset: 0` is shorthand for top, right, bottom and left set to ____.", "0", "All four to 0."),
        Q("output", "A sticky header has `top: 0` inside a parent with `overflow: hidden`. Does it stick to the viewport? (yes/no)", "no", "The overflow ancestor becomes the scroll container."),
        Q("debug", "A dropdown with `z-index: 9999` still appears under a sibling card. What is the likely cause?", "A parent stacking context with a lower value", "The z-index is compared only within its stacking context."),
    ],
    assignment=A(
        "Build a product card with overlays",
        "Build a product card with a discount badge, an image-style overlay that appears on hover and a quick-view dialog.",
        ["A relative card with an absolutely positioned discount badge.",
         "A hover/focus overlay using `inset: 0` that shows a 'Quick view' button.",
         "A native `<dialog>` opened by the button, closing with Esc and a Close button.",
         "A named z-index scale in custom properties.",
         "No horizontal scrolling at 375px."],
        [("Correct positioning and anchoring", 30), ("Overlay hover and focus behaviour", 20), ("Dialog correctness and accessibility", 25), ("Z-index scale and cleanliness", 15), ("Responsive behaviour", 10)],
        ["Use `:focus-within` for keyboard access.", "Test the dialog with the keyboard."],
        C(
            "Assignment reference solution",
            pg("Product", """  <article id="card" class="card">
    <span class="badge">-20%</span>
    <h2>Desk lamp</h2><p>Warm light, adjustable arm.</p>
    <div class="overlay"><button id="qv" type="button">Quick view</button></div>
  </article>
  <dialog id="dlg" aria-labelledby="dt"><h2 id="dt">Desk lamp</h2><p>Quick view details.</p><form method="dialog"><button id="close">Close</button></form></dialog>
  <script>
    const d = document.getElementById('dlg');
    document.getElementById('qv').addEventListener('click', () => d.showModal());
  </script>""",
               """    :root { --z-badge: 10; --z-overlay: 20; }
    body { font-family: system-ui, sans-serif; padding: 1rem; margin: 0; }
    .card { position: relative; max-width: 18rem; padding: 1rem; border: 1px solid #ccd; border-radius: 12px; overflow: hidden; }
    .badge { position: absolute; top: 8px; right: 8px; z-index: var(--z-badge); background: #c1121f; color: #fff; padding: 2px 10px; border-radius: 999px; }
    .overlay { position: absolute; inset: 0; z-index: var(--z-overlay); display: grid; place-items: center; background: rgb(11 61 145 / 70%); opacity: 0; transition: opacity .2s; }
    .card:hover .overlay, .card:focus-within .overlay { opacity: 1; }
    .overlay button { padding: .5rem 1rem; border: 0; border-radius: 6px; }
    dialog::backdrop { background: rgb(0 0 0 / 55%); }"""),
            "A card with a red discount badge; hovering or tabbing into it reveals a blue overlay with a Quick view button that opens a native dialog.",
            expect=["const cs = getComputedStyle(document.querySelector('.overlay')); return cs.position === 'absolute' && cs.opacity === '0'",
                    "document.querySelector('.overlay button').focus(); return document.getElementById('card').matches(':focus-within')",
                    "document.getElementById('qv').click(); return document.getElementById('dlg').open === true",
                    "document.getElementById('qv').click(); document.getElementById('close').click(); return document.getElementById('dlg').open === false",
                    "getComputedStyle(document.documentElement).getPropertyValue('--z-overlay').trim() === '20'",
                    {"js": "return document.documentElement.scrollWidth <= innerWidth", "at": "mobile"}],
            responsive=True,
        ),
    ),
)

MODULE = MOD(
    "Display, Positioning and Z-Index",
    "How display types, the five position values, stacking contexts and native dialogs control what is shown and where.",
    [L1, L2, L3], PRACTICE, ASSESS,
)
