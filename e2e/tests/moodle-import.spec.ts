import { expect, test, type Browser, type Page } from "@playwright/test";
import fs from "node:fs";

/**
 * Browser acceptance of a Moodle-origin package imported through the EXISTING Dataset Setup page.
 * Opt-in (E2E_MOODLE=1) and meant ONLY for the throwaway rig (database lms_browser, synthetic tenants, a
 * synthetic Moodle fixture, an INVENTED reviewer decision). It never targets the development tenants.
 *   E2E_BASE_URL       staff app of tenant "synthetic-uni"   (rig: http://127.0.0.1:5180)
 *   E2E_STUDENT_URL    student portal of that tenant         (rig: http://127.0.0.1:5181)
 *   E2E_OTHER_URL      staff app of tenant "other-uni"       (rig: http://127.0.0.1:5182)
 */
const ON = process.env.E2E_MOODLE === "1";
const PASSWORD = "Test@12345"; // the throwaway rig's synthetic password
const STAFF = process.env.E2E_BASE_URL ?? "http://127.0.0.1:5180";
const STUDENT = process.env.E2E_STUDENT_URL ?? "http://127.0.0.1:5181";
const OTHER = process.env.E2E_OTHER_URL ?? "http://127.0.0.1:5182";
const EVID = "evidence-moodle";
const TITLE = "Synthetic Systems 101";

test.describe.configure({ mode: "serial", timeout: 180000 });
test.skip(!ON, "set E2E_MOODLE=1 against the throwaway rig");
if (ON) fs.mkdirSync(EVID, { recursive: true });

async function login(page: Page, base: string, email: string, landing: RegExp) {
  await page.goto(`${base}/login`);
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.waitForURL(landing);
}
const go = (page: Page, path: string) =>
  page.evaluate((to) => {
    window.history.pushState({}, "", to);
    window.dispatchEvent(new PopStateEvent("popstate"));
  }, path);
const shot = (page: Page, name: string) => page.screenshot({ path: `${EVID}/${name}.png`, fullPage: true });
const card = (page: Page, approved: boolean) =>
  page
    .locator("li")
    .filter({ has: page.getByRole("button", { name: `Details of ${TITLE}` }) })
    .filter({ hasText: approved ? "Review approved" : "Review pending" });

let admin: Page;

test.beforeAll(async ({ browser }: { browser: Browser }) => {
  admin = await (await browser.newContext({ viewport: { width: 1360, height: 900 } })).newPage();
  await login(admin, STAFF, "admin@synthetic-uni.test", /\/app/);
});

test("1-3 admin opens Dataset Setup: Moodle package is in the catalogue with its warnings; unapproved one is blocked", async () => {
  await go(admin, "/app/institution/dataset-setup");
  await expect(admin.getByRole("heading", { name: "Dataset setup" }).first()).toBeVisible();
  await expect(admin.getByText("3 of 3 datasets")).toBeVisible({ timeout: 45000 }); // cold catalogue scan
  const ok = card(admin, true);
  await expect(ok).toHaveCount(1);
  await expect(ok).toContainText("Available");
  await expect(ok).toContainText("Incomplete conversion");
  await expect(ok).toContainText("3 modules");
  // the unapproved package: unavailable, reasons shown, NO select control
  const blocked = card(admin, false);
  await expect(blocked).toContainText("Unavailable");
  await expect(blocked).toContainText("No authorised reviewer has approved");
  await expect(blocked.getByRole("button", { name: /Select .* for import/ })).toHaveCount(0);
  await shot(admin, "01-catalogue");
  // details: source, scan, unsupported content, conversion warning
  await ok.getByRole("button", { name: `Details of ${TITLE}` }).click();
  const dlg = admin.getByRole("dialog");
  await expect(dlg).toContainText("Source and governance");
  await expect(dlg).toContainText("Moodle course backup (converted)");
  await expect(dlg).toContainText("Unsupported content");
  await expect(dlg).toContainText("Incomplete conversion");
  await shot(admin, "02-details-warnings");
  await admin.keyboard.press("Escape");
});

test("4-5 admin chooses the Default dataset source, selects the Moodle package, imports; worker completes", async () => {
  await admin.locator('input[name="courses-mode"]').first().check(); // Default dataset
  await admin.locator('input[name="coding-mode"]').first().check(); // saved only; coding import is not available yet
  await admin.getByRole("button", { name: "Save configuration" }).click();
  await expect(admin.getByText("Not configured")).toHaveCount(0, { timeout: 15000 });
  const ok = card(admin, true);
  await ok.getByRole("button", { name: `Select ${TITLE} for import` }).click();
  await admin.getByRole("button", { name: /^Review import/ }).click();
  const dlg = admin.getByRole("dialog");
  await expect(dlg).toContainText("Import summary");
  await shot(admin, "03-import-summary");
  await dlg.getByRole("button", { name: "Start import" }).click();
  await expect(dlg).toBeHidden({ timeout: 60000 }); // start accepted (the success toast is transient)
  // progress is visible and ends in "Imported" (real worker)
  await expect(card(admin, true)).toContainText(/Importing|Queued|Imported/, { timeout: 30000 });
  await expect(card(admin, true)).toContainText("Imported", { timeout: 120000 });
  await shot(admin, "04-imported");
});

