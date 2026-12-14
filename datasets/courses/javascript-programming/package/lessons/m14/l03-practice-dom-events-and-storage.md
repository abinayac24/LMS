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

#### Example: Solutions 1, 2, 3 & 5: escapeHtml, filter controller, safe storage and EventBus

```js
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
```

Expected output:

```text
Ex1: &lt;b onclick=&quot;x&quot;&gt;Hi &amp; Bye&lt;/b&gt;
Ex2: [ 'Learn DOM' ]
Ex3 corrupt fallback: { theme: 'light' }
Ex5 toast: Saved!
```

- `on()` returns an `unsub()` cleanup function — a clean pattern to prevent stale listener leaks when UI components unmount.
