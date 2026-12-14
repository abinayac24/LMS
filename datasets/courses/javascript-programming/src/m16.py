from h import C, L, M, Q, S, links

L1 = L("Building HTTP Servers with `node:http`", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- create an HTTP server with `http.createServer((req, res) => ...)` using only Node's built-in `node:http` module,
- parse request paths and query parameters safely using the `URL` class,
- read asynchronous request body chunks (`for await (const chunk of req)`) and parse JSON with defensive 400 error responses.

## Request and response lifecycle

Every HTTP request invokes your handler with `(req, res)`:
- **`req` (IncomingMessage)**: exposes `req.method` (`"GET"`, `"POST"`, ...), `req.url` (`"/items?page=2"`), `req.headers`, and is an async iterable stream of `Buffer` chunks for the request body.
- **`res` (ServerResponse)**: set status & headers with `res.writeHead(200, { "Content-Type": "application/json" })`, then write and finish with `res.end(body)`.

Always parse `req.url` with `new URL(req.url, "http://localhost")` rather than splitting strings manually — `URL` decodes query parameters (`url.searchParams.get("tag")`) and strips query strings from `url.pathname` cleanly!

## Real-world application and common mistakes

Minimal health endpoints, webhook receivers, and local dev proxies often run directly on `node:http` with zero npm dependencies, and understanding `req`/`res` streams makes Express and Fastify internals transparent.

- Forgetting `return;` after `res.end(...)` inside an `if` branch, causing Node to try sending a second response (`ERR_HTTP_HEADERS_SENT`).
- Calling `JSON.parse(body)` without `try/catch`, crashing the request or server on malformed JSON instead of returning `400 Bad Request`.
- Omitting `"Content-Type": "application/json"` response headers, causing strict clients or browsers to treat JSON payloads as plain text.
- Allowing unhandled promise rejections inside an `async` request listener without sending a `500` error response, leaving the client connection hanging until timeout.
""", code=[
    C("node:http server with URL parsing and JSON body helper", r"""
const http = require("node:http");

async function readJsonBody(req) {
  const chunks = [];
  for await (const chunk of req) chunks.push(chunk);
  const text = Buffer.concat(chunks).toString("utf8");
  return text ? JSON.parse(text) : {};
}

function sendJson(res, status, data) {
  res.writeHead(status, { "Content-Type": "application/json" });
  res.end(JSON.stringify(data));
}

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, "http://localhost");
  if (req.method === "GET" && url.pathname === "/greet") {
    const name = url.searchParams.get("name") || "World";
    return sendJson(res, 200, { message: `Hello, ${name}!` });
  }
  if (req.method === "POST" && url.pathname === "/echo") {
    try {
      const body = await readJsonBody(req);
      return sendJson(res, 201, { echoed: body });
    } catch {
      return sendJson(res, 400, { error: "Invalid JSON body" });
    }
  }
  return sendJson(res, 404, { error: "Not found" });
});

