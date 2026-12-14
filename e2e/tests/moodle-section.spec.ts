import { expect, test, type Page } from "@playwright/test";
import fs from "node:fs";

/**
 * The Moodle section of Institution Admin > Dataset Setup, in two environments (throwaway rig only, E2E_MOODLE=1):
 *   MOODLE_ENV=live  rig WITHOUT migration 0024 and uploads disabled = the live database state (RIG_SKIP_0024=1)
 *   MOODLE_ENV=full  rig WITH 0024, run right after moodle-review.spec.ts (a submission exists)
 */
const ON = process.env.E2E_MOODLE === "1";
const ENV = process.env.MOODLE_ENV ?? "live";
const PASSWORD = "Test@12345";
const STAFF = process.env.E2E_BASE_URL ?? "http://127.0.0.1:5180";
const OTHER = process.env.E2E_OTHER_URL ?? "http://127.0.0.1:5182";
const EVID = process.env.EVIDENCE_DIR ?? `evidence-moodle-section-${ENV}`;

test.describe.configure({ mode: "serial", timeout: 240000 });
test.skip(!ON, "set E2E_MOODLE=1 against the throwaway rig");
if (ON) fs.mkdirSync(EVID, { recursive: true });

let page: Page;
const go = (p: Page, to: string) => p.evaluate((x) => { window.history.pushState({}, "", x); window.dispatchEvent(new PopStateEvent("popstate")); }, to);
const section = () => page.locator("#moodle-import");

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

test("1. the Moodle section is rendered above the native catalogue with its status and the 5-step workflow", async () => {
  await expect(section()).toBeVisible({ timeout: 60000 });
  await expect(section().getByText("Moodle course backups").first()).toBeVisible();
  await expect(page.getByTestId("moodle-header-status")).toBeVisible();
  await expect(section().getByRole("list", { name: "How a Moodle backup becomes a course" }).getByRole("listitem")).toHaveCount(5);
  const moodleY = (await section().boundingBox())!.y;
  const catalogue = page.getByRole("heading", { name: "Dataset catalogue" });
  await expect(catalogue).toBeVisible();
  expect(moodleY).toBeLessThan((await catalogue.boundingBox())!.y);
  await page.screenshot({ path: `${EVID}/1-section.png`, fullPage: true });
});

if (ENV === "live") {
  test("2. migration 0024 absent and uploads disabled: the section stays, says why, and offers no upload", async () => {
    await expect(page.getByTestId("moodle-header-status")).toContainText("Not activated for this environment");
    await expect(page.getByTestId("moodle-upload-unavailable")).toContainText(
      "Moodle integration is configured but not activated for this environment. Database migration 0024 and owner authorization are required.",
    );
    await expect(page.getByTestId("moodle-upload-gated")).toContainText("decision D6"); // the D6 gate is explained as well
    await expect(section().locator('input[type="file"]')).toHaveCount(0);
    await expect(page.getByTestId("moodle-history-unavailable")).toBeVisible();
    await expect(page.getByTestId("moodle-submission")).toHaveCount(0);
    await page.screenshot({ path: `${EVID}/2-live-state-503.png`, fullPage: true });
  });

  test("3. the native dataset catalogue still works next to it", async () => {
    await expect(page.getByTestId("dataset-card").first()).toBeVisible({ timeout: 60000 });
    await page.getByPlaceholder("Search by name, code or subject").fill("zzz-none");
    await expect(page.getByText("No datasets match your search")).toBeVisible();
    await page.getByRole("button", { name: "Reset filters" }).first().click();
    await expect(page.getByTestId("dataset-card").first()).toBeVisible();
  });

  test("4. security: an institution admin cannot reach the platform review API; no submission can be created", async ({ request }) => {
    const headers = { "X-Tenant-Slug": "synthetic-uni", "X-Portal": "admin" };
    const r = await request.post(`${STAFF}/api/v1/auth/login`, { headers, data: { email: "admin@synthetic-uni.test", password: PASSWORD } });
    const token = (await r.json()).data.accessToken as string;
    const auth = { ...headers, Authorization: `Bearer ${token}` };
    const review = await request.get(`${STAFF}/api/v1/platform/moodle-submissions`, { headers: auth });
    expect([401, 403]).toContain(review.status());
    const upload = await request.post(`${STAFF}/api/v1/moodle-submissions?filename=x.mbz`, { headers: { ...auth, "Content-Type": "application/octet-stream" }, data: "x" });
    expect(upload.status()).toBeGreaterThanOrEqual(400); // closed gate (409) / no permission / missing migration (503): never accepted
  });

  test("4b. Platform Admin can open Moodle review and it explains that migration 0024 is not applied", async ({ browser }) => {
    const pl = await (await browser.newContext({ viewport: { width: 1360, height: 900 } })).newPage();
    await pl.goto(`${STAFF}/platform/login`);
    await pl.getByLabel("Email").fill("reviewer@rig.platform.test");
    await pl.getByLabel("Password", { exact: true }).fill("Platf0rm!Secret99"); // the rig's own throwaway reviewer
    await pl.getByRole("button", { name: "Sign in" }).click();
    await pl.waitForURL(/\/platform/);
    await pl.getByRole("link", { name: "Moodle review" }).click();
    await expect(pl.getByText("Moodle submissions are not available")).toBeVisible({ timeout: 60000 });
    await expect(pl.getByText(/database migration 0024 has not been applied here and owner authorization is required/)).toBeVisible();
    await pl.screenshot({ path: `${EVID}/4b-platform-review-live-state.png`, fullPage: true });
  });
} else {
  test("2. the submission history shows each pipeline step, progress and the draft course reference", async () => {
    const row = page.getByTestId("moodle-submission").first();
    await expect(row).toBeVisible({ timeout: 60000 });
    await expect(row.getByRole("list", { name: "Pipeline status" }).getByRole("listitem")).toHaveCount(5);
    await expect(row.getByRole("progressbar")).toBeVisible();
    await expect(row).toContainText(/Uploaded/);
    await row.scrollIntoViewIfNeeded();
    await page.screenshot({ path: `${EVID}/2-history.png`, fullPage: true });
  });

  test("3. another institution sees an empty history in its own Moodle section", async ({ browser }) => {
    const other = await (await browser.newContext({ viewport: { width: 1360, height: 900 } })).newPage();
    await login(other, OTHER, "other-uni");
    await expect(other.locator("#moodle-import")).toBeVisible({ timeout: 60000 });
    await expect(other.getByTestId("moodle-submission")).toHaveCount(0);
    await other.screenshot({ path: `${EVID}/3-other-institution.png`, fullPage: true });
  });
}

test("5. tablet and mobile: no horizontal overflow, section still readable", async ({ browser }) => {
  for (const [name, w, h] of [["tablet", 820, 1100], ["mobile", 390, 844]] as const) {
    const ctx = await browser.newContext({ viewport: { width: w, height: h } });
    const p = await ctx.newPage();
    await login(p, STAFF, "synthetic-uni");
    await expect(p.locator("#moodle-import")).toBeVisible({ timeout: 60000 });
    const over = await p.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    expect(over).toBeLessThanOrEqual(2);
    await p.locator("#moodle-import").scrollIntoViewIfNeeded();
    await p.locator("#moodle-import").screenshot({ path: `${EVID}/5-${ENV}-${name}.png` });
    await ctx.close();
  }
});
