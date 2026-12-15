"""CSS-101 Module 10: Transitions, Transforms and Animations."""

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
    "Transitions: Smooth State Changes",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- animate a property change with `transition`,
- choose duration, timing function and delay,
- pick properties that are cheap to animate,
- respect users who prefer reduced motion.

## The idea

Normally a property jumps instantly when its value changes (for example on `:hover`). A **transition** tells the browser to interpolate between the old and new value over time.

```css
.btn { background: #0b3d91; transition: background-color .25s ease, transform .25s ease; }
.btn:hover { background: #1458c9; transform: translateY(-2px); }
```

The transition belongs on the **base** rule, so it also plays when the state changes back.

## The four parts

| Property | Meaning |
|---|---|
| `transition-property` | which property (or `all`) |
| `transition-duration` | how long (`200ms`, `.3s`) |
| `transition-timing-function` | speed curve: `ease`, `linear`, `ease-in`, `ease-out`, `cubic-bezier()`, `steps()` |
| `transition-delay` | wait before starting |

Shorthand: `transition: property duration timing delay`. List several separated by commas. Prefer naming properties instead of `all`, which can animate things you did not intend.

## What can be animated

Only properties with interpolable values (colours, lengths, opacity, transforms). `display` and `height: auto` cannot be transitioned directly (use `max-height`, `grid-template-rows: 0fr → 1fr`, or `interpolate-size` where supported).

## Performance

Changing `transform` and `opacity` is cheap because the browser can animate them on the compositor without recalculating layout. Animating `width`, `height`, `top` or `margin` triggers layout on every frame; avoid that for big or frequent animations.

## Accessibility

Motion can cause discomfort. Keep durations short (150-300 ms), avoid large movement, and honour the user's setting:

```css
@media (prefers-reduced-motion: reduce) { * { transition-duration: 0.01ms !important; } }
```

## Step by step: a hover card

1. Base rule: `transition: transform .2s, box-shadow .2s`.
2. `:hover` and `:focus-within`: lift the card and enlarge the shadow.
3. Test with the keyboard; add the reduced-motion block.

## Key takeaways

