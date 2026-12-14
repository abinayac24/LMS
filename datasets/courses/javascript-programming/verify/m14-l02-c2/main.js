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
