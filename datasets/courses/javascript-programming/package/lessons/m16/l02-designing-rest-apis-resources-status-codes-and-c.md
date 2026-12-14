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

#### Example: In-memory REST CRUD router tested end-to-end with fetch

```js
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
```

Expected output:

```text
Created: { id: 1, title: 'Eloquent JS' }
List: [ { id: 1, title: 'Eloquent JS' } ]
Delete status: 204
After delete status: 404
```

- `POST /books` returns `201 Created`, `DELETE /books/1` returns `204 No Content`, and a subsequent `GET /books/1` returns `404`.
