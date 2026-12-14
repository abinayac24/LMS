from h import C, L, M, Q, S, links

L1 = L("The Browser DOM: Querying, Creating and Updating Elements", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- explain how a browser parses HTML into a live tree of nodes called the **Document Object Model (DOM)**,
- select elements safely with `document.querySelector` and `document.querySelectorAll`,
- update text (`textContent`), attributes, classes (`classList`), and build new elements with `document.createElement`,
- prevent Cross-Site Scripting (XSS) vulnerabilities by preferring `textContent` over `innerHTML` for user input.

## Navigating and updating the DOM

When a browser loads an HTML page, it builds an in-memory tree where every tag, attribute, and text node is a JavaScript object under `document`.

| Task | Modern DOM API | Notes |
|---|---|---|
| Find first match | `document.querySelector(".card")` | Returns `Element` or `null` |
| Find all matches | `document.querySelectorAll("li.item")` | Returns a static `NodeList` (use `for...of` or `[...list]`) |
| Safe text update | `el.textContent = userInput` | Never parses HTML tags — safe against XSS! |
| Toggle CSS class | `el.classList.toggle("active")` | Also `.add()`, `.remove()`, `.contains()` |
| Create & attach node | `const li = document.createElement("li"); parent.append(li);` | `append()` accepts multiple nodes or strings |

## Why `textContent` beats `innerHTML` for untrusted data

Setting `el.innerHTML = name` when `name` is `"<img src=x onerror=alert(1)>"` executes arbitrary JavaScript in your user's browser! Always construct elements with `document.createElement(...)` and set text via `.textContent`.

## Real-world application and common mistakes

Interactive tables, form validators, and dynamic task boards construct DOM elements cleanly using `document.createElement` and `DocumentFragment` so updates stay fast and immune to injection attacks.

- Running `document.querySelector(...)` in `<head>` before the `<body>` HTML has loaded (put `<script defer src="app.js">` in `<head>`, or wrap initialization in `DOMContentLoaded`).
- Calling `.map()` directly on `querySelectorAll(...)` (`NodeList` is iterable with `for...of`, not a full `Array`; spread `[...nodes].map(...)` first).
- Mutating layout properties (`offsetWidth`) inside a loop right after writing styles (`style.width = ...`), triggering expensive repeated browser layout reflows.
""", code=[
    C("Browser DOM: rendering a safe task list", r"""
// Attach with <script defer src="app.js"></script>
const list = document.querySelector("#todo-list");
const tasks = ["Read MDN DOM docs", "<script>alert('xss')</script>"];

const fragment = document.createDocumentFragment();
for (const title of tasks) {
  const li = document.createElement("li");
  li.className = "todo-item";
  li.textContent = title; // Safely escaped as plain text!
  fragment.append(li);
}
list.replaceChildren(fragment);
""", None, r"""
- `DocumentFragment` batches DOM insertions into a single reflow/repaint.
- `li.textContent = title` renders the `<script>` string literally as harmless text instead of executing it.
""", norun="Browser DOM API (`document`); verified visually in browser DevTools, not Node CLI."),
], links=links("dom", "console"))

L2 = L("Browser Events, Delegation and Web Storage (`localStorage`)", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- attach and remove event listeners using `addEventListener` and inspect `event.target` vs `event.currentTarget`,
- prevent default form submissions (`event.preventDefault()`) and use **event delegation** for dynamic lists,
- persist and restore JSON application state in `localStorage` safely.

## Event bubbling and delegation

When you click a `<button>` inside a `<li>` inside a `<ul>`, the click event **bubbles** upward from the button to `<li>`, `<ul>`, `<body>`, and `document`. Instead of attaching 500 separate listeners to 500 `<li>` buttons (and re-attaching whenever items are added), attach **one** listener on the parent `<ul>`:

```js
list.addEventListener("click", (event) => {
  const btn = event.target.closest("button[data-action='delete']");
  if (!btn) return;
  const item = btn.closest("li");
  // delete item by item.dataset.id
});
```

`event.target.closest(...)` handles clicks on icons or spans nested inside the button cleanly!

## Persisting state with `localStorage`

`window.localStorage` stores string key-value pairs per origin across page reloads. Always wrap `JSON.parse(localStorage.getItem(key))` in `try/catch` (users or extensions can corrupt stored values) and handle missing keys (`?? []`).

## Real-world application and common mistakes

Interactive dashboards, shopping carts, and theme toggles combine event delegation with `localStorage` persistence. Always remember `event.preventDefault()` on `<form>` `"submit"` handlers so the browser doesn't reload the whole page and wipe in-memory state. Also keep in mind that `localStorage` is synchronous, scoped per origin (protocol + host + port), and limited to roughly 5 MB of UTF-16 text — wrap `setItem` in `try/catch` to handle `QuotaExceededError` gracefully and never store secret auth tokens in `localStorage` where XSS could read them. Prefer `sessionStorage` when state should automatically clear once the browser tab closes.
""", code=[
    C("Browser event delegation and localStorage state helper", r"""
// Browser-side event delegation + storage wrapper
const STORAGE_KEY = "notes.v1";

function loadNotes(storage = window.localStorage) {
  try {
    const raw = storage.getItem(STORAGE_KEY);
    return raw ? JSON.parse(raw) : [];
  } catch {
    return [];
  }
}

function saveNotes(notes, storage = window.localStorage) {
  storage.setItem(STORAGE_KEY, JSON.stringify(notes));
}

// In browser:
// document.querySelector("#note-form").addEventListener("submit", (e) => {
//   e.preventDefault();
//   ...
// });
""", None, r"""
- Injecting `storage = window.localStorage` as a default parameter makes `loadNotes` and `saveNotes` testable in Node with an in-memory mock!
""", norun="Browser DOM & localStorage snippet; pure storage logic tested below in Node."),
    C("Testable state + storage helper running in Node", r"""
function createMemoryStorage() {
  const store = new Map();
  return {
    getItem: (k) => (store.has(k) ? store.get(k) : null),
    setItem: (k, v) => store.set(k, String(v)),
    removeItem: (k) => store.delete(k),
  };
}

function createNotesStore(storage, key = "notes.v1") {
  function read() {
    try {
      const raw = storage.getItem(key);
      return raw ? JSON.parse(raw) : [];
    } catch {
      return [];
    }
  }
  function write(list) { storage.setItem(key, JSON.stringify(list)); }
  return {
    list: () => read(),
    add(text) {
      const next = [...read(), { id: read().length + 1, text, done: false }];
      write(next);
      return next;
    },
    toggle(id) {
      const next = read().map((n) => (n.id === id ? { ...n, done: !n.done } : n));
      write(next);
      return next;
    },
  };
}

const mem = createMemoryStorage();
const notes = createNotesStore(mem);
notes.add("Study DOM delegation");
notes.add("Test localStorage JSON");
notes.toggle(1);
console.log("Stored JSON:", mem.getItem("notes.v1"));
""", r"""
Stored JSON: [{"id":1,"text":"Study DOM delegation","done":true},{"id":2,"text":"Test localStorage JSON","done":false}]
""", r"""
- Injecting a `Storage`-compatible interface lets browser persistence logic run and pass automated tests in Node.js with zero browser needed.
"""),
], links=links("listener", "localstorage", "dom"))

