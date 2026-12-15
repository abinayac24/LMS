"""HTML-101 Module 7: HTML Forms and Input Controls."""

from h import A, C, L, MOD, Q, page

MDN = "https://developer.mozilla.org/en-US/docs/"

STYLE = """<style>
    body { font-family: system-ui, sans-serif; max-width: 40rem; margin: 1rem auto; padding: 0 1rem; line-height: 1.5; }
    input, select, textarea, button { font: inherit; max-width: 100%; box-sizing: border-box; }
    label { font-weight: 600; }
    fieldset { margin: 1rem 0; }
  </style>"""


def doc(title, body, script=""):
    return page(title, body, head=STYLE, script=script)


# ---------------------------------------------------------------------------------------------------------------
# Lesson 1
# ---------------------------------------------------------------------------------------------------------------

CONTACT = doc("Contact the school office", """  <h1>Contact the school office</h1>
  <form id="contact" action="/office/contact" method="post">
    <p>
      <label for="fullname">Full name</label><br>
      <input type="text" id="fullname" name="fullname" autocomplete="name" required>
    </p>
    <p>
      <label for="email">Email address</label><br>
      <input type="email" id="email" name="email" autocomplete="email" required>
    </p>
    <p>
      <label for="message">Your message</label><br>
      <textarea id="message" name="message" rows="5" cols="40" required></textarea>
    </p>
    <button type="submit">Send message</button>
  </form>""")

SEARCH = doc("Library catalogue search", """  <h1>Library catalogue</h1>
  <form id="search" action="results.html" method="get">
    <p>
      <label for="q">Search the catalogue</label><br>
      <input type="search" id="q" name="q">
    </p>
    <p>
      <label for="shelf">Shelf</label><br>
      <select id="shelf" name="shelf">
        <option value="all">All shelves</option>
        <option value="fiction">Fiction</option>
        <option value="science">Science</option>
      </select>
    </p>
    <p>
      <label><input type="checkbox" name="available" value="yes"> Available now</label>
    </p>
    <p>
      <label for="staff">Staff code (not searchable)</label><br>
      <input type="text" id="staff" name="staff" value="LIB-7" disabled>
    </p>
    <button>Search</button>
  </form>""")

CANTEEN = doc("Canteen order", """  <h1>Order a lunch box</h1>
  <form id="order" action="/canteen/order" method="post">
    <fieldset>
      <legend>Box size</legend>
      <label><input type="radio" name="size" value="small"> Small</label>
      <label><input type="radio" name="size" value="medium" checked> Medium</label>
      <label><input type="radio" name="size" value="large"> Large</label>
    </fieldset>
    <fieldset>
      <legend>Extras</legend>
      <label><input type="checkbox" name="extras" value="fruit"> Fruit cup</label>
      <label><input type="checkbox" name="extras" value="juice"> Juice</label>
      <label><input type="checkbox" name="extras" value="yogurt"> Yogurt</label>
    </fieldset>
    <button type="submit">Place order</button>
    <button type="reset">Clear the form</button>
    <button type="button" id="help">What is in a box?</button>
  </form>""")

