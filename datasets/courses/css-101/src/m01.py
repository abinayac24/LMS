"""CSS-101 Module 1: Introduction to CSS and Styling Fundamentals."""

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
    "What CSS Is and Three Ways to Add It: Inline, Internal and External",
    40,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- explain what CSS does and how a rule is written,
- add CSS to a page in three ways and choose between them,
- read the browser's computed styles with the developer tools,
- state why external stylesheets are the professional default.

## What CSS does

HTML says *what* content is. **CSS** (Cascading Style Sheets) says *how it looks*: colour, fonts, spacing, size and position. Because the two are separate, the same HTML can
be restyled by changing only the stylesheet, and one stylesheet can style hundreds of pages.

A CSS **rule** has a **selector** (which elements) and a **declaration block** of `property: value;` pairs:

```css
h1 {
  color: navy;
  font-size: 2rem;
}
```

`h1` is the selector; `color` and `font-size` are properties; `navy` and `2rem` are values. Each declaration ends with a semicolon.

## Three ways to add CSS

| Way | How | When |
|---|---|---|
| Inline | `style="color: red"` on one element | Quick tests; email templates; dynamic values from scripts |
| Internal | A `<style>` element in the `<head>` | A single-page demo (these lessons use it so every example is one file) |
| External | `<link rel="stylesheet" href="styles.css">` | **Real sites.** Cached by the browser and shared by every page |

Inline styles are hard to maintain (the style is mixed into the content) and hard to override. External stylesheets keep the design in one place: change a colour once and
every page follows. The browser downloads `styles.css` once and reuses it from its cache.

## Seeing what the browser actually applies

Open DevTools (F12), select an element in the *Elements* panel and look at the **Styles** pane: it lists every rule that matches, the order, crossed-out declarations that lost, and
the **Computed** tab with the final value of every property. In JavaScript `getComputedStyle(element).color` returns the final value, always in a standard form such as `rgb(0, 0, 128)`.

## Step by step: style a page three ways

1. Create `index.html` with a heading and two paragraphs.
2. Add an inline `style` to the heading.
3. Move the rule into a `<style>` block in the head and remove the inline style.
4. Move the rules into `styles.css` and link it. Reload: nothing visibly changes, and that is the point.
5. Open DevTools and find the rule's file name and line number in the Styles pane.

## Real-world connection

Every production site loads one or more external stylesheets, often minified and fingerprinted (`styles.3f9a1.css`) so that browsers cache them safely. Email HTML is the exception: many email programs
ignore `<style>` blocks, so inline styles are used there.

## Key takeaways

- CSS separates presentation from content; a rule is selector plus declarations.
- Inline for tests and emails, internal for demos, external for real projects.
- Use the Styles and Computed panes to see what is applied and why.
""",
    code=[
        C(
            "The same heading styled inline, internally and externally",
            pg("Three ways", """  <h1 id="inline" style="color: crimson;">Inline style</h1>
  <h1 id="internal">Internal style</h1>
  <h1 id="external">External style</h1>
  <p id="note">Each heading above is coloured by a different method.</p>""",
               "    #internal { color: darkgreen; }",
               '\n  <link rel="stylesheet" href="styles.css">'),
            "Three headings: the first is crimson (inline style), the second dark green (the style block) and the third dark blue (the linked styles.css file).",
            "Open the Styles pane for each heading: the first shows `element.style`, the second a rule from the `<style>` element and the third a rule from `styles.css`.",
            extra_files={"styles.css": "#external { color: darkblue; }"},
            expect=[
                "getComputedStyle(document.getElementById('inline')).color === 'rgb(220, 20, 60)'",
                "getComputedStyle(document.getElementById('internal')).color === 'rgb(0, 100, 0)'",
                "getComputedStyle(document.getElementById('external')).color === 'rgb(0, 0, 139)'",
                "document.getElementById('inline').style.color === 'crimson'",
                "[...document.styleSheets].length === 2",
            ],
            responsive=True,
        ),
        C(
            "Reading the computed value in the console",
            pg("Computed styles", """  <p id="p">The browser converts every colour to rgb().</p>
  <p id="out"></p>
  <script>
    const cs = getComputedStyle(document.getElementById('p'));
    document.getElementById('out').textContent = cs.color + ' | ' + cs.fontSize + ' | ' + cs.display;
  </script>""", "    #p { color: teal; font-size: 1.25rem; }"),
            "A styled sentence and below it the line \"rgb(0, 128, 128) | 20px | block\".",
            "`1.25rem` becomes `20px` because the default root font size is 16px. The computed value is always absolute.",
            expect=["document.getElementById('out').textContent === 'rgb(0, 128, 128) | 20px | block'"],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Forgetting the semicolon between declarations (the next declaration is then ignored).
- Writing `colour` instead of `color` (CSS uses American spelling).
- Spending hours on inline styles that an external rule cannot override.

## Check your understanding

1. Why do real sites use external stylesheets?
2. Which DevTools tab shows the final value after all rules are applied?
""",
    links=[(MDN + "Learn_web_development/Core/Styling_basics", "CSS styling basics (MDN Web Docs)"),
           (MDN + "Learn_web_development/Core/Styling_basics/What_is_CSS", "What is CSS? (MDN Web Docs)")],
)

