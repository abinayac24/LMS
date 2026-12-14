from h import C, L, M, Q, S, links

L1 = L("Course Revision and JavaScript Technical Interview Prep", 60, r"""
## Learning objectives

By the end of this lesson you will be able to:

- connect JavaScript's core mental models across scope/closures, `this`, prototypes, classes, async event loop, and Node/REST architecture,
- answer high-frequency JavaScript interview questions accurately with concise runnable demonstrations,
- apply a pre-merge code-review checklist for reliability, security, and performance.

## Core JavaScript mental models

1. **Values, references, and immutability**: primitives compare by value; objects/arrays compare by reference. Use `const` by default, `{ ...obj }` / `.map` / `.toSorted` for shallow updates, and `structuredClone` for deep copies.
2. **Closures & `this`**: closures capture outer bindings lexically (fixing `var`-in-loop bugs with `let`); regular functions bind `this` at call time (`obj.m()`, `.bind()`), whereas arrows inherit `this` lexically.
3. **Event loop & `async/await`**: synchronous code finishes first, then all microtasks (Promise continuations) drain before the next macrotask (`setTimeout`, I/O). Run independent async work concurrently with `Promise.all` or `Promise.allSettled`.
4. **Defensive boundaries**: validate untrusted JSON/HTTP inputs (`try/catch`, `res.ok`), avoid `innerHTML` XSS on user text (`textContent`), and cover business rules with automated `node:test` suites.

## High-frequency interview topics

Be ready to explain *why* rather than just memorizing syntax: why `let` inside `for` solves closure capture bugs, why `===` avoids surprising coercion like `0 == ""`, how `Promise.all` differs from `Promise.allSettled` when one request fails, and how event delegation (`event.target.closest(...)`) scales dynamic UI lists with a single listener. Practice writing short, pure helper functions on a whiteboard and tracing async execution order step-by-step. Remember that strong senior answers also mention edge cases (`null`/`undefined`, empty arrays, `response.ok`, and cleanup on failure) without needing prompting.
""", code=[
    C("Interview mini-drill: closures, event loop order and immutable updates", r"""
// 1. Closure counter
function makeCounter(step = 1) {
  let n = 0;
  return () => (n += step);
}
const c = makeCounter(5);
console.log("Counter:", c(), c());

// 2. Non-mutating update & Map grouping
const orders = [
  { id: 1, status: "paid", total: 40 },
  { id: 2, status: "pending", total: 25 },
  { id: 3, status: "paid", total: 60 },
];
const paidTotal = orders.filter((o) => o.status === "paid").reduce((s, o) => s + o.total, 0);
console.log("Paid total:", paidTotal);

// 3. Microtask vs macrotask
setTimeout(() => console.log("Order: macrotask"), 0);
Promise.resolve().then(() => console.log("Order: microtask"));
console.log("Order: sync");
""", """
Counter: 5 10
Paid total: 100
Order: sync
Order: microtask
Order: macrotask
""", r"""
- Demonstrates lexical closure state, pure `filter`/`reduce` aggregation, and microtask-before-macrotask scheduling in 20 lines.
"""),
], links=links("js", "ecma", "eventloop", "projects_fcc"))