L1 = L(
    "Building Your First Form with form, label, input and button",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- explain what a `<form>` does and how `action` and `method` decide where and how its data travels,
- connect every control to a visible `<label>` so that it is usable by mouse, keyboard and screen reader,
- explain why the `name` attribute decides what is submitted,
- group related controls with `<fieldset>` and `<legend>` and choose the correct `<button type>`.

## What a form really is

A form is the web's oldest way of sending information from a person to a server: signing in, searching a catalogue,
booking an appointment, paying for a basket. In HTML a form is a container, the `<form>` element, that holds
**controls** (text boxes, drop-down lists, check boxes, buttons) and knows what to do with their values when the user
*submits* it. The browser collects the value of every eligible control, packs the values into a request and sends it to
the address in the form's `action` attribute, using the HTTP verb in its `method` attribute.

| Attribute | Meaning | Typical values |
|---|---|---|
| `action` | The URL that receives the data. If omitted, the current page receives it. | `/office/contact`, `results.html` |
| `method` | How the data is sent. | `get` (default) or `post` |
| `enctype` | How a `post` body is encoded. | default, or `multipart/form-data` for file uploads |
| `autocomplete` | Lets the browser fill the whole form in. | `on` (default), `off` |

Choose `get` when the request only *reads* something and could be bookmarked or shared, such as a search: the values
become part of the address (`results.html?q=ocean&shelf=fiction`). Choose `post` when the request *changes* something or
carries private data such as a message or a password: the values travel in the request body and never appear in the
address bar, in browser history or in server logs of visited URLs. A page you write with plain HTML can only
*send* the data; a program on the server (written in Python, Java, PHP, JavaScript or any other language) has to
receive and store it. In this module we only study the HTML side, so every example has a harmless `action`.

## Labels: the most important attribute-free rule

Every control needs a **label**: visible text that says what the control is for. Placeholder text is not a label: it
disappears as soon as the user types, it usually has too little contrast, and many screen readers do not announce it
reliably. A label connects to its control in one of two ways:

```html
<label for="email">Email address</label>
<input type="email" id="email" name="email">

<label>Email address <input type="email" name="email"></label>
```

The first form uses `for` (whose value must equal the `id` of the control); the second *wraps* the control. Both give the
control an accessible name, make a click on the text focus (or toggle) the control, and enlarge the clickable area,
which matters on a phone and for people with limited dexterity. Because a click on a label toggles a check box, wrapping
check boxes and radio buttons in their labels is the usual pattern. Never put two controls under one label and
never leave a control without any.

## The three attributes that every control needs

- `type` chooses the kind of control for `<input>` (`text`, `email`, `checkbox`... see the next lesson). An input without
  a type is a text box.
- `id` is the page-wide unique identifier that a `<label for>` points at (and that CSS and JavaScript can use).
- `name` is the key under which the value is submitted. **A control without a `name` is not submitted at all**, and a
  control that is `disabled` is not submitted either. This is the most common reason a form "works on the page but the
  server receives nothing". Several controls may share a name: all radio buttons of one group do (that is what groups them),
  and several check boxes with one name submit several values.

The `value` attribute sets the initial text of a text box or, for check boxes and radio buttons, the text that is
submitted when the control is checked. A check box that is not checked is simply absent from the submission.

## Buttons

`<button>` is the clickable control; its `type` matters because the default surprises beginners:

| `type` | Behaviour |
|---|---|
| `submit` (the default inside a form) | Validates and sends the form. |
| `reset` | Restores every control to its initial value. Rarely a good idea: it destroys the user's work. |
| `button` | Does nothing by itself; used with JavaScript (for example to open help). |

Always write the type you mean. A helper button without `type="button"` inside a form will submit the form when clicked.
Prefer `<button>` over `<input type="submit">`: it can contain text and icons and is styled like any element.

## Grouping with fieldset and legend

A set of related controls (the sizes of a lunch box, the days a student is available) is wrapped in a
`<fieldset>`, whose first child is a `<legend>` that names the group. Screen readers announce the legend together
with every control inside ("Box size, group; Small, radio button, 1 of 3"), which gives each option its context. A
fieldset can also be `disabled`, which disables everything inside it at once.

## Step by step: build the contact form

1. Start with a complete page and an `<h1>`.
2. Add `<form action="/office/contact" method="post">`.
3. For each piece of information add a `<p>` containing a `<label for>` and a control with matching `id` and a
   meaningful `name`.
4. Add `required` to the fields the office cannot do without.
5. Finish with `<button type="submit">Send message</button>`.
6. Click each label and check that the right control receives focus; then press **Tab** through the form to confirm that the
   order is logical.

## Real-world connection

Every checkout, sign-in and booking page is a form. The difference between a form that converts and one that
frustrates is almost entirely in these basics: clear labels, correct types, one obvious submit button. Accessibility
audits of public websites find missing labels again and again, and a missing label is often the reason a customer
using a screen reader abandons a purchase. In a school portal, the attendance form, the leave request and the
fee-payment page are all built from exactly the elements in this lesson.

## Key takeaways

- A `<form>` sends the values of its named, enabled controls to `action` using `method`.
- Connect each control to a visible `<label>` (`for`/`id` or wrapping); placeholders are not labels.
- No `name`, no submission; disabled controls are not submitted either.
- Say what a button does with `type`; group related controls with `fieldset` and `legend`.
""",
    code=[
        C(
            "Contact form for the school office",
            CONTACT,
            "A heading and a form with three labelled fields (name, email, message) and a \"Send message\" button. Clicking a label puts the cursor in its field, and the form is not valid until all three fields are filled in.",
            "Each `label` has a `for` that equals the `id` of its control, and each control has a `name`. `required` makes the browser refuse to submit empty fields.",
            expect=[
                "[...document.querySelectorAll('label')].every(l => l.control && l.control.id === l.htmlFor)",
                "document.getElementById('contact').method === 'post'",
                "document.getElementById('contact').getAttribute('action') === '/office/contact'",
                "document.getElementById('contact').elements.length === 4",
                "document.querySelector('button').type === 'submit'",
                "document.querySelector('label[for=email]').click(); return document.activeElement.id === 'email';",
                "return !document.getElementById('contact').checkValidity();",
                """const f = document.getElementById('contact');
                   f.fullname.value = 'Asha Verma'; f.email.value = 'asha@example.com'; f.message.value = 'Is the office open on Saturday?';
                   const d = new FormData(f);
                   return d.get('fullname') === 'Asha Verma' && d.get('email') === 'asha@example.com' && f.checkValidity();""",
                "document.getElementById('message').rows === 5",
            ],
            responsive=True,
        ),
        C(
            "Names become the query string: a library search using GET",
            SEARCH,
            "A search form with a text box, a shelf drop-down, an \"Available now\" check box, a greyed-out staff code and a \"Search\" button. After typing a term, choosing a shelf and ticking the box, the data that would be sent is `q=ocean&shelf=fiction&available=yes`. The disabled staff code and an unticked box are never sent.",
            "`new URLSearchParams(new FormData(form))` shows exactly what the browser would put in the address. Only controls with a `name` that are enabled (and, for check boxes, checked) appear. The button has no `type`, which means `submit`.",
            expect=[
                "document.getElementById('search').method === 'get'",
                "document.querySelector('button').type === 'submit'",
                """const f = document.getElementById('search');
                   f.q.value = 'ocean'; f.shelf.value = 'fiction';
                   return new URLSearchParams(new FormData(f)).toString() === 'q=ocean&shelf=fiction';""",
                """const f = document.getElementById('search');
                   f.available.checked = true;
                   return new URLSearchParams(new FormData(f)).toString().endsWith('&available=yes');""",
                "document.getElementById('staff').disabled && !new FormData(document.getElementById('search')).has('staff')",
                "getComputedStyle(document.getElementById('staff')).cursor === 'default' || document.getElementById('staff').disabled",
                "document.getElementById('shelf').options.length === 3",
            ],
            responsive=True,
        ),
        C(
            "Radio groups, check boxes, fieldset and the three button types",
            CANTEEN,
            "Two bordered groups titled \"Box size\" (three radio buttons, Medium preselected) and \"Extras\" (three check boxes), followed by three buttons. Choosing Large unselects Medium. \"Clear the form\" restores Medium and unticks the extras; \"What is in a box?\" does not submit the form.",
            "Radio buttons that share `name=\"size\"` form one group, so only one can be chosen. The three check boxes share `name=\"extras\"` and submit one `extras` value each. The `type=\"reset\"` button restores the initial state.",
            expect=[
                "document.querySelectorAll('fieldset > legend').length === 2",
                "document.forms.order.elements.size.value === 'medium'",
                "document.querySelector('input[value=large]').click(); return document.forms.order.elements.size.value === 'large' && !document.querySelector('input[value=medium]').checked;",
                "document.querySelector('input[value=fruit]').click(); document.querySelector('input[value=juice]').click(); return new FormData(document.forms.order).getAll('extras').join() === 'fruit,juice';",
                "document.querySelector('button[type=reset]').click(); return document.forms.order.elements.size.value === 'medium' && new FormData(document.forms.order).getAll('extras').length === 0;",
                "document.getElementById('help').type === 'button'",
                "[...document.querySelectorAll('button')].map(b => b.type).join() === 'submit,reset,button'",
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Using `placeholder` instead of a label, or a `<label for>` that does not match any `id`.
- Forgetting `name`: the control works on the page but nothing reaches the server.
- Leaving a helper button without `type="button"`: clicking it submits the form.
- Using `id` twice on one page (ids must be unique) so that a label focuses the wrong control.
- Offering a Reset button next to Submit: one slip and the user loses everything they typed.

## Check your understanding

1. A sign-in form submits an empty password to the server although the field looks filled in. List three things you would inspect.
2. Why is `method="get"` the right choice for a catalogue search but the wrong choice for a leave-request form?
3. What does a screen reader announce for a radio button inside a fieldset, and what would it announce without the fieldset?
""",
    links=[
        (MDN + "Learn_web_development/Extensions/Forms/Your_first_form", "Your first form (MDN Web Docs)"),
        (MDN + "Web/HTML/Reference/Elements/label", "The label element (MDN Web Docs)"),
        ("https://web.dev/learn/forms", "Learn Forms (web.dev)"),
    ],
)

# ---------------------------------------------------------------------------------------------------------------
# Lesson 2
# ---------------------------------------------------------------------------------------------------------------

REGISTER = doc("Science fair registration", """  <h1>Science fair registration</h1>
  <form id="reg" action="/fair/register" method="post">
    <p><label for="name">Student name</label><br>
       <input type="text" id="name" name="name" autocomplete="name"></p>
    <p><label for="mail">Parent email</label><br>
       <input type="email" id="mail" name="mail" autocomplete="email" inputmode="email"></p>
    <p><label for="phone">Contact phone</label><br>
       <input type="tel" id="phone" name="phone" autocomplete="tel" inputmode="tel"></p>
    <p><label for="site">Project website (optional)</label><br>
       <input type="url" id="site" name="site" placeholder="https://example.com"></p>
    <p><label for="seats">Guest seats (1 to 5)</label><br>
       <input type="number" id="seats" name="seats" min="1" max="5" step="1" value="2"></p>
    <p><label for="day">Presentation date</label><br>
       <input type="date" id="day" name="day" min="2027-03-01" max="2027-03-31"></p>
    <p><label for="slot">Preferred time</label><br>
       <input type="time" id="slot" name="slot" min="09:00" max="16:00"></p>
    <p><label for="colour">Poster colour</label><br>
       <input type="color" id="colour" name="colour" value="#2a7f62"></p>
    <p><label for="effort">How ready is your project? (0 to 100)</label><br>
       <input type="range" id="effort" name="effort" min="0" max="100" step="10" value="50"></p>
    <p><label for="pass">Create a password</label><br>
       <input type="password" id="pass" name="pass" autocomplete="new-password"></p>
    <button type="submit">Register</button>
  </form>""")

CHOICES = doc("Choice controls", """  <h1>Workshop booking</h1>
  <form id="book" action="/workshops/book" method="post" enctype="multipart/form-data">
    <p><label for="course">Course</label><br>
      <select id="course" name="course" required>
        <option value="" selected disabled>Choose a course...</option>
        <optgroup label="Languages">
          <option value="py">Python</option>
          <option value="js">JavaScript</option>
        </optgroup>
        <optgroup label="Design">
          <option value="ux">User experience</option>
        </optgroup>
      </select></p>
    <p><label for="days">Days you can attend (hold Ctrl or Cmd to select several)</label><br>
      <select id="days" name="days" multiple size="3">
        <option value="mon">Monday</option>
        <option value="wed">Wednesday</option>
        <option value="fri">Friday</option>
      </select></p>
    <p><label for="city">Nearest centre</label><br>
      <input type="text" id="city" name="city" list="cities" autocomplete="off">
      <datalist id="cities">
        <option value="Chennai"></option>
        <option value="Coimbatore"></option>
        <option value="Madurai"></option>
      </datalist></p>
    <p><label for="about">Why do you want to join?</label><br>
      <textarea id="about" name="about" rows="4" cols="40" maxlength="200">I want to learn by building.</textarea></p>
    <p><label for="cv">Upload your CV (PDF)</label><br>
      <input type="file" id="cv" name="cv" accept=".pdf,application/pdf"></p>
    <button type="submit">Book my place</button>
  </form>""")

