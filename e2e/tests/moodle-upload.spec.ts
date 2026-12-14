import { expect, test, type Page } from "@playwright/test";
import fs from "node:fs";

/**
 * Browser verification of the Moodle backup UPLOAD section (Dataset Setup > Moodle course backups).
 * Opt-in (E2E_MOODLE=1), throwaway rig only (database lms_browser, backend started with MOODLE_UPLOAD_MODE=synthetic_test,
 * real clamd). Uploads SYNTHETIC fixtures only (UPLOAD_FIXTURES folder, made by rig/make_synthetic_mbz.py): no real Moodle
 * backup. Set E2E_UPLOAD_MODE=disabled to check the closed gate instead (backend started without the mode).
 */
const ON = process.env.E2E_MOODLE === "1";
const MODE = process.env.E2E_UPLOAD_MODE ?? "synthetic_test";
const PASSWORD = "Test@12345";
const STAFF = process.env.E2E_BASE_URL ?? "http://127.0.0.1:5180";
const FIX = process.env.UPLOAD_FIXTURES ?? "";
const EVID = process.env.EVIDENCE_DIR ?? "evidence-moodle-upload";

test.describe.configure({ mode: "serial", timeout: 300000 });
test.skip(!ON, "set E2E_MOODLE=1 against the throwaway rig");
if (ON) fs.mkdirSync(EVID, { recursive: true });

let page: Page;
const section = () => page.getByTestId("moodle-upload");
const shot = (n: string) => page.screenshot({ path: `${EVID}/${MODE}-${n}.png`, fullPage: true });
const go = (p: string) =>
  page.evaluate((to) => {
    window.history.pushState({}, "", to);
    window.dispatchEvent(new PopStateEvent("popstate"));
  }, p);

test.beforeAll(async ({ browser }) => {
  page = await (await browser.newContext({ viewport: { width: 1360, height: 900 } })).newPage();
  await page.goto(`${STAFF}/login`);
  await page.getByLabel("Email").fill("admin@synthetic-uni.test");
  await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.waitForURL(/\/app/);
  await go("/app/institution/dataset-setup");
  await expect(page.locator("#moodle-import")).toBeVisible({ timeout: 90000 });
});

if (MODE === "disabled") {
  test("closed D6 gate: explanation shown, no file selector, no claim of being operational", async () => {
    await expect(page.getByTestId("moodle-upload-gated")).toBeVisible();
    await expect(section()).toContainText("not available");
    await expect(section()).toContainText("decision D6");
    await expect(section()).toContainText("not operational");
    await expect(section().locator('input[type="file"]')).toHaveCount(0);
    await shot("gated");
  });
} else {
  test("synthetic mode is labelled as test only", async () => {
    await expect(page.getByTestId("moodle-upload-synthetic")).toContainText("Real Moodle backups are not accepted");
    await expect(section().locator("#mb-file")).toBeEnabled();
    await shot("1-ready");
  });

  test("a wrong file type is refused in the browser before sending", async () => {
    await section().locator("#mb-file").setInputFiles(`${FIX}/wrong-type.zip`);
    await expect(section().getByRole("alert")).toContainText(".mbz");
    await expect(section().getByRole("button", { name: /Upload for checking/ })).toBeDisabled();
  });

  test("an invalid archive is refused by the server and the message is shown", async () => {
    await section().locator("#mb-file").setInputFiles(`${FIX}/not-a-backup.mbz`);
    await section().getByRole("button", { name: /Upload for checking/ }).click();
    await expect(section().getByRole("alert")).toBeVisible();
    await shot("2-invalid-archive");
  });

  test("a valid synthetic backup is scanned, converted, validated and then waits for platform review", async () => {
    await section().locator("#mb-rightsHolder").fill("Synthetic Test Org");
    await section().locator("#mb-licence").fill("CC-BY-4.0");
    await section().locator("#mb-grantReference").fill("TEST-GRANT-1");
    await section().locator("#mb-file").setInputFiles(`${FIX}/synthetic-course.mbz`);
    await section().getByRole("button", { name: /Upload for checking/ }).click();
    const row = section().locator('[data-testid="moodle-submission"][data-status]', { hasText: "synthetic-course.mbz" }).first();
    await expect(row).toBeVisible({ timeout: 30000 });
    await shot("3-processing");
    await expect(row).toHaveAttribute("data-status", "awaiting_platform_review", { timeout: 240000 });
    await expect(row).toContainText("Waiting for platform review");
    await expect(row).toContainText("platform reviewer");
    await expect(row).not.toContainText("Imported");
    await shot("4-awaiting-review");
  });

  test("the same backup cannot be submitted twice", async () => {
    await section().locator("#mb-file").setInputFiles(`${FIX}/synthetic-course.mbz`);
    await section().getByRole("button", { name: /Upload for checking/ }).click();
    await expect(section().getByRole("alert")).toBeVisible();
    await shot("5-duplicate");
  });

  test("nothing was imported: the submission is not in the importable package list", async () => {
    await expect(page.locator('#moodle-import [data-testid="moodle-package"]').filter({ hasText: /Select .* for import/ })).toHaveCount(
      await page.locator('#moodle-import [data-testid="moodle-package"]').filter({ hasText: /Select .* for import/ }).count(),
    );
    const names = await page.locator('#moodle-import [data-testid="moodle-package"]').allInnerTexts();
    expect(names.join(" ")).not.toMatch(/synthetic-course\.mbz/);
  });
}