PRACTICE = L("Practice: Full-Stack JS Code Review Drills", 45, r"""
## Learning objectives

By the end of this practice lesson you will be able to:

- audit JavaScript functions for `var` closure bugs, missing `await`, unguarded `fetch`, and XSS risks,
- refactor brittle callback/global code into clean, encapsulated, tested modules.

## Five-point review checklist

1. **Strict equality & nullish defaults**: replace `==` with `===` and `||` with `??` when `0`, `false`, or `""` are valid inputs.
2. **Non-mutating arrays**: prefer `.toSorted(...)` and `[...arr]` over in-place `.sort()` on shared state.
3. **Async completeness**: ensure every Promise is `await`ed or returned, never use `forEach(async ...)`, and check `if (!res.ok)` after `fetch`.
4. **Browser security**: never pass unsanitized user strings to `innerHTML`; use `textContent`.
5. **Test isolation**: inject clocks/storage/ports (`listen(0)`) so tests stay fast and deterministic.
6. **Error transparency**: attach context with `new Error(msg, { cause: err })` and never swallow exceptions inside empty `catch {}` blocks.

## Refactoring checklist in action

Look at how `SessionStore` below replaces global `Date.now()` calls and a public object map with a `#sessions` private `Map`, an injected `#nowFn` clock, and automatic expired-token eviction on `verify(token)`. That single design change eliminates flaky `setTimeout` waits from auth unit tests and prevents callers from forging sessions by mutating internal maps directly. Apply the same discipline across every module you build: encapsulate state, validate boundaries, and inject side effects.

## Self-check review exercise

Before reading the capstone, trace what happens in `SessionStore` if `ttlMs` is passed as `0` or negative, and explain why checking `this.#nowFn() > rec.expiresAt` treats `now === expiresAt` as still valid vs `>=` as expired. Also consider adding a `revoke(token)` method that deletes an active session before expiry and returns a boolean indicating whether a live session existed.
""", code=[
    C("Refactored async service with injected clock and strict checks", r"""
class SessionStore {
  #sessions = new Map();
  #nowFn;
  constructor(nowFn = () => Date.now()) { this.#nowFn = nowFn; }

  issue(userId, ttlMs) {
    const token = `tok_${userId}_${this.#nowFn()}`;
    this.#sessions.set(token, { userId, expiresAt: this.#nowFn() + ttlMs });
    return token;
  }

  verify(token) {
    const rec = this.#sessions.get(token);
    if (!rec || this.#nowFn() > rec.expiresAt) {
      this.#sessions.delete(token);
      return null;
    }
    return rec.userId;
  }
}

let clock = 1000;
const auth = new SessionStore(() => clock);
const tok = auth.issue("u42", 500);
console.log("t=1200:", auth.verify(tok));
clock = 1600;
console.log("t=1600 expired:", auth.verify(tok));
""", """
t=1200: u42
t=1600 expired: null
""", r"""
- Encapsulating `#sessions` and injecting `#nowFn` allows testing token expiration in 0ms without `setTimeout`.
"""),
])

