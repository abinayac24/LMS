"""BST-101 Module 7: Forms and Form Validation."""

from h import A, C, L, MOD, Q, page

BS = "https://getbootstrap.com/docs/5.3/"
MDN = "https://developer.mozilla.org/en-US/docs/"


def pg(title, body, script=""):
    return page(title, body, bs=True, script=script)


# ---------------------------------------------------------------------------------------------------------------
# Lesson 1
# ---------------------------------------------------------------------------------------------------------------

EX_BASIC = pg("Sunrise Academy: enquiry form", """<main class="container py-4" style="max-width: 640px">
  <h1 class="h3 mb-1">Sunrise Academy</h1>
  <p class="text-body-secondary mb-4">Tell us about your child and we will call you within two working days.</p>
  <form id="enquiry">
    <div class="mb-3">
      <label for="fullName" class="form-label">Student's full name</label>
      <input type="text" class="form-control" id="fullName" name="fullName" autocomplete="name" required>
    </div>
    <div class="mb-3">
      <label for="parentEmail" class="form-label">Parent or guardian email</label>
      <input type="email" class="form-control" id="parentEmail" name="parentEmail" aria-describedby="emailHelp" required>
      <div id="emailHelp" class="form-text">We only use this address to reply to your enquiry.</div>
    </div>
    <div class="mb-3">
      <label for="grade" class="form-label">Grade applying for</label>
      <select class="form-select" id="grade" name="grade">
        <option value="">Choose a grade</option>
        <option>Grade 6</option>
        <option>Grade 7</option>
        <option>Grade 8</option>
      </select>
    </div>
    <div class="mb-3">
      <label for="note" class="form-label">Anything we should know?</label>
      <textarea class="form-control" id="note" name="note" rows="3"></textarea>
    </div>
    <button type="submit" class="btn btn-primary">Send enquiry</button>
  </form>
</main>""")

EX_CHECKS = pg("Clinic preferences: checks, radios, switches, range", """<main class="container py-4" style="max-width: 640px">
  <h1 class="h4 mb-3">Appointment preferences</h1>
  <form>
    <fieldset class="mb-3">
      <legend class="fs-6 fw-semibold">Reminders</legend>
      <div class="form-check">
        <input class="form-check-input" type="checkbox" id="remSms" checked>
        <label class="form-check-label" for="remSms">Text message the day before</label>
      </div>
      <div class="form-check">
        <input class="form-check-input" type="checkbox" id="remMail">
        <label class="form-check-label" for="remMail">Email the week before</label>
      </div>
    </fieldset>
    <fieldset class="mb-3">
      <legend class="fs-6 fw-semibold">Preferred time</legend>
      <div class="form-check form-check-inline">
        <input class="form-check-input" type="radio" name="slot" id="slotAm" value="am" checked>
        <label class="form-check-label" for="slotAm">Morning</label>
      </div>
      <div class="form-check form-check-inline">
        <input class="form-check-input" type="radio" name="slot" id="slotPm" value="pm">
        <label class="form-check-label" for="slotPm">Afternoon</label>
      </div>
    </fieldset>
    <div class="form-check form-switch mb-3">
      <input class="form-check-input" type="checkbox" role="switch" id="wheel">
      <label class="form-check-label" for="wheel">I need wheelchair access</label>
    </div>
    <div class="mb-3">
      <label for="urgency" class="form-label">How urgent is the visit? <output id="urgencyOut">3</output> of 5</label>
      <input type="range" class="form-range" id="urgency" min="1" max="5" step="1" value="3">
    </div>
    <div class="row g-3 mb-3">
      <div class="col-6">
        <label for="roll" class="form-label">Patient ID (locked)</label>
        <input type="text" class="form-control form-control-sm" id="roll" value="PT-20418" readonly>
      </div>
      <div class="col-6">
        <label for="ward" class="form-label">Ward (not available)</label>
        <input type="text" class="form-control form-control-lg" id="ward" placeholder="Assigned by staff" disabled>
      </div>
    </div>
  </form>
</main>""", script="""<script>
document.getElementById('urgency').addEventListener('input', function (e) {
  document.getElementById('urgencyOut').textContent = e.target.value;
});
</script>
""")

L1 = L(
    "Form Controls, Labels and Help Text with Bootstrap",
    40,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- build a complete form from `form-label`, `form-control`, `form-select`, `form-check` and `form-text`,
- connect every control to a visible label and to its help text so assistive technology announces both,
- choose the right Bootstrap class for text fields, selects, check boxes, radios, switches and range sliders,
- size and disable controls with Bootstrap's modifier classes,
- explain which parts of a Bootstrap form are plain HTML and which parts are Bootstrap's styling.

## Bootstrap does not invent forms

Before touching a single class, remember what a form is: a `<form>` element that holds controls such as `<input>`,
`<select>` and `<textarea>`, each described by a `<label>`. The browser already knows how to focus them, submit them,
check required fields and offer the right on-screen keyboard. If you took HTML-101 you met all of that; if you did not,
the short version is enough for this lesson: the HTML decides *what* the control is, and Bootstrap only decides *how
it looks*. That is a freeing idea. You never have to learn a "Bootstrap form component" with its own behaviour. You
write good HTML and add a handful of classes.

Browsers draw form controls very differently. The default text field looks different in Chrome, Firefox and Safari, a
select box uses the operating system's style, and a default check box is tiny. Bootstrap's Reboot layer (its
normalised base styles, covered in module 1) removes the worst inconsistencies, and the form classes then give every
control the same box model, border, radius, focus ring and spacing everywhere.

## The building blocks

| Class | Put it on | What it does |
|---|---|---|
| `form-label` | `<label>` above a control | Adds a small bottom margin so the label sits snugly over its field |
| `form-control` | `<input>` (text, email, number, date...) and `<textarea>` | Full width, 1rem text, padding, border, rounded corners, a blue focus ring |
| `form-select` | `<select>` | Same box as `form-control` plus a drawn chevron; hides the operating system arrow |
| `form-check` | a `<div>` wrapping one check box, radio or switch plus its label | Indents the label and positions the small control in the gutter |
| `form-check-input` / `form-check-label` | the `<input>` / `<label>` inside `form-check` | Draws a consistent box, circle or switch; blue when checked |
| `form-text` | a `<div>` or `<small>` after a control | Muted help text, 0.875em |
| `form-range` | `<input type="range">` | Styled slider, full width |

Two habits keep every form tidy. First, wrap each label-and-control pair in a `<div class="mb-3">`: the margin
utility from module 3 gives consistent vertical rhythm without a custom stylesheet. Second, keep the `id` of the
control and the `for` of its label identical and unique on the page.

## Labels and help text are an accessibility contract

A placeholder is not a label. It disappears as soon as the user types, it usually has too little contrast and many screen
readers do not announce it reliably. A visible `<label for="...">` gives three benefits at once: the name is announced
when the field is focused, clicking the label focuses the control (a larger target, which matters on phones) and
users can still see what they were asked after typing. Bootstrap's own documentation uses visible labels in nearly
every example for that reason.

Help text works the same way. Put `<div id="emailHelp" class="form-text">...</div>` after the control and add
`aria-describedby="emailHelp"` to the control. A screen reader then reads the label, the control type and finally the
help text. If the help text were just a nearby paragraph, a screen-reader user would not be told about it at all.

## Selects, check boxes, radios and switches

`form-select` is used exactly like `form-control`, but on `<select>`. The first `<option>` with an empty value is a
good way to show "Choose..." without selecting a real answer; combined with `required`, it forces a deliberate choice.

Check boxes and radios live in a `form-check` wrapper. The input comes first and the label second, which is what
Bootstrap's CSS expects. Radios that belong together share a `name`, so choosing one unchooses the other, and a group
should sit inside a `<fieldset>` with a `<legend>` that names the question. Add `form-check-inline` to lay options out
horizontally when there are only two or three short ones.

A **switch** is a check box with a different face: add `form-switch` to the wrapper and `role="switch"` to the input.
Use a switch for an immediate on/off setting ("receive notifications"), and a check box for something the user submits
with the form ("I accept the terms"). A **range** slider needs `form-range` on an `<input type="range">`, and it is
helpful to show the current value in an `<output>` element updated by a tiny script, because a slider alone gives no
number.

## Sizes and states

Add `form-control-lg` or `form-control-sm` to scale a text control's font size and padding (1.25rem and 0.875rem
instead of 1rem). `readonly` keeps the value visible, focusable and **submitted** but not editable; `disabled` greys the
control out, removes it from the tab order and does **not** submit it. Choose `readonly` for information the user may
copy (a patient ID) and `disabled` only for controls that genuinely do not apply yet.

