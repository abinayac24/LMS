import { chromium } from "./node_modules/.pnpm/playwright-core@1.49.1/node_modules/playwright-core/index.mjs";
const b = await chromium.launch({ channel: "chrome" });
for (const round of ["cold-ish", "warm"]) {
  const ctx = await b.newContext({ viewport: { width: 1360, height: 900 } });
  const p = await ctx.newPage();
  await p.goto("http://127.0.0.1:5180/login");
  await p.getByLabel("Email").fill("admin@synthetic-uni.test");
  await p.getByLabel("Password", { exact: true }).fill("Test@12345");
  await p.getByRole("button", { name: "Sign in" }).click();
  await p.waitForURL(/\/app/);
  const reqs = [];
  p.on("requestfinished", async (r) => { const t = r.timing(); reqs.push([r.url().replace("http://127.0.0.1:5180", "").slice(0, 70), Math.round(t.responseEnd)]); });
  const t0 = Date.now();
  await p.evaluate(() => { window.history.pushState({}, "", "/app/institution/dataset-setup"); window.dispatchEvent(new PopStateEvent("popstate")); });
  await p.getByText(/\d+ of \d+ datasets/).waitFor({ timeout: 60000 });
  console.log(round, "catalogue visible after", Date.now() - t0, "ms;", reqs.length, "requests");
  console.log(reqs.filter(([u]) => u.startsWith("/api")).map((x) => x.join(" ")).join("\n"));
  console.log("non-api (module) requests:", reqs.filter(([u]) => !u.startsWith("/api")).length);
  await ctx.close();
}
await b.close();