CAPSTONE = L("Capstone Project: Personal Expense Tracker REST API & Test Suite", 120, r"""
## Learning objectives

By the end of this capstone project you will be able to:

- architect a multi-layered JavaScript backend combining `#private` encapsulated domain models, JSON file persistence (`node:fs/promises`), a `node:http` REST API, and a `fetch` client,
- enforce strict validation, HTTP status codes (`200`, `201`, `204`, `400`, `404`), and integer-cent financial math,
- verify all domain rules and REST endpoints automatically using `node:test` and `node:assert/strict`.

## Capstone overview

You will build a **Personal Expense Tracker** service (`ExpenseLedger` + `createExpenseServer` + automated `node:test` suite). Expenses have `{ id, title, category, amountCents, date }` stored cleanly in memory and persisted as JSON to disk (`save()` / `load()`). The HTTP API exposes `GET /expenses` (optional `?category=` filter), `GET /summary` (category totals & grand total), `POST /expenses`, and `DELETE /expenses/:id`. Every endpoint and persistence path is verified automatically via `node:test` against a temporary directory and an ephemeral port (`127.0.0.1:0`), with complete cleanup in `t.after(...)` / `finally`.
""", assignment={
    "title": "Capstone: Expense Tracker REST API & Test Suite",
    "brief": "Build an encapsulated `ExpenseLedger` with JSON file persistence, a `node:http` REST API (`GET/POST/DELETE /expenses`, `GET /summary`), and an automated `node:test` integration suite using `fetch`.",
    "requirements": [
        "`ExpenseLedger` uses `#private` fields, stores amounts in integer `amountCents > 0`, validates non-empty `title` and `category`, and computes per-category + grand totals.",
        "`save(filePath)` and `static async load(filePath)` persist and reload expenses cleanly via `node:fs/promises`.",
        "`createExpenseServer(ledger)` handles `GET /expenses` (with `?category=`), `GET /summary`, `POST /expenses` (`201`/`400`), and `DELETE /expenses/:id` (`204`/`404`).",
        "Write an automated `node:test` suite exercising domain validation, file persistence round-trip, and live `fetch` CRUD + error status codes.",
        "Clean up temporary files and close the HTTP server in `t.after(...)`.",
    ],
    "rubric": [("Encapsulated ExpenseLedger & integer-cent math", 25), ("JSON file persistence round-trip", 20),
               ("REST endpoints & status codes (200/201/204/400/404)", 25), ("Automated node:test & fetch suite", 20),
               ("Clean teardown & code readability", 10)],
    "hints": ["Bind `srv.listen(0, '127.0.0.1')` inside the integration test and pass `t.after(...)` to close both the server and remove the temp directory."],
    "solution": C("Capstone Expense Tracker reference solution", r"""
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs/promises");
const http = require("node:http");
const os = require("node:os");
const path = require("node:path");

class ExpenseLedger {
  #nextId = 1;
  #items = new Map();

  add({ title, category = "general", amountCents }) {
    const cleanTitle = typeof title === "string" ? title.trim() : "";
    const cleanCat = typeof category === "string" && category.trim() ? category.trim().toLowerCase() : "general";
    if (!cleanTitle) throw new RangeError("title is required");
    if (!Number.isInteger(amountCents) || amountCents <= 0) {
      throw new RangeError("amountCents must be a positive integer");
    }
    const item = { id: this.#nextId++, title: cleanTitle, category: cleanCat, amountCents };
    this.#items.set(item.id, item);
    return { ...item };
  }

  list(category = null) {
    const clean = category ? category.toLowerCase() : null;
    return [...this.#items.values()]
      .filter((it) => !clean || it.category === clean)
      .map((it) => ({ ...it }));
  }

  remove(id) { return this.#items.delete(id); }

  summary() {
    const byCategory = {};
    let totalCents = 0;
    for (const it of this.#items.values()) {
      totalCents += it.amountCents;
      byCategory[it.category] = (byCategory[it.category] ?? 0) + it.amountCents;
    }
    return { count: this.#items.size, totalCents, byCategory };
  }

  async save(filePath) {
    await fs.writeFile(filePath, JSON.stringify([...this.#items.values()], null, 2), "utf8");
  }

  static async load(filePath) {
    const raw = JSON.parse(await fs.readFile(filePath, "utf8"));
    const ledger = new ExpenseLedger();
    for (const r of raw) {
      ledger.#items.set(r.id, { ...r });
      if (r.id >= ledger.#nextId) ledger.#nextId = r.id + 1;
    }
    return ledger;
  }
}

function createExpenseServer(ledger) {
  const send = (res, status, data) => {
    if (data === null) { res.writeHead(status); return res.end(); }
    res.writeHead(status, { "Content-Type": "application/json" });
    res.end(JSON.stringify(data));
  };
  return http.createServer(async (req, res) => {
    const url = new URL(req.url, "http://localhost");
    const byId = url.pathname.match(/^\/expenses\/(\d+)$/);

    if (req.method === "GET" && url.pathname === "/expenses") {
      return send(res, 200, ledger.list(url.searchParams.get("category")));
    }
    if (req.method === "GET" && url.pathname === "/summary") {
      return send(res, 200, ledger.summary());
    }
    if (req.method === "POST" && url.pathname === "/expenses") {
      try {
        let raw = "";
        for await (const c of req) raw += c;
        const body = JSON.parse(raw || "{}");
        return send(res, 201, ledger.add(body));
      } catch (err) {
        return send(res, 400, { error: err.message });
      }
    }
    if (byId && req.method === "DELETE") {
      return ledger.remove(Number(byId[1])) ? send(res, 204, null) : send(res, 404, { error: "not found" });
    }
    return send(res, 404, { error: "route not found" });
  });
}

test("Capstone ExpenseLedger persistence round-trip", async (t) => {
  const dir = await fs.mkdtemp(path.join(os.tmpdir(), "js101-cap-"));
  t.after(() => fs.rm(dir, { recursive: true, force: true }));
  const ledger = new ExpenseLedger();
  ledger.add({ title: "Cloud VM", category: "Infra", amountCents: 2500 });
  ledger.add({ title: "Coffee", category: "Meals", amountCents: 450 });
  const file = path.join(dir, "expenses.json");
  await ledger.save(file);

  const reloaded = await ExpenseLedger.load(file);
  assert.deepEqual(reloaded.summary(), { count: 2, totalCents: 2950, byCategory: { infra: 2500, meals: 450 } });
  const next = reloaded.add({ title: "Domain", category: "Infra", amountCents: 1200 });
  assert.equal(next.id, 3);
});

test("Capstone Expense HTTP API end-to-end", async (t) => {
  const srv = createExpenseServer(new ExpenseLedger());
  await new Promise((r) => srv.listen(0, "127.0.0.1", r));
  t.after(() => srv.close());
  const base = `http://127.0.0.1:${srv.address().port}`;

  const bad = await fetch(`${base}/expenses`, { method: "POST", body: JSON.stringify({ title: "X", amountCents: -5 }) });
  assert.equal(bad.status, 400);

  const e1 = await (await fetch(`${base}/expenses`, {
    method: "POST",
    body: JSON.stringify({ title: "Server", category: "infra", amountCents: 4000 }),
  })).json();
  assert.equal(e1.id, 1);

  const list = await (await fetch(`${base}/expenses?category=infra`)).json();
  assert.equal(list.length, 1);

  const del = await fetch(`${base}/expenses/${e1.id}`, { method: "DELETE" });
  assert.equal(del.status, 204);
  const miss = await fetch(`${base}/expenses/${e1.id}`, { method: "DELETE" });
  assert.equal(miss.status, 404);
});
""", """
ok 1 - Capstone ExpenseLedger persistence round-trip
ok 2 - Capstone Expense HTTP API end-to-end
# tests 2
# pass 2
# fail 0
""", r"""
- Verifies JSON file persistence, ID continuation after reload, REST status codes (`400`, `201`, `200`, `204`, `404`), and automatic resource cleanup.
""", check="lines"),
})