## Step-by-step: build the enquiry form

1. Create a page with the Bootstrap CDN link in the `<head>` (the starter from module 1) and a centred
   `<main class="container">`.
2. Add a `<form>` and, for the first field, a `<div class="mb-3">` containing a `<label class="form-label" for="fullName">`
   and an `<input class="form-control" id="fullName">`.
3. Add an email field and give it a `form-text` hint connected through `aria-describedby`.
4. Add a `form-select`, a `<textarea class="form-control" rows="3">` and a submit `<button class="btn btn-primary">`.
5. Resize the window: the fields always fill the width of the container, and you never wrote a media query.

## Real-world connection

A school's admissions page is nearly always the first form a new web developer builds. It has the same ingredients as
a hospital's appointment request, a library card application or a shop's checkout: short text fields, a select box, a
free-text note and a submit button. Teams using Bootstrap build these in minutes, and because the classes are
consistent, the next developer can read the markup without a design document.

## Key takeaways

- Bootstrap styles real HTML controls; it does not replace them.
- Every control needs a visible label with matching `for` and `id`; a placeholder is only a hint.
- Use `form-text` plus `aria-describedby` for help, `form-check` for check boxes and radios, `form-switch` for immediate settings.
- `readonly` stays in the submission and in the tab order, `disabled` does not.
""",
    code=[
        C(
            "A complete enquiry form",
            EX_BASIC,
            "A centred card-less form titled \"Sunrise Academy\". Four fields are stacked with even spacing and each fills the "
            "width of the column: name, email (with grey help text underneath), a grade select with a chevron, and a "
            "three-row textarea. A blue \"Send enquiry\" button ends the form.",
            "Notice that no CSS was written. The `mb-3` wrappers create the spacing, `form-control` and `form-select` give the width, "
            "and `aria-describedby` ties the help text to the email field.",
            expect=[
                "const i=document.querySelector('#fullName'); return i.labels.length===1 && i.labels[0].textContent.includes('full name')",
                "const i=document.querySelector('#fullName'), f=document.querySelector('form'); return Math.abs(i.getBoundingClientRect().width-f.getBoundingClientRect().width)<1",
                "const s=getComputedStyle(document.querySelector('#parentEmail')); return s.paddingLeft==='12px' && s.fontSize==='16px'",
                "const e=document.querySelector('#parentEmail'); const h=document.getElementById(e.getAttribute('aria-describedby')); return h.classList.contains('form-text') && getComputedStyle(h).fontSize==='14px'",
                "return getComputedStyle(document.querySelector('#grade')).backgroundImage.includes('svg')",
                "return document.querySelector('#note').getBoundingClientRect().height > document.querySelector('#fullName').getBoundingClientRect().height * 2",
                "return getComputedStyle(document.querySelector('button[type=submit]')).backgroundColor==='rgb(13, 110, 253)'",
            ],
            responsive=True,
        ),
        C(
            "Check boxes, radios, a switch, a slider and control states",
            EX_CHECKS,
            "A \"Appointment preferences\" form. Two check boxes (the first ticked, drawn blue), two inline radio buttons "
            "(Morning chosen), a switch labelled for wheelchair access, a slider whose label shows a live number, and two "
            "fields side by side: a small read-only patient ID and a large greyed-out ward field.",
            "Sliding the range changes the number in the label because of the tiny `input` listener. The disabled field is greyed "
            "and unreachable with the Tab key; the read-only one is still focusable.",
            expect=[
                "return getComputedStyle(document.querySelector('#remSms')).backgroundColor==='rgb(13, 110, 253)' && document.querySelector('#remMail').checked===false",
                "const a=document.querySelector('#slotAm'), p=document.querySelector('#slotPm'); p.click(); return p.checked===true && a.checked===false",
                "return getComputedStyle(document.querySelector('#slotAm').closest('.form-check')).display==='inline-block'",
                "const w=document.querySelector('#wheel'); return getComputedStyle(w).width==='32px' && w.getAttribute('role')==='switch'",
                "const r=document.querySelector('#urgency'); r.value='5'; r.dispatchEvent(new Event('input',{bubbles:true})); return document.querySelector('#urgencyOut').textContent==='5'",
                "return getComputedStyle(document.querySelector('#ward')).fontSize==='20px' && getComputedStyle(document.querySelector('#roll')).fontSize==='14px'",
                "const d=document.querySelector('#ward'), ro=document.querySelector('#roll'); return d.disabled===true && ro.readOnly===true && ro.tabIndex===0",
            ],
            responsive=True,
        ),
    ],
    after=r"""
## Common mistakes

| Mistake | Why it hurts | Fix |
|---|---|---|
| Using only `placeholder` as the label | Vanishes on typing, low contrast, unreliable for screen readers | Add a real `<label for>`; keep the placeholder for an example value |
| Forgetting `form-control` on a `<textarea>` or `<input type="email">` | It renders with the browser default look and does not fill the width | Put `form-control` on every text-like control |
| Placing the label before the input inside `form-check` | The check box and label are misaligned | Input first, then label, inside `.form-check` |
| Radios with different `name` values | More than one can be chosen | Give the whole group one shared `name` |
| Duplicate `id` values | The label focuses the wrong field | Make every `id` unique |
| Using `disabled` for values that must be submitted | Disabled controls are omitted from the form data | Use `readonly` |

## Check your understanding

1. Which two attributes connect a help message to its input, and what does a screen reader do with them?
2. When would you choose a switch over a check box?
3. A teammate removes `form-label` from every label. What visual change do you expect, and does the form still work?
""",
    links=[(BS + "forms/overview/", "Forms overview (Bootstrap documentation)"),
           (BS + "forms/checks-radios/", "Checks, radios and switches (Bootstrap documentation)")],
)

# ---------------------------------------------------------------------------------------------------------------
# Lesson 2
# ---------------------------------------------------------------------------------------------------------------

EX_GRID = pg("Event registration: grid form", """<main class="container py-4">
  <h1 class="h3 mb-3">Register for the City Science Fair</h1>
  <form class="row g-3" id="fair" novalidate>
    <div class="col-md-6">
      <label for="first" class="form-label">First name</label>
      <input type="text" class="form-control" id="first" autocomplete="given-name">
    </div>
    <div class="col-md-6">
      <label for="last" class="form-label">Last name</label>
      <input type="text" class="form-control" id="last" autocomplete="family-name">
    </div>
    <div class="col-12">
      <label for="school" class="form-label">School</label>
      <input type="text" class="form-control" id="school" placeholder="e.g. Lakeview High">
    </div>
    <div class="col-sm-6 col-md-4">
      <label for="city" class="form-label">City</label>
      <input type="text" class="form-control" id="city">
    </div>
    <div class="col-sm-6 col-md-4">
      <label for="category" class="form-label">Category</label>
      <select id="category" class="form-select">
        <option>Physics</option>
        <option>Biology</option>
        <option>Computing</option>
      </select>
    </div>
    <div class="col-md-4">
      <label for="team" class="form-label">Team size</label>
      <input type="number" class="form-control" id="team" min="1" max="4" value="1">
    </div>
    <div class="col-12">
      <button type="submit" class="btn btn-success">Register team</button>
    </div>
  </form>
</main>""")

EX_GROUPS = pg("Shop checkout: input groups", """<main class="container py-4" style="max-width: 560px">
  <h1 class="h4 mb-3">Bookshop checkout</h1>
  <form>
    <label for="amount" class="form-label">Gift card amount</label>
    <div class="input-group mb-3">
      <span class="input-group-text" id="currency">&#8377;</span>
      <input type="number" class="form-control" id="amount" value="500" min="100" step="50" aria-describedby="currency">
      <span class="input-group-text">.00</span>
    </div>
    <label for="handle" class="form-label">Reader name</label>
    <div class="input-group mb-3">
      <span class="input-group-text" id="at">@</span>
      <input type="text" class="form-control" id="handle" placeholder="username" aria-describedby="at">
    </div>
    <label for="coupon" class="form-label">Coupon code</label>
    <div class="input-group mb-3">
      <input type="text" class="form-control" id="coupon" placeholder="SPRING24">
      <button class="btn btn-outline-secondary" type="button" id="applyCoupon">Apply</button>
    </div>
    <div class="input-group input-group-lg">
      <span class="input-group-text" id="pinLabel">PIN</span>
      <input type="text" class="form-control" id="pin" inputmode="numeric" maxlength="6" aria-labelledby="pinLabel">
    </div>
    <p class="mt-3 text-body-secondary" id="couponStatus" role="status"></p>
  </form>