test("6 course appears in course management as a draft with the converted structure", async () => {
  await go(admin, "/app/lms/courses");
  const row = admin.getByRole("row").filter({ hasText: TITLE });
  await expect(row).toHaveCount(1);
  await expect(row).toContainText(/draft/i);
  await shot(admin, "05-courses-draft");
  await row.getByRole("button", { name: `Actions for ${TITLE}` }).click();
  await admin.getByRole("menuitem", { name: "Open content builder" }).click();
  await admin.waitForURL(/\/content$/);
  // the converted outline (modules and lessons) is shown in the builder, read straight from the converter's package
  for (const t of ["General", "Foundations", "Materials"]) await expect(admin.getByText(t).first()).toBeVisible();
  await shot(admin, "06-course-structure");
});

test("7 staff assign the course to the batch and publish it", async () => {
  await go(admin, "/app/lms/courses");
  const row = admin.getByRole("row").filter({ hasText: TITLE });
  await row.getByRole("button", { name: `Actions for ${TITLE}` }).click();
  await admin.getByRole("menuitem", { name: "Assign to students" }).click();
  const dlg = admin.getByRole("dialog");
  await dlg.locator("input[type=checkbox]").first().check();
  await dlg.getByRole("button", { name: "Save audience" }).click();
  await expect(dlg).toBeHidden({ timeout: 15000 });
  // the review gate: an imported course cannot go live while every lesson is still an unreviewed draft
  await row.getByRole("button", { name: `Actions for ${TITLE}` }).click();
  await admin.getByRole("menuitem", { name: "Publish course" }).click();
  await expect(admin.getByText(/Publish at least one lesson/i)).toBeVisible();
  await expect(row).toContainText(/draft/i);
  await shot(admin, "07a-publish-refused-until-reviewed");
  // staff review a lesson in the builder and publish it, then its section and module
  await row.getByRole("button", { name: `Actions for ${TITLE}` }).click();
  await admin.getByRole("menuitem", { name: "Open content builder" }).click();
  await admin.waitForURL(/\/content$/);
  await admin.getByRole("button", { name: /Read the course guide first\./ }).first().click();
  await admin.getByRole("button", { name: "Publish", exact: true }).first().click();
  await admin.getByRole("dialog").getByRole("button", { name: "Publish", exact: true }).click();
  await expect(admin.getByText(/Published\. Learners now see this version/)).toBeVisible();
  await expect(admin.getByText("Published", { exact: true }).first()).toBeVisible();
  await admin.getByRole("button", { name: "Actions for section General" }).click();
  await admin.getByRole("menuitem", { name: "Publish to learners" }).click();
  await admin.getByRole("button", { name: "Actions for module General" }).click();
  await admin.getByRole("menuitem", { name: "Publish to learners" }).click();
  await shot(admin, "07b-lesson-reviewed-and-published");
  // now the course itself
  await go(admin, "/app/lms/courses");
  await row.getByRole("button", { name: `Actions for ${TITLE}` }).click();
  await admin.getByRole("menuitem", { name: "Publish course" }).click();
  await expect(row).toContainText(/published/i);
  await shot(admin, "07c-course-published");
});

test("8 student sees and opens the published course in the Student Portal", async ({ browser }) => {
  const page = await (await browser.newContext({ viewport: { width: 1280, height: 860 } })).newPage();
  await login(page, STUDENT, "student@synthetic-uni.test", /\/student/);
  await go(page, "/student/learning");
  await expect(page.getByText(TITLE).first()).toBeVisible({ timeout: 20000 });
  await shot(page, "08-student-learning");
  await page.getByText(TITLE).first().click();
  await page.waitForTimeout(2500);
  await shot(page, "09-student-course");
  await expect(page.locator("body")).toContainText(/Lesson|Module/i);
  // mobile layout of the same page
  await page.setViewportSize({ width: 390, height: 800 });
  await shot(page, "10-student-course-mobile");
});

test("9 another institution cannot see the course", async ({ browser }) => {
  const page = await (await browser.newContext({ viewport: { width: 1360, height: 900 } })).newPage();
  await login(page, OTHER, "admin@other-uni.test", /\/app/);
  await go(page, "/app/lms/courses");
  await page.waitForTimeout(2500);
  await expect(page.getByText(TITLE)).toHaveCount(0);
  await shot(page, "11-other-tenant-courses");
  // the shared catalogue is visible, but nothing is imported there
  await go(page, "/app/institution/dataset-setup");
  await expect(page.getByText("3 of 3 datasets")).toBeVisible();
  await expect(card(page, true)).toContainText("Not imported");
  await shot(page, "12-other-tenant-catalogue");
});

test("10 re-import is not possible: package shows Imported, no select control, still one course", async () => {
  await go(admin, "/app/institution/dataset-setup");
  const ok = card(admin, true);
  await expect(ok).toContainText("Imported");
  await expect(ok.getByRole("button", { name: /Select .* for import/ })).toHaveCount(0);
  await shot(admin, "13-no-reimport");
  await go(admin, "/app/lms/courses");
  await expect(admin.getByRole("row").filter({ hasText: TITLE })).toHaveCount(1);
});
