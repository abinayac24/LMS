## Learning objectives

By the end of this practice lesson you will be able to:

- wrap low-level parse/IO failures with informative `cause` chains,
- design defensive validation helpers that return structured errors or throw typed exceptions,
- trace and fix subtle type, boundary, and mutation bugs.

## Exercise 1 (beginner): Safe JSON wrapper

Write `parseJsonSafe(text, fallback = null)` returning `{ ok: true, value }` on success or `{ ok: false, error: err.message, value: fallback }` on syntax error.

## Exercise 2 (intermediate): Error wrapping with `cause`

Write `loadUserConfig(jsonText)` that parses JSON, validates `port` (`1..65535`), and throws `new Error("Config load failed", { cause: err })` on failure so callers see both high-level context and root cause.

## Exercise 3 (intermediate): `finally` resource cleanup tracker

Simulate acquiring a lock (`lock.active = true`), running an action callback that may throw, and guaranteeing `lock.active = false` in `finally`.

## Exercise 4 (debugging): Silent NaN bug

```js
function discount(price, pct) {
  return price - price * (pct / 100);
}
console.log(discount("100", "20%")); // BUG: prints NaN!
```

`"20%" / 100` evaluates to `NaN`, silently poisoning downstream math. Validate `Number.isFinite(price) && Number.isFinite(pct)` at the start and throw `TypeError` on invalid inputs.

## Exercise 5 (advanced): Real-world scenario, batch record validator

Process an array of raw order objects, collecting valid orders and per-index `ValidationError` messages without letting one bad order abort the entire batch.

## Self-check challenge

Extend the batch validator to also reject orders missing a string `id` or having `qty > 1000`, and verify that an empty input array `[]` returns `{ valid: [], errors: [] }` cleanly without throwing. Verify also that `withLock` restores `lock.active = false` on both normal returns and thrown exceptions, and confirm `parseJsonSafe` returns the caller's custom `fallback` value when parsing malformed text.

#### Example: Solutions 1-5: safe JSON, cause chains, finally guard and batch validator

```js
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
```

Expected output:

```text
Ex1: { ok: true, value: { a: 1 } } {
  ok: false,
  error: "Expected property name or '}' in JSON at position 1 (line 1 column 2)",
  value: null
}
Ex2: Config load failed -> cause: port out of range
Ex3 lock active after throw: false
Ex5 valid: [ { id: 'O1', total: 30 } ] errors: [ 'row 1: qty must be positive integer', 'row 2: invalid unitPrice' ]
```

- `finally` resets `lock.active = false` even though the callback threw `"boom"`.
- Batch processing isolates per-row `OrderError`s so valid orders still succeed.
