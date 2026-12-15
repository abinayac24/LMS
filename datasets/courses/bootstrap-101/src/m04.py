"""BST-101 Module 4: Spacing, Sizing and Display Utilities."""

from h import A, C, L, MOD, Q, page

BS = "https://getbootstrap.com/docs/5.3/"


def P(title, body):
    """A complete Bootstrap page (CDN CSS in the head, bundle script before </body>)."""
    return page(title, body, bs=True)


L1 = L(
    "Margin and Padding Utilities: the Bootstrap Spacing Scale",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- read and write Bootstrap spacing classes such as `mt-3`, `px-4`, `mx-auto` and `p-md-5`,
- explain the six-step spacing scale and how it relates to the `rem` unit,
- choose between margin, padding and `gap` for a given layout problem,
- make spacing change at breakpoints without writing any CSS of your own.

*Optional background:* if you have taken HTML-101 and CSS-101 you already know the box model, which is exactly what these classes set. If not, the recap below is all you need.

## Utilities are small, single-purpose classes

In the earlier modules you used components (`.card`, `.navbar`) and the grid (`.row`, `.col-md-6`). Bootstrap also ships hundreds of **utility classes**. Each one does a single job, for example `.text-center` sets `text-align: center` and `.fw-bold` sets `font-weight: 700`. They let you adjust a component without opening a stylesheet. Because they are written with `!important`, a utility reliably wins over the component's own rule, which is why you can put `.p-0` on a card body and be sure the padding really disappears.

Spacing utilities are the ones you will type most often. Every web page is mostly white space, and good spacing is what makes an interface look professional instead of crowded.

## The box model in one minute

Every element is a rectangle with four layers: the **content**, **padding** (space inside the border), the **border**, and **margin** (space outside, between this element and its neighbours). Padding takes the element's own background colour; margin is always transparent. Bootstrap's spacing utilities set `margin` and `padding` only. Bootstrap also turns on `box-sizing: border-box` for every element, so adding padding never makes an element wider than the width you gave it.

## Reading a spacing class

The pattern is `{property}{sides}-{size}`, and with breakpoints `{property}{sides}-{breakpoint}-{size}`.

| Part | Values | Meaning |
|---|---|---|
| property | `m` or `p` | margin or padding |
| sides | `t` `b` `s` `e` `x` `y` or nothing | top, bottom, start (left in left-to-right text), end (right), horizontal pair, vertical pair, all four sides |
| size | `0` `1` `2` `3` `4` `5` `auto` | an entry of the spacing scale |
| breakpoint | `sm` `md` `lg` `xl` `xxl` | the class applies from this viewport width upward |

Examples: `mt-3` is margin-top of size 3; `px-4` is padding on the left and right; `my-0` removes top and bottom margin; `p-5` is padding on every side; `ms-auto` pushes an element away from its start neighbour by using an automatic margin.

Note the words **start** and **end**. Bootstrap 5 replaced `left` and `right` with logical names so a page in Arabic or Hebrew (right-to-left) mirrors correctly when you load the RTL build. Use `ms-*`/`me-*`, never invent `ml-*`/`mr-*`: those were Bootstrap 4 names and do nothing in version 5.

## The spacing scale

The default scale is built from one variable, `$spacer`, which is `1rem` (16 pixels in a normal browser):

| Size | Value | At a 16 px root |
|---|---|---|
| `0` | `0` | 0 |
| `1` | `$spacer * .25` | 4 px |
| `2` | `$spacer * .5` | 8 px |
| `3` | `$spacer` | 16 px |
| `4` | `$spacer * 1.5` | 24 px |
| `5` | `$spacer * 3` | 48 px |

Because the values are in `rem`, they grow if a visitor enlarges the browser's default text size, so the layout stays comfortable for people who need bigger text. A limited scale is a feature: instead of choosing between 13, 14 and 15 pixels you pick 2 or 3, and the whole site keeps a consistent rhythm. Two further values exist: `auto` (margin only) and negative margins (`mt-n1` and friends exist only when enabled through Sass; they are off in the compiled CSS you load from the CDN, so do not rely on them there).

## Auto margins and centering

`mx-auto` sets both horizontal margins to `auto`. On a block element that has a width smaller than its container, the browser splits the leftover space evenly, which centres it. This is how `.container` centres itself. Inside a flex container (`.d-flex`) an auto margin absorbs all free space on its side, so `ms-auto` pushes an item to the far end: the standard way to put a "Log in" button at the right of a toolbar.

## Margin or padding?

- Use **padding** when the space belongs to the element: it should show the background or be clickable, such as the inside of a button, card or alert.
- Use **margin** to separate an element from its neighbours, such as the gap below a heading.
- Margins between vertically stacked block elements **collapse**: a `mb-4` above a `mt-3` gives 24 px, not 40 px. Padding and flex/grid gaps never collapse.
- Prefer **gap utilities** (`gap-3`, `row-gap-2`, `column-gap-4`) on `d-flex` and `d-grid` containers to space children evenly. You write the spacing once on the parent instead of putting `me-3` on every child except the last.

Bootstrap's `.vstack` and `.hstack` helpers combine flex with gap: `<div class="vstack gap-3">` stacks children vertically with a 16 px gap and no margin classes at all.

## Responsive spacing

Adding a breakpoint makes the rule start at that width, following the mobile-first principle from the grid module: the unprefixed class is the smallest-screen value and bigger screens override it. `p-2 p-md-5` means 8 px padding on phones and 48 px padding from 768 px upward. Use it to save room on small screens and give content air on large ones.

## Step-by-step demonstration

1. Create `spacing.html` from the first example below.
2. Open the developer tools, select the card and look at the *Computed* tab. The box-model diagram shows the 24 px padding and the 16 px bottom margin that came from `p-4` and `mb-3`.
3. Change `p-4` to `p-5` and watch the padding double.
4. Resize the window across 768 px with the second example open and watch `p-2 p-md-5` switch.
5. Remove `gap-3` from the third example, then try `gap-5`. Notice that you only edit one class on the parent.

## Real-world connection

A hospital appointment screen has a list of appointment cards: each card has inner padding, a consistent gap to the next card, and a footer with a "Reschedule" button pushed to the right. Developers on such a team do not write custom CSS for each of those; they apply `p-3`, `mb-3` or `gap-3` and `ms-auto`, and design reviewers talk about "spacing 3" and "spacing 4" as shared vocabulary between designers and code.

## Key takeaways

- Pattern: `{m|p}{t|b|s|e|x|y}-{0-5|auto}` and `-{breakpoint}-` for responsive variants.
- The scale is 0, 4, 8, 16, 24 and 48 px (in `rem`), based on `$spacer`.
- Use `mx-auto` to centre a fixed-width block and `ms-auto` to push a flex item to the end.
- Prefer `gap-*` on the parent over margins on every child.
""",
    code=[
        C(
            "Appointment card spacing",
            P("Appointment spacing",
              """<main class="container py-4">
  <div id="card" class="border rounded bg-light p-4 mb-3">
    <h1 class="h4 mb-2">Dr. Meera Iyer</h1>
    <p id="slot" class="mb-0">Tuesday, 10:30 am. General check-up.</p>
  </div>
  <div id="note" class="border rounded bg-white px-3 py-2">Please arrive ten minutes early.</div>
</main>"""),
            "A grey rounded box with generous inner space holds the doctor's name and the slot. Below it, with a visible gap, is a white box with less padding and wider side padding than top and bottom padding.",
            "`p-4` gives 24 px on every side, `mb-3` leaves 16 px before the next box, and `px-3 py-2` gives different horizontal (16 px) and vertical (8 px) padding. `mb-0` removes the paragraph's default bottom margin so it does not add extra space at the bottom of the card.",
            expect=[
                "getComputedStyle(document.querySelector('#card')).padding === '24px'",
                "getComputedStyle(document.querySelector('#card')).marginBottom === '16px'",
                "getComputedStyle(document.querySelector('#note')).paddingLeft === '16px'",
                "getComputedStyle(document.querySelector('#note')).paddingTop === '8px'",
                "getComputedStyle(document.querySelector('#slot')).marginBottom === '0px'",
                "document.querySelector('#note').getBoundingClientRect().top - document.querySelector('#card').getBoundingClientRect().bottom === 16",
            ],
            responsive=True,
        ),
        C(
            "Spacing that changes at a breakpoint",
            P("Responsive padding",
              """<main class="container py-3">
  <section id="panel" class="bg-primary-subtle border border-primary-subtle rounded p-2 p-md-5">
    <h1 class="h4">Library opening hours</h1>
    <p class="mb-0">Monday to Saturday, 8 am to 8 pm. Closed on public holidays.</p>
  </section>
</main>"""),
            "On a phone the blue panel has a thin inner margin; on a tablet or desktop the same panel has noticeably more space around its text.",
            "The unprefixed `p-2` (8 px) is the mobile value. `p-md-5` takes over from 768 px upward with 48 px. Nothing in the markup changes: Bootstrap's media queries do the switching.",
            expect=[
                {"js": "getComputedStyle(document.querySelector('#panel')).paddingTop === '8px'", "at": "mobile"},
                {"js": "getComputedStyle(document.querySelector('#panel')).paddingTop === '48px'", "at": "tablet"},
                {"js": "getComputedStyle(document.querySelector('#panel')).paddingLeft === '48px'", "at": "desktop"},
            ],
            responsive=True,
        ),
        C(
            "Gap, vstack and auto margins in a toolbar",
            P("Toolbar spacing",
              """<main class="container py-4">
  <div id="bar" class="d-flex align-items-center gap-3 border rounded p-3 mb-4">
    <strong>Class 10-B</strong>
    <span class="text-secondary">32 students</span>
    <button id="join" type="button" class="btn btn-primary ms-auto">Open register</button>
  </div>
  <div id="stack" class="vstack gap-2">
    <div class="p-2 border rounded">Attendance</div>
    <div class="p-2 border rounded">Homework</div>
    <div class="p-2 border rounded">Timetable</div>
  </div>
  <div id="centred" class="w-50 mx-auto mt-4 p-3 text-center border rounded">Centred notice</div>
</main>"""),
            "A bordered toolbar holds the class name and a student count close together; the blue button sits at the far right. Below it three bordered rows are stacked with equal small gaps, and a half-width notice is centred under them.",
            "`gap-3` spaces the flex children, `ms-auto` pushes the button to the end, `vstack gap-2` stacks vertically with 8 px between rows, and `w-50 mx-auto` centres a block that is narrower than its parent.",
            expect=[
                "getComputedStyle(document.querySelector('#bar')).columnGap === '16px'",
                "const b = document.querySelector('#join').getBoundingClientRect(), p = document.querySelector('#bar').getBoundingClientRect(); return Math.abs(p.right - 17 - b.right) <= 1;",
                "getComputedStyle(document.querySelector('#stack')).rowGap === '8px'",
                "getComputedStyle(document.querySelector('#stack')).flexDirection === 'column'",
                "const e = document.querySelector('#centred').getBoundingClientRect(), p = document.querySelector('main').getBoundingClientRect(); return Math.abs((e.left - p.left) - (p.right - e.right)) <= 1 && e.width < p.width;",
            ],
            responsive=True,
        ),
    ],
    after=r"""
## Common mistakes

- **Using Bootstrap 4 names.** `ml-3` and `mr-3` no longer exist; write `ms-3` and `me-3`.
- **Expecting `mx-auto` to centre an element that fills its parent.** Auto margins only have free space to share when the element is narrower than its container; add a width such as `w-50` or `mw-100`.
- **Stacking margins everywhere.** Putting `mb-3` on every child leaves a stray gap after the last one; use `gap-3` on a flex or grid parent, or `vstack`.
- **Forgetting that breakpoints are minimums.** `p-md-5` does not mean "only on medium screens": it applies at `md` and every larger size.
- **Fighting margin collapse.** If two vertical margins seem to merge, that is normal browser behaviour; use padding or a gap if you need the spaces to add.

## Check your understanding

1. What are the computed pixel values of `p-2`, `p-3` and `p-5` at a 16 px root font size?
2. How would you give a heading 48 px of space above it on desktop but none on phones?
3. Why is `gap-3` on a flex parent usually better than `me-3` on each child?
""",
    links=[(BS + "utilities/spacing/", "Spacing utilities (Bootstrap documentation)"),
           (BS + "helpers/stacks/", "Stacks helpers (Bootstrap documentation)")],
)

L2 = L(
    "Width, Height, Overflow and Positioning Helpers",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- size elements with the percentage, viewport and `auto` width and height utilities,
- keep images and SVGs inside their container with `mw-100` and `h-auto`,
- keep video-like boxes in proportion with the `ratio` helper,
- control long content with the overflow utilities and `text-truncate`,
- place small overlays (a notification badge) and a sticky header with the position utilities.

*Optional background:* these utilities map directly to the CSS properties `width`, `height`, `max-width`, `overflow`, `position`, `top`, `left` and `transform` from CSS-101.

## Width and height utilities

Bootstrap does not give you a class for every pixel value. It offers a short list of sensible sizes:

| Class family | Result |
|---|---|
| `w-25`, `w-50`, `w-75`, `w-100`, `w-auto` | `width` of 25%, 50%, 75%, 100% of the **parent**, or `auto` |
| `h-25`, `h-50`, `h-75`, `h-100`, `h-auto` | the same for `height` (a percentage height needs a parent with an explicit height) |
| `mw-100`, `mh-100` | `max-width: 100%` / `max-height: 100%` |
| `vw-100`, `vh-100` | `100vw` / `100vh`: relative to the **viewport**, not the parent |
| `min-vw-100`, `min-vh-100` | `min-width` / `min-height` of the viewport size |

Two practical points follow. First, percentage widths only make sense relative to a parent that has a definite width, which is true of nearly everything inside a `.container`. Second, percentage **heights** work only if the parent's height is not simply "as tall as its content". That is why `h-100` seems to do nothing in a plain `<div>` but works inside a card of fixed height, a flex column or a `min-vh-100` wrapper.

The pair that matters most for responsive pages is **`mw-100 h-auto`**. An image or SVG with fixed `width` and `height` attributes will overflow a phone screen. With `max-width: 100%` it can never be wider than its container, and `height: auto` lets it shrink in proportion. (Bootstrap already applies this to images that have the `.img-fluid` class, which is the same thing as a single named class.)

`min-vh-100` is the classic full-height page shell: a login screen, a dashboard with a footer pinned to the bottom, or a hero section. Use `min-vh-100` rather than `vh-100` when the content might be taller than the screen, so the page can still grow and scroll.

## The ratio helper

Embedded videos, maps and thumbnails need a fixed shape that scales with the width. The wrapper `.ratio` plus a modifier such as `.ratio-16x9`, `.ratio-4x3`, `.ratio-21x9` or `.ratio-1x1` reserves the correct height automatically and stretches its single child to fill it. You do not compute any percentages. It is far more reliable than setting a height in pixels, which breaks as soon as the width changes. The browser reserves the space before the content loads, so the page does not jump.

## Overflow

When content is bigger than its box, the `overflow` utilities decide what happens:

- `overflow-auto` shows scroll bars only when needed (the right default for a long list inside a card),
- `overflow-hidden` clips the extra content (useful for rounded images and for containing floats),
- `overflow-visible` lets content spill out, and `overflow-scroll` always shows scroll bars.
- `overflow-x-auto` and `overflow-y-auto` control one axis. Wide data tables are wrapped in `overflow-x-auto` (or `.table-responsive`) so they scroll sideways **inside** the box instead of making the whole page scroll.

A box only scrolls if its height is limited, so you usually combine it with a height or a style such as `max-height`. Bootstrap deliberately gives no `max-height` utilities beyond `mh-100`; for a specific number, an inline style or your own class is the correct tool.

For single lines of text, **`text-truncate`** cuts the text with an ellipsis (`...`) when it does not fit. It sets `overflow: hidden`, `text-overflow: ellipsis` and `white-space: nowrap`, and it needs an element with a limited width such as a block inside a flex item with `min-width: 0`. A truncated title should carry a `title` attribute or be repeated elsewhere, because the hidden words are lost to sighted users.

## Position utilities

Position classes are `position-static`, `position-relative`, `position-absolute`, `position-fixed` and `position-sticky`, with placement helpers `top-0`, `top-50`, `top-100`, `bottom-*`, `start-*` and `end-*` (values 0, 50, 100%) and `translate-middle` (moves the element back by half of its own size on both axes), `translate-middle-x` and `translate-middle-y`.

The most common pattern is the **notification badge**: make the button `position-relative`, then place a `position-absolute top-0 start-100 translate-middle` badge inside. The badge's reference point is the button's top-right corner, and `translate-middle` centres the badge's own middle on that corner. The second common pattern is **`sticky-top`** (and `fixed-top`/`fixed-bottom`): a header that stays at the top while the page scrolls. `sticky-top` keeps its space in the layout; `fixed-top` removes it from the layout, so the content underneath slides under it and needs top padding.

Remember `z-index`: stacked elements may need a `z-1`/`z-2`/`z-3` helper, otherwise a later element can cover a sticky bar or dropdown.

## Step-by-step demonstration

1. Open the first example. The container is exactly 400 px wide; confirm in the inspector that the `w-50` bar is 200 px.
2. Make the SVG wider than its parent by editing its `width="800"`: because of `mw-100` it still fits. Remove `mw-100` and the page scrolls horizontally.
3. In the second example change `ratio-16x9` to `ratio-4x3` and watch the poster get taller without any pixel value.
4. Add more list items to the scrolling feed to prove that the box scrolls instead of growing.
5. In the third example scroll the page: the header stays pinned because of `sticky-top`.

## Real-world connection

A school-portal inbox uses all of these at once: the message list is a fixed-height box with `overflow-auto`, subjects are `text-truncate`, an unread-count badge is positioned on the "Inbox" button, the top bar is `sticky-top`, and the video lessons in the sidebar sit in `ratio-16x9` wrappers so they do not distort on a phone.

## Key takeaways

- `w-*` and `h-*` use percentages of the parent; `vw-*`/`vh-*` use the viewport; a percentage height needs a parent with a definite height.
- `mw-100 h-auto` (or `.img-fluid`) is what makes pictures responsive; `min-vh-100` makes a full-height shell.
- `.ratio` + `.ratio-16x9` keeps a box proportional without calculations.
- Use `overflow-auto` and `text-truncate` to control long content; use `position-relative` + `position-absolute` + `translate-middle` for badges and `sticky-top` for pinned bars.
""",
    code=[
        C(
            "Percentage widths, mw-100 and h-100",
            P("Sizing utilities",
              """<main class="container py-4">
  <div id="wrap" class="border p-0" style="width:400px">
    <div id="b25" class="bg-primary text-white w-25">25%</div>
    <div id="b50" class="bg-success text-white w-50">50%</div>
    <div id="b75" class="bg-danger text-white w-75">75%</div>
    <div id="b100" class="bg-dark text-white w-100">100%</div>
  </div>
  <div id="holder" class="border mt-3" style="width:400px">
    <svg id="wide" class="mw-100 h-auto" width="800" height="200" viewBox="0 0 800 200" role="img" aria-label="Attendance chart placeholder">
      <rect width="800" height="200" fill="#0d6efd"></rect>
    </svg>
  </div>
  <div id="tall" class="border mt-3 d-flex" style="height:200px">
    <div id="fill" class="bg-warning-subtle h-100 w-25">Full height</div>
  </div>
</main>"""),
            "Four coloured bars of increasing length (a quarter, half, three quarters and the whole width of a 400 px box). Below, a wide blue graphic that shrinks to fit the same box, and a pale yellow panel that fills the full height of a 200 px box.",
            "`w-25` ... `w-100` are percentages of the parent's width (400 px). The SVG is declared 800 px wide but `mw-100` caps it at its container. `h-100` works here because the parent has a fixed height.",
            expect=[
                "document.querySelector('#b25').offsetWidth === 100",
                "document.querySelector('#b50').offsetWidth === 200",
                "document.querySelector('#b75').offsetWidth === 300",
                "document.querySelector('#b100').offsetWidth === 400",
                "Math.round(document.querySelector('#wide').getBoundingClientRect().width) === 398",
                "getComputedStyle(document.querySelector('#wide')).maxWidth === '100%'",
                "document.querySelector('#fill').offsetHeight === 198",
            ],
            responsive=True,
        ),
        C(
            "Ratio box, scrolling list and truncated title",
            P("Ratio and overflow",
              """<main class="container py-4">
  <div id="video" class="ratio ratio-16x9 mb-3" style="max-width:320px">
    <div class="bg-dark text-white d-flex align-items-center justify-content-center">Lesson video placeholder</div>
  </div>
  <div id="feed" class="overflow-auto border rounded p-2 mb-3" style="max-height:120px">
    <ul class="list-unstyled mb-0">
      <li>08:00 Assembly</li><li>09:00 Mathematics</li><li>10:00 Break</li>
      <li>10:30 Physics</li><li>11:30 English</li><li>12:30 Lunch</li><li>13:15 Chemistry</li>
    </ul>
  </div>
  <div id="title" class="text-truncate border p-2" style="max-width:220px" title="Annual inter-school science exhibition and robotics showcase">Annual inter-school science exhibition and robotics showcase</div>
</main>"""),
            "A dark 16:9 box with centred text, a short bordered list that scrolls internally when it is longer than its box, and a one-line title that ends in an ellipsis because it does not fit.",
            "`.ratio-16x9` derives the height (180 px for a 320 px width) from the width. `overflow-auto` with a `max-height` turns the list into a scroll area, and `text-truncate` clips the long title with an ellipsis. The `title` attribute keeps the full text available on hover.",
            expect=[
                "Math.abs(document.querySelector('#video').offsetHeight - 180) <= 1",
                "document.querySelector('#video').offsetWidth === 320",
                "getComputedStyle(document.querySelector('#feed')).overflowY === 'auto'",
                "document.querySelector('#feed').scrollHeight > document.querySelector('#feed').clientHeight",
                "document.querySelector('#feed').offsetHeight <= 120",
                "getComputedStyle(document.querySelector('#title')).textOverflow === 'ellipsis'",
                "document.querySelector('#title').scrollWidth > document.querySelector('#title').clientWidth",
            ],
            responsive=True,
        ),
        C(
            "Notification badge and sticky header",
            P("Position utilities",
              """<header id="top" class="sticky-top bg-white border-bottom py-2">
  <div class="container d-flex align-items-center">
    <span class="fw-bold">School Portal</span>
    <button id="inbox" type="button" class="btn btn-outline-primary position-relative ms-auto">
      Inbox
      <span id="count" class="position-absolute top-0 start-100 translate-middle badge rounded-pill bg-danger">3<span class="visually-hidden"> unread messages</span></span>
    </button>
  </div>
</header>
<main class="container py-4">
  <h1 class="h3">Notices</h1>
  <p>Scroll down: the header stays visible.</p>
  <div style="height:1600px" class="border-start ps-3">Long page content</div>
</main>"""),
            "A white bar at the top shows \"School Portal\" and an outlined Inbox button with a small red round counter sitting on its top-right corner. When you scroll the page the bar stays fixed at the top of the window.",
            "The button is `position-relative`, so the absolutely positioned counter measures from the button's corner; `translate-middle` centres the counter on that corner. `sticky-top` keeps the header at the top while the page scrolls. The nested `visually-hidden` text gives screen-reader users the meaning of the number.",
            expect=[
                "getComputedStyle(document.querySelector('#inbox')).position === 'relative'",
                "getComputedStyle(document.querySelector('#count')).position === 'absolute'",
                "const b = document.querySelector('#inbox').getBoundingClientRect(), c = document.querySelector('#count').getBoundingClientRect(); return Math.abs((c.left + c.width / 2) - b.right) <= 3 && Math.abs((c.top + c.height / 2) - b.top) <= 3;",
                "window.scrollTo(0, 600); await new Promise(r => setTimeout(r, 300)); return Math.abs(document.querySelector('#top').getBoundingClientRect().top) < 1 && window.scrollY > 0;",
                "getComputedStyle(document.querySelector('#top')).position === 'sticky'",
            ],
        ),
    ],
    after=r"""
## Common mistakes

- **`h-100` that does nothing.** A percentage height needs a parent with a known height. Give the parent a height, make it a flex or grid container, or use `min-vh-100`/`vh-100` at the page level.
- **`vw-100` causing a horizontal scrollbar.** `100vw` includes the width of the vertical scrollbar, so a `vw-100` element can be wider than the visible page. Prefer `w-100`.
- **Using fixed pixel widths on images.** A `width="800"` image breaks a 375 px phone; add `mw-100 h-auto` (or `.img-fluid`).
- **Truncating without a limited width.** `text-truncate` has no visible effect on an element that can grow as wide as it likes.
- **Forgetting `position-relative` on the parent of an absolute badge.** Without it the badge is positioned against the page, not the button.

## Check your understanding

1. Why does `w-50` inside a 600 px container give 300 px but `vw-50` does not?
2. When would you choose `overflow-x-auto` instead of `overflow-auto`?
3. What is the difference between `sticky-top` and `fixed-top` for the content that follows the bar?
""",
    links=[(BS + "utilities/sizing/", "Sizing utilities (Bootstrap documentation)"),
           (BS + "helpers/ratio/", "Ratios helper (Bootstrap documentation)"),
           (BS + "utilities/position/", "Position utilities (Bootstrap documentation)")],
)

