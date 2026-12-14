const http = require("node:http");

async function fetchJson(url, opts) {
  const res = await fetch(url, opts);
  if (!res.ok) {
    const err = new Error(`HTTP ${res.status}`);
    err.status = res.status;
    throw err;
  }
  return res.json();
}

async function fetchWithRetry(url, retries = 2) {
  for (let attempt = 0; attempt <= retries; attempt++) {
    try {
      return await fetchJson(url);
    } catch (err) {
      if ((err.status && err.status < 500) || attempt === retries) throw err;
    }
  }
}

let flakyCalls = 0;
const server = http.createServer((req, res) => {
  if (req.url.startsWith("/users/")) {
    const id = req.url.split("/")[2];
    res.writeHead(200, { "Content-Type": "application/json" });
    res.end(JSON.stringify({ id: Number(id) }));
  } else if (req.url === "/flaky") {
    flakyCalls++;
    if (flakyCalls < 2) {
      res.writeHead(503);
      res.end("busy");
    } else {
      res.writeHead(200, { "Content-Type": "application/json" });
      res.end(JSON.stringify({ ok: true, attempts: flakyCalls }));
    }
  } else {
    res.writeHead(404);
    res.end("not found");
  }
});

async function main() {
  await new Promise((r) => server.listen(0, "127.0.0.1", r));
  const base = `http://127.0.0.1:${server.address().port}`;
  try {
    const users = await Promise.all([1, 2, 3].map((id) => fetchJson(`${base}/users/${id}`)));
    console.log("Ex3 parallel users:", users);

    const doubled = await Promise.all([1, 2, 3].map(async (n) => n * 10));
    console.log("Ex4 fixed:", doubled);

    console.log("Ex5 retry 503->200:", await fetchWithRetry(`${base}/flaky`, 2));
    try {
      await fetchWithRetry(`${base}/nope`, 2);
    } catch (err) {
      console.log("Ex5 404 did not retry:", err.message);
    }
  } finally {
    server.close();
  }
}
main();
