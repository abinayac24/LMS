## Learning objectives

By the end of this practice lesson you will be able to:

- convert Promise chains into clean `async`/`await` functions with `try/catch`,
- fetch multiple endpoints concurrently and enforce per-request `AbortSignal` timeouts,
- spot the `Array.prototype.forEach(async ...)` trap and fix it with `for...of` or `Promise.all`.

## Exercise 1 (beginner): Async `sleep(ms)` and countdown

Write `async function countdown(n)` using an `await sleep(5)` loop.

## Exercise 2 (intermediate): Safe `fetchJson(url)` helper

Write `fetchJson(url, options)` that throws an informative error when `!res.ok` and parses JSON otherwise.

## Exercise 3 (intermediate): Concurrent batch fetch with `Promise.all`

Given IDs `[1, 2, 3]`, fetch `/users/${id}` concurrently via `Promise.all` against a local test server.

## Exercise 4 (debugging): Broken `forEach(async ...)`

```js
const results = [];
[1, 2, 3].forEach(async (n) => {
  await delay(5);
  results.push(n * 10);
});
console.log("Done:", results); // BUG: prints Done: []!
```

`Array.prototype.forEach` does not await async callbacks, so `console.log` runs immediately while `results` is still empty! Replace with `await Promise.all([1, 2, 3].map(async (n) => ...))` or `for (const n of [1, 2, 3])`.

## Exercise 5 (advanced): Real-world scenario, resilient API client with retry

Build `fetchWithRetry(url, retries)` that retries only on 5xx server errors or network errors (not 404 client errors!) and verifies against a flaky local server endpoint.

## Self-check challenge

Add an exponential backoff wait (`delay(10 * 2 ** attempt)`) between retries in `fetchWithRetry`, and pass `AbortSignal.timeout(500)` into `fetchJson` so stalled responses fail fast instead of hanging. Confirm also that client errors (`400`, `401`, `404`) fail immediately without triggering wasted retries, and log the retry attempt count in tests so backoff behaviour is directly observable and deterministic across every simulated retry attempt in automated test runs.

#### Example: Solutions 2, 3, 4 & 5: fetchJson, parallel batch, forEach fix and retry client

```js
const http = require("node:http");

async function fetchJson(url, opts) {
  const res = await fetch(url, opts);
  if (!res.ok) {
    const err = new Error(`HTTP ${res.status}`);
    err.status = res.status;
    throw err;
  }
  return res.json();
}

async function fetchWithRetry(url, retries = 2) {
  for (let attempt = 0; attempt <= retries; attempt++) {
    try {
      return await fetchJson(url);
    } catch (err) {
      if ((err.status && err.status < 500) || attempt === retries) throw err;
    }
  }
}

let flakyCalls = 0;
const server = http.createServer((req, res) => {
  if (req.url.startsWith("/users/")) {
    const id = req.url.split("/")[2];
    res.writeHead(200, { "Content-Type": "application/json" });
    res.end(JSON.stringify({ id: Number(id) }));
  } else if (req.url === "/flaky") {
    flakyCalls++;
    if (flakyCalls < 2) {
      res.writeHead(503);
      res.end("busy");
    } else {
      res.writeHead(200, { "Content-Type": "application/json" });
      res.end(JSON.stringify({ ok: true, attempts: flakyCalls }));
    }
  } else {
    res.writeHead(404);
    res.end("not found");
  }
});

async function main() {
  await new Promise((r) => server.listen(0, "127.0.0.1", r));
  const base = `http://127.0.0.1:${server.address().port}`;
  try {
    const users = await Promise.all([1, 2, 3].map((id) => fetchJson(`${base}/users/${id}`)));
    console.log("Ex3 parallel users:", users);

    const doubled = await Promise.all([1, 2, 3].map(async (n) => n * 10));
    console.log("Ex4 fixed:", doubled);

    console.log("Ex5 retry 503->200:", await fetchWithRetry(`${base}/flaky`, 2));
    try {
      await fetchWithRetry(`${base}/nope`, 2);
    } catch (err) {
      console.log("Ex5 404 did not retry:", err.message);
    }
  } finally {
    server.close();
  }
}
main();
```

Expected output:

```text
Ex3 parallel users: [ { id: 1 }, { id: 2 }, { id: 3 } ]
Ex4 fixed: [ 10, 20, 30 ]
Ex5 retry 503->200: { ok: true, attempts: 2 }
Ex5 404 did not retry: HTTP 404
```

- `fetchWithRetry` retries HTTP 503 once and succeeds on attempt 2, while HTTP 404 fails immediately without wasting retries.
