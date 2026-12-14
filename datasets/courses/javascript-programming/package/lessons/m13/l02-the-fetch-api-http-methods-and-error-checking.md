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

#### Example: Live fetch GET/POST against a local in-process HTTP server

```js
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
```

Expected output:

```text
GET /api/ping: 200 { ok: true, service: 'js-101' }
POST /api/echo: 201 { received: 'HELLO FETCH' }
Handled HTTP error: 404 { error: 'Not found' }
```

- Binding port `0` lets the OS pick a free ephemeral port on `127.0.0.1`, so `fetch()` runs offline inside a sandboxed container cleanly.
- `r3.ok` is `false` on HTTP 404 even though `fetch` resolved without throwing.
