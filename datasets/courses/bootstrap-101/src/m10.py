"""BST-101 Module 10: Alerts, Accordions, Carousels and Components."""

from h import A, C, L, MOD, Q, page

BS = "https://getbootstrap.com/docs/5.3/"
MDN = "https://developer.mozilla.org/en-US/docs/"

# One SVG sprite, written once per page and reused with <use>; the icons are plain shapes drawn for this course.
SPRITE = """<svg class="d-none" aria-hidden="true" focusable="false">
    <symbol id="i-ok" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><path d="M7 12.5l3.2 3.2L17 9"/></symbol>
    <symbol id="i-warn" viewBox="0 0 24 24"><path d="M12 3L2 21h20z"/><path d="M12 10v5M12 18v.5"/></symbol>
    <symbol id="i-info" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><path d="M12 11v6M12 7.5v.5"/></symbol>
  </svg>"""
ICON_CSS = ".icon{width:1.25rem;height:1.25rem;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round;flex-shrink:0}"

# ---------------------------------------------------------------------------------------------------------------
L1 = L(
    "Alerts: Contextual Feedback Messages and Dismissible Notices",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- choose the right contextual alert for a success, warning, error or information message,
- build alerts with headings, links and icons that stay readable in light and dark colour modes,
- make an alert dismissible and close it from a button or from JavaScript,
- announce messages that appear after page load to screen reader users without overusing `role="alert"`.

## What an alert is for

Every application has to tell people what just happened: "Payment received", "Your session expires in five minutes",
"This email address is already registered". An **alert** is Bootstrap's component for that kind of in-page feedback.
It is a plain `div` with the class `alert` plus one **contextual modifier** that chooses the colour and therefore the
meaning: `alert-success`, `alert-info`, `alert-warning`, `alert-danger`, `alert-primary`, `alert-secondary`,
`alert-light` and `alert-dark`. Under the hood Bootstrap 5.3 sets three custom properties on the element
(`--bs-alert-color`, `--bs-alert-bg`, `--bs-alert-border-color`) from the theme's *subtle* background and *emphasis*
text colours, so alerts automatically adapt when the page switches to dark mode with `data-bs-theme="dark"`.

| Class | Typical meaning | Example message |
|---|---|---|
| `alert-success` | An action worked | "Your fee payment was received." |
| `alert-info` | Neutral information | "The library opens at 8 a.m. during exams." |
| `alert-warning` | Something needs attention soon | "Two books are due on Friday." |
| `alert-danger` | An error or a blocked action | "Payment failed. Your card was not charged." |
| `alert-primary` / `alert-secondary` | Brand or low-key announcements | "New timetable published." |

Colour alone must never carry the meaning. About one in twelve men has some form of colour-vision deficiency, and
screen readers read no colours at all. Always write the status in words ("Error:", "Success:") or add an icon with a
text alternative, and keep the message itself short and specific.

## Anatomy of a good alert

A fully featured alert combines four ideas:

1. **Heading** - add `alert-heading` to a heading element for a title. Choose the heading level that fits the page
   outline and shrink it visually with a class such as `h5`.
2. **Body text** - one or two sentences. Say what happened and what the reader can do about it.
3. **Links** - give links inside an alert the class `alert-link`. It matches the alert's colour and keeps the link
   distinguishable and contrast-safe; a normal blue link on a green background is hard to read.
4. **Icon** - an inline SVG placed with flex utilities (`d-flex align-items-center`). Mark it `aria-hidden="true"`
   when the text already says what the icon says.

### Accessibility basics

The `role="alert"` attribute turns an element into an **assertive live region**: assistive technology interrupts
whatever it is reading and announces the content immediately. That is right for an error that blocks work, and wrong
for decoration. If every static notice on a page carries `role="alert"`, a screen reader user hears all of them on
every page load. The rule of thumb used in this course:

- Static messages that are part of the page when it loads: no live-region role is necessary; they are read in order.
- Messages **inserted after load** that must interrupt (errors, session timeout): `role="alert"`.
- Messages inserted after load that can wait (saved, copied, filter applied): a container with `aria-live="polite"`
  that exists in the page from the start, into which you insert the alert. A live region has to exist *before* its
  content changes, otherwise the announcement is often missed.

## Dismissible alerts

Add the class `alert-dismissible`, the classes `fade show`, and a close button as the last child:

```html
<div class="alert alert-warning alert-dismissible fade show" role="alert">
  Exam timetable published.
  <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
</div>
```

`alert-dismissible` adds right padding so the text does not run under the button, `fade show` animate the removal and
`data-bs-dismiss="alert"` is all the wiring Bootstrap needs: its JavaScript listens for clicks on any such button, even
on buttons you add later. The `aria-label` is essential because the button contains no text. When the fade ends the
element is **removed from the DOM** (not just hidden), and Bootstrap fires `close.bs.alert` before and `closed.bs.alert`
after. You can also close from code with `bootstrap.Alert.getOrCreateInstance(element).close()`.

Because the element is deleted, a dismissed alert cannot be shown again; create a new one. That is why the later
examples build alerts with a small helper function.

## Step-by-step demonstration

1. Start from the Bootstrap starter template (module 1) and add a `main.container`.
2. Add four alerts, one for each of success, info, warning and danger. Write one honest sentence in each.
3. Turn the warning into a full alert: add an `h2.alert-heading.h5`, a paragraph with an `a.alert-link`, a horizontal
   rule and a closing note.
4. Add the SVG sprite and place an icon in the success alert with `d-flex align-items-center`.
5. Open the page, switch the colour mode in the developer tools (`data-bs-theme="dark"` on `html`) and check that every
   alert stays legible.

## Real-world connection

An online fee-payment page shows a green alert after a successful payment, a red alert with a clear next step after a
failure, and an amber alert when the receipt email could not be sent. Product teams treat these messages as part of
the interface contract: the wording, the colour, the `role` and the dismiss behaviour are decided once and reused through
a helper, exactly like the `showAlert` function at the end of this lesson.

## Key takeaways

- `alert` plus a contextual class gives meaning and colour; add words or icons so colour is never the only signal.
- Use `alert-heading` and `alert-link` inside alerts so text keeps its contrast.
- `role="alert"` interrupts assistive technology: reserve it for urgent, dynamic messages and use a polite live region
  for the rest.
- `alert-dismissible` + `fade show` + `data-bs-dismiss="alert"` removes the alert; `bootstrap.Alert` does the same from code.
""",
    code=[
        C(
            "Contextual alerts with heading, link and icons",
            page(
                "Student portal notices",
                f"""  {SPRITE}
  <main class="container py-4">
    <h1 class="h3 mb-3">Student portal notices</h1>
    <div class="alert alert-success d-flex align-items-center" role="alert">
      <svg class="icon me-2" aria-hidden="true"><use href="#i-ok"/></svg>
      <div><strong>Success:</strong> your Term 2 fee payment was received.</div>
    </div>
    <div class="alert alert-info d-flex align-items-center" role="alert">
      <svg class="icon me-2" aria-hidden="true"><use href="#i-info"/></svg>
      <div><strong>Information:</strong> the library opens at 8 a.m. during exams.</div>
    </div>
    <div class="alert alert-warning" role="alert">
      <h2 class="alert-heading h5">Library books due</h2>
      <p>Two books are due on Friday. <a href="#renew" class="alert-link">Renew them online</a> to avoid a fine.</p>
      <hr>
      <p class="mb-0">Late returns are charged per day.</p>
    </div>
    <div class="alert alert-danger d-flex align-items-center" role="alert">
      <svg class="icon me-2" aria-hidden="true"><use href="#i-warn"/></svg>
      <div><strong>Error:</strong> attendance in Physics is below 75 percent.</div>
    </div>
    <div class="alert alert-primary mb-0">New timetable published for Monday.</div>
  </main>""",
                head=f"<style>{ICON_CSS}</style>",
                bs=True,
            ),
            "Five coloured message boxes: green success and blue information alerts with icons, an amber warning with a heading, a link, a line and a closing sentence, a red error with an icon, and a plain primary notice.",
            "The warning alert shows all the optional parts together. The `alert-link` is bold and takes the alert's own colour, and the two icons come from one hidden SVG sprite reused through `<use>`. Only the alerts that are urgent carry `role=\"alert\"`; the last notice is plain static content.",
            expect=[
                "document.querySelectorAll('.alert').length === 5",
                "document.querySelectorAll('.alert[role=alert]').length === 4",
                "getComputedStyle(document.querySelector('.alert-success')).backgroundColor === 'rgb(209, 231, 221)'",
                "getComputedStyle(document.querySelector('.alert-danger')).backgroundColor === 'rgb(248, 215, 218)'",
                "getComputedStyle(document.querySelector('.alert-link')).fontWeight === '700'",
                "document.querySelector('.alert-warning .alert-heading').tagName === 'H2'",
                "document.querySelectorAll('svg.icon use').length === 3 && [...document.querySelectorAll('svg.icon')].every(s => s.getAttribute('aria-hidden') === 'true')",
                "getComputedStyle(document.querySelector('.alert')).paddingLeft === '16px'",
                "getComputedStyle(document.querySelector('.alert-success')).display === 'flex'",
            ],
            responsive=True,
        ),
        C(
            "Dismissible alerts closed by a button and by JavaScript",
            page(
                "Dismissible alerts",
                """  <main class="container py-4">
    <h1 class="h3 mb-3">Notices</h1>
    <div id="notices" aria-live="polite">
      <div id="exam-alert" class="alert alert-warning alert-dismissible fade show" role="alert">
        <strong>Exam timetable published.</strong> Check your hall ticket.
        <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
      </div>
    </div>
    <div class="d-flex flex-wrap gap-2">
      <button id="add" type="button" class="btn btn-primary">Add notice</button>
      <button id="close-first" type="button" class="btn btn-outline-secondary">Close first notice with JavaScript</button>
    </div>
    <p id="count" class="mt-3 mb-0" role="status">Open notices: 1</p>
  </main>""",
                bs=True,
                script=r"""<script>
  const box = document.getElementById('notices');
  const count = document.getElementById('count');
  let number = 1;
  function refresh() {
    count.textContent = 'Open notices: ' + box.querySelectorAll('.alert').length;
  }
  box.addEventListener('closed.bs.alert', refresh);
  document.getElementById('add').addEventListener('click', () => {
    number += 1;
    const notice = document.createElement('div');
    notice.className = 'alert alert-info alert-dismissible fade show';
    notice.innerHTML = '<span>Notice number ' + number + '</span>' +
      '<button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>';
    box.append(notice);
    refresh();
  });
  document.getElementById('close-first').addEventListener('click', () => {
    const first = box.querySelector('.alert');
    if (first) bootstrap.Alert.getOrCreateInstance(first).close();
  });
</script>
""",
            ),
            "One amber alert with a small cross. Clicking the cross fades the alert away and the line below changes to \"Open notices: 0\". \"Add notice\" appends a blue dismissible notice and increases the count; \"Close first notice with JavaScript\" removes the oldest one without touching its button.",
            "The wiring is a single attribute, `data-bs-dismiss=\"alert\"`. Bootstrap listens on the whole document, so buttons in notices created later also work. The `closed.bs.alert` event bubbles up to `#notices`, which is where the counter is refreshed. The container has `aria-live=\"polite\"` from the start so inserted notices can be announced.",
            expect=[
                "const w = ms => new Promise(r => setTimeout(r, ms)); document.querySelector('#exam-alert .btn-close').click(); await w(700); return document.getElementById('exam-alert') === null && document.getElementById('count').textContent === 'Open notices: 0';",
                "const w = ms => new Promise(r => setTimeout(r, ms)); document.getElementById('add').click(); document.getElementById('add').click(); await w(100); return document.querySelectorAll('#notices .alert').length === 2 && document.getElementById('count').textContent === 'Open notices: 2';",
                "const w = ms => new Promise(r => setTimeout(r, ms)); document.getElementById('close-first').click(); await w(700); return document.querySelectorAll('#notices .alert').length === 1 && document.getElementById('count').textContent === 'Open notices: 1';",
                "const w = ms => new Promise(r => setTimeout(r, ms)); document.querySelector('#notices .btn-close').click(); await w(700); return document.querySelectorAll('#notices .alert').length === 0;",
                "document.getElementById('notices').getAttribute('aria-live') === 'polite' && document.getElementById('count').getAttribute('role') === 'status'",
            ],
            responsive=True,
        ),
        C(
            "A reusable showAlert helper with automatic dismissal",
            page(
                "Save profile feedback",
                """  <main class="container py-4" style="max-width: 36rem">
    <h1 class="h3 mb-3">Edit profile</h1>
    <div id="alerts" aria-live="polite" class="mb-3"></div>
    <form id="profile" novalidate>
      <label for="name" class="form-label">Display name</label>
      <input id="name" class="form-control mb-3" autocomplete="name">
      <button class="btn btn-primary" type="submit">Save profile</button>
    </form>
  </main>""",
                bs=True,
                script=r"""<script>
  const holder = document.getElementById('alerts');
  function showAlert(message, type, timeout) {
    const el = document.createElement('div');
    el.className = 'alert alert-' + type + ' alert-dismissible fade show';
    const text = document.createElement('span');
    text.textContent = message;              // textContent: never inject user text as HTML
    const close = document.createElement('button');
    close.type = 'button';
    close.className = 'btn-close';
    close.dataset.bsDismiss = 'alert';
    close.setAttribute('aria-label', 'Close');
    el.append(text, close);
    holder.append(el);
    [...holder.children].slice(0, -3).forEach((old) => old.remove());   // keep at most three
    if (timeout) {
      setTimeout(() => {
        if (el.isConnected) bootstrap.Alert.getOrCreateInstance(el).close();
      }, timeout);
    }
  }
  document.getElementById('profile').addEventListener('submit', (event) => {
    event.preventDefault();
    const name = document.getElementById('name').value.trim();
    if (!name) {
      showAlert('Error: please enter a display name.', 'danger');
    } else {
      showAlert('Success: profile saved for ' + name + '.', 'success', 1200);
    }
  });
</script>
""",
            ),
            "A small form with one field. Saving an empty form shows a red error alert that stays until it is closed. Saving with a name shows a green \"profile saved\" alert that closes itself after about a second. Pressing Save many times never shows more than three alerts.",
            "`showAlert` builds the alert with DOM methods and `textContent`, so a name such as `<b>x</b>` would be displayed literally instead of being parsed as HTML. The oldest alerts are removed directly to cap the stack, and the timer uses the Bootstrap API so the normal fade-out and `closed.bs.alert` event still happen.",
            expect=[
                "document.getElementById('profile').requestSubmit(); return document.querySelector('#alerts .alert-danger') !== null && document.querySelector('#alerts .alert-danger').textContent.startsWith('Error:');",
                "const w = ms => new Promise(r => setTimeout(r, ms)); document.querySelector('#alerts .btn-close').click(); await w(600); return document.querySelectorAll('#alerts .alert').length === 0;",
                "document.getElementById('name').value = '<b>Meera</b>'; for (let i = 0; i < 5; i++) document.getElementById('profile').requestSubmit(); const n = document.querySelectorAll('#alerts .alert').length; return n === 3 && document.querySelector('#alerts .alert-success span').textContent.includes('<b>Meera</b>') && document.querySelector('#alerts b') === null;",
                "const w = ms => new Promise(r => setTimeout(r, ms)); await w(2000); return document.querySelectorAll('#alerts .alert').length === 0;",
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Putting `role="alert"` on every static notice, which makes screen readers announce all of them at once.
- Using a plain `<a>` inside an alert instead of `alert-link`, which can fail colour contrast on the tinted background.
- Forgetting `aria-label` on the close button, so assistive technology announces an unnamed "button".
- Inserting an alert into a container that is itself created at the same moment: the live region must exist first.
- Trying to re-open a dismissed alert. It was removed from the DOM; create a new one.
- Building alert HTML from user input with `innerHTML`, which allows script injection. Use `textContent`.

## Check your understanding

1. Which class would you add to an alert so that its text does not run under the close button?
2. A save succeeds in the background while the user is typing in another field. Should the message use `role="alert"` or a polite live region? Why?
3. What is the difference between `close.bs.alert` and `closed.bs.alert`, and which one can you cancel?
""",
    links=[(BS + "components/alerts/", "Alerts (Bootstrap 5.3 documentation)"),
           (MDN + "Web/Accessibility/ARIA/Reference/Roles/alert_role", "ARIA: alert role (MDN Web Docs)")],
)

