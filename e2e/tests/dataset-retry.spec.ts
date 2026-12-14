import { expect, test, type APIRequestContext, type Page } from "@playwright/test";
import fs from "node:fs";

/**
 * Per-item Retry in the Dataset Setup import history. Opt-in (E2E_MOODLE=1), throwaway rig only (lms_browser).
 * Needs `rig/seed_failed_item.py` (run by e2e/run-retry.sh): ONE seeded failed import in the synthetic institution.
 * The failure is seeded; the retry itself (button, API, worker, importer) is real.
 */
const ON = process.env.E2E_MOODLE === "1";
const PASSWORD = "Test@12345";
const STAFF = process.env.E2E_BASE_URL ?? "http://127.0.0.1:5180";
const OTHER = process.env.E2E_OTHER_URL ?? "http://127.0.0.1:5182";
const EVID = process.env.EVIDENCE_DIR ?? "evidence-dataset-retry";
const KEY = process.env.RETRY_KEY ?? "python-fundamentals";

test.describe.configure({ mode: "serial", timeout: 300000 });
test.skip(!ON, "set E2E_MOODLE=1 against the throwaway rig");
if (ON) fs.mkdirSync(EVID, { recursive: true });

let page: Page;
let titleOf = "";
const retryCalls: { url: string; body: string; status: number }[] = [];
const stat = (p: Page, id: string) => p.getByTestId(`stat-${id}`).locator("p").first();
const shot = (p: Page, n: string) => p.screenshot({ path: `${EVID}/${n}.png`, fullPage: true });
const go = (p: Page, to: string) => p.evaluate((x) => { window.history.pushState({}, "", x); window.dispatchEvent(new PopStateEvent("popstate")); }, to);

async function login(p: Page, base: string, slug: string) {
  await p.goto(`${base}/login`);
  await p.getByLabel("Email").fill(`admin@${slug}.test`);
  await p.getByLabel("Password", { exact: true }).fill(PASSWORD);
  await p.getByRole("button", { name: "Sign in" }).click();
  await p.waitForURL(/\/app/);
  await go(p, "/app/institution/dataset-setup");
  await expect(p.getByRole("heading", { name: "Dataset setup", level: 1 })).toBeVisible({ timeout: 90000 });
}

/** Direct API access as an institution admin (what a hand-made request could do), through the dev proxy. */
async function apiAs(request: APIRequestContext, base: string, slug: string) {
  const headers = { "X-Tenant-Slug": slug, "X-Portal": "admin" };
  const r = await request.post(`${base}/api/v1/auth/login`, { headers, data: { email: `admin@${slug}.test`, password: PASSWORD } });
  expect(r.status()).toBe(200);
  const token = (await r.json()).data.accessToken as string;
  const h = { ...headers, Authorization: `Bearer ${token}` };
  return {
    get: async (path: string) => request.get(`${base}/api/v1${path}`, { headers: h }),
    post: async (path: string, data: unknown) => request.post(`${base}/api/v1${path}`, { headers: { ...h, "Content-Type": "application/json" }, data }),
  };
}

test.beforeAll(async ({ browser }) => {
  page = await (await browser.newContext({ viewport: { width: 1360, height: 900 } })).newPage();
  page.on("response", async (res) => {
    if (res.url().includes("/dataset-setup/retry") && res.request().method() === "POST")
      retryCalls.push({ url: res.url(), body: res.request().postData() ?? "", status: res.status() });
  });
  await login(page, STAFF, "synthetic-uni");
});

test("1. a failed import shows in the history with its error and an enabled Retry", async () => {
  await expect(stat(page, "failed")).toHaveText("1");
  await expect(stat(page, "imported")).toHaveText("0");
  const history = page.getByText("Imported datasets and history").locator("xpath=ancestor::section[1] | ancestor::div[1]").first();
  await expect(page.getByText("Imported datasets and history")).toBeVisible();
  const retry = page.locator('button[aria-label^="Retry "]').first();
  await expect(retry).toBeVisible();
  await expect(retry).toBeEnabled();
  titleOf = ((await retry.getAttribute("aria-label")) ?? "").replace(/^Retry /, "");
  expect(titleOf.length).toBeGreaterThan(0);
  await expect(page.getByText(/worker stopped before finishing/).first()).toBeVisible();
  void history;
  await shot(page, "1-failed-with-retry");
});

