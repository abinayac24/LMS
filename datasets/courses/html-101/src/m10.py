"""HTML-101 Module 10: Accessibility and SEO Fundamentals."""

import base64

from h import A, C, L, MOD, Q

MDN = "https://developer.mozilla.org/en-US/docs/"

# A tiny picture used by several examples. It is embedded as a data URI so that every page works offline.
_SVG = ('<svg xmlns="http://www.w3.org/2000/svg" width="240" height="120" viewBox="0 0 240 120">'
        '<rect width="240" height="120" fill="#e0f2f1"/><rect x="30" y="60" width="180" height="40" rx="6" fill="#00695c"/>'
        '<circle cx="120" cy="38" r="18" fill="#004d40"/></svg>')
PIC = "data:image/svg+xml;base64," + base64.b64encode(_SVG.encode()).decode()


def S(text):
    """Insert the shared sample picture where an example writes @@PIC@@."""
    return text.replace("@@PIC@@", PIC)


# A reusable contrast helper that is pasted into assertions (computed colours are always rgb()).
CONTRAST = (
    "const lum = c => { const [r, g, b] = c.match(/[0-9.]+/g).slice(0, 3).map(Number).map(v => { v /= 255; "
    "return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; }; "
    "const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); }; "
)

L1 = L(
    "Building Accessible Pages: Text Alternatives, Landmarks, Headings and Keyboard Access",
    50,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- explain why accessibility is a quality of the HTML itself and name the four WCAG principles,
- choose the right text alternative for informative, decorative, functional and complex images,
- build a page whose landmarks, heading outline and skip link let people move around without a mouse,
- check colour contrast with numbers instead of guessing, and test a page with the keyboard alone.

## Accessibility is mostly good HTML

About one person in five lives with a disability, and many more have a temporary or situational one: a broken wrist,
a bright screen outdoors, a slow connection, a noisy train. Accessible pages work for all of them. The good news for
a beginner is that **most accessibility is simply correct semantic HTML**. A real `<button>` is focusable, can be
pressed with Enter and Space and is announced as a button by a screen reader, all without a line of script. A real
`<label>` gives a form field its name. A real `<h2>` puts a heading in the outline that assistive technology offers
as a navigation list. When developers replace these elements with generic `<div>`s, they must rebuild every one of
those behaviours by hand, and they usually miss some.

The Web Content Accessibility Guidelines (WCAG) organise the requirements into four principles, remembered as
**POUR**:

| Principle | Question it asks | Examples in HTML |
|---|---|---|
| Perceivable | Can everyone get the information? | `alt` text, captions, sufficient contrast, text that can be resized |
| Operable | Can everyone use the controls? | Keyboard access, visible focus, a skip link, no keyboard traps |
| Understandable | Is it predictable and clear? | `lang`, labelled fields, helpful error messages, consistent navigation |
| Robust | Does it work with many tools? | Valid markup, correct names and roles, no broken ARIA |

Most organisations aim for **WCAG 2.2 level AA**. This lesson covers the four areas that give the largest
improvement for the least effort.

## Text alternatives for images

Every image needs a deliberate decision. The `alt` attribute is not a place for keywords; it is the text that
replaces the picture for someone who cannot see it. Ask what the image is *for* on this page:

| Kind of image | What to write | Example |
|---|---|---|
| Informative (adds facts) | A short description of the information, not the pixels | `alt="Reception desk with a plant and a sign-in tablet"` |
| Decorative (adds nothing) | Empty alt so it is skipped | `alt=""` |
| Functional (a link or button) | What happens when activated | `alt="Download the timetable (PDF)"` |
| Complex (chart, diagram) | A short alt plus the full data in nearby text or a table | `alt="Bar chart of visits per month, described below"` |

Never omit `alt` altogether. Without it a screen reader may read the file name aloud, and validators report an error.
An empty `alt=""` is *not* the same as a missing one: it is a positive statement that the image carries no
information. Do not start with "image of" or "picture of"; the screen reader already announces that it is an image.
For inline SVG that conveys meaning, give the `<svg>` `role="img"` and a `<title>` referenced with
`aria-labelledby`; for decorative SVG use `aria-hidden="true"`. Text inside images should be avoided; if a logo
contains a name, the alt must contain the same name.

## Landmarks and the heading outline

Landmarks are regions that assistive technology lists so a user can jump straight to them: `<header>` (page banner),
`<nav>`, `<main>`, `<aside>` (complementary), `<footer>` (content information) and `<form>`/`<section>` when they
have an accessible name. Use exactly one `<main>`. When a page has two `<nav>` elements (for example the main menu and
a footer menu), give each a distinct label with `aria-label` so users can tell them apart: "Main" and "Footer".

Headings are the second map of the page. Use `<h1>` once for the page topic and then step down without skipping
levels: `h1`, `h2`, `h3`. Choose the level for the **structure**, never for the size; CSS controls size. A reader who
presses the heading shortcut in a screen reader hears the outline, so "Opening hours", "Services" and "Contact"
should make sense on their own.

## Keyboard access, focus and the skip link

Many people never use a mouse. They press **Tab** to move to the next interactive element, **Shift+Tab** to go
back, **Enter** to follow a link or press a button and **Space** to press a button or tick a box. Native links,
buttons and form controls are all in the tab order automatically, in the order they appear in the source. That is
why source order matters: do not rely on CSS to show things in a different visual order than the HTML order.

Three rules protect keyboard users:

1. **Never remove the focus outline without replacing it.** `outline: none` with nothing else makes the page
   unusable. Style it instead, for example with `:focus-visible`.
2. **Do not make things focusable that do nothing** and do not make things clickable that cannot be focused. A
   `<div onclick>` is invisible to the keyboard. Use `<button>`. If you must build a custom control, it needs a role,
   `tabindex="0"` and key handlers for Enter and Space.
3. **Provide a skip link.** The first link on the page, `<a href="#main">Skip to main content</a>`, lets a keyboard
   user jump past the repeated navigation. It is usually hidden off-screen and revealed when it receives focus. The
   target needs `id="main"`, and adding `tabindex="-1"` to `<main>` lets it receive focus programmatically so the next
   Tab continues from there.

## Colour contrast, measured

WCAG compares the lightness of text and its background as a ratio from 1:1 (identical) to 21:1 (black on white).
Level AA requires **4.5:1** for normal text, **3:1** for large text (18.66 px bold or 24 px regular and bigger) and
**3:1** for the visible edges of controls and for focus indicators. Do not rely on colour alone to carry meaning
either: an error shown only by a red border is invisible to someone with red-green colour blindness, so add text or an
icon. You can measure contrast in the browser's developer tools (the colour picker shows the ratio) or, as the third
example does, compute it in a short script.

## Demonstration: test with the keyboard in two minutes

1. Open the first example below and put the mouse aside.
2. Press **Tab** once. The skip link should appear. Press Enter: focus and scrolling jump to the main content.
3. Keep pressing Tab. Every link and button should show a visible outline, and the order should follow the reading
   order.
4. Zoom the browser to 200% (Ctrl and +). Nothing should be cut off and no horizontal scrolling should be needed
   for a normal page.
5. Open the *Accessibility* tab in the developer tools Elements panel and select the image: the computed name must be
   the text you wrote in `alt`.

## Real-world connection

Public bodies and many employers are legally required to meet WCAG, and procurement checklists for school and
hospital portals ask for it by name. Accessibility defects found late cost more to fix than any other kind because
they are usually structural (a menu made of `div`s). Teams that start with semantic HTML, a skip link and measured
contrast pass most automated audits on the first run, and search engines reward the same structure.

## Key takeaways

- Accessibility is built mostly from native semantic elements; start with them.
- Every image gets a decision: informative alt text, `alt=""` for decoration, or the action for a functional image.
- Landmarks and a clean heading outline are navigation maps; use one `main` and label repeated landmarks.
- Keep every control reachable and visible by keyboard, provide a skip link, never delete the focus outline.
- Measure contrast: 4.5:1 for normal text, 3:1 for large text and control boundaries.
""",
    code=[
        C(
            "Accessible clinic page with skip link, landmarks and text alternatives",
            S(r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Opening hours - Riverside Clinic</title>
  <style>
    body { font-family: system-ui, sans-serif; margin: 0; line-height: 1.5; color: #1b1b1b; }
    .skip { position: absolute; left: -999px; top: 0; background: #0b3d91; color: #ffffff; padding: .5rem 1rem; }
    .skip:focus { left: 0; }
    header, main, footer { padding: 1rem 1.5rem; }
    header { display: flex; flex-wrap: wrap; align-items: center; gap: 1rem; background: #e8f1ff; }
    nav ul { display: flex; gap: 1rem; list-style: none; margin: 0; padding: 0; }
    a { color: #0b3d91; }
    a:focus-visible, main:focus-visible { outline: 3px solid #b45309; outline-offset: 2px; }
    img { max-width: 100%; height: auto; }
    footer { background: #f3f3f3; }
  </style>
</head>
<body>
  <a class="skip" href="#main">Skip to main content</a>
  <header>
    <svg role="img" aria-labelledby="logo-title" width="40" height="40" viewBox="0 0 40 40">
      <title id="logo-title">Riverside Clinic logo</title>
      <circle cx="20" cy="20" r="18" fill="#0b3d91"/>
      <path d="M17 9h6v8h8v6h-8v8h-6v-8H9v-6h8z" fill="#ffffff"/>
    </svg>
    <strong>Riverside Clinic</strong>
    <nav aria-label="Main">
      <ul>
        <li><a href="#hours">Hours</a></li>
        <li><a href="#services">Services</a></li>
        <li><a href="#contact">Contact</a></li>
      </ul>
    </nav>
  </header>
  <main id="main" tabindex="-1">
    <h1>Opening hours</h1>
    <figure>
      <img src="@@PIC@@" width="240" height="120" alt="Reception desk with a sign-in tablet and a green plant">
      <figcaption>Our reception is on the ground floor.</figcaption>
    </figure>
    <img src="@@PIC@@" width="24" height="12" alt="" id="divider">
    <h2 id="hours">When we are open</h2>
    <p>Monday to Friday 8:00 to 18:00. Saturday 9:00 to 13:00.</p>
    <h2 id="services">Services</h2>
    <h3>Walk-in care</h3>
    <p>No appointment is needed for minor injuries.</p>
    <h2 id="contact">Contact</h2>
    <p>Call 020 5550 0142 or <a href="mailto:hello@riverside.example">send us an email</a>.</p>
  </main>
  <footer>
    <nav aria-label="Footer"><a href="#main">Back to top</a></nav>
    <p>Riverside Clinic. Emergency? Call your local emergency number.</p>
  </footer>
</body>
</html>"""),
            "A blue banner with a round logo, the clinic name and a menu, then the main content: a heading, a picture of a reception desk with a caption, three sections and a grey footer. The skip link is invisible until it receives keyboard focus, then appears in the top-left corner.",
            "The logo is an inline SVG named by its `<title>`. The first image has real alt text; the small second image is decorative and has an empty `alt`. There are two `nav` landmarks, so each has its own label.",
            expect=[
                "document.querySelector('a').classList.contains('skip') && document.querySelector('a').getAttribute('href') === '#main'",
                "document.querySelector('main#main').getAttribute('tabindex') === '-1' && document.querySelectorAll('main').length === 1",
                "const a = document.querySelector('.skip'); const hidden = a.getBoundingClientRect().right <= 0; a.focus(); await new Promise(r => setTimeout(r, 60)); return hidden && a.getBoundingClientRect().left >= 0",
                "[...document.querySelectorAll('img')].every(i => i.hasAttribute('alt')) && document.querySelector('#divider').getAttribute('alt') === ''",
                "document.querySelector('figure img').alt.length > 20 && !/^(image|picture) of/i.test(document.querySelector('figure img').alt)",
                "const svg = document.querySelector('svg'); return svg.getAttribute('role') === 'img' && document.getElementById(svg.getAttribute('aria-labelledby')).textContent === 'Riverside Clinic logo'",
                "[...document.querySelectorAll('nav')].map(n => n.getAttribute('aria-label')).join() === 'Main,Footer'",
                "const levels = [...document.querySelectorAll('h1,h2,h3')].map(h => +h.tagName[1]); return levels[0] === 1 && levels.filter(l => l === 1).length === 1 && levels.every((l, i) => i === 0 || l - levels[i - 1] <= 1)",
                "document.documentElement.lang === 'en'",
            ],
            responsive=True,
        ),
        C(
            "Keyboard operability: native button versus clickable div",
            r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Keyboard test - booking buttons</title>
  <style>
    body { font-family: system-ui, sans-serif; margin: 1.5rem; }
    .btn { display: inline-block; padding: .6rem 1rem; background: #0b3d91; color: #fff; border: 0; border-radius: 6px; font: inherit; cursor: pointer; margin: .25rem; }
    .btn:focus-visible { outline: 3px solid #b45309; outline-offset: 2px; }
  </style>
</head>
<body>
  <h1>Book an appointment</h1>
  <p>Three controls that look the same. Press Tab to find out which ones the keyboard can reach.</p>
  <button type="button" class="btn" id="native">Native button</button>
  <div class="btn" id="fake">Clickable div (broken)</div>
  <div class="btn" id="fixed" role="button" tabindex="0">Custom control (repaired)</div>
  <p id="count" aria-live="polite">Activations: 0</p>
  <script>
    let n = 0;
    const show = () => { document.getElementById('count').textContent = 'Activations: ' + (++n); };
    document.getElementById('native').addEventListener('click', show);
    document.getElementById('fake').addEventListener('click', show);
    const fixed = document.getElementById('fixed');
    fixed.addEventListener('click', show);
    fixed.addEventListener('keydown', e => {
      if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); show(); }
    });
  </script>
</body>
</html>""",
            "Three identical blue buttons. Pressing Tab stops on the first and the third but skips the second. Pressing Enter on the first or Enter or Space on the third increases the counter below; the second can only be clicked with a mouse.",
            "The native `button` needs no script for keyboard support. The `div` is not focusable at all. The repaired control needed a `role`, `tabindex=\"0\"` and a key handler, which is more code than simply using a `button`.",
            expect=[
                "const b = document.getElementById('native'); b.focus(); return document.activeElement === b",
                "const d = document.getElementById('fake'); d.focus(); return document.activeElement !== d && d.tabIndex === -1",
                "const f = document.getElementById('fixed'); f.focus(); return document.activeElement === f && f.tabIndex === 0",
                "document.getElementById('native').click(); await new Promise(r => setTimeout(r, 30)); return document.getElementById('count').textContent === 'Activations: 1'",
                "const f = document.getElementById('fixed'); f.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', bubbles: true})); f.dispatchEvent(new KeyboardEvent('keydown', {key: ' ', bubbles: true})); return document.getElementById('count').textContent === 'Activations: 2'",
                "document.getElementById('native').tagName === 'BUTTON' && document.getElementById('native').type === 'button'",
            ],
            responsive=True,
        ),
        C(
            "Measuring colour contrast against the 4.5:1 rule",
            r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Contrast check</title>
  <style>
    body { font-family: system-ui, sans-serif; margin: 1.5rem; background: #ffffff; color: #1b1b1b; }
    .card { padding: 1rem; margin: 1rem 0; border-radius: 8px; }
    .good { background: #0b3d91; color: #ffffff; }
    .weak { background: #ffffff; color: #9a9a9a; border: 1px solid #ccc; }
    .large { font-size: 2rem; font-weight: 700; background: #ffffff; color: #767676; }
  </style>
</head>
<body>
  <h1>School notices</h1>
  <div class="card good" id="good"><p>Exams start on Monday. Bring your admit card.</p></div>
  <div class="card weak" id="weak"><p>Canteen closed on Friday (this grey text fails the 4.5:1 rule).</p></div>
  <div class="card large" id="large"><p>Sports day</p></div>
  <p id="report">Open the console tab of your tools to experiment with ratios.</p>
</body>
</html>""",
            "A heading, a dark blue notice with white text that is easy to read, a pale grey notice that is hard to read and a large bold grey headline. The assertions compute the ratio of each pair.",
            "White on dark blue is about 9:1 (passes). Grey #9a9a9a on white is about 2.8:1 (fails for normal text). Grey #767676 on white is about 4.5:1, which passes AA, and the large size would pass at 3:1 anyway.",
            expect=[
                CONTRAST + "const s = getComputedStyle(document.querySelector('#good p')); return ratio(s.color, getComputedStyle(document.getElementById('good')).backgroundColor) > 7",
                CONTRAST + "const s = getComputedStyle(document.querySelector('#weak p')); const r = ratio(s.color, getComputedStyle(document.getElementById('weak')).backgroundColor); return r < 3.5 && r > 2",
                CONTRAST + "const s = getComputedStyle(document.querySelector('#large p')); const r = ratio(s.color, getComputedStyle(document.getElementById('large')).backgroundColor); return r >= 4.5 && parseFloat(s.fontSize) >= 24 || r >= 3",
                CONTRAST + "return Math.abs(ratio('rgb(0, 0, 0)', 'rgb(255, 255, 255)') - 21) < 0.01",
            ],
            responsive=True,
        ),
    ],
    after=r"""
## Common mistakes

- Writing `alt="image"` or repeating the file name; both tell the user nothing.
- Using `alt=""` on an image that carries information (a chart, a product photo that is the only description).
- Removing `outline` globally with `* { outline: none }`.
- Skipping heading levels (an `h4` straight after an `h2`) because the default size looked right.
- Making clickable `div` or `span` elements instead of `button` and `a`.
- Linking the skip link to an id that does not exist, so nothing happens when it is pressed.

## Check your understanding

1. A product photo is the only picture of a jacket on a shop page. What should its `alt` say? What if the same photo
   appears next to a long text description that already names every detail?
2. Why is a `tabindex` value greater than 0 almost always a bad idea?
3. Your page has the main menu in the header and a sitemap in the footer, both in `nav`. How do you make them
   distinguishable?
""",
    links=[(MDN + "Learn_web_development/Core/Accessibility/HTML", "HTML: a good basis for accessibility (MDN Web Docs)"),
           ("https://www.w3.org/WAI/tutorials/images/", "Images tutorial (W3C Web Accessibility Initiative)"),
           (MDN + "Web/Accessibility/Guides/Understanding_WCAG/Perceivable/Color_contrast", "Color contrast (MDN Web Docs)")],
)