APPOINTMENT = doc("Clinic appointment", """  <h1>Request a clinic appointment</h1>
  <form id="appt" action="/clinic/appointments" method="post">
    <input type="hidden" id="clinic" name="clinic" value="north-branch">
    <p><label for="patient">Patient name</label><br>
       <input type="text" id="patient" name="patient" autocomplete="name"></p>
    <p><label for="record">Patient number (assigned by the clinic)</label><br>
       <input type="text" id="record" name="record" value="P-20418" readonly></p>
    <p><label for="insurer">Insurance company</label><br>
       <input type="text" id="insurer" name="insurer" value="None selected" disabled></p>
    <p><label for="nick">Preferred name</label><br>
       <input type="text" id="nick" name="nick" autocomplete="nickname"></p>
    <p><label for="card">Card number (this form never stores it)</label><br>
       <input type="text" id="card" name="card" autocomplete="off" inputmode="numeric"></p>
    <button type="submit">Request appointment</button>
  </form>""")

L2 = L(
    "Choosing the Right Input Type and Control for Each Kind of Data",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- choose between `text`, `email`, `tel`, `url`, `number`, `date`, `time`, `color`, `range`, `password`, `search` and `file`,
- use `select`, `optgroup`, `datalist` and `textarea` for lists of choices and long text,
- explain the difference between `readonly`, `disabled` and `hidden` controls,
- help browsers and phones with `autocomplete` and `inputmode`.

## One element, many controls

The `<input>` element is a single tag that becomes a different control depending on its `type`. Choosing the *most
specific* type is one of the cheapest improvements you can make to a form, because the browser then gives the user
the right on-screen keyboard, a suitable widget (a calendar, a colour picker, a slider), and some free validation.
If a browser does not know a type it falls back to a plain text box, so a specific type is safe to use.

| Type | Use for | What the browser adds |
|---|---|---|
| `text` | Names, titles, short free text | Nothing special |
| `email` | One email address (`multiple` allows a list) | `@` keyboard on phones; rejects values that are not an address |
| `tel` | Phone numbers | Numeric dial pad; **no** format check, because numbers differ across countries |
| `url` | Web addresses | Requires an absolute URL such as `https://...` |
| `number` | Quantities with a sensible range | Stepper arrows; `min`, `max`, `step`; only digits accepted |
| `date`, `time`, `datetime-local`, `month`, `week` | Calendar and clock values | Native picker; value always in a fixed machine format (`2027-03-05`, `14:30`) |
| `color` | Colour choice | Colour picker; value like `#2a7f62` |
| `range` | A rough value on a scale | Slider (shows no number, so show the value yourself) |
| `password` | Secrets | Hides characters |
| `search` | Search boxes | Clear button; some devices label the Enter key "Search" |
| `file` | Uploads | File picker; `accept` filters, `multiple` allows several |

A few rules of thumb. Do not use `type="number"` for identifiers that are not quantities (phone numbers, card numbers,
postcodes, roll numbers): leading zeros vanish and the steppers are nonsense. Use `type="text"` with
`inputmode="numeric"` instead, which shows a numeric keypad without treating the value as a number. Remember that the
**value of a date input is always `YYYY-MM-DD`** whatever the user sees: the browser shows the date in the user's own
format. Setting an invalid value such as `"abc"` on a number or date input silently clears it.

## Choice controls

**`<select>`** shows a drop-down list; each `<option>` has a `value` (what is submitted) and text (what is shown). If
`value` is omitted, the text is submitted. Add `multiple` (and `size`) to allow several choices, and group options with
`<optgroup label="...">`. To force a deliberate choice, start with a disabled, selected option whose value is empty
(`<option value="" selected disabled>Choose a course...</option>`) and mark the select `required`: the empty value then counts
as "missing". Use `select` when there are roughly five to fifteen fixed options; for two to four options radio buttons
are faster, because every option is visible.

**`<datalist>`** offers *suggestions* for an ordinary text box: link it with the `list` attribute (the value is the datalist's
`id`). The user may pick a suggestion or type something else, so the value is not guaranteed to be one of the options.

**`<textarea>`** is the control for several lines. It is not an `<input>` and has no `value` attribute: its initial text is its
content. Control the size with `rows` and `cols` (or CSS), and limit length with `maxlength`. Pre-filled text is kept
exactly, including line breaks.

## Control states: readonly, disabled, hidden

| Feature | Can the user change it? | Focusable? | Submitted? | Typical use |
|---|---|---|---|---|
| `readonly` | No | Yes | **Yes** | A value the user may copy but not edit (an assigned number) |
| `disabled` | No | No | **No** | A control that does not apply right now |
| `type="hidden"` | Not visible at all | No | **Yes** | An id or token the server needs (never a secret: users can edit it in the developer tools) |

Mix these up and you get real bugs: a total shown in a `disabled` box is never sent, and a hidden "price" field can be edited by
anybody, so the server must never trust it.

## Helping the browser: autocomplete and inputmode

`autocomplete` tells the browser what kind of information a field holds so it can fill it in: `name`, `email`, `tel`,
`street-address`, `postal-code`, `username`, `current-password`, `new-password`, `one-time-code`. Using the standard
tokens is an accessibility requirement for forms that ask for personal data (users with motor or memory difficulties
need it) and a large convenience for everybody. Use `autocomplete="off"` only for data that must never be stored, such as a one-off
card security code. `inputmode` (`numeric`, `decimal`, `tel`, `email`, `url`, `search`) only chooses the on-screen
keyboard and never validates.

## Step by step: the registration form

1. Create a form and list the pieces of data you need, then pick the type for each: name `text`, parent email `email`, phone `tel`,
   website `url`, guest seats `number` with `min`, `max`, `step`, date `date` with a range, poster colour `color`, readiness `range`, password `password`.
2. Add a label for every one, with matching `id` and `name`.
3. Add `autocomplete` tokens (`name`, `email`, `tel`, `new-password`).
4. Test with a nonsense value in each field: what does the browser accept, clear or refuse?

## Real-world connection

An airline booking form uses `date` pickers with a `min` of today, `number` steppers for passengers, a `select` for the
country, a `datalist` of airports and `autocomplete` tokens for passport details. A clinic's appointment form uses a
`readonly` patient number, a `hidden` branch code and a `disabled` insurance field that is enabled only when the patient says
they have cover. Each type choice removes a class of mistakes before the data ever reaches a server.

## Key takeaways

- Pick the most specific `type`; the browser supplies keyboard, widget and validation. Use `text` + `inputmode` for number-like identifiers.
- Date and time values have a fixed machine format; invalid values are cleared.
- `select` for fixed lists, `datalist` for suggestions, `textarea` for long text.
- `readonly` is submitted, `disabled` is not, `hidden` is submitted but never trustworthy.
- Use standard `autocomplete` tokens for personal data.
""",
    code=[
        C(
            "Science fair registration with specialised input types",
            REGISTER,
            "A registration form with ten labelled controls: a text box, an email box, a phone box, a website box, a number stepper (starting at 2), a date picker, a time picker, a colour swatch (green), a slider at 50 and a password box. An invalid email is flagged, letters typed into the number box are discarded, and the phone box accepts any text.",
            "The `type` attribute changes what the control does, not just how it looks: the number input sanitises its value, the email input knows what an address is, and `tel` deliberately validates nothing because phone formats differ.",
            expect=[
                "[...document.querySelectorAll('#reg input')].map(i => i.type).join() === 'text,email,tel,url,number,date,time,color,range,password'",
                "document.getElementById('seats').value === '2' && document.getElementById('seats').min === '1' && document.getElementById('seats').max === '5'",
                "const s = document.getElementById('seats'); s.stepUp(); return s.value === '3';",
                "const s = document.getElementById('seats'); s.value = 'abc'; return s.value === '';",
                "const m = document.getElementById('mail'); m.value = 'not-an-address'; return m.validity.typeMismatch === true;",
                "const m = document.getElementById('mail'); m.value = 'parent@example.com'; return m.validity.valid === true;",
                "const p = document.getElementById('phone'); p.value = 'call me'; return p.value === 'call me' && p.validity.valid;",
                "const d = document.getElementById('day'); d.value = '2027-03-05'; return d.valueAsDate.getUTCDate() === 5 && d.validity.valid;",
                "const d = document.getElementById('day'); d.value = '2027-04-02'; return d.validity.rangeOverflow === true;",
                "document.getElementById('colour').value === '#2a7f62'",
                "document.getElementById('effort').value === '50' && document.getElementById('effort').step === '10'",
                "document.getElementById('pass').autocomplete === 'new-password'",
            ],
            responsive=True,
        ),
        C(
            "Select, optgroup, datalist, textarea and file upload",
            CHOICES,
            "A workshop booking form: a drop-down that starts on \"Choose a course...\" and groups courses under Languages and Design, a three-row multiple-choice list, a text box that suggests three cities, a text area pre-filled with a sentence, and a PDF file picker. The form cannot be submitted until a course is chosen.",
            "The disabled, empty first option makes a required `select` invalid until the user chooses. The `list` attribute connects the text box to the `datalist`. `enctype=\"multipart/form-data\"` is needed on a form with a file input.",
            expect=[
                "document.querySelectorAll('#course optgroup').length === 2",
                "const c = document.getElementById('course'); return c.value === '' && c.validity.valueMissing === true;",
                "const c = document.getElementById('course'); c.value = 'js'; return c.validity.valid && c.selectedOptions[0].text === 'JavaScript';",
                "const d = document.getElementById('days'); d.options[0].selected = true; d.options[2].selected = true; return d.selectedOptions.length === 2 && new FormData(document.getElementById('book')).getAll('days').join() === 'mon,fri';",
                "document.getElementById('city').list.id === 'cities' && document.getElementById('cities').options.length === 3",
                "document.getElementById('about').value === 'I want to learn by building.' && document.getElementById('about').maxLength === 200",
                "document.getElementById('cv').accept === '.pdf,application/pdf'",
                "document.getElementById('book').enctype === 'multipart/form-data'",
            ],
            responsive=True,
        ),
        C(
            "readonly, disabled and hidden: what is submitted",
            APPOINTMENT,
            "A clinic form showing a patient-name box, a patient number that can be selected but not edited, a greyed insurance box, a preferred-name box and a card-number box. The submitted data contains the hidden branch, the patient number and what the user typed; the disabled insurance field is missing.",
            "`readonly` and `hidden` controls are submitted; `disabled` controls are not. `autocomplete=\"off\"` keeps the card number out of the browser's saved data and `inputmode=\"numeric\"` shows a number keypad without making it a number.",
            expect=[
                "document.getElementById('clinic').type === 'hidden' && getComputedStyle(document.getElementById('clinic')).display === 'none'",
                "document.getElementById('record').readOnly && !document.getElementById('record').disabled",
                "const f = new FormData(document.getElementById('appt')); return f.get('record') === 'P-20418' && f.get('clinic') === 'north-branch';",
                "!new FormData(document.getElementById('appt')).has('insurer')",
                "document.getElementById('insurer').disabled",
                "document.getElementById('card').autocomplete === 'off' && document.getElementById('card').inputMode === 'numeric'",
                "document.getElementById('nick').autocomplete === 'nickname'",
                "document.getElementById('record').focus(); return document.activeElement.id === 'record';",
                "document.getElementById('insurer').focus(); return document.activeElement.id !== 'insurer';",
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Using `type="number"` for phone numbers, roll numbers or postcodes.
- Expecting `type="tel"` to check that the phone number is valid.
- Hiding a price or role in a `hidden` input and trusting it on the server.
- Using `disabled` for a value that the server needs: it is not sent. Use `readonly` instead.
- Writing `<textarea value="...">`: the text goes between the tags.
- Using a range slider with no visible value, so nobody knows what they chose.

## Check your understanding

1. Which input type would you use for a membership number such as `0042`? Why not `number`?
2. A form has `<select name="city">` with an option `<option>Chennai</option>`. What value is submitted?
3. Why must the server re-check every value even though the browser restricts what the user can type?
""",
    links=[
        (MDN + "Web/HTML/Reference/Elements/input", "The input element and its types (MDN Web Docs)"),
        (MDN + "Web/HTML/Reference/Elements/select", "The select element (MDN Web Docs)"),
        (MDN + "Web/HTML/Reference/Elements/datalist", "The datalist element (MDN Web Docs)"),
    ],
)

