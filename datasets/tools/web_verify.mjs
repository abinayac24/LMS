// Browser verification of every example of a web course (HTML/CSS/Bootstrap).
//   node datasets/tools/web_verify.mjs <verifyDir> [--only id1,id2] [--shots DIR]
// For each verify/<id>/ folder: loads the page in real Chrome at desktop (1280x800), tablet (768x1024) and
// mobile (375x700); fails on console errors, uncaught exceptions and failed requests; runs the example's JS
// assertions ("expect"); for "responsive" examples requires no horizontal scrolling on mobile.
// Bootstrap CDN files are served from a local cache (downloaded once) so runs are fast and repeatable.
import { createRequire } from "node:module";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import http from "node:http";
import { fileURLToPath } from "node:url";
const here = path.dirname(fileURLToPath(import.meta.url));
const require = createRequire(path.resolve(here, "../../e2e/package.json"));
const { chromium } = require("@playwright/test");

const args = process.argv.slice(2);
const dir = path.resolve(args[0]);
const only = args.includes("--only") ? args[args.indexOf("--only") + 1].split(",") : null;
const shots = args.includes("--shots") ? path.resolve(args[args.indexOf("--shots") + 1]) : null;
const VP = { desktop: { width: 1280, height: 800 }, tablet: { width: 768, height: 1024 }, mobile: { width: 375, height: 700 } };
const CACHE = path.resolve(process.env.WEB_VERIFY_CACHE || path.join(os.tmpdir(), "agnohire-web-verify-cdn"));
fs.mkdirSync(CACHE, { recursive: true });

async function cdn(route) {
  const u = new URL(route.request().url());
  const f = path.join(CACHE, u.host + u.pathname.replace(/[^a-zA-Z0-9._-]/g, "_"));
  if (!fs.existsSync(f)) {
    const r = await fetch(u.href);
    if (!r.ok) return route.abort();
    fs.writeFileSync(f, Buffer.from(await r.arrayBuffer()));
  }
  const ct = u.pathname.endsWith(".css") ? "text/css" : u.pathname.endsWith(".js") ? "text/javascript" : "application/octet-stream";
  return route.fulfill({ body: fs.readFileSync(f), contentType: ct, headers: { "access-control-allow-origin": "*" } });
}

function wrap(js) {
  // an assertion is an expression, or a function body containing `return`
  return `(async () => { const js = ${JSON.stringify(js)}; let f; try { f = new Function("return (async () => (" + js + "))()"); } catch (e) { f = new Function("return (async () => {" + js + "})()"); } return await f(); })()`;
}

const MIME = { ".html": "text/html", ".css": "text/css", ".js": "text/javascript", ".json": "application/json", ".vtt": "text/vtt", ".png": "image/png", ".jpg": "image/jpeg", ".webm": "video/webm", ".wav": "audio/wav", ".txt": "text/plain", ".svg": "image/svg+xml" };
// examples are served over local HTTP, like a real site (some features, e.g. caption tracks, do not work from file://)
const server = http.createServer((req, res) => {
  if (req.url === "/favicon.ico") { res.writeHead(204); return res.end(); }
  const f = path.join(dir, decodeURIComponent(req.url.split("?")[0]));
  if (!f.startsWith(dir) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { res.writeHead(404); return res.end(); }
  const buf = fs.readFileSync(f); const range = req.headers.range;
  const type = { "content-type": MIME[path.extname(f)] || "application/octet-stream", "accept-ranges": "bytes" };
  if (range) { const m = /bytes=(\d*)-(\d*)/.exec(range); const a = Number(m[1] || 0), b = m[2] ? Number(m[2]) : buf.length - 1; res.writeHead(206, { ...type, "content-range": `bytes ${a}-${b}/${buf.length}`, "content-length": b - a + 1 }); return res.end(buf.subarray(a, b + 1)); }
  res.writeHead(200, { ...type, "content-length": buf.length }); res.end(buf);
});
await new Promise((r) => server.listen(0, "127.0.0.1", r));
const BASE = `http://127.0.0.1:${server.address().port}`;
const browser = await chromium.launch({ channel: "chrome" });
const results = [];
const ids = fs.readdirSync(dir).filter((d) => fs.existsSync(path.join(dir, d, "meta.json"))).filter((d) => !only || only.includes(d)).sort();
for (const id of ids) {
  const meta = JSON.parse(fs.readFileSync(path.join(dir, id, "meta.json"), "utf8"));
  const problems = [];
  const files = [meta.file, ...(meta.also || [])];
  const checks = meta.expect.map((e) => (typeof e === "string" ? { js: e, at: "desktop", file: meta.file } : { at: "desktop", file: meta.file, ...e }));
  for (const [vname, vp] of Object.entries(VP)) {
    for (const file of files) {
      const ctx = await browser.newContext({ viewport: vp });
      const page = await ctx.newPage();
      const errs = [];
      page.on("console", (m) => { if (m.type() === "error") errs.push("console: " + m.text()); });
      page.on("pageerror", (e) => errs.push("exception: " + e.message));
      page.on("requestfailed", (r) => errs.push("request failed: " + r.url().slice(0, 100)));
      await page.route(/^https:\/\/cdn\.jsdelivr\.net\//, cdn);
      try {
        await page.goto(`${BASE}/${id}/${file}`, { waitUntil: "load" });
        await page.waitForTimeout(150);
        const url = `${BASE}/${id}/${file}`;
        for (const c of checks.filter((c) => c.at === vname && c.file === file)) {
          try {
            await page.goto(url, { waitUntil: "load" }); // every assertion starts from a fresh page
            await page.waitForTimeout(100);
            const r = await page.evaluate(wrap(c.js));
            if (!r) problems.push(`${vname}/${file}: assertion returned ${JSON.stringify(r)}: ${c.js.slice(0, 90)}`);
          } catch (e) { problems.push(`${vname}/${file}: assertion threw ${String(e.message).slice(0, 120)}: ${c.js.slice(0, 80)}`); }
        }
        if (meta.responsive && vname === "mobile" && file === meta.file) {
          const o = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
          if (o > 1) problems.push(`mobile/${file}: horizontal overflow of ${o}px`);
        }
        if (shots) {
          fs.mkdirSync(shots, { recursive: true });
          await page.screenshot({ path: path.join(shots, `${id}-${vname}.png`), fullPage: false });
        }
      } catch (e) { problems.push(`${vname}/${file}: load failed ${String(e.message).slice(0, 100)}`); }
      if (!meta.expect_fail) for (const e of [...new Set(errs)]) problems.push(`${vname}/${file}: ${e}`);
      await ctx.close();
    }
  }
  results.push({ id, ok: problems.length === 0, assertions: checks.length, problems });
  if (problems.length) console.log(`FAIL ${id}\n  ` + problems.join("\n  "));
}
await browser.close();
server.close();
const bad = results.filter((r) => !r.ok);
fs.writeFileSync(path.join(dir, "results.json"), JSON.stringify({ at: new Date().toISOString(), total: results.length, passed: results.length - bad.length, failed: bad.length, assertions: results.reduce((a, r) => a + r.assertions, 0), results }, null, 1));
console.log(`examples ${results.length}  passed ${results.length - bad.length}  failed ${bad.length}  assertions ${results.reduce((a, r) => a + r.assertions, 0)}`);
process.exit(bad.length ? 1 : 0);
