"""BST-101 Module 1: Introduction to Bootstrap and Installation."""

from h import A, BS_HEAD, BS_SCRIPT, C, L, MOD, Q, page

BS = "https://getbootstrap.com/docs/5.3/"
MDN = "https://developer.mozilla.org/en-US/docs/"

# The literal CDN markup shown to the learner in the installation lesson (same strings the examples use).
CDN_SNIPPET = "```html\n" + BS_HEAD + "\n...\n" + BS_SCRIPT + "\n```"

L1 = L(
    "What Bootstrap Is and How It Builds on HTML and CSS",
    35,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- explain what Bootstrap is, what it contains and what problem it solves,
- distinguish the four kinds of things Bootstrap gives you: reset, layout, components and utilities,
- decide when Bootstrap is a good choice and when plain CSS is better,
- recognise that every Bootstrap class is ordinary CSS that you could have written yourself.

## A toolkit made of HTML and CSS

Bootstrap is a free, open-source front-end toolkit. It is a single stylesheet (and an optional script) that you load
into a page. The stylesheet contains thousands of ready-made CSS rules, each attached to a **class name**. When you
add a class such as `btn` or `p-3` to an element, the browser applies the rules that Bootstrap wrote for that name.
That is all Bootstrap does: it is not a new language, it does not replace HTML and it does not need a build tool.
You write the same elements you already know (`<button>`, `<form>`, `<table>`) and add classes to them.

If you have taken HTML-101 and CSS-101 you will recognise every idea in this course, because Bootstrap is built from
them: selectors, the box model, flexbox, CSS grid, custom properties and media queries. If you have not, you can still
follow this course. Each lesson explains what a class does in plain CSS terms, and the HTML-101 and CSS-101 courses
are an optional (not required) way to go deeper on the foundations.

## Why teams use a framework

Imagine a school portal with a login page, a timetable, a fees table, a contact form and an admin dashboard. Without
a shared system, every developer invents their own button colour, their own spacing and their own breakpoint for the
mobile menu. The result looks inconsistent and every screen is a fresh round of cross-browser testing.
Bootstrap solves three problems at once:

1. **Consistency.** All buttons, forms and cards share one design language, one set of spacing steps and one colour
   palette.
2. **Speed.** A responsive three-column layout is three class names instead of thirty lines of CSS.
3. **Tested behaviour.** The interactive components (modal, dropdown, collapse, carousel) already handle keyboard
   focus, ARIA attributes and touch input, which are easy to get wrong when written by hand.

## The four layers of Bootstrap

| Layer | What it gives you | Example classes |
|---|---|---|
| **Reboot (reset)** | Sensible defaults for plain elements: `box-sizing: border-box`, a system font stack, consistent margins | (applies automatically to `h1`, `p`, `table` ...) |
| **Layout** | Containers, the 12-column grid, breakpoints | `container`, `row`, `col-md-6` |
| **Components** | Pre-designed interface parts, some with JavaScript | `btn`, `card`, `navbar`, `modal`, `alert` |
| **Utilities** | Single-purpose classes for spacing, colour, display, flex, borders | `p-3`, `text-center`, `bg-light`, `d-flex` |

A useful way to think about it: *layout* decides where things go, *components* decide what common things look like,
and *utilities* let you adjust the details without opening a CSS file. Later modules study each layer in depth;
this module gets you to a working page, and the next two cover containers, the grid, typography, colours and utilities.

## Everything is just a CSS rule

The key mental model of this course: **a Bootstrap class is a CSS rule with a short name.** The class `p-3` means
"padding: 1rem" (Bootstrap's spacing scale makes step 3 equal to `1rem`). The class `text-center` means
`text-align: center`. The class `btn-primary` sets several custom properties and the colours of a button. You can
prove it in the browser: select an element in the developer tools, open the *Computed* tab and you will see ordinary
properties with ordinary values. That is why the examples in this course use `getComputedStyle`: the result of a
Bootstrap class is always inspectable CSS.

This also tells you how to debug. If a class "does not work", one of three things is true: the stylesheet did not
load (check the Network tab), the class name is misspelled (compare it with the documentation), or another rule is
more specific and wins the cascade (check which rule is struck through in the *Styles* panel).

## When Bootstrap is a good choice, and when it is not

Bootstrap fits internal tools, admin dashboards, prototypes, school and clinic portals, small-business sites and any
project where a team needs a consistent, accessible interface quickly. It is less suitable when a brand requires a
completely custom visual design that shares little with Bootstrap's look, or when page weight must be minimal: the
full stylesheet is about 230 KB before compression (roughly 30 KB gzipped), and a hand-written stylesheet for a
three-page site can be much smaller. Even then, Bootstrap can be *customised* (module 12 of this course) instead of
rejected. Many professional teams combine it with their own CSS in exactly this way.

## Follow along: see the difference a class makes

Open a new folder `bootstrap-course/module-01` and create `compare.html` with the first example below. It shows
two buttons written with identical HTML except for one attribute. The left button has `class="btn btn-primary"`.
The right button has nothing. Save the file, open it, then press `F12` and inspect each button. Compare the *Computed*
padding, background and border-radius. Then delete the class and refresh to watch the styling disappear.

## Real-world connection

A hospital front desk web app is built by a team of three developers. They agree to use Bootstrap so that the
"Register patient" form, the appointment table and the billing screen all look related, work on the tablets at the
desk and pass accessibility review without each developer redoing the same work. New team members are productive
on day one because Bootstrap's documentation is public and its class names are the same everywhere.

## Key takeaways

- Bootstrap is a stylesheet plus optional script; you use it by adding classes to ordinary HTML.
- It has four layers: reboot, layout, components and utilities.
- Every class is a plain CSS rule; the browser's Computed panel always shows the result.
- It is a strong default for dashboards and portals and can be customised when a brand needs it.
""",
    code=[
        C(
            "The same button with and without Bootstrap's class",
            page(
                "Class comparison",
                """  <main class="p-4">
    <h1 class="h3">Greenfield School portal</h1>
    <p>Both buttons use the same element. Only the first one has Bootstrap classes.</p>
    <button type="button" id="styled" class="btn btn-primary">Pay fees</button>
    <button type="button" id="plain">Pay fees</button>
  </main>""",
                bs=True,
            ),
            "Two buttons with the same label. The first is a blue, rounded Bootstrap button with comfortable padding; the second is the browser's small grey default button. The page text uses Bootstrap's system font.",
            "`btn` supplies padding, border, radius and transitions; `btn-primary` supplies the blue colours. Both are plain CSS rules that Bootstrap's stylesheet attaches to those class names.",
            expect=[
                "getComputedStyle(document.querySelector('#styled')).backgroundColor === 'rgb(13, 110, 253)'",
                "getComputedStyle(document.querySelector('#styled')).color === 'rgb(255, 255, 255)'",
                "getComputedStyle(document.querySelector('#styled')).borderRadius === '6px'",
                "getComputedStyle(document.querySelector('#styled')).paddingLeft === '12px'",
                "getComputedStyle(document.querySelector('#plain')).backgroundColor !== 'rgb(13, 110, 253)'",
                "getComputedStyle(document.querySelector('#plain')).paddingLeft !== '12px'",
                "getComputedStyle(document.body).fontSize === '16px'",
                "getComputedStyle(document.body).lineHeight === '24px'",
            ],
            responsive=True,
        ),
        C(
            "A notice built only from utility classes",
            page(
                "Utility classes",
                """  <main class="p-4">
    <div id="notice" class="p-3 mb-3 bg-warning-subtle border border-warning-subtle rounded text-warning-emphasis" role="note">
      <strong>Fees reminder:</strong> the second instalment is due on 15 March.
    </div>
    <p id="spaced" class="mb-0">No stylesheet of our own: every visual rule above is a Bootstrap class.</p>
  </main>""",
                bs=True,
            ),
            "A pale yellow box with a thin yellow border, rounded corners and dark amber text containing a bold \"Fees reminder:\" and a sentence, followed by a plain paragraph. The page contains no `<style>` element and no custom CSS file.",
            "Six small classes replace a block of CSS: `p-3` (padding), `mb-3` (margin below), `bg-warning-subtle` (background), `border` and `border-warning-subtle` (border), `rounded` (radius) and `text-warning-emphasis` (text colour).",
            expect=[
                "document.querySelectorAll('style').length === 0",
                "getComputedStyle(document.querySelector('#notice')).paddingTop === '16px'",
                "getComputedStyle(document.querySelector('#notice')).marginBottom === '16px'",
                "getComputedStyle(document.querySelector('#notice')).borderRadius === '6px'",
                "getComputedStyle(document.querySelector('#notice')).borderTopWidth === '1px'",
                "getComputedStyle(document.querySelector('#notice')).backgroundColor === 'rgb(255, 243, 205)'",
                "getComputedStyle(document.querySelector('#spaced')).marginBottom === '0px'",
            ],
            responsive=True,
        ),
    ],
    after=r"""
## Common mistakes

- Thinking Bootstrap needs JavaScript for everything. Layout, typography and most components are CSS only; the
  script is needed just for the interactive parts such as modals and dropdowns.
- Copying class names from a blog post written for an older version. Bootstrap 5 renamed several classes
  (for example `ml-3` became `ms-3`); always check the 5.3 documentation.
- Adding a class and expecting a result without loading the stylesheet first.

## Check your understanding

1. Name the four layers of Bootstrap and give one class from each.
2. A button has `btn btn-primary` but looks unstyled. List three things you would check, in order.
3. Why does the course use `getComputedStyle` to check results?
""",
    links=[(BS + "getting-started/introduction/", "Introduction (Bootstrap 5.3 documentation)"),
           (BS + "getting-started/contents/", "What is included in Bootstrap (Bootstrap 5.3 documentation)")],
)

L2 = L(
    "Installing Bootstrap 5.3: CDN, Local Files and the Starter Template",
    40,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- write the Bootstrap 5.3 starter template from memory, including the viewport meta tag,
- load Bootstrap from a CDN with Subresource Integrity (SRI), or from your own files,
- choose between the bundle script and the separate Popper setup,
- place your own stylesheet so that it overrides Bootstrap correctly,
- switch the whole page to dark mode with one attribute.

## Three ways to get Bootstrap

| Method | How | Best for |
|---|---|---|
| **CDN** | Two tags (`<link>` and `<script>`) pointing at a public host | Learning, prototypes, small sites |
| **Download** | Copy the compiled `css/` and `js/` files into your project and link them | Intranets, offline use, no third-party requests |
| **Package manager** | `npm install bootstrap@5.3.9`, then import the Sass or JS in a build | Large projects that customise Bootstrap (module 12) |

This course uses the CDN so that every example is one file you can save and open. The ideas are identical for the
other two methods: the page needs the stylesheet before anything else, and the script at the end of `<body>`.

## The starter template

Every Bootstrap page begins from the same skeleton. Read each line, because each has a reason:

```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Page title</title>
  <!-- Bootstrap CSS goes here -->
</head>
<body>
  <!-- content -->
  <!-- Bootstrap JavaScript bundle goes here -->
</body>
</html>
```

- **`<!DOCTYPE html>`** switches the browser to standards mode. Bootstrap's CSS assumes it; in quirks mode
  sizes and the box model behave differently.
- **`lang="en"`** tells screen readers which language to speak and helps translation and hyphenation.
- **The viewport meta tag** is the most commonly forgotten line. Without it, a phone pretends to be a wide desktop
  screen (about 980 px) and then shrinks the page, so your responsive breakpoints never trigger. With
  `width=device-width, initial-scale=1` the layout width equals the real screen width.

## Loading from a CDN, with Subresource Integrity

The Bootstrap 5.3.9 CDN markup is shown below. It is exactly what the example pages in this course contain.

""" + CDN_SNIPPET + r"""

Two attributes deserve attention. `integrity="sha384-..."` is **Subresource Integrity**: the browser hashes the
file it downloaded and refuses to use it if the hash differs from the one you wrote. If the CDN were ever
compromised, your page would not run the altered file. `crossorigin="anonymous"` is required for the check to work
on a file from another origin. Never copy a hash from memory; copy the whole tag from the official documentation
for the exact version you use, and update the hash whenever you change the version number.

### Bundle or separate scripts?

`bootstrap.bundle.min.js` includes **Popper**, a small library that positions dropdowns, popovers and tooltips
next to their trigger. `bootstrap.min.js` does not. For most pages, use the bundle: one file, always correct. Use the
separate file only if you already load Popper yourself. If a page uses no interactive components (only layout and
styles) you can omit the script entirely, but then modals, dropdowns, collapse and the like will silently do nothing.

Put the script **just before `</body>`** so the page content is parsed first, and place it before any of your own scripts
that call `bootstrap.Modal`, `bootstrap.Tooltip` and similar, because those objects only exist after it has loaded.

## Using your own files instead

If you download the compiled files, the markup is the same with local paths:
`<link href="css/bootstrap.min.css" rel="stylesheet">` and `<script src="js/bootstrap.bundle.min.js"></script>`.
The advantages are that the page works offline and no third party sees your visitors' requests; the cost is that you
must update the files yourself. The `.map` files that ship alongside are only for the developer tools and can be
left out of production.

## Where your own CSS goes

Your stylesheet must load **after** Bootstrap, because when two rules have equal specificity the later one wins. If a
rule of yours loads first, Bootstrap quietly overrides it and you will wonder why it does nothing. Keep your overrides small
and prefer new class names (`.portal-hero`) to rewriting Bootstrap's own (`.btn`). Module 12 shows the proper way to
change Bootstrap's defaults with CSS variables and Sass.

## Colour modes

Bootstrap 5.3 supports light and dark colour modes. Add `data-bs-theme="dark"` to the `<html>` element (or to any
single element, to darken only that part) and every component switches its variables: the page background,
text, borders and form controls all change together. The default is light. Because the choice is an attribute, a small
script can set it from a user's saved preference, which module 12 does.

## Follow along: install and verify in four steps

1. Create `module-01/starter.html`, type the skeleton above (do not paste, typing builds memory) and add the CDN tags.
2. Add `<h1 class="text-primary">Installed</h1>`. If the heading turns blue, the stylesheet loaded.
3. Open the browser's *Console* and type `bootstrap.Modal.VERSION`. It should print `5.3.9`; if it says
   `bootstrap is not defined`, the script did not load.
4. Open the *Network* tab, refresh and confirm both Bootstrap files have status 200 and no red entries.

## Real-world connection

When a clinic's IT team deploys a patient-booking page on a hospital network that blocks public CDNs, the developer
changes two lines: the `href` and `src` now point to copies of the files on the hospital's own server. The rest of
the page does not change, because Bootstrap's behaviour does not depend on where it is loaded from. The viewport tag
and the SRI attributes, by contrast, are part of the team's checklist for every page that goes live.

## Key takeaways

- A Bootstrap page needs the doctype, `lang`, charset, the viewport meta tag, the stylesheet and (for components) the bundle script.
- SRI (`integrity` + `crossorigin`) makes the browser reject a tampered CDN file.
- Load your own CSS after Bootstrap so that your equal-specificity rules win.
- `data-bs-theme="dark"` switches colour mode for the page or for one element.
""",
    code=[
        C(
            "The Bootstrap 5.3.9 starter template",
            page(
                "Starter template",
                """  <main class="container py-4">
    <h1 id="title" class="text-primary">Bootstrap is installed</h1>
    <p class="lead">This page loads Bootstrap 5.3.9 from a CDN.</p>
  </main>""",
                bs=True,
            ),
            "A page with a blue heading \"Bootstrap is installed\" and a larger lead paragraph, centred in a container. In the console `bootstrap.Modal.VERSION` is `5.3.9`.",
            "The heading is blue only because the stylesheet loaded. The `bootstrap` global exists only because the bundle script loaded. Checking both proves the installation.",
            expect=[
                "document.querySelector('link[rel=stylesheet]').integrity.startsWith('sha384-')",
                "document.querySelector('link[rel=stylesheet]').crossOrigin === 'anonymous'",
                "document.querySelector('script[src]').integrity.startsWith('sha384-')",
                "document.querySelector('meta[name=viewport]').content === 'width=device-width, initial-scale=1'",
                "document.compatMode === 'CSS1Compat'",
                "getComputedStyle(document.querySelector('#title')).color === 'rgb(13, 110, 253)'",
                "typeof bootstrap === 'object' && bootstrap.Modal.VERSION === '5.3.9'",
                "getComputedStyle(document.querySelector('.lead')).fontSize === '20px'",
                "getComputedStyle(document.querySelector('main')).maxWidth === '1140px'",
            ],
            responsive=True,
        ),
        C(
            "Your own stylesheet loaded after Bootstrap",
            """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Order of stylesheets</title>
  """ + BS_HEAD + """
  <link href="css/site.css" rel="stylesheet">
</head>
<body>
  <main class="container py-4">
    <button type="button" id="plain" class="btn btn-primary">Bootstrap button</button>
    <button type="button" id="branded" class="btn btn-primary portal-btn">Portal button</button>
  </main>
""" + BS_SCRIPT + """
</body>
</html>
""",
            "Two blue Bootstrap buttons. The second one, \"Portal button\", is dark green with square corners because the school's own stylesheet `css/site.css` is linked after Bootstrap and changes it.",
            "`site.css` targets a new class (`.portal-btn`) and loads later, so it wins. Had the file been linked before Bootstrap, the `.btn` rules would have overridden it.",
            extra_files={
                "css/site.css": """/* Loaded after Bootstrap: small, specific overrides only. */
.portal-btn {
  --bs-btn-bg: #14532d;
  --bs-btn-border-color: #14532d;
  --bs-btn-hover-bg: #166534;
  --bs-btn-hover-border-color: #166534;
  --bs-btn-border-radius: 0;
}
""",
            },
            expect=[
                "[...document.querySelectorAll('link[rel=stylesheet]')].map(l => l.getAttribute('href').split('/').pop()).join() === 'bootstrap.min.css,site.css'",
                "getComputedStyle(document.querySelector('#plain')).backgroundColor === 'rgb(13, 110, 253)'",
                "getComputedStyle(document.querySelector('#branded')).backgroundColor === 'rgb(20, 83, 45)'",
                "getComputedStyle(document.querySelector('#branded')).borderRadius === '0px'",
                "getComputedStyle(document.querySelector('#plain')).borderRadius === '6px'",
            ],
            responsive=True,
        ),
        C(
            "Switching to dark mode with one attribute",
            page(
                "Dark colour mode",
                """  <main class="container py-4">
    <h1 class="h3">Library catalogue</h1>
    <p id="text">The same markup, in dark mode.</p>
    <button type="button" id="toggle" class="btn btn-outline-secondary">Switch to light</button>
    <div id="panel" class="card mt-3" data-bs-theme="light">
      <div class="card-body">This card is forced to light mode on its own.</div>
    </div>
  </main>
  <script>
    document.getElementById('toggle').addEventListener('click', function () {
      var root = document.documentElement;
      var next = root.getAttribute('data-bs-theme') === 'dark' ? 'light' : 'dark';
      root.setAttribute('data-bs-theme', next);
      this.textContent = 'Switch to ' + (next === 'dark' ? 'light' : 'dark');
    });
  </script>""",
                head="",
                bs=True,
            ).replace('<html lang="en">', '<html lang="en" data-bs-theme="dark">'),
            "A page with a dark grey background and light text. The button \"Switch to light\" turns the whole page light when pressed. The card at the bottom stays light in both modes because it sets its own `data-bs-theme`.",
            "Colour modes are driven by CSS variables scoped to `[data-bs-theme]`. The nearest ancestor with the attribute decides, so one element can differ from the page.",
            expect=[
                "document.documentElement.dataset.bsTheme === 'dark'",
                "getComputedStyle(document.body).backgroundColor === 'rgb(33, 37, 41)'",
                "getComputedStyle(document.querySelector('#text')).color === 'rgb(222, 226, 230)'",
                "getComputedStyle(document.querySelector('#panel')).backgroundColor === 'rgb(255, 255, 255)'",
                "document.querySelector('#toggle').click(); await new Promise(r => setTimeout(r, 100)); return getComputedStyle(document.body).backgroundColor === 'rgb(255, 255, 255)' && document.querySelector('#toggle').textContent === 'Switch to dark';",
            ],
            responsive=True,
        ),
    ],
    after=r"""
## Common mistakes

- Omitting the viewport meta tag, then wondering why the mobile layout looks like a shrunken desktop page.
- Changing the Bootstrap version in the URL but keeping the old `integrity` hash: the browser blocks the file and the
  page loses all styling.
- Linking the custom stylesheet before Bootstrap, so Bootstrap wins every tie.
- Loading `bootstrap.min.js` without Popper and then using dropdowns or tooltips, which fail with a Popper error.

## Check your understanding

1. What does the browser do if the file served by the CDN does not match the `integrity` hash?
2. Which script file would you choose for a page that has a dropdown menu, and why?
3. You want only the footer of a light page to be dark. Which attribute do you use and where?
""",
    links=[(BS + "getting-started/download/", "Download and CDN links (Bootstrap 5.3 documentation)"),
           (MDN + "Web/Security/Subresource_Integrity", "Subresource Integrity (MDN Web Docs)"),
           (MDN + "Web/HTML/Guides/Viewport_meta_element", "Viewport meta element (MDN Web Docs)")],
)

L3 = L(
    "Your First Bootstrap Page: Reboot, Components and Data Attributes",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- explain what Reboot changes in plain HTML and why you can mostly ignore it,
- assemble a small page from a container, a navbar-free header, a card, an alert and buttons,
- trigger Bootstrap's JavaScript components from HTML using `data-bs-*` attributes,
- diagnose the three usual reasons a component does nothing.

## Reboot: the quiet reset

Before any class is applied, Bootstrap's **Reboot** layer changes how plain elements look so that every browser starts
from the same place. You do not call it; it works the moment the stylesheet loads. The changes you will notice most:

- `box-sizing: border-box` on everything, so `width` includes padding and border. A 100 % wide box with padding no
  longer overflows its parent.
- The body gets the system font stack (the operating system's own interface font, which is fast and familiar),
  a `16px` size, `1.5` line height and a dark grey text colour, instead of a browser's serif default.
- Headings lose their huge top margins and use `margin-bottom: .5rem`; paragraphs have `margin-bottom: 1rem`. Spacing
  therefore flows downward, which makes stacking predictable (you add `mb-*` rather than counting top *and* bottom margins).
- Links are blue and underlined; lists, tables, images and form controls get consistent defaults.

Because Reboot sets so much, a heading with no classes already looks reasonable. Classes only change what you want
to be different.

## Components: a class for the part, classes for the variants

Most Bootstrap components follow one naming pattern: a **base class** that creates the component and **modifier
classes** that change it. The base class `btn` makes any element a button; `btn-primary` gives it a colour,
`btn-lg` a size, `btn-outline-secondary` an outline style. A card is `card`, with `card-body`, `card-title` and
`card-text` for its parts. An alert is `alert` plus a colour such as `alert-success`. Learn the pattern once and
guessing the name of a part you have not met is usually right.

Colour names come from a fixed set of **theme colours**: `primary`, `secondary`, `success`, `danger`, `warning`,
`info`, `light` and `dark`. They are reused by almost every component and utility, so `btn-danger`, `alert-danger`,
`text-danger` and `bg-danger` are all red. Use the colour for its meaning (danger for destructive or error states),
not just its looks.

## Interactive components and data attributes

Interactive components such as the modal, collapse, dropdown and tooltip are driven by the JavaScript bundle. The
simplest way to use them needs **no JavaScript of your own**: Bootstrap looks for `data-bs-*` attributes in your HTML.

```html
<button type="button" class="btn btn-primary"
        data-bs-toggle="modal" data-bs-target="#feesModal">View fees</button>
```

- `data-bs-toggle` says *which component* the button controls (`modal`, `collapse`, `dropdown`, `tooltip` ...).
- `data-bs-target` is a CSS selector for the element to control (here, the element with `id="feesModal"`).
- Some components have extra attributes, such as `data-bs-dismiss="modal"` on a close button.

When the button is clicked, Bootstrap opens the modal, moves focus into it, traps the Tab key, closes it on Escape and
returns focus to the button. You wrote none of that code. Bootstrap also sets `aria-expanded` and similar attributes
for assistive technology. In your own markup you still provide the accessible *names*: a `title` for the dialog,
`aria-label` for icon-only buttons.

## Follow along: a small portal page

Build the page below step by step. First the container and heading; then the alert, which is pure CSS; then the
card that holds the actions; and finally the modal markup, which sits anywhere in the body (Bootstrap moves it
into view when opened). After each step save and refresh.

1. `container py-4` centres the content with horizontal padding and vertical space.
2. An `alert alert-info` announces a deadline. It has `role="alert"`, so screen readers speak it when it appears.
3. A `card` with a `card-body` contains a title and two buttons: one opens the modal, one toggles a collapsed
   panel (collapse is covered fully in a later module; here it only shows that data attributes work the same way).
4. The modal markup has `modal fade`, `tabindex="-1"`, `aria-labelledby` pointing at its title and the
   `modal-dialog / modal-content / modal-header / modal-body / modal-footer` structure.

## Why a component "does nothing"

If a button should open something and does not, check in this order: (1) the browser *Console* for a red error,
which usually means the script file failed to load or Popper is missing; (2) the target selector, because a typo such
as `data-bs-target="feesModal"` (no `#`) matches nothing; (3) whether the script is loaded *after* the markup and not
twice (loading Bootstrap twice makes components toggle open and shut instantly).

## Real-world connection

On a school's admissions page, a "Download prospectus" button opens a modal that explains what the family will receive,
and a "Fee structure" link expands a panel in place. The developer wrote no event handlers: it is the same four or
five attributes repeated. Because Bootstrap handles focus and keyboard use, the page passes a keyboard-only test
without extra work, which is exactly why teams trust the components over hand-rolled ones.

## Key takeaways

- Reboot normalises plain elements: border-box sizing, system fonts, downward margins.
- Components use a base class plus modifier classes; theme colours have fixed names.
- `data-bs-toggle` and `data-bs-target` connect a button to a component without custom JavaScript.
- When a component fails, check the console, the target selector and whether the script loaded once.
""",
    code=[
        C(
            "A portal page with an alert, a card and a working modal",
            page(
                "School portal",
                """  <main class="container py-4">
    <h1 class="h2">Greenfield School portal</h1>
    <div class="alert alert-info" role="alert">
      Term 2 fees are due on <strong>15 March</strong>.
    </div>
    <div class="card">
      <div class="card-body">
        <h2 class="card-title h5">Term 2 fees</h2>
        <p class="card-text">Tuition, transport and activity fees for Class 8 are summarised here.</p>
        <button type="button" id="open" class="btn btn-primary" data-bs-toggle="modal" data-bs-target="#feesModal">View fee summary</button>
        <button type="button" id="more" class="btn btn-outline-secondary" data-bs-toggle="collapse" data-bs-target="#methods" aria-expanded="false" aria-controls="methods">Payment methods</button>
        <div class="collapse mt-3" id="methods">
          <p class="mb-0">You can pay at the office, by bank transfer or through the parent app.</p>
        </div>
      </div>
    </div>
  </main>

  <div class="modal fade" id="feesModal" tabindex="-1" aria-labelledby="feesTitle" aria-hidden="true">
    <div class="modal-dialog">
      <div class="modal-content">
        <div class="modal-header">
          <h2 class="modal-title fs-5" id="feesTitle">Fee summary</h2>
          <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
        </div>
        <div class="modal-body">Tuition 12,000, transport 3,000, activities 1,500. Total 16,500.</div>
        <div class="modal-footer">
          <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Close</button>
        </div>
      </div>
    </div>
  </div>""",
                bs=True,
            ),
            "A heading, a light-blue alert about the 15 March deadline, and a card with two buttons. \"View fee summary\" opens a dialog over a dark backdrop with the fee total; its X and Close buttons close it. \"Payment methods\" expands a sentence under the buttons and collapses it on a second click.",
            "No JavaScript was written. The `data-bs-*` attributes tell Bootstrap which component each button controls and which element is the target. The expectations below click the buttons and wait for the transitions.",
            expect=[
                "getComputedStyle(document.querySelector('.alert')).backgroundColor === 'rgb(207, 244, 252)'",
                "document.querySelector('.alert').getAttribute('role') === 'alert'",
                "document.querySelector('.modal').classList.contains('show') === false",
                "document.querySelector('#open').click(); await new Promise(r => setTimeout(r, 600)); return document.querySelector('.modal').classList.contains('show') && getComputedStyle(document.querySelector('.modal')).display === 'block' && document.querySelectorAll('.modal-backdrop.show').length === 1;",
                "document.querySelector('#open').click(); await new Promise(r => setTimeout(r, 600)); document.querySelector('.modal .btn-close').click(); await new Promise(r => setTimeout(r, 600)); return !document.querySelector('.modal').classList.contains('show') && document.querySelectorAll('.modal-backdrop').length === 0;",
                "document.querySelector('#more').click(); await new Promise(r => setTimeout(r, 600)); return document.querySelector('#methods').classList.contains('show') && document.querySelector('#more').getAttribute('aria-expanded') === 'true';",
                "document.querySelector('#more').click(); await new Promise(r => setTimeout(r, 600)); document.querySelector('#more').click(); await new Promise(r => setTimeout(r, 600)); return !document.querySelector('#methods').classList.contains('show') && document.querySelector('#more').getAttribute('aria-expanded') === 'false';",
            ],
            responsive=True,
        ),
        C(
            "Reboot at work: unclassed elements already look consistent",
            page(
                "Reboot",
                """  <main>
    <h1 id="h">Unclassed heading</h1>
    <p id="p">An ordinary paragraph with no classes.</p>
    <a id="a" href="#p">An ordinary link</a>
    <div id="box" style="width:100%;padding:20px;border:5px solid #999">A full-width box with padding and border</div>
  </main>""",
                bs=True,
            ),
            "A large heading, a paragraph, a blue underlined link and a full-width bordered box. Even though the box has 20 px of padding and a 5 px border, it does not stick out beyond the page on any screen.",
            "Reboot applies `box-sizing: border-box` everywhere, so the 100 % width of the box includes its padding and border. Without Reboot the box would be 50 px wider than the page and cause a sideways scrollbar.",
            expect=[
                "getComputedStyle(document.querySelector('#box')).boxSizing === 'border-box'",
                "document.querySelector('#box').getBoundingClientRect().width === document.body.clientWidth",
                "getComputedStyle(document.querySelector('#p')).marginBottom === '16px'",
                "getComputedStyle(document.querySelector('#h')).marginBottom === '8px'",
                "getComputedStyle(document.querySelector('#h')).fontWeight === '500'",
                "getComputedStyle(document.querySelector('#a')).color === 'rgb(13, 110, 253)'",
                "getComputedStyle(document.querySelector('#a')).textDecorationLine === 'underline'",
                "getComputedStyle(document.body).fontFamily.startsWith('system-ui')",
            ],
            responsive=True,
        ),
    ],
    after=r"""
## Common mistakes

- Writing `data-bs-target="feesModal"` without the `#` (a CSS selector, so ids need it).
- Putting `data-bs-toggle="modal"` on a link without `role="button"`, or forgetting `type="button"` on a
  `<button>` inside a form (it submits the form).
- Loading the Bootstrap script twice, which makes components toggle twice per click.
- Using `alert-danger` just because red "looks nice": colour carries meaning for every user.

## Check your understanding

1. What does Reboot's `box-sizing: border-box` prevent?
2. Which attribute names the component a button controls, and which names the element to control?
3. A modal's open button does nothing. The console shows `bootstrap is not defined`. What is wrong?
""",
    links=[(BS + "getting-started/javascript/", "JavaScript and data attributes (Bootstrap 5.3 documentation)"),
           (BS + "content/reboot/", "Reboot (Bootstrap 5.3 documentation)")],
)

PRACTICE = L(
    "Practice: Install, Verify and Style a Starter Page (Three Levels)",
    50,
    r"""
## How to use this lesson

Create each page in your `module-01` folder, open it in the browser, check the developer tools, and only then open
the solution. Each solution is a complete page that has been tested in a real browser.

## Level 1 - Beginner: a correct starter page

Write a page for the *Riverside Clinic* with the full Bootstrap 5.3.9 starter template (doctype, `lang`, charset,
viewport, CDN stylesheet, bundle script), a `container`, an `h1` and a paragraph that uses the `lead` class, and
one `btn btn-success` button labelled "Book an appointment".

**Success criteria:** the viewport tag is present, the stylesheet and script both have `integrity`, the button is
green, the paragraph is larger than body text.

## Level 2 - Intermediate: utilities only

Create a "Clinic hours" box using **only utility classes** (no `<style>` element): padding step 4, a light
background, a border, rounded corners and a bottom margin of step 3. Inside it, put a bold heading line and one
sentence. Below it, add a second box with `bg-primary-subtle` and `text-primary-emphasis`.

**Success criteria:** zero `<style>` elements; the first box has 24 px padding, a 1 px border and 6 px radius; the second
box uses a different theme colour pair.

## Level 3 - Advanced: a themed page with a working component

Build a page that: loads a `css/site.css` **after** Bootstrap and uses it to restyle a `.clinic-btn` button
through Bootstrap's button variables; forces the page into dark mode with `data-bs-theme`; and contains a modal
opened by a button, with a close button that has an accessible name.

**Success criteria:** the custom file is last in the head; the page background is the dark mode colour; clicking the
button shows the modal and clicking Close hides it again; the close button has `aria-label` or visible text.
""",
    code=[
        C(
            "Level 1 solution: Riverside Clinic starter page",
            page(
                "Riverside Clinic",
                """  <main class="container py-5">
    <h1>Riverside Clinic</h1>
    <p id="intro" class="lead">Family doctors, open six days a week.</p>
    <button type="button" id="book" class="btn btn-success">Book an appointment</button>
  </main>""",
                bs=True,
            ),
            "A centred heading, a larger intro sentence and a green button \"Book an appointment\".",
            expect=[
                "document.querySelector('meta[name=viewport]').content.includes('width=device-width')",
                "document.querySelector('link[rel=stylesheet]').integrity.length > 20",
                "document.querySelector('script[src]').integrity.length > 20",
                "getComputedStyle(document.querySelector('#book')).backgroundColor === 'rgb(25, 135, 84)'",
                "parseFloat(getComputedStyle(document.querySelector('#intro')).fontSize) > parseFloat(getComputedStyle(document.body).fontSize)",
                "typeof bootstrap === 'object'",
            ],
            responsive=True,
        ),
        C(
            "Level 2 solution: boxes from utility classes",
            page(
                "Clinic hours",
                """  <main class="container py-4">
    <div id="hours" class="p-4 mb-3 bg-light border rounded">
      <p class="fw-bold mb-1">Clinic hours</p>
      <p class="mb-0">Monday to Saturday, 8:00 to 18:00. Closed on public holidays.</p>
    </div>
    <div id="notice" class="p-3 bg-primary-subtle text-primary-emphasis rounded">
      Flu vaccinations are available without an appointment on Wednesdays.
    </div>
  </main>""",
                bs=True,
            ),
            "A light grey box with a bold heading line and a sentence about clinic hours, then a blue-tinted box about flu vaccinations. Both have rounded corners.",
            expect=[
                "document.querySelectorAll('style').length === 0",
                "getComputedStyle(document.querySelector('#hours')).paddingTop === '24px'",
                "getComputedStyle(document.querySelector('#hours')).borderTopWidth === '1px'",
                "getComputedStyle(document.querySelector('#hours')).borderRadius === '6px'",
                "getComputedStyle(document.querySelector('#hours')).marginBottom === '16px'",
                "getComputedStyle(document.querySelector('#hours')).backgroundColor === 'rgb(248, 249, 250)'",
                "getComputedStyle(document.querySelector('#notice')).backgroundColor === 'rgb(207, 226, 255)'",
                "getComputedStyle(document.querySelector('#notice')).color === 'rgb(5, 44, 101)'",
            ],
            responsive=True,
        ),
        C(
            "Level 3 solution: themed page with a working modal",
            """<!DOCTYPE html>
<html lang="en" data-bs-theme="dark">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Riverside Clinic (dark)</title>
  """ + BS_HEAD + """
  <link href="css/site.css" rel="stylesheet">
</head>
<body>
  <main class="container py-5">
    <h1 class="h2">Riverside Clinic</h1>
    <p>Our evening clinic runs until 20:00 on Thursdays.</p>
    <button type="button" id="open" class="btn btn-primary clinic-btn" data-bs-toggle="modal" data-bs-target="#hoursModal">Evening clinic details</button>
  </main>

  <div class="modal fade" id="hoursModal" tabindex="-1" aria-labelledby="hoursTitle" aria-hidden="true">
    <div class="modal-dialog">
      <div class="modal-content">
        <div class="modal-header">
          <h2 class="modal-title fs-5" id="hoursTitle">Evening clinic</h2>
          <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close dialog"></button>
        </div>
        <div class="modal-body">Walk-ins are welcome from 18:00 to 20:00 every Thursday.</div>
      </div>
    </div>
  </div>
""" + BS_SCRIPT + """
</body>
</html>
""",
            "A dark page with a heading, a sentence and a teal square-cornered button \"Evening clinic details\". Clicking it opens a dark dialog about Thursday walk-ins; the X button (named \"Close dialog\" for screen readers) closes it.",
            extra_files={
                "css/site.css": """.clinic-btn {
  --bs-btn-bg: #0f766e;
  --bs-btn-border-color: #0f766e;
  --bs-btn-hover-bg: #115e59;
  --bs-btn-hover-border-color: #115e59;
  --bs-btn-border-radius: 0;
}
""",
            },
            expect=[
                "[...document.querySelectorAll('link[rel=stylesheet]')].pop().getAttribute('href') === 'css/site.css'",
                "getComputedStyle(document.body).backgroundColor === 'rgb(33, 37, 41)'",
                "getComputedStyle(document.querySelector('#open')).backgroundColor === 'rgb(15, 118, 110)'",
                "getComputedStyle(document.querySelector('#open')).borderRadius === '0px'",
                "document.querySelector('.btn-close').getAttribute('aria-label').length > 0",
                "document.querySelector('#open').click(); await new Promise(r => setTimeout(r, 600)); return document.querySelector('#hoursModal').classList.contains('show');",
                "document.querySelector('#open').click(); await new Promise(r => setTimeout(r, 600)); document.querySelector('.btn-close').click(); await new Promise(r => setTimeout(r, 600)); return !document.querySelector('#hoursModal').classList.contains('show');",
            ],
            responsive=True,
        ),
    ],
    links=[(BS + "utilities/background/", "Background utilities (Bootstrap 5.3 documentation)")],
)

ASSESS = L(
    "Module 1 Quiz and Assignment: Setting Up a Bootstrap Site",
    45,
    r"""
## About this assessment

The quiz checks the ideas of installation and first components; the assignment asks you to build a working,
accessible starter page. Attempt both before reading the answer key and the reference solution.
""",
    quiz=[
        Q("mcq", "What is Bootstrap, technically?", 1,
          "It is a stylesheet (plus an optional script) of ready-made CSS rules and behaviour that you use by adding classes to ordinary HTML.",
          options=["A new markup language that replaces HTML", "A stylesheet and optional script that you use through class names",
                   "A server that generates web pages", "A browser extension"]),
        Q("truefalse", "Every Bootstrap class corresponds to ordinary CSS that you could write yourself.", True,
          "Classes such as `p-3` or `text-center` are plain CSS rules; the browser's Computed panel shows the resulting properties."),
        Q("mcq", "Which tag is essential for the layout to respond correctly on phones?", 2,
          "Without the viewport meta tag, phones render a wide virtual page and shrink it, so breakpoints never apply.",
          options=["<meta charset=\"utf-8\">", "<title>", "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">", "<base href=\"/\">"]),
        Q("short", "Which attribute on the CDN link enables Subresource Integrity checking?", "integrity",
          "The `integrity` attribute holds the expected hash; with `crossorigin=\"anonymous\"` the browser rejects a file that does not match."),
        Q("multi", "Which of these belong to the Bootstrap layers (reboot, layout, components, utilities)? Select the layout items.", [0, 2],
          "`container` and `col-md-6` are layout. `btn` is a component and `p-3` is a utility.",
          options=["container", "btn", "col-md-6", "p-3"]),
        Q("fill", "Complete the attribute that sets dark mode on the page: <html lang=\"en\" ____=\"dark\">", "data-bs-theme",
          "Bootstrap 5.3 reads `data-bs-theme` on the element (or any ancestor) to choose the colour mode."),
        Q("mcq", "Where should your own stylesheet be linked so it can override Bootstrap with equal specificity?", 3,
          "When specificity is equal the later rule wins, so your file goes after Bootstrap's.",
          options=["Before Bootstrap", "Inside the `<title>`", "It does not matter", "After Bootstrap"]),
        Q("output", "A page has `<button data-bs-toggle=\"modal\" data-bs-target=\"feesModal\">` and the modal has `id=\"feesModal\"`. What happens when the button is clicked? (one word: nothing or opens)", "nothing",
          "`data-bs-target` takes a CSS selector, so it needs `#feesModal`. Without the `#` nothing matches and the modal does not open."),
        Q("debug", "A developer changed the CDN URL from 5.3.0 to 5.3.9 but the page lost all its styling. What is the most likely cause?", "The integrity hash was not updated",
          "The browser blocks a file whose hash does not match `integrity`, so the stylesheet is not applied. Copy the new tag, hash included, for the new version."),
        Q("truefalse", "Loading `bootstrap.bundle.min.js` is enough for dropdowns and tooltips to be positioned, because it includes Popper.", True,
          "The bundle contains Popper; the non-bundle file does not."),
    ],
    assignment=A(
        "Build the Greenfield Library starter page",
        "Create `library.html`, the landing page of a school library, using Bootstrap 5.3.9 from the CDN with Subresource Integrity. The page must be accessible, work on phones and use one interactive component that needs no JavaScript of your own.",
        ["Use the full starter template: doctype, `lang=\"en\"`, charset, viewport meta tag, Bootstrap CSS in the head and the bundle script before `</body>`, both with `integrity` and `crossorigin`.",
         "Wrap the content in a `container` and include exactly one `h1`, a paragraph with the `lead` class and a landmark (`<main>`).",
         "Add an `alert alert-warning` with `role=\"alert\"` announcing the library's opening hours.",
         "Add a card with a title, text and a button that opens a modal listing three borrowing rules; the modal must have `aria-labelledby` and a close button with an accessible name.",
         "Style one element with utility classes only (padding, background, border, radius) and use no `<style>` element.",
         "The page must not scroll horizontally on a 375 px wide screen and must produce no console errors."],
        [("Complete, correct starter template with SRI and viewport", 25), ("Semantic structure and container", 15), ("Alert with role", 10),
         ("Working, accessible modal opened through data attributes", 25), ("Utility-only styling, no style element", 15),
         ("No console errors, no horizontal scroll on mobile", 10)],
        ["Type the starter template from the lesson first, then add one block at a time and refresh.",
         "`data-bs-target` needs the `#` before the id.", "The close button of a modal is `btn-close` and needs an `aria-label`."],
        C(
            "Assignment reference solution: Greenfield Library",
            page(
                "Greenfield Library",
                """  <main class="container py-4">
    <h1>Greenfield School Library</h1>
    <p class="lead">Borrow books, use the reading room and ask the librarian for help.</p>
    <div class="alert alert-warning" role="alert">Opening hours: Monday to Friday, 8:30 to 16:30.</div>
    <div id="rules-box" class="p-3 mb-3 bg-light border rounded">
      <p class="mb-0">Silent study tables are on the first floor.</p>
    </div>
    <div class="card">
      <div class="card-body">
        <h2 class="card-title h5">Borrowing rules</h2>
        <p class="card-text">Check the rules before you take a book home.</p>
        <button type="button" id="open" class="btn btn-primary" data-bs-toggle="modal" data-bs-target="#rulesModal">Read the rules</button>
      </div>
    </div>
  </main>

  <div class="modal fade" id="rulesModal" tabindex="-1" aria-labelledby="rulesTitle" aria-hidden="true">
    <div class="modal-dialog">
      <div class="modal-content">
        <div class="modal-header">
          <h2 class="modal-title fs-5" id="rulesTitle">Borrowing rules</h2>
          <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
        </div>
        <div class="modal-body">
          <ul class="mb-0">
            <li>Students may borrow three books for fourteen days.</li>
            <li>Renew a book once if no one has reserved it.</li>
            <li>Return reference books before the end of the day.</li>
          </ul>
        </div>
      </div>
    </div>
  </div>""",
                bs=True,
            ),
            "A centred page with a heading, a lead paragraph, a yellow alert with opening hours, a light utility-styled box and a card whose \"Read the rules\" button opens a dialog listing three borrowing rules.",
            expect=[
                "document.documentElement.lang === 'en'",
                "document.querySelector('meta[name=viewport]') !== null",
                "document.querySelector('link[rel=stylesheet]').integrity.startsWith('sha384-') && document.querySelector('script[src]').integrity.startsWith('sha384-')",
                "document.querySelectorAll('h1').length === 1 && document.querySelectorAll('main.container').length === 1",
                "document.querySelector('.alert-warning').getAttribute('role') === 'alert'",
                "document.querySelectorAll('style').length === 0",
                "getComputedStyle(document.querySelector('#rules-box')).paddingTop === '16px' && getComputedStyle(document.querySelector('#rules-box')).borderRadius === '6px'",
                "document.querySelector('.btn-close').getAttribute('aria-label').length > 0 && document.querySelector('#rulesModal').getAttribute('aria-labelledby') === 'rulesTitle'",
                "document.querySelector('#open').click(); await new Promise(r => setTimeout(r, 600)); return document.querySelector('#rulesModal').classList.contains('show') && document.querySelectorAll('#rulesModal li').length === 3;",
                "document.querySelector('#open').click(); await new Promise(r => setTimeout(r, 600)); document.querySelector('#rulesModal .btn-close').click(); await new Promise(r => setTimeout(r, 600)); return !document.querySelector('#rulesModal').classList.contains('show');",
            ],
            responsive=True,
        ),
    ),
)

MODULE = MOD(
    "Introduction to Bootstrap and Installation",
    "What Bootstrap is, how to install version 5.3.9 from a CDN or local files, the starter template, Reboot, colour modes and your first components driven by data attributes.",
    [L1, L2, L3], PRACTICE, ASSESS,
)