# ---------------------------------------------------------------------------------------------------------------
# Lesson 3
# ---------------------------------------------------------------------------------------------------------------

BOOKING = doc("Clinic booking validation", """  <h1>Book a vaccination slot</h1>
  <form id="clinic" action="/clinic/vaccinations" method="post">
    <p><label for="pid">Patient ID (two capital letters and four digits)</label><br>
       <input type="text" id="pid" name="pid" required pattern="[A-Z]{2}[0-9]{4}"
              title="Two capital letters followed by four digits, for example AB1234" autocomplete="off"></p>
    <p><label for="age">Age in years</label><br>
       <input type="number" id="age" name="age" required min="1" max="120"></p>
    <p><label for="dose">Dose volume in ml (steps of 0.5)</label><br>
       <input type="number" id="dose" name="dose" min="0.5" max="2" step="0.5" value="0.5"></p>
    <p><label for="mail">Email for the reminder</label><br>
       <input type="email" id="mail" name="mail" required></p>
    <p><label for="note">Note for the nurse (at least 10 characters)</label><br>
       <textarea id="note" name="note" rows="3" cols="40" minlength="10" maxlength="120"></textarea></p>
    <button type="submit">Book slot</button>
  </form>""")

SIGNUP_SCRIPT = """<script>
  const form = document.getElementById('signup');
  const pass = document.getElementById('pw');
  const again = document.getElementById('pw2');
  const hint = document.getElementById('pw2-hint');
  const status = document.getElementById('status');

  function checkMatch() {
    if (again.value !== pass.value) {
      again.setCustomValidity('Passwords do not match.');
    } else {
      again.setCustomValidity('');
    }
    hint.textContent = again.validationMessage;
    again.setAttribute('aria-invalid', again.validity.valid ? 'false' : 'true');
  }
  pass.addEventListener('input', checkMatch);
  again.addEventListener('input', checkMatch);

  form.addEventListener('submit', function (event) {
    event.preventDefault();
    status.textContent = 'Account created for ' + form.elements.user.value + '.';
  });
</script>
"""

SIGNUP = doc("Student portal sign-up", """  <h1>Create your portal account</h1>
  <form id="signup" action="/portal/accounts" method="post">
    <p><label for="user">Username</label><br>
       <input type="text" id="user" name="user" required minlength="4" autocomplete="username"></p>
    <p><label for="pw">Password (at least 8 characters)</label><br>
       <input type="password" id="pw" name="pw" required minlength="8" autocomplete="new-password"></p>
    <p><label for="pw2">Repeat the password</label><br>
       <input type="password" id="pw2" name="pw2" required autocomplete="new-password" aria-describedby="pw2-hint">
       <span id="pw2-hint" role="status"></span></p>
    <button type="submit">Create account</button>
  </form>
  <p id="status" role="status"></p>""", script=SIGNUP_SCRIPT)

TICKET_SCRIPT = """<script>
  const form = document.getElementById('tickets');
  const qty = document.getElementById('qty');
  const total = document.getElementById('total');
  const summary = document.getElementById('summary');
  const PRICE = 150;

  qty.addEventListener('input', function () {
    total.value = qty.valueAsNumber ? (qty.valueAsNumber * PRICE) : 0;
  });

  form.addEventListener('submit', function (event) {
    const bad = [...form.elements].filter(function (el) { return el.willValidate && !el.checkValidity(); });
    if (bad.length === 0) {
      event.preventDefault();
      summary.hidden = true;
      return;
    }
    event.preventDefault();
    const items = bad.map(function (el) {
      const label = el.labels[0].textContent;
      return '<li><a href="#' + el.id + '">' + label + ': ' + el.validationMessage + '</a></li>';
    });
    summary.querySelector('ul').innerHTML = items.join('');
    summary.hidden = false;
    summary.focus();
  });
</script>
"""

