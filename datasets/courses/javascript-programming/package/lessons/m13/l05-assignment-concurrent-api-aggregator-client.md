## Learning objectives

- combine `async`/`await`, `Promise.allSettled`, `fetch`, `!res.ok` checking, and `AbortSignal.timeout` in a client utility,
- aggregate heterogeneous endpoint responses without letting a single failure break the summary,
- clean up test HTTP servers deterministically in `finally`.

## Design notes and edge cases

Build an aggregator `fetchDashboard(baseUrl, userId)` that calls `/profile`, `/orders`, and `/recommendations` in parallel using `Promise.allSettled` and a shared `fetchJson` helper with a timeout. Even if `/recommendations` returns HTTP 500 or times out, the dashboard still returns `profile`, `orders`, and a fallback `recommendations: []` plus a `warnings` list!

## Assignment: Resilient API aggregator client

Implement `fetchDashboard(baseUrl, userId)` against an in-process mock HTTP server using `fetch`, `Promise.allSettled`, `AbortSignal.timeout`, and graceful degradation on partial failures.

### Requirements

1. Implement `fetchJson(url, timeoutMs)` checking `res.ok` and passing `AbortSignal.timeout(timeoutMs)`.
2. Call `/users/:id`, `/orders?user=:id`, and `/recs/:id` concurrently with `Promise.allSettled`.
3. If `/recs/:id` fails (500 or timeout), degrade gracefully to `recommendations: []` and push a warning string.
4. If `/users/:id` fails, reject/return an error because the primary profile is required.
5. Verify both a healthy user (`id=1`) and a partial-failure user (`id=2` where recs fails with 500) against a local `node:http` server closed in `finally`.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| fetchJson with ok-check and timeout | 25 |
| Concurrent allSettled aggregation | 25 |
| Graceful degradation vs required failure | 25 |
| Local HTTP test server & cleanup | 15 |
| Clean output | 10 |

### Hints

- Destructure `[profRes, ordRes, recRes] = await Promise.allSettled([...])`.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: API aggregator reference solution

```js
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
```

Expected output:

```text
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
```

- Notice `L1` had an example with top-level await — wait: let's fix `L1` in `m13.py` right after writing so it wraps `loadDashboard` inside an `async function main()` (CommonJS `.js` does not allow top-level `await`)!
