"""CSS-101 Module 4: Box Model and Element Dimensions."""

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
    "The CSS Box Model: Content, Padding, Border and Margin",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- name the four layers of every element's box,
- compute an element's total width and height,
- use the DevTools box diagram to debug spacing,
- explain what `box-sizing` changes.

## Everything is a box

The browser lays out every element as a rectangular **box** made of four layers, from the inside out:

1. **Content**: the text or children; sized by `width` and `height`.
2. **Padding**: space between the content and the border; shows the element's background.
3. **Border**: a line around the padding.
4. **Margin**: transparent space outside the border that separates the element from its neighbours.

```css
.card { width: 300px; padding: 20px; border: 5px solid #333; margin: 30px; }
```

With the default `box-sizing: content-box`, `width` is the **content** width only, so this card occupies 300 + 2x20 + 2x5 = **350px** of width plus 30px margins on each side = 410px of space.

## box-sizing: border-box

Adding padding and border to a width you specified is a constant source of surprise. Setting `box-sizing: border-box` changes `width` and `height` to include padding and border: the card above is then exactly 300px wide with 250px of content. Almost every modern stylesheet starts with:

```css
*, *::before, *::after { box-sizing: border-box; }
```

## Width and height

Block elements fill the available width by default (`width: auto`) and grow with their content. Setting `width: 100%` plus padding in `content-box` overflows the parent: another reason for `border-box`. `min-width`, `max-width`, `min-height` and `max-height` constrain flexibly: `max-width: 40rem` keeps a column readable while still shrinking on small screens.

## Debugging with DevTools

Select an element: the *Computed* tab shows a coloured diagram: content (blue), padding (green), border (yellow) and margin (orange), each with its size. Hover an element in the page to see the same colours overlaid. Use it whenever space does not look right.

## Step by step: measure a card

1. Create a `div` with `width: 300px; padding: 20px; border: 5px solid; margin: 30px;`.
2. Read its `offsetWidth` in the console (350).
3. Add `box-sizing: border-box` and read it again (300).
4. Look at the box diagram in DevTools for both versions.

## Real-world connection

Layout bugs such as "the sidebar drops under the content" are usually arithmetic: widths plus padding add up to more than the container. `border-box` removes that class of bug.

## Key takeaways

