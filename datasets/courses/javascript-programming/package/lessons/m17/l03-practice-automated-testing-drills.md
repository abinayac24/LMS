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

#### Example: Solutions 1-3 & 5: slugify, mock cache, beforeEach isolation and HTTP test

```js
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
```

Expected output:

```text
ok 1 - slugify normalizes punctuation and whitespace
ok 2 - async cache calls loader once per key
    ok 1 - adds item
    ok 2 - starts empty
ok 4 - HTTP endpoint integration check
# tests 5
# pass 5
# fail 0
```

- `t.after(() => srv.close())` guarantees the test HTTP server closes even if an assertion inside the test fails.
