from h import C, L, M, Q, S, links

L1 = L("Unit Testing with `node:test` and `node:assert/strict`", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- organize automated unit tests using Node's built-in `node:test` (`describe`, `it`, `test`) with zero external dependencies,
- write precise assertions with `node:assert/strict` (`equal`, `deepEqual`, `throws`, `rejects`),
- test both synchronous pure functions and asynchronous / rejecting Promises cleanly.

## Zero-dependency testing in Node.js

Modern Node.js ships an official built-in test runner (`node:test`) and strict assertion library (`node:assert/strict`). Prefer `node:assert/strict` over legacy `node:assert` because `strict.equal` uses `Object.is` (`===`-like strict equality) and `strict.deepEqual` checks deep structural equality without loose `==` coercion!

Key assertions:
- `assert.equal(actual, expected)` — primitive strict comparison
- `assert.deepEqual(actual, expected)` — deep array/object equality
- `assert.throws(() => fn(), /expected message/)` — synchronous error verification
- `await assert.rejects(() => asyncFn(), { name: "RangeError" })` — asynchronous rejection verification

## Real-world application and common mistakes

Automated unit tests act as living specifications and safety nets during refactoring — when `node --test` runs in milliseconds, developers catch regressions immediately before pushing code.

- Forgetting `await` on `assert.rejects(...)` — without `await`, the test finishes before the rejection check runs and passes falsely!
- Using `assert.equal([1, 2], [1, 2])` on arrays/objects — `equal` checks reference identity; use `assert.deepEqual` for structural equality.
- Leaving `console.log` debug noise or testing private implementation details instead of public inputs, outputs, and thrown errors.
- Writing fragile assertions that check whole formatted error strings instead of testing error classes or stable message fragments with regexes.
- Skipping boundary tests (`0`, empty arrays, negative counts) where off-by-one and validation bugs hide most frequently.
- Comparing floating-point numbers with exact `assert.equal` instead of rounding to integer cents or checking tolerances explicitly.
""", code=[
    C("Unit tests with node:test and node:assert/strict", r"""
const test = require("node:test");
const assert = require("node:assert/strict");

function splitTotal(cents, people) {
  if (!Number.isInteger(people) || people <= 0) throw new RangeError("people must be > 0");
  const base = Math.floor(cents / people);
  const rem = cents % people;
  return Array.from({ length: people }, (_, i) => base + (i < rem ? 1 : 0));
}

test.describe("splitTotal", () => {
  test("splits evenly when divisible", () => {
    assert.deepEqual(splitTotal(1000, 4), [250, 250, 250, 250]);
  });

  test("distributes remainder cents to first shares", () => {
    assert.deepEqual(splitTotal(100, 3), [34, 33, 33]);
  });

  test("throws RangeError on zero people", () => {
    assert.throws(() => splitTotal(100, 0), RangeError);
  });
});
""", """
    ok 1 - splits evenly when divisible
    ok 2 - distributes remainder cents to first shares
    ok 3 - throws RangeError on zero people
# tests 3
# pass 3
# fail 0
""", r"""
- `node:test` runs each `test(...)` and prints TAP/test summary lines to stdout.
""", check="lines"),
], links=links("test", "assert"))

L2 = L("Mocks, Setup/Teardown Hooks and Testing Async APIs", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- isolate units under test using Node's built-in `t.mock.fn()` spies and dependency injection,
- share clean per-test setup and cleanup with `beforeEach` and `afterEach` (or `t.after(...)`),
- write deterministic integration tests against ephemeral `node:http` servers on port `0`.

## Testing collaborators with `t.mock`

When testing a function that sends emails or reads the clock, replace the real collaborator with a mock/spy using `t.mock.fn(...)`. You can inspect `spy.mock.callCount()` and `spy.mock.calls[0].arguments` to verify exact interactions without hitting external networks!

## Lifecycle hooks and test isolation

Tests must never depend on the order they run in or share mutated state! Reset test databases/maps inside `beforeEach` and close servers or temp directories inside `after` / `t.after(...)` so every test starts from a known clean slate.

## Real-world application and common mistakes

CI pipelines run unit + HTTP integration test suites (`node --test`) on every pull request in under a second. Using `t.mock.fn()` and injected dependencies lets you test error branches (such as simulated mailer outages or database timeouts) without external network flakiness. Never hardcode port `3000` in integration tests — always bind port `0` (`server.listen(0, "127.0.0.1")`) so parallel test files never collide with `EADDRINUSE`, and always close servers inside `t.after(...)` so Node doesn't hang waiting for open sockets after tests finish. Keep mock implementations minimal and strictly focused on the collaborator contract under test rather than re-implementing production logic inside the mock. Always verify both positive expectations and error/rejection branches so code coverage includes failure paths.
""", code=[
    C("Mocking callbacks and testing async rejections with node:test", r"""
const test = require("node:test");
const assert = require("node:assert/strict");

async function notifyOrder(order, mailer) {
  if (order.total <= 0) throw new Error("empty order");
  await mailer.send(order.email, `Confirmed #${order.id}`);
  return { notified: true };
}

test("notifyOrder calls mailer with expected args", async (t) => {
  const send = t.mock.fn(async () => {});
  const res = await notifyOrder({ id: 9, email: "a@b.test", total: 40 }, { send });
  assert.deepEqual(res, { notified: true });
  assert.equal(send.mock.callCount(), 1);
  assert.deepEqual(send.mock.calls[0].arguments, ["a@b.test", "Confirmed #9"]);
});

test("notifyOrder rejects on zero total", async () => {
  const send = async () => {};
  await assert.rejects(() => notifyOrder({ id: 1, total: 0 }, { send }), /empty order/);
});
""", """
ok 1 - notifyOrder calls mailer with expected args
ok 2 - notifyOrder rejects on zero total
# tests 2
# pass 2
# fail 0
""", r"""
- `t.mock.fn(...)` records call counts and arguments with zero third-party mocking libraries.
""", check="lines"),
], links=links("test", "assert", "nodedebug"))

