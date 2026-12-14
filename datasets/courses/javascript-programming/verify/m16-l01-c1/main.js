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