L3 = L(
    "Display, Flex Alignment and Responsive Visibility Utilities",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- switch the `display` of an element at any breakpoint with `d-*` classes,
- show and hide content responsively, and know when `invisible` or `visually-hidden` is the better choice,
- build a one-dimensional layout with `d-flex`, direction, `justify-content-*`, `align-items-*`, `flex-wrap` and `order-*`,
- combine these utilities into a header that stacks on phones and spreads out on larger screens.

*Optional background:* these are the `display`, `visibility` and flexbox properties from CSS-101. If flexbox is new to you, the demonstration below shows every idea in action.

## The display utilities

`d-{value}` sets `display`. The values you will use are `d-none`, `d-block`, `d-inline`, `d-inline-block`, `d-flex`, `d-inline-flex`, `d-grid` and `d-table`. Every one of them accepts a breakpoint infix: `d-md-flex` means "display flex from 768 px upward".

The **responsive visibility recipe** follows from one rule: *a utility without a breakpoint is the smallest-screen value, and a prefixed one overrides it from its breakpoint up*. To show something only from `md` up, hide it by default and show it at `md`: `d-none d-md-block`. To show it only below `md`, display it by default and hide it at `md`: `d-md-none`. To show it only on `md` screens (between 768 and 991 px): `d-none d-md-block d-lg-none`. The tables in the official documentation list these combinations; once you see the pattern you do not need to look them up.

| Goal | Classes |
|---|---|
| hidden on all sizes | `d-none` |
| visible on all sizes | `d-block` |
| hidden only on `xs` and `sm` | `d-none d-md-block` |
| hidden only on `md` and up | `d-md-none` |
| visible only on `md` | `d-none d-md-block d-lg-none` |
| not in a printed page | `d-print-none` |
| only in a printed page | `d-none d-print-block` |

`d-none` removes the element from the layout and from the accessibility tree: screen readers will not announce it and it cannot be focused. That is perfect for a mobile-only menu button that is irrelevant on desktop, but it is a poor choice for content that blind users also need. Avoid duplicating a long article in two versions (one for phones, one for desktop); screen readers would read it only once, but the page weight doubles and the two copies drift apart. Prefer one responsive element.

## Three ways to hide, three different results

| Class | Takes space? | Visible to eyes? | Read by screen readers? |
|---|---|---|---|
| `d-none` | no | no | no |
| `invisible` (`visibility: hidden`) | **yes** | no | no |
| `visually-hidden` | no (it is clipped to a 1 px box) | no | **yes** |

`visually-hidden` is the accessibility workhorse. It hides text visually but keeps it in the page for assistive technology: the "3 unread messages" text after a badge, a label for an icon-only button, or a heading that names a region. `visually-hidden-focusable` is the same, but the element appears when it receives keyboard focus: the standard "Skip to main content" link.

## Flexbox through utilities

Put `d-flex` on a parent and its children become flex items arranged in a row. The family of helpers:

- direction: `flex-row`, `flex-column` (also `-reverse`), responsive as `flex-md-row`,
- main-axis spacing: `justify-content-start | center | end | between | around | evenly`,
- cross-axis alignment: `align-items-start | center | end | stretch | baseline`,
- wrapping: `flex-wrap`, `flex-nowrap`,
- growing/shrinking: `flex-grow-1`, `flex-shrink-0`, `flex-fill` (grow and share equally),
- ordering: `order-0` ... `order-5`, `order-first`, `order-last`, responsive as `order-md-last`,
- spacing: `gap-*` from the previous lesson.

The classic recipe for a header is `d-flex flex-column flex-md-row justify-content-between align-items-md-center gap-2`. On a phone the title and the actions stack; from 768 px upward they sit on one line with the actions pushed to the end and vertically centred. It is the same behaviour you would write with a media query in CSS, but expressed in the markup.

`order-*` changes the **visual** order only. The source order, which is what screen readers and keyboard users follow, does not change. Use it sparingly and keep the DOM in a logical order: moving a "Pay now" button visually before the form it belongs to creates a confusing tab sequence.

## Step-by-step demonstration

1. Open the first example and drag the window narrower than 768 px. The side note disappears and a short summary line appears instead.
2. Turn on the Elements panel and see that hidden items have `display: none`: they are in the DOM but not rendered.
3. In the second example, change `flex-md-row` to `flex-lg-row` and note that the break moves to 992 px.
4. In the third example, compare the three hidden boxes: `invisible` keeps its blank space, `d-none` closes it, and the `visually-hidden` text is invisible but still present in the page text.
5. Press the Tab key at the top of the third example: the skip link appears when it receives focus.

## Real-world connection

A shop's product page shows a full filter sidebar on desktops, hides it behind a button on phones (`d-none d-lg-block` plus `d-lg-none` button), lays out the price and "Add to basket" button with `d-flex justify-content-between align-items-center`, and prints without any navigation thanks to `d-print-none`. All of it is expressed with the classes in this lesson.

## Key takeaways

- `d-{breakpoint}-{value}` changes display from that breakpoint upward; hide-by-default plus show-at-breakpoint is the recipe.
- `d-none` removes, `invisible` keeps space, `visually-hidden` keeps the text for screen readers.
- `d-flex` + direction + `justify-content-*` + `align-items-*` + `gap-*` cover most one-dimensional layouts.
- `order-*` changes only the visual order; keep the document order logical.
""",
    code=[
        C(
            "Show and hide at breakpoints",
            P("Responsive visibility",
              """<main class="container py-4">
  <h1 class="h3">Open day schedule</h1>
  <p id="mobile" class="d-md-none alert alert-info">Tap an item to see the full programme.</p>
  <aside id="desktop" class="d-none d-md-block alert alert-secondary">Programme summary: talks in the hall, labs on the first floor, lunch at noon.</aside>
  <aside id="tabletOnly" class="d-none d-md-block d-lg-none alert alert-warning">Tablet layout: two columns.</aside>
  <p id="print" class="d-print-none">Use the print button for a clean copy.</p>
</main>"""),
            "On a phone you see a blue tip and not the grey programme summary. On a tablet you see the grey summary and a yellow tablet-only notice. On a desktop only the grey summary is shown (the tip and the tablet notice are gone).",
            "`d-md-none` hides from 768 px up; `d-none d-md-block` shows from 768 px up; `d-none d-md-block d-lg-none` shows only between 768 and 991 px.",
            expect=[
                {"js": "getComputedStyle(document.querySelector('#mobile')).display === 'block' && getComputedStyle(document.querySelector('#desktop')).display === 'none'", "at": "mobile"},
                {"js": "getComputedStyle(document.querySelector('#mobile')).display === 'none' && getComputedStyle(document.querySelector('#desktop')).display === 'block' && getComputedStyle(document.querySelector('#tabletOnly')).display === 'block'", "at": "tablet"},
                "getComputedStyle(document.querySelector('#tabletOnly')).display === 'none' && getComputedStyle(document.querySelector('#desktop')).display === 'block'",
                "document.querySelector('#print').classList.contains('d-print-none')",
            ],
            responsive=True,
        ),
        C(
            "A header that stacks and spreads",
            P("Flex header",
              """<header id="head" class="container d-flex flex-column flex-md-row justify-content-md-between align-items-md-center gap-2 py-3">
  <div id="titleBox" class="order-2 order-md-1">
    <h1 class="h4 mb-0">Clinic Reception</h1>
    <small class="text-secondary">Wednesday queue</small>
  </div>
  <div id="actions" class="order-1 order-md-2 d-flex flex-wrap gap-2">
    <button type="button" class="btn btn-primary">New patient</button>
    <button type="button" class="btn btn-outline-secondary">Print list</button>
  </div>
</header>"""),
            "On a phone the two buttons appear first, above the title, stacked as a column of blocks. On a tablet or desktop the title is at the left and the two buttons are at the right, on the same line and vertically centred.",
            "`flex-column` (default) becomes `flex-md-row` at 768 px, `justify-content-md-between` pushes the two groups apart and `align-items-md-center` centres them vertically. `order-1`/`order-2` places the buttons first on phones and `order-md-1/2` restores the natural order on larger screens.",
            expect=[
                {"js": "getComputedStyle(document.querySelector('#head')).flexDirection === 'column'", "at": "mobile"},
                {"js": "document.querySelector('#actions').getBoundingClientRect().top < document.querySelector('#titleBox').getBoundingClientRect().top", "at": "mobile"},
                {"js": "getComputedStyle(document.querySelector('#head')).flexDirection === 'row'", "at": "tablet"},
                "getComputedStyle(document.querySelector('#head')).justifyContent === 'space-between'",
                "document.querySelector('#titleBox').getBoundingClientRect().left < document.querySelector('#actions').getBoundingClientRect().left",
                "const t = document.querySelector('#titleBox').getBoundingClientRect(), a = document.querySelector('#actions').getBoundingClientRect(); return Math.abs((t.top + t.height / 2) - (a.top + a.height / 2)) <= 1;",
            ],
            responsive=True,
        ),
        C(
            "invisible, d-none, visually-hidden and a skip link",
            P("Hiding techniques",
              """<a id="skip" class="visually-hidden-focusable" href="#content">Skip to main content</a>
<main id="content" class="container py-4">
  <h1 class="h4">Hiding techniques</h1>
  <p id="first">First paragraph.</p>
  <p id="inv" class="invisible">This paragraph is invisible but keeps its space.</p>
  <p id="gone" class="d-none">This paragraph is removed from the layout.</p>
  <p id="last">Last paragraph.</p>
  <button type="button" class="btn btn-outline-primary" aria-label="Search courses">
    <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><circle cx="7" cy="7" r="5" fill="none" stroke="currentColor" stroke-width="2"></circle><path d="M11 11l4 4" stroke="currentColor" stroke-width="2"></path></svg>
    <span id="sr" class="visually-hidden">Search courses</span>
  </button>
</main>"""),
            "The page has a heading, a first paragraph, then a blank gap where the invisible paragraph is, then the last paragraph. The d-none paragraph leaves no gap. An icon-only search button shows just a magnifier; its text is available to screen readers. The skip link is hidden until you press Tab, when it appears at the top.",
            "`invisible` keeps the paragraph's height, `d-none` collapses it, and `visually-hidden` clips the button text to one pixel while leaving it in the document. `visually-hidden-focusable` reveals the skip link on focus.",
            expect=[
                "getComputedStyle(document.querySelector('#inv')).visibility === 'hidden'",
                "document.querySelector('#inv').getBoundingClientRect().height > 10",
                "document.querySelector('#gone').getBoundingClientRect().height === 0",
                "const f = document.querySelector('#first').getBoundingClientRect(), l = document.querySelector('#last').getBoundingClientRect(); return l.top - f.bottom > 30;",
                "document.querySelector('#sr').getBoundingClientRect().width <= 1 && document.querySelector('#sr').textContent === 'Search courses'",
                "document.querySelector('#skip').getBoundingClientRect().width <= 1 && (document.querySelector('#skip').focus(), await new Promise(r => setTimeout(r, 200)), document.querySelector('#skip').getBoundingClientRect().width > 20)",
            ],
            responsive=True,
        ),
    ],
    after=r"""
## Common mistakes

- **Writing `d-sm-none` and expecting "only small screens".** It hides from 576 px upward. For a range, combine `d-none d-sm-block d-md-none`.
- **Hiding essential content with `d-none` on phones.** Mobile users need the same information; reorganise it (collapse, stack) instead of deleting it.
- **Using `invisible` to remove an item.** It still occupies space and creates a gap.
- **Using `order-*` to fix a bad source order.** Keyboard and screen-reader order follow the HTML, not the visual order.
- **Putting `justify-content-between` on a block element.** It only has effect on a flex (or grid) container: add `d-flex` first.

## Check your understanding

1. Which classes make an element visible only below 992 px?
2. Why does a screen reader read a `visually-hidden` label but skip a `d-none` one?
3. What does `flex-column flex-md-row` produce at 500 px and at 900 px?
""",
    links=[(BS + "utilities/display/", "Display property (Bootstrap documentation)"),
           (BS + "utilities/flex/", "Flex utilities (Bootstrap documentation)"),
           (BS + "helpers/visually-hidden/", "Visually hidden helper (Bootstrap documentation)")],
)

MODULE = MOD("t","d",[L1,L2,L3],L3,L3)
