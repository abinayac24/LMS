## Learning objectives

- architect a clean separation between a testable Todo state/persistence store and a thin browser DOM/event-delegation layer,
- handle corrupted `localStorage` payloads and empty/duplicate task inputs gracefully,
- verify all state transitions and JSON persistence deterministically in Node.js.

## Design notes and edge cases

Build `createTodoApp(storage)` exposing `add(title)`, `toggle(id)`, `remove(id)`, `filter(mode)` (`"all" | "active" | "done"`), and `stats()` (`{ total, active, done }`). Trim whitespace and ignore empty titles cleanly, persist changes as JSON to `storage` after every mutation, and include a reference browser DOM wiring snippet (documented clearly alongside the runnable Node test driver) so you can attach the store straight to an HTML form later.

## Assignment: Testable Todo state & storage engine

Implement a decoupled Todo state + Web Storage persistence engine tested completely in Node with an in-memory `Storage` mock, plus event-delegation wiring.

### Requirements

1. `createTodoApp(storage, key = 'todos.v1')` loads initial items defensively via `JSON.parse` inside `try/catch`.
2. `add(title)` trims input, rejects blank titles (`return null`), assigns a sequential ID, and saves to `storage`.
3. `toggle(id)` flips `completed` and persists; `remove(id)` deletes and persists.
4. `filter('all' | 'active' | 'done')` returns matching items without mutating internal state.
5. Exercise add, blank rejection, toggle, remove, filter, and reload persistence across two `createTodoApp(sharedMem)` instances.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Defensive JSON storage load/save | 25 |
| Add/trim/blank-title validation | 20 |
| Toggle, remove and filter accuracy | 25 |
| Reload persistence verification | 15 |
| Clean modular design | 15 |

### Hints

- Track `nextId` from `Math.max(0, ...items.map(i => i.id)) + 1` so IDs never collide after reloading from storage!

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Todo engine reference solution

```js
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
```

Expected output:

```text
Blank rejected: null
Reloaded stats: { total: 2, active: 1, done: 1 }
Active: [ 'Write unit tests' ]
Done: [ 'Read DOM docs' ]
Next ID after reload: 4
```

- Reloading into `app2` preserves tasks #1 (`completed: true`) and #3 (`completed: false`), and assigns ID `4` instead of colliding with `3`.
