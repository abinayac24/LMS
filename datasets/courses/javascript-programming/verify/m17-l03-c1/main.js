const test = require("node:test");
const assert = require("node:assert/strict");
const http = require("node:http");

const slugify = (s) => s.toLowerCase().trim().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");

test("slugify normalizes punctuation and whitespace", () => {
  assert.equal(slugify("  Hello, World! 2026 "), "hello-world-2026");
  assert.equal(slugify("---JS---"), "js");
});

test("async cache calls loader once per key", async (t) => {
  const loader = t.mock.fn(async (k) => `val:${k}`);
  const cache = new Map();
  async function get(k) {
    if (!cache.has(k)) cache.set(k, await loader(k));
    return cache.get(k);
  }
  assert.equal(await get("x"), "val:x");
  assert.equal(await get("x"), "val:x");
  assert.equal(loader.mock.callCount(), 1);
});

test.describe("isolated cart", () => {
  let cart;
  test.beforeEach(() => { cart = []; });
  test("adds item", () => { cart.push("pen"); assert.equal(cart.length, 1); });
  test("starts empty", () => { assert.equal(cart.length, 0); });
});

test("HTTP endpoint integration check", async (t) => {
  const srv = http.createServer((req, res) => {
    res.writeHead(req.url === "/ok" ? 200 : 404, { "Content-Type": "application/json" });
    res.end(JSON.stringify({ ok: req.url === "/ok" }));
  });
  await new Promise((r) => srv.listen(0, "127.0.0.1", r));
  t.after(() => srv.close());
  const base = `http://127.0.0.1:${srv.address().port}`;
  const r1 = await fetch(`${base}/ok`);
  assert.equal(r1.status, 200);
  assert.deepEqual(await r1.json(), { ok: true });
});