async function main() {
  await new Promise((r) => server.listen(0, "127.0.0.1", r));
  const base = `http://127.0.0.1:${server.address().port}`;
  try {
    console.log(await (await fetch(`${base}/greet?name=Asha`)).json());
    const bad = await fetch(`${base}/echo`, { method: "POST", body: "{oops" });
    console.log("Bad JSON status:", bad.status, await bad.json());
  } finally {
    server.close();
  }
}
main();
""", r"""
{ message: 'Hello, Asha!' }
Bad JSON status: 400 { error: 'Invalid JSON body' }
""", r"""
- `return sendJson(...)` guarantees execution stops right after sending a response.
- Malformed JSON triggers `400 Bad Request` cleanly without crashing the server.
"""),
], links=links("http", "httpmethods"))

L2 = L("Designing REST APIs: Resources, Status Codes and CRUD", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- design RESTful resource endpoints (`GET /tasks`, `POST /tasks`, `PATCH /tasks/:id`, `DELETE /tasks/:id`),
- choose accurate HTTP status codes (`200`, `201`, `204`, `400`, `404`, `409`),
- separate routing/HTTP serialization from an in-memory or storage-backed repository class.

## REST conventions at a glance

| Operation | HTTP Method & Path | Success Status | Failure Statuses |
|---|---|---|---|
| List collection | `GET /books` | `200 OK` | `400` (invalid filter) |
| Get one resource | `GET /books/:id` | `200 OK` | `404 Not Found` |
| Create resource | `POST /books` | `201 Created` | `400` (validation), `409` (conflict) |
| Partial update | `PATCH /books/:id` | `200 OK` | `400`, `404` |
| Delete resource | `DELETE /books/:id` | `204 No Content` (or `200`) | `404 Not Found` |

## Real-world application and common mistakes

Backend services (whether written with `node:http`, Express, or Fastify) keep HTTP parsing thin and delegate state transitions to pure repository/service functions. That makes business rules fast to unit-test and keeps status codes consistent. Always validate IDs and required fields at the HTTP edge (`400 Bad Request` for invalid syntax/fields, `404 Not Found` for absent resources, `409 Conflict` for duplicate keys). Never return `200 OK` with `{ "error": "Not found" }` — HTTP clients, caches, and monitoring tools rely on real `4xx`/`5xx` status codes! Also remember to send `204 No Content` with an empty body (`res.end()`) on successful deletes rather than returning a redundant JSON body, and handle trailing slashes or unknown routes consistently with JSON `404` responses so API consumers never receive unexpected HTML error pages. Verify URL-encoded query values (`?category=office%20supplies`) decode automatically through `url.searchParams.get(...)` without manual `decodeURIComponent` calls.
""", code=[
    C("In-memory REST CRUD router tested end-to-end with fetch", r"""
const http = require("node:http");

function createBooksApi() {
  let nextId = 1;
  const books = new Map();

  function send(res, code, body) {
    res.writeHead(code, { "Content-Type": "application/json" });
    res.end(body === null ? "" : JSON.stringify(body));
  }

  return http.createServer(async (req, res) => {
    const url = new URL(req.url, "http://localhost");
    const match = url.pathname.match(/^\/books\/(\d+)$/);

    if (req.method === "GET" && url.pathname === "/books") {
      return send(res, 200, [...books.values()]);
    }
    if (req.method === "POST" && url.pathname === "/books") {
      let raw = "";
      for await (const c of req) raw += c;
      const data = JSON.parse(raw || "{}");
      if (!data.title?.trim()) return send(res, 400, { error: "title required" });
      const book = { id: nextId++, title: data.title.trim() };
      books.set(book.id, book);
      return send(res, 201, book);
    }
    if (match) {
      const id = Number(match[1]);
      if (!books.has(id)) return send(res, 404, { error: "book not found" });
      if (req.method === "GET") return send(res, 200, books.get(id));
      if (req.method === "DELETE") {
        books.delete(id);
        res.writeHead(204);
        return res.end();
      }
    }
    return send(res, 404, { error: "route not found" });
  });
}

async function main() {
  const srv = createBooksApi();
  await new Promise((r) => srv.listen(0, "127.0.0.1", r));
  const base = `http://127.0.0.1:${srv.address().port}`;
  try {
    const created = await (await fetch(`${base}/books`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title: "Eloquent JS" }),
    })).json();
    console.log("Created:", created);
    console.log("List:", await (await fetch(`${base}/books`)).json());
    const del = await fetch(`${base}/books/${created.id}`, { method: "DELETE" });
    console.log("Delete status:", del.status);
    console.log("After delete status:", (await fetch(`${base}/books/${created.id}`)).status);
  } finally {
    srv.close();
  }
}
main();
""", r"""
Created: { id: 1, title: 'Eloquent JS' }
List: [ { id: 1, title: 'Eloquent JS' } ]
Delete status: 204
After delete status: 404
""", r"""
- `POST /books` returns `201 Created`, `DELETE /books/1` returns `204 No Content`, and a subsequent `GET /books/1` returns `404`.
"""),
], links=links("http", "fetch", "httpmethods"))

