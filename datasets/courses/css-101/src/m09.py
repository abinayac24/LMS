"""CSS-101 Module 9: Responsive Web Design and Media Queries."""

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
    "Responsive Foundations: Viewport, Fluid Units and Mobile-First",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- explain why the viewport meta tag is required,
- use relative units (`%`, `rem`, `vw`, `ch`) and `max-width` for fluid layouts,
- apply the mobile-first approach,
- make images and media scale safely.

## The viewport meta tag

Without `<meta name="viewport" content="width=device-width, initial-scale=1">` phone browsers pretend to be about 980px wide and shrink the page. The tag makes the layout viewport match the device width. Never disable zoom (`user-scalable=no`): it harms accessibility.

## Fluid thinking

Responsive design (Ethan Marcotte's term) rests on three ideas: **fluid grids**, **flexible media** and **media queries**. Start with fluid habits:

- `max-width` instead of `width` for containers: `max-width: 70rem; margin-inline: auto;`.
- Use `rem` for type and spacing, `%`/`fr` for widths, `ch` for line length (`max-width: 65ch`).
- Make media flexible: `img, video { max-width: 100%; height: auto; }`.
- Avoid fixed pixel widths larger than the smallest screen.

## Fluid type with clamp()

`font-size: clamp(1.25rem, 1rem + 2vw, 2.5rem)` grows between a minimum and a maximum. Include a `rem` term so user zoom still works.

## Mobile-first

Write the base CSS for the smallest screen (one column, stacked), then enhance with `min-width` queries for larger screens. Benefits: simpler base code, less overriding, and phones download rules they need first. The opposite (desktop-first with `max-width` queries) is valid but usually needs more overrides.

## Step by step: a fluid page

1. Add the viewport meta tag.
2. Wrap content in `.container { max-width: 60rem; margin-inline: auto; padding-inline: 1rem; }`.
3. Make images fluid.
4. Use `clamp()` for the heading.
5. Resize the window: nothing should scroll horizontally.

## Key takeaways

- The viewport tag is mandatory; never disable zoom.
- Prefer `max-width`, relative units and flexible media.
- Start mobile-first and add `min-width` queries.
""",
    code=[
        C(
            "A fluid container, flexible image and clamp()",
            pg("Fluid", """  <div class="container">
    <h1 id="h">Fluid heading</h1>
    <img id="img" src="campus.png" width="800" height="500" alt="Illustration of a campus with buildings">
    <p id="p">Lines stay near 65 characters wide so they remain readable on every screen.</p>
  </div>""",
               """    body { margin: 0; font-family: system-ui, sans-serif; }
    .container { max-width: 50rem; margin-inline: auto; padding-inline: 1rem; }
    h1 { font-size: clamp(1.5rem, 1rem + 3vw, 3rem); }
    img { max-width: 100%; height: auto; display: block; }
    p { max-width: 65ch; }""", ),
            "A centred column that never exceeds 50rem. The image scales down with the screen; the heading grows between 1.5rem and 3rem as the window widens. On a phone nothing scrolls sideways.",
            "`height: auto` preserves the aspect ratio when `max-width: 100%` shrinks the image; the width/height attributes still let the browser reserve space and avoid layout shift.",
            assets=["campus.png"],
            expect=[
                "const i = document.getElementById('img').getBoundingClientRect(); return i.width <= document.documentElement.clientWidth && Math.abs(i.width / i.height - 1.6) < 0.02",
                "const f = parseFloat(getComputedStyle(document.getElementById('h')).fontSize); return f >= 24 && f <= 48",
                {"js": "return document.documentElement.scrollWidth <= innerWidth", "at": "mobile"},
                {"js": "return document.querySelector('.container').getBoundingClientRect().width <= 832", "at": "desktop"},
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Forgetting the viewport meta tag (the page appears tiny on phones).
- Using fixed `width: 1000px` containers.
- Disabling zoom, or using `vw` alone for font sizes.

## Check your understanding

1. Why combine `rem` with `vw` inside `clamp()`?
2. What is the advantage of mobile-first CSS?
""",
    links=[(MDN + "Learn_web_development/Core/CSS_layout/Responsive_design", "Responsive design (MDN Web Docs)"),
           (MDN + "Web/CSS/clamp", "clamp() (MDN Web Docs)")],
)