PRACTICE = L("Practice: Automated Testing Drills", 55, r"""
## Learning objectives

By the end of this practice lesson you will be able to:

- write test suites covering happy paths, boundary cases, and error paths,
- mock timers/clocks and network collaborators cleanly,
- spot unawaited `assert.rejects` and shared-state flakiness in test suites.

## Exercise 1 (beginner): Testing a slugify utility

Write `slugify(text)` and 3 tests covering spaces, punctuation, and leading/trailing dashes.

## Exercise 2 (intermediate): Testing an async cache with mocked fetcher

Use `t.mock.fn` to prove a memoized async loader calls the underlying fetcher only once for repeated keys.

## Exercise 3 (intermediate): `beforeEach` state isolation

Test an in-memory `Cart` class across two independent tests using `beforeEach` so items added in test 1 never leak into test 2.

## Exercise 4 (debugging): Unawaited `assert.rejects`

```js
test("rejects bad id", () => { // BUG: not async, and assert.rejects is not awaited/returned!
  assert.rejects(() => loadUser(-1), Error);
});
```

Without `async` + `await` (or `return assert.rejects(...)`), `test()` finishes synchronously before the Promise rejects, silently ignoring failures! Always write `async () => { await assert.rejects(...); }`.

## Exercise 5 (advanced): Real-world scenario, HTTP endpoint test

Spin up a tiny `node:http` handler inside a test, verify `200` and `404` responses with `fetch`, and close the server in `t.after(() => srv.close())`.

## Self-check challenge

Add a `404` assertion to Exercise 5 verifying that requesting `/unknown` returns status `404` and `{ ok: false }`, and test `slugify("")` returning `""`. Also verify that `t.mock.fn` call inspection checks both call count and exact argument values passed on each invocation, and confirm `async cache` handles cache misses for distinct keys independently without cross-key collisions. Remember to run `node --test` on the command line after editing any helper to verify all assertions stay green before committing or shipping changes.
""", code=[
    C("Solutions 1-3 & 5: slugify, mock cache, beforeEach isolation and HTTP test", r"""
const test = require("node:test");
const assert = require("node:assert/strict");
const http = require("node:http");

const slugify = (s) => s.toLowerCase().trim().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");

test("slugify normalizes punctuation and whitespace", () => {
  assert.equal(slugify("  Hello, World! 2026 "), "hello-world-2026");
  assert.equal(slugify("---JS---"), "js");
});

test("async cache calls loader once per key", async (t) => {
  const loader = t.mock.fn(async (k) => `val:${k}`);
  const cache = new Map();
  async function get(k) {
    if (!cache.has(k)) cache.set(k, await loader(k));
    return cache.get(k);
  }
  assert.equal(await get("x"), "val:x");
  assert.equal(await get("x"), "val:x");
  assert.equal(loader.mock.callCount(), 1);
});

test.describe("isolated cart", () => {
  let cart;
  test.beforeEach(() => { cart = []; });
  test("adds item", () => { cart.push("pen"); assert.equal(cart.length, 1); });
  test("starts empty", () => { assert.equal(cart.length, 0); });
});

test("HTTP endpoint integration check", async (t) => {
  const srv = http.createServer((req, res) => {
    res.writeHead(req.url === "/ok" ? 200 : 404, { "Content-Type": "application/json" });
    res.end(JSON.stringify({ ok: req.url === "/ok" }));
  });
  await new Promise((r) => srv.listen(0, "127.0.0.1", r));
  t.after(() => srv.close());
  const base = `http://127.0.0.1:${srv.address().port}`;
  const r1 = await fetch(`${base}/ok`);
  assert.equal(r1.status, 200);
  assert.deepEqual(await r1.json(), { ok: true });
});
""", """
ok 1 - slugify normalizes punctuation and whitespace
ok 2 - async cache calls loader once per key
    ok 1 - adds item
    ok 2 - starts empty
ok 4 - HTTP endpoint integration check
# tests 5
# pass 5
# fail 0
""", r"""
- `t.after(() => srv.close())` guarantees the test HTTP server closes even if an assertion inside the test fails.
""", check="lines"),
])