PRACTICE = L("Practice: HTTP Servers and REST APIs", 55, r"""
## Learning objectives

By the end of this practice lesson you will be able to:

- parse route parameters (`/users/:id`), query filters, and JSON bodies in `node:http`,
- return accurate HTTP error codes (`400`, `404`, `405`) and enforce body size limits,
- diagnose double-send `ERR_HTTP_HEADERS_SENT` bugs.

## Exercise 1 (beginner): Health & version endpoint

Add `GET /health` returning `{ status: "ok", node: process.version }`.

## Exercise 2 (intermediate): Query filtering on `GET /items?category=books`

Filter a collection by optional `category` query parameter using `url.searchParams.get("category")`.

## Exercise 3 (intermediate): `PATCH /items/:id` partial update

Validate updated fields (`price > 0`) and return `400` on invalid prices or `404` on unknown IDs.

## Exercise 4 (debugging): `ERR_HTTP_HEADERS_SENT`

```js
if (!item) {
  res.writeHead(404);
  res.end("missing");
  // BUG: forgot return! Falls through and calls res.writeHead(200) below!
}
res.writeHead(200);
res.end("ok");
```

Always `return` immediately after sending a response so handler execution cannot fall through to a second `writeHead` / `end`.

## Exercise 5 (advanced): Real-world scenario, body-size guard (413 Payload Too Large)

Reject oversized `POST` bodies exceeding `1024` bytes while reading chunks so malicious clients cannot exhaust server memory.

## Self-check challenge

Add `405 Method Not Allowed` handling when a client sends `PUT` or `POST` to `/items/1` (an existing resource path that only supports `GET` and `PATCH`), and test it with `fetch`. Also verify that sending invalid JSON with `Content-Type: application/json` returns `400` cleanly, and confirm `GET /items` with no query string returns every item in the store without filtering. Test updating an unknown item ID (`PATCH /items/999`) to ensure it returns `404 Not Found` before attempting to read or mutate fields, and check that `readLimitedJson` handles an empty request body gracefully by defaulting to `{}` instead of throwing a parse error during partial or empty-body HTTP requests.
""", code=[
    C("Solutions 2, 3 & 5: query filter, PATCH validation and size guard", r"""
const http = require("node:http");

async function readLimitedJson(req, maxBytes = 1024) {
  let total = 0;
  const chunks = [];
  for await (const c of req) {
    total += c.length;
    if (total > maxBytes) {
      const err = new Error("Payload too large");
      err.status = 413;
      throw err;
    }
    chunks.push(c);
  }
  try {
    return JSON.parse(Buffer.concat(chunks).toString("utf8") || "{}");
  } catch {
    const err = new Error("Invalid JSON");
    err.status = 400;
    throw err;
  }
}

const items = new Map([
  [1, { id: 1, name: "Desk", category: "office", price: 150 }],
  [2, { id: 2, name: "Mouse", category: "tech", price: 25 }],
]);

const srv = http.createServer(async (req, res) => {
  const url = new URL(req.url, "http://localhost");
  const send = (code, data) => {
    res.writeHead(code, { "Content-Type": "application/json" });
    res.end(JSON.stringify(data));
  };
  if (req.method === "GET" && url.pathname === "/items") {
    const cat = url.searchParams.get("category");
    const list = [...items.values()].filter((i) => !cat || i.category === cat);
    return send(200, list);
  }
  const m = url.pathname.match(/^\/items\/(\d+)$/);
  if (req.method === "PATCH" && m) {
    const item = items.get(Number(m[1]));
    if (!item) return send(404, { error: "not found" });
    try {
      const patch = await readLimitedJson(req, 256);
      if (patch.price !== undefined && (typeof patch.price !== "number" || patch.price <= 0)) {
        return send(400, { error: "price must be > 0" });
      }
      if (patch.price !== undefined) item.price = patch.price;
      return send(200, item);
    } catch (err) {
      return send(err.status || 400, { error: err.message });
    }
  }
  return send(404, { error: "route not found" });
});

async function main() {
  await new Promise((r) => srv.listen(0, "127.0.0.1", r));
  const base = `http://127.0.0.1:${srv.address().port}`;
  try {
    console.log("Tech items:", await (await fetch(`${base}/items?category=tech`)).json());
    const patch = await fetch(`${base}/items/2`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ price: 29 }),
    });
    console.log("Patched:", patch.status, await patch.json());
    const huge = await fetch(`${base}/items/2`, {
      method: "PATCH",
      body: JSON.stringify({ note: "x".repeat(400) }),
    });
    console.log("Oversized status:", huge.status, await huge.json());
  } finally {
    srv.close();
  }
}
main();
""", r"""
Tech items: [ { id: 2, name: 'Mouse', category: 'tech', price: 25 } ]
Patched: 200 { id: 2, name: 'Mouse', category: 'tech', price: 29 }
Oversized status: 413 { error: 'Payload too large' }
""", r"""
- Rejecting bodies > 256 bytes returns HTTP `413 Payload Too Large` before allocating large buffers.
"""),
])

