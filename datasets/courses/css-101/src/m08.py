"""CSS-101 Module 8: CSS Grid Layout."""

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
    "Grid Fundamentals: Tracks, fr Units, repeat() and gap",
    50,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- create a grid container with explicit rows and columns,
- size tracks with `px`, `%`, `fr`, `auto` and `minmax()`,
- use `repeat()` and `gap`,
- explain when to choose grid instead of flexbox.

## Two dimensions

Flexbox lays items along **one** axis. **Grid** lays them out in **rows and columns at the same time**. Declare it with `display: grid` and describe the tracks:

```css
.layout { display: grid; grid-template-columns: 200px 1fr 1fr; gap: 1rem; }
```

Children are placed automatically, row by row, into the cells.

## Track sizes

| Value | Meaning |
|---|---|
| `200px`, `20rem` | fixed |
| `1fr` | one share of the remaining free space |
| `auto` | content-sized (and stretchable) |
| `minmax(150px, 1fr)` | never smaller than 150px, grows up to one share |
| `min-content`, `max-content`, `fit-content(300px)` | intrinsic sizes |

`fr` divides the *leftover* space after fixed tracks and gaps: `1fr 2fr` gives one third and two thirds.

## repeat(), gap and implicit rows

`repeat(3, 1fr)` is shorthand for `1fr 1fr 1fr`. `gap: 1rem 2rem` sets row and column gaps. Rows you do not define are **implicit**; size them with `grid-auto-rows: minmax(100px, auto)`.

## Grid or flexbox?

Use flexbox when content decides the size and you work along one line (navbars, button groups). Use grid when the layout decides the size and items must align in both directions (page layouts, galleries, dashboards). They combine freely: a grid cell can itself be a flex container.

## Step by step: a three-column gallery

1. Create a container with nine `<figure>` children.
2. Add `display: grid; grid-template-columns: repeat(3, 1fr); gap: 1rem;`.
3. Make the images fill their cells (`width:100%`, `aspect-ratio`).
4. Change to `repeat(4, 1fr)` and see how nothing else needs to change.

## Key takeaways

