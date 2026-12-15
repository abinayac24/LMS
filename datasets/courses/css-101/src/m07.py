"""CSS-101 Module 7: Flexbox Layout."""

from h import A, C, L, MOD, Q

MDN = "https://developer.mozilla.org/en-US/docs/"

L1 = L(
    "Flex Containers, Axes and Direction",
    40,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- turn an element into a flex container and explain which of its children become flex items,
- distinguish the main axis from the cross axis and predict how `flex-direction` changes them,
- use `gap` and `flex-wrap` to space items and let them flow onto several lines,
- explain why changing visual order with `order` or `row-reverse` can harm keyboard users.

## The problem Flexbox solves

Until the mid-2010s, page layout meant bending tools that were built for something else. Floats were designed for
wrapping text around a picture, tables for tabular data, and `inline-block` for little icons inside a sentence. Every
developer remembers the clearfix hack and the mystery gap between inline-blocks that was really the whitespace in the
HTML. **Flexbox** (the Flexible Box Layout Module) was designed for the job that these tools did badly: arranging a
*set of items in one dimension*, a row or a column, while sharing out the available space between them.

Typical flexbox jobs are everywhere: a navigation bar, a toolbar of buttons, a row of cards, a form line with a label,
an input and a button, an icon beside a line of text, a footer that must stay at the bottom of a short page. The common
thread is that the items are **one-dimensional**: they line up along a single line (or a few wrapped lines) and you care
about how they distribute along it and how they align across it. Two-dimensional layouts, where rows and columns must
agree with each other, belong to CSS Grid, which the next module covers. The two tools are complementary, and most
real pages use both.

## Flex container and flex items

Flexbox is switched on with one declaration on the **parent**:

```css
.toolbar { display: flex; }
```

The parent becomes a **flex container** and each of its *direct children* becomes a **flex item**. Grandchildren are
not affected; they are laid out normally inside their flex-item parent (which can itself be a flex container if you
want). Text directly inside the container, with no element around it, becomes an anonymous flex item, which is one more
reason to wrap text in elements.

Switching on `display: flex` has immediate consequences. Block-level children no longer stack vertically; they sit in a
row. They are no longer as wide as the container: each item shrinks to the width of its content (strictly, its
`max-content` size, if there is room). Floats and `vertical-align` stop applying to flex items. Margins of items do
not collapse. The container itself still behaves like a block (it fills the available width). If you want a container
that sits inline like a word, use `display: inline-flex`; the insides behave identically.

## The two axes

Everything in flexbox is described relative to two perpendicular axes:

- the **main axis** is the direction in which items are laid out, and
- the **cross axis** runs perpendicular to it.

The default `flex-direction` is `row`, so the main axis is horizontal (left to right in a left-to-right language) and
the cross axis is vertical. Set `flex-direction: column` and the axes swap: the main axis becomes vertical and the
cross axis horizontal. This is the single most important idea in Flexbox, because the alignment properties of the next
lesson are named after the axes, not after left, right, top and bottom: `justify-content` works along the main axis
and `align-items` along the cross axis. If you rotate the main axis, those properties rotate with it.

| `flex-direction` | Main axis | Items start at | Cross axis |
|---|---|---|---|
| `row` (default) | horizontal | start of the line (left in English) | vertical |
| `row-reverse` | horizontal | end of the line (right in English) | vertical |
| `column` | vertical | top | horizontal |
| `column-reverse` | vertical | bottom | horizontal |

`row` and `row-reverse` follow the writing direction. In a right-to-left language such as Arabic or Urdu, the default
row runs from right to left automatically, which is one more reason to prefer flexbox to hard-coded `float: left`.

## Spacing items with gap

Before `gap` worked in flexbox, authors put margins on items and then undid the margin on the first or last one. The
`gap` property (shorthand for `row-gap` and `column-gap`) adds space *between* items only, never on the outer edges:

```css
.toolbar { display: flex; gap: 12px; }        /* both axes */
.cards   { display: flex; gap: 24px 16px; }   /* row-gap then column-gap */
```

It is supported in all current browsers and it is the preferred way to space flex items because it stays correct when
items wrap, when they are re-ordered and when one is removed.

## Wrapping onto several lines

By default a flex container is **single-line** (`flex-wrap: nowrap`): items are squeezed (they may shrink, as the third
lesson explains) and, if they still do not fit, they overflow the container. Setting `flex-wrap: wrap` allows the items
to break onto new lines when they do not fit; each line then becomes its own little flex line, distributing its items
separately. `flex-wrap: wrap-reverse` stacks new lines upward. The shorthand `flex-flow: row wrap` sets direction and
wrap together.

Wrapping gives you simple responsive behaviour with no media query: give each card a preferred width, let them wrap,
and the number of cards per line adapts to the space.

## Source order, `order` and accessibility

Each flex item has an `order` property (default `0`). Items are painted in ascending `order`, with ties keeping their
source order. `row-reverse` and `column-reverse` similarly flip the visual sequence. These are powerful but they change
only the *visual* order. Keyboard focus, screen readers and search engines still follow the **DOM order**. If a visual
order and a DOM order disagree, a keyboard user pressing Tab will see the focus jump around the page unpredictably. The
rule professionals follow: write the HTML in the order that makes sense when read, and only use `order` for cosmetic
tweaks that do not change the meaning, for example moving a decorative image before its text on large screens.

## Demonstration: from a stack to a toolbar

Follow along using the first example below.

1. Start with three `<a>` links inside a `<nav>`. Links are inline, so they already sit on one line; the point of the
   exercise is the control you gain.
2. Add `display: flex` to the `nav`. Open the developer tools, select the `nav` and click the small *flex* badge next to
   it: the browser draws the axes and the gaps.
3. Add `gap: 16px` and compare the measured distance between two items.
4. Put a `<ul>` of five items into the second example, set `flex-wrap: wrap` and narrow the window: the items drop to a
   second line instead of overflowing.

## Real-world connection

The header of a school portal has a logo on the left, links in the middle and the student's name on the right. The
product team wants the same header to collapse to a stacked layout on phones. With flexbox that is one container, a
`gap`, and a change of `flex-direction` at a breakpoint. Frameworks such as Bootstrap expose exactly these ideas as
classes (`d-flex`, `flex-column`, `gap-3`), which is why understanding the underlying properties makes the framework
trivial to learn.

## Key takeaways

- `display: flex` on the parent makes its direct children flex items laid out along the main axis.
- `flex-direction` chooses the main axis; the cross axis is always perpendicular to it.
- Use `gap` for spacing between items and `flex-wrap: wrap` to let items flow onto new lines.
- `order` and `*-reverse` change only the visual order: keep the DOM order meaningful.
""",
    code=[
        C(
            "A navigation bar with display flex and gap",
            """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Flex container basics</title>
  <style>
    body { font-family: system-ui, sans-serif; margin: 0; padding: 16px; }
    nav.plain a { display: block; }
    nav.bar { display: flex; gap: 16px; padding: 12px; background: #0b3b5c; }
    nav.bar a { color: #fff; text-decoration: none; padding: 6px 10px; border: 1px solid #fff; }
    h2 { font-size: 1rem; margin: 20px 0 8px; }
  </style>
</head>
<body>
  <h2>Block links (no flexbox)</h2>
  <nav class="plain" aria-label="Plain links">
    <a href="#home">Home</a>
    <a href="#timetable">Timetable</a>
    <a href="#results">Results</a>
  </nav>
  <h2>The same links in a flex container</h2>
  <nav class="bar" aria-label="Portal">
    <a href="#home">Home</a>
    <a href="#timetable">Timetable</a>
    <a href="#results">Results</a>
  </nav>
</body>
</html>""",
            "The first group shows three links stacked one under another, each as wide as the page. The second group is a dark blue bar with the same three links side by side, each only as wide as its text, with a 16 px space between them.",
            "`display: flex` is the only thing that changes between the two groups apart from colour. The block links stack because block boxes fill the line; as flex items they sit on the main axis and shrink to their content.",
            expect=[
                "getComputedStyle(document.querySelector('nav.bar')).display === 'flex'",
                "(() => { const a = [...document.querySelectorAll('nav.plain a')].map(e => e.getBoundingClientRect()); return a[1].top > a[0].top && Math.abs(a[1].left - a[0].left) < 1; })()",
                "(() => { const a = [...document.querySelectorAll('nav.bar a')].map(e => e.getBoundingClientRect()); return a[0].top === a[1].top && a[1].top === a[2].top && a[1].left > a[0].left; })()",
                "(() => { const a = [...document.querySelectorAll('nav.bar a')].map(e => e.getBoundingClientRect()); return Math.abs((a[1].left - a[0].right) - 16) < 0.5 && Math.abs((a[2].left - a[1].right) - 16) < 0.5; })()",
                "(() => { const a = document.querySelector('nav.bar a').getBoundingClientRect(), n = document.querySelector('nav.bar').getBoundingClientRect(); return a.width < n.width / 2; })()",
            ],
            responsive=True,
        ),
        C(
            "Direction and wrapping: row, column and flex-wrap",
            """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Direction and wrap</title>
  <style>
    body { font-family: system-ui, sans-serif; margin: 0; padding: 16px; max-width: 960px; }
    .demo { display: flex; gap: 8px; padding: 8px; background: #e8f0f6; margin-bottom: 20px; }
    .demo > div { background: #0b3b5c; color: #fff; padding: 10px 14px; box-sizing: border-box; }
    .col { flex-direction: column; width: 200px; }
    .rev { flex-direction: row-reverse; }
    .wrap { flex-wrap: wrap; gap: 16px; }
    .wrap > div { flex: 0 0 280px; }
  </style>
</head>
<body>
  <h1>Event rooms</h1>
  <div class="demo row" id="row"><div>Hall A</div><div>Hall B</div><div>Hall C</div></div>
  <div class="demo col" id="col"><div>Hall A</div><div>Hall B</div><div>Hall C</div></div>
  <div class="demo rev" id="rev"><div>Hall A</div><div>Hall B</div><div>Hall C</div></div>
  <div class="demo wrap" id="wrap">
    <div>Workshop 1</div><div>Workshop 2</div><div>Workshop 3</div><div>Workshop 4</div><div>Workshop 5</div>
  </div>
</body>
</html>""",
            "Four tinted strips. The first shows three halls left to right. The second, 200 px wide, stacks them top to bottom. The third lists them right to left (Hall A is at the far right). The fourth holds five 280 px workshop boxes that wrap: three on the first line and two on the second on a desktop window, one per line on a phone.",
            "In the `column` strip the main axis is vertical, so the items stack, and because the default `align-items: stretch` works on the horizontal cross axis, each one fills the 200 px container. In the `row-reverse` strip the first item in the HTML is on the right: only the painting is reversed.",
            expect=[
                "(() => { const t = [...document.querySelectorAll('#row > div')].map(e => e.getBoundingClientRect().top); return new Set(t).size === 1; })()",
                "(() => { const r = [...document.querySelectorAll('#col > div')].map(e => e.getBoundingClientRect()); return r[0].left === r[1].left && r[1].top > r[0].top && r[2].top > r[1].top; })()",
                "(() => { const r = [...document.querySelectorAll('#rev > div')].map(e => e.getBoundingClientRect()); return r[0].left > r[1].left && r[1].left > r[2].left && document.querySelector('#rev > div').textContent === 'Hall A'; })()",
                "(() => { const t = [...document.querySelectorAll('#wrap > div')].map(e => Math.round(e.getBoundingClientRect().top)); return new Set(t).size === 2 && t.filter(x => x === t[0]).length === 3; })()",
                {"js": "(() => { const t = [...document.querySelectorAll('#wrap > div')].map(e => Math.round(e.getBoundingClientRect().top)); return new Set(t).size === 5; })()", "at": "mobile"},
                "getComputedStyle(document.querySelector('#wrap')).flexWrap === 'wrap'",
            ],
            responsive=True,
        ),
        C(
            "Visual order versus DOM order",
            """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>The order property</title>
  <style>
    body { font-family: system-ui, sans-serif; margin: 0; padding: 16px; }
    .steps { display: flex; gap: 12px; list-style: none; padding: 0; }
    .steps li { border: 2px solid #0b3b5c; padding: 10px 14px; }
    .steps .last-first { order: -1; background: #fff3c4; }
  </style>
</head>
<body>
  <h1>Admission steps</h1>
  <ol class="steps">
    <li><a href="#apply">1. Apply</a></li>
    <li><a href="#documents">2. Documents</a></li>
    <li class="last-first"><a href="#fee">3. Fee</a></li>
  </ol>
  <p>Press Tab: focus moves in the order of the HTML, not the order you see.</p>
</body>
</html>""",
            "Three bordered steps appear in the order Fee, Apply, Documents because the third item has `order: -1`. A note explains that keyboard focus follows the HTML order.",
            "The yellow item is last in the DOM but first on screen. Tabbing through the links visits Apply, Documents, then Fee, so the focus ring jumps from the middle to the left. This is the accessibility problem the lesson warns about.",
            expect=[
                "(() => { const li = [...document.querySelectorAll('.steps li')]; return li[2].getBoundingClientRect().left < li[0].getBoundingClientRect().left; })()",
                "getComputedStyle(document.querySelector('.last-first')).order === '-1'",
                "[...document.querySelectorAll('.steps a')].map(a => a.textContent.trim()[0]).join('') === '123'",
                "(() => { document.querySelector('.steps a').focus(); return document.activeElement.textContent.includes('Apply'); })()",
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

| Symptom | Likely cause |
|---|---|
| Items did not become a row | `display: flex` was put on the items instead of on their parent |
| A grandchild ignores the flex settings | Only direct children are flex items; make the child a container too |
| Spacing doubles or is missing at the ends | Margins on items instead of `gap` |
| Content overflows the container sideways | The container is `nowrap` and the items cannot shrink; add `flex-wrap: wrap` or allow shrinking |
| Tab order feels random | `order` or `row-reverse` made the visual order differ from the DOM order |

## Check your understanding

1. In `flex-direction: column`, which axis does `justify-content` control?
2. Why does `gap` give better results than margins when the items wrap?
3. A designer asks you to show the sidebar *after* the content on phones but before it on desktops. What are the
   accessibility consequences of using `order` for that?
""",
    links=[(MDN + "Learn_web_development/Core/CSS_layout/Flexbox", "Flexbox (MDN Web Docs)"),
           (MDN + "Web/CSS/CSS_flexible_box_layout/Basic_concepts_of_flexbox", "Basic concepts of flexbox (MDN Web Docs)"),
           (MDN + "Web/CSS/gap", "gap (MDN Web Docs)")],
)

L2 = L(
    "Aligning and Distributing Items: justify-content, align-items and Auto Margins",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- distribute free space along the main axis with `justify-content`,
- align items on the cross axis with `align-items`, `align-self` and `align-content`,
- centre an element on both axes with two declarations,
- push one item away from its neighbours with an auto margin.

## Free space is the raw material

Flexbox alignment is all about **free space**: the room left in the container after the items have taken their size.
If a 600 px wide container holds three 100 px items, there are 300 px of free space along the main axis. The
alignment properties decide *where that space goes*. Keep that picture in mind and the properties become easy to
remember; without free space (items that fill the container exactly) they do nothing visible.

## justify-content: the main axis

`justify-content` is set on the **container** and positions the items as a group along the main axis.

| Value | Result in a row (left-to-right) |
|---|---|
| `flex-start` (default, also `start`) | items packed at the start; all free space at the end |
| `flex-end` | items packed at the end |
| `center` | items packed in the middle; equal free space on both sides |
| `space-between` | first item at the start, last at the end, equal gaps between |
| `space-around` | equal space around each item, so edge gaps are half the gap between items |
| `space-evenly` | equal space between items and at both edges |

`space-between` is the classic toolbar: a title at one end and actions at the other. With a single item it behaves
like `flex-start`. Notice also that `justify-content` can only do anything when there is free space: a row of items that
already overflows will ignore it (apart from `safe` and `unsafe` keywords for overflow, which are an advanced topic).

## align-items: the cross axis

`align-items` is also set on the container and aligns every item on the cross axis, inside its line.

| Value | Result in a row |
|---|---|
| `stretch` (default) | items grow to fill the line's height, unless they have a fixed height |
| `flex-start` | items hug the top |
| `flex-end` | items hug the bottom |
| `center` | items are vertically centred |
| `baseline` | items are aligned so that the first lines of their text share a baseline |

`stretch` explains a behaviour that surprises beginners: put a short card and a tall card in a flex row and both
become as tall as the tallest, so a row of cards has equal heights without any JavaScript. Set `align-items: flex-start`
if you do not want that. `baseline` is the right choice when items have different font sizes, for example a large price
beside a small label, because centring them would make their text look misaligned.

## align-self: one item breaks the rule

`align-self` is the same set of values but applies to a **single item** and overrides the container's `align-items`. A
timestamp can be `align-self: flex-end` while the other items stay centred. There is no `justify-self` in flexbox,
because on the main axis the items are positioned as a group; the tool for a single item is the next one.

## align-content: several lines

When the container wraps into multiple lines and the container is taller than the lines, `align-content` distributes
the extra *cross-axis* space between the lines, with the same keywords as `justify-content`
(`flex-start`, `center`, `space-between`, `stretch` (the default), ...). It has no effect on a single-line container,
which is a frequent source of confusion: for one line use `align-items`, for several lines `align-content` as well.

## Centring: the famous two lines

```css
.center { display: flex; justify-content: center; align-items: center; min-height: 100vh; }
```

That is the full solution to "how do I centre something both horizontally and vertically", which for years was an
internet joke. The container needs a height greater than its content (here `min-height`) or there is no vertical free
space to share.

## Auto margins

An item's `margin: auto` in flexbox absorbs *all* the free space in its direction before `justify-content` is applied.
So `margin-left: auto` on the last item of a header pushes it to the far end, and `margin-right: auto` on the logo
does the same to everything after it. It is the idiomatic way to separate one group of items from another: the logo and
links stay together on the left and the account button goes right, with no extra wrapper elements. Auto margins win
over `justify-content` because they claim the space first.

## Demonstration: build a page header

1. Write a `<header>` with a logo link, a `<nav>` with three links and a `<button>`.
2. Make the header `display: flex; align-items: center; gap: 24px`.
3. Add `margin-left: auto` to the button and watch it jump to the right edge.
4. Change `align-items` to `flex-start`, `flex-end` and `stretch` and note how the heights of the logo and button
   respond.
5. Make `.hero` `display: flex; justify-content: center; align-items: center; min-height: 240px` and place a message in
   it.

## Real-world connection

Dashboards use this constantly: a card header has a title on the left and a menu on the right (`space-between`), a
metric has a big number and a small label sharing a baseline, an empty state is centred inside a panel, and a footer
action bar groups "Cancel" to the left and "Save" at the right with an auto margin. A developer who knows these
five properties can build the structure of most interfaces without a framework.

## Key takeaways

- Alignment shares out free space: `justify-content` on the main axis, `align-items` on the cross axis.
- `align-self` overrides one item; `align-content` spreads wrapped lines.
- `display: flex` plus two centring declarations centres anything; give the container a height.
- An auto margin on a flex item takes all the free space and is the cleanest way to split a row into two groups.
""",
    code=[
        C(
            "justify-content values measured",
            """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>justify-content</title>
  <style>
    body { font-family: system-ui, sans-serif; margin: 0; padding: 16px; }
    .row { display: flex; width: 600px; max-width: 100%; background: #e8f0f6; margin-bottom: 12px; }
    .row > span { flex: 0 0 100px; background: #0b3b5c; color: #fff; padding: 8px 0; text-align: center; }
    .start { justify-content: flex-start; }
    .end { justify-content: flex-end; }
    .center { justify-content: center; }
    .between { justify-content: space-between; }
    .around { justify-content: space-around; }
    .evenly { justify-content: space-evenly; }
  </style>
</head>
<body>
  <h1>Tutorial slots</h1>
  <div class="row start" id="start"><span>9:00</span><span>10:00</span><span>11:00</span></div>
  <div class="row end" id="end"><span>9:00</span><span>10:00</span><span>11:00</span></div>
  <div class="row center" id="center"><span>9:00</span><span>10:00</span><span>11:00</span></div>
  <div class="row between" id="between"><span>9:00</span><span>10:00</span><span>11:00</span></div>
  <div class="row around" id="around"><span>9:00</span><span>10:00</span><span>11:00</span></div>
  <div class="row evenly" id="evenly"><span>9:00</span><span>10:00</span><span>11:00</span></div>
</body>
</html>""",
            "Six identical 600 px bars each holding three 100 px boxes. The boxes are packed at the left, packed at the right, centred, spread edge to edge, spread with half-size gaps at the edges, and spread with equal gaps everywhere. The numbers are measured so you can check the geometry.",
            "The container is 600 px and the items total 300 px, so 300 px of free space is shared out differently by each keyword: 0/300 for start and end, 150/150 for centre, 150 between each pair for `space-between`, 50 around each item for `space-around` (edge gap 50, middle gap 100) and 75 everywhere for `space-evenly`.",
            expect=[
                "(() => { const g = id => { const c = document.getElementById(id), r = c.getBoundingClientRect(), k = [...c.children].map(e => e.getBoundingClientRect()); return { r, k }; }; const s = g('start'); return Math.abs(s.k[0].left - s.r.left) < 0.5; })()",
                "(() => { const c = document.getElementById('end'), r = c.getBoundingClientRect(), k = c.lastElementChild.getBoundingClientRect(); return Math.abs(k.right - r.right) < 0.5; })()",
                "(() => { const c = document.getElementById('center'), r = c.getBoundingClientRect(), a = c.firstElementChild.getBoundingClientRect(), b = c.lastElementChild.getBoundingClientRect(); return Math.abs((a.left - r.left) - (r.right - b.right)) < 0.5 && Math.abs((a.left - r.left) - 150) < 0.5; })()",
                "(() => { const c = document.getElementById('between'), r = c.getBoundingClientRect(), k = [...c.children].map(e => e.getBoundingClientRect()); return Math.abs(k[0].left - r.left) < 0.5 && Math.abs(k[2].right - r.right) < 0.5 && Math.abs((k[1].left - k[0].right) - 150) < 0.5; })()",
                "(() => { const c = document.getElementById('around'), r = c.getBoundingClientRect(), k = [...c.children].map(e => e.getBoundingClientRect()); return Math.abs((k[0].left - r.left) - 50) < 0.5 && Math.abs((k[1].left - k[0].right) - 100) < 0.5; })()",
                "(() => { const c = document.getElementById('evenly'), r = c.getBoundingClientRect(), k = [...c.children].map(e => e.getBoundingClientRect()); return Math.abs((k[0].left - r.left) - 75) < 0.5 && Math.abs((k[1].left - k[0].right) - 75) < 0.5; })()",
            ],
            responsive=True,
        ),
        C(
            "align-items, align-self and perfect centring",
            """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Cross-axis alignment</title>
  <style>
    body { font-family: system-ui, sans-serif; margin: 0; padding: 16px; }
    .line { display: flex; gap: 8px; height: 160px; background: #e8f0f6; margin-bottom: 16px; }
    .line > div { background: #0b3b5c; color: #fff; padding: 6px 10px; }
    .line > div.tall { padding: 40px 10px; }
    #stretch { align-items: stretch; }
    #start { align-items: flex-start; }
    #end { align-items: flex-end; }
    #middle { align-items: center; }
    #middle .own { align-self: flex-end; background: #a33b00; }
    #hero { display: flex; justify-content: center; align-items: center; height: 200px; background: #0b3b5c; color: #fff; }
  </style>
</head>
<body>
  <h1>Alignment lab</h1>
  <div class="line" id="stretch"><div>Short</div><div class="tall">Tall</div></div>
  <div class="line" id="start"><div>Short</div><div class="tall">Tall</div></div>
  <div class="line" id="end"><div>Short</div><div class="tall">Tall</div></div>
  <div class="line" id="middle"><div>Short</div><div class="tall">Tall</div><div class="own">Self</div></div>
  <div id="hero"><p>Welcome to Open Day</p></div>
</body>
</html>""",
            "Four 160 px high bands. In the first both boxes stretch to the full height; in the second they hug the top; in the third the bottom; in the fourth they are centred, except the orange box that is pushed to the bottom with `align-self`. The last blue panel shows a message centred exactly in the middle.",
            "`align-items: stretch` is the default, which is why the short box fills the height. `align-self: flex-end` on one item overrides the centring of the line only for that item.",
            expect=[
                "(() => { const l = document.getElementById('stretch'), a = l.firstElementChild.getBoundingClientRect(), r = l.getBoundingClientRect(); return Math.abs(a.height - r.height) < 0.5; })()",
                "(() => { const l = document.getElementById('start'), a = l.firstElementChild.getBoundingClientRect(), r = l.getBoundingClientRect(); return Math.abs(a.top - r.top) < 0.5 && a.height < 100; })()",
                "(() => { const l = document.getElementById('end'), a = l.firstElementChild.getBoundingClientRect(), r = l.getBoundingClientRect(); return Math.abs(a.bottom - r.bottom) < 0.5; })()",
                "(() => { const l = document.getElementById('middle'), a = l.firstElementChild.getBoundingClientRect(), r = l.getBoundingClientRect(); return Math.abs((a.top - r.top) - (r.bottom - a.bottom)) < 0.5; })()",
                "(() => { const l = document.getElementById('middle'), a = l.querySelector('.own').getBoundingClientRect(), r = l.getBoundingClientRect(); return Math.abs(a.bottom - r.bottom) < 0.5; })()",
                "(() => { const h = document.getElementById('hero').getBoundingClientRect(), p = document.querySelector('#hero p').getBoundingClientRect(); return Math.abs((p.left - h.left) - (h.right - p.right)) < 1 && Math.abs((p.top - h.top) - (h.bottom - p.bottom)) < 1; })()",
            ],
            responsive=True,
        ),
        C(
            "A page header with an auto margin and a card toolbar",
            """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Auto margins</title>
  <style>
    body { font-family: system-ui, sans-serif; margin: 0; }
    header { display: flex; align-items: center; gap: 20px; padding: 12px 20px; background: #0b3b5c; color: #fff; }
    header a { color: #fff; }
    header .logo { font-weight: 700; font-size: 1.2rem; text-decoration: none; }
    header nav { display: flex; gap: 14px; }
    header button { margin-left: auto; padding: 8px 16px; font: inherit; }
    .card { margin: 20px; border: 1px solid #99a; width: 420px; max-width: calc(100% - 40px); }
    .card-head { display: flex; justify-content: space-between; align-items: baseline; padding: 10px 14px; border-bottom: 1px solid #99a; }
    .card-head h2 { margin: 0; font-size: 1rem; }
    .card-head .big { font-size: 2rem; font-weight: 700; }
  </style>
</head>
<body>
  <header>
    <a class="logo" href="#top">GreenField School</a>
    <nav aria-label="Main">
      <a href="#classes">Classes</a>
      <a href="#fees">Fees</a>
      <a href="#contact">Contact</a>
    </nav>
    <button type="button">Parent login</button>
  </header>
  <section class="card">
    <div class="card-head"><h2>Attendance this month</h2><span class="big">94%</span></div>
    <p style="margin:14px">Two absences were recorded in November.</p>
  </section>
</body>
</html>""",
            "A dark header with the school name and three links grouped on the left and a \"Parent login\" button pushed to the far right edge. Below it a card whose heading is on the left and a large 94% on the right, sharing the same text baseline.",
            "The button's `margin-left: auto` absorbs the free space, so the logo and navigation stay together without any extra wrapper. In the card header `align-items: baseline` keeps the small heading and the large figure on one baseline instead of centring their boxes.",
            expect=[
                "(() => { const h = document.querySelector('header').getBoundingClientRect(), b = document.querySelector('header button').getBoundingClientRect(); return Math.abs(h.right - 20 - b.right) < 1; })()",
                "(() => { const n = document.querySelector('header nav').getBoundingClientRect(), l = document.querySelector('.logo').getBoundingClientRect(); return Math.abs((n.left - l.right) - 20) < 1; })()",
                "getComputedStyle(document.querySelector('header button')).marginLeft !== '0px'",
                "(() => { const a = document.querySelector('.card-head h2').getBoundingClientRect(), b = document.querySelector('.card-head .big').getBoundingClientRect(); return a.left < b.left && a.bottom < b.bottom; })()",
                "getComputedStyle(document.querySelector('.card-head')).alignItems === 'baseline'",
                {"js": "(() => { const c = document.querySelector('.card').getBoundingClientRect(); return c.right <= innerWidth; })()", "at": "mobile"},
            ],
        ),
    ],
    after="""
## Common mistakes

| Symptom | Likely cause |
|---|---|
| `align-items: center` does nothing vertically | The container has no extra height; set `height` or `min-height` |
| `justify-content` does nothing | The items already fill (or overflow) the line: there is no free space |
| `align-content` has no effect | The container is single-line; it only works on wrapped lines |
| Using `justify-content` after `flex-direction: column` and expecting horizontal movement | In a column, `justify-content` is vertical; use `align-items` for horizontal |
| `margin-left: auto` has no effect | The auto margin sits on the container instead of the item |

## Check your understanding

1. Three 150 px items sit in a 700 px row with `space-evenly`. How wide is each gap?
2. Why can an auto margin beat `justify-content`?
3. When would you choose `align-items: baseline` over `center`?
""",
    links=[(MDN + "Web/CSS/CSS_flexible_box_layout/Aligning_items_in_a_flex_container", "Aligning items in a flex container (MDN Web Docs)"),
           (MDN + "Learn_web_development/Core/CSS_layout/Flexbox", "Flexbox (MDN Web Docs)")],
)

L3 = L(
    "Flexible Sizing: flex-grow, flex-shrink, flex-basis and Real Layouts",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- explain how `flex-basis`, `flex-grow` and `flex-shrink` decide the final size of an item,
- read and write the `flex` shorthand (`flex: 1`, `flex: 0 0 200px`, `flex: auto`, `none`),
- solve the "long word overflows a flex item" problem with `min-width: 0`,
- build a sticky footer and a sidebar-plus-content layout with flexbox.

## The three-step sizing algorithm

Alignment decides where items go; the **flex** properties decide how big they are along the main axis. The browser
runs a simple algorithm, and each property is a lever in it.

1. **Start from the flex basis.** `flex-basis` is an item's *hypothetical* starting size on the main axis. The default
   is `auto`, which means "use my `width` (or `height` in a column) and if that is also `auto`, use my content size".
   A value such as `flex-basis: 200px` overrides the width for this purpose.
2. **Compare the sum of the bases with the container.** If there is **free space** left over, the items may *grow*. If
   the items together are *wider* than the container, there is a **negative free space**, and the items may *shrink*.
3. **Share the space out by factors.** `flex-grow` (default `0`) says what proportion of the positive free space an
   item receives. `flex-shrink` (default `1`) says how much of the negative free space it absorbs, weighted by its
   basis (bigger items shrink by more).

With the default `flex: 0 1 auto`, items never grow, they shrink when needed. That explains why the plain row of
links in the first lesson was only as wide as its text.

### Growing: an example with numbers

A 600 px container holds three items with `flex-basis: 100px` and `flex-grow` of 1, 2 and 3. The bases take 300 px, so
300 px of free space remain. The grow factors total 6, so each unit is worth 50 px: the items receive 50, 100 and
150 extra pixels and end at 150, 200 and 250 px. Items with `flex-grow: 1` each simply share the space equally.

### Shrinking: an example with numbers

Now a 400 px container with three items of `flex-basis: 200px`, all `flex-shrink: 1`. The bases total 600 px, so 200 px
of negative free space must be removed. Each item has the same basis and the same factor, so each loses a third: they
end at about 133.3 px. Give one item `flex-shrink: 0` and it stays at 200 px while the other two absorb the whole
shortfall (100 px each).

## The flex shorthand

Authors rarely write the three longhands. The shorthand `flex: <grow> <shrink> <basis>` covers them, and a few
single-value forms are worth memorising.

| Declaration | Means | Typical use |
|---|---|---|
| `flex: 1` | `1 1 0` | equal columns: every item gets an equal share of the container |
| `flex: auto` | `1 1 auto` | items grow from their content size, so bigger content gets more |
| `flex: none` | `0 0 auto` | fixed-size item that will not grow or shrink |
| `flex: 0 0 240px` | fixed 240 px | a sidebar |
| `flex: 2` | `2 1 0` | twice the share of a `flex: 1` sibling |

Note the important difference between `flex: 1` (basis `0`) and `flex: auto` (basis `auto`). With basis `0`, *all* the
container's width is free space and is split strictly by the grow factors, giving truly proportional columns. With
basis `auto`, each item first keeps its content width and only the leftover is shared, so columns with more text end up
wider. Use `flex: 1` when you want equal columns.

## The minimum-size trap

A flex item has an automatic minimum size: it will not shrink below its **content's** minimum size (`min-width: auto`).
A long unbreakable string such as a URL or a file name therefore stops an item from shrinking and makes the row
overflow the container. The professional fix is to allow the item to shrink below its content:

```css
.item { min-width: 0; overflow-wrap: anywhere; }
```

The same applies to `min-height: 0` in a column that must scroll internally. This single line cures a large share of
"my flex layout breaks on narrow screens" bugs.

## Real layouts

**Sidebar and content.** A fixed sidebar and a fluid main column is `aside { flex: 0 0 220px; }` and
`main { flex: 1; min-width: 0; }`.

**Sticky footer.** On a short page, the footer should sit at the bottom of the window rather than float under the
content. Make the `body` a column flex container with `min-height: 100vh` and let the main area grow:

```css
body { min-height: 100vh; display: flex; flex-direction: column; margin: 0; }
main { flex: 1; }
```

**Equal-height cards with a pinned button.** Cards in a flex row are already equal in height because of
`align-items: stretch`. To push each card's button to the bottom regardless of how much text the card contains, make the
card itself a column flex container and give the button `margin-top: auto`.

## Demonstration

1. In the first example, change the `flex-grow` values of the three boxes and verify with the *Computed* tab how
   widths follow the proportions 1:2:3.
2. Narrow the container to 400 px and observe `flex-shrink`, then set `flex-shrink: 0` on one box.
3. Add a long URL to the sidebar example and remove `min-width: 0` to reproduce the overflow bug, then restore it.
4. Open the sticky-footer page, delete most of the content and check that the footer still touches the bottom.

## Real-world connection

A course catalogue page has a filter sidebar of fixed width, a results column that takes the rest, and a footer that
must not float in the middle of an empty "no results" page. Each cause has a one-line answer in the table above. Teams
that understand the sizing algorithm can predict the result instead of trying random values until the layout looks
right, which is also faster to maintain.

## Key takeaways

- Final size = basis, then growth of positive free space by `flex-grow`, or shrinkage of negative free space by
  `flex-shrink`.
- `flex: 1` gives equal shares (basis 0); `flex: 0 0 Npx` is a fixed item; `flex: none` never resizes.
- Add `min-width: 0` to flexible items that hold long text, tables or code.
- A column flex `body` with a growing `main` is the modern sticky footer.
""",
    code=[
        C(
            "Grow and shrink with real numbers",
            """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>flex-grow and flex-shrink</title>
  <style>
    body { font-family: system-ui, sans-serif; margin: 0; padding: 16px; }
    .box { display: flex; width: 600px; max-width: 100%; margin-bottom: 16px; background: #e8f0f6; }
    .box > div { background: #0b3b5c; color: #fff; padding: 8px 0; text-align: center; border-right: 2px solid #fff; box-sizing: border-box; }
    #grow > div { flex-basis: 100px; }
    #grow .a { flex-grow: 1; } #grow .b { flex-grow: 2; } #grow .c { flex-grow: 3; }
    #shrink { width: 400px; }
    #shrink > div { flex: 0 1 200px; }
    #pinned > div { flex: 0 0 200px; }
    #pinned { width: 400px; }
    #pinned > .shrinkable { flex: 0 1 200px; }
  </style>
</head>
<body>
  <h1>Flex sizing lab</h1>
  <div class="box" id="grow"><div class="a">grow 1</div><div class="b">grow 2</div><div class="c">grow 3</div></div>
  <div class="box" id="shrink"><div>one</div><div>two</div><div>three</div></div>
  <div class="box" id="pinned"><div class="shrinkable">shrinks</div><div>fixed</div><div class="shrinkable">shrinks</div></div>
</body>
</html>""",
            "Three coloured bars. In the first, three boxes with equal 100 px bases grow in the proportion 1:2:3 and measure 150, 200 and 250 px. In the second a 400 px container squeezes three 200 px boxes to about 133 px each. In the third the middle box keeps 200 px while the outer two share the shortfall and become 100 px each.",
            "The numbers are exactly the ones worked out in the lesson. The `fixed` box has `flex-shrink: 0` (from the `0 0 200px` shorthand), so only the two items that are allowed to shrink absorb the 200 px of negative free space.",
            expect=[
                "(() => { const w = [...document.querySelectorAll('#grow > div')].map(e => e.getBoundingClientRect().width); return Math.abs(w[0] - 150) < 0.5 && Math.abs(w[1] - 200) < 0.5 && Math.abs(w[2] - 250) < 0.5; })()",
                "(() => { const w = [...document.querySelectorAll('#shrink > div')].map(e => e.getBoundingClientRect().width); return w.every(x => Math.abs(x - 400 / 3) < 0.5); })()",
                "(() => { const w = [...document.querySelectorAll('#pinned > div')].map(e => e.getBoundingClientRect().width); return Math.abs(w[0] - 100) < 0.5 && Math.abs(w[1] - 200) < 0.5 && Math.abs(w[2] - 100) < 0.5; })()",
                "getComputedStyle(document.querySelector('#pinned > div:nth-child(2)')).flexShrink === '0'",
            ],
        ),
        C(
            "Sidebar and content with the min-width fix",
            """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Sidebar layout</title>
  <style>
    body { font-family: system-ui, sans-serif; margin: 0; padding: 16px; }
    .layout { display: flex; flex-wrap: wrap; gap: 20px; }
    aside { flex: 0 0 220px; background: #e8f0f6; padding: 12px; }
    main { flex: 1 1 260px; min-width: 0; background: #f6f6f6; padding: 12px; }
    .file { font-family: ui-monospace, monospace; overflow-wrap: anywhere; }
    .equal { display: flex; gap: 10px; margin-top: 20px; }
    .equal > div { flex: 1; background: #0b3b5c; color: #fff; padding: 8px; }
  </style>
</head>
<body>
  <div class="layout">
    <aside><h2>Filters</h2><p>Semester, campus and level.</p></aside>
    <main>
      <h1>Documents</h1>
      <p class="file">student-attendance-report-2026-term-two-final-version-signed-by-principal.pdf</p>
    </main>
  </div>
  <div class="equal"><div>Short</div><div>A much longer label with several more words in it</div><div>Mid length</div></div>
</body>
</html>""",
            "A 220 px grey sidebar on the left and a main column that fills the rest of the page. The very long file name breaks across lines inside the main column instead of pushing the page wider. Underneath, three equal-width blue boxes sit in a row even though their text lengths differ.",
            "`min-width: 0` on `main` plus `overflow-wrap: anywhere` lets the long name wrap, so the layout never exceeds the viewport. `flex: 1` has a basis of 0, so the three bottom boxes share the row equally; with `flex: auto` the long label would win more width.",
            expect=[
                "Math.abs(document.querySelector('aside').getBoundingClientRect().width - 244) < 0.5",
                "(() => { const m = document.querySelector('main').getBoundingClientRect(), l = document.querySelector('.layout').getBoundingClientRect(); return Math.abs(m.right - l.right) < 0.5; })()",
                "document.documentElement.scrollWidth <= innerWidth",
                "(() => { const w = [...document.querySelectorAll('.equal > div')].map(e => e.getBoundingClientRect().width); return Math.abs(w[0] - w[1]) < 1 && Math.abs(w[1] - w[2]) < 1; })()",
                {"js": "document.documentElement.scrollWidth <= innerWidth", "at": "mobile"},
            ],
        ),
        C(
            "A sticky footer and equal-height cards",
            """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Sticky footer</title>
  <style>
    body { min-height: 100vh; display: flex; flex-direction: column; margin: 0; font-family: system-ui, sans-serif; }
    header, footer { background: #0b3b5c; color: #fff; padding: 14px 20px; }
    main { flex: 1; padding: 20px; }
    .cards { display: flex; flex-wrap: wrap; gap: 16px; }
    .card { flex: 1 1 220px; display: flex; flex-direction: column; border: 1px solid #99a; padding: 14px; }
    .card h2 { margin-top: 0; font-size: 1.1rem; }
    .card a { margin-top: auto; align-self: flex-start; padding: 8px 12px; background: #0b3b5c; color: #fff; text-decoration: none; }
  </style>
</head>
<body>
  <header>Library Portal</header>
  <main>
    <div class="cards">
      <article class="card"><h2>Borrow</h2><p>Find a book and reserve it for pick-up.</p><a href="#borrow">Start</a></article>
      <article class="card"><h2>Renew</h2><p>Extend a loan twice if nobody else is waiting for the title, then return it at the front desk or the book drop.</p><a href="#renew">Renew</a></article>
      <article class="card"><h2>Pay fines</h2><p>Check and pay.</p><a href="#fines">Pay</a></article>
    </div>
  </main>
  <footer>Open Monday to Saturday, 9:00 to 17:00</footer>
</body>
</html>""",
            "A blue header, a main area with three cards of equal height whose buttons all sit at the bottom edge of their cards, and a blue footer that touches the bottom of the window even though the content is short.",
            "The body is a column flex container with `min-height: 100vh` and `main` has `flex: 1`, so `main` absorbs the spare height and pushes the footer down. Each card is itself a column container; `margin-top: auto` on its link eats the free space above it.",
            expect=[
                "Math.abs(document.querySelector('footer').getBoundingClientRect().bottom - innerHeight) < 1",
                "(() => { const h = [...document.querySelectorAll('.card')].map(e => Math.round(e.getBoundingClientRect().height)); return h[0] === h[1] && h[1] === h[2]; })()",
                "(() => { const b = [...document.querySelectorAll('.card a')].map(e => Math.round(e.getBoundingClientRect().bottom)); return b[0] === b[1] && b[1] === b[2]; })()",
                "(() => { const c = document.querySelector('.card').getBoundingClientRect(), a = document.querySelector('.card a').getBoundingClientRect(); return Math.abs(c.bottom - 15 - a.bottom) < 1; })()",
                {"js": "(() => { const t = [...document.querySelectorAll('.card')].map(e => Math.round(e.getBoundingClientRect().top)); return new Set(t).size === 3; })()", "at": "mobile"},
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

| Symptom | Likely cause |
|---|---|
| Columns are unequal with `flex: auto` | Basis `auto` starts from content width; use `flex: 1` for equal shares |
| A long word or URL breaks the layout | Missing `min-width: 0` (and `overflow-wrap`) on the flex item |
| Items shrink although `width` is set | `flex-shrink: 1` is the default; use `flex: none` or `flex-shrink: 0` |
| Footer floats in the middle of a short page | `body` is not a column flex container with `min-height: 100vh` and a growing `main` |
| `flex-basis` seems ignored | A `width` in a column, or `flex-basis: auto` falling back to `width`; remember that in a column the basis is a height |

## Check your understanding

1. Container 500 px, two items with `flex: 1 1 100px` and `flex: 3 1 100px`. What are the final widths?
2. Why does `flex: 1` produce equal columns when `flex: auto` may not?
3. Which property would you add to a flex item containing a wide data table so that the table scrolls inside it
   instead of stretching the page?
""",
    links=[(MDN + "Web/CSS/flex", "flex (MDN Web Docs)"),
           (MDN + "Web/CSS/CSS_flexible_box_layout/Controlling_ratios_of_flex_items_along_the_main_axis", "Controlling ratios of flex items along the main axis (MDN Web Docs)")],
)

PRACTICE = L(
    "Practice: Toolbars, Pricing Cards and an App Shell with Flexbox (Three Levels)",
    55,
    r"""
## How to use this lesson

Create one file per level (`level1.html`, `level2.html`, `level3.html`) in a `module-07` folder. Write your own
version first, open it in the browser with the developer tools and enable the flex overlay (the *flex* badge in the
Elements panel), then compare with the solution. The solutions are complete pages that were tested at desktop, tablet
and phone widths.

## Level 1 - Beginner: a club toolbar

Build a page for the Science Club with a `header` that holds the club name, three links and a "Join" button.

- the header is a flex container with a `gap` of 16px and its items are vertically centred,
- the three links sit together after the name,
- the "Join" button is pushed to the right edge with an auto margin.

**Success criteria:** header uses `display: flex`; name, links and button share one row; the button's right edge
touches the right padding of the header.

## Level 2 - Intermediate: pricing cards of equal height

Build three membership plans (Basic, Standard, Premium) as `article` cards in a flex row.

- the row wraps; each card has `flex: 1 1 240px`,
- the cards are equal in height even though the Premium plan lists more features,
- each card's "Choose" link is pinned to the bottom of its card with `margin-top: auto`,
- on a phone the cards stack in one column without horizontal scrolling.

**Success criteria:** cards share a top edge and a height on desktop; the three "Choose" links share a bottom edge;
one card per line at 375 px.

## Level 3 - Advanced: a dashboard app shell

Build an application shell: a sticky-footer page whose `main` is a row with a fixed 200px navigation sidebar and a
fluid content area.

- the `body` is a column flex container at least as tall as the window; the footer touches the bottom edge,
- the content area contains a very long unbroken reference code that must wrap, not stretch the page,
- inside the content area, a row of three KPI tiles uses `flex: 1` so they are equal even though their numbers differ,
- one tile uses `align-self: flex-start` so you can see that cross-axis override.

**Success criteria:** footer bottom equals the window height; sidebar is 200px wide; no horizontal scrolling at 375 px;
KPI tiles are equal width.
""",
    code=[
        C(
            "Level 1 solution: club toolbar",
            """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Science Club</title>
  <style>
    body { margin: 0; font-family: system-ui, sans-serif; }
    header { display: flex; align-items: center; gap: 16px; padding: 12px 20px; background: #0b3b5c; color: #fff; }
    header strong { font-size: 1.2rem; }
    header nav { display: flex; gap: 16px; }
    header nav a { color: #fff; }
    header .join { margin-left: auto; padding: 8px 18px; font: inherit; border: 0; background: #ffd24d; color: #1b1b1b; cursor: pointer; }
    main { padding: 20px; }
  </style>
</head>
<body>
  <header>
    <strong>Science Club</strong>
    <nav aria-label="Club">
      <a href="#events">Events</a>
      <a href="#projects">Projects</a>
      <a href="#members">Members</a>
    </nav>
    <button class="join" type="button">Join</button>
  </header>
  <main><p>Weekly experiments every Thursday in Lab 2.</p></main>
</body>
</html>""",
            "A dark header showing the club name and the three links on the left with 16 px gaps; the yellow Join button sits at the far right.",
            "The button's auto margin takes all the free space, so the name and navigation stay grouped without a wrapper element.",
            expect=[
                "getComputedStyle(document.querySelector('header')).display === 'flex'",
                "(() => { const h = document.querySelector('header').getBoundingClientRect(), b = document.querySelector('.join').getBoundingClientRect(); return Math.abs(h.right - 20 - b.right) < 1; })()",
                "(() => { const a = [...document.querySelectorAll('header > *')].map(e => e.getBoundingClientRect()); return Math.abs((a[1].left - a[0].right) - 16) < 1 && Math.abs((a[0].top + a[0].height / 2) - (a[2].top + a[2].height / 2)) < 1; })()",
            ],
        ),
        C(
            "Level 2 solution: equal pricing cards",
            """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Membership plans</title>
  <style>
    body { margin: 0; padding: 20px; font-family: system-ui, sans-serif; }
    .plans { display: flex; flex-wrap: wrap; gap: 16px; }
    .plan { flex: 1 1 240px; display: flex; flex-direction: column; border: 1px solid #8a94a6; padding: 16px; }
    .plan h2 { margin: 0 0 4px; }
    .plan .price { font-size: 1.6rem; font-weight: 700; margin: 0 0 8px; }
    .plan ul { padding-left: 18px; margin: 0 0 16px; }
    .plan a { margin-top: auto; text-align: center; padding: 10px; background: #0b3b5c; color: #fff; text-decoration: none; }
  </style>
</head>
<body>
  <h1>Gym membership</h1>
  <div class="plans">
    <article class="plan"><h2>Basic</h2><p class="price">$20</p><ul><li>Gym floor</li></ul><a href="#basic">Choose Basic</a></article>
    <article class="plan"><h2>Standard</h2><p class="price">$35</p><ul><li>Gym floor</li><li>Group classes</li></ul><a href="#standard">Choose Standard</a></article>
    <article class="plan"><h2>Premium</h2><p class="price">$50</p><ul><li>Gym floor</li><li>Group classes</li><li>Pool and sauna</li><li>Personal trainer once a month</li></ul><a href="#premium">Choose Premium</a></article>
  </div>
</body>
</html>""",
            "Three bordered plan cards in a row with equal height. Their Choose buttons line up along the bottom even though Premium has the longest feature list. On a phone the cards stack one under another.",
            "`align-items: stretch` makes the cards equal in height; making each card a column container and giving the link `margin-top: auto` aligns the buttons.",
            expect=[
                "(() => { const r = [...document.querySelectorAll('.plan')].map(e => e.getBoundingClientRect()); return r[0].top === r[1].top && r[1].top === r[2].top && Math.round(r[0].height) === Math.round(r[2].height); })()",
                "(() => { const b = [...document.querySelectorAll('.plan a')].map(e => Math.round(e.getBoundingClientRect().bottom)); return b[0] === b[1] && b[1] === b[2]; })()",
                "document.querySelectorAll('.plan').length === 3",
                {"js": "(() => { const t = [...document.querySelectorAll('.plan')].map(e => Math.round(e.getBoundingClientRect().top)); return new Set(t).size === 3 && document.documentElement.scrollWidth <= innerWidth; })()", "at": "mobile"},
            ],
            responsive=True,
        ),
        C(
            "Level 3 solution: dashboard app shell",
            """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Clinic dashboard</title>
  <style>
    body { min-height: 100vh; display: flex; flex-direction: column; margin: 0; font-family: system-ui, sans-serif; }
    header, footer { background: #0b3b5c; color: #fff; padding: 12px 20px; }
    .shell { flex: 1; display: flex; flex-wrap: wrap; }
    nav.side { flex: 0 0 200px; background: #e8f0f6; padding: 16px; box-sizing: border-box; }
    nav.side ul { list-style: none; padding: 0; margin: 0; display: flex; flex-direction: column; gap: 8px; }
    main { flex: 1 1 300px; min-width: 0; padding: 16px; }
    .ref { font-family: ui-monospace, monospace; overflow-wrap: anywhere; }
    .kpis { display: flex; gap: 12px; flex-wrap: wrap; }
    .kpis > div { flex: 1 1 120px; border: 1px solid #8a94a6; padding: 10px; }
    .kpis strong { display: block; font-size: 1.6rem; }
    .kpis .note { align-self: flex-start; }
  </style>
</head>
<body>
  <header>Riverside Clinic</header>
  <div class="shell">
    <nav class="side" aria-label="Dashboard">
      <ul><li><a href="#today">Today</a></li><li><a href="#patients">Patients</a></li><li><a href="#billing">Billing</a></li></ul>
    </nav>
    <main>
      <h1>Overview</h1>
      <p class="ref">Report reference: RVC-2026-12-APPOINTMENTS-SUMMARY-0000000000000000000000000000000001</p>
      <div class="kpis">
        <div><span>Appointments</span><strong>128</strong></div>
        <div><span>Cancelled</span><strong>7</strong></div>
        <div class="note"><span>Waiting list</span><strong>1,204</strong></div>
      </div>
    </main>
  </div>
  <footer>Emergency line: 555-0100</footer>
</body>
</html>""",
            "A header, a body with a light-blue 200 px navigation column and a fluid content area, and a footer fixed to the bottom of the window. The long reference code wraps. Three KPI tiles share the row equally; the third one keeps its own height at the top instead of stretching.",
            "The body is a column flex container, `.shell` has `flex: 1` to take the spare height, and `main` has `min-width: 0`. The tiles use `flex: 1 1 120px`, so equal basis gives equal width, and `align-self: flex-start` on the last tile opts it out of the stretching.",
            expect=[
                "Math.abs(document.querySelector('footer').getBoundingClientRect().bottom - innerHeight) < 1",
                "Math.abs(document.querySelector('nav.side').getBoundingClientRect().width - 200) < 0.5",
                "(() => { const w = [...document.querySelectorAll('.kpis > div')].map(e => e.getBoundingClientRect().width); return Math.abs(w[0] - w[1]) < 1 && Math.abs(w[1] - w[2]) < 1; })()",
                "(() => { const h = [...document.querySelectorAll('.kpis > div')].map(e => e.getBoundingClientRect().height); return h[0] === h[1]; })()",
                "document.documentElement.scrollWidth <= innerWidth",
                {"js": "document.documentElement.scrollWidth <= innerWidth && Math.abs(document.querySelector('footer').getBoundingClientRect().bottom - innerHeight) < 400", "at": "mobile"},
            ],
            responsive=True,
        ),
    ],
    links=[(MDN + "Web/CSS/CSS_flexible_box_layout/Aligning_items_in_a_flex_container", "Aligning items in a flex container (MDN Web Docs)")],
)

ASSESS = L(
    "Module 7 Quiz and Assignment: Event Schedule with Flexbox",
    50,
    r"""
## About this assessment

The quiz checks the vocabulary and the sizing rules of Flexbox; the assignment asks you to build a complete event
page. Attempt both before reading the answer key and the reference solution. Test the page with the window wide, at
tablet width and at phone width, and open the flex overlay in the developer tools to check your axes.
""",
    quiz=[
        Q("mcq", "Which declaration makes an element's direct children flex items?", 1,
          "`display: flex` goes on the parent; the children become flex items.",
          options=["`flex: 1` on the parent", "`display: flex` on the parent", "`display: flex` on every child", "`float: none` on the children"]),
        Q("mcq", "With `flex-direction: column`, which property moves items horizontally?", 2,
          "In a column the main axis is vertical, so `justify-content` moves items vertically and `align-items` moves them horizontally.",
          options=["`justify-content`", "`align-content`", "`align-items`", "`flex-wrap`"]),
        Q("truefalse", "`justify-content: center` has a visible effect on a row whose items already fill the whole container width.", False,
          "Alignment shares out free space. With no free space there is nothing to move."),
        Q("multi", "Which of these centre a single item both horizontally and vertically inside a tall flex container?", [0, 3],
          "Either `justify-content` plus `align-items: center` on the container or auto margins on the item centre it on both axes. Stretch or `flex-start` do not.",
          options=["`justify-content: center; align-items: center;`", "`justify-content: flex-start; align-items: stretch;`", "`flex-wrap: wrap-reverse;`", "`margin: auto` on the item"]),
        Q("short", "Which shorthand gives three columns of exactly equal width regardless of their text?", "flex: 1",
          "`flex: 1` equals `1 1 0`, so all width is free space and is split by the grow factors."),
        Q("output", "A 600px row holds three items with `flex: 0 0 100px` and `justify-content: space-between`. How many pixels is the gap between neighbouring items?", "150",
          "300px of free space is split into two gaps of 150px."),
        Q("fill", "Complete the declaration that lets a flex item shrink below the width of a long unbreakable word: `____: 0;`", "min-width",
          "Flex items have `min-width: auto` by default; `min-width: 0` removes that content-based floor."),
        Q("debug", "A developer wrote `.cards { flex-wrap: wrap; align-content: center; }` on a single-line row and nothing changes. Why?", "single line",
          "`align-content` only distributes space between multiple lines; with one line use `align-items`."),
        Q("truefalse", "Using `order` to move the last item first makes keyboard focus visit it first.", False,
          "Focus follows the DOM order, not the visual order, which is why `order` can hurt accessibility."),
    ],
    assignment=A(
        "Event schedule page for a campus open day",
        "Build `open-day.html`, a one-page schedule for a school open day using Flexbox for every layout decision (no floats, no tables, no Grid).",
        ["The header is a flex row: site name and navigation on the left, a \"Register\" button pushed to the right with an auto margin.",
         "The body is a column flex container at least as tall as the window with a footer that touches the bottom edge of a short page.",
         "A main area with a fixed 220px \"Venues\" sidebar and a fluid schedule column that has `min-width: 0` and wraps long text.",
         "At least four session cards inside the schedule use `flex-wrap`, `flex: 1 1 240px`, equal heights and a \"Details\" link pinned to the bottom with `margin-top: auto`.",
         "Each card has a time and a title that share a baseline in a `space-between` row.",
         "The page must be usable at 375px without horizontal scrolling and have a `lang`, a `title`, landmarks and descriptive link text."],
        [("Header with auto margin and gap", 15), ("Sticky footer structure", 15), ("Sidebar plus fluid main with min-width: 0", 20),
         ("Wrapping equal-height cards with pinned links", 25), ("Baseline row in each card", 10), ("Responsive at 375px and accessible markup", 15)],
        ["Start with the page skeleton and the column `body`, then add the header, then the shell.",
         "A card is `display: flex; flex-direction: column`; its time/title row is a second, nested flex container.",
         "If something overflows at 375px, look for a missing `min-width: 0` or a `flex-basis` larger than the screen."],
        C(
            "Assignment reference solution",
            """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Open Day Schedule - Lakeview College</title>
  <style>
    body { min-height: 100vh; display: flex; flex-direction: column; margin: 0; font-family: system-ui, sans-serif; color: #17202a; }
    header { display: flex; align-items: center; gap: 20px; flex-wrap: wrap; padding: 12px 20px; background: #0b3b5c; color: #fff; }
    header a { color: #fff; }
    header .brand { font-weight: 700; font-size: 1.15rem; text-decoration: none; }
    header nav { display: flex; gap: 14px; }
    header .register { margin-left: auto; padding: 8px 16px; font: inherit; border: 0; background: #ffd24d; color: #1b1b1b; cursor: pointer; }
    .shell { flex: 1; display: flex; flex-wrap: wrap; }
    aside { flex: 0 0 220px; background: #e8f0f6; padding: 16px; }
    aside ul { margin: 0; padding-left: 18px; }
    main { flex: 1 1 320px; min-width: 0; padding: 16px; overflow-wrap: anywhere; }
    .sessions { display: flex; flex-wrap: wrap; gap: 16px; }
    .session { flex: 1 1 240px; display: flex; flex-direction: column; gap: 8px; border: 1px solid #8a94a6; padding: 14px; }
    .session .top { display: flex; justify-content: space-between; align-items: baseline; gap: 8px; }
    .session .time { font-size: 1.5rem; font-weight: 700; }
    .session h3 { margin: 0; font-size: 1rem; }
    .session p { margin: 0; }
    .session a { margin-top: auto; align-self: flex-start; color: #0b3b5c; font-weight: 600; }
    footer { background: #0b3b5c; color: #fff; padding: 14px 20px; }
  </style>
</head>
<body>
  <header>
    <a class="brand" href="#top">Lakeview College</a>
    <nav aria-label="Open day">
      <a href="#schedule">Schedule</a>
      <a href="#venues">Venues</a>
      <a href="#contact">Contact</a>
    </nav>
    <button class="register" type="button">Register</button>
  </header>
  <div class="shell">
    <aside id="venues" aria-label="Venues">
      <h2>Venues</h2>
      <ul><li>Main Hall</li><li>Science Block</li><li>Library</li></ul>
    </aside>
    <main id="schedule">
      <h1>Open Day Schedule</h1>
      <p>Join us on Saturday 14 March. Sessions are free; seats are limited.</p>
      <div class="sessions">
        <article class="session"><div class="top"><span class="time">09:30</span><h3>Welcome talk</h3></div><p>Meet the principal and heads of department.</p><a href="#welcome">Details about Welcome talk</a></article>
        <article class="session"><div class="top"><span class="time">10:30</span><h3>Robotics demonstration</h3></div><p>Students show the line-following robots they built this year and explain how the sensors, motors and the control program work together.</p><a href="#robots">Details about Robotics demonstration</a></article>
        <article class="session"><div class="top"><span class="time">11:45</span><h3>Library tour</h3></div><p>See the study rooms and the digital archive.</p><a href="#library">Details about Library tour</a></article>
        <article class="session"><div class="top"><span class="time">13:30</span><h3>Admissions Q and A</h3></div><p>Ask about courses, fees and scholarships.</p><a href="#admissions">Details about Admissions</a></article>
      </div>
    </main>
  </div>
  <footer id="contact">Questions? Email openday@lakeview.example</footer>
</body>
</html>""",
            "A blue header with the college name and three links on the left and a yellow Register button on the right. Below it a 220 px Venues sidebar and a schedule with four equal-height session cards, each showing the time and title on one baseline and a Details link at the bottom. A blue footer sits at the bottom edge of the window. On a phone everything stacks without sideways scrolling.",
            "Each layout decision in the brief maps to one flex property: auto margin for Register, a column body for the footer, `flex: 0 0 220px` plus `min-width: 0` for the sidebar and main, `flex: 1 1 240px` for the cards, `margin-top: auto` for the links, and `align-items: baseline` in the nested row.",
            expect=[
                "(() => { const h = document.querySelector('header').getBoundingClientRect(), b = document.querySelector('.register').getBoundingClientRect(); return Math.abs(h.right - 20 - b.right) < 1; })()",
                "Math.abs(document.querySelector('footer').getBoundingClientRect().bottom - innerHeight) < 1 || document.documentElement.scrollHeight > innerHeight",
                "Math.abs(document.querySelector('aside').getBoundingClientRect().width - 252) < 0.5",
                "getComputedStyle(document.querySelector('main')).minWidth === '0px'",
                "(() => { const s = [...document.querySelectorAll('.session')].map(e => e.getBoundingClientRect()); return s.length === 4 && s.every(a => s.filter(b => Math.round(b.top) === Math.round(a.top)).every(b => Math.round(b.height) === Math.round(a.height))); })()",
                "(() => { const r = [...document.querySelectorAll('.session')].filter((e, i, a) => Math.round(e.getBoundingClientRect().top) === Math.round(a[0].getBoundingClientRect().top)).map(e => Math.round(e.querySelector('a').getBoundingClientRect().bottom)); return r.length >= 2 && r.every(x => x === r[0]); })()",
                "getComputedStyle(document.querySelector('.session .top')).alignItems === 'baseline'",
                {"js": "document.documentElement.scrollWidth <= innerWidth", "at": "mobile"},
                {"js": "document.documentElement.scrollWidth <= innerWidth", "at": "tablet"},
            ],
            responsive=True,
        ),
    ),
)

MODULE = MOD(
    "Flexbox Layout",
    "One-dimensional layout with Flexbox: containers and axes, alignment and distribution, flexible sizing and complete page structures.",
    [L1, L2, L3], PRACTICE, ASSESS,
)