L2 = L(
    "Media Queries and Breakpoints",
    50,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- write media queries with `min-width`, `max-width` and ranges,
- choose breakpoints based on content, not devices,
- query user preferences (`prefers-color-scheme`, `prefers-reduced-motion`, `orientation`, `hover`, `print`),
- use container queries for component-level responsiveness.

## Syntax

```css
@media (min-width: 48rem) { ... }
@media (min-width: 40rem) and (max-width: 64rem) { ... }
@media (width >= 48rem) { ... }       /* range syntax */
@media (orientation: landscape) { ... }
@media print { ... }
```

Use `em`/`rem` in `min-width` queries so layouts respond when the user enlarges their default text size.

## Choosing breakpoints

Do not chase device models. Resize the page and add a breakpoint **where the design breaks** (lines too long, columns too cramped). Typical anchor points: about 40rem (640px), 48rem (768px) and 64rem (1024px), but your content decides.

## Preference queries

| Query | Purpose |
|---|---|
| `prefers-color-scheme: dark` | dark theme |
| `prefers-reduced-motion: reduce` | turn off non-essential animation |
| `(hover: hover)` | only add hover effects when a real hover exists |
| `(pointer: coarse)` | larger tap targets for touch |
| `print` | printable pages |

## Container queries

Media queries respond to the **viewport**; container queries respond to the **size of a component's container**, so the same card adapts in a wide main column and a narrow sidebar:

```css
.card-wrap { container-type: inline-size; }
@container (min-width: 30rem) { .card { display: flex; } }
```

They are supported by current evergreen browsers.

## Step by step: a three-stage navigation

1. Base: vertical list.
2. `min-width: 40rem`: horizontal list.
3. `min-width: 64rem`: add spacing and a search box.
4. Add `@media print` to hide the navigation.

## Key takeaways

- Choose breakpoints where content breaks; prefer `min-width` and `rem`.
- Respect user preferences with feature queries.
- Container queries make components independent of the viewport.
""",
    code=[
        C(
            "A mobile-first navigation with breakpoints",
            pg("Breakpoints", """  <header><nav aria-label="Main"><ul id="nav" class="nav"><li><a href="#h">Home</a></li><li><a href="#c">Courses</a></li><li><a href="#a">Admissions</a></li><li><a href="#x">Contact</a></li></ul></nav></header>
  <p id="note">Resize the window.</p>""",
               """    body { margin: 0; font-family: system-ui, sans-serif; }
    .nav { list-style: none; margin: 0; padding: 0; background: #0b3d91; }
    .nav a { display: block; padding: 12px 16px; color: #fff; text-decoration: none; }
    @media (min-width: 40rem) {
      .nav { display: flex; }
    }
    @media (min-width: 64rem) {
      .nav { justify-content: flex-end; gap: 12px; padding-inline: 24px; }
    }
    @media print { .nav { display: none; } }"""),
            "On a phone the four links are stacked in a blue column; from 640px they sit in one row; from 1024px they are right-aligned with spacing. When printed, the navigation disappears.",
            "The base rules are the phone layout; each `min-width` query only adds what changes.",
            expect=[
                {"js": "const t = [...document.querySelectorAll('#nav a')].map(e => Math.round(e.getBoundingClientRect().top)); return new Set(t).size === 4", "at": "mobile"},
                {"js": "const t = [...document.querySelectorAll('#nav a')].map(e => Math.round(e.getBoundingClientRect().top)); return new Set(t).size === 1", "at": "tablet"},
                {"js": "const l = document.querySelector('#nav li:last-child').getBoundingClientRect(); return Math.round(innerWidth - l.right) <= 25", "at": "desktop"},
                {"js": "return matchMedia('(min-width: 64rem)').matches", "at": "desktop"},
            ],
            responsive=True,
        ),
        C(
            "A container query: the same card in a wide and a narrow column",
            pg("Container", """  <div class="layout">
    <div class="wrap" id="wide"><article class="card"><div class="pic" aria-hidden="true"></div><div><h2>Web course</h2><p>Adapts to its container.</p></div></article></div>
    <div class="wrap narrow" id="narrow"><article class="card"><div class="pic" aria-hidden="true"></div><div><h2>Web course</h2><p>Adapts to its container.</p></div></article></div>
  </div>""",
               """    body { margin: 0; padding: 16px; font-family: system-ui, sans-serif; }
    .layout { display: grid; gap: 16px; grid-template-columns: 1fr; }
    .wrap { container-type: inline-size; }
    .narrow { max-width: 18rem; }
    .card { display: grid; gap: 12px; border: 1px solid #ccd; border-radius: 10px; padding: 12px; }
    .pic { height: 60px; background: #2a9d8f; border-radius: 6px; }
    .card h2 { margin: 0; font-size: 1.1rem; } .card p { margin: 4px 0 0; }
    @container (min-width: 30rem) { .card { grid-template-columns: 120px 1fr; align-items: center; } .pic { height: 80px; } }"""),
            "Two copies of the same card. In the wide column the picture sits to the left of the text; in the narrow 18rem column it sits above the text. The viewport width is the same for both.",
            "`@container (min-width: 30rem)` looks at the nearest ancestor with `container-type`, not at the browser window.",
            expect=[
                {"js": "const c = document.querySelector('#wide .card'), p = c.querySelector('.pic').getBoundingClientRect(), t = c.querySelector('h2').getBoundingClientRect(); return innerWidth < 560 ? p.bottom <= t.top + 1 : t.left > p.left", "at": "desktop"},
                {"js": "const c = document.querySelector('#narrow .card'), p = c.querySelector('.pic').getBoundingClientRect(), t = c.querySelector('h2').getBoundingClientRect(); return p.bottom <= t.top + 1", "at": "desktop"},
                {"js": "return CSS.supports('container-type: inline-size')", "at": "tablet"},
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Breakpoints named after devices ("iPhone breakpoint").
- Mixing `max-width` and `min-width` queries in one stylesheet and confusing the cascade.
- Hover-only interactions that cannot work on touch screens.

## Check your understanding

1. When would you pick a container query instead of a media query?
2. What does `prefers-reduced-motion: reduce` ask you to do?
""",
    links=[(MDN + "Web/CSS/CSS_media_queries/Using_media_queries", "Using media queries (MDN Web Docs)"),
           (MDN + "Web/CSS/CSS_containment/Container_queries", "Container queries (MDN Web Docs)")],
)

L3 = L(
    "Responsive Images, Typography and Touch Targets",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- serve suitable images with `srcset`, `sizes` and `<picture>`,
- use `aspect-ratio` and `object-fit` to control image boxes,
- keep type readable and touch targets usable,
- test responsive pages systematically.

## Responsive images

A large desktop image wastes bandwidth on a phone. Provide candidates and let the browser pick:

```html
<img src="campus-small.png"
     srcset="campus-small.png 400w, campus.png 800w"
     sizes="(min-width: 60rem) 50vw, 100vw"
     width="800" height="500" alt="Illustration of a campus">
```

`srcset` lists files with their real pixel widths; `sizes` tells the browser how wide the image will be displayed. For art direction (a different crop on phones) use `<picture>` with `<source media="...">`.

## Boxes: aspect-ratio and object-fit

`aspect-ratio: 16 / 9` reserves space and keeps a consistent shape. `object-fit: cover` fills the box and crops; `contain` shows the whole image. Together they make uniform thumbnails from photos of any shape.

## Typography and touch

- Body text at least 16px (1rem); line height 1.5; lines about 45-75 characters.
- Touch targets at least 44 by 44 CSS pixels (WCAG 2.2 suggests at least 24 by 24 as a minimum, 44 as comfortable).
- Do not rely on hover.

## Testing responsive pages

1. Browser devtools device mode at several widths, including 320px.
2. Zoom to 200% and enlarge default font size.
3. Real devices where possible.
4. Check: no horizontal scroll, readable text, usable buttons, images not distorted.

## Key takeaways

- Let the browser choose images with `srcset` and `sizes`; use `<picture>` for art direction.
- `aspect-ratio` plus `object-fit` gives tidy media boxes.
- Large text, generous targets and systematic testing.
""",
    code=[
        C(
            "srcset, sizes, aspect-ratio and object-fit",
            pg("Images", """  <img id="r" class="thumb" src="campus-small.png" srcset="campus-small.png 400w, campus.png 800w" sizes="(min-width: 60rem) 400px, 100vw" width="800" height="500" alt="Illustration of a campus">
  <picture><source media="(max-width: 40rem)" srcset="campus-small.png"><img id="pic" src="campus.png" width="800" height="500" alt="Campus art directed" style="max-width:100%;height:auto"></picture>
  <div class="tile"><img id="cover" src="campus.jpg" alt="Campus cropped to a square" width="800" height="500"></div>""",
               """    body { margin: 0; padding: 16px; font-family: system-ui, sans-serif; }
    .thumb { display: block; max-width: 100%; height: auto; margin-bottom: 12px; }
    .tile { width: 160px; aspect-ratio: 1; margin-top: 12px; }
    .tile img { width: 100%; height: 100%; object-fit: cover; display: block; }""", ),
            "A campus illustration that scales with the window (a smaller file is chosen when a phone requests it), a second picture element and a square 160px thumbnail in which the 8:5 image is cropped to fill the box.",
            "`object-fit: cover` fills the square and crops the sides; the image is not distorted.",
            assets=["campus.png", "campus-small.png", "campus.jpg"],
            expect=[
                "const i = document.getElementById('r'); return i.complete && i.naturalWidth > 0 && i.currentSrc.length > 0",
                "const i = document.getElementById('cover'); return getComputedStyle(i).objectFit === 'cover' && Math.round(i.getBoundingClientRect().width) === Math.round(i.getBoundingClientRect().height)",
                "const p = document.getElementById('pic'); return p.complete && p.naturalWidth > 0",
                {"js": "const p = document.getElementById('pic'); return p.currentSrc.endsWith('campus-small.png')", "at": "mobile"},
                {"js": "return document.documentElement.scrollWidth <= innerWidth", "at": "mobile"},
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Using `srcset` without `sizes` (the browser assumes 100vw).
- Stretching images by setting both width and height without `object-fit`.
- Tiny tap targets for icons.

## Check your understanding

1. What does the `w` descriptor in `srcset` mean?
2. When should `<picture>` be used instead of `srcset`?
""",
    links=[(MDN + "Web/HTML/Guides/Responsive_images", "Responsive images (MDN Web Docs)"),
           (MDN + "Web/CSS/object-fit", "object-fit (MDN Web Docs)")],
)

PRACTICE = L(
    "Practice: Responsive Pages (Three Levels)",
    55,
    r"""
## How to use this lesson

Build each page and test it at 375, 768 and 1280px.

## Level 1 - Beginner: fluid article

A readable article column with `max-width`, a flexible image and fluid heading.

## Level 2 - Intermediate: responsive cards

A card list that is one column on phones, two on tablets and three on desktops using mobile-first `min-width` queries.

## Level 3 - Advanced: preference-aware page

A page that supports dark mode via `prefers-color-scheme` and removes animation under `prefers-reduced-motion`.
""",
    code=[
        C(
            "Level 1 solution",
            pg("Article", """  <article id="a"><h1 id="h">Welcome</h1><img src="campus.png" width="800" height="500" alt="Campus illustration" id="i"><p>Readable text.</p></article>""",
               "    body { margin: 0; padding: 1rem; font-family: system-ui, sans-serif; }\n    article { max-width: 40rem; margin-inline: auto; }\n    h1 { font-size: clamp(1.5rem, 4vw, 2.5rem); }\n    img { max-width: 100%; height: auto; display: block; }"),
            "A centred article column with a scalable image.",
            assets=["campus.png"],
            expect=["document.getElementById('i').getBoundingClientRect().width <= document.getElementById('a').getBoundingClientRect().width", {"js": "return document.documentElement.scrollWidth <= innerWidth", "at": "mobile"}],
            responsive=True,
        ),
        C(
            "Level 2 solution",
            pg("Cards", """  <ul id="l" class="l"><li>1</li><li>2</li><li>3</li><li>4</li><li>5</li><li>6</li></ul>""",
               """    body { margin: 0; padding: 12px; font-family: system-ui, sans-serif; }
    .l { list-style: none; margin: 0; padding: 0; display: grid; gap: 12px; grid-template-columns: 1fr; }
    .l li { background: #0b3d91; color: #fff; padding: 24px; }
    @media (min-width: 40rem) { .l { grid-template-columns: repeat(2, 1fr); } }
    @media (min-width: 64rem) { .l { grid-template-columns: repeat(3, 1fr); } }"""),
            "Six cards in one, two or three columns depending on width.",
            expect=[{"js": "return new Set([...document.querySelectorAll('#l li')].map(e => Math.round(e.getBoundingClientRect().left))).size === 1", "at": "mobile"},
                    {"js": "return new Set([...document.querySelectorAll('#l li')].map(e => Math.round(e.getBoundingClientRect().left))).size === 2", "at": "tablet"},
                    {"js": "return new Set([...document.querySelectorAll('#l li')].map(e => Math.round(e.getBoundingClientRect().left))).size === 3", "at": "desktop"}],
            responsive=True,
        ),
        C(
            "Level 3 solution",
            pg("Preferences", """  <main><h1>Preferences</h1><p id="m">Hover the box.</p><div id="box" class="box"></div></main>""",
               """    :root { color-scheme: light dark; --bg: #fff; --fg: #111; }
    @media (prefers-color-scheme: dark) { :root { --bg: #14171c; --fg: #f2f2f2; } }
    body { background: var(--bg); color: var(--fg); font-family: system-ui, sans-serif; padding: 1rem; }
    .box { width: 80px; height: 80px; background: #2a9d8f; transition: transform .4s; }
    .box:hover { transform: scale(1.3); }
    @media (prefers-reduced-motion: reduce) { .box { transition: none; } .box:hover { transform: none; } }"""),
            "A page that follows the system light or dark theme and whose box grows on hover unless the user asked for reduced motion.",
            expect=["getComputedStyle(document.getElementById('box')).transitionDuration !== undefined",
                    "const b = getComputedStyle(document.body); return b.backgroundColor === 'rgb(255, 255, 255)' || b.backgroundColor === 'rgb(20, 23, 28)'",
                    "typeof matchMedia('(prefers-reduced-motion: reduce)').matches === 'boolean'"],
            responsive=True,
        ),
    ],
)

ASSESS = L(
    "Module 9 Quiz and Assignment",
    45,
    r"""
## About this assessment

Complete the quiz and the assignment.
""",
    quiz=[
        Q("mcq", "Which meta tag is required for responsive pages on phones?", 2, "The viewport meta tag.", options=["charset", "description", "viewport", "robots"]),
        Q("mcq", "Mobile-first CSS mainly uses which kind of query?", 0, "min-width.", options=["min-width", "max-width", "print", "orientation"]),
        Q("truefalse", "It is good practice to disable zoom with user-scalable=no.", False, "It harms accessibility."),
        Q("multi", "Which are user-preference media features?", [0, 1], "prefers-color-scheme and prefers-reduced-motion.", options=["prefers-color-scheme", "prefers-reduced-motion", "min-width", "aspect-ratio of an image"]),
        Q("short", "Which CSS property sets the shape of a box like 16 / 9?", "aspect-ratio", "`aspect-ratio`."),
        Q("fill", "To crop an image to fill its box use object-fit: ____.", "cover", "`cover`."),
        Q("output", "`clamp(1rem, 2vw, 2rem)` at a viewport of 1500px with 16px root gives how many px?", "30", "2vw = 30px, between 16 and 32."),
        Q("debug", "A page is tiny on phones although the CSS has media queries. Likely cause?", "Missing viewport meta tag", "Phones then use a ~980px layout viewport."),
    ],
    assignment=A(
        "Make a college landing page responsive",
        "Build a mobile-first landing page for a college with a navigation, hero, three programme cards and a footer that adapts at 40rem and 64rem.",
        ["Viewport meta tag and fluid container.",
         "Mobile-first CSS using `min-width` queries at 40rem and 64rem.",
         "Cards: 1, 2 then 3 columns.",
         "A responsive image with `srcset`/`sizes` and `width`/`height`.",
         "Dark-mode and reduced-motion support.",
         "No horizontal scroll at 375px."],
        [("Mobile-first structure and queries", 30), ("Fluid layout and units", 20), ("Responsive images", 15), ("Preference queries", 15), ("Accessibility and readability", 10), ("Testing at multiple widths", 10)],
        ["Test at 320, 375, 768, 1024 and 1280px."],
        C(
            "Assignment reference solution",
            pg("Landing", """  <header class="hdr"><a class="brand" href="#top">Riverside College</a><nav aria-label="Main"><ul id="nav"><li><a href="#p">Programmes</a></li><li><a href="#a">Admissions</a></li><li><a href="#c">Contact</a></li></ul></nav></header>
  <section class="hero"><div class="container"><h1>Learn what moves you</h1><img id="hero" src="campus-small.png" srcset="campus-small.png 400w, campus.png 800w" sizes="(min-width: 64rem) 400px, 100vw" width="800" height="500" alt="Illustration of the campus"></div></section>
  <section id="p" class="container"><ul id="cards" class="cards"><li><h2>Computing</h2></li><li><h2>Business</h2></li><li><h2>Design</h2></li></ul></section>
  <footer class="ftr"><div class="container">&copy; Riverside College</div></footer>""",
               """    :root { color-scheme: light dark; --bg: #fff; --fg: #1a1a1a; --card: #eef4ff; }
    @media (prefers-color-scheme: dark) { :root { --bg: #14171c; --fg: #f2f2f2; --card: #1f2a3c; } }
    *, *::before, *::after { box-sizing: border-box; }
    body { margin: 0; font-family: system-ui, sans-serif; background: var(--bg); color: var(--fg); line-height: 1.5; }
    .container { max-width: 64rem; margin-inline: auto; padding-inline: 1rem; }
    .hdr { background: #0b3d91; color: #fff; padding: .75rem 1rem; display: grid; gap: .5rem; }
    .hdr a { color: #fff; text-decoration: none; } .brand { font-weight: 700; }
    #nav { list-style: none; margin: 0; padding: 0; display: grid; gap: .25rem; } #nav a { display: block; padding: .5rem 0; }
    .hero h1 { font-size: clamp(1.75rem, 1rem + 4vw, 3.25rem); margin: 1.5rem 0 1rem; }
    .hero img { max-width: 100%; height: auto; display: block; }
    .cards { list-style: none; margin: 1.5rem 0; padding: 0; display: grid; gap: 1rem; grid-template-columns: 1fr; }
    .cards li { background: var(--card); padding: 1.5rem; border-radius: 10px; } .cards h2 { margin: 0; }
    .ftr { background: #222; color: #fff; padding: 1rem 0; }
    @media (min-width: 40rem) { .hdr { grid-auto-flow: column; align-items: center; justify-content: space-between; } #nav { grid-auto-flow: column; gap: 1rem; } .cards { grid-template-columns: repeat(2, 1fr); } }
    @media (min-width: 64rem) { .cards { grid-template-columns: repeat(3, 1fr); } }"""),
            "A landing page: blue header with navigation, a hero with a fluid heading and image, programme cards in 1/2/3 columns and a dark footer. It follows light or dark system themes.",
            assets=["campus.png", "campus-small.png"],
            expect=[{"js": "return new Set([...document.querySelectorAll('#cards li')].map(e => Math.round(e.getBoundingClientRect().left))).size === 1", "at": "mobile"},
                    {"js": "return new Set([...document.querySelectorAll('#cards li')].map(e => Math.round(e.getBoundingClientRect().left))).size === 2", "at": "tablet"},
                    {"js": "return new Set([...document.querySelectorAll('#cards li')].map(e => Math.round(e.getBoundingClientRect().left))).size === 3", "at": "desktop"},
                    {"js": "return new Set([...document.querySelectorAll('#nav a')].map(e => Math.round(e.getBoundingClientRect().top))).size === 1", "at": "desktop"},
                    "document.getElementById('hero').complete && document.getElementById('hero').naturalWidth > 0 && document.getElementById('hero').hasAttribute('srcset') && document.getElementById('hero').hasAttribute('sizes')",
                    "!!document.querySelector('meta[name=viewport]')",
                    {"js": "return document.documentElement.scrollWidth <= innerWidth", "at": "mobile"}],
            responsive=True,
        ),
    ),
)

MODULE = MOD(
    "Responsive Web Design and Media Queries",
    "The viewport, fluid units, mobile-first media queries, container queries, responsive images and preference queries.",
    [L1, L2, L3], PRACTICE, ASSESS,
)