- Box = content + padding + border + margin.
- `border-box` makes `width` include padding and border; use it everywhere.
- Use max-width and min-width for flexible sizing; use DevTools to inspect boxes.
""",
    code=[
        C(
            "content-box versus border-box",
            pg("Box model", """  <div id="a" class="card">content-box: 300px content</div>
  <div id="b" class="card bb">border-box: 300px total</div>
  <p id="out"></p>
  <script>
    const a = document.getElementById('a'), b = document.getElementById('b');
    document.getElementById('out').textContent = 'content-box: ' + a.offsetWidth + 'px, border-box: ' + b.offsetWidth + 'px';
  </script>""",
               """    .card { width: 300px; padding: 20px; border: 5px solid #0b3d91; margin: 10px 30px; background: #eef4ff; }
    .bb { box-sizing: border-box; }"""),
            "Two blue-bordered boxes; the first is visibly wider than the second. The line below reads \"content-box: 350px, border-box: 300px\".",
            "`offsetWidth` includes padding and border but not margin: 300 + 40 + 10 = 350 for the first box, and exactly 300 for the second.",
            expect=[
                "document.getElementById('out').textContent === 'content-box: 350px, border-box: 300px'",
                "getComputedStyle(document.getElementById('a')).width === '300px' && getComputedStyle(document.getElementById('b')).width === '300px'",
                "const r = document.getElementById('a').getBoundingClientRect(); return r.width === 350",
                "getComputedStyle(document.getElementById('b')).boxSizing === 'border-box'",
            ],
            responsive=False,
        ),
        C(
            "Measuring every layer of a box with a script",
            pg("Layers", """  <div id="box">Measure me</div>
  <ul id="layers"></ul>
  <script>
    const cs = getComputedStyle(document.getElementById('box'));
    const px = (p) => parseFloat(cs[p]);
    const rows = {
      content: px('width') + ' x ' + px('height'),
      padding: px('paddingLeft') + ' left/right, ' + px('paddingTop') + ' top/bottom',
      border: px('borderLeftWidth'),
      margin: px('marginLeft') + ' left/right, ' + px('marginTop') + ' top/bottom'
    };
    Object.keys(rows).forEach(function (k) { const li = document.createElement('li'); li.textContent = k + ': ' + rows[k]; document.getElementById('layers').appendChild(li); });
  </script>""",
               "    #box { width: 200px; height: 80px; padding: 10px 20px; border: 4px dashed #555; margin: 6px 12px; }"),
            "A dashed box and a list that reads: content: 200 x 80, padding: 20 left/right, 10 top/bottom, border: 4, margin: 12 left/right, 6 top/bottom.",
            "The list is built from `getComputedStyle`; the numbers are the same ones DevTools shows in its box diagram.",
            expect=["[...document.querySelectorAll('#layers li')].map(l => l.textContent).join('|') === 'content: 200 x 80|padding: 20 left/right, 10 top/bottom|border: 4|margin: 12 left/right, 6 top/bottom'"],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Forgetting that padding adds to the width in `content-box`.
- Setting `height` on text containers, which makes text overflow.
- Confusing margin (outside) and padding (inside).

## Check your understanding

1. A box has `width: 200px; padding: 10px; border: 2px` in `content-box`. How wide is it?
2. Which layer shows the element's background colour?
""",
    links=[(MDN + "Learn_web_development/Core/Styling_basics/Box_model", "The box model (MDN Web Docs)"),
           (MDN + "Web/CSS/box-sizing", "box-sizing (MDN Web Docs)")],
)

