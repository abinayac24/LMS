"""HTML-101 Module 11: Advanced Forms, Validation and Web Components Fundamentals."""

from h import A, C, L, MOD, Q

MDN = "https://developer.mozilla.org/en-US/docs/"


def pg(title, body, extra=""):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>{extra}
</head>
<body>
{body}
</body>
</html>"""


L1 = L(
    "The Constraint Validation API: validity, checkValidity and Custom Messages",
    50,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- explain what the browser validates for free and what it does not,
- read an input's `validity` object and `validationMessage`,
- write custom rules with `setCustomValidity`,
- use `novalidate` and `checkValidity()` to build your own error display.

## What the browser validates

You met validation attributes in module 7: `required`, `minlength`, `maxlength`, `min`, `max`, `step`, `pattern` and the
`type` of the control (`email`, `url`, `number`). The browser checks them when the form is submitted and shows a bubble. Every form control also exposes the
**Constraint Validation API**:

| Member | Meaning |
|---|---|
| `el.validity` | Object of flags: `valueMissing`, `typeMismatch`, `patternMismatch`, `tooShort`, `tooLong`, `rangeUnderflow`, `rangeOverflow`, `stepMismatch`, `customError`, `valid` |
| `el.validationMessage` | The browser's message for the first problem |
| `el.checkValidity()` | Returns true/false (and fires `invalid` on failing fields) |
| `el.reportValidity()` | Like `checkValidity()` but also shows the bubble |
| `el.setCustomValidity(msg)` | Marks the field invalid with your message; an empty string clears it |
| `form.noValidate` / `novalidate` | Stop the automatic bubble so you can show your own errors |

## Custom rules

Some rules cannot be expressed with attributes: "the two passwords must match", "the end date is after the start date". Run your check in
JavaScript and call `setCustomValidity('message')` when it fails or `setCustomValidity('')` when it passes. **Always clear the message**: a leftover
custom message keeps the field invalid.

## Server-side validation still matters

Client-side validation improves the experience but anyone can bypass it (DevTools, a script). The server must validate again. Never rely on the browser alone.

## Step by step: a sign-up form

1. Fields: username (3-12 letters), email, password (at least 8 characters), confirm password.
2. Use the attributes for the rules they can express.
3. Add the "passwords must match" rule with `setCustomValidity`.
4. Set `novalidate` and on submit show a summary of all invalid fields from `validationMessage`.

## Real-world connection

Every sign-up and checkout form uses these pieces. Good forms validate on blur or submit, put messages next to the field
(`aria-describedby`) and keep all the rules in one place.

## Key takeaways

- The validity object tells exactly why a field is invalid.
- `setCustomValidity` adds rules attributes cannot express; clear it when valid.
- Client validation helps users; the server must still validate.
""",
    code=[
        C(
            "Built-in rules and a custom password-match rule",
            pg("Sign up", """  <h1>Sign up</h1>
  <form id="f" novalidate>
    <p><label for="user">Username (3-12 letters)</label><br>
       <input id="user" name="user" required pattern="[A-Za-z]{3,12}" autocomplete="username"></p>
    <p><label for="mail">Email</label><br><input id="mail" name="mail" type="email" required autocomplete="email"></p>
    <p><label for="pw">Password (at least 8 characters)</label><br><input id="pw" name="pw" type="password" minlength="8" required autocomplete="new-password"></p>
    <p><label for="pw2">Confirm password</label><br><input id="pw2" name="pw2" type="password" required autocomplete="new-password"></p>
    <button type="submit">Create account</button>
  </form>
  <ul id="errors" role="alert"></ul>
  <script>
    const f = document.getElementById('f');
    function matchRule() {
      f.pw2.setCustomValidity(f.pw2.value !== f.pw.value ? 'Passwords do not match' : '');
    }
    f.pw.addEventListener('input', matchRule);
    f.pw2.addEventListener('input', matchRule);
    f.addEventListener('submit', function (e) {
      e.preventDefault();
      matchRule();
      const list = document.getElementById('errors');
      list.replaceChildren();
      [...f.elements].filter(function (el) { return el.willValidate && !el.checkValidity(); }).forEach(function (el) {
        const li = document.createElement('li');
        li.textContent = el.labels[0].textContent.split(' (')[0] + ': ' + el.validationMessage;
        list.appendChild(li);
      });
      if (!list.children.length) list.textContent = 'All fields are valid';
    });
  </script>"""),
            "A sign-up form with four labelled fields. Pressing Create account with empty fields lists an error for each field. Typing different passwords gives \"Passwords do not match\"; when everything is correct the page says \"All fields are valid\".",
            "The messages come from the browser (they appear in the user's language) except the password-match message, which is yours.",
            expect=[
                "const f = document.getElementById('f'); f.requestSubmit(); return document.querySelectorAll('#errors li').length === 4",
                "const f = document.getElementById('f'); f.user.value = 'ab'; return f.user.validity.patternMismatch && !f.user.validity.valueMissing",
                "const f = document.getElementById('f'); f.mail.value = 'not-an-email'; return f.mail.validity.typeMismatch",
                "const f = document.getElementById('f'); f.pw.value = 'short'; return f.pw.validity.tooShort === false && f.pw.validity.valid === true",
                "const f = document.getElementById('f'); f.pw.value = 'longenough'; f.pw2.value = 'different'; f.pw2.dispatchEvent(new Event('input')); return f.pw2.validity.customError && f.pw2.validationMessage === 'Passwords do not match'",
                "const f = document.getElementById('f'); f.user.value = 'Student'; f.mail.value = 'a@b.co'; f.pw.value = 'longenough'; f.pw2.value = 'longenough'; f.requestSubmit(); return document.getElementById('errors').textContent === 'All fields are valid'",
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Forgetting to clear `setCustomValidity` so the field stays invalid forever.
- Using only client-side validation for security-critical rules.
- Showing errors only in colour; always include text.

## Check your understanding

1. Why can `minlength` pass for a value typed by script?
2. What does `reportValidity()` do that `checkValidity()` does not?
""",
    links=[(MDN + "Web/HTML/Guides/Constraint_validation", "Constraint validation (MDN Web Docs)"),
           (MDN + "Learn_web_development/Core/Structuring_content/HTML_forms", "HTML forms (MDN Web Docs)")],
)

L2 = L(
    "Accessible Error Messages, FormData and Progressive Enhancement",
    50,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- connect error text to fields with `aria-describedby` and `aria-invalid`,
- move focus to the first error and announce the error count,
- collect values with `FormData` and send them with `fetch` (conceptually),
- explain progressive enhancement for forms.

## Errors that everyone can perceive

A red border alone is invisible to colour-blind users and to a screen reader. A well-built error:

1. is text next to the field, referenced by `aria-describedby="field-error"`,
2. sets `aria-invalid="true"` on the field,
3. is summarised at the top ("2 errors") in an element with `role="alert"` or `role="status"`,
4. moves keyboard focus to the first invalid field.

When the user corrects the field, remove the message and set `aria-invalid="false"`.

## FormData

`new FormData(form)` collects the named, enabled controls of a form into an object you can iterate, convert with
`Object.fromEntries(new FormData(form))` or send as the body of `fetch(url, { method: 'POST', body: formData })`. It also handles file uploads. Controls without a
`name` are skipped, and unchecked checkboxes are not included.

## Progressive enhancement

Build the form so it works with plain HTML first: `action`, `method`, labels and validation attributes. A visitor with JavaScript
disabled (or a script error) can still submit it. Then *enhance* it with scripts for inline errors and `fetch`. If JavaScript fails, the base experience remains.

## Step by step

1. Take the sign-up form from the previous lesson.
2. For each field add an empty `<span id="user-error" class="error"></span>` and `aria-describedby`.
3. On submit show the message text in the span and set `aria-invalid`.
4. Focus the first invalid field and update a `role="alert"` summary.
5. Print the collected data with `Object.fromEntries(new FormData(form))` instead of sending it.

## Real-world connection

Government and banking portals are required to meet accessibility standards: error identification and suggestion are explicit criteria,
and they are met by exactly these attributes.

## Key takeaways

- Connect messages with `aria-describedby`, flag with `aria-invalid`, summarise, move focus.
- `FormData` gathers the submitted values; unnamed controls are skipped.
- Make the form work without scripts first, then enhance it.
""",
    code=[
        C(
            "Accessible inline errors, focus management and FormData",
            pg("Contact form", """  <h1>Contact us</h1>
  <p id="summary" role="alert" tabindex="-1"></p>
  <form id="f" action="/contact" method="post" novalidate>
    <p><label for="name">Name</label><br>
       <input id="name" name="name" required aria-describedby="name-error">
       <span id="name-error" class="error"></span></p>
    <p><label for="mail">Email</label><br>
       <input id="mail" name="mail" type="email" required aria-describedby="mail-error">
       <span id="mail-error" class="error"></span></p>
    <p><label><input type="checkbox" name="news" value="yes"> Send me the newsletter</label></p>
    <button type="submit">Send</button>
  </form>
  <pre id="data"></pre>
  <script>
    const f = document.getElementById('f');
    f.addEventListener('submit', function (e) {
      e.preventDefault();
      let first = null, count = 0;
      [...f.elements].filter(function (el) { return el.willValidate && el.name; }).forEach(function (el) {
        const err = document.getElementById(el.id + '-error');
        if (!err) return;
        const bad = !el.checkValidity();
        el.setAttribute('aria-invalid', String(bad));
        err.textContent = bad ? el.validationMessage : '';
        if (bad) { count++; if (!first) first = el; }
      });
      document.getElementById('summary').textContent = count ? count + ' fields need attention' : 'Thank you';
      if (first) first.focus();
      document.getElementById('data').textContent = count ? '' : JSON.stringify(Object.fromEntries(new FormData(f)));
    });
  </script>""", "\n  <style> .error { color: #b00020; } [aria-invalid=true] { border: 2px solid #b00020; } </style>"),
            "A contact form. Pressing Send with empty fields shows \"2 fields need attention\", a red message beside each field and puts the cursor in the Name field. With valid data the page says \"Thank you\" and prints a line such as {\"name\":\"Asha\",\"mail\":\"a@b.co\",\"news\":\"yes\"}.",
            "The checkbox only appears in the output when it is checked. Fields without a `name` are never included.",
            expect=[
                "const f = document.getElementById('f'); f.requestSubmit(); return document.getElementById('summary').textContent === '2 fields need attention' && document.activeElement === f.name",
                "const f = document.getElementById('f'); f.requestSubmit(); return f.name.getAttribute('aria-invalid') === 'true' && document.getElementById('name-error').textContent.length > 0 && f.name.getAttribute('aria-describedby') === 'name-error'",
                "const f = document.getElementById('f'); f.name.value = 'Asha'; f.mail.value = 'a@b.co'; f.news.checked = true; f.requestSubmit(); return document.getElementById('data').textContent === '{\"name\":\"Asha\",\"mail\":\"a@b.co\",\"news\":\"yes\"}'",
                "const f = document.getElementById('f'); f.name.value = 'Asha'; f.mail.value = 'a@b.co'; f.requestSubmit(); return JSON.parse(document.getElementById('data').textContent).news === undefined && f.name.getAttribute('aria-invalid') === 'false'",
                "document.getElementById('summary').getAttribute('role') === 'alert'",
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Showing the message only as a tooltip or colour.
- Forgetting to clear `aria-invalid` after the user fixes a field.
- Building a form that cannot be submitted without JavaScript when it does not need to be.

## Check your understanding

1. Which attribute links an error message to its field?
2. Why does `FormData` omit an unchecked checkbox?
""",
    links=[(MDN + "Web/API/FormData", "FormData (MDN Web Docs)"),
           (MDN + "Web/Accessibility/ARIA/Reference/Attributes/aria-invalid", "aria-invalid (MDN Web Docs)")],
)

L3 = L(
    "Web Components Fundamentals: Custom Elements, Templates, Slots and Shadow DOM",
    55,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- explain what Web Components are and which three technologies they combine,
- define a custom element with `customElements.define`,
- attach a shadow root for encapsulated markup and styles,
- use `template` and `slot` to build a reusable component,
- know when a component is worth building.

## Why Web Components

Web Components let you create your own HTML elements, such as `<course-card>`, that work in any page and in any framework. They are built from three browser features:

1. **Custom elements**: a JavaScript class registered with a hyphenated tag name (`course-card`; the hyphen is required to avoid clashing with future HTML).
2. **Shadow DOM**: a private DOM tree attached to the element. Styles inside it do not leak out and page styles do not leak in.
3. **Templates and slots**: `<template>` holds inert markup that is cloned when needed; `<slot>` marks places where the page's own content is inserted.

## A first custom element

```js
class CourseCard extends HTMLElement {
  connectedCallback() {
    const root = this.attachShadow({ mode: 'open' });
    root.innerHTML = '<style>...</style><h3><slot name="title"></slot></h3><slot></slot>';
  }
}
customElements.define('course-card', CourseCard);
```

`connectedCallback` runs when the element is inserted into the page. `attachShadow({mode:'open'})` creates the shadow root. In the page you write:

```html
<course-card><span slot="title">HTML-101</span>Learn modern HTML.</course-card>
```

The content with `slot="title"` fills the named slot; the rest fills the default slot. Because the content stays in the normal DOM
(the "light DOM") it is still indexable, readable and styleable from the page; the shadow DOM provides only the structure and the encapsulated styles.

## Attributes and reflection

Custom elements can observe attributes: list the names in `static get observedAttributes()` and react in `attributeChangedCallback(name, old, value)`.

## When to use them

Good candidates: a design-system button, a rating widget, an embedded video player. Poor candidates: one-off page blocks that plain HTML and CSS handle. Remember accessibility: a custom element has no built-in role, so
use native elements inside it where possible.

## Step by step

1. Write a `<template id="card">` with a heading slot, a default slot and a style block.
2. Define `course-card`; in `connectedCallback` clone the template into a shadow root.
3. Use three cards on a page; style one from the outside to prove the page cannot reach into the shadow DOM.
4. Add a `level` attribute and show it in a badge using `attributeChangedCallback`.

## Real-world connection

Companies publish design systems as Web Components so teams using React, Angular or plain HTML can share the same buttons and cards. Browsers' own built-in controls (`<video>`, `<input type=date>`) use shadow DOM internally.

## Key takeaways

- A Web Component = custom element + shadow DOM + template/slot.
- Names need a hyphen; styles inside the shadow root are encapsulated.
- Slots let the page supply content; use native elements inside for accessibility.
""",
    code=[
        C(
            "A reusable course-card element with shadow DOM, template and slots",
            pg("Web component", """  <template id="card-template">
    <style>
      :host { display: block; border: 1px solid #888; border-radius: .5rem; padding: 1rem; margin: .5rem 0; }
      h3 { margin: 0 0 .5rem; color: #0b5394; }
      .badge { float: right; background: #0b5394; color: #fff; padding: 0 .5rem; border-radius: 1rem; font-size: .8rem; }
    </style>
    <span class="badge" part="badge"></span>
    <h3><slot name="title">Untitled</slot></h3>
    <slot></slot>
  </template>
  <course-card level="Beginner"><span slot="title">HTML-101</span>Learn modern HTML from scratch.</course-card>
  <course-card level="Intermediate"><span slot="title">CSS-101</span>Style and lay out pages.</course-card>
  <course-card><p>No title was supplied.</p></course-card>
  <style> h3 { color: red; } </style>
  <script>
    class CourseCard extends HTMLElement {
      static get observedAttributes() { return ['level']; }
      connectedCallback() {
        if (!this.shadowRoot) {
          const root = this.attachShadow({ mode: 'open' });
          root.appendChild(document.getElementById('card-template').content.cloneNode(true));
        }
        this.update();
      }
      attributeChangedCallback() { this.update(); }
      update() {
        const badge = this.shadowRoot && this.shadowRoot.querySelector('.badge');
        if (badge) { badge.textContent = this.getAttribute('level') || ''; badge.hidden = !this.hasAttribute('level'); }
      }
    }
    customElements.define('course-card', CourseCard);
  </script>"""),
            "Three bordered cards. The first two have a blue title (\"HTML-101\", \"CSS-101\"), a level badge on the right and a description; the third shows the placeholder title \"Untitled\" and its paragraph. The page's own `h3 { color: red }` rule does not affect the cards' headings.",
            "The cards' `h3` lives in the shadow root, so the page's red rule cannot reach it. The slotted text (the `span` and the paragraph) remains in the light DOM.",
            expect=[
                "customElements.get('course-card') !== undefined && document.querySelectorAll('course-card').length === 3",
                "document.querySelector('course-card').shadowRoot !== null && document.querySelector('course-card').shadowRoot.querySelector('h3') !== null",
                "getComputedStyle(document.querySelector('course-card').shadowRoot.querySelector('h3')).color === 'rgb(11, 83, 148)'",
                "document.querySelector('course-card').shadowRoot.querySelector('.badge').textContent === 'Beginner'",
                "document.querySelectorAll('course-card')[2].shadowRoot.querySelector('.badge').hidden === true",
                "document.querySelector('course-card').shadowRoot.querySelector('slot[name=title]').assignedNodes()[0].textContent === 'HTML-101'",
                "const c = document.querySelector('course-card'); c.setAttribute('level', 'Advanced'); return c.shadowRoot.querySelector('.badge').textContent === 'Advanced'",
                "document.querySelector('course-card h3') === null",
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- A custom element name without a hyphen (the browser refuses it).
- Putting content that must be indexed or read by assistive technology only inside the shadow root; slot it from the light DOM instead.
- Calling `attachShadow` twice on the same element (guard with `if (!this.shadowRoot)`).

## Check your understanding

1. Why does the page's `h3 { color: red }` rule not colour the card's title?
2. What is the difference between the light DOM and the shadow DOM?
""",
    links=[(MDN + "Web/API/Web_components", "Web components (MDN Web Docs)"),
           (MDN + "Web/API/Web_components/Using_shadow_DOM", "Using shadow DOM (MDN Web Docs)")],
)

PRACTICE = L(
    "Practice: Validation and Components (Three Levels)",
    55,
    r"""
## How to use this lesson

Build each example, test it and compare with the solution.

## Level 1 - Beginner: required fields with a message

A form with `required` name and email and a script that prints "Valid" or "Invalid" using `checkValidity()` (use `novalidate`).

**Success criteria:** result text changes with input.

## Level 2 - Intermediate: end date after start date

Two date inputs; use `setCustomValidity` so the end date must be later than the start date; clear the message when correct.

**Success criteria:** `customError` appears for a bad pair and disappears for a good one.

## Level 3 - Advanced: a rating component

Create `<star-rating max="5" value="3">` using a shadow root that shows filled and empty stars as text and reflects the `value` attribute when it changes.

**Success criteria:** shadow root renders the right number of filled stars and updates when `value` is changed.
""",
    code=[
        C(
            "Level 1 solution",
            pg("Valid or not", """  <form id="f" novalidate>
    <label for="n">Name</label> <input id="n" name="n" required>
    <label for="e">Email</label> <input id="e" name="e" type="email" required>
  </form>
  <p id="r">Invalid</p>
  <script>
    const f = document.getElementById('f');
    f.addEventListener('input', function () { document.getElementById('r').textContent = f.checkValidity() ? 'Valid' : 'Invalid'; });
  </script>"""),
            "The text switches to Valid once both fields are correct.",
            expect=["const f = document.getElementById('f'); f.n.value = 'A'; f.e.value = 'a@b.co'; f.dispatchEvent(new Event('input')); return document.getElementById('r').textContent === 'Valid'",
                    "const f = document.getElementById('f'); f.n.value = 'A'; f.e.value = 'nope'; f.dispatchEvent(new Event('input')); return document.getElementById('r').textContent === 'Invalid'"],
            responsive=True,
        ),
        C(
            "Level 2 solution",
            pg("Dates", """  <form id="f">
    <label for="s">Start</label> <input id="s" type="date" name="s">
    <label for="e">End</label> <input id="e" type="date" name="e">
  </form>
  <script>
    const s = document.getElementById('s'), e = document.getElementById('e');
    function check() { e.setCustomValidity(s.value && e.value && e.value <= s.value ? 'End must be after start' : ''); }
    s.addEventListener('input', check); e.addEventListener('input', check);
  </script>"""),
            "Choosing an end date that is not after the start makes the field invalid.",
            expect=["const s = document.getElementById('s'), e = document.getElementById('e'); s.value = '2027-05-10'; e.value = '2027-05-01'; e.dispatchEvent(new Event('input')); return e.validity.customError",
                    "const s = document.getElementById('s'), e = document.getElementById('e'); s.value = '2027-05-10'; e.value = '2027-05-20'; e.dispatchEvent(new Event('input')); return e.validity.valid"],
            responsive=True,
        ),
        C(
            "Level 3 solution",
            pg("Star rating", """  <star-rating max="5" value="3"></star-rating>
  <script>
    class StarRating extends HTMLElement {
      static get observedAttributes() { return ['value', 'max']; }
      connectedCallback() { this.attachShadow({ mode: 'open' }); this.render(); }
      attributeChangedCallback() { if (this.shadowRoot) this.render(); }
      render() {
        const max = Number(this.getAttribute('max') || 5), v = Number(this.getAttribute('value') || 0);
        this.shadowRoot.innerHTML = '<span role="img" aria-label="' + v + ' out of ' + max + ' stars">' + '\\u2605'.repeat(v) + '\\u2606'.repeat(max - v) + '</span>';
      }
    }
    customElements.define('star-rating', StarRating);
  </script>"""),
            "Three filled stars and two empty stars. Changing the value attribute updates them.",
            expect=["document.querySelector('star-rating').shadowRoot.querySelector('span').textContent === '\\u2605\\u2605\\u2605\\u2606\\u2606'",
                    "const r = document.querySelector('star-rating'); r.setAttribute('value', '5'); return r.shadowRoot.querySelector('span').textContent === '\\u2605'.repeat(5) && r.shadowRoot.querySelector('span').getAttribute('aria-label') === '5 out of 5 stars'"],
            responsive=True,
        ),
    ],
)

ASSESS = L(
    "Module 11 Quiz and Assignment",
    50,
    r"""
## About this assessment

Complete the quiz, then build the assignment.
""",
    quiz=[
        Q("mcq", "Which method marks a field invalid with your own message?", 1, "`setCustomValidity('message')`.", options=["reportValidity()", "setCustomValidity()", "checkValidity()", "setError()"]),
        Q("truefalse", "Client-side validation is enough to keep a server safe.", False, "Anyone can bypass the browser; validate again on the server."),
        Q("mcq", "What must you do after the custom rule passes?", 0, "Call `setCustomValidity('')` or the field stays invalid.", options=["Clear the custom message", "Reload the page", "Add required", "Nothing"]),
        Q("multi", "Which technologies make up Web Components?", [0, 1, 3], "Custom elements, shadow DOM and templates/slots.", options=["Custom elements", "Shadow DOM", "jQuery", "Templates and slots"]),
        Q("short", "What character must a custom element name contain?", "hyphen", "A hyphen, e.g. `course-card`."),
        Q("fill", "The attribute that links an error message to its field is aria-____.", "describedby", "`aria-describedby` points at the message element."),
        Q("output", "A checkbox named `news` is unchecked. Does `Object.fromEntries(new FormData(form))` include `news`?", "no", "Unchecked checkboxes are not part of the form data."),
        Q("debug", "A page rule `h3 {color:red}` does not change the heading inside a component. Why?", "The heading is in the shadow DOM", "Shadow DOM encapsulates styles."),
    ],
    assignment=A(
        "Build a course enrolment form with a reusable summary component",
        "Create `enrol.html` with a validated enrolment form and a `<enrol-summary>` custom element that displays the entered details.",
        ["Fields: full name, email, course (select), start date (not in the past), agree checkbox; all labelled.",
         "Use native validation attributes and one custom rule with `setCustomValidity` (start date not before the given minimum date).",
         "On submit show accessible errors: `aria-describedby`, `aria-invalid`, summary with `role=\"alert\"`, focus on the first error.",
         "On success use `FormData` to fill `<enrol-summary>` (shadow DOM with a template and slot).",
         "The page must work with `novalidate` and without console errors."],
        [("Validation rules", 25), ("Accessible error handling", 25), ("FormData usage", 15), ("Web component with shadow DOM and slot", 25), ("Code quality", 10)],
        ["Do the form first, then the component.", "Test each error state."],
        C(
            "Assignment reference solution",
            pg("Enrol", """  <h1>Enrol in a course</h1>
  <p id="summary" role="alert" tabindex="-1"></p>
  <form id="f" novalidate>
    <p><label for="name">Full name</label><br><input id="name" name="name" required minlength="3" aria-describedby="name-error"><span id="name-error"></span></p>
    <p><label for="mail">Email</label><br><input id="mail" name="mail" type="email" required aria-describedby="mail-error"><span id="mail-error"></span></p>
    <p><label for="course">Course</label><br><select id="course" name="course" required aria-describedby="course-error"><option value="">Choose...</option><option>HTML-101</option><option>CSS-101</option></select><span id="course-error"></span></p>
    <p><label for="start">Start date</label><br><input id="start" name="start" type="date" required aria-describedby="start-error"><span id="start-error"></span></p>
    <p><label><input type="checkbox" id="agree" name="agree" required aria-describedby="agree-error"> I accept the course rules</label><span id="agree-error"></span></p>
    <button type="submit">Enrol</button>
  </form>
  <template id="tpl"><style>:host{display:block;border:1px solid #0b5394;padding:1rem;margin-top:1rem}</style><h2><slot name="who">Student</slot></h2><p><slot></slot></p></template>
  <enrol-summary hidden id="out"></enrol-summary>
  <script>
    class EnrolSummary extends HTMLElement {
      connectedCallback() { if (!this.shadowRoot) this.attachShadow({ mode: 'open' }).appendChild(document.getElementById('tpl').content.cloneNode(true)); }
    }
    customElements.define('enrol-summary', EnrolSummary);
    const f = document.getElementById('f'), MIN = '2027-01-01';
    f.start.addEventListener('input', function () { f.start.setCustomValidity(f.start.value && f.start.value < MIN ? 'Start date must be on or after ' + MIN : ''); });
    f.addEventListener('submit', function (e) {
      e.preventDefault();
      f.start.dispatchEvent(new Event('input'));
      let first = null, count = 0;
      [...f.elements].filter(function (el) { return el.name; }).forEach(function (el) {
        const bad = !el.checkValidity();
        el.setAttribute('aria-invalid', String(bad));
        document.getElementById(el.id + '-error').textContent = bad ? el.validationMessage : '';
        if (bad) { count++; if (!first) first = el; }
      });
      document.getElementById('summary').textContent = count ? count + ' fields need attention' : 'Enrolment received';
      const out = document.getElementById('out');
      out.hidden = count > 0;
      if (first) { first.focus(); return; }
      const d = Object.fromEntries(new FormData(f));
      out.innerHTML = '<span slot="who">' + d.name + '</span>' + d.course + ' starting ' + d.start;
    });
  </script>"""),
            "An enrolment form. Submitting it empty reports five problems with messages next to the fields and focus in the first one. A start date before 2027 is rejected with a custom message. With valid data the page says \"Enrolment received\" and shows a boxed summary with the student's name as heading and the course and start date below.",
            expect=["const f = document.getElementById('f'); f.requestSubmit(); return document.getElementById('summary').textContent === '5 fields need attention' && document.activeElement === f.name",
                    "const f = document.getElementById('f'); f.start.value = '2026-12-31'; f.start.dispatchEvent(new Event('input')); return f.start.validity.customError",
                    "const f = document.getElementById('f'); f.name.value = 'Asha Rao'; f.mail.value = 'asha@example.com'; f.course.value = 'HTML-101'; f.start.value = '2027-02-01'; f.agree.checked = true; f.requestSubmit(); const o = document.getElementById('out'); return document.getElementById('summary').textContent === 'Enrolment received' && !o.hidden && o.shadowRoot.querySelector('slot[name=who]').assignedNodes()[0].textContent === 'Asha Rao'",
                    "[...document.querySelectorAll('#f [name]')].every(el => el.getAttribute('aria-describedby') && document.getElementById(el.getAttribute('aria-describedby')))",
                    "customElements.get('enrol-summary') !== undefined"],
            responsive=True,
        ),
    ),
)

MODULE = MOD(
    "Advanced Forms, Validation and Web Components Fundamentals",
    "Constraint validation API, accessible errors and FormData, and custom elements with shadow DOM, templates and slots.",
    [L1, L2, L3], PRACTICE, ASSESS,
)