L2 = L(
    "The Cascade and Inheritance: Which Rule Wins",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- explain the three forces of the cascade: origin, specificity and order,
- predict which of two conflicting rules applies,
- distinguish inherited from non-inherited properties,
- use `inherit`, `initial` and `unset` deliberately.

## Many rules, one value

A single element can match several rules, even from different files, and they may disagree about `color`. The browser must pick exactly one. The algorithm is
called the **cascade** and it considers, in order:

1. **Origin and importance**: browser defaults < author styles < `!important` author styles (and the reverse for user preferences).
2. **Specificity**: how precisely the selector targets the element (next module): ID beats class beats element.
3. **Order**: when everything else is equal, the *later* rule wins.

So with two equally specific rules, the one lower in the stylesheet wins. That is why a stylesheet linked after a framework's stylesheet can override it.

```css
p { color: blue; }
p { color: green; }   /* wins: same specificity, later */
```

## Inheritance

Some properties are passed from parent to child automatically: `color`, `font-family`, `font-size`, `line-height`, `text-align`, `visibility`. Others, such as `border`, `margin`, `padding`
and `background`, are **not** inherited (you would not want every child to get its parent's border). Inheritance is why setting `font-family` on `body` styles the whole page.

Three keywords control it:

- `inherit`: take the parent's value (forces inheritance for a non-inherited property).
- `initial`: use the property's specification default.
- `unset`: behave as `inherit` for inherited properties and `initial` for the others.

## !important

`!important` after a value lifts a declaration above normal rules. It is a last resort: when two `!important` declarations collide you are back to specificity and order, and the codebase becomes hard to
reason about. Prefer fixing the selector.

## Step by step: predict, then check

1. Write `p { color: blue; }` and a later `p { color: green; }`; predict the colour; check with DevTools.
2. Add `.warn { color: red; }` and give a paragraph that class: which wins and why?
3. Set `font-family` on `body` and check a nested `span` in the Computed pane.
4. Set `border: 1px solid` on a `div` and see that its paragraph has no border.

## Real-world connection

When a brand colour will not apply, the cause is almost always a more specific rule or one that comes later. Knowing the cascade turns an hour of guessing into a minute of reading the Styles pane.

## Key takeaways

- Origin and importance, then specificity, then order decide conflicts.
- Text properties inherit, box properties do not.
- Use `inherit`/`initial`/`unset` rather than copying values; avoid `!important`.
""",
    code=[
        C(
            "Order, class and inheritance",
            pg("Cascade", """  <div id="box">
    <p id="a">Plain paragraph (later rule wins).</p>
    <p id="b" class="warn">Warning paragraph (class beats element).</p>
    <p id="c">Inherits font and colour from the box, but not its border.</p>
  </div>""", """    #box { font-family: Georgia, serif; color: #333; border: 2px solid #333; padding: 1rem; }
    p { color: blue; }
    p { color: green; }
    .warn { color: red; }"""),
            "A bordered box with three paragraphs in a serif font. The first and third are green, the second is red. Only the box has a border.",
            "`p { color: green }` comes after `p { color: blue }` and wins by order. `.warn` is more specific than `p`, so it beats both. The box's `color: #333` is overridden for paragraphs by the `p` rule but its `font-family` is inherited.",
            expect=[
                "getComputedStyle(document.getElementById('a')).color === 'rgb(0, 128, 0)'",
                "getComputedStyle(document.getElementById('b')).color === 'rgb(255, 0, 0)'",
                "getComputedStyle(document.getElementById('c')).fontFamily.startsWith('Georgia')",
                "getComputedStyle(document.getElementById('c')).borderTopWidth === '0px'",
                "getComputedStyle(document.getElementById('box')).borderTopWidth === '2px'",
            ],
            responsive=True,
        ),
        C(
            "inherit, initial, unset and !important",
            pg("Keywords", """  <div id="parent"><p id="i">inherit</p><p id="n">initial</p><p id="u">unset</p><p id="imp" class="x">important</p></div>""",
               """    #parent { color: purple; border: 3px solid purple; }
    #i { border: inherit; }
    #n { color: initial; }
    #u { color: unset; border: unset; }
    #imp { color: orange !important; }
    .x { color: black; }
    p#imp { color: black; }"""),
            "Four paragraphs in a purple-bordered box: \"inherit\" has its own purple border, \"initial\" is black text, \"unset\" is purple with no border and \"important\" is orange.",
            "`border` is not inherited normally, but `inherit` forces it. `unset` on `color` inherits (purple) and on `border` resets to the default (none). The `!important` rule beats the more specific `p#imp` rule.",
            expect=[
                "getComputedStyle(document.getElementById('i')).borderTopWidth === '3px'",
                "getComputedStyle(document.getElementById('n')).color === 'rgb(0, 0, 0)'",
                "getComputedStyle(document.getElementById('u')).color === 'rgb(128, 0, 128)' && getComputedStyle(document.getElementById('u')).borderTopWidth === '0px'",
                "getComputedStyle(document.getElementById('imp')).color === 'rgb(255, 165, 0)'",
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Using `!important` to fix a specificity problem; it only postpones it.
- Expecting `border` or `margin` to be inherited.
- Overriding a rule in a file that loads *before* the one you want to beat.

## Check your understanding

1. Two rules have the same specificity. Which wins?
2. Which of `color`, `margin`, `font-size`, `background` are inherited?
""",
    links=[(MDN + "Learn_web_development/Core/Styling_basics/Handling_conflicts", "Handling conflicts: the cascade (MDN Web Docs)"),
           (MDN + "Web/CSS/CSS_cascade/Inheritance", "Inheritance (MDN Web Docs)")],
)

L3 = L(
    "Values and Units: px, rem, em, %, vw and Comments",
    40,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- choose between absolute and relative units,
- convert rem and em values to pixels,
- use percentages and viewport units,
- write comments and organise a stylesheet.

## Absolute and relative lengths

| Unit | Relative to | Typical use |
|---|---|---|
| `px` | The device pixel grid (absolute) | Borders, fine details |
| `rem` | The root element's font size (16px by default) | Font sizes and spacing that should scale with user settings |
| `em` | The current element's font size (or its parent's for `font-size`) | Component-local spacing |
| `%` | The parent's corresponding property | Widths in fluid layouts |
| `vw` / `vh` | 1% of the viewport width / height | Full-screen sections, fluid type |
| `ch` | Width of the digit 0 | Readable text widths (`max-width: 65ch`) |

Using `rem` for text respects the browser's font-size setting: a visitor who sets a larger default gets larger text. `px` font sizes ignore it, which is an accessibility problem. A good rule: **`rem` for fonts and spacing, `px` for borders, `%`/`fr` for layout widths.**

## Other value types

Colours (`red`, `#0b5394`, `rgb(11 83 148)`, `hsl(210 86% 31%)`), numbers (`line-height: 1.5`, unitless), keywords (`auto`, `none`), strings and URLs (`url("a.png")`), functions such as `calc(100% - 2rem)`, `min()`, `max()` and `clamp()`.

`clamp(min, preferred, max)` gives fluid sizes with limits: `font-size: clamp(1rem, 2.5vw, 2rem)`.

## Comments and structure

Comments are `/* ... */` and may span lines. Use them to section a stylesheet: base styles, layout, components, utilities. Put general rules first and specific ones later so the cascade works for you.

## Step by step: scale a page

1. Set `html { font-size: 100%; }` (do not set px).
2. Use `rem` for headings and paragraph margins.
3. Set a `max-width: 65ch` on a text block.
4. Use `clamp()` for the main heading.
5. Increase the browser's default font size (Settings, Appearance) and see the page scale.

## Real-world connection

Design systems define a spacing scale in rem (0.25rem, 0.5rem, 1rem...) so every margin in the product follows the same rhythm; this is also what makes zoom and user font settings work.

## Key takeaways

- `rem` for type and spacing, `px` for hairlines, `%`, `vw` and `ch` for flexible widths.
- `clamp()` makes fluid values with safe limits.
- Comments organise a stylesheet; general rules first.
""",
    code=[
        C(
            "Units in action: rem, em, %, vw, ch and clamp",
            pg("Units", """  <div id="wrap">
    <h1 id="h">Units</h1>
    <p id="rem">1.5rem font</p>
    <p id="em">2em of its own font size margin</p>
    <div id="half">50% of the wrapper</div>
    <p id="measure">A readable line length of about sixty-five characters is a good target for body text in articles.</p>
  </div>""",
               """    html { font-size: 100%; }
    #wrap { width: 600px; }
    #h { font-size: clamp(1.5rem, 4vw, 3rem); }
    #rem { font-size: 1.5rem; }
    #em { font-size: 1.25rem; margin-left: 2em; }
    #half { width: 50%; background: #cde; }
    #measure { max-width: 30ch; }
    /* the wrapper keeps the percentage example predictable */"""),
            "A heading, a paragraph in 24px text, a paragraph indented by 40px, a pale blue bar exactly half the width of its 600px wrapper and a paragraph whose lines are at most about 30 characters wide.",
            "`2em` on `margin-left` is 2 x the element's own font size (1.25rem = 20px), so 40px. The heading size is `4vw` clamped between 24px and 48px: at a 1280px viewport 4vw is 51px, so the clamp limit 48px applies.",
            expect=[
                "getComputedStyle(document.getElementById('rem')).fontSize === '24px'",
                "getComputedStyle(document.getElementById('em')).marginLeft === '40px'",
                "document.getElementById('half').getBoundingClientRect().width === 300",
                "getComputedStyle(document.getElementById('h')).fontSize === '48px'",
                {"js": "return getComputedStyle(document.getElementById('h')).fontSize === '24px'", "at": "mobile"},
                "document.getElementById('measure').getBoundingClientRect().width < 300",
            ],
            responsive=False,
        ),
    ],
    after="""
## Common mistakes

- Setting `html { font-size: 62.5% }` tricks without understanding the effect on user settings.
- Using `vh` for mobile full-height layouts without considering browser toolbars (use `dvh`).
- Unitless zero is fine (`margin: 0`) but other numbers without units are invalid (`margin: 10`).

## Check your understanding

1. How many pixels is `1.5rem` with the default root size?
2. Why are `rem` font sizes friendlier than `px`?
""",
    links=[(MDN + "Learn_web_development/Core/Styling_basics/Values_and_units", "Values and units (MDN Web Docs)"),
           (MDN + "Web/CSS/clamp", "clamp() (MDN Web Docs)")],
)

PRACTICE = L(
    "Practice: Linking, Cascading and Measuring (Three Levels)",
    50,
    r"""
## How to use this lesson

Build each page, use DevTools to check the applied styles and compare with the solution.

## Level 1 - Beginner: style a profile page

Use an internal stylesheet to give the `body` a font family, the `h1` a colour and the paragraphs a line height of 1.6.

**Success criteria:** computed styles match.

## Level 2 - Intermediate: resolve conflicts

Write three rules for the same paragraph (element, class, order) and predict the winner before checking.

**Success criteria:** the class rule wins over the element rule regardless of order.

## Level 3 - Advanced: a fluid type scale

Create a heading and paragraph scale in `rem`, use `clamp()` for the heading and limit the line length with `ch`.

**Success criteria:** heading is clamped; text block `max-width` in `ch`.
""",
    code=[
        C(
            "Level 1 solution",
            pg("Profile", """  <h1>Asha Verma</h1><p>Student of web development.</p><p>Loves clean layouts.</p>""",
               "    body { font-family: Arial, sans-serif; }\n    h1 { color: #0b5394; }\n    p { line-height: 1.6; }"),
            "A blue heading and two relaxed paragraphs in Arial.",
            expect=["getComputedStyle(document.body).fontFamily.startsWith('Arial')", "getComputedStyle(document.querySelector('h1')).color === 'rgb(11, 83, 148)'",
                    "parseFloat(getComputedStyle(document.querySelector('p')).lineHeight) / parseFloat(getComputedStyle(document.querySelector('p')).fontSize) === 1.6"],
            responsive=True,
        ),
        C(
            "Level 2 solution",
            pg("Conflicts", """  <p id="p" class="special">Which colour am I?</p>""",
               "    .special { color: purple; }\n    p { color: orange; }\n    p { color: green; }"),
            "A purple sentence: the class rule beats both element rules even though they come later.",
            expect=["getComputedStyle(document.getElementById('p')).color === 'rgb(128, 0, 128)'"],
            responsive=True,
        ),
        C(
            "Level 3 solution",
            pg("Type scale", """  <h1>Fluid heading</h1><p>Body text with a comfortable line length that does not stretch across very wide screens, which makes reading easier for everyone.</p>""",
               "    html { font-size: 100%; }\n    h1 { font-size: clamp(1.75rem, 5vw, 3rem); margin: 0 0 1rem; }\n    p { font-size: 1.125rem; max-width: 60ch; line-height: 1.6; }"),
            "A large heading that scales with the window and a paragraph no wider than 60 characters.",
            expect=["getComputedStyle(document.querySelector('h1')).fontSize === '48px'",
                    {"js": "return getComputedStyle(document.querySelector('h1')).fontSize === '28px'", "at": "mobile"},
                    "getComputedStyle(document.querySelector('p')).maxWidth.endsWith('px') && parseFloat(getComputedStyle(document.querySelector('p')).maxWidth) > 400"],
            responsive=True,
        ),
    ],
)

ASSESS = L(
    "Module 1 Quiz and Assignment",
    45,
    r"""
## About this assessment

Complete the quiz and the assignment, then compare with the answer key.
""",
    quiz=[
        Q("mcq", "Which part of a rule decides which elements it applies to?", 0, "The selector.", options=["Selector", "Property", "Value", "Comment"]),
        Q("truefalse", "A later rule always beats an earlier one.", False, "Only when specificity and importance are equal."),
        Q("mcq", "Which way of adding CSS is best for a real multi-page site?", 2, "External stylesheets are cached and shared.", options=["Inline", "Internal", "External", "JavaScript only"]),
        Q("multi", "Which properties are inherited by default?", [0, 2], "`color` and `font-family` inherit; `border` and `margin` do not.", options=["color", "border", "font-family", "margin"]),
        Q("short", "Which unit is relative to the root element's font size?", "rem", "`rem` = root em."),
        Q("fill", "The CSS function that sets a value between a minimum and maximum is ____().", "clamp", "`clamp(min, preferred, max)`."),
        Q("output", "With the default root size, how many pixels is `2rem`?", "32px", "2 x 16."),
        Q("debug", "`p { color: blue }` is ignored because the line above ends `color: red` with no semicolon... what is the problem?", "Missing semicolon", "A missing semicolon breaks the next declaration."),
    ],
    assignment=A(
        "Style a restaurant menu page three ways",
        "Create a menu page and apply the three methods of adding CSS, then resolve a deliberate conflict.",
        ["Link an external stylesheet that sets the page font and heading colour.",
         "Add an internal `<style>` rule that changes one heading to a different colour; explain which rule wins.",
         "Add one inline style to a price span (a bold colour).",
         "Use `rem` for font sizes and `max-width` in `ch` for the text column.",
         "Include a comment that sections the stylesheet; DevTools shows no errors."],
        [("Three methods used correctly", 30), ("Cascade handled and understood", 25), ("Units chosen well", 20), ("Readability and comments", 15), ("No errors", 10)],
        ["Check the order of <link> and <style>.", "Use the Computed pane to confirm."],
        C(
            "Assignment reference solution",
            pg("Cafe menu", """  <main>
    <h1>Zen Cafe Menu</h1>
    <h2 id="special">Today's special</h2>
    <p>Masala dosa with coconut chutney <span id="price" style="color: #b00020; font-weight: 700;">Rs 90</span></p>
    <p id="desc">All dishes are made fresh every morning from local ingredients.</p>
  </main>""",
               "    /* internal rules */\n    #special { color: darkgreen; }",
               '\n  <link rel="stylesheet" href="menu.css">'),
            "A cafe menu: a dark blue main heading, a dark green \"Today's special\" heading (internal rule beats external), a bold crimson price and a text column limited to 40 characters.",
            "The internal rule comes after the link and has the same specificity as the external one, so it wins by order.",
            extra_files={"menu.css": "/* base styles */\nbody { font-family: Georgia, serif; font-size: 1.125rem; }\nh1, h2 { color: #0b3d91; }\nh2 { margin-top: 2rem; }\n#desc { max-width: 40ch; }\n#special { color: orange; }\n"},
            expect=["getComputedStyle(document.querySelector('h1')).color === 'rgb(11, 61, 145)'",
                    "getComputedStyle(document.getElementById('special')).color === 'rgb(0, 100, 0)'",
                    "document.getElementById('price').style.fontWeight === '700'",
                    "getComputedStyle(document.body).fontFamily.startsWith('Georgia') && getComputedStyle(document.body).fontSize === '18px'",
                    "document.getElementById('desc').getBoundingClientRect().width < 450",
                    "[...document.styleSheets].length === 2"],
            responsive=True,
        ),
    ),
)

MODULE = MOD(
    "Introduction to CSS and Styling Fundamentals",
    "What CSS is, three ways to add it, the cascade and inheritance, and values and units.",
    [L1, L2, L3], PRACTICE, ASSESS,
)