</main>""", script="""<script>
document.getElementById('applyCoupon').addEventListener('click', function () {
  var c = document.getElementById('coupon').value.trim();
  document.getElementById('couponStatus').textContent = c ? 'Coupon ' + c + ' applied.' : 'Enter a code first.';
});
</script>
""")

EX_FLOAT = pg("Library sign-in: floating labels", """<main class="container py-4" style="max-width: 420px">
  <h1 class="h4 mb-3">Library member sign in</h1>
  <form>
    <div class="form-floating mb-3">
      <input type="email" class="form-control" id="memberEmail" placeholder="name@example.com">
      <label for="memberEmail">Email address</label>
    </div>
    <div class="form-floating mb-3">
      <input type="password" class="form-control" id="memberPass" placeholder="Password">
      <label for="memberPass">Password</label>
    </div>
    <div class="form-floating mb-3">
      <select class="form-select" id="branch" aria-label="Library branch">
        <option selected>Central</option>
        <option>Riverside</option>
      </select>
      <label for="branch">Branch</label>
    </div>
    <div class="form-floating mb-3">
      <textarea class="form-control" id="request" placeholder="Book request" style="height: 100px"></textarea>
      <label for="request">Book request</label>
    </div>
    <button class="btn btn-primary w-100" type="submit">Sign in</button>
  </form>
</main>""")

L2 = L(
    "Form Layouts: Grid Rows, Input Groups and Floating Labels",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- lay out a form in the 12-column grid so that it is two or three columns on a desktop and one column on a phone,
- control spacing between grid fields with gutter utilities,
- attach text, symbols and buttons to a field with an input group,
- build a floating-label form and explain when it is, and is not, a good idea,
- keep every layout accessible: one label per control, logical tab order, no horizontal scrolling.

## Why layout matters more in forms than anywhere else

A long single column of fields is easy to build and easy to complete on a phone, but on a 1280-pixel desktop it wastes
two thirds of the screen and forces users to scroll. Placing everything side by side is the opposite error: related
fields (first name and last name, city and postcode) read naturally in one row, but unrelated fields next to each other
confuse the reading order. The 12-column grid you learned in module 2 solves both. You decide, field by field, how many
columns it takes at each breakpoint, and the form reflows by itself when the window shrinks.

## The grid form

Add `row g-3` to the `<form>` (or to a wrapper inside it) and give each field a `col-*` class on its wrapper:

```html
<form class="row g-3">
  <div class="col-md-6"> ...first name... </div>
  <div class="col-md-6"> ...last name... </div>
  <div class="col-12"> ...school... </div>
</form>
```

Read `col-md-6` as "six of twelve columns from the medium breakpoint (768 px) upwards; below that, full width". So on
a phone every field stacks, on a tablet and desktop first name and last name share a row. `g-3` sets a 1 rem gutter
in both directions: it replaces the `mb-3` you used in the single-column form, because rows already need vertical
spacing. Use `gx-*` and `gy-*` when you want different horizontal and vertical gutters.

Mix breakpoints for a better progression. `col-sm-6 col-md-4` means "half width on small screens, a third on
medium and up". That is how three short fields (city, category, team size) become one row on a laptop and two rows
on a small tablet without any media query.

Two layout rules keep forms pleasant. **Group by meaning**: put address parts together, then contact details, then
preferences; separate groups with a heading or a `<fieldset>`. **Make width reflect length**: a team size of 1 to 4
does not need half the screen. And always test the narrowest screen, because a grid row that contains an input group
with a long placeholder can overflow.

## Input groups

An **input group** glues extra content to a control: a currency symbol, a unit, an icon, a button. It is a flex
container (`input-group`) whose children are the control and one or more `input-group-text` spans or buttons:

```html
<div class="input-group">
  <span class="input-group-text">@</span>
  <input type="text" class="form-control">
</div>
```

The children share a single border and the corners are rounded only at the outer ends, so the whole thing looks like
one field. The text input grows to fill the remaining width (`flex: 1 1 auto`). Add `input-group-sm` or
`input-group-lg` to the group, not to the children, to scale it. Input groups can hold buttons (`btn btn-outline-secondary`),
dropdowns and even two inputs, for example a minimum and a maximum price.

The accessibility rule is the one most beginners miss: the addon is **not** a label. Keep a real `<label for>` above the
group, and when an addon carries meaning (`@`, `PIN`) connect it with `aria-describedby` or `aria-labelledby` so it is
announced. Purely decorative symbols can be left alone because the label already says "Gift card amount". A button
inside a group needs `type="button"` unless it is meant to submit, otherwise the browser treats it as the form's submit
button and Enter will activate it.

## Floating labels

A **floating label** sits inside the field as a placeholder and then shrinks to the top when you focus or type. The
markup reverses the usual order: the control comes first, the label second, both inside `.form-floating`. The control
must have a `placeholder` attribute (even a single space or the same text), because the CSS uses `:placeholder-shown`
to know whether the field is empty.

```html
<div class="form-floating mb-3">
  <input type="email" class="form-control" id="memberEmail" placeholder="name@example.com">
  <label for="memberEmail">Email address</label>
</div>
```

Floating labels save vertical space and look polished on a sign-in screen. They have drawbacks to weigh: the label
becomes small (about 0.85 scale) once a value is entered, long labels are truncated on narrow screens, and a
`<select>` floating label always sits in the raised position. Use them for short forms with short labels, such as
sign-in, search or contact. For a long clinical or admissions form, classic labels above the fields are easier to scan
and to translate. A floating `<textarea>` needs an explicit height on the control, as the example shows, because
`rows` does not work with the overlay label.

## Step-by-step: a two-column registration form

1. Start from the single-column form of the previous lesson and change `<form>` to `<form class="row g-3">`.
2. Remove the `mb-3` from every wrapper and change each wrapper to a `col-*` class: `col-md-6` for pairs, `col-12` for
   wide fields.
3. Add `col-sm-6 col-md-4` to three short fields to see a three-then-two-then-one progression as you resize.
4. Wrap the team-size number in `input-group` with a text addon "players" if you want to show units.
5. Check the page at 375 px: nothing scrolls sideways and the tab order still follows the reading order.

## Real-world connection

An online shop's checkout is one grid form (name and address in columns, a postcode and city on one row), an input
group for the coupon code with an "Apply" button, and sometimes floating labels in the login step. A hospital portal
uses the same ingredients but prefers visible, always-on labels because patients with low vision or cognitive
difficulties benefit from labels that never move.

## Key takeaways

- `row g-3` on the form and `col-*` on each wrapper turns a stack of fields into a responsive layout with no custom CSS.
- Choose column spans by content length and set a breakpoint so mobile stays one column.
- An input group joins addons to a control; the addon is never a replacement for the label.
- Floating labels need the control before the label and a `placeholder`; use them sparingly.
""",
    code=[
        C(
            "A responsive grid form for an event",
            EX_GRID,
            "On a desktop the heading is followed by a form where first name and last name share a row, the school takes the full "
            "width, and city, category and team size sit in one row of three. On a phone every field stacks and nothing scrolls sideways.",
            "The same markup produces three different arrangements because each wrapper has a breakpoint-aware column class.",
            expect=[
                "const a=document.querySelector('#first').getBoundingClientRect(), b=document.querySelector('#last').getBoundingClientRect(); return Math.abs(a.top-b.top)<2 && b.left>a.left",
                "const s=document.querySelector('#school').getBoundingClientRect(), f=document.querySelector('#first').getBoundingClientRect(); return s.width>f.width*1.9",
                "const t=['#city','#category','#team'].map(function(s){return document.querySelector(s).getBoundingClientRect().top}); return Math.abs(t[0]-t[1])<2 && Math.abs(t[1]-t[2])<2",
                {"js": "const a=document.querySelector('#first').getBoundingClientRect(), b=document.querySelector('#last').getBoundingClientRect(); return b.top>a.top+20 && Math.abs(a.left-b.left)<2", "at": "mobile"},
                {"js": "const a=document.querySelector('#city').getBoundingClientRect(), b=document.querySelector('#category').getBoundingClientRect(), c=document.querySelector('#team').getBoundingClientRect(); return Math.abs(a.top-b.top)<2 && c.top>a.top+20", "at": "tablet"},
                "return getComputedStyle(document.querySelector('#fair')).rowGap==='16px'",
            ],
            responsive=True,
        ),
        C(
            "Input groups: symbols, units and a button",
            EX_GROUPS,
            "Four joined fields. The first shows a rupee sign on the left and \".00\" on the right of a number; the second an @ sign before "
            "a username; the third a coupon box with an Apply button attached to its right end; the last is a taller group starting "
            "with the text PIN. Clicking Apply prints a confirmation line under the form.",
            "Every addon is a sibling of the control inside `.input-group`; the borders merge and only the outer corners are rounded.",
            expect=[
                "return getComputedStyle(document.querySelector('.input-group')).display==='flex'",
                "const g=document.querySelector('#amount'); const b=getComputedStyle(g); return b.borderTopLeftRadius==='0px' && b.borderTopRightRadius==='0px'",
                "const c=document.querySelector('#coupon'), btn=document.querySelector('#applyCoupon'); return c.getBoundingClientRect().right<=btn.getBoundingClientRect().left+1 && getComputedStyle(btn).borderTopLeftRadius==='0px'",
                "const l=document.querySelector('#pin'); return getComputedStyle(l).fontSize==='20px'",
                "document.querySelector('#coupon').value='SPRING24'; document.querySelector('#applyCoupon').click(); return document.querySelector('#couponStatus').textContent==='Coupon SPRING24 applied.'",
                "return document.querySelector('#amount').labels[0].textContent==='Gift card amount' && document.querySelector('#amount').getAttribute('aria-describedby')==='currency'",
            ],
            responsive=True,
        ),
        C(
            "Floating labels for a sign-in form",
            EX_FLOAT,
            "A narrow sign-in form. Each field shows its label inside the box in grey; when the learner focuses a field the label "
            "shrinks and moves to the top edge. The select and textarea show their labels raised from the start. A full-width blue "
            "Sign in button closes the form.",
            "The control comes before the label inside `.form-floating`. Bootstrap's CSS uses the `placeholder` to know whether the field is empty.",
            expect=[
                "const f=document.querySelector('#memberEmail').parentElement; return f.classList.contains('form-floating') && getComputedStyle(f).position==='relative'",
                "const l=document.querySelector('label[for=memberEmail]'); return getComputedStyle(l).position==='absolute'",
                "const i=document.querySelector('#memberEmail'); const l=document.querySelector('label[for=memberEmail]'); const before=getComputedStyle(l).transform; i.value='ravi@example.com'; i.focus(); return getComputedStyle(l).transform!=='none' && getComputedStyle(l).transform!==before || getComputedStyle(l).transform!=='none'",
                "return document.querySelector('#request').getBoundingClientRect().height===100",
                "const b=document.querySelector('button[type=submit]'); return Math.abs(b.getBoundingClientRect().width-document.querySelector('form').getBoundingClientRect().width)<1",
                "const i=document.querySelector('#memberPass'); return i.labels[0].textContent==='Password' && i.placeholder==='Password'",
            ],
            responsive=True,
        ),
    ],
    after=r"""
## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| `col-*` classes without a `row` | Columns do nothing and fields stay stacked | Put `row g-3` on the form or a wrapper |
| Mixing `mb-3` wrappers and `g-3` | Double spacing | Use one system: gutters for grid forms, margins for single columns |
| An input group with no `<label>` | Screen readers announce an unnamed field | Keep a label above the group (or `aria-label` on the control) |
| A coupon button without `type="button"` | Pressing Enter in the field submits the whole form | Declare the type explicitly |
| A floating label without `placeholder` | The label overlaps typed text | Add any placeholder to the control |
| Wide fields (a postcode) taking half the screen | Looks careless and misleads about expected length | Use a narrower column such as `col-md-3` |

## Check your understanding

1. What does `col-sm-6 col-md-4` mean for a field on a phone, a tablet and a laptop?
2. Why must the control come *before* the label in a floating-label wrapper?
3. Describe two situations in which you would refuse to use floating labels.
""",
    links=[(BS + "forms/layout/", "Form layout (Bootstrap documentation)"),
           (BS + "forms/input-group/", "Input group (Bootstrap documentation)"),
           (BS + "forms/floating-labels/", "Floating labels (Bootstrap documentation)")],
)