TICKETS = doc("Concert tickets", """  <h1>Spring concert tickets</h1>
  <div id="summary" role="alert" tabindex="-1" hidden>
    <h2>Please fix these fields</h2>
    <ul></ul>
  </div>
  <form id="tickets" action="/concert/tickets" method="post" novalidate>
    <p><label for="holder">Name on the ticket</label><br>
       <input type="text" id="holder" name="holder" required></p>
    <p><label for="qty">Number of tickets (1 to 8)</label><br>
       <input type="number" id="qty" name="qty" required min="1" max="8" value="1"></p>
    <p>Total price: Rs <output id="total" name="total" for="qty">150</output></p>
    <button type="submit">Buy tickets</button>
  </form>""", script=TICKET_SCRIPT)

L3 = L(
    "Validating Forms: Constraint Validation and Helpful Error Messages",
    50,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- apply `required`, `minlength`, `maxlength`, `min`, `max`, `step` and `pattern` to describe valid input,
- read the `ValidityState` of a control and use `setCustomValidity` for rules the browser cannot know,
- write error messages that tell users what to do, and connect them to fields for assistive technology,
- explain why client-side validation never replaces server-side validation.

## Two kinds of validation, two different jobs

**Client-side validation** runs in the browser before the form is sent. Its job is *convenience*: it tells people about
a mistake immediately, in the context of the field, without a round trip. **Server-side validation** runs on the server
and is the only one that can be trusted: anyone can switch off scripts, edit the page in the developer tools or
send a hand-made request. A professional form has both: browser checks for speed and usability, server checks for
security and data integrity. In this module we write the first kind.

HTML5 gives you most client-side validation **without any JavaScript**, through *constraint* attributes. When a user
presses submit, the browser checks every enabled control; if any is invalid it blocks the submission, focuses the first
invalid control and shows a message.

## The constraint attributes

| Attribute | Applies to | Rule |
|---|---|---|
| `required` | Most controls | A value must be present (a check box must be ticked, a select must have a non-empty value) |
| `minlength`, `maxlength` | Text, textarea | Minimum and maximum number of characters |
| `min`, `max` | `number`, `range`, date and time types | Lowest and highest allowed value |
| `step` | Same | Allowed increments, counted from `min` (or the default value) |
| `pattern` | Text-like inputs | A regular expression the *whole* value must match |
| `type` | email, url, number... | The value must have the right syntax |

Two details save a lot of confusion. First, `pattern` is anchored automatically: `pattern="[A-Z]{2}[0-9]{4}"`
means the entire value must be two capital letters and four digits, so you do not write `^` and `$`. Second, an *empty*
optional field is always valid: `pattern`, `min` and `type` only check values that exist. Combine them with `required`
when emptiness is also an error. Always add a `title` attribute (or visible helper text) that explains a `pattern`,
because the browser's default message for a pattern mismatch just says "Please match the requested format".

## The constraint validation API

Every control has a `validity` object whose Boolean flags say *why* it is invalid:

| Flag | True when |
|---|---|
| `valueMissing` | `required` and empty |
| `typeMismatch` | Not a valid email address or URL |
| `patternMismatch` | Does not match `pattern` |
| `rangeUnderflow`, `rangeOverflow` | Below `min`, above `max` |
| `stepMismatch` | Not on the `step` grid |
| `tooShort`, `tooLong` | Length rules (browsers set `tooShort` only for edits typed by the user, never for script-set values) |
| `customError` | You called `setCustomValidity` with a non-empty text |
| `valid` | None of the above |

Useful methods: `checkValidity()` (returns true/false and fires an `invalid` event), `reportValidity()` (the same, and shows the
message bubble), `validationMessage` (the message the browser would show) and **`setCustomValidity(text)`**. The last one
marks a control invalid with *your* message, which is how you express rules HTML cannot, such as "the two passwords
must match" or "this username is taken". Calling `setCustomValidity('')` clears it; forgetting that is the classic bug, because the
field then stays invalid forever. A form has the same `checkValidity()`, and `form.elements` lets you loop over its
controls.

## Writing helpful messages

A good message names the field, states the rule and says how to fix it: "Patient ID: use two capital letters followed
by four digits, for example AB1234." Avoid "Invalid input". Show the message next to the field, not only in a pop-up,
and connect it to the control with `aria-describedby` so a screen reader reads it with the field; set
`aria-invalid="true"` while the value is wrong. When errors appear after the user submits, move keyboard focus
to an error summary (or to the first invalid field) and list every problem with a link to its field, so keyboard
and screen-reader users are not left searching. Do not rely on colour alone to mark an invalid field: add text or an icon.

The `novalidate` attribute on the `<form>` switches the browser's own checks off so that your script is in full control of
the messages. Most forms should *not* use it; it is for teams that build a complete custom error summary, as in the third
example below. Also remember that CSS can style states with `:valid`, `:invalid` and the friendlier `:user-invalid`, which only
matches after the user has interacted with the control, so fields are not red before anyone has typed.

## The output element

`<output>` shows a result calculated from other controls (a total price, a character count). Its `for` attribute lists the
ids of the controls it depends on, which assistive technology can announce as a live result. It is not submitted as user
input, but it has a `name` and does take part in the form's `elements` list.

## Step by step: validate the booking form

1. Add `required` to the fields that must be present (patient id, age, email).
2. Add `pattern` with a `title` to the patient id; `min`/`max` to age; `step` to the dose.
3. Open the page, press the button with empty fields: read the first message.
4. In the console, type values and read `validity` for each control.
5. For the sign-up form, add the confirm-password rule with `setCustomValidity` and clear it again when the passwords match.

## Real-world connection

Banks and government portals validate with exactly these tools: a `pattern` for an account number, a `min` of today on
a date, `setCustomValidity` for "new password must differ from the old one", and an error summary at the top
of the page that moves keyboard focus when a payment form is rejected. Accessibility reviews specifically test that error
messages are programmatically associated with their fields.

## Key takeaways

- Use constraint attributes first; add JavaScript only for rules HTML cannot express.
- `validity` explains what is wrong; `setCustomValidity('')` must be called to clear a custom error.
- Messages must say how to fix the problem, sit next to the field and be linked with `aria-describedby`.
- Client-side validation is for usability; the server always validates again.
""",
    code=[
        C(
            "Built-in constraints for a vaccination booking",
            BOOKING,
            "A booking form with a patient ID restricted to the format AB1234, an age between 1 and 120, a dose in steps of 0.5, an email and a note of at least ten characters. The browser blocks submission until the required fields are valid: a wrong ID format, an age of 130 and a dose of 0.7 are each reported with the right reason.",
            "Each failing rule sets a different flag in `validity`. `pattern` carries a `title` so the message can explain the format. The form is valid only when every control is.",
            expect=[
                "!document.getElementById('clinic').checkValidity()",
                "const p = document.getElementById('pid'); return p.validity.valueMissing === true;",
                "const p = document.getElementById('pid'); p.value = 'ab12'; return p.validity.patternMismatch === true && p.title.includes('AB1234');",
                "const p = document.getElementById('pid'); p.value = 'AB1234'; return p.validity.valid === true;",
                "const a = document.getElementById('age'); a.value = '130'; return a.validity.rangeOverflow === true;",
                "const a = document.getElementById('age'); a.value = '0'; return a.validity.rangeUnderflow === true;",
                "const d = document.getElementById('dose'); d.value = '0.7'; return d.validity.stepMismatch === true;",
                "const d = document.getElementById('dose'); d.value = '1.5'; return d.validity.valid === true;",
                """const f = document.getElementById('clinic');
                   f.pid.value = 'AB1234'; f.age.value = '34'; f.mail.value = 'pat@example.com';
                   return f.checkValidity() === true;""",
                "const m = document.getElementById('mail'); m.value = 'pat@'; return m.validity.typeMismatch === true && m.validationMessage.length > 0;",
            ],
            responsive=True,
        ),
        C(
            "A custom rule with setCustomValidity and an accessible message",
            SIGNUP,
            "A sign-up form with username and two password fields. While the second password differs from the first, a message \"Passwords do not match.\" appears next to it, the field is marked invalid and the form cannot be submitted. When they match the message disappears; submitting then shows \"Account created for\" followed by the username.",
            "The script copies `validationMessage` into the element named by `aria-describedby`, so sighted and screen-reader users read the same text. `setCustomValidity('')` clears the error when the passwords match.",
            expect=[
                """const a = document.getElementById('pw'), b = document.getElementById('pw2');
                   a.value = 'sunshine99'; b.value = 'sunshine98'; b.dispatchEvent(new Event('input'));
                   return b.validity.customError === true && b.validationMessage === 'Passwords do not match.' && document.getElementById('pw2-hint').textContent === 'Passwords do not match.';""",
                """const a = document.getElementById('pw'), b = document.getElementById('pw2');
                   a.value = 'sunshine99'; b.value = 'sunshine98'; b.dispatchEvent(new Event('input'));
                   return b.getAttribute('aria-invalid') === 'true' && b.getAttribute('aria-describedby') === 'pw2-hint';""",
                """const a = document.getElementById('pw'), b = document.getElementById('pw2');
                   a.value = 'sunshine99'; b.value = 'sunshine99'; b.dispatchEvent(new Event('input'));
                   return b.validity.customError === false && document.getElementById('pw2-hint').textContent === '' && b.getAttribute('aria-invalid') === 'false';""",
                """const f = document.getElementById('signup');
                   f.user.value = 'asha2027'; f.pw.value = 'sunshine99'; f.pw2.value = 'nope'; f.pw2.dispatchEvent(new Event('input'));
                   f.requestSubmit();
                   return document.getElementById('status').textContent === '';""",
                """const f = document.getElementById('signup');
                   f.user.value = 'asha2027'; f.pw.value = 'sunshine99'; f.pw2.value = 'sunshine99'; f.pw2.dispatchEvent(new Event('input'));
                   f.requestSubmit();
                   return document.getElementById('status').textContent === 'Account created for asha2027.';""",
                "document.getElementById('pw').minLength === 8 && document.getElementById('user').minLength === 4",
            ],
            responsive=True,
        ),
        C(
            "novalidate with an error summary and a live total using output",
            TICKETS,
            "A ticket form for a concert: a name, a quantity (1 to 8) and a total price that updates as the quantity changes (150 per ticket). Pressing Buy with the name empty and ten tickets shows an alert box \"Please fix these fields\" that lists each problem as a link to its field and receives keyboard focus.",
            "`novalidate` turns off the browser's own bubbles so the script can build one summary of every error. The script uses `validationMessage` and `checkValidity()`, so the rules still come from the HTML attributes. `<output>` carries the calculated total.",
            expect=[
                "document.getElementById('tickets').noValidate === true",
                "document.getElementById('summary').hidden === true",
                """const q = document.getElementById('qty'); q.value = '3'; q.dispatchEvent(new Event('input'));
                   return document.getElementById('total').value === '450' && document.getElementById('total').htmlFor.contains('qty');""",
                """const f = document.getElementById('tickets');
                   f.holder.value = ''; f.qty.value = '10'; f.requestSubmit();
                   const s = document.getElementById('summary');
                   return s.hidden === false && s.querySelectorAll('li').length === 2;""",
                """const f = document.getElementById('tickets');
                   f.holder.value = ''; f.qty.value = '10'; f.requestSubmit();
                   return document.activeElement.id === 'summary' && document.querySelector('#summary a').getAttribute('href') === '#holder';""",
                """const f = document.getElementById('tickets');
                   f.holder.value = 'Meera'; f.qty.value = '2'; f.requestSubmit();
                   return document.getElementById('summary').hidden === true;""",
                "document.getElementById('summary').getAttribute('role') === 'alert'",
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Trusting the browser alone: a hand-made request skips every attribute you wrote.
- Calling `setCustomValidity('Some error')` and never clearing it with `setCustomValidity('')`.
- Writing `pattern="^[A-Z]{2}[0-9]{4}$"` and then wondering about the anchors; they are harmless but unnecessary.
- Giving a `pattern` no `title`, so the user only sees "Please match the requested format".
- Marking a field as wrong with red colour only.
- Expecting `minlength` to flag a value you set from a script: `tooShort` applies to what the user types.

## Check your understanding

1. A discount-code field is optional but, if present, must be exactly six capital letters. Which attributes do you use, and should you add `required`?
2. Why does the password-match example call `setCustomValidity('')`?
3. Where would a keyboard user be left after a failed submission if you built an error summary but forgot to move focus to it?
""",
    links=[
        (MDN + "Learn_web_development/Extensions/Forms/Form_validation", "Client-side form validation (MDN Web Docs)"),
        (MDN + "Web/HTML/Guides/Constraint_validation", "Constraint validation (MDN Web Docs)"),
        ("https://web.dev/learn/forms", "Learn Forms (web.dev)"),
    ],
)

