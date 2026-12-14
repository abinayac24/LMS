## Learning objectives

- build a complete REST API server using `node:http` supporting `GET`, `POST`, `PATCH`, and `DELETE`,
- validate JSON payloads, enforce `400`/`404` responses, and support `?tag=...` filtering,
- verify every endpoint end-to-end against a live ephemeral local server using `fetch`.

## Design notes and edge cases

Create `createNotesServer()` managing notes `{ id, title, tag, pinned }` in a `Map`. Validate that `POST /notes` requires a non-empty `title` (`400` otherwise) and defaults `tag` to `"general"` and `pinned` to `false`. Support `GET /notes?tag=work`, `PATCH /notes/:id` (toggling `pinned` or updating `title`), `DELETE /notes/:id` (`204`), and run a full `fetch` client walkthrough covering happy paths and `400`/`404` edge cases.

## Assignment: Notes & Tag REST API

Implement a `node:http` REST server for `/notes` supporting create, list with `?tag=` filter, partial `PATCH`, `DELETE`, and full `fetch` verification.

### Requirements

1. `POST /notes` validates non-empty `title`, returns `201 Created`, and `400` on invalid JSON or blank title.
2. `GET /notes` returns all notes, or filters by `?tag=...` when provided.
3. `PATCH /notes/:id` updates `title`/`pinned` (`200`), returning `404` if ID is unknown.
4. `DELETE /notes/:id` removes the note and returns `204`, or `404` if missing.
5. Exercise all routes (including 400 and 404 cases) in an async client test and close the server in `finally`.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| GET/POST/PATCH/DELETE routing | 30 |
| Payload & JSON error handling (400/404) | 25 |
| Query parameter filtering (?tag=) | 15 |
| End-to-end fetch verification | 20 |
| Clean server shutdown & structure | 10 |

### Hints

- Keep `createNotesServer()` separate from the `main()` test runner so the server factory stays reusable.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Notes REST API reference solution

```js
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
```

Expected output:

```text
Blank title: 400 { error: 'title is required' }
Filter work: [ { id: 1, title: 'Ship API', tag: 'work', pinned: false } ]
Patched: { id: 1, title: 'Ship API', tag: 'work', pinned: true }
Delete statuses: 204 404
```

- Verifies `400` on blank title, `201` creation, `?tag=work` filtering, `PATCH` pinning, `204` delete, and `404` on second delete.
