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

#### Example: node:http server with URL parsing and JSON body helper

```js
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
```

Expected output:

```text
{ message: 'Hello, Asha!' }
Bad JSON status: 400 { error: 'Invalid JSON body' }
```

- `return sendJson(...)` guarantees execution stops right after sending a response.
- Malformed JSON triggers `400 Bad Request` cleanly without crashing the server.
