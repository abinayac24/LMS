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
