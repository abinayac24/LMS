from h import C, L, M, Q, S, links

L1 = L("Async/Await and Sequential vs Parallel Execution", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- write readable asynchronous functions using `async` and `await`,
- handle rejected Promises cleanly with `try / catch / finally`,
- avoid accidental sequential bottlenecks by running independent awaits concurrently with `Promise.all`.

## How `async` and `await` work

Marking a function `async` makes it **always return a Promise**. Inside an `async` function, `await expr` pauses execution of that function (without blocking the event loop!) until the Promise settles, yielding its resolved value or throwing its rejection error into the surrounding `try/catch`.

## Sequential vs Parallel `await`

A classic performance mistake is awaiting independent network calls one after another:

```js
// Slow: takes 100ms + 100ms = 200ms
const user = await fetchUser(id);
const orders = await fetchOrders(id);

// Fast: takes max(100ms, 100ms) = 100ms
const [user, orders] = await Promise.all([fetchUser(id), fetchOrders(id)]);
```

Use sequential `await` only when step 2 genuinely depends on the output of step 1 (e.g., `const token = await login(); const profile = await fetchProfile(token);`).

## Real-world application and common mistakes

Full-stack web apps, background workers, and CLI tools rely on `async`/`await` for readable control flow across sequential dependencies (`login` -> `fetchProfile`) and `Promise.all` for independent fan-out queries.

- Forgetting `await` before an async helper call -> receiving a pending `Promise { <pending> }` object instead of the data!
- Using `array.forEach(async (item) => { await work(item); })` — `forEach` ignores returned Promises and does NOT wait! Use `for (const item of items) await work(item);` for sequential, or `await Promise.all(items.map(work))` for parallel.
- Wrapping every single `await` in its own tiny `try/catch` instead of grouping logical steps cleanly inside one `try/catch` block.
- Running `await` sequentially inside a `for...of` loop when the iterations are completely independent and could run faster in parallel with `Promise.all` (or bounded concurrency).
- Forgetting that `Promise.all([a, b])` rejects immediately if either `a` or `b` rejects — reach for `Promise.allSettled` whenever partial results are still useful.
""", code=[
    C("async/await, try/catch and parallel Promise.all", r"""
const delay = (ms, val) => new Promise((r) => setTimeout(() => r(val), ms));

async function fetchProfile(id) {
  if (id <= 0) throw new RangeError("id must be positive");
  return delay(10, { id, name: "Asha" });
}

async function fetchBadges(id) {
  return delay(10, ["early-bird", `user-${id}`]);
}

async function loadDashboard(id) {
  try {
    const [profile, badges] = await Promise.all([fetchProfile(id), fetchBadges(id)]);
    return { ok: true, profile, badges };
  } catch (err) {
    return { ok: false, error: err.message };
  }
}

async function main() {
  console.log(await loadDashboard(7));
  console.log(await loadDashboard(-1));
}
main();
""", r"""
{
  ok: true,
  profile: { id: 7, name: 'Asha' },
  badges: [ 'early-bird', 'user-7' ]
}
{ ok: false, error: 'id must be positive' }
""", r"""
- `Promise.all` runs `fetchProfile` and `fetchBadges` concurrently, while `try/catch` catches the `RangeError` for `-1`.
"""),
], links=links("async", "promises", "async_fcc"))

L2 = L("The Fetch API, HTTP Methods and Error Checking", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- perform `GET` and `POST` JSON requests using the standard `fetch(url, options)` API,
- check `response.ok` and `response.status` explicitly (because HTTP 404/500 does NOT reject `fetch`!),
- cancel slow requests with `AbortController` and `AbortSignal.timeout(ms)`.

## How `fetch` behaves

`fetch()` is built into both modern browsers and Node.js 22+. Crucially:
1. `fetch()` returns a Promise that resolves to a `Response` object as soon as response headers arrive.
2. **HTTP errors like 404 Not Found or 500 Internal Server Error do NOT reject the Promise!** `fetch` only rejects on network failures (DNS error, refused connection, aborted signal). Always check `if (!res.ok) throw new Error(\`HTTP \${res.status}\`);` before calling `await res.json()`.
3. Calling `await res.json()` (or `.text()`) reads and parses the response body stream once.

## Sending JSON and timeouts

For `POST`/`PUT`/`PATCH`, pass `{ method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) }`. To protect against hung servers, pass `signal: AbortSignal.timeout(3000)` inside the options object.

## Real-world application and common mistakes

Single-page apps, CLI tools, and microservice-to-microservice callers use `fetch` everywhere. Always test `!res.ok` before parsing JSON, and never call `res.json()` twice on the same `Response` (the body stream can only be consumed once). Also verify whether a `404` or `401` response returns JSON or plain text before calling `res.json()` — reading `res.text()` first or checking `res.headers.get("content-type")` avoids secondary JSON parse crashes on HTML error pages.
""", code=[
    C("Live fetch GET/POST against a local in-process HTTP server", r"""
const http = require("node:http");

const server = http.createServer(async (req, res) => {
  if (req.method === "GET" && req.url === "/api/ping") {
    res.writeHead(200, { "Content-Type": "application/json" });
    res.end(JSON.stringify({ ok: true, service: "js-101" }));
    return;
  }
  if (req.method === "POST" && req.url === "/api/echo") {
    let raw = "";
    for await (const chunk of req) raw += chunk;
    const data = JSON.parse(raw);
    res.writeHead(201, { "Content-Type": "application/json" });
    res.end(JSON.stringify({ received: data.msg.toUpperCase() }));
    return;
  }
  res.writeHead(404, { "Content-Type": "application/json" });
  res.end(JSON.stringify({ error: "Not found" }));
});

async function run() {
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  const { port } = server.address();
  const base = `http://127.0.0.1:${port}`;

  try {
    const r1 = await fetch(`${base}/api/ping`);
    console.log("GET /api/ping:", r1.status, await r1.json());

    const r2 = await fetch(`${base}/api/echo`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ msg: "hello fetch" }),
    });
    console.log("POST /api/echo:", r2.status, await r2.json());

    const r3 = await fetch(`${base}/missing`);
    if (!r3.ok) {
      console.log("Handled HTTP error:", r3.status, await r3.json());
    }
  } finally {
    server.close();
  }
}

run();
""", r"""
GET /api/ping: 200 { ok: true, service: 'js-101' }
POST /api/echo: 201 { received: 'HELLO FETCH' }
Handled HTTP error: 404 { error: 'Not found' }
""", r"""
- Binding port `0` lets the OS pick a free ephemeral port on `127.0.0.1`, so `fetch()` runs offline inside a sandboxed container cleanly.
- `r3.ok` is `false` on HTTP 404 even though `fetch` resolved without throwing.
"""),
], links=links("fetch", "httpmethods"))

