import { expect, test } from "@playwright/test";
import fs from "node:fs";

/** READ-ONLY smoke of the LIVE institution Course library (empty catalogue expected right after deployment). */
const ON = process.env.E2E_MOODLE === "1";
const BASE = process.env.E2E_BASE_URL ?? "http://127.0.0.1:5173";
const EVID = process.env.EVIDENCE_DIR ?? "evidence-library-live";
test.skip(!ON, "set E2E_MOODLE=1");
if (ON) fs.mkdirSync(EVID, { recursive: true });

test("live: Institution Admin opens Course library (empty) and Dataset setup still works", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("response", (r) => { if (r.status() >= 500) errors.push(`${r.status()} ${r.url()}`); });
  await page.goto(`${BASE}/login`);
  await page.getByLabel("Email").fill("admin@demo.edu");
  await page.getByLabel("Password", { exact: true }).fill("Demo@12345");
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.waitForURL(/\/app/);
  await page.getByRole("button", { name: "Administration" }).first().click();
  await page.getByRole("link", { name: "Course library" }).first().click();
  await expect(page.getByRole("heading", { name: "Course library", level: 1 })).toBeVisible({ timeout: 60000 });
  await expect(page.getByText("No courses available")).toBeVisible({ timeout: 60000 });
  await page.screenshot({ path: `${EVID}/1-live-library-empty.png`, fullPage: true });
  await page.getByRole("link", { name: "Dataset setup" }).first().click();
  await expect(page.locator("#moodle-import")).toBeVisible({ timeout: 90000 });
  await expect(page.getByTestId("moodle-header-status")).toContainText("Uploads closed");
  await page.screenshot({ path: `${EVID}/2-live-dataset-setup.png`, fullPage: true });
  fs.writeFileSync(`${EVID}/errors.txt`, errors.join("\n") || "none");
  expect(errors).toEqual([]);
});
