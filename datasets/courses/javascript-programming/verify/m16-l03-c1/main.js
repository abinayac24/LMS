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