# ---------------------------------------------------------------------------------------------------------------
L2 = L(
    "Collapse and Accordion: Progressive Disclosure of Content",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- show and hide a block of content with the collapse plugin using only data attributes,
- build an accordion in which one panel stays open, or several panels can be open together,
- keep `aria-expanded`, `aria-controls` and focus handling correct,
- control collapse panels from JavaScript and react to their events.

## Progressive disclosure

Long pages overwhelm people. **Progressive disclosure** shows the essentials first and lets the reader open the details
on demand: an FAQ, a filter panel, the "advanced options" of a form, a mobile menu. Bootstrap offers two building
blocks for it. **Collapse** is the low-level plugin: any element can be shown or hidden by a trigger. **Accordion** is a
styled component built on collapse in which the panels sit in one bordered group.

## The collapse plugin

A collapse needs a **trigger** and a **target**:

```html
<button class="btn btn-primary" type="button" data-bs-toggle="collapse"
        data-bs-target="#details" aria-expanded="false" aria-controls="details">Show details</button>
<div class="collapse" id="details">...</div>
```

- `data-bs-toggle="collapse"` makes the button a trigger and `data-bs-target` is a CSS selector for what it controls.
  On a link you can use `href="#details"` instead.
- The target has the class `collapse`. Adding `show` makes it open from the start.
- `aria-expanded` tells assistive technology the current state, and `aria-controls` names the controlled element.
  Bootstrap **updates `aria-expanded` for you** when the panel opens or closes, but you must write the correct initial value.

While a panel animates, Bootstrap swaps `collapse` for `collapsing` and animates the height, then restores
`collapse show` (open) or `collapse` (closed). This takes about 350 ms. A trigger can control **several targets** when
the selector matches more than one element (`data-bs-target=".multi"`), and several triggers can control one target.

`display: none` is how a closed collapse hides its content, so anything inside is removed from the accessibility tree
and from the tab order. That is the behaviour you want for hidden details, and the reason you should not use collapse to
hide content that must stay readable.

Horizontal collapses are available with `collapse-horizontal` (give the child an explicit width). Respect users who ask
for less motion: Bootstrap removes the transition automatically when the operating system reports
`prefers-reduced-motion: reduce`.

## The accordion

An accordion is a stack of **items**. Each item has a header holding a button and a collapse panel holding the body:

```html
<div class="accordion" id="faq">
  <div class="accordion-item">
    <h2 class="accordion-header">
      <button class="accordion-button" type="button" data-bs-toggle="collapse"
              data-bs-target="#q1" aria-expanded="true" aria-controls="q1">Question one</button>
    </h2>
    <div id="q1" class="accordion-collapse collapse show" data-bs-parent="#faq">
      <div class="accordion-body">Answer.</div>
    </div>
  </div>
</div>
```

Three details matter:

1. **The heading is real.** The `h2` (or the heading level that fits your page) lets screen reader users jump between
   questions with their heading shortcuts. The button inside it is the interactive part.
2. **`data-bs-parent`** points at the accordion container. It is what makes the accordion *exclusive*: opening one panel
   closes the others in the same parent. Remove it and every panel works independently ("always open").
3. **State classes.** A closed button carries the class `collapsed`, an open panel carries `show`. Both are managed by
   Bootstrap, but you write the initial pair consistently: an open item has no `collapsed` on its button and `show` on
   its panel, a closed item the opposite.

Add `accordion-flush` to the container to remove the outer border and rounded corners so the accordion fits inside a card
or a full-width section. In 5.3 the accordion also follows the colour mode; the arrow icon is a CSS variable you can restyle.

### Which one to use

| Need | Use |
|---|---|
| A group of related questions or sections, only one visible at a time | Accordion with `data-bs-parent` |
| A group where people compare several sections | Accordion without `data-bs-parent` |
| One "show more" area, a filter panel, a mobile menu | Collapse |
| Content that must be found by search on the page or printed | Avoid hiding it at all |

## Controlling collapse from JavaScript

`bootstrap.Collapse.getOrCreateInstance(element, { toggle: false })` returns the plugin instance. Pass `toggle: false`
or the constructor will toggle the element immediately. Then call `show()`, `hide()` or `toggle()`. The events are
`show.bs.collapse`, `shown.bs.collapse`, `hide.bs.collapse` and `hidden.bs.collapse`; the "-ing" events fire at the start
and can be cancelled with `preventDefault()`, the "-ed" events fire when the animation has finished. An "Expand all /
Collapse all" pair of buttons, for example, loops over the panels and calls `show()` or `hide()` on each instance.

## Step-by-step demonstration

1. Write a button with `data-bs-toggle="collapse"` and a `div.collapse` with a matching `id`. Click it and watch
   `aria-expanded` change in the developer tools.
2. Duplicate the panel and give both the class `multi`; change the target to `.multi` so one button toggles both.
3. Build a three-item accordion. Open the second item and notice the first closes because of `data-bs-parent`.
4. Remove `data-bs-parent` from the three panels and confirm that they can now stay open together.
5. Add "Expand all" and "Collapse all" buttons using `Collapse.getOrCreateInstance`.

## Real-world connection

A clinic website uses an accordion for "Before your appointment": what to bring, how to prepare, parking, payment.
Patients usually need one answer, so the exclusive accordion keeps the page short. The billing page of the same site
uses an always-open accordion for invoice details, because accountants compare several invoices side by side.

## Key takeaways

- Collapse = trigger (`data-bs-toggle="collapse"`, `data-bs-target`) + target (`.collapse`); Bootstrap maintains `aria-expanded`.
- Accordion = collapse panels inside `.accordion-item`s; `data-bs-parent` makes it exclusive; `accordion-flush` removes the frame.
- Headings inside accordion headers give a navigable structure; closed content is not focusable.
- `Collapse.getOrCreateInstance(el, {toggle:false})` plus the `show/shown/hide/hidden` events give full control.
""",
    code=[
        C(
            "A collapse panel with several targets",
            page(
                "Collapse basics",
                """  <main class="container py-4">
    <h1 class="h3 mb-3">Admissions help</h1>
    <p class="d-flex flex-wrap gap-2">
      <button id="one" class="btn btn-primary" type="button" data-bs-toggle="collapse"
              data-bs-target="#docs" aria-expanded="false" aria-controls="docs">Documents needed</button>
      <button id="both" class="btn btn-outline-primary" type="button" data-bs-toggle="collapse"
              data-bs-target=".multi" aria-expanded="false" aria-controls="docs fees">Show documents and fees</button>
    </p>
    <div class="collapse multi" id="docs">
      <div class="card card-body mb-3">Transfer certificate, previous marksheet, two passport photographs and an address proof.</div>
    </div>
    <div class="collapse multi" id="fees">
      <div class="card card-body">Admission fee is paid once. Tuition is paid per term in three instalments.</div>
    </div>
  </main>""",
                bs=True,
            ),
            "Two buttons and no visible panels. \"Documents needed\" opens the first card with the document list; pressing it again closes it. \"Show documents and fees\" toggles both cards at once.",
            "The first button targets one id, the second a class that both panels share. After each click Bootstrap changes `aria-expanded` on the clicked button and animates the height for about 350 ms before the panel reaches its final `collapse show` state.",
            expect=[
                "getComputedStyle(document.getElementById('docs')).display === 'none' && getComputedStyle(document.getElementById('fees')).display === 'none'",
                "const w = ms => new Promise(r => setTimeout(r, ms)); document.getElementById('one').click(); await w(700); return document.getElementById('docs').classList.contains('show') && document.getElementById('one').getAttribute('aria-expanded') === 'true' && !document.getElementById('fees').classList.contains('show');",
                "const w = ms => new Promise(r => setTimeout(r, ms)); document.getElementById('one').click(); await w(700); return !document.getElementById('docs').classList.contains('show') && document.getElementById('one').getAttribute('aria-expanded') === 'false';",
                "const w = ms => new Promise(r => setTimeout(r, ms)); document.getElementById('both').click(); await w(700); return document.getElementById('docs').classList.contains('show') && document.getElementById('fees').classList.contains('show') && getComputedStyle(document.getElementById('fees')).display === 'block';",
            ],
            responsive=True,
        ),
        C(
            "An exclusive FAQ accordion for a clinic",
            page(
                "Before your appointment",
                """  <main class="container py-4" style="max-width: 44rem">
    <h1 class="h3 mb-3">Before your appointment</h1>
    <div class="accordion" id="faq">
      <div class="accordion-item">
        <h2 class="accordion-header">
          <button class="accordion-button" type="button" data-bs-toggle="collapse" data-bs-target="#q-bring"
                  aria-expanded="true" aria-controls="q-bring">What should I bring?</button>
        </h2>
        <div id="q-bring" class="accordion-collapse collapse show" data-bs-parent="#faq">
          <div class="accordion-body">Your appointment card, a photo ID and any earlier reports or prescriptions.</div>
        </div>
      </div>
      <div class="accordion-item">
        <h2 class="accordion-header">
          <button class="accordion-button collapsed" type="button" data-bs-toggle="collapse" data-bs-target="#q-fast"
                  aria-expanded="false" aria-controls="q-fast">Do I need to fast?</button>
        </h2>
        <div id="q-fast" class="accordion-collapse collapse" data-bs-parent="#faq">
          <div class="accordion-body">Only for blood sugar and lipid tests: no food for eight hours, water is fine.</div>
        </div>
      </div>
      <div class="accordion-item">
        <h2 class="accordion-header">
          <button class="accordion-button collapsed" type="button" data-bs-toggle="collapse" data-bs-target="#q-park"
                  aria-expanded="false" aria-controls="q-park">Where can I park?</button>
        </h2>
        <div id="q-park" class="accordion-collapse collapse" data-bs-parent="#faq">
          <div class="accordion-body">The visitor car park is behind the east gate and is free for the first two hours.</div>
        </div>
      </div>
    </div>
  </main>""",
                bs=True,
            ),
            "A bordered stack of three questions. The first answer is open. Clicking \"Do I need to fast?\" opens its answer and closes the first one, so exactly one answer is visible at any moment.",
            "`data-bs-parent=\"#faq\"` is what makes the group exclusive. Each header is a real `h2`, so screen reader users can jump from question to question. The button's `collapsed` class and the panel's `show` class are written consistently for the initial state.",
            expect=[
                "document.querySelectorAll('.accordion-collapse.show').length === 1 && document.querySelectorAll('h2.accordion-header').length === 3",
                "const w = ms => new Promise(r => setTimeout(r, ms)); document.querySelector('[data-bs-target=\"#q-fast\"]').click(); await w(800); return document.getElementById('q-fast').classList.contains('show') && !document.getElementById('q-bring').classList.contains('show') && document.querySelectorAll('.accordion-collapse.show').length === 1;",
                "document.querySelector('[data-bs-target=\"#q-fast\"]').getAttribute('aria-expanded') === 'true' && document.querySelector('[data-bs-target=\"#q-bring\"]').getAttribute('aria-expanded') === 'false' && document.querySelector('[data-bs-target=\"#q-bring\"]').classList.contains('collapsed')",
                "const w = ms => new Promise(r => setTimeout(r, ms)); document.querySelector('[data-bs-target=\"#q-park\"]').click(); await w(800); return getComputedStyle(document.getElementById('q-fast')).display === 'none' && getComputedStyle(document.getElementById('q-park')).display === 'block';",
            ],
            responsive=True,
        ),
        C(
            "Flush accordion with Expand all and Collapse all",
            page(
                "Invoice details",
                """  <main class="container py-4" style="max-width: 44rem">
    <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
      <h1 class="h3 mb-0">Invoices</h1>
      <div class="btn-group" role="group" aria-label="Expand or collapse every invoice">
        <button id="expand" type="button" class="btn btn-outline-primary btn-sm">Expand all</button>
        <button id="collapse" type="button" class="btn btn-outline-primary btn-sm">Collapse all</button>
      </div>
    </div>
    <div class="card">
      <div class="accordion accordion-flush" id="invoices">
        <div class="accordion-item">
          <h2 class="accordion-header"><button class="accordion-button collapsed" type="button" data-bs-toggle="collapse" data-bs-target="#inv-1" aria-expanded="false" aria-controls="inv-1">Invoice 1041 - Term 1 fees</button></h2>
          <div id="inv-1" class="accordion-collapse collapse"><div class="accordion-body">Tuition 18,000. Transport 3,000. Paid on 4 June.</div></div>
        </div>
        <div class="accordion-item">
          <h2 class="accordion-header"><button class="accordion-button collapsed" type="button" data-bs-toggle="collapse" data-bs-target="#inv-2" aria-expanded="false" aria-controls="inv-2">Invoice 1087 - Term 2 fees</button></h2>
          <div id="inv-2" class="accordion-collapse collapse"><div class="accordion-body">Tuition 18,000. Laboratory 1,500. Due on 2 October.</div></div>
        </div>
        <div class="accordion-item">
          <h2 class="accordion-header"><button class="accordion-button collapsed" type="button" data-bs-toggle="collapse" data-bs-target="#inv-3" aria-expanded="false" aria-controls="inv-3">Invoice 1123 - Exam fees</button></h2>
          <div id="inv-3" class="accordion-collapse collapse"><div class="accordion-body">Board examination fee 2,400. Due on 15 January.</div></div>
        </div>
      </div>
    </div>
    <p id="status" class="mt-3 text-body-secondary" role="status">Open invoices: 0</p>
  </main>""",
                bs=True,
                script=r"""<script>
  const panels = [...document.querySelectorAll('#invoices .accordion-collapse')];
  const status = document.getElementById('status');
  function refresh() {
    status.textContent = 'Open invoices: ' + panels.filter((p) => p.classList.contains('show')).length;
  }
  panels.forEach((p) => {
    p.addEventListener('shown.bs.collapse', refresh);
    p.addEventListener('hidden.bs.collapse', refresh);
  });
  const instance = (p) => bootstrap.Collapse.getOrCreateInstance(p, { toggle: false });
  document.getElementById('expand').addEventListener('click', () => panels.forEach((p) => instance(p).show()));
  document.getElementById('collapse').addEventListener('click', () => panels.forEach((p) => instance(p).hide()));
</script>
""",
            ),
            "A card containing a frameless list of three invoices and two small buttons above it. \"Expand all\" opens all three panels and the line below reports \"Open invoices: 3\"; \"Collapse all\" closes them and the line returns to 0. Opening one invoice by hand leaves the others untouched.",
            "No `data-bs-parent` is used, so the panels are independent. `accordion-flush` removes the outer frame so the accordion sits cleanly inside the card. `getOrCreateInstance(p, { toggle: false })` gives a controller for each panel without triggering an immediate toggle, and the `shown` and `hidden` events keep the status line accurate after the animation finishes.",
            expect=[
                "document.getElementById('invoices').classList.contains('accordion-flush') && document.querySelectorAll('#invoices .accordion-collapse[data-bs-parent]').length === 0",
                "const w = ms => new Promise(r => setTimeout(r, ms)); document.getElementById('expand').click(); await w(900); return document.querySelectorAll('#invoices .accordion-collapse.show').length === 3 && document.getElementById('status').textContent === 'Open invoices: 3';",
                "const w = ms => new Promise(r => setTimeout(r, ms)); document.getElementById('collapse').click(); await w(900); return document.querySelectorAll('#invoices .accordion-collapse.show').length === 0 && document.getElementById('status').textContent === 'Open invoices: 0';",
                "const w = ms => new Promise(r => setTimeout(r, ms)); document.querySelector('[data-bs-target=\"#inv-1\"]').click(); document.querySelector('[data-bs-target=\"#inv-3\"]').click(); await w(900); return document.querySelectorAll('#invoices .accordion-collapse.show').length === 2 && document.getElementById('status').textContent === 'Open invoices: 2';",
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Writing `aria-expanded="true"` on a button whose panel does not have `show` (or the reverse). Screen readers then announce the wrong state until the first click.
- Forgetting `data-bs-parent` and wondering why the accordion is not exclusive, or keeping it when comparison is needed.
- Putting the `data-bs-parent` selector on a container that is not an ancestor of the panels, so it silently does nothing.
- Hiding important content (prices, deadlines, legal notes) inside collapsed panels where people will not look.
- Calling `new bootstrap.Collapse(el)` without `{ toggle: false }` and finding that the panel toggled by itself.

## Check your understanding

1. Which attribute makes an accordion close the other panels when one opens, and where must it point?
2. Why is it a problem to put the button of an accordion item directly in a `div` instead of a heading?
3. A user presses "Expand all" twice quickly. What does Bootstrap do with the second call, and how could you confirm it from the events?
""",
    links=[(BS + "components/accordion/", "Accordion (Bootstrap 5.3 documentation)"),
           (BS + "components/collapse/", "Collapse (Bootstrap 5.3 documentation)"),
           (MDN + "Web/Accessibility/ARIA/Reference/Attributes/aria-expanded", "aria-expanded (MDN Web Docs)")],
)