PRACTICE = L("Practice: DOM, Events and Storage", 55, r"""
## Learning objectives

By the end of this practice lesson you will be able to:

- decouple browser state & persistence logic from DOM rendering so business logic stays unit-testable,
- build safe HTML escaping / DOM rendering patterns and event delegation handlers,
- diagnose `innerHTML` XSS risks and missing `event.preventDefault()` form bugs.

## Exercise 1 (beginner): Safe HTML attribute & text escaping

Write a pure `escapeHtml(str)` helper escaping `&`, `<`, `>`, `"`, and `'` for contexts where HTML strings must be generated safely.

## Exercise 2 (intermediate): Delegated filterable list controller

Build a `createFilterController(initialItems)` pure model supporting `add(label)`, `setQuery(q)`, and `visible()` (case-insensitive filter).

## Exercise 3 (intermediate): Resilient `Storage` wrapper

Write `readJsonStorage(storage, key, fallback)` that handles `null`, corrupted JSON, and `QuotaExceededError` safely.

## Exercise 4 (debugging): Disappearing form state

```js
form.addEventListener("submit", () => {
  addItem(input.value); // BUG: page refreshes immediately!
});
```

Without `event.preventDefault()`, submitting an HTML `<form>` triggers a full browser page navigation, wiping JavaScript memory! Accept `(event)` and call `event.preventDefault()`.

## Exercise 5 (advanced): Real-world scenario, mini EventBus for UI components

Implement `createEventBus()` (`on`, `off`, `emit`) in plain JavaScript so decoupled browser widgets can subscribe and unsubscribe cleanly without memory leaks.

## Self-check challenge

Extend `createFilterController` with a `clear()` method and a `count()` getter, and test that `EventBus.on` returns an unsubscribe function that prevents any further notifications once called. Also verify `escapeHtml` handles empty strings and strings without special characters cleanly in a single pass, and confirm `readJsonStorage` distinguishes a missing key (`null`) from valid stored `false` or `0` values instead of falling back mistakenly. Keep your DOM rendering layer small and idempotent so calling `render()` after any state change always reflects the current list accurately without leaving stale DOM elements behind.
""", code=[
    C("Solutions 1, 2, 3 & 5: escapeHtml, filter controller, safe storage and EventBus", r"""
function escapeHtml(str) {
  const map = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
  return String(str).replace(/[&<>"']/g, (ch) => map[ch]);
}
console.log("Ex1:", escapeHtml('<b onclick="x">Hi & Bye</b>'));

function createFilterController(initial = []) {
  let items = [...initial];
  let query = "";
  return {
    add: (text) => { items.push(text); },
    setQuery: (q) => { query = q.trim().toLowerCase(); },
    visible: () => items.filter((it) => it.toLowerCase().includes(query)),
  };
}
const ctrl = createFilterController(["Learn DOM", "Build API", "Test Storage"]);
ctrl.setQuery("dom");
console.log("Ex2:", ctrl.visible());

function readJsonStorage(storage, key, fallback) {
  try {
    const raw = storage.getItem(key);
    return raw === null ? fallback : JSON.parse(raw);
  } catch {
    return fallback;
  }
}
const badStore = { getItem: () => "{not-json" };
console.log("Ex3 corrupt fallback:", readJsonStorage(badStore, "prefs", { theme: "light" }));

function createEventBus() {
  const listeners = new Map();
  return {
    on(event, fn) {
      if (!listeners.has(event)) listeners.set(event, new Set());
      listeners.get(event).add(fn);
      return () => listeners.get(event)?.delete(fn);
    },
    emit(event, payload) {
      for (const fn of listeners.get(event) ?? []) fn(payload);
    },
  };
}
const bus = createEventBus();
const unsub = bus.on("toast", (msg) => console.log("Ex5 toast:", msg));
bus.emit("toast", "Saved!");
unsub();
bus.emit("toast", "Should not print");
""", r"""
Ex1: &lt;b onclick=&quot;x&quot;&gt;Hi &amp; Bye&lt;/b&gt;
Ex2: [ 'Learn DOM' ]
Ex3 corrupt fallback: { theme: 'light' }
Ex5 toast: Saved!
""", r"""
- `on()` returns an `unsub()` cleanup function — a clean pattern to prevent stale listener leaks when UI components unmount.
"""),
])