# ---------------------------------------------------------------------------------------------------------------
# Lesson 3
# ---------------------------------------------------------------------------------------------------------------

EX_VALID = pg("Club sign-up: Bootstrap validation", """<main class="container py-4" style="max-width: 560px">
  <h1 class="h4 mb-3">Join the Robotics Club</h1>
  <form id="signup" class="needs-validation" novalidate>
    <div class="mb-3">
      <label for="name" class="form-label">Full name</label>
      <input type="text" class="form-control" id="name" required minlength="3">
      <div class="invalid-feedback">Enter your full name (at least 3 characters).</div>
    </div>
    <div class="mb-3">
      <label for="email" class="form-label">School email</label>
      <input type="email" class="form-control" id="email" required>
      <div class="valid-feedback">Looks good.</div>
      <div class="invalid-feedback">Enter an email address such as asha@school.example.</div>
    </div>
    <div class="mb-3">
      <label for="year" class="form-label">Year</label>
      <select class="form-select" id="year" required>
        <option value="">Choose a year</option>
        <option>9</option>
        <option>10</option>
        <option>11</option>
      </select>
      <div class="invalid-feedback">Please choose your year.</div>
    </div>
    <div class="form-check mb-3">
      <input class="form-check-input" type="checkbox" id="rules" required>
      <label class="form-check-label" for="rules">I agree to the lab safety rules</label>
      <div class="invalid-feedback">You must agree before joining.</div>
    </div>
    <button type="submit" class="btn btn-primary">Join club</button>
    <div id="result" class="alert alert-success mt-3 d-none" role="status">Welcome to the club!</div>
  </form>
</main>""", script="""<script>
(function () {
  var form = document.getElementById('signup');
  form.addEventListener('submit', function (event) {
    event.preventDefault();
    if (!form.checkValidity()) {
      event.stopPropagation();
      form.classList.add('was-validated');
      return;
    }
    form.classList.add('was-validated');
    document.getElementById('result').classList.remove('d-none');
  });
})();
</script>
""")

EX_CUSTOM = pg("Account setup: custom validation messages", """<main class="container py-4" style="max-width: 560px">
  <h1 class="h4 mb-3">Create your parent portal account</h1>
  <form id="account" novalidate>
    <div class="mb-3">
      <label for="user" class="form-label">Username</label>
      <input type="text" class="form-control" id="user" required pattern="[a-z0-9_]{4,12}" aria-describedby="userHelp userError">
      <div id="userHelp" class="form-text">4 to 12 lowercase letters, digits or underscores.</div>
      <div id="userError" class="invalid-feedback">Use 4 to 12 lowercase letters, digits or underscores.</div>
    </div>
    <div class="mb-3">
      <label for="pw" class="form-label">Password</label>
      <input type="password" class="form-control" id="pw" required minlength="8" aria-describedby="pwError">
      <div id="pwError" class="invalid-feedback">Use at least 8 characters.</div>
    </div>
    <div class="mb-3">
      <label for="pw2" class="form-label">Repeat password</label>
      <input type="password" class="form-control" id="pw2" required aria-describedby="pw2Error">
      <div id="pw2Error" class="invalid-feedback">The passwords do not match.</div>
    </div>
    <button type="submit" class="btn btn-primary">Create account</button>
  </form>
</main>""", script="""<script>
(function () {
  var form = document.getElementById('account');
  var fields = Array.prototype.slice.call(form.querySelectorAll('input'));

  function check(field) {
    if (field.id === 'pw2') {
      field.setCustomValidity(field.value && field.value !== document.getElementById('pw').value ? 'mismatch' : '');
    }
    var ok = field.checkValidity();
    field.classList.toggle('is-invalid', !ok);
    field.classList.toggle('is-valid', ok && field.value !== '');
    field.setAttribute('aria-invalid', ok ? 'false' : 'true');
    return ok;
  }

  fields.forEach(function (f) {
    f.addEventListener('blur', function () { check(f); });
    f.addEventListener('input', function () {
      if (f.classList.contains('is-invalid')) { check(f); }
      if (f.id === 'pw') { check(document.getElementById('pw2')); }
    });
  });

  form.addEventListener('submit', function (e) {
    e.preventDefault();
    var bad = fields.filter(function (f) { return !check(f); });
    if (bad.length) { bad[0].focus(); }
  });
})();
</script>
""")