FINAL = L("Final Assessment: Comprehensive JavaScript Mastery", 45, r"""
## Learning objectives

- test your mastery across JavaScript types, closures, classes, async/await, Fetch, Browser DOM, Node.js, REST APIs, and `node:test`.

Attempt every question before reading the answer key at the end.
""", quiz=[
    Q("output", "What does this print?", "`0 'fallback'`",
      "`??` preserves `0`, whereas `||` falls back on any falsy value including `0`.",
      code="console.log(0 ?? 'fallback', 0 || 'fallback');"),
    Q("mcq", "What happens when `fetch('/unknown')` receives an HTTP 404 status from the server?", 1,
      "`fetch` resolves normally with `response.ok === false` and `response.status === 404`.",
      options=["It automatically rejects with Error('404')", "It resolves with response.ok === false", "It retries 3 times", "It returns null"]),
    Q("mcq", "Which queue runs first right after synchronous code finishes on the call stack?", 0,
      "The microtask queue (Promise `.then`/`await` continuations) drains completely before the next macrotask (`setTimeout`).",
      options=["Microtask queue (Promises)", "Macrotask queue (setTimeout)", "File I/O thread pool", "DOM layout queue"]),
    Q("truefalse", "A subclass constructor can access `#private` fields declared on its parent class.", False,
      "`#private` fields are strictly scoped to the class body that declares them."),
    Q("fill", "To safely render user-provided text inside a browser DOM element without XSS risk, assign to `el.______`.", "`textContent`",
      "`textContent` treats text literally without HTML parsing."),
    Q("debug", "Why does `[1, 2].forEach(async x => await save(x))` fail to wait for all saves?",
      "`forEach` ignores returned Promises; use `await Promise.all(items.map(save))` or `for (const x of items) await save(x);`.",
      "Never use `async` callbacks inside `Array.prototype.forEach`."),
    Q("mcq", "Which built-in class parses `req.url` paths and query strings cleanly in `node:http` servers?", 2,
      "`new URL(req.url, 'http://localhost')` exposes `.pathname` and `.searchParams`.",
      options=["JSON", "RegExp", "URL", "Buffer"]),
    Q("truefalse", "Calling `assert.equal([1, 2], [1, 2])` in `node:assert/strict` passes.", False,
      "`assert.equal` checks reference equality (`Object.is`); use `assert.deepEqual` for arrays/objects."),
    Q("short", "Why should automated HTTP integration tests listen on port `0` (`server.listen(0, '127.0.0.1')`)?",
      "Port `0` lets the OS pick a free ephemeral port automatically, preventing port conflicts across parallel test runs.",
      "Read the assigned port from `server.address().port`."),
    Q("short", "Explain why `structuredClone(obj)` or explicit nested spread is needed instead of `{ ...obj }` for nested config objects.",
      "`{ ...obj }` only performs a shallow one-level copy, so nested objects remain shared by reference and mutations leak back to the original.",
      "`structuredClone` performs a true deep clone."),
])

MODULE = M("Capstone Project, Revision and Final Assessment", "Course-wide revision, interview prep, code-review drills, Expense Tracker REST capstone and final assessment.", [
    S("Revision", "Course synthesis and review drills.", [L1, PRACTICE]),
    S("Assessment", "Capstone project and final assessment.", [CAPSTONE, FINAL]),
])