test("2. Retry calls the retry endpoint once for that dataset; progress is shown; history updates", async () => {
  const before = retryCalls.length;
  await page.getByRole("button", { name: `Retry ${titleOf}` }).dblclick(); // a double click must not queue two retries
  await expect.poll(() => retryCalls.length, { timeout: 30000 }).toBeGreaterThan(before);
  await page.waitForTimeout(1500);
  const mine = retryCalls.slice(before);
  expect(mine.length).toBe(1);
  expect(mine[0].status).toBe(202); // accepted: queued for the worker
  expect(JSON.parse(mine[0].body)).toEqual({ keys: [KEY] });
  await expect(page.getByRole("progressbar").first()).toBeVisible();
  await shot(page, "2-retry-processing");
  await expect.poll(async () => Number(await stat(page, "imported").innerText()), { timeout: 240000, intervals: [3000] }).toBe(1);
  await expect(stat(page, "failed")).toHaveText("0");
  await expect(stat(page, "pending")).toHaveText("0");
  await expect(page.locator('button[aria-label^="Retry "], button:has-text("Retry failed")')).toHaveCount(0);
  await expect(page.getByText(/Retry\s*·\s*attempt 2/).first()).toBeVisible();
  await expect(page.getByText(/Import\s*·\s*attempt 1/).first()).toBeVisible(); // the earlier failure stays in the history
  await shot(page, "3-retry-completed");
});

test("3. duplicate retries never create a second import or course", async ({ request }) => {
  const api = await apiAs(request, STAFF, "synthetic-uni");
  for (let i = 0; i < 2; i++) {
    const r = await api.post("/dataset-setup/retry", { keys: [KEY] });
    expect(r.status()).toBeLessThan(500);
  }
  await page.waitForTimeout(4000);
  const state = (await (await api.get("/dataset-setup")).json()).data;
  expect(state.items.filter((i: { key: string }) => i.key === KEY)).toHaveLength(1);
  expect(state.items[0].status).toBe("completed");
  expect(state.runs.filter((r: { kind: string }) => r.kind !== "update_copy")).toHaveLength(2); // import (failed) + one retry
  const courses = (await (await api.get("/courses?pageSize=100")).json()).data as { code: string }[];
  expect(courses.filter((c) => c.code === "PYF-101")).toHaveLength(1);
});

test("4. another institution neither sees nor can retry this import", async ({ browser, request }) => {
  const other = await (await browser.newContext({ viewport: { width: 1360, height: 900 } })).newPage();
  await login(other, OTHER, "other-uni");
  await expect(stat(other, "failed")).toHaveText("0");
  await expect(other.locator('button[aria-label^="Retry "], button:has-text("Retry failed")')).toHaveCount(0);
  await expect(other.getByText(/worker stopped before finishing/)).toHaveCount(0);
  await shot(other, "4-other-institution");

  const mine = await apiAs(request, STAFF, "synthetic-uni");
  const original = (await (await mine.get("/dataset-setup")).json()).data;
  const itemId = original.items[0].id as string;
  const runIds = original.runs.map((r: { id: string }) => r.id).sort();

  const theirs = await apiAs(request, OTHER, "other-uni");
  const seen = (await (await theirs.get("/dataset-setup")).json()).data;
  expect(seen.items.map((i: { id: string }) => i.id)).not.toContain(itemId);
  const attempt = await theirs.post("/dataset-setup/retry", { keys: [KEY] }); // acts only inside THEIR institution
  expect(attempt.status()).toBeLessThan(500);
  const after = (await (await mine.get("/dataset-setup")).json()).data;
  expect(after.items).toHaveLength(1);
  expect(after.items[0].id).toBe(itemId);
  expect(after.items[0].status).toBe("completed");
  expect(after.runs.map((r: { id: string }) => r.id).sort()).toEqual(runIds); // the original history is untouched
  const theirAfter = (await (await theirs.get("/dataset-setup")).json()).data;
  expect(theirAfter.items.every((i: { id: string }) => i.id !== itemId)).toBe(true);
});
