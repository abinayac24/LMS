## Learning objectives

By the end of this capstone project you will be able to:

- architect a multi-layered JavaScript backend combining `#private` encapsulated domain models, JSON file persistence (`node:fs/promises`), a `node:http` REST API, and a `fetch` client,
- enforce strict validation, HTTP status codes (`200`, `201`, `204`, `400`, `404`), and integer-cent financial math,
- verify all domain rules and REST endpoints automatically using `node:test` and `node:assert/strict`.

## Capstone overview

You will build a **Personal Expense Tracker** service (`ExpenseLedger` + `createExpenseServer` + automated `node:test` suite). Expenses have `{ id, title, category, amountCents, date }` stored cleanly in memory and persisted as JSON to disk (`save()` / `load()`). The HTTP API exposes `GET /expenses` (optional `?category=` filter), `GET /summary` (category totals & grand total), `POST /expenses`, and `DELETE /expenses/:id`. Every endpoint and persistence path is verified automatically via `node:test` against a temporary directory and an ephemeral port (`127.0.0.1:0`), with complete cleanup in `t.after(...)` / `finally`.

## Assignment: Capstone: Expense Tracker REST API & Test Suite

Build an encapsulated `ExpenseLedger` with JSON file persistence, a `node:http` REST API (`GET/POST/DELETE /expenses`, `GET /summary`), and an automated `node:test` integration suite using `fetch`.

### Requirements

1. `ExpenseLedger` uses `#private` fields, stores amounts in integer `amountCents > 0`, validates non-empty `title` and `category`, and computes per-category + grand totals.
2. `save(filePath)` and `static async load(filePath)` persist and reload expenses cleanly via `node:fs/promises`.
3. `createExpenseServer(ledger)` handles `GET /expenses` (with `?category=`), `GET /summary`, `POST /expenses` (`201`/`400`), and `DELETE /expenses/:id` (`204`/`404`).
4. Write an automated `node:test` suite exercising domain validation, file persistence round-trip, and live `fetch` CRUD + error status codes.
5. Clean up temporary files and close the HTTP server in `t.after(...)`.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Encapsulated ExpenseLedger & integer-cent math | 25 |
| JSON file persistence round-trip | 20 |
| REST endpoints & status codes (200/201/204/400/404) | 25 |
| Automated node:test & fetch suite | 20 |
| Clean teardown & code readability | 10 |

### Hints

- Bind `srv.listen(0, '127.0.0.1')` inside the integration test and pass `t.after(...)` to close both the server and remove the temp directory.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Capstone Expense Tracker reference solution

```js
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
```

Expected output:

```text
ok 1 - Capstone ExpenseLedger persistence round-trip
ok 2 - Capstone Expense HTTP API end-to-end
# tests 2
# pass 2
# fail 0
```

- Verifies JSON file persistence, ID continuation after reload, REST status codes (`400`, `201`, `200`, `204`, `404`), and automatic resource cleanup.
