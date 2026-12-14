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

#### Example: Browser event delegation and localStorage state helper

```js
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
```

- Injecting `storage = window.localStorage` as a default parameter makes `loadNotes` and `saveNotes` testable in Node with an in-memory mock!

#### Example: Testable state + storage helper running in Node

```js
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
```

Expected output:

```text
Stored JSON: [{"id":1,"text":"Study DOM delegation","done":true},{"id":2,"text":"Test localStorage JSON","done":false}]
```

- Injecting a `Storage`-compatible interface lets browser persistence logic run and pass automated tests in Node.js with zero browser needed.
