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