QUIZ = L("Quiz: Browser DOM, Events and Storage", 20, r"""
## Learning objectives

- check your understanding of DOM selection, XSS-safe rendering, event bubbling/delegation, and `localStorage`.

Answer every question before checking the answer key below.
""", quiz=[
    Q("mcq", "Why should you set `el.textContent = userInput` instead of `el.innerHTML = userInput`?", 2,
      "`innerHTML` parses HTML and can execute injected scripts (XSS), whereas `textContent` treats input strictly as literal text.",
      options=["textContent runs faster animations", "innerHTML is deprecated", "textContent prevents HTML/script injection (XSS)", "textContent works in Node.js"]),
    Q("truefalse", "In event delegation, attaching one `click` listener on a parent `<ul>` lets you handle clicks on dynamically added `<li>` children via `event.target`.", True,
      "Click events bubble up to parent elements, so one listener handles existing and future children."),
    Q("fill", "Which method on a form `submit` event stops the browser from reloading the page?", "`event.preventDefault()`",
      "Calling `event.preventDefault()` cancels the browser's default form navigation."),
    Q("mcq", "What data type does `localStorage.getItem(key)` return when a value exists?", 1,
      "Web Storage always stores and returns strings; use `JSON.stringify` and `JSON.parse` for objects/arrays.",
      options=["Object", "String", "Array", "Number"]),
    Q("debug", "Why does `document.querySelectorAll('li').map(el => el.textContent)` throw `TypeError: ...map is not a function`?",
      "`querySelectorAll` returns a `NodeList`, not an `Array`. Convert it with `[...document.querySelectorAll('li')].map(...)` or `Array.from(...)`.",
      "NodeList supports `forEach` and `for...of`, not `Array.prototype.map`."),
    Q("mcq", "What is the difference between `event.target` and `event.currentTarget`?", 0,
      "`event.target` is the innermost element clicked, whereas `event.currentTarget` is the element the listener is attached to.",
      options=["target is the clicked element; currentTarget is where the listener is attached", "They are always identical", "currentTarget is only for forms", "target is always document"]),
    Q("short", "How can you make browser `localStorage` persistence logic unit-testable inside Node.js?",
      "Inject the storage object as a parameter (`storage = window.localStorage`) so tests can pass a tiny in-memory `{ getItem, setItem }` object.",
      "Dependency injection decouples business logic from browser globals."),
    Q("mcq", "Which method walks upward from `event.target` to find the nearest matching ancestor button or row in event delegation?", 1,
      "`event.target.closest(selector)` matches the element itself or its nearest ancestor matching the CSS selector.",
      options=["event.target.parent()", "event.target.closest(selector)", "event.target.matchesAll()", "event.currentTarget.find()"]),
])

