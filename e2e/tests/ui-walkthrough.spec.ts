import { expect, test, type Page } from "@playwright/test";
import fs from "node:fs";

/** Client walkthrough against the ISOLATED staging copy (see stage-live-copy.sh). Read-only: no upload, no import started. */
const ON = process.env.E2E_MOODLE === "1";
const BASE = process.env.E2E_BASE_URL ?? "http://127.0.0.1:5183";
const ADMIN = { email: "admin@demo.edu", password: "Demo@12345" };
const REVIEWER = { email: "reviewer@rig.platform.test", password: "Platf0rm!Secret99" };
const EVID = process.env.EVIDENCE_DIR ?? "evidence-ui-walkthrough";
test.describe.configure({ mode: "serial", timeout: 180000 });
test.skip(!ON, "set E2E_MOODLE=1");
if (ON) fs.mkdirSync(EVID, { recursive: true });

const problems: string[] = [];
const http4xx: string[] = [];
function watch(p: Page, tag: string) {
  p.on("console", (m) => { if (m.type() === "error" && !m.text().startsWith("Failed to load resource")) problems.push(`${tag} console: ${m.text()}`); });
  p.on("pageerror", (e) => problems.push(`${tag} pageerror: ${e.message}`));
  p.on("response", (r) => { if (r.status() >= 400) http4xx.push(`${tag} ${r.status()} ${r.request().method()} ${new URL(r.url()).pathname}`); if (r.status() >= 500 || (r.url().match(/\.(png|svg|js|css|woff2?)(\?|$)/) && r.status() >= 400)) problems.push(`${tag} ${r.status()} ${r.url()}`); });
}
let page: Page;

test("1. Institution Admin: dashboard, sidebar path to Dataset setup, reload keeps the page", async ({ browser }) => {
  page = await (await browser.newContext({ viewport: { width: 1360, height: 900 } })).newPage();
  watch(page, "inst");
  await page.goto(`${BASE}/login`);
  await page.getByLabel("Email").fill(ADMIN.email);
  await page.getByLabel("Password", { exact: true }).fill(ADMIN.password);
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.waitForURL(/\/app/);
  await page.waitForTimeout(3000);
  await page.screenshot({ path: `${EVID}/01-institution-dashboard.png`, fullPage: true });
  await page.getByRole("button", { name: "Administration" }).first().click();
  await page.screenshot({ path: `${EVID}/01b-sidebar-administration-expanded.png` });
  await page.getByRole("link", { name: "Dataset setup" }).first().click();
  await expect(page.getByRole("heading", { name: "Dataset setup", level: 1 })).toBeVisible({ timeout: 90000 });
  await expect(page.locator("#moodle-import")).toBeVisible({ timeout: 60000 });
  await page.reload();
  await expect(page).toHaveURL(/dataset-setup/);
  await expect(page.locator("#moodle-import")).toBeVisible({ timeout: 90000 });
  await expect(page.getByTestId("moodle-header-status")).toContainText("Uploads closed");
  await page.screenshot({ path: `${EVID}/02-dataset-setup-after-reload.png`, fullPage: true });
  await page.getByTestId("moodle-header-status").screenshot({ path: `${EVID}/03-upload-disabled-state.png` });
  await page.getByTestId("moodle-upload-gated").screenshot({ path: `${EVID}/04-d6-gate-note.png` });
  await expect(page.locator('#moodle-import input[type="file"]')).toHaveCount(0);
  await expect(page.getByTestId("moodle-history-empty")).toBeVisible();
});

