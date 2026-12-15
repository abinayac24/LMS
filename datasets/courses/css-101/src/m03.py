"""CSS-101 Module 3: Colors, Backgrounds and Typography."""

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
    "Colour: Names, Hex, RGB, HSL, Transparency and Contrast",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- write colours in named, hexadecimal, `rgb()` and `hsl()` forms,
- add transparency with alpha,
- build a small palette with custom properties,
- check text contrast against the WCAG 4.5:1 guideline.

## Ways to write a colour

| Syntax | Example | Notes |
|---|---|---|
| Name | `teal`, `crimson` | About 140 names; good for quick tests |
| Hex | `#0b5394`, `#0b5` | Red, green, blue as hexadecimal pairs; `#rrggbbaa` adds alpha |
| `rgb()` | `rgb(11 83 148)`, `rgb(11 83 148 / 50%)` | Values 0-255 and optional alpha |
| `hsl()` | `hsl(210 86% 31%)` | Hue (0-360 degrees on the colour wheel), saturation, lightness |

HSL is the friendliest for design: keep the hue, change the lightness to get a darker or lighter variant of the same colour: `hsl(210 86% 31%)`, `hsl(210 86% 45%)`, `hsl(210 86% 90%)`.
The keyword `transparent` and the `currentColor` keyword (the element's text colour) are useful too: a border with `currentColor` always matches the text.

## Colour properties

`color` sets text (and `currentColor`). `background-color` fills the box. `border-color` colours borders and `outline-color` the focus ring. `accent-color` tints form controls like checkboxes and sliders.

## Contrast

Text must stand out from its background. WCAG asks for a contrast ratio of at least **4.5:1** for normal text and **3:1** for large text (about 24px, or 19px bold). Light grey on white (`#aaa` on `#fff` is 2.3:1) fails. Never use colour alone to convey meaning (a red border for errors plus an icon or text).
Browser DevTools show the contrast ratio in the colour picker.

## Step by step: a small palette

1. Pick one brand hue (for example 210) and write three colours with different lightness.
2. Use the dark for headings, the mid-tone for links and the pale one for backgrounds.
3. Check each text/background pair for 4.5:1 with the DevTools colour picker.
4. Add a semi-transparent overlay using `rgb(0 0 0 / 40%)`.

## Real-world connection

Brand guidelines specify exact colour values; accessibility audits test contrast; dark-mode themes swap the palette using the same names (see CSS variables, module 11).

## Key takeaways

- Hex for exact brand values, HSL for building variants, alpha for transparency.
- `currentColor` keeps borders and icons in sync with the text.
- Test contrast: 4.5:1 for body text.
""",
    code=[
        C(
            "Four ways to write the same blue, plus alpha and contrast",
            pg("Colours", """  <p id="name" class="s">Named: royalblue</p>
  <p id="hex" class="s">Hex: #4169e1</p>
  <p id="rgb" class="s">rgb(65 105 225)</p>
  <p id="hsl" class="s">hsl(225 73% 57%)</p>
  <div id="alpha"><span id="glass">50% black over yellow</span></div>
  <p id="cc">border uses currentColor</p>
  <p id="ratio"></p>
  <script>
    function lum(c) { const a = c.match(/[0-9.]+/g).slice(0, 3).map(Number).map(function (v) { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }); return 0.2126 * a[0] + 0.7152 * a[1] + 0.0722 * a[2]; }
    function ratio(a, b) { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); }
    const s = getComputedStyle(document.getElementById('cc'));
    document.getElementById('ratio').textContent = 'Contrast of the last paragraph: ' + ratio(s.color, 'rgb(255, 255, 255)').toFixed(1) + ':1';
  </script>""",
               """    .s { margin: .25rem 0; }
    #name { color: royalblue; }
    #hex { color: #4169e1; }
    #rgb { color: rgb(65 105 225); }
    #hsl { color: hsl(225 73% 57%); }
    #alpha { background: yellow; padding: 1rem; }
    #glass { background: rgb(0 0 0 / 50%); color: white; padding: .25rem; }
    #cc { color: #8a1c1c; border: 2px solid currentColor; }"""),
            "Four lines of the same royal-blue colour written four ways, a yellow strip with a half-transparent black label, a dark red sentence with a border of the same dark red and the line \"Contrast of the last paragraph: 9.0:1\".",
            "`royalblue` is exactly `#4169e1` = `rgb(65, 105, 225)`, and `hsl(225 73% 57%)` is the same colour within rounding. The script calculates the WCAG contrast ratio.",
            expect=[
                "['name', 'hex', 'rgb'].every(id => getComputedStyle(document.getElementById(id)).color === 'rgb(65, 105, 225)')",
                "getComputedStyle(document.getElementById('hsl')).color.startsWith('rgb(')",
                "getComputedStyle(document.getElementById('glass')).backgroundColor === 'rgba(0, 0, 0, 0.5)'",
                "const s = getComputedStyle(document.getElementById('cc')); return s.borderTopColor === s.color",
                "parseFloat(document.getElementById('ratio').textContent.match(/([0-9.]+):1/)[1]) >= 4.5",
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Light grey text on white for "subtle" labels.
- Using only colour to show an error or a required field.
- Writing hex values without `#`.

## Check your understanding

1. Which colour format makes it easiest to create a darker shade of the same colour?
2. What contrast ratio does WCAG require for body text?
""",
    links=[(MDN + "Learn_web_development/Core/Styling_basics/Values_and_units", "Values and units: colours (MDN Web Docs)"),
           (MDN + "Web/CSS/color_value", "<color> values (MDN Web Docs)")],
)

L2 = L(
    "Backgrounds: Colours, Images, Gradients and Shorthand",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- set background colours, images, position, size and repeat,
- create linear and radial gradients,
- layer several backgrounds,
- use the `background` shorthand and `background-clip` safely.

## The background properties

| Property | Purpose |
|---|---|
| `background-color` | Solid colour behind everything |
| `background-image` | `url(...)` or a gradient |
| `background-repeat` | `repeat`, `no-repeat`, `repeat-x`, `space` |
| `background-position` | `center`, `top right`, `20px 10px` |
| `background-size` | `cover` (fill, may crop), `contain` (fit inside), or lengths |
| `background-attachment` | `scroll` or `fixed` (parallax effect) |

Layered backgrounds are comma-separated; the **first** is on top.

## Gradients

Gradients are images created by the browser: `linear-gradient(to right, #0b5394, #38a3a5)`, `linear-gradient(135deg, ...)`, `radial-gradient(circle at top, ...)`. They scale to any size, are tiny to download and can
include several colour stops with positions: `linear-gradient(#fff 0%, #ddd 60%, #999 100%)`. A hard stop (two colours at the same position) gives stripes.

## Backgrounds and text legibility

Put text on a photo only with an overlay: layer a semi-transparent gradient over the image so the contrast stays above 4.5:1. Remember that decorative backgrounds are invisible to assistive technology, so never put essential information in a background image.

## The shorthand

`background: url(hero.jpg) center / cover no-repeat, #0b5394;` combines everything (position / size is written with a slash). If you use the shorthand later in the cascade it resets properties you did not mention, a common bug.

## Step by step: a hero banner

1. Make a `div.hero` with a heading and 12rem of height.
2. Add a gradient as the background image and a fallback colour.
3. Add an inline-SVG background through a data URI, or a gradient pattern, layered under a dark overlay.
4. Check the text contrast against the lightest part.

## Real-world connection

Landing pages use gradient hero sections and subtle patterns generated with CSS, which load instantly and look sharp on any screen. Photographic heroes always include an overlay.

## Key takeaways

- Layer backgrounds (first on top) and always provide a fallback colour.
- Gradients are images made in CSS; use stops to control them.
- Never rely on background images for content, and keep text contrast high.
""",
    code=[
        C(
            "Gradients, layered backgrounds and stripes",
            pg("Backgrounds", """  <div id="lin" class="b">Linear</div>
  <div id="rad" class="b">Radial</div>
  <div id="stripe" class="b">Hard stops make stripes</div>
  <div id="layer" class="b">Layers: overlay + gradient + colour</div>""",
               """    .b { height: 80px; color: white; padding: .5rem 1rem; margin-bottom: .5rem; font-weight: 700; }
    #lin { background: linear-gradient(90deg, #0b3d91, #2a9d8f); }
    #rad { background: radial-gradient(circle at 20% 50%, #ffd166, #c1121f 70%); }
    #stripe { background: repeating-linear-gradient(45deg, #0b3d91 0 12px, #1d5fc4 12px 24px); }
    #layer { background-color: #222;
             background-image: linear-gradient(rgb(0 0 0 / 45%), rgb(0 0 0 / 45%)), linear-gradient(135deg, #38a3a5, #ffd166);
             background-repeat: no-repeat; background-size: cover; }"""),
            "Four 80px-tall bands with white bold text: a blue-to-green horizontal gradient, a yellow-to-red radial glow on the left, diagonal blue stripes and a teal-to-yellow gradient darkened by a translucent overlay.",
            "In the Elements panel the computed `background-image` lists the layers separated by commas; the first layer is painted on top.",
            expect=[
                "getComputedStyle(document.getElementById('lin')).backgroundImage.startsWith('linear-gradient(')",
                "getComputedStyle(document.getElementById('rad')).backgroundImage.startsWith('radial-gradient(')",
                "getComputedStyle(document.getElementById('stripe')).backgroundImage.startsWith('repeating-linear-gradient(')",
                "getComputedStyle(document.getElementById('layer')).backgroundImage.split('linear-gradient(').length === 3",
                "getComputedStyle(document.getElementById('layer')).backgroundColor === 'rgb(34, 34, 34)' && getComputedStyle(document.getElementById('layer')).backgroundSize.includes('cover')",
            ],
            responsive=True,
        ),
        C(
            "Background shorthand with an image, position and size",
            pg("Hero", """  <section id="hero"><h1>Riverside Campus</h1></section>""",
               """    #hero { min-height: 180px; display: flex; align-items: flex-end; padding: 1rem;
            background: linear-gradient(transparent 40%, rgb(0 0 0 / 70%)), url("campus.jpg") center / cover no-repeat, #0b5394; }
    #hero h1 { color: #fff; margin: 0; }"""),
            "A 180px banner showing the campus picture filling the whole width, darkened at the bottom where the white heading sits.",
            "`center / cover no-repeat` sets position, size and repeat in one go. The last value, `#0b5394`, is the fallback colour (a colour may only appear in the last layer).",
            assets=["campus.jpg"],
            expect=[
                "getComputedStyle(document.getElementById('hero')).backgroundSize.includes('cover')",
                "await new Promise(r => setTimeout(r, 300)); const i = new Image(); i.src = 'campus.jpg'; await i.decode(); return i.naturalWidth === 800 && getComputedStyle(document.getElementById('hero')).backgroundImage.includes('campus.jpg')",
                "getComputedStyle(document.getElementById('hero')).backgroundColor === 'rgb(11, 83, 148)'",
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Putting white text on a bright photo without an overlay.
- Using the `background` shorthand after specific properties and wiping them out.
- Forgetting a fallback `background-color` when the image fails.

## Check your understanding

1. In `background: A, B;` which layer is painted on top?
2. What is the difference between `cover` and `contain`?
""",
    links=[(MDN + "Learn_web_development/Core/Styling_basics/Backgrounds_and_borders", "Backgrounds and borders (MDN Web Docs)"),
           (MDN + "Web/CSS/gradient", "<gradient> (MDN Web Docs)")],
)

L3 = L(
    "Typography: Fonts, Sizes, Line Height, Spacing and Readable Text",
    50,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- choose font stacks with sensible fallbacks,
- set sizes, weights, line height and letter spacing for readability,
- control alignment, decoration, transforms and wrapping,
- apply a vertical rhythm and a type scale.

## Font families

`font-family: "Segoe UI", Roboto, Helvetica, Arial, sans-serif;` is a **font stack**: the browser uses the first available font and falls back down the list; the last entry should be a **generic family** (`serif`, `sans-serif`, `monospace`, `cursive`, `system-ui`). Names with spaces are quoted.
`system-ui` uses the operating system's interface font and loads instantly.

Web fonts load with `@font-face { font-family: "Brand"; src: url("brand.woff2") format("woff2"); font-display: swap; }`. `font-display: swap` shows fallback text immediately and swaps when the font arrives. Self-host fonts or use a service you are licensed to use.

## Size, weight and style

`font-size` (use `rem`), `font-weight` (`400` normal, `700` bold, or any number 100-900 with variable fonts), `font-style: italic`, `font-variant`, and the shorthand `font: italic 700 1.25rem/1.5 Georgia, serif;`.

## Readability

- **Line height**: `1.5` for body text (unitless so it scales with the font size).
- **Line length**: 45-75 characters, e.g. `max-width: 65ch`.
- **Alignment**: left-aligned text for long reading; avoid `justify` without hyphenation; never centre long paragraphs.
- **Letter spacing**: small positive values (`0.05em`) for uppercase labels.
- **Contrast and size**: body text at least 16px (1rem).

## Other text properties

`text-align`, `text-decoration` (`underline`, `line-through`, colour and thickness), `text-transform` (`uppercase`, `capitalize`), `text-indent`, `text-overflow: ellipsis` (with `white-space: nowrap; overflow: hidden`), `word-break` and `overflow-wrap`, `text-shadow`, `white-space`.
`line-clamp` (via `-webkit-line-clamp`) truncates multi-line previews.

## Type scale and rhythm

Choose a ratio and derive sizes: 1rem body, 1.25rem, 1.5625rem, 1.953rem... (ratio 1.25). Keep headings' margins in multiples of the line height to keep a consistent rhythm.

## Step by step: style an article

1. Set the `body` font stack, 1rem size and 1.6 line height.
2. Limit the article width to `65ch` and centre it with `margin: 0 auto`.
3. Style headings with a scale in rem and tighter line heights (1.2).
4. Uppercase the section label with letter spacing.
5. Truncate the card summaries to two lines.

## Real-world connection

News sites invest heavily in typography because it directly affects reading time. Design systems define type tokens: `--font-body`, `--text-lg`, `--leading-tight`.

## Key takeaways

- Use a font stack with a generic fallback; load web fonts with `font-display: swap`.
- Line height 1.5, line length about 65ch, rem sizes.
- Control overflow with `text-overflow` and wrapping properties.
""",
    code=[
        C(
            "A readable article with a type scale, truncated summaries and transforms",
            pg("Typography", """  <article id="art">
    <p id="label">Campus news</p>
    <h1 id="h1">Library to open until midnight</h1>
    <p id="body">From next month students can study late at the central library, which will stay open until midnight during exam weeks. The change follows a survey in which most students asked for longer hours.</p>
    <p id="clamp">A very long summary that must be cut after two lines because the card preview only has room for two lines of text and nothing more than that can fit inside the available space of the card.</p>
    <p id="ell">One line that is far too long for its narrow box and ends with an ellipsis</p>
  </article>""",
               """    body { font: 1rem/1.6 "Segoe UI", Roboto, Helvetica, Arial, sans-serif; margin: 0; }
    #art { max-width: 40rem; margin: 0 auto; padding: 1rem; }
    #label { text-transform: uppercase; letter-spacing: .08em; font-size: .8125rem; color: #0b5394; margin: 0; }
    #h1 { font-size: 1.953rem; line-height: 1.2; margin: .25rem 0 1rem; }
    #body { max-width: 65ch; }
    #clamp { width: 18rem; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
    #ell { width: 12rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }"""),
            "A news article: a small blue uppercase label with wide letter spacing, a large heading, a comfortable paragraph, a card summary cut after two lines and a one-line text ending in an ellipsis.",
            "The computed `line-height` is in pixels (1.2 x 31.2px). The clamped paragraph is exactly two lines tall, because the third line is hidden.",
            expect=[
                "getComputedStyle(document.getElementById('label')).textTransform === 'uppercase' && parseFloat(getComputedStyle(document.getElementById('label')).letterSpacing) > 0",
                "const h = getComputedStyle(document.getElementById('h1')); return parseFloat(h.lineHeight) / parseFloat(h.fontSize) < 1.25",
                "const p = getComputedStyle(document.getElementById('body')); return parseFloat(p.lineHeight) / parseFloat(p.fontSize) === 1.6",
                "const c = document.getElementById('clamp'); return c.scrollHeight > c.clientHeight && Math.abs(c.clientHeight - 2 * parseFloat(getComputedStyle(c).lineHeight)) < 1",
                "const e = document.getElementById('ell'); return getComputedStyle(e).textOverflow === 'ellipsis' && e.scrollWidth > e.clientWidth",
                "getComputedStyle(document.body).fontFamily.includes('sans-serif')",
            ],
            responsive=True,
        ),
        C(
            "Self-hosted font loading rule (declaration only)",
            pg("Font face", """  <p id="p">Text that uses the stack while a brand font would load.</p>
  <p id="out"></p>
  <script>
    const rule = [...document.styleSheets[0].cssRules].find(r => r instanceof CSSFontFaceRule);
    document.getElementById('out').textContent = 'font-display: ' + rule.style.getPropertyValue('font-display') + ', family: ' + rule.style.getPropertyValue('font-family');
  </script>""",
               """    @font-face { font-family: "Brand"; src: local("Arial"); font-display: swap; }
    #p { font-family: "Brand", system-ui, sans-serif; }"""),
            "A sentence in the fallback font and the line `font-display: swap, family: Brand` (the browser may print the family name with or without quotes).",
            "In a real project the `src` points to a `.woff2` file you host. This demo uses a local font so that the example needs no download; the rule's structure is identical.",
            expect=["document.getElementById('out').textContent.startsWith('font-display: swap, family: ') && document.getElementById('out').textContent.includes('Brand')",
                    "getComputedStyle(document.getElementById('p')).fontFamily === 'Brand, system-ui, sans-serif'"],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Setting `line-height` in px or on every element.
- Using five different fonts on one page.
- Centre-aligning long paragraphs.

## Check your understanding

1. Why is the last item in a font stack a generic family?
2. What does `font-display: swap` prevent?
""",
    links=[(MDN + "Learn_web_development/Core/Text_styling/Fundamentals", "Fundamental text and font styling (MDN Web Docs)"),
           (MDN + "Web/CSS/@font-face", "@font-face (MDN Web Docs)")],
)

PRACTICE = L(
    "Practice: Colour, Backgrounds and Type (Three Levels)",
    55,
    r"""
## How to use this lesson

Build each page, check the computed styles and compare with the solutions.

## Level 1 - Beginner: a colour palette

Create a swatch row of three boxes using hex, rgb and hsl for the same brand hue (lightness 25%, 45%, 85%). Put text on each with sufficient contrast.

## Level 2 - Intermediate: a hero with gradient and overlay

Make a hero using a gradient background, a dark overlay layer and white heading text.

## Level 3 - Advanced: article typography

Style an article with a type scale, `65ch` line length, uppercase label with letter-spacing and a two-line clamped summary.
""",
    code=[
        C(
            "Level 1 solution",
            pg("Palette", """  <div class="row"><div id="a" class="sw">Dark</div><div id="b" class="sw">Mid</div><div id="c" class="sw">Light</div></div>""",
               "    .row { display: flex; gap: .5rem; } .sw { padding: 1rem; flex: 1; font-weight: 700; }\n    #a { background: hsl(210 86% 25%); color: #fff; }\n    #b { background: hsl(210 86% 45%); color: #fff; }\n    #c { background: hsl(210 86% 85%); color: #0a2540; }"),
            "Three swatches in three lightness levels of one blue.",
            expect=["[...document.querySelectorAll('.sw')].every(s => getComputedStyle(s).backgroundColor.startsWith('rgb('))",
                    "const l = ['a', 'b', 'c'].map(i => { const m = getComputedStyle(document.getElementById(i)).backgroundColor.match(/\\d+/g).map(Number); return m[0] + m[1] + m[2]; }); return l[0] < l[1] && l[1] < l[2]"],
            responsive=True,
        ),
        C(
            "Level 2 solution",
            pg("Hero", """  <section id="hero"><h1>Open day</h1></section>""",
               "    #hero { padding: 3rem 1rem; background: linear-gradient(rgb(0 0 0 / 40%), rgb(0 0 0 / 40%)), linear-gradient(135deg, #2a9d8f, #264653); }\n    #hero h1 { color: #fff; margin: 0; }"),
            "A dark teal gradient hero with a white heading.",
            expect=["getComputedStyle(document.getElementById('hero')).backgroundImage.split('linear-gradient(').length === 3", "getComputedStyle(document.querySelector('#hero h1')).color === 'rgb(255, 255, 255)'"],
            responsive=True,
        ),
        C(
            "Level 3 solution",
            pg("Article", """  <article><p class="kicker">Science</p><h1>New lab opens</h1><p class="lead">The school opened a new chemistry laboratory this week with twenty workstations, a safety shower, extraction hoods and a storage room for chemicals approved for school use only.</p></article>""",
               "    body { font: 1rem/1.6 system-ui, sans-serif; } article { max-width: 65ch; margin: 0 auto; }\n    .kicker { text-transform: uppercase; letter-spacing: .1em; font-size: .8rem; margin: 0; }\n    h1 { font-size: 2rem; line-height: 1.2; }\n    .lead { display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }"),
            "A narrow, readable article with an uppercase label and a summary cut after two lines.",
            expect=["const l = document.querySelector('.lead'); return l.scrollHeight > l.clientHeight", "getComputedStyle(document.querySelector('.kicker')).textTransform === 'uppercase'"],
            responsive=True,
        ),
    ],
)

ASSESS = L(
    "Module 3 Quiz and Assignment",
    45,
    r"""
## About this assessment

Complete the quiz and the assignment.
""",
    quiz=[
        Q("mcq", "Which colour format is best for making lighter and darker variants of one colour?", 2, "HSL changes lightness directly.", options=["Names", "Hex", "HSL", "Keywords"]),
        Q("mcq", "What contrast ratio does WCAG require for normal body text?", 1, "4.5:1.", options=["3:1", "4.5:1", "7:1", "2:1"]),
        Q("truefalse", "The first background layer in a comma-separated list is painted on top.", True, "Layers are listed top to bottom."),
        Q("multi", "Which values are valid `background-size` keywords?", [0, 1], "`cover` and `contain`.", options=["cover", "contain", "stretch", "fill"]),
        Q("short", "Which keyword makes a border automatically match the text colour?", "currentColor", "`currentColor`."),
        Q("fill", "To show fallback text immediately while a web font loads use font-display: ____.", "swap", "`font-display: swap`."),
        Q("output", "`line-height: 1.5` on a 20px font gives a line box of how many pixels?", "30px", "1.5 x 20."),
        Q("debug", "White text on a photo is hard to read. What is the standard fix?", "Add a dark overlay gradient", "An overlay raises contrast."),
    ],
    assignment=A(
        "Style a poster page for a college event",
        "Create a poster page: hero with gradient and overlay, a typographic hierarchy and a colour palette that meets contrast requirements.",
        ["Define a palette of at least four colours (hex and hsl).",
         "Hero section using two layered backgrounds with white text.",
         "Body text 1rem/1.6 with a line length of at most 65ch.",
         "An uppercase label with letter spacing and a clamped description.",
         "Every text/background pair has at least 4.5:1 contrast (compute it with a script and print the result)."],
        [("Palette and colour formats", 20), ("Backgrounds and gradients", 25), ("Typography", 25), ("Contrast checking", 20), ("Code quality", 10)],
        ["Use DevTools' contrast checker.", "Keep fonts to one stack."],
        C(
            "Assignment reference solution",
            pg("Tech fest", """  <header id="hero"><p class="label">Riverside College</p><h1>Tech Fest 2027</h1></header>
  <main><p id="desc">Join us for two days of workshops, talks and demos on web development, robotics and design. Entry is free for all students with a college card.</p>
  <p id="report"></p></main>
  <script>
    function lum(c) { const a = c.match(/[0-9.]+/g).slice(0, 3).map(Number).map(function (v) { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }); return 0.2126 * a[0] + 0.7152 * a[1] + 0.0722 * a[2]; }
    function ratio(a, b) { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); }
    const d = getComputedStyle(document.getElementById('desc'));
    const h = getComputedStyle(document.querySelector('.label'));
    document.getElementById('report').textContent = 'Contrast: body ' + ratio(d.color, 'rgb(255, 255, 255)').toFixed(1) + ':1';
  </script>""",
               """    :root { --brand: #0b3d91; --accent: hsl(37 91% 55%); --ink: #1b1b1b; --paper: #ffffff; }
    body { margin: 0; font: 1rem/1.6 system-ui, sans-serif; color: var(--ink); background: var(--paper); }
    #hero { padding: 4rem 1.5rem 2rem; background: linear-gradient(rgb(0 0 0 / 35%), rgb(0 0 0 / 35%)), linear-gradient(135deg, var(--brand), #2a9d8f); color: #fff; }
    .label { text-transform: uppercase; letter-spacing: .12em; margin: 0; font-size: .85rem; }
    h1 { margin: .25rem 0 0; font-size: clamp(2rem, 6vw, 3rem); line-height: 1.1; }
    main { padding: 1.5rem; }
    #desc { max-width: 65ch; margin: 0; }"""),
            "A poster: a dark blue-to-teal gradient header with an uppercase label and a large white title, a readable description and the line \"Contrast: body 16.0:1\" (or higher).",
            expect=["getComputedStyle(document.getElementById('hero')).backgroundImage.split('linear-gradient(').length === 3",
                    "document.documentElement.style.length === 0 && getComputedStyle(document.documentElement).getPropertyValue('--brand').trim() === '#0b3d91'",
                    "getComputedStyle(document.getElementById('desc')).maxWidth.endsWith('px') && parseFloat(getComputedStyle(document.getElementById('desc')).lineHeight) / parseFloat(getComputedStyle(document.getElementById('desc')).fontSize) === 1.6",
                    "getComputedStyle(document.querySelector('.label')).letterSpacing !== 'normal'",
                    "parseFloat(document.getElementById('report').textContent.match(/([0-9.]+):1/)[1]) >= 4.5"],
            responsive=True,
        ),
    ),
)

MODULE = MOD(
    "Colors, Backgrounds and Typography",
    "Colour formats and contrast, backgrounds and gradients, and typography for readable text.",
    [L1, L2, L3], PRACTICE, ASSESS,
)
