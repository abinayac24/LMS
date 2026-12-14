import { expect, test, type Page } from "@playwright/test";
import fs from "node:fs";

/**
 * Browser verification of the redesigned Dataset Setup page. Opt-in (E2E_MOODLE=1), throwaway rig only (database lms_browser).
 * Uses whatever import-ready datasets the rig catalogue offers: nothing is hard-coded except the two synthetic institutions.
 */
const ON = process.env.E2E_MOODLE === "1";
const PASSWORD = "Test@12345";
const STAFF = process.env.E2E_BASE_URL ?? "http://127.0.0.1:5180";
const OTHER = process.env.E2E_OTHER_URL ?? "http://127.0.0.1:5182";
const EVID = process.env.EVIDENCE_DIR ?? "evidence-dataset-setup-redesign";

test.describe.configure({ mode: "serial", timeout: 300000 });
test.skip(!ON, "set E2E_MOODLE=1 against the throwaway rig");
if (ON) fs.mkdirSync(EVID, { recursive: true });

let page: Page;
const stat = (id: string) => page.getByTestId(`stat-${id}`).locator("p").first();
const shot = (n: string) => page.screenshot({ path: `${EVID}/${n}.png`, fullPage: true });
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

test.beforeAll(async ({ browser }) => {
  page = await (await browser.newContext({ viewport: { width: 1360, height: 900 } })).newPage();
  await login(page, STAFF, "synthetic-uni");
});

test("1. dashboard header shows the institution, status, sync information and real summary cards", async () => {
  await expect(page.getByTestId("overview-institution")).toContainText("Synthetic University");
  await expect(page.getByTestId("overview-sync")).toContainText(/catalogue refreshed/);
  for (const id of ["available", "selected", "imported", "pending", "failed"]) await expect(page.getByTestId(`stat-${id}`)).toBeVisible();
  const available = Number(await stat("available").innerText());
  expect(available).toBeGreaterThan(0);
  expect(await stat("selected").innerText()).toBe("0");
  expect(await stat("imported").innerText()).toBe("0"); // a fresh institution: nothing imported yet
  await shot("1-desktop-overview");
});

test("2. search, filter chips, sort and reset", async () => {
  const cards = page.getByTestId("dataset-card");
  await expect(cards.first()).toBeVisible({ timeout: 60000 });
  const total = await cards.count();
  await page.getByPlaceholder("Search by name, code or subject").fill("zzz-no-such-dataset");
  await expect(page.getByText("No datasets match your search")).toBeVisible();
  await expect(page.getByTestId("filter-chips")).toContainText("Search: zzz-no-such-dataset");
  await shot("2-no-results-with-chip");
  await page.getByRole("button", { name: "Reset filters" }).first().click();
  await expect(cards).toHaveCount(total);
  await page.getByLabel("Sort by").selectOption("status");
  await expect(cards.first()).toBeVisible();
});

test("3. choose Default dataset, select several datasets, preview and import with live progress", async () => {
  await page.getByLabel(/Default dataset/).first().check(); // courses
  await page.getByLabel(/Default dataset/).nth(1).check(); // coding (stored, not importable yet)
  await page.getByRole("button", { name: "Save configuration" }).click();
  await expect(page.getByText(/Configuration saved/).first()).toBeVisible({ timeout: 30000 });
  const buttons = page.getByRole("button", { name: /^Select .* for import$/ });
  await expect(buttons.first()).toBeEnabled({ timeout: 30000 });
  const n = Math.min(2, await buttons.count());
  expect(n).toBeGreaterThan(0);
  for (let i = 0; i < n; i++) await buttons.nth(i).click();
  await expect(page.getByTestId("selection-bar")).toContainText(`${n} ${n === 1 ? "dataset" : "datasets"} selected`);
  expect(await stat("selected").innerText()).toBe(String(n));
  await shot("3-selection-bar");
  await page.getByTestId("selection-bar").getByRole("button", { name: /Preview and import/ }).click();
  const dialog = page.getByRole("dialog");
  await expect(dialog).toContainText("Import summary");
  await shot("4-import-summary");
  await dialog.getByRole("button", { name: "Start import" }).click();
  await expect(page.getByText("Imported datasets and history")).toBeVisible({ timeout: 60000 });
  await expect(page.getByRole("progressbar").first()).toBeVisible();
  await expect.poll(async () => Number(await stat("imported").innerText()), { timeout: 240000, intervals: [3000] }).toBe(n);
  expect(await stat("pending").innerText()).toBe("0");
  await shot("5-imported-history");
});

test("4. imported datasets stay visible after a reload and are marked Imported", async () => {
  await page.reload();
  await expect(page.getByRole("heading", { name: "Dataset setup", level: 1 })).toBeVisible({ timeout: 60000 });
  await expect(page.getByTestId("stat-imported").locator("p").first()).not.toHaveText("0");
  await expect(page.getByText("Imported (draft)").first()).toBeVisible();
});

test("5. another institution sees only its own import records", async ({ browser }) => {
  const other = await (await browser.newContext({ viewport: { width: 1360, height: 900 } })).newPage();
  await login(other, OTHER, "other-uni");
  await expect(other.getByTestId("stat-imported").locator("p").first()).toHaveText("0");
  await expect(other.getByText("Imported datasets and history")).toHaveCount(0);
  await other.screenshot({ path: `${EVID}/6-other-institution.png`, fullPage: true });
});

for (const [name, w, h] of [["tablet", 820, 1100], ["mobile", 390, 844]] as const) {
  test(`6. responsive layout: ${name}`, async () => {
    await page.setViewportSize({ width: w, height: h });
    await page.waitForTimeout(600);
    await expect(page.getByRole("heading", { name: "Dataset setup", level: 1 })).toBeVisible();
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
    expect(overflow).toBeLessThanOrEqual(2); // no horizontal scrolling
    await shot(`7-${name}`);
  });
}
