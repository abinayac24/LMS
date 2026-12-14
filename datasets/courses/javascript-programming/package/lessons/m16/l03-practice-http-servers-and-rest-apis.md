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

#### Example: Solutions 2, 3 & 5: query filter, PATCH validation and size guard

```js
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
```

Expected output:

```text
Tech items: [ { id: 2, name: 'Mouse', category: 'tech', price: 25 } ]
Patched: 200 { id: 2, name: 'Mouse', category: 'tech', price: 29 }
Oversized status: 413 { error: 'Payload too large' }
```

- Rejecting bodies > 256 bytes returns HTTP `413 Payload Too Large` before allocating large buffers.