QUIZ = L("Quiz: Automated Testing with node:test", 20, r"""
## Learning objectives

- check your understanding of `node:test`, `node:assert/strict`, mocking, and test isolation.

Answer every question before checking the answer key below.
""", quiz=[
    Q("mcq", "Why should you import `node:assert/strict` rather than `node:assert`?", 1,
      "`node:assert/strict` uses strict equality (`===`) by default instead of loose `==` coercion.",
      options=["node:assert is removed in Node 22", "assert/strict uses strict equality (===) rather than loose ==", "assert/strict supports async tests while assert does not", "assert/strict formats colors"]),
    Q("truefalse", "Using `assert.equal({ a: 1 }, { a: 1 })` passes because both objects have identical properties.", False,
      "`assert.equal` checks reference identity (`Object.is`); use `assert.deepEqual` for structural comparison."),
    Q("debug", "What is wrong with `test('fails', () => { assert.rejects(() => asyncFn()); });`?",
      "`assert.rejects` returns a Promise that is neither `await`ed nor returned, so the test exits early and never checks the rejection.",
      "Make the test `async` and `await assert.rejects(...)`."),
    Q("fill", "Which `t.mock` helper creates a spy/mock function inside a `node:test` test?", "`t.mock.fn`",
      "`t.mock.fn(impl)` tracks calls, arguments, and return values."),
    Q("mcq", "Why should HTTP integration tests call `server.listen(0, '127.0.0.1')` instead of port `3000`?", 2,
      "Port `0` asks the OS for an available ephemeral port, preventing `EADDRINUSE` conflicts when tests run in parallel.",
      options=["Port 0 enables HTTPS", "Port 3000 is blocked in browsers", "Port 0 assigns a free ephemeral port and prevents collisions", "Port 0 skips TCP"]),
    Q("truefalse", "Test cleanup registered with `t.after(...)` runs even if an earlier assertion in that test throws.", True,
      "`t.after` behaves like `finally` for per-test teardown."),
    Q("short", "Explain why `beforeEach` improves reliability in stateful test suites.",
      "Resetting shared fixtures before every test ensures each test runs independently regardless of execution order or prior failures.",
      "Test isolation eliminates order-dependent flakiness."),
    Q("mcq", "Which `node:assert/strict` method verifies that a synchronous function call throws a specific error?", 1,
      "`assert.throws(() => fn(), ErrorTypeOrRegex)` invokes the callback and fails if it does not throw a matching error.",
      options=["assert.rejects", "assert.throws", "assert.fail", "assert.doesNotThrow"]),
])

