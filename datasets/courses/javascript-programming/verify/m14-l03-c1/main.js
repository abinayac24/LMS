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
