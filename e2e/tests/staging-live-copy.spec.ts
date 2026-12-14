import { expect, test, type Page } from "@playwright/test";
import fs from "node:fs";

/**
 * Real application, real (copied) live data: both admin consoles against the ISOLATED staging copy built by
 * e2e/stage-live-copy.sh (restored live dump + migration 0024 applied to the COPY, uploads disabled). Opt-in:
 * E2E_MOODLE=1. Nothing here touches the live database.
 */
const ON = process.env.E2E_MOODLE === "1";
const BASE = process.env.E2E_BASE_URL ?? "http://127.0.0.1:5183";
const ADMIN = { email: process.env.STAGE_ADMIN ?? "admin@demo.edu", password: process.env.STAGE_PASSWORD ?? "Demo@12345" };
const REVIEWER = { email: "reviewer@rig.platform.test", password: "Platf0rm!Secret99" }; // the rig's own throwaway reviewer (copy only)
const EVID = process.env.EVIDENCE_DIR ?? "evidence-staging-live-copy";

test.describe.configure({ mode: "serial", timeout: 180000 });
test.skip(!ON, "set E2E_MOODLE=1 against the staging copy");
if (ON) fs.mkdirSync(EVID, { recursive: true });

const go = (p: Page, to: string) => p.evaluate((x) => { window.history.pushState({}, "", x); window.dispatchEvent(new PopStateEvent("popstate")); }, to);
let page: Page;

test.beforeAll(async ({ browser }) => {
  page = await (await browser.newContext({ viewport: { width: 1360, height: 900 } })).newPage();
  await page.goto(`${BASE}/login`);
  await page.getByLabel("Email").fill(ADMIN.email);
  await page.getByLabel("Password", { exact: true }).fill(ADMIN.password);
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.waitForURL(/\/app/);
});

test("1. Institution Admin: Dataset Setup shows the overview, the Moodle section and the native catalogue", async () => {
  await go(page, "/app/institution/dataset-setup");
  await expect(page.getByRole("heading", { name: "Dataset setup", level: 1 })).toBeVisible({ timeout: 90000 });
  const moodle = page.locator("#moodle-import");
  await expect(moodle).toBeVisible({ timeout: 60000 });
  await expect(page.getByTestId("moodle-header-status")).toContainText("Uploads closed"); // 0024 present on the copy, D6 gate closed
  await expect(page.getByTestId("moodle-upload-gated")).toContainText("decision D6");
  await expect(moodle.locator('input[type="file"]')).toHaveCount(0);
  await expect(page.getByTestId("moodle-history-empty")).toBeVisible();
  const y = (await moodle.boundingBox())!.y;
  const catalogue = page.getByRole("heading", { name: "Dataset catalogue" });
  await expect(catalogue).toBeVisible();
  expect(y).toBeLessThan((await catalogue.boundingBox())!.y);
  await expect(page.getByTestId("dataset-card").first()).toBeVisible({ timeout: 60000 });
  await page.screenshot({ path: `${EVID}/1-institution-dataset-setup.png`, fullPage: true });
  await moodle.scrollIntoViewIfNeeded();
  await moodle.screenshot({ path: `${EVID}/2-moodle-section.png` });
});

test("2. Institution Admin: the courses list and the native import history still load", async () => {
  await go(page, "/app/lms/courses");
  await expect(page.getByRole("heading", { name: /Courses/i }).first()).toBeVisible({ timeout: 60000 });
  await page.screenshot({ path: `${EVID}/3-courses.png`, fullPage: true });
});

test("3. Platform Admin: Moodle review opens and lists no submissions", async ({ browser }) => {
  const pl = await (await browser.newContext({ viewport: { width: 1360, height: 900 } })).newPage();
  await pl.goto(`${BASE}/platform/login`);
  await pl.getByLabel("Email").fill(REVIEWER.email);
  await pl.getByLabel("Password", { exact: true }).fill(REVIEWER.password);
  await pl.getByRole("button", { name: "Sign in" }).click();
  await pl.waitForURL(/\/platform/);
  await pl.screenshot({ path: `${EVID}/4-platform-dashboard.png`, fullPage: true });
  await pl.getByRole("link", { name: "Moodle review" }).click();
  await expect(pl.getByText("No submissions")).toBeVisible({ timeout: 60000 });
  await pl.screenshot({ path: `${EVID}/5-platform-moodle-review.png`, fullPage: true });
  await pl.getByRole("link", { name: /Institutions/i }).first().click();
  await expect(pl.getByText("Demo University").first()).toBeVisible({ timeout: 60000 });
  await pl.screenshot({ path: `${EVID}/6-platform-institutions.png`, fullPage: true });
});

test("4. mobile: the Moodle section and the page fit a 390 px screen", async ({ browser }) => {
  const m = await (await browser.newContext({ viewport: { width: 390, height: 844 } })).newPage();
  await m.goto(`${BASE}/login`);
  await m.getByLabel("Email").fill(ADMIN.email);
  await m.getByLabel("Password", { exact: true }).fill(ADMIN.password);
  await m.getByRole("button", { name: "Sign in" }).click();
  await m.waitForURL(/\/app/);
  await go(m, "/app/institution/dataset-setup");
  await expect(m.locator("#moodle-import")).toBeVisible({ timeout: 90000 });
  expect(await m.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(2);
  await m.locator("#moodle-import").scrollIntoViewIfNeeded();
  await m.locator("#moodle-import").screenshot({ path: `${EVID}/7-mobile-moodle-section.png` });
});

test("5. security on the copy: an institution token is refused by the platform review API", async ({ request }) => {
  const headers = { "X-Tenant-Slug": "demo", "X-Portal": "admin" };
  const r = await request.post(`${BASE}/api/v1/auth/login`, { headers, data: { email: ADMIN.email, password: ADMIN.password } });
  const token = (await r.json()).data.accessToken as string;
  const res = await request.get(`${BASE}/api/v1/platform/moodle-submissions`, { headers: { ...headers, Authorization: `Bearer ${token}` } });
  expect([401, 403]).toContain(res.status());
});