ASSIGN = L("Assignment: Testable Todo State & Delegated UI Engine", 55, r"""
## Learning objectives

- architect a clean separation between a testable Todo state/persistence store and a thin browser DOM/event-delegation layer,
- handle corrupted `localStorage` payloads and empty/duplicate task inputs gracefully,
- verify all state transitions and JSON persistence deterministically in Node.js.

## Design notes and edge cases

Build `createTodoApp(storage)` exposing `add(title)`, `toggle(id)`, `remove(id)`, `filter(mode)` (`"all" | "active" | "done"`), and `stats()` (`{ total, active, done }`). Trim whitespace and ignore empty titles cleanly, persist changes as JSON to `storage` after every mutation, and include a reference browser DOM wiring snippet (documented clearly alongside the runnable Node test driver) so you can attach the store straight to an HTML form later.
""", assignment={
    "title": "Testable Todo state & storage engine",
    "brief": "Implement a decoupled Todo state + Web Storage persistence engine tested completely in Node with an in-memory `Storage` mock, plus event-delegation wiring.",
    "requirements": [
        "`createTodoApp(storage, key = 'todos.v1')` loads initial items defensively via `JSON.parse` inside `try/catch`.",
        "`add(title)` trims input, rejects blank titles (`return null`), assigns a sequential ID, and saves to `storage`.",
        "`toggle(id)` flips `completed` and persists; `remove(id)` deletes and persists.",
        "`filter('all' | 'active' | 'done')` returns matching items without mutating internal state.",
        "Exercise add, blank rejection, toggle, remove, filter, and reload persistence across two `createTodoApp(sharedMem)` instances.",
    ],
    "rubric": [("Defensive JSON storage load/save", 25), ("Add/trim/blank-title validation", 20),
               ("Toggle, remove and filter accuracy", 25), ("Reload persistence verification", 15),
               ("Clean modular design", 15)],
    "hints": ["Track `nextId` from `Math.max(0, ...items.map(i => i.id)) + 1` so IDs never collide after reloading from storage!"],
    "solution": C("Todo engine reference solution", r"""
function createMemoryStorage() {
  const m = new Map();
  return {
    getItem: (k) => (m.has(k) ? m.get(k) : null),
    setItem: (k, v) => m.set(k, String(v)),
  };
}

function createTodoApp(storage, key = "todos.v1") {
  function load() {
    try {
      const raw = storage.getItem(key);
      const parsed = raw ? JSON.parse(raw) : [];
      return Array.isArray(parsed) ? parsed : [];
    } catch {
      return [];
    }
  }
  let items = load();
  let nextId = items.reduce((mx, it) => Math.max(mx, it.id), 0) + 1;

  function save() {
    storage.setItem(key, JSON.stringify(items));
  }

  return {
    add(rawTitle) {
      const title = String(rawTitle ?? "").trim();
      if (!title) return null;
      const item = { id: nextId++, title, completed: false };
      items = [...items, item];
      save();
      return item;
    },
    toggle(id) {
      items = items.map((it) => (it.id === id ? { ...it, completed: !it.completed } : it));
      save();
    },
    remove(id) {
      items = items.filter((it) => it.id !== id);
      save();
    },
    filter(mode = "all") {
      if (mode === "active") return items.filter((it) => !it.completed);
      if (mode === "done") return items.filter((it) => it.completed);
      return [...items];
    },
    stats() {
      const done = items.filter((it) => it.completed).length;
      return { total: items.length, active: items.length - done, done };
    },
  };
}

const mem = createMemoryStorage();
const app1 = createTodoApp(mem);
console.log("Blank rejected:", app1.add("   "));
const t1 = app1.add("  Read DOM docs  ");
const t2 = app1.add("Build REST API");
const t3 = app1.add("Write unit tests");
app1.toggle(t1.id);
app1.remove(t2.id);

// Simulate page reload into a new instance sharing the same storage
const app2 = createTodoApp(mem);
console.log("Reloaded stats:", app2.stats());
console.log("Active:", app2.filter("active").map((t) => t.title));
console.log("Done:", app2.filter("done").map((t) => t.title));
console.log("Next ID after reload:", app2.add("Deploy")?.id);
""", r"""
Blank rejected: null
Reloaded stats: { total: 2, active: 1, done: 1 }
Active: [ 'Write unit tests' ]
Done: [ 'Read DOM docs' ]
Next ID after reload: 4
""", r"""
- Reloading into `app2` preserves tasks #1 (`completed: true`) and #3 (`completed: false`), and assigns ID `4` instead of colliding with `3`.
"""),
})

MODULE = M("The Browser DOM, Events and Web Storage", "Querying and safely updating the DOM, event delegation, form handling, localStorage persistence and testable UI architecture.", [
    S("Concepts", "Browser DOM, events and Web Storage.", [L1, L2]),
    S("Practice", "Graded exercises with solutions.", [PRACTICE]),
    S("Assessment", "Quiz and assignment.", [QUIZ, ASSIGN]),
])
