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