QUIZ = L("Quiz: HTTP Servers and REST APIs", 20, r"""
## Learning objectives

- check your understanding of `node:http`, `URL` query parsing, HTTP methods, status codes, and body streaming.

Answer every question before checking the answer key below.
""", quiz=[
    Q("mcq", "Which HTTP status code should a `POST` endpoint return when it successfully creates a new resource?", 1,
      "`201 Created` communicates that a new resource was created; `200 OK` is for general reads/updates.",
      options=["200 OK", "201 Created", "204 No Content", "400 Bad Request"]),
    Q("truefalse", "Returning `200 OK` with `{ \"error\": \"User not found\" }` is recommended REST API practice.", False,
      "Missing resources should return `404 Not Found` so HTTP clients and monitors distinguish failures from successes."),
    Q("fill", "Which built-in JavaScript class cleanly splits `req.url` into `.pathname` and `.searchParams`?", "`URL`",
      "`new URL(req.url, 'http://localhost')` parses paths and decoded query parameters reliably."),
    Q("mcq", "What causes `Error [ERR_HTTP_HEADERS_SENT]: Cannot set headers after they are sent to the client`?", 2,
      "Calling `res.writeHead()` or `res.end()` a second time after a response has already finished (often from a missing `return`).",
      options=["Sending JSON larger than 1 KB", "Using async/await in createServer", "Forgetting `return` after `res.end(...)` and writing a second response", "Using DELETE instead of GET"]),
    Q("debug", "Why must `readJsonBody(req)` enforce a maximum byte limit on incoming request chunks?",
      "Without a cap, a client sending gigabytes of data would exhaust server memory and crash the process (DoS).",
      "Abort and respond with `413 Payload Too Large` when byte count exceeds the limit."),
    Q("mcq", "Which status code is standard for a successful `DELETE /items/5` with an empty response body?", 2,
      "`204 No Content` indicates success with no body payload.",
      options=["201", "202", "204", "304"]),
    Q("short", "Why is separating REST routing from domain/repository functions beneficial?",
      "Domain logic can be unit-tested directly without spinning up sockets, and the same logic can be reused by CLI tools or different web frameworks.",
      "Keep HTTP handlers thin."),
])

