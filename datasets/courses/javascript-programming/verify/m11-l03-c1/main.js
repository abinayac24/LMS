function parseJsonSafe(text, fallback = null) {
  try {
    return { ok: true, value: JSON.parse(text) };
  } catch (err) {
    return { ok: false, error: err.message, value: fallback };
  }
}
console.log("Ex1:", parseJsonSafe('{"a":1}'), parseJsonSafe("{bad}"));

function loadUserConfig(raw) {
  try {
    const cfg = JSON.parse(raw);
    if (!Number.isInteger(cfg.port) || cfg.port < 1 || cfg.port > 65535) {
      throw new RangeError("port out of range");
    }
    return cfg;
  } catch (err) {
    throw new Error("Config load failed", { cause: err });
  }
}
try {
  loadUserConfig('{"port":99999}');
} catch (err) {
  console.log("Ex2:", err.message, "-> cause:", err.cause.message);
}

const lock = { active: false };
function withLock(fn) {
  lock.active = true;
  try {
    return fn();
  } finally {
    lock.active = false;
  }
}
try {
  withLock(() => { throw new Error("boom"); });
} catch {}
console.log("Ex3 lock active after throw:", lock.active);

class OrderError extends Error {
  constructor(idx, msg) { super(msg); this.name = "OrderError"; this.idx = idx; }
}
const rawOrders = [
  { id: "O1", qty: 2, unitPrice: 15 },
  { id: "O2", qty: -1, unitPrice: 10 },
  { id: "O3", qty: 3, unitPrice: "bad" },
];
const valid = [], errors = [];
rawOrders.forEach((o, i) => {
  try {
    if (!Number.isInteger(o.qty) || o.qty <= 0) throw new OrderError(i, "qty must be positive integer");
    if (typeof o.unitPrice !== "number" || o.unitPrice < 0) throw new OrderError(i, "invalid unitPrice");
    valid.push({ id: o.id, total: o.qty * o.unitPrice });
  } catch (err) {
    errors.push(`row ${err.idx}: ${err.message}`);
  }
});
console.log("Ex5 valid:", valid, "errors:", errors);