# ---------------------------------------------------------------------------------------------------------------
# Practice
# ---------------------------------------------------------------------------------------------------------------

PRACTICE = L(
    "Practice: Forms for a Cafe, a Library Card and a Workshop (Three Levels)",
    60,
    r"""
## How to use this lesson

Save each page in your `module-07` folder, open it, and press **Tab** through it before you look at the solution. Tick
every success criterion honestly: a form that looks right but has a missing `name` or label has not passed.

## Level 1 - Beginner: a cafe feedback form

Build `feedback.html` for a cafe. It needs a heading and a `post` form with: a text box for the customer's name, an
email box, a text area for comments and a submit button. Every control needs a visible, connected label, a `name` and
an `id`.

**Success criteria:** three labels matching three controls; every control has a `name`; email uses `type="email"`; the button
has `type="submit"`; name and comment are `required`.

## Level 2 - Intermediate: a library card application

Build `library-card.html` with two fieldsets. "About you" contains name (required), date of birth (`date`, required,
`max` set to a date in the past) and phone (`tel`, with `inputmode`). "Membership" contains a radio group for the type
(Student, Adult, Senior; Student preselected), a `select` for the home branch with a disabled empty first option
(required) and a check box "Send me newsletter" that is unchecked by default. Add a Submit button and nothing else.

**Success criteria:** two fieldsets with legends; one radio group of three with a single default; the select is required
and invalid until a branch is chosen; the check box is absent from submitted data until ticked.

## Level 3 - Advanced: a workshop sign-up with validation

Build `workshop.html`. The form has a participant id (`pattern` of three letters, a dash and three digits, with a
`title`), an email (required), a number of seats (1 to 4, whole numbers) and a "I agree to the code of conduct" check
box that must be ticked. Show a live total (Rs 500 per seat) in an `<output>`. When the user submits an invalid form
a short message must appear in a `role="alert"` region, naming the first invalid field, and the form must not
reload the page. Use `novalidate` and script for the message, but keep every rule in HTML attributes.

**Success criteria:** the rules are attributes; the output total updates; an invalid submission shows a message
naming the first invalid field; a valid submission does not show the alert.
""",
    code=[
        C(
            "Level 1 solution: cafe feedback form",
            doc("Cafe feedback", """  <h1>Tell us about your visit</h1>
  <form id="feedback" action="/cafe/feedback" method="post">
    <p><label for="name">Your name</label><br>
       <input type="text" id="name" name="name" autocomplete="name" required></p>
    <p><label for="email">Email address</label><br>
       <input type="email" id="email" name="email" autocomplete="email"></p>
    <p><label for="comments">Comments</label><br>
       <textarea id="comments" name="comments" rows="5" cols="40" required></textarea></p>
    <button type="submit">Send feedback</button>
  </form>"""),
            "A heading and a form with a name box, an email box, a comments area and a send button.",
            expect=[
                "document.querySelectorAll('label').length === 3",
                "[...document.querySelectorAll('label')].every(l => l.control)",
                "[...document.querySelectorAll('input, textarea')].every(c => c.name)",
                "document.getElementById('email').type === 'email'",
                "document.querySelector('button').type === 'submit'",
                "document.getElementById('name').required && document.getElementById('comments').required",
                "document.getElementById('feedback').method === 'post'",
            ],
            responsive=True,
        ),
        C(
            "Level 2 solution: library card application",
            doc("Library card application", """  <h1>Apply for a library card</h1>
  <form id="card" action="/library/cards" method="post">
    <fieldset>
      <legend>About you</legend>
      <p><label for="name">Full name</label><br>
         <input type="text" id="name" name="name" autocomplete="name" required></p>
      <p><label for="dob">Date of birth</label><br>
         <input type="date" id="dob" name="dob" max="2020-12-31" autocomplete="bday" required></p>
      <p><label for="phone">Phone</label><br>
         <input type="tel" id="phone" name="phone" autocomplete="tel" inputmode="tel"></p>
    </fieldset>
    <fieldset>
      <legend>Membership</legend>
      <p>
        <label><input type="radio" name="type" value="student" checked> Student</label>
        <label><input type="radio" name="type" value="adult"> Adult</label>
        <label><input type="radio" name="type" value="senior"> Senior</label>
      </p>
      <p><label for="branch">Home branch</label><br>
        <select id="branch" name="branch" required>
          <option value="" selected disabled>Choose a branch...</option>
          <option value="central">Central</option>
          <option value="north">North</option>
          <option value="river">Riverside</option>
        </select></p>
      <p><label><input type="checkbox" name="news" value="yes"> Send me the newsletter</label></p>
    </fieldset>
    <button type="submit">Apply</button>
  </form>"""),
            "Two bordered groups, \"About you\" and \"Membership\", with the controls described, Student preselected, an unticked newsletter box and an Apply button.",
            expect=[
                "document.querySelectorAll('fieldset > legend').length === 2",
                "document.querySelectorAll('input[name=type]').length === 3 && document.forms.card.elements.type.value === 'student'",
                "const b = document.getElementById('branch'); return b.required && b.validity.valueMissing;",
                "const b = document.getElementById('branch'); b.value = 'north'; return b.validity.valid;",
                "!new FormData(document.forms.card).has('news')",
                "document.querySelector('input[name=news]').click(); return new FormData(document.forms.card).get('news') === 'yes';",
                "document.getElementById('dob').type === 'date' && document.getElementById('dob').required && document.getElementById('dob').max < '2027'",
                "document.getElementById('phone').inputMode === 'tel'",
                "[...document.querySelectorAll('#card label')].every(l => l.control)",
            ],
            responsive=True,
        ),
        C(
            "Level 3 solution: workshop sign-up with validation and alert",
            doc("Workshop sign-up", """  <h1>Robotics workshop sign-up</h1>
  <div id="alert" role="alert" tabindex="-1"></div>
  <form id="ws" action="/workshop/signup" method="post" novalidate>
    <p><label for="pid">Participant ID (three letters, a dash, three digits)</label><br>
       <input type="text" id="pid" name="pid" required pattern="[A-Za-z]{3}-[0-9]{3}"
              title="Three letters, a dash and three digits, for example ABC-123"></p>
    <p><label for="mail">Email</label><br>
       <input type="email" id="mail" name="mail" required autocomplete="email"></p>
    <p><label for="seats">Seats (1 to 4)</label><br>
       <input type="number" id="seats" name="seats" min="1" max="4" step="1" value="1" required></p>
    <p>Total: Rs <output id="total" name="total" for="seats">500</output></p>
    <p><label><input type="checkbox" id="agree" name="agree" required> I agree to the code of conduct</label></p>
    <button type="submit">Sign up</button>
  </form>""", script="""<script>
  const form = document.getElementById('ws');
  const alertBox = document.getElementById('alert');
  form.seats.addEventListener('input', function () {
    form.total.value = form.seats.valueAsNumber ? form.seats.valueAsNumber * 500 : 0;
  });
  form.addEventListener('submit', function (event) {
    event.preventDefault();
    const bad = [...form.elements].find(function (el) { return el.willValidate && !el.checkValidity(); });
    if (!bad) { alertBox.textContent = ''; return; }
    const label = bad.labels[0];
    alertBox.textContent = 'Please check: ' + (label ? label.textContent : bad.id) + ' - ' + bad.validationMessage;
    alertBox.focus();
  });
</script>
"""),
            "A sign-up form with a participant id, email, seats and an agreement box. The total shows Rs 500 and doubles when two seats are chosen. Submitting an empty form shows an alert that begins \"Please check: Participant ID\".",
            expect=[
                "document.getElementById('ws').noValidate",
                "const p = document.getElementById('pid'); p.value = 'AB-12'; const bad = p.validity.patternMismatch; p.value = 'abc-123'; return bad && p.validity.valid;",
                "const s = document.getElementById('seats'); s.value = '2'; s.dispatchEvent(new Event('input')); return document.getElementById('total').value === '1000';",
                "const s = document.getElementById('seats'); s.value = '5'; return s.validity.rangeOverflow;",
                "document.getElementById('ws').requestSubmit(); return document.getElementById('alert').textContent.startsWith('Please check: Participant ID');",
                "document.getElementById('alert').getAttribute('role') === 'alert' && document.getElementById('total').htmlFor.contains('seats')",
                """const f = document.getElementById('ws');
                   f.pid.value = 'abc-123'; f.mail.value = 'a@b.co'; f.seats.value = '2'; f.agree.checked = true;
                   f.requestSubmit();
                   return document.getElementById('alert').textContent === '';""",
                """const f = document.getElementById('ws');
                   f.pid.value = 'abc-123'; f.mail.value = 'a@b.co'; f.agree.checked = false;
                   f.requestSubmit();
                   return document.getElementById('alert').textContent.includes('I agree');""",
            ],
            responsive=True,
        ),
    ],
    links=[(MDN + "Web/HTML/Reference/Elements/fieldset", "The fieldset element (MDN Web Docs)")],
)