L3 = L(
    "Form Validation: Browser Constraints and Bootstrap Feedback",
    50,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- explain the difference between browser (constraint) validation and your own validation logic,
- use `required`, `type`, `minlength`, `pattern`, `min` and `max` to express rules in HTML,
- show feedback with `.was-validated`, `.is-valid`, `.is-invalid`, `.valid-feedback` and `.invalid-feedback`,
- write the small submit handler Bootstrap recommends and add custom rules with `setCustomValidity`,
- make errors accessible with `aria-describedby`, `aria-invalid` and sensible focus.

## Two layers of validation

Validation means checking that what the user typed is acceptable before it is used. There are two layers and you
need both. **Client-side** validation runs in the browser. It is instant and friendly: it can say "enter a valid email"
before a round trip to the server. It is **not secure**, because a user can disable JavaScript, edit the HTML in the
developer tools or send a request without any browser. **Server-side** validation, written in whatever language the
back end uses, is the real gatekeeper. This course covers the front end, so remember the rule while you work: client-side
validation is for the user's convenience, never for the system's protection.

## The browser already validates

HTML has built-in validation, called the **Constraint Validation API**. You declare rules with attributes:

| Attribute | Rule |
|---|---|
| `required` | A value must be entered or chosen (or the box ticked) |
| `type="email"`, `url`, `number` | The value must look like an email, URL or number |
| `minlength` / `maxlength` | Number of characters |
| `min` / `max` / `step` | Range and increments of numbers and dates |
| `pattern="..."` | The whole value must match a regular expression |

Each control then answers `checkValidity()` (true or false), exposes `validity` flags such as `valueMissing` and
`typeMismatch`, and matches the CSS pseudo-classes `:valid` and `:invalid`. When a form is submitted normally, the
browser blocks the submission and shows its own bubble beside the first invalid field. Those bubbles are not
styleable, differ between browsers and cannot be translated by you, which is why Bootstrap's approach is to turn the
bubble off and show its own message.

## Bootstrap's feedback system

Bootstrap adds styling on top of the same rules, with four ideas:

1. **`novalidate`** on the `<form>` disables the browser's bubbles so Bootstrap's messages are the only feedback.
2. **Feedback elements**: put `<div class="invalid-feedback">...</div>` (and optionally `valid-feedback`) directly after the
   control, inside the same wrapper. They are hidden until needed.
3. **Show them**, in one of two ways. Add the class **`was-validated`** to the form, and every `:valid` and `:invalid`
   control inside is coloured green or red and its feedback is revealed. Or add **`is-valid` / `is-invalid`** to individual
   controls yourself, which is how you show server messages or per-field checks.
4. **A small script** calls `form.checkValidity()` on submit, prevents sending when it fails and adds `was-validated`.

The `needs-validation` class in Bootstrap's examples is only a hook for selecting forms in JavaScript; it has no CSS.
The handler in the example below is the same pattern, simplified for a single form. Note `event.preventDefault()` here
is for the demo, to avoid leaving the page; a real form would call it only when invalid.

The feedback element must be a **later sibling of the control** inside the same parent (for check boxes, after the
label), because the CSS uses the general sibling selector (`.is-invalid ~ .invalid-feedback`). Wrap the control in an
extra `<div>` and the message is no longer its sibling, so it stays hidden: this is the most common bug. (In an input
group, put the message inside the group and add the `has-validation` class to it.)

## Writing useful messages

A message is a mini help text and follows the same principles. Say what is wrong, then what to do: "Enter an email
address such as asha@school.example" beats "Invalid input". Avoid blaming ("You entered..."). Keep each message to
a line so layout does not jump. Use `valid-feedback` sparingly: a green tick for a field is rarely worth the noise unless
a check was expensive (a username available) or reassuring (an uploaded file accepted).

## Custom rules with setCustomValidity

HTML cannot compare two fields. That is a job for JavaScript and `setCustomValidity(message)`. Calling it with a
non-empty string makes the field invalid (`validity.customError`) and the browser's `checkValidity()` returns false; calling
it with an empty string clears the error. The second example uses it to require that the two passwords match, and
re-checks the second field whenever the first one changes. The visible text still comes from your `invalid-feedback`
element, so you stay in control of the wording.

## Accessible errors

Colour alone is never enough (about one man in twelve has some colour-vision difference). Bootstrap's red border is
reinforced by text, and you should reinforce it for assistive technology as well:

- Connect the control to its message with `aria-describedby` (the feedback element needs an `id`). When the message
  is visible and the field focused, a screen reader reads it.
- Set `aria-invalid="true"` on a field that currently fails and `false` when it passes.
- On a failed submit, move focus to the **first invalid field** so keyboard users land where the work is.
- For a summary of errors, an element with `role="alert"` is announced immediately.

Timing is also a part of usability. Do not shout at the user while they are still typing their first character. A
common pattern is to validate a field on `blur` (when they leave it) and after the first failure to re-check on every
`input` so the error clears as soon as they fix it, as the second example does.

## Step-by-step: add validation to the club form

1. Add `novalidate` to the form and `required` to the fields that must be completed.
2. Under each control add `<div class="invalid-feedback">` with a helpful message.
3. Write the five-line submit handler: `if (!form.checkValidity()) { event.preventDefault(); event.stopPropagation(); }`
   followed by `form.classList.add('was-validated')`.
4. Submit the empty form and watch every invalid field turn red with its message; fill the fields and watch them turn green.
5. Tab through with the keyboard and confirm that focus lands on the first error after a failed submit.

## Real-world connection

Every sign-up page, tax form or booking flow uses these ideas. A hospital portal marks a missing date of birth and tells
the patient how to enter it; a learning platform checks the two password fields before the request is even sent; the
server then checks them again, because it cannot trust the browser. Developers who understand the Constraint
Validation API write much less JavaScript than those who rebuild every check by hand.

## Key takeaways

- Express rules in HTML attributes first; add JavaScript only for what HTML cannot say (comparing fields).
- `novalidate` + `was-validated` (or `is-valid`/`is-invalid`) + a sibling `invalid-feedback` is Bootstrap's pattern.
- Messages must be specific, associated with the field via `aria-describedby`, and not depend on colour only.
- Client-side validation improves the experience; only the server can enforce the rules.
""",
    code=[
        C(
            "The Bootstrap validation pattern on a sign-up form",
            EX_VALID,
            "An empty form with four fields and a blue \"Join club\" button. Pressing the button with nothing filled marks all four "
            "controls with a red border and shows a red message under each; no browser bubble appears. After filling everything "
            "correctly and pressing the button again, the borders turn green and a green \"Welcome to the club!\" box appears.",
            "`novalidate` turns off the browser bubble, `checkValidity()` decides, and `was-validated` reveals the feedback elements.",
            expect=[
                "const f=document.querySelector('#signup'); return f.noValidate===true && getComputedStyle(document.querySelector('.invalid-feedback')).display==='none'",
                "document.querySelector('button[type=submit]').click(); return document.querySelector('#signup').classList.contains('was-validated') && document.querySelector('#result').classList.contains('d-none')",
                "document.querySelector('button[type=submit]').click(); const m=document.querySelector('#name ~ .invalid-feedback'); const s=getComputedStyle(m); return s.display==='block' && s.color==='rgb(220, 53, 69)'",
                "document.querySelector('button[type=submit]').click(); return getComputedStyle(document.querySelector('#name')).borderTopColor==='rgb(220, 53, 69)' && document.querySelector('#name').matches(':invalid')",
                "document.querySelector('button[type=submit]').click(); const c=document.querySelector('#rules'); return getComputedStyle(c.parentElement.querySelector('.invalid-feedback')).display==='block' && c.matches(':invalid')",
                "document.querySelector('#name').value='Asha Patel'; document.querySelector('#email').value='asha@school.example'; document.querySelector('#year').value='10'; document.querySelector('#rules').click(); document.querySelector('button[type=submit]').click(); return !document.querySelector('#result').classList.contains('d-none') && getComputedStyle(document.querySelector('#email')).borderTopColor==='rgb(25, 135, 84)' && getComputedStyle(document.querySelector('#email ~ .valid-feedback')).display==='block'",
            ],
            responsive=True,
        ),
        C(
            "Custom rules, per-field feedback and ARIA",
            EX_CUSTOM,
            "A three-field account form. Leaving the username with capital letters shows a red border and its message; typing "
            "a correct username turns the field green. When the second password differs from the first, its field turns red "
            "with \"The passwords do not match.\"; making them equal clears the error. Submitting with errors moves focus to the first invalid field.",
            "Rules live in HTML (`pattern`, `minlength`), the cross-field rule in `setCustomValidity`, and the classes `is-valid`/`is-invalid` "
            "plus `aria-invalid` are toggled by one small `check` function.",
            expect=[
                "const u=document.querySelector('#user'); u.value='Asha'; u.dispatchEvent(new Event('blur')); return u.classList.contains('is-invalid') && u.getAttribute('aria-invalid')==='true' && getComputedStyle(document.getElementById('userError')).display==='block'",
                "const u=document.querySelector('#user'); u.value='asha_12'; u.dispatchEvent(new Event('input',{bubbles:true})); u.dispatchEvent(new Event('blur')); return u.classList.contains('is-valid') && getComputedStyle(u).borderTopColor==='rgb(25, 135, 84)'",
                "const a=document.querySelector('#pw'), b=document.querySelector('#pw2'); a.value='longpassword'; b.value='different'; b.dispatchEvent(new Event('blur')); return b.classList.contains('is-invalid') && b.validity.customError===true",
                "const a=document.querySelector('#pw'), b=document.querySelector('#pw2'); a.value='longpassword'; b.value='different'; b.dispatchEvent(new Event('blur')); b.value='longpassword'; b.dispatchEvent(new Event('input',{bubbles:true})); return b.validity.valid && b.classList.contains('is-valid')",
                "const a=document.querySelector('#pw'), b=document.querySelector('#pw2'); a.value='abcdefgh'; b.value='abcdefgh'; b.dispatchEvent(new Event('blur')); a.value='zzzzzzzz'; a.dispatchEvent(new Event('input',{bubbles:true})); return b.classList.contains('is-invalid')",
                "document.querySelector('#user').value=''; document.querySelector('button[type=submit]').click(); return document.activeElement.id==='user'",
                "return ['user','pw','pw2'].every(function(i){return document.getElementById(document.getElementById(i).getAttribute('aria-describedby').split(' ').pop()).classList.contains('invalid-feedback')})",
            ],
            responsive=True,
        ),
    ],
    after=r"""
## Common mistakes

| Mistake | Symptom | Fix |
|---|---|---|
| Forgetting `novalidate` | The browser bubble appears and Bootstrap messages never show | Add `novalidate` to the form |
| `invalid-feedback` not directly after the control | Message stays hidden | Make it a following sibling (after the label for check boxes) |
| Putting `was-validated` on the form at page load | Every field is red before the user typed anything | Add it only after the first submit attempt |
| Trusting client-side checks | Bad data reaches the database | Repeat every rule on the server |
| Using red only | Users with colour-vision differences miss the error | Keep the text message and `aria-invalid` |
| Never clearing `setCustomValidity` | Field stays invalid forever | Call `setCustomValidity('')` when the rule passes |

## Check your understanding

1. Why does the Bootstrap documentation recommend `novalidate` even though the browser validates?
2. A field has `is-invalid` but its message is not visible. List three things you would inspect (hint: wrappers, order, display).
3. Where should the "passwords must match" rule be enforced, and why in more than one place?
""",
    links=[(BS + "forms/validation/", "Form validation (Bootstrap documentation)"),
           (MDN + "Learn_web_development/Extensions/Forms/Form_validation", "Client-side form validation (MDN Web Docs)")],
)

# ---------------------------------------------------------------------------------------------------------------
# Practice
# ---------------------------------------------------------------------------------------------------------------

P1 = pg("Practice 1: library card form", """<main class="container py-4" style="max-width: 560px">
  <h1 class="h3 mb-3">Apply for a library card</h1>
  <form>
    <div class="mb-3">
      <label for="member" class="form-label">Member name</label>
      <input type="text" class="form-control" id="member" autocomplete="name">
    </div>
    <div class="mb-3">
      <label for="mail" class="form-label">Email</label>
      <input type="email" class="form-control" id="mail" aria-describedby="mailHelp">
      <div id="mailHelp" class="form-text">We send the card number here.</div>
    </div>
    <div class="mb-3">
      <label for="branch" class="form-label">Home branch</label>
      <select class="form-select" id="branch">
        <option>Central</option>
        <option>Riverside</option>
      </select>
    </div>
    <div class="form-check mb-3">
      <input class="form-check-input" type="checkbox" id="news">
      <label class="form-check-label" for="news">Send me the monthly reading list</label>
    </div>
    <button type="submit" class="btn btn-primary">Apply</button>
  </form>
</main>""")

P2 = pg("Practice 2: cafe order form", """<main class="container py-4">
  <h1 class="h3 mb-3">Order ahead at Corner Cafe</h1>
  <form class="row g-3">
    <div class="col-md-6">
      <label for="who" class="form-label">Name for the order</label>
      <input type="text" class="form-control" id="who">
    </div>
    <div class="col-md-6">
      <label for="phone" class="form-label">Phone</label>
      <input type="tel" class="form-control" id="phone">
    </div>
    <div class="col-md-8">
      <label for="tip" class="form-label">Tip for the team</label>
      <div class="input-group">
        <span class="input-group-text">&#8377;</span>
        <input type="number" class="form-control" id="tip" min="0" value="20">
      </div>
    </div>
    <div class="col-md-4">
      <label for="size" class="form-label">Cup size</label>
      <select id="size" class="form-select">
        <option>Small</option>
        <option>Regular</option>
        <option>Large</option>
      </select>
    </div>
    <div class="col-12">
      <div class="form-check form-switch">
        <input class="form-check-input" type="checkbox" role="switch" id="oat">
        <label class="form-check-label" for="oat">Use oat milk</label>
      </div>
    </div>
    <div class="col-12"><button class="btn btn-success" type="submit">Place order</button></div>
  </form>
</main>""")

P3 = pg("Practice 3: validated workshop booking", """<main class="container py-4" style="max-width: 600px">
  <h1 class="h3 mb-3">Book a coding workshop seat</h1>
  <form id="book" novalidate>
    <div class="mb-3">
      <label for="attendee" class="form-label">Attendee name</label>
      <input type="text" class="form-control" id="attendee" required aria-describedby="attendeeError">
      <div class="invalid-feedback" id="attendeeError">Please enter the attendee's name.</div>
    </div>
    <div class="mb-3">
      <label for="contact" class="form-label">Contact email</label>
      <input type="email" class="form-control" id="contact" required aria-describedby="contactError">
      <div class="invalid-feedback" id="contactError">Enter a valid email address.</div>
    </div>
    <div class="mb-3">
      <label for="seats" class="form-label">Seats (1 to 5)</label>
      <input type="number" class="form-control" id="seats" min="1" max="5" required aria-describedby="seatsError">
      <div class="invalid-feedback" id="seatsError">Choose between 1 and 5 seats.</div>
    </div>
    <div class="mb-3">
      <label for="code" class="form-label">Confirm the code <strong>WORK24</strong></label>
      <input type="text" class="form-control" id="code" required aria-describedby="codeError">
      <div class="invalid-feedback" id="codeError">The code must match exactly.</div>
    </div>
    <button class="btn btn-primary" type="submit">Book seat</button>
    <div id="done" class="alert alert-success mt-3 d-none" role="status">Seat booked.</div>
  </form>
</main>""", script="""<script>
(function () {
  var form = document.getElementById('book');
  var code = document.getElementById('code');
  code.addEventListener('input', function () {
    code.setCustomValidity(code.value === 'WORK24' ? '' : 'wrong');
  });
  form.addEventListener('submit', function (e) {
    e.preventDefault();
    code.setCustomValidity(code.value === 'WORK24' ? '' : 'wrong');
    form.classList.add('was-validated');
    if (form.checkValidity()) { document.getElementById('done').classList.remove('d-none'); }
    else { form.querySelector(':invalid').focus(); }
  });
})();
</script>
""")

PRACTICE = L(
    "Practice: Forms for a Library, a Cafe and a Workshop (Three Levels)",
    55,
    r"""
## How to use this lesson

Create a new file for each level, using the Bootstrap CDN starter page from module 1. Try each level without looking at
the solution, open it in the browser and test with the keyboard (Tab, Shift+Tab, Enter, Space). Then compare. Every
solution is a complete page that was verified in a real browser.

## Level 1 - Beginner: a library card form

Build a single-column form titled "Apply for a library card" with: a text field for the member name, an email field with a help
line saying where the card number is sent (connected with `aria-describedby`), a `form-select` for the home branch,
a check box for "Send me the monthly reading list" and a primary submit button.

**Success criteria:**

- every control has a visible `<label>` whose `for` matches the control's `id`,
- every text control and the select use Bootstrap's form classes and fill the column,
- the help text uses `form-text` and is referenced by the email field,
- wrappers use `mb-3` so spacing is even.

## Level 2 - Intermediate: a cafe order form in a grid

Build "Order ahead at Corner Cafe" with `row g-3`: name and phone share a row from the medium breakpoint; tip amount (an input group with a rupee
symbol) and cup size (select) share a row at 8 and 4 columns; an oat-milk switch and a submit button take the full width.

**Success criteria:**

- name and phone are side by side on desktop and stacked on a phone,
- the tip field is an `input-group` with an `input-group-text` symbol before a number input,
- the oat milk control is a real switch (`form-switch`, `role="switch"`),
- nothing scrolls horizontally at 375 px.

## Level 3 - Advanced: a validated workshop booking

Build a booking form with `novalidate` and Bootstrap feedback: required name, required email, a seat count that must be
between 1 and 5, and a confirmation code field that must equal `WORK24` (a custom rule using `setCustomValidity`). On
submit, add `was-validated`; if the form is invalid focus the first invalid field, otherwise reveal a success alert.

**Success criteria:**

- an empty submit shows four red messages and moves focus to the name field,
- every message has an `id` referenced by `aria-describedby` on its control,
- 6 seats is rejected, 5 seats is accepted,
- a wrong code is rejected and the exact code accepted,
- the success alert appears only when every rule passes.
""",
    code=[
        C(
            "Level 1 solution: library card form", P1,
            "A tidy single-column form with a name field, an email field with grey help text, a branch select, a reading-list check box and a blue Apply button.",
            "Each pair is a `mb-3` wrapper; the help text is wired with `aria-describedby`.",
            expect=[
                "return ['member','mail','branch','news'].every(function(i){var e=document.getElementById(i); return e.labels.length===1})",
                "const m=document.getElementById('mail'); return document.getElementById(m.getAttribute('aria-describedby')).classList.contains('form-text')",
                "const a=document.getElementById('member').getBoundingClientRect().width, b=document.getElementById('branch').getBoundingClientRect().width, f=document.querySelector('form').getBoundingClientRect().width; return Math.abs(a-f)<1 && Math.abs(b-f)<1",
                "return document.querySelectorAll('form > .mb-3').length===4 && getComputedStyle(document.querySelector('form > .mb-3')).marginBottom==='16px'",
            ],
            responsive=True,
        ),
        C(
            "Level 2 solution: cafe order grid", P2,
            "On desktop name and phone share a row, tip and cup size share a row (wide and narrow), then the oat switch and the green Place order button.",
            "Column classes decide the arrangement; the tip is an input group with a rupee symbol.",
            expect=[
                "const a=document.getElementById('who').getBoundingClientRect(), b=document.getElementById('phone').getBoundingClientRect(); return Math.abs(a.top-b.top)<2 && b.left>a.left",
                "const a=document.getElementById('tip').getBoundingClientRect(), b=document.getElementById('size').getBoundingClientRect(); return Math.abs(a.top-b.top)<2 && a.width>b.width",
                "const t=document.getElementById('tip'); return t.parentElement.classList.contains('input-group') && t.previousElementSibling.classList.contains('input-group-text')",
                "const s=document.getElementById('oat'); return s.getAttribute('role')==='switch' && s.closest('.form-check').classList.contains('form-switch')",
                {"js": "const a=document.getElementById('who').getBoundingClientRect(), b=document.getElementById('phone').getBoundingClientRect(); return b.top>a.top+20", "at": "mobile"},
            ],
            responsive=True,
        ),
        C(
            "Level 3 solution: validated booking form", P3,
            "An empty submit turns the four fields red, shows four messages and puts the cursor in the name field. After valid answers (and the code WORK24) a green \"Seat booked.\" box appears.",
            "One `checkValidity()` call covers HTML rules and the custom code rule; focus moves with `:invalid`.",
            expect=[
                "document.querySelector('button[type=submit]').click(); return document.activeElement.id==='attendee' && document.querySelectorAll('.was-validated :invalid').length===4 && document.getElementById('done').classList.contains('d-none')",
                "document.querySelector('button[type=submit]').click(); return Array.from(document.querySelectorAll('.invalid-feedback')).every(function(e){return getComputedStyle(e).display==='block'})",
                "return ['attendee','contact','seats','code'].every(function(i){var e=document.getElementById(i); return document.getElementById(e.getAttribute('aria-describedby')).classList.contains('invalid-feedback')})",
                "const s=document.getElementById('seats'); s.value='6'; const a=s.validity.rangeOverflow; s.value='5'; return a===true && s.validity.valid===true",
                "const c=document.getElementById('code'); c.value='work24'; c.dispatchEvent(new Event('input')); const bad=c.validity.valid; c.value='WORK24'; c.dispatchEvent(new Event('input')); return bad===false && c.validity.valid===true",
                "document.getElementById('attendee').value='Meera Nair'; document.getElementById('contact').value='meera@example.com'; document.getElementById('seats').value='2'; document.getElementById('code').value='WORK24'; document.querySelector('button[type=submit]').click(); return !document.getElementById('done').classList.contains('d-none')",
            ],
            responsive=True,
        ),
    ],
    links=[(BS + "forms/form-control/", "Form controls (Bootstrap documentation)")],
)

# ---------------------------------------------------------------------------------------------------------------
# Assessment
# ---------------------------------------------------------------------------------------------------------------

ASSIGN = pg("Greenfield Clinic: appointment request", """<main class="container py-4">
  <h1 class="h3 mb-1">Greenfield Clinic</h1>
  <p class="text-body-secondary mb-4">Request an appointment. Our reception team confirms by phone within one working day.</p>
  <form id="appt" class="row g-3" novalidate>
    <div class="col-md-6">
      <label for="patient" class="form-label">Patient name</label>
      <input type="text" class="form-control" id="patient" required autocomplete="name" aria-describedby="patientError">
      <div id="patientError" class="invalid-feedback">Enter the patient's name.</div>
    </div>
    <div class="col-md-6">
      <label for="email" class="form-label">Email</label>
      <input type="email" class="form-control" id="email" required autocomplete="email" aria-describedby="emailError">
      <div id="emailError" class="invalid-feedback">Enter an email address such as name@example.com.</div>
    </div>
    <div class="col-md-4">
      <label for="date" class="form-label">Preferred date</label>
      <input type="date" class="form-control" id="date" required aria-describedby="dateError">
      <div id="dateError" class="invalid-feedback">Choose a date.</div>
    </div>
    <div class="col-md-4">
      <label for="dept" class="form-label">Department</label>
      <select class="form-select" id="dept" required aria-describedby="deptError">
        <option value="">Choose a department</option>
        <option>General medicine</option>
        <option>Dental</option>
        <option>Eye care</option>
      </select>
      <div id="deptError" class="invalid-feedback">Choose a department.</div>
    </div>
    <div class="col-md-4">
      <label for="fee" class="form-label">Consultation fee</label>
      <div class="input-group">
        <span class="input-group-text">&#8377;</span>
        <input type="text" class="form-control" id="fee" value="500" readonly>
      </div>
    </div>
    <div class="col-12">
      <fieldset>
        <legend class="fs-6 fw-semibold">How should we remind you?</legend>
        <div class="form-check form-check-inline">
          <input class="form-check-input" type="radio" name="remind" id="remSms" checked>
          <label class="form-check-label" for="remSms">Text message</label>
        </div>
        <div class="form-check form-check-inline">
          <input class="form-check-input" type="radio" name="remind" id="remMail">
          <label class="form-check-label" for="remMail">Email</label>
        </div>
      </fieldset>
    </div>
    <div class="col-12">
      <div class="form-check form-switch">
        <input class="form-check-input" type="checkbox" role="switch" id="firstVisit">
        <label class="form-check-label" for="firstVisit">This is my first visit</label>
      </div>
    </div>
    <div class="col-12">
      <div class="form-check">
        <input class="form-check-input" type="checkbox" id="consent" required aria-describedby="consentError">
        <label class="form-check-label" for="consent">I agree that the clinic may contact me about this request</label>
        <div id="consentError" class="invalid-feedback">Consent is required to send the request.</div>
      </div>
    </div>
    <div class="col-12">
      <button class="btn btn-primary" type="submit">Request appointment</button>
    </div>
    <div class="col-12">
      <div id="sent" class="alert alert-success d-none" role="status">Thank you. We will call you shortly.</div>
    </div>
  </form>
</main>""", script="""<script>
(function () {
  var form = document.getElementById('appt');
  form.addEventListener('submit', function (event) {
    event.preventDefault();
    form.classList.add('was-validated');
    if (!form.checkValidity()) {
      form.querySelector(':invalid').focus();
      return;
    }
    document.getElementById('sent').classList.remove('d-none');
  });
})();
</script>
""")

ASSESS = L(
    "Module 7 Quiz and Assignment: Forms and Form Validation",
    55,
    r"""
## About this assessment

The quiz checks the vocabulary and the reasoning of the module: classes, accessibility, layout and validation. The
assignment asks you to build a complete, validated appointment form. Attempt both before reading the answer key and the
reference solution.
""",
    quiz=[
        Q("mcq", "Which class makes a text input fill the width of its container with Bootstrap's standard look?", 1,
          "`form-control` gives the full width, padding, border and focus ring. `form-label` is for labels, `form-text` for help.",
          options=["form-input", "form-control", "form-field", "input-block"]),
        Q("truefalse", "A placeholder is an acceptable replacement for a visible label.", False,
          "A placeholder disappears when the user types, often has weak contrast and is not reliably announced. Use a real label."),
        Q("mcq", "A learner types a rupee symbol before a number field and wants the two to look like one control. Which structure is right?", 2,
          "`input-group` joins an `input-group-text` addon and a `form-control` into one field.",
          options=["Two form-control inputs side by side", "A label with a background colour", "<div class=\"input-group\"> with an input-group-text span and the input", "A table with two cells"]),
        Q("multi", "Which are true about floating labels?", [0, 3],
          "The control comes first, then the label, and the control needs a placeholder. They are best for short forms; they are not recommended for long labels.",
          options=["The label element must come after the control", "They need no placeholder", "They are ideal for long, detailed questions", "The control needs a placeholder attribute"]),
        Q("short", "Which attribute on the form stops the browser from showing its own validation bubbles so Bootstrap's feedback can be used?", "novalidate",
          "`novalidate` disables the browser's default bubbles; the Constraint Validation API still works through `checkValidity()`."),
        Q("output", "A form has `class=\"was-validated\"` and an empty required input followed by `<div class=\"invalid-feedback\">`. What is the border colour and is the message visible? (answer: red/visible or none/hidden)", "red/visible",
          "`was-validated` styles `:invalid` controls red and displays the sibling `invalid-feedback` element."),
        Q("fill", "Complete the call that marks a field invalid for a custom rule: field.____('Passwords differ');", "setCustomValidity",
          "`setCustomValidity` with a non-empty string makes `checkValidity()` return false; an empty string clears the error."),
        Q("debug", "The field is invalid but the red message never appears, although the form does not use was-validated. What is missing?", "is-invalid",
          "Without `was-validated` on the form, each control must carry `is-invalid` for its sibling `invalid-feedback` to display; add the class (usually from your script).",
          code='<input class="form-control" required>\n<div class="invalid-feedback">Required</div>'),
        Q("truefalse", "If client-side validation passes, the server does not need to check the data again.", False,
          "Client-side checks can be bypassed, so the server must enforce every rule itself."),
        Q("mcq", "Which is the best way to make a validation error accessible?", 3,
          "Text plus `aria-describedby`/`aria-invalid` and moving focus to the first invalid field serve keyboard and screen-reader users; colour alone does not.",
          options=["Only turn the border red", "Show the message in a tooltip that appears on hover", "Disable the submit button silently", "Associate the message with the field via aria-describedby and move focus to the first invalid field"]),
    ],
    assignment=A(
        "Build the Greenfield Clinic appointment request",
        "Build `appointment.html`, a Bootstrap form for a fictional clinic. Combine a grid layout, an input group, a switch, radios and "
        "Bootstrap validation with accessible messages.",
        ["Include the Bootstrap 5.3.9 CSS (and the JS bundle) from the CDN with a responsive viewport and a `lang` attribute.",
         "Use `row g-3` and breakpoint column classes so that name and email, and date, department and fee share rows on desktop and stack on a phone.",
         "Required fields: patient name, email, preferred date, department (select with an empty first option) and a consent check box. The fee is a read-only field inside an input group with a currency symbol.",
         "Include a radio group (reminder by text or email) in a fieldset with a legend, and a switch for \"first visit\".",
         "Use `novalidate`, `was-validated` and a submit handler: on failure show an `invalid-feedback` message under each invalid field and focus the first one; on success reveal a success alert.",
         "Connect every error message to its control with `aria-describedby`; every control needs a visible label."],
        [("Responsive grid layout with correct breakpoints", 20), ("Correct Bootstrap form classes and labels", 20),
         ("Input group, radio group and switch", 15), ("Validation behaviour and feedback messages", 25),
         ("Accessibility (aria-describedby, legend, focus handling)", 20)],
        ["Start with the HTML only and add validation last.", "Add `novalidate` so Bootstrap's feedback replaces the browser bubble.",
         "Use `form.querySelector(':invalid')` to find the first field that needs focus."],
        C(
            "Assignment reference solution: appointment request", ASSIGN,
            "On a desktop name and email share a row; date, department and fee share the next row. Submitting the empty form shows red "
            "messages under the five required controls and moves focus to the patient field; after filling them in, a green thank-you box appears.",
            "The page combines the grid, an input group with a read-only fee, radios in a fieldset, a switch and Bootstrap's `was-validated` flow.",
            expect=[
                "const a=document.getElementById('patient').getBoundingClientRect(), b=document.getElementById('email').getBoundingClientRect(); return Math.abs(a.top-b.top)<2 && b.left>a.left",
                "const t=['date','dept','fee'].map(function(i){return document.getElementById(i).getBoundingClientRect().top}); return Math.abs(t[0]-t[1])<2 && Math.abs(t[1]-t[2])<2",
                {"js": "const a=document.getElementById('patient').getBoundingClientRect(), b=document.getElementById('email').getBoundingClientRect(); return b.top>a.top+20", "at": "mobile"},
                "const f=document.getElementById('fee'); return f.readOnly && f.parentElement.classList.contains('input-group')",
                "const r=document.querySelectorAll('input[name=remind]'); const l=document.querySelector('fieldset legend'); return r.length===2 && !!l && document.getElementById('firstVisit').getAttribute('role')==='switch'",
                "document.querySelector('button[type=submit]').click(); return document.activeElement.id==='patient' && document.querySelectorAll('#appt :invalid').length===5 && document.getElementById('sent').classList.contains('d-none')",
                "document.querySelector('button[type=submit]').click(); return Array.from(document.querySelectorAll('.invalid-feedback')).every(function(e){return getComputedStyle(e).display==='block'})",
                "return Array.from(document.querySelectorAll('[required]')).every(function(e){var d=document.getElementById(e.getAttribute('aria-describedby')); return d && d.classList.contains('invalid-feedback') && e.labels.length===1})",
                "document.getElementById('patient').value='Kiran Rao'; document.getElementById('email').value='kiran@example.com'; document.getElementById('date').value='2027-02-10'; document.getElementById('dept').value='Dental'; document.getElementById('consent').click(); document.querySelector('button[type=submit]').click(); return !document.getElementById('sent').classList.contains('d-none') && document.querySelectorAll('#appt :invalid').length===0",
            ],
            responsive=True,
        ),
    ),
)

MODULE = MOD(
    "Forms and Form Validation",
    "Bootstrap's form controls, grid and input-group layouts, floating labels and accessible client-side validation with the Constraint Validation API.",
    [L1, L2, L3], PRACTICE, ASSESS,
)