ASSIGN = L("Assignment: Tested Discount & Coupon Engine Suite", 55, r"""
## Learning objectives

- design a clean pricing/coupon engine and write a comprehensive `node:test` suite testing every rule, boundary, and error path,
- use `t.mock.fn` to verify audit logging and clock injection for expiration checks,
- achieve 100% deterministic passing assertions under `node:test`.

## Design notes and edge cases

Implement `applyCheckout(cart, { coupon, nowMs, logger })` supporting percentage coupons (`"SAVE10"`, `"SAVE20"`), minimum spend rules, expired coupon rejection, and integer-cent rounding. Write a full `node:test` suite verifying normal checkout, expired coupon `RangeError` via `assert.throws`, empty cart handling, and mocked `logger` invocation count/payloads so every business rule is covered automatically without manual console checks. Test boundary values such as a coupon applied at the exact `minCents` threshold (`total === minCents`) and at `nowMs === expiresAt`.
""", assignment={
    "title": "Tested checkout & coupon suite",
    "brief": "Build `applyCheckout` and a thorough `node:test` + `node:assert/strict` suite covering valid discounts, expired coupons, boundary totals, and mock logger verification.",
    "requirements": [
        "Calculate subtotal in integer cents (`qty * unitCents`) and reject invalid negative quantities/prices.",
        "Support coupon registry with expiration timestamps compared against an injected `nowMs` clock.",
        "Throw typed/informative errors on expired or unknown coupons, and verify them with `assert.throws`.",
        "Invoke optional `logger({ subtotalCents, discountCents, totalCents })` and verify calls with `t.mock.fn`.",
        "Include at least 5 distinct `test(...)` cases covering normal, boundary, error, and mock behaviors.",
    ],
    "rubric": [("Integer-cent checkout calculations", 25), ("Coupon expiration & validation errors", 25),
               ("Five+ comprehensive node:test cases", 25), ("Mock logger verification with t.mock.fn", 15),
               ("All tests passing cleanly", 10)],
    "hints": ["Keep `COUPONS` immutable and pass `nowMs = Date.now()` as a default parameter so tests can inject deterministic timestamps."],
    "solution": C("Tested checkout suite reference solution", r"""
const test = require("node:test");
const assert = require("node:assert/strict");

const COUPONS = {
  SAVE10: { pct: 10, minCents: 1000, expiresAt: 2000000 },
  VIP25: { pct: 25, minCents: 5000, expiresAt: 2000000 },
};

function applyCheckout(items, { coupon = null, nowMs = 1000000, logger = null } = {}) {
  if (!Array.isArray(items) || items.length === 0) throw new Error("cart is empty");
  let subtotalCents = 0;
  for (const it of items) {
    if (!Number.isInteger(it.qty) || it.qty <= 0 || !Number.isInteger(it.unitCents) || it.unitCents < 0) {
      throw new RangeError("invalid line item");
    }
    subtotalCents += it.qty * it.unitCents;
  }

  let discountCents = 0;
  if (coupon) {
    const rule = COUPONS[coupon];
    if (!rule) throw new Error(`unknown coupon: ${coupon}`);
    if (nowMs > rule.expiresAt) throw new Error(`coupon expired: ${coupon}`);
    if (subtotalCents < rule.minCents) throw new Error(`minimum spend not met for ${coupon}`);
    discountCents = Math.round((subtotalCents * rule.pct) / 100);
  }

  const result = { subtotalCents, discountCents, totalCents: subtotalCents - discountCents };
  if (logger) logger(result);
  return result;
}

test.describe("applyCheckout", () => {
  test("computes subtotal without coupon", () => {
    const out = applyCheckout([{ qty: 2, unitCents: 750 }]);
    assert.deepEqual(out, { subtotalCents: 1500, discountCents: 0, totalCents: 1500 });
  });

  test("applies valid percentage coupon", () => {
    const out = applyCheckout([{ qty: 1, unitCents: 2000 }], { coupon: "SAVE10", nowMs: 1500000 });
    assert.deepEqual(out, { subtotalCents: 2000, discountCents: 200, totalCents: 1800 });
  });

  test("rejects expired coupon and minimum spend shortfall", () => {
    assert.throws(() => applyCheckout([{ qty: 1, unitCents: 2000 }], { coupon: "SAVE10", nowMs: 3000000 }), /expired/);
    assert.throws(() => applyCheckout([{ qty: 1, unitCents: 500 }], { coupon: "SAVE10", nowMs: 1000 }), /minimum spend/);
  });

  test("rejects empty cart and invalid item qty", () => {
    assert.throws(() => applyCheckout([]), /empty/);
    assert.throws(() => applyCheckout([{ qty: -1, unitCents: 100 }]), RangeError);
  });

  test("invokes injected logger once with final totals", (t) => {
    const log = t.mock.fn();
    applyCheckout([{ qty: 2, unitCents: 3000 }], { coupon: "VIP25", nowMs: 1000, logger: log });
    assert.equal(log.mock.callCount(), 1);
    assert.deepEqual(log.mock.calls[0].arguments[0], { subtotalCents: 6000, discountCents: 1500, totalCents: 4500 });
  });
});
""", """
    ok 1 - computes subtotal without coupon
    ok 2 - applies valid percentage coupon
    ok 3 - rejects expired coupon and minimum spend shortfall
    ok 4 - rejects empty cart and invalid item qty
    ok 5 - invokes injected logger once with final totals
# tests 5
# pass 5
# fail 0
""", r"""
- All 5 tests verify integer-cent precision, coupon expiration, minimum spend, validation, and mock call inspection.
""", check="lines"),
})

MODULE = M("Automated Testing with node:test and node:assert", "Unit and integration testing in Node.js with node:test, node:assert/strict, mocks and hooks.", [
    S("Concepts", "node:test and strict assertions.", [L1, L2]),
    S("Practice", "Graded exercises with solutions.", [PRACTICE]),
    S("Assessment", "Quiz and assignment.", [QUIZ, ASSIGN]),
])