L2 = L(
    "Width, Height, min/max Constraints and Overflow",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- size elements with fixed, percentage and intrinsic values,
- use `min-width`, `max-width`, `min-height` and `max-height`,
- control content that does not fit with `overflow`,
- use `aspect-ratio` and the intrinsic sizing keywords.

## Fixed, relative and intrinsic sizes

| Value | Meaning |
|---|---|
| `300px`, `20rem` | Fixed length |
| `50%` | Percentage of the parent's size (of the **width** for width; height needs a parent with a height) |
| `auto` | Browser decides (block: fill; inline: fit content) |
| `fit-content` | As wide as the content, up to the available space |
| `min-content` / `max-content` | The narrowest and widest the content can be |
| `100vw`, `100dvh` | Viewport-relative |

## Constraining

`max-width: 60rem` stops an element growing too wide on a large screen; `min-width: 0` lets a flex or grid child shrink; `min-height: 100dvh` makes a page section at least as tall as the screen while still growing with content. Prefer **`min-height`** to `height` for containers whose content length you do not know.

```css
.container { width: 90%; max-width: 70rem; margin-inline: auto; }
```

This one rule is the foundation of most responsive pages: fluid below 70rem, fixed above, centred.

## Overflow

When content is larger than its box it overflows. The `overflow` property decides what happens: `visible` (default, spills out), `hidden` (clips), `scroll` (always show bars), `auto` (bars only when needed), `clip`. `overflow-x` and `overflow-y` control the axes separately. Hiding overflow can hide
content from users, so use it with intent.

## aspect-ratio and object-fit

`aspect-ratio: 16 / 9` keeps a box in proportion as its width changes, which is perfect for video frames and cards. For images inside fixed boxes use `object-fit: cover` (crop to fill) or `contain` (letterbox).

## Step by step: a responsive container

1. Wrap page content in `.container` with `width: 90%`, `max-width: 70rem`, `margin-inline: auto`.
2. Resize the window and watch the container fill 90% up to 70rem.
3. Add a `div` with `height: 100px` and long text, then try each overflow value.
4. Add a 16/9 media box with `aspect-ratio`.

## Real-world connection

Every responsive site has a container like this. Video embeds, thumbnails and map frames use aspect-ratio so layout does not jump while media loads.

## Key takeaways

- Use `max-width` and `min-height`, not fixed widths and heights, for flexible layouts.
- `overflow` decides what happens to content that does not fit.
- `aspect-ratio` keeps proportions; `object-fit` controls images in boxes.
""",
    code=[
        C(
            "A centred container, overflow modes and aspect-ratio",
            pg("Sizing", """  <div id="container"><p>Fluid up to a maximum.</p></div>
  <div id="o-visible" class="o">Long text that spills out of this small box because it has a fixed height and lots of words in it.</div>
  <div id="o-hidden" class="o">Long text that spills out of this small box because it has a fixed height and lots of words in it.</div>
  <div id="o-auto" class="o">Long text that spills out of this small box because it has a fixed height and lots of words in it.</div>
  <div id="ratio"></div>""",
               """    #container { width: 90%; max-width: 40rem; margin-inline: auto; background: #eef4ff; padding: 1rem; box-sizing: border-box; }
    .o { width: 12rem; height: 3rem; border: 1px solid #555; margin: 1.5rem 0; }
    #o-visible { overflow: visible; } #o-hidden { overflow: hidden; } #o-auto { overflow: auto; }
    #ratio { width: 50%; aspect-ratio: 16 / 9; background: #0b3d91; }"""),
            "A pale blue centred container, three small boxes with the same long text (spilling out, clipped, and scrollable) and a dark blue box that keeps a 16:9 shape.",
            "At 1280px the container stops growing at 40rem (640px); at 375px it uses 90% of the space inside the body's 8px default margins. The ratio box is always 16 times as wide as 9 is high.",
            expect=[
                "const c = document.getElementById('container').getBoundingClientRect(); return c.width === 640 && Math.abs((window.innerWidth - c.width) / 2 - c.left) < 1",
                {"js": "const c = document.getElementById('container').getBoundingClientRect(); return Math.abs(c.width - (window.innerWidth - 16) * 0.9) < 1", "at": "mobile"},
                "const e = document.getElementById('o-visible'); return e.scrollHeight > e.clientHeight && getComputedStyle(e).overflowY === 'visible'",
                "getComputedStyle(document.getElementById('o-hidden')).overflowY === 'hidden' && getComputedStyle(document.getElementById('o-auto')).overflowY === 'auto'",
                "const r = document.getElementById('ratio').getBoundingClientRect(); return Math.abs(r.width / r.height - 16 / 9) < 0.02",
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Fixing `height` on a container whose text length changes.
- `width: 100%` with padding in `content-box`, causing horizontal scroll.
- Using `overflow: hidden` to hide a layout bug.

## Check your understanding

1. What does `margin-inline: auto` do on a block with a `max-width`?
2. Why prefer `min-height` over `height` for cards with variable text?
""",
    links=[(MDN + "Learn_web_development/Core/Styling_basics/Sizing_items_in_CSS", "Sizing items in CSS (MDN Web Docs)"),
           (MDN + "Web/CSS/aspect-ratio", "aspect-ratio (MDN Web Docs)")],
)

L3 = L(
    "Display Types and the Normal Flow: Block, Inline and Inline-Block",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- describe the normal flow of a document,
- distinguish block, inline and inline-block boxes and what each can be sized with,
- use `display: none` versus `visibility: hidden`,
- explain margin collapsing.

## Normal flow

Without any layout CSS, the browser places **block** boxes one under another, each filling the width of its container, and places **inline** boxes side by side inside lines of text, wrapping at the edge. That default behaviour is called the **normal flow**, and everything else (Flexbox, Grid, positioning) modifies it.

| Display | Behaviour | Width/height | Vertical margin |
|---|---|---|---|
| `block` | Starts on a new line, fills width | Yes | Yes |
| `inline` | Flows within text, no line break | **No** (ignored) | Ignored (horizontal works) |
| `inline-block` | Flows like text, but behaves like a block inside | Yes | Yes |
| `none` | Removed from layout entirely | n/a | n/a |

`div`, `p`, `h1`, `ul` and `section` are block by default; `span`, `a`, `strong`, `em` and `img` are inline (images behave like inline-block replaced elements).

## Hiding things

`display: none` removes the element from the layout and from the accessibility tree. `visibility: hidden` keeps the space but hides the element. `opacity: 0` hides visually but the element still takes space and can be focused: never use it to hide interactive content.

## Margin collapsing

Vertical margins of adjacent block elements **collapse**: the space between two paragraphs with `margin: 20px` is 20px, not 40px: the larger of the two wins. Collapsing also happens between a parent and its first or last child when there is no padding or border separating them. Padding, borders and flex/grid containers prevent it. Horizontal margins never collapse.

## Step by step: see the differences

1. Create three `span`s and set `width: 100px; height: 50px; margin: 20px` on them: the size is ignored.
2. Switch to `display: inline-block` and watch the box appear.
3. Put two paragraphs with margins 30px and 20px next to each other and measure the gap (30).
4. Hide an element with `display:none` and then `visibility:hidden`; compare the layout.

## Real-world connection

Navigation links are made `display: inline-block` (or flex items) so they can have padding and height; collapsing margins explain why headings sometimes have "missing" space above them.

## Key takeaways

- Block fills the line; inline flows in text and ignores width/height; inline-block does both.
- `display: none` removes from layout and assistive technology; `visibility: hidden` keeps the space.
- Adjacent vertical margins collapse to the larger one.
""",
    code=[
        C(
            "Inline versus inline-block, margin collapse and hiding",
            pg("Display", """  <p><span id="i" class="chip">inline</span> <span id="ib" class="chip ib">inline-block</span></p>
  <p id="p1">First paragraph (margin-bottom 30px).</p>
  <p id="p2">Second paragraph (margin-top 20px).</p>
  <div id="row"><span id="v1">visible</span> <span id="hid" class="hid">hidden by visibility</span> <span id="none" class="none">gone</span> <span id="end">end</span></div>""",
               """    .chip { width: 120px; height: 40px; background: #cfe2ff; margin: 10px; padding: 4px; }
    .ib { display: inline-block; }
    p { margin: 0; }
    #p1 { margin-bottom: 30px; } #p2 { margin-top: 20px; }
    .hid { visibility: hidden; } .none { display: none; }"""),
            "The first chip is only as big as its text; the second is a 120 x 40 box. Two paragraphs with a 30px gap between them. A row showing \"visible\", an empty space, and \"end\" directly after the gap (the \"gone\" element takes no space).",
            "The gap between the paragraphs is the larger of the two margins (30px), not 50px.",
            expect=[
                "document.getElementById('i').getBoundingClientRect().width < 100 && document.getElementById('ib').getBoundingClientRect().width === 128",
                "getComputedStyle(document.getElementById('i')).display === 'inline'",
                "const a = document.getElementById('p1').getBoundingClientRect(), b = document.getElementById('p2').getBoundingClientRect(); return Math.round(b.top - a.bottom) === 30",
                "document.getElementById('hid').getBoundingClientRect().width > 0 && document.getElementById('none').getBoundingClientRect().width === 0",
                "getComputedStyle(document.getElementById('none')).display === 'none' && getComputedStyle(document.getElementById('hid')).visibility === 'hidden'",
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Setting width on an inline `span` and wondering why nothing changes.
- Hiding interactive content with `opacity: 0`.
- Expecting 50px between two paragraphs whose margins are 30px and 20px.

## Check your understanding

1. What does `display: inline-block` give you that `inline` does not?
2. Which hides an element from assistive technology: `visibility: hidden` or `display: none`?
""",
    links=[(MDN + "Learn_web_development/Core/CSS_layout/Introduction", "Introduction to CSS layout (MDN Web Docs)"),
           (MDN + "Web/CSS/CSS_box_model/Mastering_margin_collapsing", "Mastering margin collapsing (MDN Web Docs)")],
)

PRACTICE = L(
    "Practice: Measuring and Sizing Boxes (Three Levels)",
    55,
    r"""
## How to use this lesson

Create each page, check sizes with the console or DevTools and compare with the solutions.

## Level 1 - Beginner: card arithmetic

Create a card with `width: 320px; padding: 16px; border: 2px solid`. Predict its `offsetWidth` in `content-box`, then apply `border-box`.

## Level 2 - Intermediate: a centred article column

Create a column with `width: 92%`, `max-width: 38rem`, centred, with padding and a bottom margin; make sure it never causes horizontal scroll on mobile.

## Level 3 - Advanced: a media thumbnail

Create a 4:3 thumbnail using `aspect-ratio`, an image with `object-fit: cover` and a caption area that never overflows (use `overflow` correctly).
""",
    code=[
        C(
            "Level 1 solution",
            pg("Card", """  <div id="a" class="card">content-box</div><div id="b" class="card bb">border-box</div>""",
               "    .card { width: 320px; padding: 16px; border: 2px solid #333; margin: 8px 0; } .bb { box-sizing: border-box; }"),
            "Two cards of different overall widths.",
            expect=["document.getElementById('a').offsetWidth === 356 && document.getElementById('b').offsetWidth === 320"],
            responsive=False,
        ),
        C(
            "Level 2 solution",
            pg("Column", """  <article class="col"><p>Readable column of text that stays centred and never overflows.</p></article>""",
               "    *, *::before, *::after { box-sizing: border-box; }\n    .col { width: 92%; max-width: 38rem; margin: 0 auto 2rem; padding: 1rem; background: #f3f7ff; }"),
            "A centred column on large screens and 92% of the width on phones.",
            expect=["document.querySelector('.col').getBoundingClientRect().width === 608",
                    {"js": "return Math.abs(document.querySelector('.col').getBoundingClientRect().width - (innerWidth - 16) * 0.92) < 1", "at": "mobile"},
                    {"js": "return document.documentElement.scrollWidth <= innerWidth", "at": "mobile"}],
            responsive=True,
        ),
        C(
            "Level 3 solution",
            pg("Thumbnail", """  <figure class="thumb"><div class="pic"><img src="campus.jpg" alt="Campus" width="800" height="500"></div><figcaption>A long caption that would overflow the card if overflow were not handled correctly by the box, because it contains many more words than the three lines of space that the caption area provides for text.</figcaption></figure>""",
               "    .thumb { width: 240px; margin: 0; border: 1px solid #999; }\n    .pic { aspect-ratio: 4 / 3; overflow: hidden; }\n    .pic img { width: 100%; height: 100%; object-fit: cover; display: block; }\n    figcaption { height: 3rem; overflow: auto; padding: .25rem; font-size: .85rem; }"),
            "A 4:3 picture cropped to fit and a caption area that scrolls instead of overflowing.",
            assets=["campus.jpg"],
            expect=["const r = document.querySelector('.pic').getBoundingClientRect(); return Math.abs(r.width / r.height - 4 / 3) < 0.02",
                    "getComputedStyle(document.querySelector('.pic img')).objectFit === 'cover'",
                    "const c = document.querySelector('figcaption'); return c.scrollHeight > c.clientHeight && getComputedStyle(c).overflowY === 'auto'"],
            responsive=True,
        ),
    ],
)

ASSESS = L(
    "Module 4 Quiz and Assignment",
    45,
    r"""
## About this assessment

Complete the quiz and the assignment.
""",
    quiz=[
        Q("mcq", "Which layer sits directly outside the border?", 3, "Margin.", options=["Content", "Padding", "Background", "Margin"]),
        Q("mcq", "With `content-box`, `width:200px; padding:10px; border:5px` gives a box width of ...", 2, "200 + 20 + 10 = 230.", options=["200px", "215px", "230px", "250px"]),
        Q("truefalse", "`box-sizing: border-box` makes `width` include padding and border.", True, "That is its purpose."),
        Q("multi", "Which can have width and height applied?", [0, 2], "Block and inline-block; inline ignores them.", options=["block", "inline", "inline-block", "none"]),
        Q("short", "Which property keeps a box at a 16:9 shape?", "aspect-ratio", "`aspect-ratio: 16 / 9`."),
        Q("fill", "To centre a block with a max-width horizontally use margin-inline: ____.", "auto", "`margin-inline: auto`."),
        Q("output", "Two paragraphs: bottom margin 30px, top margin 20px. How large is the gap?", "30px", "Margins collapse to the larger."),
        Q("debug", "`width:100%; padding:20px` makes the page scroll sideways. What fix?", "Use box-sizing: border-box", "Then the padding is included in the 100%."),
    ],
    assignment=A(
        "Build a profile card grid using only the box model",
        "Create three profile cards with exact dimensions using `border-box`, a centred container and an aspect-ratio photo area.",
        ["Global `box-sizing: border-box` reset.",
         "A container `width: 92%; max-width: 60rem` centred with `margin-inline: auto`.",
         "Each card 280px wide, with padding, a border and a bottom margin; photo area `aspect-ratio: 1`.",
         "Overflowing bios scroll inside a limited-height box.",
         "A script prints each card's `offsetWidth` (must be 280)."],
        [("Box-sizing and arithmetic", 30), ("Container behaviour", 25), ("Aspect ratio and overflow", 25), ("Verification script", 20)],
        ["Measure with the console.", "Check at 375px."],
        C(
            "Assignment reference solution",
            pg("Profiles", """  <div class="container">
    <div class="card"><div class="photo"></div><h2>Asha</h2><p class="bio">Web developer who loves clean layouts, accessibility and teaching others how the box model works.</p></div>
    <div class="card"><div class="photo"></div><h2>Ravi</h2><p class="bio">Designer focusing on typography and colour systems for education products and student portals.</p></div>
    <div class="card"><div class="photo"></div><h2>Meera</h2><p class="bio">Front-end engineer exploring Web Components, performance and accessibility audits.</p></div>
  </div>
  <p id="out"></p>
  <script>
    document.getElementById('out').textContent = [...document.querySelectorAll('.card')].map(c => c.offsetWidth).join(',');
  </script>""",
               """    *, *::before, *::after { box-sizing: border-box; }
    body { margin: 0; font-family: system-ui, sans-serif; }
    .container { width: 92%; max-width: 60rem; margin-inline: auto; display: flex; flex-wrap: wrap; gap: 1rem; padding: 1rem 0; }
    .card { width: 280px; padding: 1rem; border: 2px solid #0b3d91; margin-bottom: 1rem; }
    .photo { aspect-ratio: 1; background: linear-gradient(135deg, #0b3d91, #2a9d8f); }
    h2 { margin: .5rem 0; }
    .bio { height: 4.5rem; overflow: auto; margin: 0; }"""),
            "Three 280px-wide cards with a square gradient photo area, a name and a short bio that scrolls if too long, centred in a container; the line below reads \"280,280,280\".",
            expect=["document.getElementById('out').textContent === '280,280,280'",
                    "getComputedStyle(document.querySelector('.card')).boxSizing === 'border-box'",
                    "const r = document.querySelector('.photo').getBoundingClientRect(); return Math.abs(r.width - r.height) < 1",
                    "getComputedStyle(document.querySelector('.bio')).overflowY === 'auto'",
                    "const c = document.querySelector('.container').getBoundingClientRect(); return Math.abs((innerWidth - c.width) / 2 - c.left) < 1 && c.width <= 960",
                    {"js": "return document.documentElement.scrollWidth <= innerWidth", "at": "mobile"}],
            responsive=True,
        ),
    ),
)

MODULE = MOD(
    "Box Model and Element Dimensions",
    "The four layers of a box, border-box, sizing and overflow, and display types with margin collapsing.",
    [L1, L2, L3], PRACTICE, ASSESS,
)
