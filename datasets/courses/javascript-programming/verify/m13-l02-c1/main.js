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