# ---------------------------------------------------------------------------------------------------------------
# Assessment
# ---------------------------------------------------------------------------------------------------------------

ASSIGNMENT = doc("Parent-teacher meeting booking", """  <h1>Book a parent-teacher meeting</h1>
  <p id="intro">Fields marked required must be completed. We confirm your slot by email.</p>
  <div id="errors" role="alert" tabindex="-1"></div>
  <form id="meeting" action="/school/meetings" method="post" novalidate>
    <input type="hidden" name="term" value="2027-spring">
    <fieldset>
      <legend>Parent details</legend>
      <p><label for="parent">Parent or guardian name</label><br>
         <input type="text" id="parent" name="parent" autocomplete="name" required></p>
      <p><label for="email">Email address</label><br>
         <input type="email" id="email" name="email" autocomplete="email" required aria-describedby="email-help">
         <br><small id="email-help">We send the confirmation here.</small></p>
      <p><label for="phone">Phone (optional)</label><br>
         <input type="tel" id="phone" name="phone" autocomplete="tel" inputmode="tel"></p>
    </fieldset>
    <fieldset>
      <legend>Meeting</legend>
      <p><label for="student">Student roll number (letters and digits, 6 to 8 characters)</label><br>
         <input type="text" id="student" name="student" required pattern="[A-Za-z0-9]{6,8}"
                title="Six to eight letters or digits, for example 27CS0142"></p>
      <p><label for="teacher">Teacher</label><br>
         <select id="teacher" name="teacher" required>
           <option value="" selected disabled>Choose a teacher...</option>
           <optgroup label="Science">
             <option value="rao">Mr Rao (Physics)</option>
             <option value="iyer">Ms Iyer (Chemistry)</option>
           </optgroup>
           <optgroup label="Languages">
             <option value="khan">Ms Khan (English)</option>
           </optgroup>
         </select></p>
      <p><label for="day">Meeting date</label><br>
         <input type="date" id="day" name="day" required min="2027-03-01" max="2027-03-12"></p>
      <p><label for="slot">Start time (every 15 minutes)</label><br>
         <input type="time" id="slot" name="slot" required min="14:00" max="17:00" step="900"></p>
      <p><label for="topic">What would you like to discuss?</label><br>
         <textarea id="topic" name="topic" rows="4" cols="40" maxlength="300"></textarea></p>
    </fieldset>
    <p><label><input type="checkbox" id="consent" name="consent" value="yes" required> I agree that the school may email me about this meeting</label></p>
    <button type="submit">Book meeting</button>
  </form>""", script="""<script>
  const form = document.getElementById('meeting');
  const box = document.getElementById('errors');
  form.addEventListener('submit', function (event) {
    event.preventDefault();
    const bad = [...form.elements].filter(function (el) { return el.willValidate && !el.checkValidity(); });
    if (bad.length === 0) { box.textContent = 'Thank you. Your meeting request has been sent.'; return; }
    box.innerHTML = '<p>Please correct ' + bad.length + ' field(s):</p><ul>' + bad.map(function (el) {
      const l = el.labels[0];
      return '<li><a href="#' + el.id + '">' + (l ? l.textContent : el.name) + '</a></li>';
    }).join('') + '</ul>';
    box.focus();
  });
</script>
""")

