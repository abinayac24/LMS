// One-time generator for the small, original media files used by the HTML-101 examples (no third-party media).
//   node datasets/tools/make_web_assets.mjs   -> datasets/tools/web_assets/{campus.png,campus-small.png,campus.jpg,clip.webm}
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
const here = path.dirname(fileURLToPath(import.meta.url));
const require = createRequire(path.resolve(here, "../../e2e/package.json"));
const { chromium } = require("@playwright/test");
const out = path.join(here, "web_assets");
const browser = await chromium.launch({ channel: "chrome" });
const page = await browser.newPage();
const draw = `
function draw(c, w, h, label){ c.width=w; c.height=h; const g=c.getContext('2d');
  const gr=g.createLinearGradient(0,0,w,h); gr.addColorStop(0,'#0b5394'); gr.addColorStop(1,'#38a3a5'); g.fillStyle=gr; g.fillRect(0,0,w,h);
  g.fillStyle='#ffd166'; g.beginPath(); g.arc(w*0.8,h*0.25,h*0.12,0,7); g.fill();
  g.fillStyle='#1b4332'; g.fillRect(0,h*0.75,w,h*0.25);
  g.fillStyle='#ffffff'; g.fillRect(w*0.2,h*0.4,w*0.4,h*0.35); g.fillStyle='#c1121f'; g.beginPath(); g.moveTo(w*0.17,h*0.4); g.lineTo(w*0.4,h*0.22); g.lineTo(w*0.63,h*0.4); g.fill();
  g.fillStyle='#0b5394'; g.fillRect(w*0.36,h*0.55,w*0.08,h*0.2);
  g.fillStyle='#fff'; g.font='bold '+Math.round(h*0.09)+'px sans-serif'; g.fillText(label,w*0.04,h*0.93); }`;
await page.setContent("<canvas id=c></canvas>");
const get = async (type, w, h, label, q) => page.evaluate(async ([draw, type, w, h, label, q]) => { eval(draw); const c = document.getElementById("c"); draw_(c, w, h, label); return c.toDataURL(type, q); }, [draw.replace("function draw(", "window.draw_ = function("), type, w, h, label, q]);
for (const [name, type, w, h, label, q] of [["campus.png", "image/png", 800, 500, "Riverside Campus", 1], ["campus-small.png", "image/png", 400, 250, "Riverside Campus", 1], ["campus.jpg", "image/jpeg", 800, 500, "Riverside Campus", 0.8]]) {
  const url = await get(type, w, h, label, q);
  fs.writeFileSync(path.join(out, name), Buffer.from(url.split(",")[1], "base64"));
}
const webm = await page.evaluate(async () => {
  const c = document.getElementById("c"); c.width = 320; c.height = 180; const g = c.getContext("2d");
  const stream = c.captureStream(15); const rec = new MediaRecorder(stream, { mimeType: "video/webm;codecs=vp8", videoBitsPerSecond: 150000 });
  const chunks = []; rec.ondataavailable = (e) => chunks.push(e.data); const done = new Promise((r) => (rec.onstop = r));
  rec.start(); let f = 0;
  await new Promise((res) => { const t = setInterval(() => { g.fillStyle = `hsl(${f * 12},70%,45%)`; g.fillRect(0, 0, 320, 180); g.fillStyle = "#fff"; g.font = "28px sans-serif"; g.fillText("Campus tour " + f, 40, 100); if (++f > 30) { clearInterval(t); res(); } }, 66); });
  rec.stop(); await done;
  const buf = await new Blob(chunks, { type: "video/webm" }).arrayBuffer();
  let s = ""; new Uint8Array(buf).forEach((b) => (s += String.fromCharCode(b))); return btoa(s);
});
fs.writeFileSync(path.join(out, "clip.webm"), Buffer.from(webm, "base64"));
await browser.close();
for (const f of fs.readdirSync(out)) console.log(f, fs.statSync(path.join(out, f)).size);