test("2. Native catalogue still works: card, selection, import preview (read-only)", async () => {
  const cards = page.getByTestId("dataset-card");
  await expect(cards.first()).toBeVisible({ timeout: 60000 });
  await cards.first().scrollIntoViewIfNeeded();
  await page.getByTestId("dataset-card").first().screenshot({ path: `${EVID}/05-native-catalogue-card.png` });
  const selectable = page.getByRole("button", { name: /^Select .* for import$/ });
  const n = await selectable.count();
  fs.writeFileSync(`${EVID}/native-selectable-count.txt`, `selectable cards: ${n} of ${await cards.count()}`);
  await page.screenshot({ path: `${EVID}/05b-native-catalogue-full.png`, fullPage: true });
  if (n > 0) {
    await selectable.first().click();
    await page.getByRole("button", { name: /Preview import|Review import/ }).first().click();
    await expect(page.getByRole("dialog")).toBeVisible({ timeout: 60000 });
    await page.screenshot({ path: `${EVID}/06-native-import-preview.png` });
    await page.keyboard.press("Escape");
  }
});

test("3. Platform Admin: dashboard, nav location, Moodle review, empty state, institution token refused", async ({ browser }) => {
  const pl = await (await browser.newContext({ viewport: { width: 1360, height: 900 } })).newPage();
  watch(pl, "plat");
  await pl.goto(`${BASE}/platform/login`);
  await pl.getByLabel("Email").fill(REVIEWER.email);
  await pl.getByLabel("Password", { exact: true }).fill(REVIEWER.password);
  await pl.getByRole("button", { name: "Sign in" }).click();
  await pl.waitForURL(/\/platform/);
  await pl.waitForTimeout(3000);
  await pl.screenshot({ path: `${EVID}/07-platform-dashboard.png`, fullPage: true });
  await pl.getByRole("link", { name: "Moodle review" }).click();
  await expect(pl.getByText("No submissions")).toBeVisible({ timeout: 60000 });
  await pl.screenshot({ path: `${EVID}/08-platform-moodle-review-empty.png`, fullPage: true });
  await pl.getByRole("link", { name: /Audit/i }).first().click();
  await pl.waitForTimeout(3000);
  await pl.screenshot({ path: `${EVID}/09-platform-audit.png`, fullPage: true });
  // an institution admin must not reach the platform area in the UI
  const inst = await (await browser.newContext()).newPage();
  await inst.goto(`${BASE}/login`);
  await inst.getByLabel("Email").fill(ADMIN.email);
  await inst.getByLabel("Password", { exact: true }).fill(ADMIN.password);
  await inst.getByRole("button", { name: "Sign in" }).click();
  await inst.waitForURL(/\/app/);
  await inst.goto(`${BASE}/platform/moodle-review`);
  await inst.waitForTimeout(3000);
  await expect(inst.getByText("No submissions")).toHaveCount(0);
  await inst.screenshot({ path: `${EVID}/10-institution-user-at-platform-url.png` });
});

test("4. mobile 390px: dataset setup page and reload", async ({ browser }) => {
  const m = await (await browser.newContext({ viewport: { width: 390, height: 844 } })).newPage();
  watch(m, "mobile");
  await m.goto(`${BASE}/login`);
  await m.getByLabel("Email").fill(ADMIN.email);
  await m.getByLabel("Password", { exact: true }).fill(ADMIN.password);
  await m.getByRole("button", { name: "Sign in" }).click();
  await m.waitForURL(/\/app/);
  await m.evaluate(() => { window.history.pushState({}, "", "/app/institution/dataset-setup"); window.dispatchEvent(new PopStateEvent("popstate")); });
  await expect(m.locator("#moodle-import")).toBeVisible({ timeout: 90000 });
  await m.reload();
  await expect(m.locator("#moodle-import")).toBeVisible({ timeout: 90000 });
  expect(await m.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(2);
  await m.screenshot({ path: `${EVID}/11-mobile-dataset-setup.png`, fullPage: true });
});

test("5. no console errors, failed assets or 5xx responses were recorded", async () => {
  fs.writeFileSync(`${EVID}/console-and-network-problems.txt`, problems.join("\n") || "none");
  fs.writeFileSync(`${EVID}/http-4xx-responses.txt`, http4xx.join("\n") || "none");
  expect(problems).toEqual([]);
});