- Put the transition on the base rule; name the properties.
- Animate `transform` and `opacity` for smoothness.
- Provide a reduced-motion alternative.
""",
    code=[
        C(
            "A button and card with transitions",
            pg("Transitions", """  <button id="b" class="btn" type="button">Hover or focus me</button>
  <div id="c" class="card" tabindex="0">Card</div>
  <p id="out"></p>
  <script>
    const b = document.getElementById('b'), o = document.getElementById('out');
    b.addEventListener('transitionend', e => { o.textContent = 'finished: ' + e.propertyName; });
  </script>""",
               """    body { font-family: system-ui, sans-serif; padding: 16px; }
    .btn { padding: .6rem 1.2rem; border: 0; border-radius: 6px; background: #0b3d91; color: #fff; transition: background-color 120ms ease, transform 120ms ease; }
    .btn:hover, .btn:focus-visible { background: #1458c9; transform: translateY(-2px); }
    .card { margin-top: 1rem; width: 8rem; padding: 1rem; border: 1px solid #ccd; border-radius: 10px; transition: transform .2s, box-shadow .2s; }
    .card:hover, .card:focus-within, .card:focus { transform: translateY(-4px); box-shadow: 0 8px 16px rgb(0 0 0 / 20%); }
    @media (prefers-reduced-motion: reduce) { .btn, .card { transition-duration: 0.01ms; } }"""),
            "A blue button that lightens and rises two pixels on hover or keyboard focus, and a card that lifts with a larger shadow. When the button's transition ends, the line below reports which property finished.",
            "The `transitionend` event fires once per transitioned property, so the text shows the last one that completed.",
            expect=[
                "const s = getComputedStyle(document.getElementById('b')); return s.transitionDuration.includes('0.12s') && s.transitionProperty.includes('background-color') && s.transitionProperty.includes('transform')",
                "const c = getComputedStyle(document.getElementById('c')); return c.transitionDuration === '0.2s, 0.2s' && c.transitionProperty === 'transform, box-shadow'",
                "document.getElementById('c').focus(); return new Promise(r => setTimeout(() => r(getComputedStyle(document.getElementById('c')).transform !== 'none'), 400))",
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Putting `transition` only on `:hover`, so the return jumps back.
- `transition: all` animating layout properties unexpectedly.
- Long, bouncy transitions that delay the interface.

## Check your understanding

1. Why should the transition be on the base rule?
2. Which two properties are cheapest to animate?
""",
    links=[(MDN + "Web/CSS/CSS_transitions/Using_CSS_transitions", "Using CSS transitions (MDN Web Docs)"),
           (MDN + "Web/CSS/@media/prefers-reduced-motion", "prefers-reduced-motion (MDN Web Docs)")],
)

L2 = L(
    "Transforms: Translate, Rotate, Scale and Skew",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- apply 2D transforms and combine them,
- set the `transform-origin`,
- explain why transforms do not affect layout,
- use 3D basics: `perspective` and `rotateY` for a flip card.

## Transform functions

`transform` changes how an element is drawn without moving other elements.

| Function | Effect |
|---|---|
| `translate(x, y)` / `translateX()` | move |
| `scale(1.2)` / `scale(x, y)` | resize |
| `rotate(45deg)` | rotate clockwise |
| `skew(10deg)` | slant |

Functions are applied in order, and order matters: `translate(100px) rotate(45deg)` is not the same as `rotate(45deg) translate(100px)` (in the second, the translation happens along the rotated axis). The individual properties `translate`, `rotate` and `scale` also exist, so each can be animated separately.

## Origin

The origin is the pivot: default `50% 50%`. `transform-origin: top left` makes a rotation hinge from the corner.

## No layout impact

A transformed element keeps its original space in the layout; neighbours do not move. This is why transforms are perfect for animation but also why a scaled element can overlap others. A transform also creates a new stacking context (module 6).

## 3D basics

Add `perspective: 800px` to the parent, then `rotateY(180deg)` on the child. With `transform-style: preserve-3d` and `backface-visibility: hidden` on the faces you can build a flip card.

## Step by step: a flip card

1. A `.flip` container with `perspective`.
2. `.inner` with `transform-style: preserve-3d; transition: transform .6s`.
3. Front and back faces with `backface-visibility: hidden`; the back is pre-rotated by 180deg.
4. On hover or focus rotate `.inner` by 180deg.

## Key takeaways

- Transforms draw differently but do not reflow the layout.
- Order matters; `transform-origin` sets the pivot.
- `perspective` and `preserve-3d` enable 3D effects.
""",
    code=[
        C(
            "2D transforms, origin and order",
            pg("Transforms", """  <div class="row">
    <div id="t" class="b">translate</div><div id="s" class="b">scale</div><div id="r" class="b">rotate</div><div id="k" class="b">skew</div>
  </div>
  <div class="row two"><div id="o1" class="b hinge">origin: top left</div><div id="x1" class="b a">T then R</div><div id="x2" class="b c">R then T</div></div>""",
               """    body { font-family: system-ui, sans-serif; padding: 40px 16px; }
    .row { display: flex; gap: 40px; flex-wrap: wrap; margin-bottom: 60px; padding-right: 32px; }
    .b { width: 80px; height: 50px; background: #0b3d91; color: #fff; display: grid; place-items: center; font-size: .8rem; }
    #t { transform: translate(20px, 10px); } #s { transform: scale(1.5); } #r { transform: rotate(20deg); } #k { transform: skew(15deg); }
    .hinge { transform-origin: top left; transform: rotate(15deg); background: #c1121f; }
    .a { transform: translateX(60px) rotate(45deg); background: #1b7f3b; }
    .c { transform: rotate(45deg) translateX(60px); background: #6a1b9a; }"""),
            "Four blue boxes: moved, enlarged, rotated and slanted. A red box rotates around its top-left corner. Two more boxes show that translating then rotating ends in a different place than rotating then translating.",
            "The computed `transform` is a matrix, so you can measure the effect: the translated box shifts by exactly 20px horizontally and 10px vertically.",
            expect=[
                "const m = new DOMMatrix(getComputedStyle(document.getElementById('t')).transform); return m.e === 20 && m.f === 10",
                "const m = new DOMMatrix(getComputedStyle(document.getElementById('s')).transform); return Math.abs(m.a - 1.5) < 0.001 && Math.abs(m.d - 1.5) < 0.001",
                "const r = document.getElementById('r').getBoundingClientRect(); return r.width > 80 && r.height > 50",
                "getComputedStyle(document.getElementById('o1')).transformOrigin === '0px 0px'",
                "const a = document.getElementById('x1').getBoundingClientRect(), c = document.getElementById('x2').getBoundingClientRect(); return Math.abs((a.left + a.width / 2) - (c.left + c.width / 2)) > 5 || Math.abs((a.top + a.height / 2) - (c.top + c.height / 2)) > 5",
                "return document.getElementById('s').offsetWidth === 80",
            ],
            responsive=True,
        ),
        C(
            "A 3D flip card",
            pg("Flip", """  <div class="flip" id="f" tabindex="0" aria-label="Flip card: front shows the question"><div class="inner" id="in"><div class="face front">What is CSS?</div><div class="face back">Cascading Style Sheets</div></div></div>""",
               """    body { font-family: system-ui, sans-serif; padding: 24px; }
    .flip { width: 220px; height: 130px; perspective: 800px; }
    .inner { position: relative; width: 100%; height: 100%; transform-style: preserve-3d; transition: transform .6s; }
    .face { position: absolute; inset: 0; display: grid; place-items: center; backface-visibility: hidden; border-radius: 10px; color: #fff; font-weight: 700; }
    .front { background: #0b3d91; } .back { background: #2a9d8f; transform: rotateY(180deg); }
    .flip:hover .inner, .flip:focus .inner { transform: rotateY(180deg); }
    @media (prefers-reduced-motion: reduce) { .inner { transition: none; } }"""),
            "A blue card reading \"What is CSS?\" that turns around in 3D on hover or keyboard focus to reveal a green back reading \"Cascading Style Sheets\".",
            "Both faces occupy the same place; `backface-visibility: hidden` hides whichever face is turned away.",
            expect=[
                "getComputedStyle(document.getElementById('in')).transformStyle === 'preserve-3d'",
                "document.getElementById('f').focus(); return new Promise(r => setTimeout(() => { const m = new DOMMatrix(getComputedStyle(document.getElementById('in')).transform); r(Math.abs(m.m11 + 1) < 0.05); }, 1000))",
                "getComputedStyle(document.querySelector('.face')).backfaceVisibility === 'hidden'",
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Expecting a scaled element to push neighbours away.
- Transform order mistakes when combining translate and rotate.
- Flip cards with unreadable back faces for keyboard users.

## Check your understanding

1. Why is the transform order important?
2. What does `transform-origin` change?
""",
    links=[(MDN + "Web/CSS/transform", "transform (MDN Web Docs)"),
           (MDN + "Web/CSS/CSS_transforms/Using_CSS_transforms", "Using CSS transforms (MDN Web Docs)")],
)

L3 = L(
    "Keyframe Animations and Performance",
    50,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- define `@keyframes` and apply them with `animation`,
- use iteration count, direction, fill mode and play state,
- build loaders, attention cues and entrance effects,
- keep animations accessible and performant.

## Keyframes

Where a transition goes between two states in response to a change, an **animation** runs on its own, using named **keyframes**:

```css
@keyframes pulse { 0% { transform: scale(1); } 50% { transform: scale(1.1); } 100% { transform: scale(1); } }
.alert-dot { animation: pulse 1.2s ease-in-out infinite; }
```

`from` and `to` are shortcuts for 0% and 100%.

## The animation properties

| Property | Meaning |
|---|---|
| `animation-name` | the `@keyframes` name |
| `animation-duration` | length of one cycle |
| `animation-timing-function` | curve (also applies between keyframes) |
| `animation-delay` | wait before starting |
| `animation-iteration-count` | `1`, `3`, `infinite` |
| `animation-direction` | `normal`, `reverse`, `alternate` |
| `animation-fill-mode` | `forwards` keeps the end state, `backwards` applies the start during the delay, `both` |
| `animation-play-state` | `running` / `paused` |

Shorthand example: `animation: fade-up .5s ease-out both;`.

## Useful patterns

- **Entrance**: fade and slide in with `opacity` and `transform`.
- **Loader**: a rotating border (`animation: spin 1s linear infinite`).
- **Skeleton**: a moving gradient placeholder.
- **Attention**: a short shake or pulse - never on loop for important text.

## Accessibility and safety

- Honour `prefers-reduced-motion: reduce`: disable or minimise.
- Do not flash content more than three times per second (WCAG seizure guideline).
- Provide a way to pause anything that moves for more than five seconds and is not essential (WCAG 2.2.2).
- Do not animate the only way to understand information.

## Performance tips

Animate `transform` and `opacity`; avoid animating layout properties; use `will-change` sparingly and only on elements that actually animate soon.

## Step by step: a loading spinner and a fade-in list

1. Create `@keyframes spin { to { transform: rotate(360deg); } }`.
2. Apply it to a bordered circle with `animation: spin 1s linear infinite`.
3. Create `@keyframes fade-up` from `opacity:0; translateY(12px)`.
4. Give each list item an increasing `animation-delay` using a custom property.
5. Add the reduced-motion override.

## Key takeaways

- Keyframes plus `animation` run independently of state changes.
- Fill mode decides what shows before and after.
- Respect reduced motion; keep animations short and safe.
""",
    code=[
        C(
            "Spinner, entrance animation and fill mode",
            pg("Keyframes", """  <div id="sp" class="spinner" role="status" aria-label="Loading"></div>
  <ul id="list" class="list"><li style="--i:0">First</li><li style="--i:1">Second</li><li style="--i:2">Third</li></ul>
  <p id="out">waiting</p>
  <script>
    document.querySelector('#list li:last-child').addEventListener('animationend', () => { document.getElementById('out').textContent = 'entrance done'; });
  </script>""",
               """    body { font-family: system-ui, sans-serif; padding: 16px; }
    @keyframes spin { to { transform: rotate(360deg); } }
    @keyframes fade-up { from { opacity: 0; transform: translateY(12px); } to { opacity: 1; transform: none; } }
    .spinner { width: 36px; height: 36px; border: 4px solid #cfd8e6; border-top-color: #0b3d91; border-radius: 50%; animation: spin 1s linear infinite; }
    .list { list-style: none; padding: 0; margin: 16px 0; }
    .list li { padding: 8px; border-bottom: 1px solid #ddd; animation: fade-up .1s ease-out both; animation-delay: calc(var(--i) * 40ms); }
    @media (prefers-reduced-motion: reduce) { .spinner { animation-duration: 3s; } .list li { animation: none; } }"""),
            "A blue-topped circle spins continuously. Three list rows fade and slide in one after the other. When the last one finishes, the text changes to \"entrance done\".",
            "`animation-fill-mode: both` keeps each row invisible during its delay and fully visible afterwards.",
            expect=[
                "const s = getComputedStyle(document.getElementById('sp')); return s.animationName === 'spin' && s.animationIterationCount === 'infinite' && s.animationDuration === '1s'",
                "const l = getComputedStyle(document.querySelector('#list li:last-child')); return l.animationName === 'fade-up' && l.animationFillMode === 'both' && l.animationDelay === '0.08s'",
                "return new Promise(r => setTimeout(() => r(document.getElementById('out').textContent === 'entrance done'), 700))",
                "return new Promise(r => setTimeout(() => { const m = getComputedStyle(document.getElementById('sp')).transform; r(m !== 'none'); }, 200))",
            ],
            responsive=True,
        ),
        C(
            "Pausing an animation with animation-play-state",
            pg("Pause", """  <div id="dot" class="dot"></div>
  <button id="t" type="button" aria-pressed="false">Pause animation</button>
  <script>
    const dot = document.getElementById('dot'), t = document.getElementById('t');
    t.addEventListener('click', () => { const paused = dot.style.animationPlayState !== 'paused'; dot.style.animationPlayState = paused ? 'paused' : 'running'; t.setAttribute('aria-pressed', String(paused)); t.textContent = paused ? 'Resume animation' : 'Pause animation'; });
  </script>""",
               """    body { font-family: system-ui, sans-serif; padding: 16px; }
    @keyframes bounce { from { transform: translateY(0); } to { transform: translateY(40px); } }
    .dot { width: 24px; height: 24px; background: #c1121f; border-radius: 50%; animation: bounce .8s ease-in-out infinite alternate; margin-bottom: 60px; }
    @media (prefers-reduced-motion: reduce) { .dot { animation: none; } }"""),
            "A red dot bounces up and down. A button pauses and resumes it, giving users control over motion (WCAG 2.2.2).",
            "`animation-play-state: paused` freezes the animation exactly where it is.",
            expect=[
                "getComputedStyle(document.getElementById('dot')).animationDirection === 'alternate'",
                "document.getElementById('t').click(); return getComputedStyle(document.getElementById('dot')).animationPlayState === 'paused' && document.getElementById('t').getAttribute('aria-pressed') === 'true'",
                "document.getElementById('t').click(); document.getElementById('t').click(); return getComputedStyle(document.getElementById('dot')).animationPlayState === 'running'",
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Infinite animations on large areas that distract readers.
- Forgetting `animation-fill-mode`, so elements flash back to their start state.
- Animating `height`/`top` and causing jank.

## Check your understanding

1. When would you choose a keyframe animation over a transition?
2. Name two accessibility requirements for motion.
""",
    links=[(MDN + "Web/CSS/CSS_animations/Using_CSS_animations", "Using CSS animations (MDN Web Docs)"),
           (MDN + "Web/CSS/animation-fill-mode", "animation-fill-mode (MDN Web Docs)")],
)

PRACTICE = L(
    "Practice: Motion (Three Levels)",
    55,
    r"""
## How to use this lesson

Build each example, test it with the keyboard and with reduced motion enabled.

## Level 1 - Beginner: hover button

A button whose background and elevation change over 150ms on hover and focus.

## Level 2 - Intermediate: menu icon

A "hamburger" icon that turns into an X with transforms when toggled.

## Level 3 - Advanced: skeleton loader

A placeholder card with a shimmering gradient animation that stops under reduced motion.
""",
    code=[
        C(
            "Level 1 solution",
            pg("Hover", """  <button id="b" type="button">Save</button>""",
               "    button { padding: .6rem 1.2rem; border: 0; border-radius: 6px; background: #0b3d91; color: #fff; transition: background-color 150ms, box-shadow 150ms; }\n    button:hover, button:focus-visible { background: #1458c9; box-shadow: 0 4px 10px rgb(0 0 0 / 25%); }\n    @media (prefers-reduced-motion: reduce) { button { transition: none; } }"),
            "A button that lightens and gains a shadow on hover and focus.",
            expect=["getComputedStyle(document.getElementById('b')).transitionDuration === '0.15s, 0.15s'"],
            responsive=True,
        ),
        C(
            "Level 2 solution",
            pg("Burger", """  <button id="m" class="m" type="button" aria-label="Menu" aria-expanded="false"><span></span><span></span><span></span></button>
  <script>
    const m = document.getElementById('m');
    m.addEventListener('click', () => { const o = m.getAttribute('aria-expanded') === 'true'; m.setAttribute('aria-expanded', String(!o)); });
  </script>""",
               """    .m { width: 44px; height: 44px; border: 0; background: #0b3d91; border-radius: 8px; display: grid; align-content: center; gap: 6px; padding: 0 10px; }
    .m span { height: 3px; background: #fff; transition: transform .25s, opacity .25s; }
    .m[aria-expanded='true'] span:nth-child(1) { transform: translateY(9px) rotate(45deg); }
    .m[aria-expanded='true'] span:nth-child(2) { opacity: 0; }
    .m[aria-expanded='true'] span:nth-child(3) { transform: translateY(-9px) rotate(-45deg); }
    @media (prefers-reduced-motion: reduce) { .m span { transition: none; } }"""),
            "A blue square button with three bars that morph into an X when activated.",
            expect=["const m = document.getElementById('m'); m.click(); return new Promise(r => setTimeout(() => r(getComputedStyle(m.children[1]).opacity === '0' && getComputedStyle(m.children[0]).transform !== 'none'), 500))"],
            responsive=True,
        ),
        C(
            "Level 3 solution",
            pg("Skeleton", """  <div id="sk" class="sk" role="status" aria-label="Loading content"><div class="line w1"></div><div class="line w2"></div></div>""",
               """    @keyframes shimmer { to { background-position: -200% 0; } }
    .sk { width: 260px; padding: 12px; border: 1px solid #ddd; border-radius: 8px; }
    .line { height: 14px; margin: 8px 0; border-radius: 4px; background: linear-gradient(90deg, #e6e6e6 25%, #f5f5f5 50%, #e6e6e6 75%); background-size: 200% 100%; animation: shimmer 1.4s linear infinite; }
    .w1 { width: 90%; } .w2 { width: 60%; }
    @media (prefers-reduced-motion: reduce) { .line { animation: none; } }"""),
            "Two grey placeholder lines with a light band sweeping across them, as used while content loads.",
            expect=["const l = getComputedStyle(document.querySelector('.line')); return l.animationName === 'shimmer' || l.animationName === 'none'", "document.getElementById('sk').getAttribute('role') === 'status'"],
            responsive=True,
        ),
    ],
)

ASSESS = L(
    "Module 10 Quiz and Assignment",
    45,
    r"""
## About this assessment

Complete the quiz and the assignment.
""",
    quiz=[
        Q("mcq", "Which two properties are cheapest to animate?", 1, "transform and opacity.", options=["width and height", "transform and opacity", "margin and padding", "top and left"]),
        Q("mcq", "Which property keeps the end state after an animation finishes?", 2, "animation-fill-mode: forwards or both.", options=["animation-direction", "animation-delay", "animation-fill-mode", "animation-name"]),
        Q("truefalse", "A transformed element's original space in the layout is removed.", False, "Transforms do not affect layout."),
        Q("multi", "Which are valid timing functions?", [0, 1, 3], "ease, linear and cubic-bezier() are timing functions.", options=["ease", "linear", "bounce", "cubic-bezier(.4,0,.2,1)"]),
        Q("short", "Which media query checks that the user wants less motion?", "prefers-reduced-motion", "`prefers-reduced-motion: reduce`."),
        Q("fill", "The at-rule that defines the steps of an animation is @____.", "keyframes", "`@keyframes`."),
        Q("output", "`transition: opacity .3s .1s` - after how many seconds does the change start?", "0.1", "The second time value is the delay."),
        Q("debug", "A hover card jumps back instantly when the pointer leaves. What is the likely cause?", "The transition is declared only on :hover", "Put the transition on the base rule."),
    ],
    assignment=A(
        "Build an interactive feature panel",
        "Build a feature panel with a flip card, an entrance animation and a pause control, accessible to keyboard users and respecting reduced motion.",
        ["A flip card revealing text on hover and focus.",
         "List items with a staggered entrance animation (fill mode both).",
         "A pause/resume control with `aria-pressed` for an infinite animation.",
         "A `prefers-reduced-motion` block that disables the infinite animation and flip transition.",
         "Only `transform` and `opacity` animate."],
        [("Flip card correctness", 25), ("Entrance animation and stagger", 20), ("Pause control and ARIA", 20), ("Reduced motion support", 20), ("Performance choices", 15)],
        ["Use `animation-delay: calc(var(--i) * 80ms)`.", "Test in devtools with reduced motion emulation."],
        C(
            "Assignment reference solution",
            pg("Panel", """  <main>
    <div class="flip" id="f" tabindex="0"><div class="inner"><div class="face front">Front</div><div class="face back">Back</div></div></div>
    <ul class="feat" id="feat"><li style="--i:0">Fast</li><li style="--i:1">Accessible</li><li style="--i:2">Responsive</li></ul>
    <div id="pulse" class="pulse" aria-hidden="true"></div>
    <button id="pause" type="button" aria-pressed="false">Pause pulse</button>
  </main>
  <script>
    const p = document.getElementById('pulse'), b = document.getElementById('pause');
    b.addEventListener('click', () => { const s = b.getAttribute('aria-pressed') !== 'true'; p.style.animationPlayState = s ? 'paused' : 'running'; b.setAttribute('aria-pressed', String(s)); b.textContent = s ? 'Resume pulse' : 'Pause pulse'; });
  </script>""",
               """    body { font-family: system-ui, sans-serif; padding: 16px; }
    .flip { width: 200px; height: 110px; perspective: 700px; }
    .inner { position: relative; width: 100%; height: 100%; transform-style: preserve-3d; transition: transform .5s; }
    .face { position: absolute; inset: 0; display: grid; place-items: center; backface-visibility: hidden; color: #fff; border-radius: 10px; }
    .front { background: #0b3d91; } .back { background: #2a9d8f; transform: rotateY(180deg); }
    .flip:hover .inner, .flip:focus .inner { transform: rotateY(180deg); }
    @keyframes rise { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: none; } }
    @keyframes pulse { 50% { transform: scale(1.15); opacity: .7; } }
    .feat { list-style: none; padding: 0; margin: 16px 0; }
    .feat li { padding: 6px 0; animation: rise .4s ease-out both; animation-delay: calc(var(--i) * 80ms); }
    .pulse { width: 24px; height: 24px; border-radius: 50%; background: #c1121f; animation: pulse 1.5s ease-in-out infinite; margin-bottom: 12px; }
    @media (prefers-reduced-motion: reduce) { .inner { transition: none; } .feat li { animation: none; } .pulse { animation: none; } }"""),
            "A blue flip card that turns over on hover or focus, three list items that fade in one after another, a pulsing red dot and a button that pauses and resumes the pulse.",
            expect=["getComputedStyle(document.querySelector('.inner')).transformStyle === 'preserve-3d'",
                    "const l = getComputedStyle(document.querySelector('#feat li:nth-child(3)')); return l.animationName === 'rise' && l.animationFillMode === 'both' && l.animationDelay === '0.16s'",
                    "document.getElementById('pause').click(); return getComputedStyle(document.getElementById('pulse')).animationPlayState === 'paused' && document.getElementById('pause').getAttribute('aria-pressed') === 'true'",
                    "document.getElementById('pause').click(); document.getElementById('pause').click(); return getComputedStyle(document.getElementById('pulse')).animationPlayState === 'running'",
                    "const css = document.querySelector('style').textContent; return css.includes('prefers-reduced-motion: reduce') && !/transition:[^;]*(width|height|margin|top|left)/.test(css)",
                    {"js": "return document.documentElement.scrollWidth <= innerWidth", "at": "mobile"}],
            responsive=True,
        ),
    ),
)

MODULE = MOD(
    "Transitions, Transforms and Animations",
    "Smooth state changes with transitions, 2D and 3D transforms, keyframe animations, accessibility and performance.",
    [L1, L2, L3], PRACTICE, ASSESS,
)
