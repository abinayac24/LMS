const http = require("node:http");

function createNotesServer() {
  let nextId = 1;
  const notes = new Map();

  const send = (res, status, data) => {
    if (data === null) {
      res.writeHead(status);
      res.end();
      return;
    }
    res.writeHead(status, { "Content-Type": "application/json" });
    res.end(JSON.stringify(data));
  };

  async function readJson(req) {
    let raw = "";
    for await (const c of req) raw += c;
    return JSON.parse(raw || "{}");
  }

  return http.createServer(async (req, res) => {
    const url = new URL(req.url, "http://localhost");
    const byId = url.pathname.match(/^\/notes\/(\d+)$/);

    if (req.method === "GET" && url.pathname === "/notes") {
      const tag = url.searchParams.get("tag");
      const list = [...notes.values()].filter((n) => !tag || n.tag === tag);
      return send(res, 200, list);
    }

    if (req.method === "POST" && url.pathname === "/notes") {
      let body;
      try {
        body = await readJson(req);
      } catch {
        return send(res, 400, { error: "invalid json" });
      }
      const title = typeof body.title === "string" ? body.title.trim() : "";
      if (!title) return send(res, 400, { error: "title is required" });
      const note = {
        id: nextId++,
        title,
        tag: typeof body.tag === "string" && body.tag.trim() ? body.tag.trim() : "general",
        pinned: Boolean(body.pinned),
      };
      notes.set(note.id, note);
      return send(res, 201, note);
    }

    if (byId) {
      const id = Number(byId[1]);
      const existing = notes.get(id);
      if (!existing) return send(res, 404, { error: "note not found" });

      if (req.method === "PATCH") {
        let patch;
        try {
          patch = await readJson(req);
        } catch {
          return send(res, 400, { error: "invalid json" });
        }
        if (patch.title !== undefined) existing.title = String(patch.title).trim();
        if (patch.pinned !== undefined) existing.pinned = Boolean(patch.pinned);
        return send(res, 200, existing);
      }
      if (req.method === "DELETE") {
        notes.delete(id);
        return send(res, 204, null);
      }
    }
    return send(res, 404, { error: "route not found" });
  });
}

async function main() {
  const srv = createNotesServer();
  await new Promise((r) => srv.listen(0, "127.0.0.1", r));
  const base = `http://127.0.0.1:${srv.address().port}`;
  try {
    const bad = await fetch(`${base}/notes`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title: "   " }),
    });
    console.log("Blank title:", bad.status, await bad.json());

    const n1 = await (await fetch(`${base}/notes`, {
      method: "POST",
      body: JSON.stringify({ title: "Ship API", tag: "work" }),
    })).json();
    await fetch(`${base}/notes`, {
      method: "POST",
      body: JSON.stringify({ title: "Buy milk", tag: "home" }),
    });
    console.log("Filter work:", await (await fetch(`${base}/notes?tag=work`)).json());

    const patched = await (await fetch(`${base}/notes/${n1.id}`, {
      method: "PATCH",
      body: JSON.stringify({ pinned: true }),
    })).json();
    console.log("Patched:", patched);

    const del = await fetch(`${base}/notes/${n1.id}`, { method: "DELETE" });
    const missing = await fetch(`${base}/notes/${n1.id}`, { method: "DELETE" });
    console.log("Delete statuses:", del.status, missing.status);
  } finally {
    srv.close();
  }
}
main();