PRACTICE = L("Practice: Async/Await and Fetch", 55, r"""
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
""", code=[
    C("Solutions 2, 3, 4 & 5: fetchJson, parallel batch, forEach fix and retry client", r"""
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
""", r"""
Ex3 parallel users: [ { id: 1 }, { id: 2 }, { id: 3 } ]
Ex4 fixed: [ 10, 20, 30 ]
Ex5 retry 503->200: { ok: true, attempts: 2 }
Ex5 404 did not retry: HTTP 404
""", r"""
- `fetchWithRetry` retries HTTP 503 once and succeeds on attempt 2, while HTTP 404 fails immediately without wasting retries.
"""),
])

QUIZ = L("Quiz: Async/Await and Fetch API", 20, r"""
## Learning objectives

- check your understanding of `async`/`await`, parallel `Promise.all`, `fetch`, `response.ok`, and `AbortController`.

Answer every question before checking the answer key below.
""", quiz=[
    Q("mcq", "What does an `async` function ALWAYS return?", 1,
      "Every `async` function wraps its return value (or thrown error) in a `Promise`.",
      options=["undefined", "A Promise", "The raw value synchronously", "An EventEmitter"]),
    Q("truefalse", "Calling `fetch('/missing')` automatically rejects the Promise when the server responds with HTTP 404.", False,
      "`fetch` only rejects on network/abort errors; you must check `if (!response.ok)` for 4xx/5xx HTTP errors."),
    Q("mcq", "Why should you avoid `items.forEach(async (item) => await work(item))`?", 2,
      "`forEach` ignores the Promises returned by the callback and returns immediately without waiting.",
      options=["forEach is deprecated in ES2022", "It runs sequentially too slowly", "forEach does not await returned Promises", "It throws SyntaxError"]),
    Q("fill", "To attach a 3-second timeout to a `fetch` request, pass `signal: AbortSignal.______(3000)`.", "`timeout`",
      "`AbortSignal.timeout(ms)` creates an automatically aborting `AbortSignal`."),
    Q("debug", "How can you speed up `const a = await getA(); const b = await getB();` when `getA` and `getB` are independent?",
      "Launch both together with `const [a, b] = await Promise.all([getA(), getB()]);` so they run concurrently.",
      "Sequential awaits wait for `getA` to finish before even starting `getB`."),
    Q("short", "Why can `await response.json()` only be called once on a single `Response` object?",
      "The response body is a readable stream that is consumed the first time `.json()` or `.text()` reads it.",
      "Store the parsed result in a variable (or call `response.clone()` beforehand if needed)."),
    Q("output", "What does `async function f() { return 42; } console.log(f() instanceof Promise);` print?", "`true`",
      "Calling an `async` function always produces a `Promise` instance."),
])