- Grid is two-dimensional; `fr` shares free space; `repeat()` and `gap` keep it short.
- Rows that you do not declare are implicit.
- Grid and flexbox solve different problems and are used together.
""",
    code=[
        C(
            "Tracks with fixed, fr and auto sizes",
            pg("Tracks", """  <div id="g" class="grid"><div>1</div><div>2</div><div>3</div><div>4</div><div>5</div><div>6</div></div>""",
               """    body { margin: 0; padding: 0; font-family: system-ui, sans-serif; }
    .grid { display: grid; grid-template-columns: 200px 1fr 2fr; gap: 10px; width: 1000px; max-width: 100%; }
    .grid > div { background: #0b3d91; color: #fff; padding: 20px; text-align: center; }
    @media (max-width: 600px) { .grid { grid-template-columns: 1fr; } }"""),
            "Six blue cells in two rows of three: a 200px column and two flexible columns in a 1:2 ratio. On a phone the cells stack in a single column.",
            "With 1000px width, 200px fixed and two 10px gaps, 780px remain: 260px for `1fr` and 520px for `2fr`.",
            expect=[
                {"js": "const c = [...document.querySelectorAll('#g > div')].slice(0, 3).map(e => Math.round(e.getBoundingClientRect().width)); return c.join() === '200,260,520'", "at": "desktop"},
                {"js": "const c = [...document.querySelectorAll('#g > div')].map(e => Math.round(e.getBoundingClientRect().top)); return new Set(c).size === 2 || innerWidth <= 600", "at": "desktop"},
                {"js": "return new Set([...document.querySelectorAll('#g > div')].map(e => e.getBoundingClientRect().left)).size === 1", "at": "mobile"},
            ],
            responsive=True,
        ),
        C(
            "repeat with auto-fit and minmax: a gallery with no media query",
            pg("Gallery", """  <div id="gal" class="gallery"><figure>A</figure><figure>B</figure><figure>C</figure><figure>D</figure><figure>E</figure><figure>F</figure></div>""",
               """    body { margin: 0; padding: 16px; font-family: system-ui, sans-serif; }
    .gallery { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 16px; }
    figure { margin: 0; background: #2a9d8f; color: #fff; aspect-ratio: 4 / 3; display: grid; place-items: center; font-size: 2rem; }"""),
            "Six teal tiles. On a desktop they fill the row with as many 180px-or-wider columns as fit (six across at 1280px); on a tablet three or four; on a phone one. No media query is used.",
            "`auto-fit` creates as many tracks as fit and `minmax(180px, 1fr)` lets each grow to share leftover space: the columns count changes by itself.",
            expect=[
                {"js": "const t = [...document.querySelectorAll('#gal > figure')].map(e => Math.round(e.getBoundingClientRect().top)); return new Set(t).size === 1", "at": "desktop"},
                {"js": "const w = [...document.querySelectorAll('#gal > figure')].map(e => e.getBoundingClientRect().width); return w.every(x => x >= 179.5)", "at": "tablet"},
                {"js": "const t = [...document.querySelectorAll('#gal > figure')].map(e => Math.round(e.getBoundingClientRect().top)); return new Set(t).size === 6", "at": "mobile"},
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Using percentages plus `gap`, which overflows: use `fr` instead.
- Forgetting `min-width: 0` on grid items with long content (use `minmax(0, 1fr)`).
- Choosing grid for a simple one-row menu where flexbox is simpler.

## Check your understanding

1. What does `grid-template-columns: 1fr 2fr` mean?
2. Which keyword creates as many columns as fit?
""",
    links=[(MDN + "Learn_web_development/Core/CSS_layout/Grids", "Grids (MDN Web Docs)"),
           (MDN + "Web/CSS/grid-template-columns", "grid-template-columns (MDN Web Docs)")],
)

L2 = L(
    "Placing Items: Lines, Spans and Named Areas",
    50,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- place items using grid line numbers and `span`,
- name areas with `grid-template-areas` for a page layout,
- change the layout at a breakpoint by redefining the areas,
- use `order` carefully and keep reading order accessible.

## Grid lines

A grid with three columns has four vertical lines, numbered 1 to 4 (negative numbers count from the end: `-1` is the last line). Place an item with `grid-column: 1 / 3;` (from line 1 to line 3) or `grid-column: span 2;`. The same applies to rows: `grid-row: 2 / 4;`.

```css
.feature { grid-column: 1 / -1; }   /* spans every column */
```

## Named areas

Name the regions in an ASCII-art-like template, then assign each item to a name:

```css
.page {
  display: grid;
  grid-template-columns: 220px 1fr;
  grid-template-areas:
    "header header"
    "nav    main"
    "footer footer";
}
header { grid-area: header; }
```

Every row string must have the same number of cells, and an area must be a rectangle. A dot (`.`) leaves a cell empty.

## Responsive area layouts

Redefine the template in a media query:

```css
@media (max-width: 700px) {
  .page { grid-template-columns: 1fr;
          grid-template-areas: "header" "nav" "main" "footer"; }
}
```

## Alignment inside cells

`justify-items` and `align-items` align items inside their cells; `place-items: center` does both. For single items use `justify-self`/`align-self`. `justify-content` / `align-content` place the whole grid inside a larger container.

## Accessibility note

Grid can visually reorder items, but keyboard and screen-reader order follow the **HTML source**. Keep the HTML in a logical order and use grid only for presentation.

## Step by step: the holy-grail layout

1. Write semantic HTML: header, nav, main, aside, footer.
2. Define the areas for desktop.
3. Assign `grid-area` to each element.
4. Redefine the areas at 700px for a single column.

## Key takeaways

- Place items with lines and spans, or with readable named areas.
- Redefine area templates in media queries.
- Visual order must not contradict the HTML order.
""",
    code=[
        C(
            "Line-based placement and spans",
            pg("Lines", """  <div id="g" class="g"><div id="hero" class="hero">Hero spans all columns</div><div id="side" class="side">Sidebar spans two rows</div><div class="a">A</div><div class="b">B</div><div id="wide" class="wide">C spans two columns</div></div>""",
               """    body { margin: 0; padding: 12px; font-family: system-ui, sans-serif; }
    .g { display: grid; grid-template-columns: repeat(3, 1fr); grid-auto-rows: 60px; gap: 8px; }
    .g > div { background: #0b3d91; color: #fff; display: grid; place-items: center; }
    .hero { grid-column: 1 / -1; background: #c1121f !important; }
    .side { grid-row: 2 / 4; background: #1b7f3b !important; }
    .wide { grid-column: span 2; background: #6a1b9a !important; }"""),
            "A grid of three columns: a red hero across the full width, a green sidebar occupying the left column for two rows, two blue cells A and B, and a purple cell spanning two columns.",
            "`1 / -1` runs from the first to the last line, so it adapts if the number of columns changes.",
            expect=[
                "const g = document.getElementById('g').getBoundingClientRect(), h = document.getElementById('hero').getBoundingClientRect(); return Math.abs(h.width - g.width) < 1",
                "const s = document.getElementById('side').getBoundingClientRect(); return Math.round(s.height) === 128",
                "const w = document.getElementById('wide').getBoundingClientRect(); const a = document.querySelector('.a').getBoundingClientRect(); return Math.round(w.width) > Math.round(a.width) * 1.9",
            ],
            responsive=True,
        ),
        C(
            "A page layout with named areas that reflows",
            pg("Areas", """  <div class="page"><header>Header</header><nav>Navigation</nav><main>Main content</main><aside>Aside</aside><footer>Footer</footer></div>""",
               """    * { box-sizing: border-box; }
    body { margin: 0; font-family: system-ui, sans-serif; }
    .page { display: grid; min-height: 100vh; gap: 8px; padding: 8px; grid-template-columns: 180px 1fr 180px; grid-template-rows: auto 1fr auto;
      grid-template-areas: "header header header" "nav main aside" "footer footer footer"; }
    header { grid-area: header; } nav { grid-area: nav; } main { grid-area: main; } aside { grid-area: aside; } footer { grid-area: footer; }
    .page > * { background: #e8f0f6; padding: 16px; }
    header, footer { background: #0b3d91; color: #fff; }
    @media (max-width: 700px) { .page { grid-template-columns: 1fr; grid-template-rows: auto; grid-template-areas: "header" "nav" "main" "aside" "footer"; } }"""),
            "A classic page: a header across the top, navigation left, main content centre, an aside right and a footer across the bottom. Below 700px everything stacks in the order header, nav, main, aside, footer.",
            "Only the template changes at the breakpoint: the HTML and the `grid-area` assignments stay the same.",
            expect=[
                {"js": "const r = (s) => document.querySelector(s).getBoundingClientRect(); return r('nav').left < r('main').left && r('main').left < r('aside').left && Math.abs(r('nav').top - r('main').top) < 1 && r('footer').top > r('main').bottom - 1", "at": "desktop"},
                {"js": "const r = (s) => document.querySelector(s).getBoundingClientRect(); return r('nav').top >= r('header').bottom && r('main').top >= r('nav').bottom && r('aside').top >= r('main').bottom && r('footer').top >= r('aside').bottom", "at": "mobile"},
                {"js": "return getComputedStyle(document.querySelector('.page')).display === 'grid'", "at": "tablet"},
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Misnumbering lines (a grid with 3 columns has 4 lines).
- Non-rectangular area names (an "L" shape is invalid).
- Reordering visually so that tabbing jumps around the page.

## Check your understanding

1. What does `grid-column: 1 / -1` do?
2. Why must the HTML order still make sense when using named areas?
""",
    links=[(MDN + "Web/CSS/grid-template-areas", "grid-template-areas (MDN Web Docs)"),
           (MDN + "Web/CSS/CSS_grid_layout/Grid_layout_using_line-based_placement", "Line-based placement (MDN Web Docs)")],
)

L3 = L(
    "Alignment, Auto-Placement, Subgrid and Real Dashboards",
    50,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- align items and tracks with `place-items`, `place-content` and `*-self`,
- use `grid-auto-flow: dense` and implicit grids,
- explain `subgrid` and when it helps,
- compose a dashboard from grid and flexbox.

## Aligning

Inside each cell, `align-items` (block axis) and `justify-items` (inline axis) default to `stretch`. `place-items: center` centres items in their cells. For the grid as a whole, `justify-content` / `align-content` (`place-content`) distribute leftover space between tracks when the tracks do not fill the container.

## Auto-placement

Items without explicit placement flow in order into free cells. `grid-auto-flow: row` (default) fills rows; `column` fills columns; `dense` back-fills holes left by large items, which can change visual order (use with care).

## Subgrid

`grid-template-columns: subgrid` lets a nested grid use its parent's tracks. The common use: cards in a grid where each card's title, body and footer must line up across cards although texts differ in length:

```css
.cards { display: grid; grid-template-columns: repeat(3, 1fr); }
.card  { display: grid; grid-row: span 3; grid-template-rows: subgrid; }
```

Subgrid is supported in all current evergreen browsers; check the compatibility table before relying on it for older ones.

## Dashboards

A dashboard is a grid of "widgets": a KPI row (`repeat(auto-fit, minmax(200px, 1fr))`), a wide chart (`grid-column: span 2`) and a side list. Inside each widget flexbox arranges the title and value. This mixture of grid for the page and flex for the components is the standard professional pattern.

## Step by step: a KPI dashboard

1. A container with `grid-template-columns: repeat(auto-fit, minmax(220px, 1fr))`.
2. Four KPI cards.
3. A chart card `grid-column: 1 / -1`.
4. Each KPI card: `display:flex; justify-content: space-between`.
5. Verify at 375px: one column, nothing overflows.

## Key takeaways

- `place-items` / `place-content` align inside and between tracks.
- `dense` can reorder visually; `subgrid` aligns nested content to parent tracks.
- Grid for the page frame, flexbox for components.
""",
    code=[
        C(
            "Subgrid aligns card sections across cards",
            pg("Subgrid", """  <div id="cards" class="cards">
    <article class="card"><h3>Short</h3><p>One line.</p><a href="#a">Open</a></article>
    <article class="card"><h3>A much longer card title that wraps over several lines</h3><p>Text.</p><a href="#b">Open</a></article>
    <article class="card"><h3>Medium title</h3><p>This description is longer so that it takes more lines than the others do in the same row.</p><a href="#c">Open</a></article>
  </div>""",
               """    body { margin: 0; padding: 16px; font-family: system-ui, sans-serif; }
    .cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 16px; }
    .card { display: grid; grid-row: span 3; grid-template-rows: subgrid; gap: 8px; border: 1px solid #ccd; border-radius: 10px; padding: 12px; }
    .card h3, .card p { margin: 0; }
    .card a { align-self: end; }"""),
            "Three cards in a row whose titles, descriptions and links line up: the \"Open\" links sit on the same line across all cards although the texts have different lengths.",
            "Each card spans three of the parent's implicit rows and inherits them via `subgrid`, so row heights are shared by all cards in the row.",
            expect=[
                {"js": "const t = [...document.querySelectorAll('.card a')].map(a => Math.round(a.getBoundingClientRect().top)); return new Set(t).size === 1", "at": "desktop"},
                {"js": "const t = [...document.querySelectorAll('.card p')].map(a => Math.round(a.getBoundingClientRect().top)); return new Set(t).size === 1", "at": "desktop"},
                {"js": "return getComputedStyle(document.querySelector('.card')).display === 'grid'", "at": "tablet"},
            ],
            responsive=True,
        ),
        C(
            "A KPI dashboard from grid and flexbox",
            pg("Dashboard", """  <main class="dash">
    <section class="kpi"><span>Students</span><strong>1,280</strong></section>
    <section class="kpi"><span>Courses</span><strong>46</strong></section>
    <section class="kpi"><span>Completion</span><strong>82%</strong></section>
    <section class="kpi"><span>Alerts</span><strong>3</strong></section>
    <section id="chart" class="chart"><h2>Weekly activity</h2><div class="bars" aria-hidden="true"><i style="height:40%"></i><i style="height:70%"></i><i style="height:55%"></i><i style="height:90%"></i><i style="height:65%"></i></div></section>
  </main>""",
               """    body { margin: 0; padding: 16px; font-family: system-ui, sans-serif; background: #f3f6fa; }
    .dash { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 16px; }
    .kpi { display: flex; justify-content: space-between; align-items: baseline; background: #fff; padding: 16px; border-radius: 10px; box-shadow: 0 1px 4px rgb(0 0 0 / 12%); }
    .kpi strong { font-size: 1.5rem; }
    .chart { grid-column: 1 / -1; background: #fff; padding: 16px; border-radius: 10px; }
    .chart h2 { margin: 0 0 12px; font-size: 1.1rem; }
    .bars { display: flex; align-items: flex-end; gap: 12px; height: 140px; }
    .bars i { flex: 1; background: #0b3d91; border-radius: 4px 4px 0 0; }"""),
            "Four white KPI cards in a row (two per row on a tablet, one on a phone) above a full-width chart card with five blue bars of different heights.",
            "The page frame is a grid (`auto-fit` + `minmax`); the KPI cards and the bar chart are flex containers.",
            expect=[
                {"js": "const t = [...document.querySelectorAll('.kpi')].map(e => Math.round(e.getBoundingClientRect().top)); return new Set(t).size === 1", "at": "desktop"},
                {"js": "const c = document.getElementById('chart').getBoundingClientRect(), d = document.querySelector('.dash').getBoundingClientRect(); return Math.abs(c.width - d.width) < 1", "at": "desktop"},
                {"js": "return new Set([...document.querySelectorAll('.kpi')].map(e => Math.round(e.getBoundingClientRect().top))).size === 4", "at": "mobile"},
                {"js": "const h = [...document.querySelectorAll('.bars i')].map(e => e.getBoundingClientRect().height); return h[3] > h[0] && h.every(x => x > 0)", "at": "desktop"},
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Using `dense` auto-flow on content with a meaningful order.
- Forgetting a `grid-row: span N` on cards that use `subgrid` rows.
- Building the whole page in flexbox when a grid is simpler.

## Check your understanding

1. What does `place-items: center` do?
2. Why use subgrid for card grids?
""",
    links=[(MDN + "Web/CSS/CSS_grid_layout/Subgrid", "Subgrid (MDN Web Docs)"),
           (MDN + "Web/CSS/place-items", "place-items (MDN Web Docs)")],
)

PRACTICE = L(
    "Practice: Grid Layouts (Three Levels)",
    55,
    r"""
## How to use this lesson

Build each layout from the description, then compare with the solution.

## Level 1 - Beginner: a 3 x 2 photo grid

Six tiles in three equal columns with a 12px gap.

## Level 2 - Intermediate: a magazine layout

A grid where the first article spans two columns and two rows, and four small articles fill the rest.

## Level 3 - Advanced: a responsive pricing table

Three plan cards using `auto-fit/minmax`, with `subgrid` rows so that the feature lists and buttons align.
""",
    code=[
        C(
            "Level 1 solution",
            pg("Photos", """  <div id="g" class="g"><div>1</div><div>2</div><div>3</div><div>4</div><div>5</div><div>6</div></div>""",
               "    .g { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; }\n    .g div { background: #2a9d8f; color: #fff; height: 80px; display: grid; place-items: center; }"),
            "Six teal tiles in two rows of three.",
            expect=["const t = [...document.querySelectorAll('#g div')].map(e => Math.round(e.getBoundingClientRect().top)); return new Set(t).size === 2", "getComputedStyle(document.getElementById('g')).columnGap === '12px'"],
            responsive=True,
        ),
        C(
            "Level 2 solution",
            pg("Magazine", """  <div class="m"><article id="lead" class="lead">Lead story</article><article>Two</article><article>Three</article><article>Four</article><article>Five</article></div>""",
               """    .m { display: grid; grid-template-columns: repeat(3, 1fr); grid-auto-rows: 90px; gap: 10px; }
    .m article { background: #0b3d91; color: #fff; padding: 8px; }
    .lead { grid-column: span 2; grid-row: span 2; background: #c1121f !important; }"""),
            "A big red lead story at the left covering two columns and two rows, with four smaller blue stories around it.",
            expect=["const l = document.getElementById('lead').getBoundingClientRect(), a = document.querySelector('.m article:nth-child(2)').getBoundingClientRect(); return l.width > a.width * 1.9 && Math.round(l.height) === 190"],
            responsive=True,
        ),
        C(
            "Level 3 solution",
            pg("Pricing", """  <div class="plans">
    <section class="plan"><h3>Basic</h3><ul><li>1 course</li></ul><a href="#a">Choose</a></section>
    <section class="plan"><h3>Pro</h3><ul><li>10 courses</li><li>Certificates</li><li>Mentor</li></ul><a href="#b">Choose</a></section>
    <section class="plan"><h3>Team</h3><ul><li>Unlimited</li><li>Reports</li></ul><a href="#c">Choose</a></section>
  </div>""",
               """    body { font-family: system-ui, sans-serif; margin: 0; padding: 16px; }
    .plans { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 16px; }
    .plan { display: grid; grid-row: span 3; grid-template-rows: subgrid; border: 1px solid #ccd; border-radius: 10px; padding: 12px; gap: 8px; }
    .plan h3, .plan ul { margin: 0; } .plan ul { padding-left: 1.2rem; }
    .plan a { align-self: end; justify-self: start; }"""),
            "Three plan cards whose \"Choose\" links align along the bottom even though the feature lists have different lengths.",
            expect=[{"js": "return new Set([...document.querySelectorAll('.plan a')].map(a => Math.round(a.getBoundingClientRect().top))).size === 1", "at": "desktop"},
                    {"js": "return document.documentElement.scrollWidth <= innerWidth", "at": "mobile"}],
            responsive=True,
        ),
    ],
)

ASSESS = L(
    "Module 8 Quiz and Assignment",
    45,
    r"""
## About this assessment

Complete the quiz and the assignment.
""",
    quiz=[
        Q("mcq", "Which unit divides the free space in a grid?", 2, "The fr unit.", options=["%", "vh", "fr", "em"]),
        Q("mcq", "What does `grid-column: 1 / -1` do?", 1, "Spans from the first to the last line.", options=["Selects column 1 only", "Spans all explicit columns", "Hides the item", "Places it in the last column"]),
        Q("truefalse", "Grid can only lay out items in one dimension.", False, "Grid is two-dimensional."),
        Q("multi", "Which declarations create three equal columns?", [0, 2], "`repeat(3, 1fr)` and `1fr 1fr 1fr`.", options=["repeat(3, 1fr)", "3fr", "1fr 1fr 1fr", "auto"]),
        Q("short", "Which function makes columns that are at least 200px wide and share leftover space?", "minmax(200px, 1fr)", "`minmax(200px, 1fr)`."),
        Q("fill", "`grid-template-columns: repeat(auto-____, minmax(180px, 1fr))` collapses empty tracks.", "fit", "`auto-fit`."),
        Q("output", "A 1000px grid has `200px 1fr 2fr` and no gap. How wide is the last column (px)?", "533", "800 / 3 * 2 = 533."),
        Q("debug", "A named-area template uses the same name in an L shape. What happens?", "It is invalid", "Areas must be rectangles."),
    ],
    assignment=A(
        "Build a news portal layout",
        "Build a responsive news front page using grid for the frame and flexbox inside components.",
        ["Named-area page layout: header, nav, main, aside, footer.",
         "A main news grid with `auto-fit/minmax` and one featured story spanning two columns.",
         "Single-column layout below 700px with the template redefined.",
         "Cards that align their footers (subgrid or flexbox).",
         "No horizontal scrolling at 375px."],
        [("Named areas and responsive template", 30), ("News grid and featured spanning", 25), ("Card alignment", 15), ("Semantic HTML and source order", 15), ("Responsive behaviour", 15)],
        ["Keep the HTML in reading order.", "Use `minmax(0, 1fr)` when content overflows."],
        C(
            "Assignment reference solution",
            pg("Portal", """  <div class="page">
    <header><h1>Campus Times</h1></header>
    <nav aria-label="Sections"><a href="#a">Campus</a> <a href="#b">Sport</a> <a href="#c">Arts</a></nav>
    <main><section class="news">
      <article id="feat" class="feat"><h2>Open day draws record crowd</h2><p>Visitors filled every hall.</p></article>
      <article class="story"><h3>Library hours</h3><p>Extended during exams.</p></article>
      <article class="story"><h3>Robotics win</h3><p>First place nationally.</p></article>
      <article class="story"><h3>New cafe</h3><p>Opens Monday.</p></article>
    </section></main>
    <aside><h2>Events</h2><p>Careers fair, Friday.</p></aside>
    <footer>&copy; Campus Times</footer>
  </div>""",
               """    * { box-sizing: border-box; }
    body { margin: 0; font-family: system-ui, sans-serif; }
    .page { display: grid; gap: 12px; padding: 12px; grid-template-columns: 1fr 240px; grid-template-areas: "header header" "nav nav" "main aside" "footer footer"; }
    header { grid-area: header; background: #0b3d91; color: #fff; padding: 12px; } header h1 { margin: 0; }
    nav { grid-area: nav; } main { grid-area: main; min-width: 0; } aside { grid-area: aside; background: #e8f0f6; padding: 12px; } footer { grid-area: footer; background: #222; color: #fff; padding: 12px; }
    nav a { margin-right: 12px; }
    .news { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 12px; }
    .feat { grid-column: span 2; background: #fff4d6; padding: 12px; }
    .story { display: flex; flex-direction: column; border: 1px solid #ccd; padding: 12px; }
    .story p { margin: 0; margin-top: auto; }
    @media (max-width: 700px) { .page { grid-template-columns: 1fr; grid-template-areas: "header" "nav" "main" "aside" "footer"; } .feat { grid-column: auto; } }"""),
            "A news front page: blue masthead, navigation, a grid of stories with a wide featured story, a sidebar of events and a footer. On a phone it becomes a single column.",
            expect=[{"js": "const r = (s) => document.querySelector(s).getBoundingClientRect(); return r('aside').left > r('main').left && Math.abs(r('aside').top - r('main').top) < 1", "at": "desktop"},
                    {"js": "const r = (s) => document.querySelector(s).getBoundingClientRect(); return r('aside').top >= r('main').bottom", "at": "mobile"},
                    {"js": "return document.getElementById('feat').getBoundingClientRect().width > document.querySelector('.story').getBoundingClientRect().width * 1.5", "at": "desktop"},
                    "[...document.body.querySelectorAll('header,nav,main,aside,footer')].length === 5",
                    {"js": "return document.documentElement.scrollWidth <= innerWidth", "at": "mobile"}],
            responsive=True,
        ),
    ),
)

MODULE = MOD(
    "CSS Grid Layout",
    "Two-dimensional layout with tracks, fr units, named areas, alignment, subgrid and grid-based dashboards.",
    [L1, L2, L3], PRACTICE, ASSESS,
)