ASSESS = L(
    "Module 7 Quiz and Assignment: Forms and Input Controls",
    55,
    r"""
## About this assessment

The quiz checks the vocabulary and the behaviour of forms (what is submitted, which type to choose, how validation
works). The assignment asks you to build a complete, accessible, validated form. Attempt both before reading the
answer key and the reference solution.
""",
    quiz=[
        Q("mcq", "A text box is correctly labelled and filled in, but the server never receives its value. What is the most likely cause?", 1,
          "Only controls that have a `name` (and are not disabled) are submitted. The label and the placeholder play no part in submission.",
          options=["It has no `id`", "It has no `name` attribute", "It has no `placeholder`", "It is inside a `<p>`"]),
        Q("truefalse", "A placeholder is an acceptable replacement for a `<label>` because it tells the user what to type.", False,
          "A placeholder disappears when the user types, often has weak contrast and is not a reliable accessible name. Use a visible label."),
        Q("mcq", "Which `type` is best for an optional phone number field?", 2,
          "`tel` gives a dial-pad keyboard on phones and deliberately does not validate, because phone formats vary by country. `number` would remove leading zeros.",
          options=["number", "text with `pattern` for digits only", "tel", "range"]),
        Q("multi", "Which of these controls are submitted with the form (assuming each has a name and a value)?", [0, 2],
          "`readonly` and `hidden` controls are submitted; `disabled` controls are not; an unchecked check box contributes nothing.",
          options=["A readonly text box", "A disabled text box", "A hidden input", "An unchecked check box"]),
        Q("short", "Which attribute connects a `<label>` to the control with `id=\"email\"`?", "for",
          "`<label for=\"email\">` points at the control's `id`. Wrapping the control inside the label also works."),
        Q("output", "A text input has `pattern=\"[A-Z]{2}[0-9]{2}\"` and the user types `ab12`. Which `validity` flag becomes true? (give the flag name)", "patternMismatch",
          "The value does not match the pattern (lower-case letters), so `validity.patternMismatch` is true."),
        Q("fill", "To mark a control invalid with your own message you call `element.____('Passwords do not match.')`.", "setCustomValidity",
          "`setCustomValidity(text)` sets a custom error; `setCustomValidity('')` clears it."),
        Q("debug", "This form submits when the 'Help' button is clicked, which is not wanted. What is the one-word fix to the button's markup? `<button id=\"help\">Help</button>`", "type=\"button\"",
          "Inside a form, a button without a type is a submit button. Add `type=\"button\"`."),
        Q("truefalse", "If every field passes the browser's own validation, the server can safely skip its own checks.", False,
          "Anyone can send a request without using your page, so the server must validate everything again. Client-side validation is a convenience."),
        Q("mcq", "Which markup best groups three radio buttons for \"Box size\" so that a screen reader announces the group name?", 3,
          "A `fieldset` with a `legend` names the group; the radio buttons share one `name` so only one can be chosen.",
          options=["A `<div>` with a bold paragraph above it", "Three radio buttons with different `name` values", "A `<p>` containing the three radio buttons", "A `<fieldset>` with a `<legend>` and three radio buttons sharing one `name`"]),
    ],
    assignment=A(
        "Build the parent-teacher meeting booking form",
        "A school wants parents to book a ten-minute meeting with a teacher online. Build `meeting.html`: a complete, accessible form that "
        "uses the right controls and validation attributes, and that shows a clear error summary with links to the fields when it "
        "cannot be sent. No data is stored anywhere: a successful submission just thanks the parent.",
        ["Use a complete page with `lang`, `charset`, a `title` and one `h1`; build the form with a `post` `action` and two `fieldset`s with `legend`s (parent details; meeting).",
         "Every control has a visible, connected label and a meaningful `name`; use `type` values `text`, `email`, `tel`, `date`, `time` and a `textarea`; add `autocomplete` tokens for the personal fields.",
         "Provide a teacher `select` with `optgroup`s and a disabled empty first option, and a required roll number with a `pattern` and a `title`.",
         "Constrain the date (`min`/`max`) and the time (`min`, `max`, `step`), and add a required consent check box.",
         "Use `novalidate` and a script that, for an invalid form, lists every invalid field as a link in a `role=\"alert\"` region and moves focus to it; for a valid form it shows a thank-you message and does not reload.",
         "Connect at least one helper text to its field with `aria-describedby`, and include a hidden field for the school term.",
         "The page loads without console errors and does not scroll sideways on a phone."],
        [("Document structure, labels and fieldsets", 20), ("Correct input types, names and autocomplete", 20),
         ("Constraint attributes (required, pattern, min/max/step, select)", 25), ("Error summary and accessibility (alert, focus, aria-describedby)", 25),
         ("Clean code and no console errors", 10)],
        ["Start with the form without script, then add `novalidate` and the script.",
         "Use `form.elements` and `el.willValidate` to find controls that can be invalid.",
         "A date input's `min` and `max` use `YYYY-MM-DD`; a time input's `step` is in seconds (900 = 15 minutes).",
         "Test every rule by typing a wrong value and reading `validity` in the console."],
        C(
            "Assignment reference solution",
            ASSIGNMENT,
            "A two-group form (parent details, meeting). Submitting it empty shows an alert listing the invalid fields as links (parent name, email, roll number, teacher, date, time and consent) and focuses it. A complete, valid form shows \"Thank you. Your meeting request has been sent.\"",
            "The rules are all attributes; the script only gathers the failing controls and builds the summary. The hidden `term` field and the optional phone number are submitted but never block.",
            expect=[
                "document.querySelectorAll('fieldset > legend').length === 2 && document.querySelector('form').noValidate",
                "[...document.querySelectorAll('#meeting label')].every(l => l.control)",
                "[...document.querySelectorAll('#meeting input, #meeting select, #meeting textarea')].every(c => c.name)",
                "document.getElementById('email').getAttribute('aria-describedby') === 'email-help' && !!document.getElementById('email-help')",
                "const s = document.getElementById('student'); s.value = 'ab'; const a = s.validity.patternMismatch; s.value = '27CS0142'; return a && s.validity.valid;",
                "const d = document.getElementById('day'); d.value = '2027-04-01'; const a = d.validity.rangeOverflow; d.value = '2027-03-05'; return a && d.validity.valid;",
                "const t = document.getElementById('slot'); t.value = '14:10'; const a = t.validity.stepMismatch; t.value = '14:15'; return a && t.validity.valid;",
                "const s = document.getElementById('teacher'); return s.validity.valueMissing && document.querySelectorAll('#teacher optgroup').length === 2;",
                "document.querySelector('input[name=term]').type === 'hidden' && new FormData(document.getElementById('meeting')).get('term') === '2027-spring'",
                "document.getElementById('meeting').requestSubmit(); return document.querySelectorAll('#errors li').length === 7 && document.activeElement.id === 'errors';",
                """const f = document.getElementById('meeting');
                   f.parent.value = 'S. Nair'; f.email.value = 'nair@example.com'; f.student.value = '27CS0142'; f.teacher.value = 'iyer';
                   f.day.value = '2027-03-05'; f.slot.value = '15:30'; f.consent.checked = true;
                   f.requestSubmit();
                   return document.getElementById('errors').textContent === 'Thank you. Your meeting request has been sent.';""",
            ],
            responsive=True,
        ),
    ),
)

MODULE = MOD(
    "HTML Forms and Input Controls",
    "Forms, labels and names, the full range of input types and choice controls, and validation with constraint attributes and the Constraint Validation API.",
    [L1, L2, L3], PRACTICE, ASSESS,
)