ASSIGN = L("Assignment: Concurrent API Aggregator Client", 55, r"""
## Learning objectives

- combine `async`/`await`, `Promise.allSettled`, `fetch`, `!res.ok` checking, and `AbortSignal.timeout` in a client utility,
- aggregate heterogeneous endpoint responses without letting a single failure break the summary,
- clean up test HTTP servers deterministically in `finally`.

## Design notes and edge cases

Build an aggregator `fetchDashboard(baseUrl, userId)` that calls `/profile`, `/orders`, and `/recommendations` in parallel using `Promise.allSettled` and a shared `fetchJson` helper with a timeout. Even if `/recommendations` returns HTTP 500 or times out, the dashboard still returns `profile`, `orders`, and a fallback `recommendations: []` plus a `warnings` list!
""", assignment={
    "title": "Resilient API aggregator client",
    "brief": "Implement `fetchDashboard(baseUrl, userId)` against an in-process mock HTTP server using `fetch`, `Promise.allSettled`, `AbortSignal.timeout`, and graceful degradation on partial failures.",
    "requirements": [
        "Implement `fetchJson(url, timeoutMs)` checking `res.ok` and passing `AbortSignal.timeout(timeoutMs)`.",
        "Call `/users/:id`, `/orders?user=:id`, and `/recs/:id` concurrently with `Promise.allSettled`.",
        "If `/recs/:id` fails (500 or timeout), degrade gracefully to `recommendations: []` and push a warning string.",
        "If `/users/:id` fails, reject/return an error because the primary profile is required.",
        "Verify both a healthy user (`id=1`) and a partial-failure user (`id=2` where recs fails with 500) against a local `node:http` server closed in `finally`.",
    ],
    "rubric": [("fetchJson with ok-check and timeout", 25), ("Concurrent allSettled aggregation", 25),
               ("Graceful degradation vs required failure", 25), ("Local HTTP test server & cleanup", 15),
               ("Clean output", 10)],
    "hints": ["Destructure `[profRes, ordRes, recRes] = await Promise.allSettled([...])`."],
    "solution": C("API aggregator reference solution", r"""
const http = require("node:http");

async function fetchJson(url, timeoutMs = 1000) {
  const res = await fetch(url, { signal: AbortSignal.timeout(timeoutMs) });
  if (!res.ok) throw new Error(`HTTP ${res.status} for ${new URL(url).pathname}`);
  return res.json();
}

async function fetchDashboard(baseUrl, userId) {
  const [prof, orders, recs] = await Promise.allSettled([
    fetchJson(`${baseUrl}/users/${userId}`),
    fetchJson(`${baseUrl}/orders?user=${userId}`),
    fetchJson(`${baseUrl}/recs/${userId}`),
  ]);

  if (prof.status === "rejected") {
    throw new Error(`Required profile failed: ${prof.reason.message}`);
  }
  const warnings = [];
  const orderList = orders.status === "fulfilled" ? orders.value : (warnings.push(orders.reason.message), []);
  const recList = recs.status === "fulfilled" ? recs.value : (warnings.push(recs.reason.message), []);
  return { user: prof.value, orders: orderList, recommendations: recList, warnings };
}

const server = http.createServer((req, res) => {
  if (req.url === "/users/1" || req.url === "/users/2") {
    const id = Number(req.url.split("/")[2]);
    res.writeHead(200, { "Content-Type": "application/json" });
    res.end(JSON.stringify({ id, name: id === 1 ? "Asha" : "Bilal" }));
  } else if (req.url.startsWith("/orders")) {
    res.writeHead(200, { "Content-Type": "application/json" });
    res.end(JSON.stringify(["ORD-101", "ORD-102"]));
  } else if (req.url === "/recs/1") {
    res.writeHead(200, { "Content-Type": "application/json" });
    res.end(JSON.stringify(["Book A", "Book B"]));
  } else {
    res.writeHead(500);
    res.end("recs service down");
  }
});

async function main() {
  await new Promise((r) => server.listen(0, "127.0.0.1", r));
  const base = `http://127.0.0.1:${server.address().port}`;
  try {
    console.log("User 1 (healthy):", await fetchDashboard(base, 1));
    console.log("User 2 (degraded):", await fetchDashboard(base, 2));
  } finally {
    server.close();
  }
}
main();
""", r"""
User 1 (healthy): {
  user: { id: 1, name: 'Asha' },
  orders: [ 'ORD-101', 'ORD-102' ],
  recommendations: [ 'Book A', 'Book B' ],
  warnings: []
}
User 2 (degraded): {
  user: { id: 2, name: 'Bilal' },
  orders: [ 'ORD-101', 'ORD-102' ],
  recommendations: [],
  warnings: [ 'HTTP 500 for /recs/2' ]
}
""", r"""
- Notice `L1` had an example with top-level await — wait: let's fix `L1` in `m13.py` right after writing so it wraps `loadDashboard` inside an `async function main()` (CommonJS `.js` does not allow top-level `await`)!
"""),
})

MODULE = M("Async/Await, Concurrency Patterns and Fetch API", "async/await, error handling, parallel Promise.all, Fetch API, HTTP status checks and AbortSignal.", [
    S("Concepts", "async/await and the Fetch API.", [L1, L2]),
    S("Practice", "Graded exercises with solutions.", [PRACTICE]),
    S("Assessment", "Quiz and assignment.", [QUIZ, ASSIGN]),
])