L2 = L(
    "ARIA Roles, States and Live Regions: Supporting Custom Widgets Responsibly",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- explain the first rule of ARIA and decide when native HTML is enough,
- name controls and regions with `aria-label`, `aria-labelledby` and `aria-describedby`,
- communicate changing state with `aria-expanded`, `aria-controls`, `aria-current` and `aria-hidden`,
- announce updates to screen reader users with live regions (`role="status"`, `role="alert"`, `aria-live`).

## What ARIA is, and what it is not

**WAI-ARIA** (Accessible Rich Internet Applications) is a set of attributes that adds information to the
*accessibility tree*, the structure the browser builds for assistive technology alongside the DOM. HTML elements already
map to that tree: `<button>` becomes role *button*, `<nav>` becomes role *navigation*. ARIA lets you supply the same
information when plain HTML has no element for what you are building (a tab list, a tree, a live notification).

ARIA changes only what is *announced*. It does **not** add behaviour: `role="button"` does not make a `div`
focusable, does not make it respond to Enter and Space and does not style it. If you add a role you promise to
implement the keyboard behaviour that role implies.

This is why the first rule of ARIA is: **if a native element or attribute already does the job, use it.** Prefer
`<button>` over `<div role="button">`, `<nav>` over `<div role="navigation">`, `<input type="checkbox">` over
`<span role="checkbox">`. The second rule follows: **do not change native semantics** (no `<h2 role="button">`), and
the third: every interactive ARIA control must be operable by keyboard. Pages with ARIA are on average *less*
accessible than pages without it, because ARIA misapplied gives a wrong answer with great confidence.

## Three kinds of attributes

| Kind | What it does | Examples |
|---|---|---|
| Roles | What the element *is* | `role="status"`, `role="alert"`, `role="img"`, `role="tablist"` |
| Properties | Relationships and names that rarely change | `aria-label`, `aria-labelledby`, `aria-describedby`, `aria-controls` |
| States | Conditions that change while the user interacts | `aria-expanded`, `aria-current`, `aria-hidden`, `aria-invalid`, `aria-busy` |

## Naming things: label, labelledby, describedby

The *accessible name* is what a screen reader announces for a control: "Search, edit text". Names are computed in a
fixed order: `aria-labelledby`, then `aria-label`, then native sources (`<label>`, `alt`, the text content, a
`<legend>`), then `title`. Visible text is better than hidden text, so use `aria-label` only when no visible text can
carry the name, for example an icon-only button: `<button aria-label="Close dialog">x</button>`.

- `aria-labelledby="id1 id2"` points at the **ids** of visible elements whose text becomes the name. It is perfect for
  naming a region by its own heading: `<section aria-labelledby="news-h">` with `<h2 id="news-h">`.
- `aria-describedby="hint-id"` adds a **description** read after the name: a password rule, a format hint or an error
  message linked to the field it belongs to.
- `aria-label` on elements with no role (a plain `div` or `span`) is ignored by many tools; use it on landmarks,
  controls and images.

## State attributes for widgets

A disclosure (a button that shows and hides a panel) is the simplest custom widget and the best example of ARIA
done properly. The button gets `aria-expanded="false"` and `aria-controls="panel-id"`; scripts flip the value to
`"true"` when the panel is open. The panel is hidden with the `hidden` attribute, which removes it from layout and
from the accessibility tree. A screen reader says "Opening hours, button, collapsed". When the value changes,
the announcement changes. If you forget to update `aria-expanded`, you leave users with an announcement that disagrees
with the screen.

`aria-current="page"` marks the link to the page the user is on, so the navigation announces "Home, current page".
Styling the same link with `a[aria-current="page"]` keeps the visual and spoken state in sync from one attribute.
`aria-hidden="true"` hides an element, such as a decorative icon, from assistive technology (never put it on a
focusable element, or users can reach something that is silent). The `hidden` attribute and `display: none` already
remove content from the tree.

## Live regions: announcing change

When a script updates text far from the user's focus (a form saved message, a cart total), a screen reader says
nothing unless the container is a **live region**. The container must exist in the page *before* the text changes.

| Markup | Behaviour | Use for |
|---|---|---|
| `role="status"` (implicit `aria-live="polite"`) | Waits until the user is idle, then reads | "Saved", "3 results found" |
| `role="alert"` (implicit `assertive`) | Interrupts at once | A failed payment, a session about to expire |
| `aria-live="polite"` on any element | Polite announcements | Chat-style updates |
| `aria-atomic="true"` | Read the whole region, not only the changed part | "Cart: 3 items, total 450" |

Use `alert` sparingly; frequent interruptions make a page unbearable.

## Error messages and forms

Link hints and errors to inputs with `aria-describedby`, and set `aria-invalid="true"` when a value is wrong. Do
this together with the native `<label>` and `required`, not instead of them. Move focus to the first invalid field
when the form is submitted, or put a summary in a `role="alert"` container.

## Demonstration: audit a widget in three questions

For any widget you build, ask: (1) *What is it called?* (name), (2) *What is it, and what state is it in?* (role and
state), (3) *Can I operate it with the keyboard alone?* Try the first example below: the button is named by its text,
the state changes with `aria-expanded` and the whole control works with Tab and Enter because it is a native
`<button>`.

## Real-world connection

Clinic booking pages, student portals and dashboards are full of disclosures, tabs, modal dialogs and status
messages. The ARIA Authoring Practices Guide describes the expected keyboard behaviour for each pattern. Before
reaching for a pattern, check whether HTML already has the element: `<details>` for disclosures and `<dialog>` for
modals give you built-in semantics and keyboard handling.

## Key takeaways

- Use native elements first; ARIA only describes, it never adds behaviour.
- Name with visible text when possible: `label`, `aria-labelledby`; use `aria-label` for icon-only controls.
- Keep states such as `aria-expanded` and `aria-current` in step with what is on screen.
- Create the live region first, then change its text; use `status` for routine messages and `alert` for urgent ones.
""",
    code=[
        C(
            "Navigation with aria-current and landmark names",
            r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Library - Opening times</title>
  <style>
    body { font-family: system-ui, sans-serif; margin: 0; }
    nav ul { display: flex; gap: .5rem; list-style: none; margin: 0; padding: .75rem 1rem; background: #1f3a5f; }
    nav a { color: #ffffff; padding: .4rem .8rem; border-radius: 4px; text-decoration: none; display: inline-block; }
    nav a[aria-current="page"] { background: #ffffff; color: #1f3a5f; font-weight: 700; }
    nav a:focus-visible { outline: 3px solid #ffd166; outline-offset: 2px; }
    main { padding: 1rem; }
  </style>
</head>
<body>
  <header>
    <nav aria-label="Main">
      <ul>
        <li><a href="index.html">Home</a></li>
        <li><a href="times.html" aria-current="page">Opening times</a></li>
        <li><a href="catalogue.html">Catalogue</a></li>
      </ul>
    </nav>
  </header>
  <main>
    <h1>Opening times</h1>
    <section aria-labelledby="term-h">
      <h2 id="term-h">Term time</h2>
      <p>Monday to Friday 8:30 to 19:00.</p>
    </section>
    <section aria-labelledby="hol-h">
      <h2 id="hol-h">Holidays</h2>
      <p>Monday to Friday 10:00 to 16:00.</p>
    </section>
  </main>
</body>
</html>""",
            "A dark blue menu bar with three links; the current page, \"Opening times\", is shown as a white pill with bold dark text. Below it are a heading and two sections for term time and holidays.",
            "One attribute, `aria-current=\"page\"`, tells assistive technology which link is current and also drives the styling. The two `section` elements are named by their headings, which makes them landmark regions.",
            expect=[
                "document.querySelectorAll('[aria-current=\"page\"]').length === 1 && document.querySelector('[aria-current=\"page\"]').textContent === 'Opening times'",
                "const a = document.querySelector('[aria-current=\"page\"]'); return getComputedStyle(a).fontWeight === '700' && getComputedStyle(a).backgroundColor === 'rgb(255, 255, 255)'",
                "[...document.querySelectorAll('section')].every(s => document.getElementById(s.getAttribute('aria-labelledby')).tagName === 'H2')",
                "document.querySelector('nav').getAttribute('aria-label') === 'Main'",
            ],
            responsive=True,
        ),
        C(
            "A disclosure button with aria-expanded and aria-controls",
            r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Admissions FAQ</title>
  <style>
    body { font-family: system-ui, sans-serif; margin: 1.5rem; max-width: 40rem; }
    .toggle { width: 100%; text-align: left; font: inherit; padding: .75rem 1rem; background: #eef3fb; border: 1px solid #9db4d8; border-radius: 6px; cursor: pointer; }
    .toggle:focus-visible { outline: 3px solid #b45309; outline-offset: 2px; }
    .toggle[aria-expanded="true"] { background: #d9e6fb; }
    .panel { padding: .75rem 1rem; border: 1px solid #9db4d8; border-top: 0; }
  </style>
</head>
<body>
  <h1>Admissions FAQ</h1>
  <h2><button type="button" class="toggle" id="q1" aria-expanded="false" aria-controls="a1">When do applications close?</button></h2>
  <div class="panel" id="a1" hidden>
    <p>Applications close on 30 June. Late applications are considered only if places remain.</p>
  </div>
  <script>
    const btn = document.getElementById('q1');
    const panel = document.getElementById('a1');
    btn.addEventListener('click', () => {
      const open = btn.getAttribute('aria-expanded') === 'true';
      btn.setAttribute('aria-expanded', String(!open));
      panel.hidden = open;
    });
  </script>
</body>
</html>""",
            "A heading and one full-width question button. The answer is hidden at first. Clicking the button (or pressing Enter or Space while it has focus) shows the answer and darkens the button; clicking again hides it.",
            "A button inside a heading is the pattern recommended for accordions: the heading keeps the outline, the button keeps the keyboard behaviour. `hidden` removes the panel from the page and from the accessibility tree.",
            expect=[
                "const b = document.getElementById('q1'); return b.getAttribute('aria-expanded') === 'false' && document.getElementById('a1').hidden === true && getComputedStyle(document.getElementById('a1')).display === 'none'",
                "const b = document.getElementById('q1'); b.click(); return b.getAttribute('aria-expanded') === 'true' && document.getElementById('a1').hidden === false && getComputedStyle(document.getElementById('a1')).display === 'block'",
                "const b = document.getElementById('q1'); if (b.getAttribute('aria-expanded') === 'false') b.click(); b.click(); return b.getAttribute('aria-expanded') === 'false' && document.getElementById('a1').hidden",
                "document.getElementById('q1').getAttribute('aria-controls') === document.getElementById('a1').id && document.getElementById('q1').closest('h2') !== null",
            ],
            responsive=True,
        ),
        C(
            "Form hints, aria-describedby and a status live region",
            r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Newsletter sign-up</title>
  <style>
    body { font-family: system-ui, sans-serif; margin: 1.5rem; max-width: 32rem; }
    label { display: block; font-weight: 600; margin-top: 1rem; }
    input { font: inherit; padding: .5rem; width: 100%; box-sizing: border-box; border: 2px solid #5b6b7f; border-radius: 4px; }
    input[aria-invalid="true"] { border-color: #b00020; }
    .hint { color: #3d4b5c; font-size: .9rem; margin: .25rem 0 0; }
    .error { color: #b00020; font-weight: 600; margin: .25rem 0 0; }
    button { margin-top: 1rem; font: inherit; padding: .6rem 1.2rem; background: #0b3d91; color: #fff; border: 0; border-radius: 6px; }
    #status { margin-top: 1rem; min-height: 1.5rem; }
  </style>
</head>
<body>
  <h1>Newsletter</h1>
  <form id="f" novalidate>
    <label for="email">Email address</label>
    <input id="email" name="email" type="email" required autocomplete="email" aria-describedby="email-hint email-err">
    <p class="hint" id="email-hint">We send one email a month.</p>
    <p class="error" id="email-err"></p>
    <button type="submit">Subscribe</button>
  </form>
  <div id="status" role="status"></div>
  <script>
    const f = document.getElementById('f');
    const email = document.getElementById('email');
    f.addEventListener('submit', e => {
      e.preventDefault();
      const err = document.getElementById('email-err');
      if (!email.validity.valid) {
        email.setAttribute('aria-invalid', 'true');
        err.textContent = 'Enter an address such as name@example.com.';
        document.getElementById('status').textContent = '';
        email.focus();
      } else {
        email.removeAttribute('aria-invalid');
        err.textContent = '';
        document.getElementById('status').textContent = 'Thank you. You are subscribed.';
      }
    });
  </script>
</body>
</html>""",
            "A heading, one labelled email field with a grey hint, a Subscribe button. Submitting an empty or invalid address turns the border red, shows a red message and returns focus to the field; a valid address shows \"Thank you. You are subscribed.\" below the form.",
            "The field's description is the hint plus the error text, linked by `aria-describedby`. The `status` container exists before the message is written, so the update is announced politely.",
            expect=[
                "const i = document.getElementById('email'); return i.getAttribute('aria-describedby') === 'email-hint email-err' && document.getElementById('email-hint') && document.getElementById('email-err')",
                "const i = document.getElementById('email'); i.value = 'not-an-email'; document.getElementById('f').requestSubmit(); return i.getAttribute('aria-invalid') === 'true' && document.getElementById('email-err').textContent.includes('name@example.com') && document.activeElement === i && getComputedStyle(i).borderTopColor === 'rgb(176, 0, 32)'",
                "const i = document.getElementById('email'); i.value = 'asha@school.example'; document.getElementById('f').requestSubmit(); return !i.hasAttribute('aria-invalid') && document.getElementById('status').textContent === 'Thank you. You are subscribed.' && document.getElementById('email-err').textContent === ''",
                "document.getElementById('status').getAttribute('role') === 'status' && document.querySelector('label[for=email]').textContent === 'Email address'",
            ],
            responsive=True,
        ),
    ],
    after=r"""
## Common mistakes

- Adding `role="button"` to a `div` and forgetting `tabindex="0"` and the Enter/Space handlers.
- `aria-label` that disagrees with the visible text ("Send" on the screen, "Submit form" in the label). Voice-control
  users say what they see, and the command fails.
- Putting `aria-hidden="true"` on a focusable element or on a container that holds focusable elements.
- Creating the live region at the same moment as the message; many screen readers then announce nothing.
- Using `role="alert"` for every notification.
- Leaving `aria-expanded` stuck on `false` after the panel opens.

## Check your understanding

1. Why is `<button>Menu</button>` better than `<div role="button" tabindex="0">Menu</div>`? List three things the
   second version must implement itself.
2. A search field has only a magnifier icon next to it. Which attribute gives it a name, and what is the better
   solution if the design allows visible text?
3. When would you choose `role="alert"` over `role="status"`?
""",
    links=[(MDN + "Web/Accessibility/ARIA", "ARIA (MDN Web Docs)"),
           (MDN + "Web/HTML/Reference/Elements/dialog", "The dialog element (MDN Web Docs)")],
)

L3 = L(
    "Search and Sharing Metadata: Titles, Descriptions, Open Graph and JSON-LD",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- write titles, meta descriptions and canonical links that suit both people and search engines,
- explain how headings, link text, `time` and image alt text support search ranking and snippets,
- add Open Graph and Twitter Card tags so shared links show a good preview,
- describe a page with JSON-LD structured data and audit a page with a short script.

## What search engines can read

Search engines request your HTML, read it and store what they understood so they can match it to a query. They do not
see your design. They see the **title**, the **headings**, the **text**, the **links** (and their anchor text), the
**alt** text of images, the **metadata** in `<head>` and optional **structured data**. Everything in this module's
first lesson also helps SEO: a page that is easy for a screen reader to understand is easy for a crawler to
understand, because both read the same semantic structure.

SEO has no magic tags. Ranking depends mostly on useful content, links from other sites and speed. HTML contributes by
making the content unambiguous and by controlling how the result is *presented*.

## The head elements that matter

| Element | Purpose | Guidance |
|---|---|---|
| `<title>` | The blue link in results and the browser tab | Unique per page, specific first, brand last, about 50 to 60 characters: "Admissions 2027 - Greenfield College" |
| `<meta name="description" content="...">` | May be used as the snippet text | One honest sentence of 70 to 160 characters; not a ranking factor, but it affects clicks |
| `<link rel="canonical" href="...">` | Names the preferred URL when the same page is reachable several ways | Absolute `https` URL of this page |
| `<meta name="viewport" ...>` | Makes the page render at device width | Required for mobile-friendly pages |
| `<meta name="robots" content="noindex">` | Asks engines not to index the page | Use on thank-you pages, test pages and private areas, not on pages you want found |
| `<html lang="en">` | Language of the content | Helps engines and screen readers pick pronunciation and language |

Note that `robots.txt` (a file at the root of the site) controls *crawling*, and the `robots` meta tag controls
*indexing*. A page blocked in `robots.txt` cannot be read, so a `noindex` on it will never be seen.

## Content signals in the body

- **One `h1`** that says what the page is about, then logically nested headings. Engines use the outline to understand
  topics.
- **Descriptive link text.** "Download the 2027 prospectus (PDF)" says more than "click here". Anchor text is a
  strong signal for the target page and is also what screen reader users hear when they list links.
- **Image alt text** that describes the picture; engines use it for image search.
- **`<time datetime="2027-06-30">`** gives dates in a machine-readable form while people read "30 June 2027".
- **Readable URLs** such as `/admissions/apply` rather than `/page?id=482`.
- **Original text** rather than copied text, and one clear topic per page.

## Open Graph and Twitter Cards

When someone pastes your link into a chat or social network, the service fetches the page and builds a preview card
from `<meta property="og:...">` tags (the Open Graph protocol) or the `twitter:` equivalents:

```html
<meta property="og:type" content="website">
<meta property="og:title" content="Open day at Greenfield College">
<meta property="og:description" content="Meet the teachers and tour the labs on 14 March.">
<meta property="og:url" content="https://www.greenfield.example/open-day">
<meta property="og:image" content="https://www.greenfield.example/img/open-day.png">
<meta name="twitter:card" content="summary_large_image">
```

Notice that Open Graph uses the `property` attribute while ordinary metadata uses `name`. The image must be an
absolute URL, usually 1200 by 630 pixels. These tags never change how the page looks in the browser.

## Structured data with JSON-LD

**Structured data** states facts in a vocabulary (schema.org) that engines understand precisely: this page is an
`Event`, it starts on this date, it is free. The recommended format is **JSON-LD** inside a script tag, which keeps it
separate from the visible markup:

```html
<script type="application/ld+json">
{ "@context": "https://schema.org", "@type": "Event", "name": "Open day", "startDate": "2027-03-14T10:00" }
</script>
```

The browser does not run this script (its type is not JavaScript); it is just data that tools can read. Rules: the
data must describe content that is actually visible on the page, must be valid JSON (a trailing comma breaks it) and
should use types the search engine documents (Organization, Event, Article, Product, BreadcrumbList, LocalBusiness).
Structured data makes a page *eligible* for rich results; it never guarantees them.

## Demonstration: audit your own page

Search engines run audits; so can you, in a dozen lines. The third example collects the facts a quick SEO and
accessibility review needs: title length, description length, canonical link, heading structure, images without
alt, links with vague text and valid JSON-LD. Run it on your own page by pasting the function in the developer
console. Use the W3C validator at validator.w3.org for markup errors and the Lighthouse panel in Chrome for a full
report.

## Real-world connection

A college admissions team that publishes an open-day page with a clear title, a one-sentence description, an
`Event` JSON-LD block and Open Graph tags gets a readable search result, a good preview when parents share the link
and fewer support calls about dates, because the date and place are stated in structured form as well as in the
text. The same discipline is used for product pages in shops and for article pages in newsrooms.

## Key takeaways

- Every page needs a unique title, an honest description, a canonical link, the viewport tag and a correct `lang`.
- Content structure (one `h1`, ordered headings, descriptive links, alt text, `time`) is the foundation of SEO.
- Open Graph and Twitter tags control link previews; they use `property` and absolute URLs.
- JSON-LD describes visible content in a machine-readable vocabulary; it must be valid JSON and truthful.
""",
    code=[
        C(
            "Complete head metadata for an open-day page with Open Graph and JSON-LD",
            r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Open Day 2027 - Greenfield College</title>
  <meta name="description" content="Meet our teachers, tour the science labs and ask about courses at the Greenfield College open day on 14 March 2027.">
  <link rel="canonical" href="https://www.greenfield.example/open-day">
  <meta name="robots" content="index, follow">
  <meta property="og:type" content="website">
  <meta property="og:title" content="Open Day 2027 - Greenfield College">
  <meta property="og:description" content="Meet our teachers and tour the science labs on 14 March 2027.">
  <meta property="og:url" content="https://www.greenfield.example/open-day">
  <meta property="og:image" content="https://www.greenfield.example/img/open-day.png">
  <meta name="twitter:card" content="summary_large_image">
  <script type="application/ld+json">
  {
    "@context": "https://schema.org",
    "@type": "Event",
    "name": "Greenfield College Open Day 2027",
    "startDate": "2027-03-14T10:00",
    "endDate": "2027-03-14T15:00",
    "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
    "location": { "@type": "Place", "name": "Greenfield College", "address": "12 Mill Road, Greenfield" },
    "isAccessibleForFree": true
  }
  </script>
  <style>
    body { font-family: system-ui, sans-serif; margin: 0; padding: 1.5rem; max-width: 42rem; line-height: 1.5; }
  </style>
</head>
<body>
  <main>
    <h1>Greenfield College Open Day</h1>
    <p>Join us on <time datetime="2027-03-14">14 March 2027</time> from 10:00 to 15:00 at 12 Mill Road. Entry is free.</p>
    <h2>What you can do</h2>
    <ul>
      <li>Tour the science laboratories</li>
      <li>Talk to teachers about each course</li>
      <li>Ask about scholarships</li>
    </ul>
    <p><a href="admissions.html">Read how to apply for a place in 2027</a></p>
  </main>
</body>
</html>""",
            "A simple page: the heading \"Greenfield College Open Day\", a sentence with the date, a short list and a descriptive link. The metadata is invisible; it shapes search results and link previews.",
            "Open Graph tags use `property`, the JSON-LD block is data (not displayed, not executed) and the visible text states the same date and place that the structured data declares.",
            expect=[
                "document.title.length >= 20 && document.title.length <= 60",
                "const d = document.querySelector('meta[name=description]').content; return d.length >= 70 && d.length <= 160",
                "document.querySelector('link[rel=canonical]').href === 'https://www.greenfield.example/open-day'",
                "['og:type', 'og:title', 'og:description', 'og:url', 'og:image'].every(p => document.querySelector('meta[property=\"' + p + '\"]') && document.querySelector('meta[property=\"' + p + '\"]').content)",
                "document.querySelector('meta[property=\"og:image\"]').content.startsWith('https://')",
                "const j = JSON.parse(document.querySelector('script[type=\"application/ld+json\"]').textContent); return j['@type'] === 'Event' && j['@context'] === 'https://schema.org' && j.startDate.startsWith('2027-03-14')",
                "document.querySelector('time').getAttribute('datetime') === '2027-03-14' && document.querySelectorAll('h1').length === 1",
                "document.querySelector('a').textContent.length > 15",
            ],
            responsive=True,
        ),
        C(
            "Crawlable content: heading order, descriptive links and image text",
            S(r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Science Club Newsletter - April 2027</title>
  <meta name="description" content="Read what the Science Club built this month: a weather station, a robotics demo and the dates of the regional fair.">
  <style>
    body { font-family: system-ui, sans-serif; margin: 0; padding: 1.5rem; max-width: 44rem; line-height: 1.55; }
    figure { margin: 1rem 0; }
    img { max-width: 100%; height: auto; }
    a { color: #0b3d91; }
  </style>
</head>
<body>
  <main>
    <article>
      <h1>Science Club Newsletter</h1>
      <p>Published <time datetime="2027-04-02">2 April 2027</time> by the Science Club committee.</p>
      <h2>The school weather station</h2>
      <figure>
        <img src="@@PIC@@" width="240" height="120" alt="Wind sensor and rain gauge mounted on the school roof">
        <figcaption>The sensors were installed in March.</figcaption>
      </figure>
      <p>Members measured temperature, wind and rainfall every hour for three weeks.
         <a href="weather-data.html">Browse the weather station data tables</a>.</p>
      <h2>Robotics demonstration</h2>
      <h3>What the robot does</h3>
      <p>It follows a black line and stops at obstacles.</p>
      <h3>How to join</h3>
      <p>See <a href="join.html">how to join the Science Club</a> on Thursdays in Lab 2.</p>
    </article>
  </main>
</body>
</html>"""),
            "An article page with a title, publication date, a picture with a caption, two sections and a nested subsection. Both links read as complete phrases.",
            "The outline is h1, h2, h2, h3, h3 with no skipped level. The `time` element carries a machine-readable date, the image has real alt text and no link says \"click here\".",
            expect=[
                "const levels = [...document.querySelectorAll('h1,h2,h3,h4,h5,h6')].map(h => +h.tagName[1]); return levels.join('') === '12233'",
                "[...document.querySelectorAll('a')].every(a => !/^(click here|here|read more|link)$/i.test(a.textContent.trim()) && a.textContent.trim().split(/\\s+/).length >= 3)",
                "document.querySelector('time').dateTime === '2027-04-02'",
                "document.querySelector('img').alt.length > 15 && document.querySelector('figure figcaption')",
                "document.querySelector('article > h1') && document.querySelectorAll('main').length === 1",
            ],
            responsive=True,
        ),
        C(
            "A short audit script for SEO and accessibility basics",
            S(r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Page audit demo - Harbour Cafe menu</title>
  <meta name="description" content="Breakfast and lunch menu of Harbour Cafe with opening hours, allergen information and online ordering details.">
  <link rel="canonical" href="https://www.harbourcafe.example/menu">
  <script type="application/ld+json">{"@context":"https://schema.org","@type":"CafeOrCoffeeShop","name":"Harbour Cafe","servesCuisine":"Breakfast"}</script>
  <style>
    body { font-family: system-ui, sans-serif; margin: 1.5rem; max-width: 40rem; }
    li.pass::before { content: "PASS "; font-weight: 700; color: #0a6b2d; }
    li.fail::before { content: "FAIL "; font-weight: 700; color: #b00020; }
  </style>
</head>
<body>
  <main>
    <h1>Harbour Cafe menu</h1>
    <img src="@@PIC@@" width="120" height="60" alt="Counter with fresh bread and coffee">
    <h2>Audit report</h2>
    <ul id="report"></ul>
  </main>
  <script>
    function audit(doc) {
      const checks = [];
      const add = (name, ok) => checks.push({ name, ok: !!ok });
      add('Title 20-60 characters', doc.title.length >= 20 && doc.title.length <= 60);
      const d = doc.querySelector('meta[name=description]');
      add('Description 70-160 characters', d && d.content.length >= 70 && d.content.length <= 160);
      add('Canonical link is absolute https', (doc.querySelector('link[rel=canonical]') || {}).href?.startsWith('https://'));
      add('Exactly one h1', doc.querySelectorAll('h1').length === 1);
      add('Every image has alt', [...doc.images].every(i => i.hasAttribute('alt')));
      add('Language declared', doc.documentElement.lang);
      add('No vague link text', [...doc.links].every(a => !/^(click here|here|more)$/i.test(a.textContent.trim())));
      let json = false;
      try { json = !!JSON.parse(doc.querySelector('script[type="application/ld+json"]').textContent)['@type']; } catch (e) { json = false; }
      add('JSON-LD parses and has a type', json);
      return checks;
    }
    const ul = document.getElementById('report');
    for (const c of audit(document)) {
      const li = document.createElement('li');
      li.className = c.ok ? 'pass' : 'fail';
      li.textContent = c.name;
      ul.append(li);
    }
  </script>
</body>
</html>"""),
            "A menu page with a heading, a picture and an audit report: eight lines, each starting with a green PASS or a red FAIL. On this page every line passes.",
            "The function takes the document as a parameter, so you can call `audit(document)` in the console of any page you want to inspect. Rules like these are what Lighthouse and other tools automate at a larger scale.",
            expect=[
                "document.querySelectorAll('#report li').length === 8",
                "document.querySelectorAll('#report li.pass').length === 8 && document.querySelectorAll('#report li.fail').length === 0",
                "getComputedStyle(document.querySelector('#report li.pass'), '::before').content.includes('PASS')",
                "const bad = new DOMParser().parseFromString('<html><head><title>x</title></head><body><h1>a</h1><h1>b</h1><img src=y></body></html>', 'text/html'); const r = audit(bad); return r.filter(c => !c.ok).length >= 5",
            ],
            responsive=True,
        ),
    ],
    after=r"""
## Common mistakes

- The same title and description on every page of the site.
- Keyword stuffing in the title, description or alt text ("cheap shoes best shoes buy shoes").
- Marking up content in JSON-LD that does not appear on the page, or leaving a trailing comma that makes the JSON
  invalid.
- Blocking a page in `robots.txt` and expecting `noindex` to work on it.
- Using relative URLs in `og:image` or `canonical`, so previews and duplicate detection fail.
- Hiding the real content inside images or scripts so there is no text for crawlers to read.

## Check your understanding

1. Which controls the *appearance of a shared link*: `meta description`, Open Graph tags or JSON-LD? Which can make the
   page eligible for a rich result?
2. Why should a "Thank you for your order" page often have `noindex`?
3. Rewrite the link "Click here" so that it would still make sense in a list of all links on the page.
""",
    links=[("https://developers.google.com/search/docs/fundamentals/seo-starter-guide", "SEO starter guide (Google Search Central)"),
           ("https://ogp.me/", "The Open Graph protocol"),
           ("https://developers.google.com/search/docs/appearance/structured-data/intro-structured-data", "Introduction to structured data (Google Search Central)")],
)

PRACTICE = L(
    "Practice: Repair, Describe and Optimise Pages (Three Levels)",
    55,
    r"""
## How to use this lesson

Create a folder `module-10`. For every level write your own page first, test it with the keyboard and with the
developer tools, and only then open the solution. Each solution is a complete page checked in a real browser.

## Level 1 - Beginner: fix the image and landmark problems

A community centre page uses `div` elements for everything and has images without proper text. Rebuild it as
semantic HTML:

- a `header` with the centre name, a `nav` labelled "Main" with two links, a `main` with an `h1` and an `h2`, and a
  `footer`,
- one informative image with useful `alt` text and one decorative image with `alt=""`,
- a skip link to the main content.

**Success criteria:** one `main`, a working skip link, every `img` has `alt`, the decorative one is empty, the
`nav` has an accessible name.

## Level 2 - Intermediate: an accessible FAQ

Build a page "Library FAQ" with two questions. Each question is a heading that contains a button with
`aria-expanded` and `aria-controls`. Panels start hidden and open one at a time (opening one closes the other).
Add a status region that says which question is open.

**Success criteria:** buttons toggle `aria-expanded` correctly, only one panel is visible at a time, the status
region text updates, panels use `hidden`.

## Level 3 - Advanced challenge: metadata and an audit

Take the event page described below and complete its head: a title of 20 to 60 characters, a description of 70 to
160 characters, a canonical link, Open Graph tags, `twitter:card` and JSON-LD for an `Event` (name, start date,
location). Add one visible sentence that repeats the date, a `time` element with a `datetime` value, and a small
script that prints PASS or FAIL for the length rules and the presence of each tag.

**Success criteria:** every check in your audit prints PASS, the JSON-LD parses and matches the visible date.
""",
    code=[
        C(
            "Level 1 solution: semantic community centre page",
            S(r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Eastside Community Centre - Classes</title>
  <style>
    body { font-family: system-ui, sans-serif; margin: 0; line-height: 1.5; }
    .skip { position: absolute; left: -999px; top: 0; background: #0b3d91; color: #fff; padding: .5rem 1rem; }
    .skip:focus { left: 0; }
    header, main, footer { padding: 1rem 1.5rem; }
    header { background: #e6f2ee; display: flex; gap: 1rem; align-items: center; flex-wrap: wrap; }
    nav a { margin-right: 1rem; color: #0b3d91; }
    a:focus-visible { outline: 3px solid #b45309; outline-offset: 2px; }
    footer { background: #f1f1f1; }
    img { max-width: 100%; height: auto; }
  </style>
</head>
<body>
  <a class="skip" href="#content">Skip to main content</a>
  <header>
    <img src="@@PIC@@" width="60" height="30" alt="" class="decor">
    <strong>Eastside Community Centre</strong>
    <nav aria-label="Main"><a href="classes.html">Classes</a> <a href="visit.html">Visit us</a></nav>
  </header>
  <main id="content" tabindex="-1">
    <h1>Classes this term</h1>
    <img src="@@PIC@@" width="240" height="120" alt="Volunteers setting up tables for the Saturday pottery class" class="info">
    <h2>Saturday pottery</h2>
    <p>Beginners welcome. All materials are provided.</p>
  </main>
  <footer><p>Eastside Community Centre, 4 Park Lane.</p></footer>
</body>
</html>"""),
            "A green banner with the centre name and two links, a heading \"Classes this term\", a picture, a pottery section and a grey footer. The skip link appears when focused.",
            expect=[
                "document.querySelectorAll('main').length === 1 && document.querySelector('.skip').getAttribute('href') === '#content' && document.getElementById('content').tagName === 'MAIN'",
                "[...document.querySelectorAll('img')].every(i => i.hasAttribute('alt')) && document.querySelector('.decor').alt === '' && document.querySelector('.info').alt.length > 20",
                "document.querySelector('nav').getAttribute('aria-label') === 'Main' && document.querySelector('header') && document.querySelector('footer')",
                "const a = document.querySelector('.skip'); const off = a.getBoundingClientRect().right <= 0; a.focus(); await new Promise(r => setTimeout(r, 50)); return off && a.getBoundingClientRect().left === 0",
            ],
            responsive=True,
        ),
        C(
            "Level 2 solution: one-at-a-time FAQ with a status region",
            r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Library FAQ</title>
  <style>
    body { font-family: system-ui, sans-serif; margin: 1.5rem; max-width: 38rem; }
    h2 { margin: .5rem 0 0; font-size: 1rem; }
    .q { width: 100%; text-align: left; font: inherit; padding: .7rem 1rem; background: #f2f6fb; border: 1px solid #8ea6cc; cursor: pointer; }
    .q[aria-expanded="true"] { background: #dbe7fa; }
    .q:focus-visible { outline: 3px solid #b45309; outline-offset: 2px; }
    .a { padding: .7rem 1rem; border: 1px solid #8ea6cc; border-top: 0; }
  </style>
</head>
<body>
  <h1>Library FAQ</h1>
  <h2><button type="button" class="q" id="q1" aria-expanded="false" aria-controls="a1">How many books can I borrow?</button></h2>
  <div class="a" id="a1" hidden><p>Students may borrow six books for three weeks.</p></div>
  <h2><button type="button" class="q" id="q2" aria-expanded="false" aria-controls="a2">Can I renew online?</button></h2>
  <div class="a" id="a2" hidden><p>Yes. Sign in to the catalogue and choose Renew twice per book.</p></div>
  <p id="status" role="status"></p>
  <script>
    const buttons = [...document.querySelectorAll('.q')];
    const status = document.getElementById('status');
    buttons.forEach(btn => btn.addEventListener('click', () => {
      const willOpen = btn.getAttribute('aria-expanded') === 'false';
      buttons.forEach(b => {
        b.setAttribute('aria-expanded', 'false');
        document.getElementById(b.getAttribute('aria-controls')).hidden = true;
      });
      if (willOpen) {
        btn.setAttribute('aria-expanded', 'true');
        document.getElementById(btn.getAttribute('aria-controls')).hidden = false;
        status.textContent = 'Open question: ' + btn.textContent;
      } else {
        status.textContent = 'All questions closed';
      }
    }));
  </script>
</body>
</html>""",
            "Two question buttons. Opening one shows its answer and closes the other; the line below says which question is open, or that all are closed.",
            expect=[
                "document.querySelectorAll('.a:not([hidden])').length === 0 && [...document.querySelectorAll('.q')].every(b => b.getAttribute('aria-expanded') === 'false')",
                "document.getElementById('q1').click(); return document.getElementById('q1').getAttribute('aria-expanded') === 'true' && !document.getElementById('a1').hidden && document.getElementById('a2').hidden && document.getElementById('status').textContent === 'Open question: How many books can I borrow?'",
                "document.getElementById('q2').click(); return document.getElementById('q1').getAttribute('aria-expanded') === 'false' && document.getElementById('a1').hidden && !document.getElementById('a2').hidden",
                "document.getElementById('q2').click(); document.getElementById('q2').click(); return document.querySelectorAll('.a:not([hidden])').length === 0 && document.getElementById('status').textContent === 'All questions closed'",
                "[...document.querySelectorAll('.q')].every(b => b.closest('h2'))",
            ],
            responsive=True,
        ),
        C(
            "Level 3 solution: event page with full metadata and an audit report",
            r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Robotics Fair 2027 - Hillview School</title>
  <meta name="description" content="Watch student robots compete, try the build stations and meet the Hillview School robotics team at the fair on 8 May 2027.">
  <link rel="canonical" href="https://www.hillview.example/robotics-fair">
  <meta property="og:type" content="website">
  <meta property="og:title" content="Robotics Fair 2027 - Hillview School">
  <meta property="og:description" content="Student robots, build stations and demos on 8 May 2027.">
  <meta property="og:url" content="https://www.hillview.example/robotics-fair">
  <meta property="og:image" content="https://www.hillview.example/img/robotics-fair.png">
  <meta name="twitter:card" content="summary_large_image">
  <script type="application/ld+json">
  {"@context": "https://schema.org", "@type": "Event", "name": "Hillview School Robotics Fair 2027",
   "startDate": "2027-05-08T09:30", "location": {"@type": "Place", "name": "Hillview School Hall", "address": "Hillview Road"}}
  </script>
  <style>
    body { font-family: system-ui, sans-serif; margin: 1.5rem; max-width: 40rem; line-height: 1.5; }
    .pass { color: #0a6b2d; font-weight: 700; }
    .fail { color: #b00020; font-weight: 700; }
  </style>
</head>
<body>
  <main>
    <h1>Hillview School Robotics Fair</h1>
    <p>The fair takes place on <time datetime="2027-05-08">8 May 2027</time> in the school hall, starting at 09:30.</p>
    <h2>Page checks</h2>
    <ul id="checks"></ul>
  </main>
  <script>
    const checks = [
      ['Title length', document.title.length >= 20 && document.title.length <= 60],
      ['Description length', (m => m.length >= 70 && m.length <= 160)(document.querySelector('meta[name=description]').content)],
      ['Canonical link', !!document.querySelector('link[rel=canonical]')],
      ['Open Graph title', !!document.querySelector('meta[property="og:title"]')],
      ['Open Graph image', !!document.querySelector('meta[property="og:image"]')],
      ['Twitter card', !!document.querySelector('meta[name="twitter:card"]')],
      ['JSON-LD date matches visible date', JSON.parse(document.querySelector('script[type="application/ld+json"]').textContent).startDate.slice(0, 10) === document.querySelector('time').dateTime]
    ];
    const ul = document.getElementById('checks');
    checks.forEach(([name, ok]) => {
      const li = document.createElement('li');
      li.className = ok ? 'pass' : 'fail';
      li.textContent = (ok ? 'PASS: ' : 'FAIL: ') + name;
      ul.append(li);
    });
  </script>
</body>
</html>""",
            "A heading, a sentence with the date and a list of seven checks, each starting with PASS in green.",
            expect=[
                "document.querySelectorAll('#checks li').length === 7 && document.querySelectorAll('#checks li.fail').length === 0",
                "document.title.length >= 20 && document.title.length <= 60 && document.querySelector('meta[name=description]').content.length >= 70",
                "const j = JSON.parse(document.querySelector('script[type=\"application/ld+json\"]').textContent); return j['@type'] === 'Event' && j.location.name.length > 0 && j.startDate.slice(0, 10) === document.querySelector('time').dateTime",
                "document.querySelector('meta[name=\"twitter:card\"]').content === 'summary_large_image' && document.querySelector('link[rel=canonical]').href.startsWith('https://')",
            ],
            responsive=True,
        ),
    ],
    links=[(MDN + "Web/HTML/Reference/Elements/meta/name", "Standard metadata names (MDN Web Docs)")],
)

ASSESS = L(
    "Module 10 Quiz and Assignment: Accessibility and SEO",
    50,
    r"""
## About this assessment

The quiz covers text alternatives, keyboard access, ARIA and search metadata. The assignment asks you to bring a
plain page up to a professional standard for accessibility and sharing. Attempt both before reading the answer key
and the reference solution.
""",
    quiz=[
        Q("mcq", "A decorative flourish between two paragraphs conveys no information. What is the best markup?", 1,
          "An empty `alt` tells assistive technology to skip the image. A missing alt can cause the file name to be read; descriptive alt would add noise.",
          options=["<img src=\"swirl.svg\">", "<img src=\"swirl.svg\" alt=\"\">", "<img src=\"swirl.svg\" alt=\"decoration\">", "<img src=\"swirl.svg\" title=\"swirl\">"]),
        Q("multi", "Which of these help a keyboard-only user? Choose all that apply.", [0, 2, 3],
          "A skip link, a visible focus style and native buttons all help. Removing the outline harms keyboard users.",
          options=["A skip link to the main content", "outline: none on every element", "Using button for actions", "A visible :focus-visible style"]),
        Q("truefalse", "Adding role=\"button\" to a div makes it focusable and operable with Enter and Space.", False,
          "ARIA changes only the announced role. You must add tabindex and key handlers yourself, or simply use a button."),
        Q("mcq", "What is the minimum contrast ratio WCAG AA asks for normal-size body text?", 2,
          "Normal text needs 4.5:1. Large text and the boundaries of controls need 3:1.",
          options=["2:1", "3:1", "4.5:1", "7:1 only"]),
        Q("short", "Which attribute links a field to the id of a hint or error message that describes it?", "aria-describedby",
          "`aria-describedby` points to the ids of elements whose text is read as the control's description."),
        Q("output", "What does a screen reader user rely on to hear a message that a script inserts into an empty `<div role=\"status\"></div>`?", "live region",
          "`role=\"status\"` creates a polite live region. Because it existed before the text changed, the update is announced."),
        Q("fill", "Complete the meta tag: <meta ____=\"description\" content=\"...\"> (the attribute that names the metadata).", "name",
          "Standard metadata uses the `name` attribute; Open Graph tags use `property`."),
        Q("debug", "A page shows the footer menu and main menu as `<nav>` elements with no labels. What small change makes them distinguishable to screen reader users?",
          "Add aria-label to each nav.",
          "Give each landmark a distinct name such as `aria-label=\"Main\"` and `aria-label=\"Footer\"`."),
        Q("mcq", "Which structured-data format is placed in a script element with type application/ld+json?", 3,
          "JSON-LD is JSON that uses a schema.org vocabulary. It is not executed and is not shown.",
          options=["Microdata", "RDFa", "Open Graph", "JSON-LD"]),
        Q("truefalse", "A page that is blocked in robots.txt can still reliably be kept out of the index with a noindex meta tag.", False,
          "A blocked page is never fetched, so the crawler never sees the noindex tag. Allow crawling and use noindex, or use other access controls."),
    ],
    assignment=A(
        "Upgrade the Lakeside School open-day page",
        "Starting from the plain page in the starter code, produce an accessible, well-described page for the Lakeside School open day. The content stays the same; the structure, text alternatives, keyboard support and metadata must be professional.",
        ["Add `lang`, a unique title of 20 to 60 characters, a meta description of 70 to 160 characters and a canonical link.",
         "Use `header`, labelled `nav`, one `main`, and `footer`; add a skip link that works and appears on focus.",
         "Use one `h1` and a correct, unbroken heading outline; replace every vague link text with descriptive text.",
         "Give the informative image real alt text and mark the decorative image with `alt=\"\"`.",
         "Add a disclosure (button with `aria-expanded` and `aria-controls`) for the programme details.",
         "Add Open Graph tags, `twitter:card` and a valid JSON-LD `Event` that matches the visible date.",
         "Provide visible focus styling and text colours that meet 4.5:1 contrast."],
        [("Landmarks, headings and skip link", 20), ("Text alternatives and link text", 15), ("Accessible disclosure widget", 20),
         ("Title, description, canonical and Open Graph", 20), ("Valid JSON-LD that matches the page", 15), ("Focus style and contrast", 10)],
        ["Start with the skeleton: header, nav, main, footer.", "Test the skip link by pressing Tab right after loading.",
         "Compute your contrast ratios in the developer tools colour picker.", "Parse your JSON-LD with `JSON.parse` in the console to find commas that do not belong."],
        C(
            "Assignment reference solution",
            S(r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Open Day 2027 - Lakeside School</title>
  <meta name="description" content="Visit Lakeside School on 20 February 2027 to meet teachers, see the classrooms and hear how the new programme works.">
  <link rel="canonical" href="https://www.lakeside.example/open-day">
  <meta property="og:type" content="website">
  <meta property="og:title" content="Open Day 2027 - Lakeside School">
  <meta property="og:description" content="Meet teachers and see classrooms on 20 February 2027.">
  <meta property="og:url" content="https://www.lakeside.example/open-day">
  <meta property="og:image" content="https://www.lakeside.example/img/open-day.png">
  <meta name="twitter:card" content="summary_large_image">
  <script type="application/ld+json">
  {"@context": "https://schema.org", "@type": "Event", "name": "Lakeside School Open Day 2027",
   "startDate": "2027-02-20T10:00", "endDate": "2027-02-20T14:00",
   "location": {"@type": "Place", "name": "Lakeside School", "address": "1 Lake Avenue"}, "isAccessibleForFree": true}
  </script>
  <style>
    body { font-family: system-ui, sans-serif; margin: 0; line-height: 1.55; color: #1b1b1b; }
    .skip { position: absolute; left: -999px; top: 0; background: #0b3d91; color: #fff; padding: .5rem 1rem; }
    .skip:focus { left: 0; }
    header, main, footer { padding: 1rem 1.5rem; }
    header { background: #0b3d91; color: #fff; display: flex; flex-wrap: wrap; gap: 1rem; align-items: center; }
    header a { color: #fff; }
    a { color: #0b3d91; }
    a:focus-visible, button:focus-visible { outline: 3px solid #b45309; outline-offset: 2px; }
    .more { font: inherit; padding: .5rem 1rem; background: #eef3fb; border: 1px solid #8ea6cc; cursor: pointer; }
    footer { background: #f1f1f1; }
    img { max-width: 100%; height: auto; }
  </style>
</head>
<body>
  <a class="skip" href="#main">Skip to main content</a>
  <header>
    <strong>Lakeside School</strong>
    <nav aria-label="Main"><a href="about.html">About the school</a> <a href="apply.html">Apply online</a></nav>
  </header>
  <main id="main" tabindex="-1">
    <h1>Open day on <time datetime="2027-02-20">20 February 2027</time></h1>
    <img src="@@PIC@@" width="240" height="120" alt="Classroom with desks arranged in groups and a tall window">
    <img src="@@PIC@@" width="30" height="15" alt="" class="decor">
    <p>Come between 10:00 and 14:00 to meet our teachers and see the classrooms.</p>
    <h2>The new programme</h2>
    <button type="button" class="more" id="more-btn" aria-expanded="false" aria-controls="more-panel">Show programme details</button>
    <div id="more-panel" hidden>
      <p>Mornings focus on core subjects, afternoons on projects in small teams.</p>
    </div>
    <h2>Next steps</h2>
    <p><a href="apply.html">Apply for a place at Lakeside School</a></p>
  </main>
  <footer><p>Lakeside School, 1 Lake Avenue.</p></footer>
  <script>
    const b = document.getElementById('more-btn');
    const p = document.getElementById('more-panel');
    b.addEventListener('click', () => {
      const open = b.getAttribute('aria-expanded') === 'true';
      b.setAttribute('aria-expanded', String(!open));
      p.hidden = open;
      b.textContent = open ? 'Show programme details' : 'Hide programme details';
    });
  </script>
</body>
</html>"""),
            "A blue header with the school name and two links, a heading with the date, a classroom picture, an introduction, a button that shows or hides the programme details and a final link. Tab reveals the skip link first.",
            expect=[
                "document.documentElement.lang === 'en' && document.title.length >= 20 && document.title.length <= 60 && document.querySelector('meta[name=description]').content.length >= 70 && document.querySelector('meta[name=description]').content.length <= 160",
                "document.querySelector('link[rel=canonical]').href.startsWith('https://') && document.querySelectorAll('main').length === 1 && document.querySelector('nav').getAttribute('aria-label') === 'Main'",
                "const a = document.querySelector('.skip'); const off = a.getBoundingClientRect().right <= 0; a.focus(); await new Promise(r => setTimeout(r, 50)); return off && a.getBoundingClientRect().left === 0",
                "document.querySelectorAll('h1').length === 1 && [...document.querySelectorAll('h1,h2')].map(h => h.tagName).join() === 'H1,H2,H2'",
                "[...document.querySelectorAll('img')].every(i => i.hasAttribute('alt')) && document.querySelector('.decor').alt === '' && document.querySelector('img').alt.length > 20",
                "const b = document.getElementById('more-btn'); const p = document.getElementById('more-panel'); const a0 = b.getAttribute('aria-expanded') === 'false' && p.hidden; b.click(); const a1 = b.getAttribute('aria-expanded') === 'true' && !p.hidden; b.click(); return a0 && a1 && p.hidden",
                "const j = JSON.parse(document.querySelector('script[type=\"application/ld+json\"]').textContent); return j['@type'] === 'Event' && j.startDate.slice(0, 10) === document.querySelector('time').dateTime",
                "['og:title', 'og:description', 'og:url', 'og:image'].every(p => document.querySelector('meta[property=\"' + p + '\"]')) && document.querySelector('meta[name=\"twitter:card\"]')",
                "[...document.querySelectorAll('a')].every(a => a.textContent.trim().split(/\\s+/).length >= 2 && !/click here/i.test(a.textContent))",
                CONTRAST + "const h = document.querySelector('header'); const hs = getComputedStyle(h); const p = getComputedStyle(document.querySelector('p')); return ratio(hs.color, hs.backgroundColor) >= 4.5 && ratio(p.color, 'rgb(255, 255, 255)') >= 4.5",
            ],
            responsive=True,
        ),
        starter=r"""<!DOCTYPE html>
<html>
<head>
  <title>Open Day</title>
</head>
<body>
  <div class="top"><b>Lakeside School</b> <a href="about.html">click here</a></div>
  <div>
    <h3>Open day on 20 February 2027</h3>
    <img src="classroom.png">
    <img src="swirl.png">
    <p>Come between 10:00 and 14:00 to meet our teachers.</p>
    <h5>The new programme</h5>
    <p>Mornings focus on core subjects, afternoons on projects.</p>
    <a href="apply.html">here</a>
  </div>
</body>
</html>""",
    ),
)

MODULE = MOD(
    "Accessibility and SEO Fundamentals",
    "Build pages that everyone can perceive and operate, name and announce widgets with ARIA, and describe pages for search engines and link previews.",
    [L1, L2, L3], PRACTICE, ASSESS,
)