ASSIGN = L("Assignment: Notes & Tag REST API Server", 55, r"""
## Learning objectives

- build a complete REST API server using `node:http` supporting `GET`, `POST`, `PATCH`, and `DELETE`,
- validate JSON payloads, enforce `400`/`404` responses, and support `?tag=...` filtering,
- verify every endpoint end-to-end against a live ephemeral local server using `fetch`.

## Design notes and edge cases

Create `createNotesServer()` managing notes `{ id, title, tag, pinned }` in a `Map`. Validate that `POST /notes` requires a non-empty `title` (`400` otherwise) and defaults `tag` to `"general"` and `pinned` to `false`. Support `GET /notes?tag=work`, `PATCH /notes/:id` (toggling `pinned` or updating `title`), `DELETE /notes/:id` (`204`), and run a full `fetch` client walkthrough covering happy paths and `400`/`404` edge cases.
""", assignment={
    "title": "Notes & Tag REST API",
    "brief": "Implement a `node:http` REST server for `/notes` supporting create, list with `?tag=` filter, partial `PATCH`, `DELETE`, and full `fetch` verification.",
    "requirements": [
        "`POST /notes` validates non-empty `title`, returns `201 Created`, and `400` on invalid JSON or blank title.",
        "`GET /notes` returns all notes, or filters by `?tag=...` when provided.",
        "`PATCH /notes/:id` updates `title`/`pinned` (`200`), returning `404` if ID is unknown.",
        "`DELETE /notes/:id` removes the note and returns `204`, or `404` if missing.",
        "Exercise all routes (including 400 and 404 cases) in an async client test and close the server in `finally`.",
    ],
    "rubric": [("GET/POST/PATCH/DELETE routing", 30), ("Payload & JSON error handling (400/404)", 25),
               ("Query parameter filtering (?tag=)", 15), ("End-to-end fetch verification", 20),
               ("Clean server shutdown & structure", 10)],
    "hints": ["Keep `createNotesServer()` separate from the `main()` test runner so the server factory stays reusable."],
    "solution": C("Notes REST API reference solution", r"""
const http = require("node:http");

function createNotesServer() {
  let nextId = 1;
  const notes = new Map();

  const send = (res, status, data) => {
    if (data === null) {
      res.writeHead(status);
      res.end();
      return;
    }
    res.writeHead(status, { "Content-Type": "application/json" });
    res.end(JSON.stringify(data));
  };

  async function readJson(req) {
    let raw = "";
    for await (const c of req) raw += c;
    return JSON.parse(raw || "{}");
  }

  return http.createServer(async (req, res) => {
    const url = new URL(req.url, "http://localhost");
    const byId = url.pathname.match(/^\/notes\/(\d+)$/);

    if (req.method === "GET" && url.pathname === "/notes") {
      const tag = url.searchParams.get("tag");
      const list = [...notes.values()].filter((n) => !tag || n.tag === tag);
      return send(res, 200, list);
    }

    if (req.method === "POST" && url.pathname === "/notes") {
      let body;
      try {
        body = await readJson(req);
      } catch {
        return send(res, 400, { error: "invalid json" });
      }
      const title = typeof body.title === "string" ? body.title.trim() : "";
      if (!title) return send(res, 400, { error: "title is required" });
      const note = {
        id: nextId++,
        title,
        tag: typeof body.tag === "string" && body.tag.trim() ? body.tag.trim() : "general",
        pinned: Boolean(body.pinned),
      };
      notes.set(note.id, note);
      return send(res, 201, note);
    }

    if (byId) {
      const id = Number(byId[1]);
      const existing = notes.get(id);
      if (!existing) return send(res, 404, { error: "note not found" });

      if (req.method === "PATCH") {
        let patch;
        try {
          patch = await readJson(req);
        } catch {
          return send(res, 400, { error: "invalid json" });
        }
        if (patch.title !== undefined) existing.title = String(patch.title).trim();
        if (patch.pinned !== undefined) existing.pinned = Boolean(patch.pinned);
        return send(res, 200, existing);
      }
      if (req.method === "DELETE") {
        notes.delete(id);
        return send(res, 204, null);
      }
    }
    return send(res, 404, { error: "route not found" });
  });
}

async function main() {
  const srv = createNotesServer();
  await new Promise((r) => srv.listen(0, "127.0.0.1", r));
  const base = `http://127.0.0.1:${srv.address().port}`;
  try {
    const bad = await fetch(`${base}/notes`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title: "   " }),
    });
    console.log("Blank title:", bad.status, await bad.json());

    const n1 = await (await fetch(`${base}/notes`, {
      method: "POST",
      body: JSON.stringify({ title: "Ship API", tag: "work" }),
    })).json();
    await fetch(`${base}/notes`, {
      method: "POST",
      body: JSON.stringify({ title: "Buy milk", tag: "home" }),
    });
    console.log("Filter work:", await (await fetch(`${base}/notes?tag=work`)).json());

    const patched = await (await fetch(`${base}/notes/${n1.id}`, {
      method: "PATCH",
      body: JSON.stringify({ pinned: true }),
    })).json();
    console.log("Patched:", patched);

    const del = await fetch(`${base}/notes/${n1.id}`, { method: "DELETE" });
    const missing = await fetch(`${base}/notes/${n1.id}`, { method: "DELETE" });
    console.log("Delete statuses:", del.status, missing.status);
  } finally {
    srv.close();
  }
}
main();
""", r"""
Blank title: 400 { error: 'title is required' }
Filter work: [ { id: 1, title: 'Ship API', tag: 'work', pinned: false } ]
Patched: { id: 1, title: 'Ship API', tag: 'work', pinned: true }
Delete statuses: 204 404
""", r"""
- Verifies `400` on blank title, `201` creation, `?tag=work` filtering, `PATCH` pinning, `204` delete, and `404` on second delete.
"""),
})

MODULE = M("HTTP Servers and REST APIs in Node.js", "node:http server creation, URL routing and query parsing, JSON request bodies, REST CRUD and status codes.", [
    S("Concepts", "HTTP servers and REST APIs.", [L1, L2]),
    S("Practice", "Graded exercises with solutions.", [PRACTICE]),
    S("Assessment", "Quiz and assignment.", [QUIZ, ASSIGN]),
])
