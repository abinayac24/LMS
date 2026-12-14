import fs from "node:fs";

import { expect, test, type Page } from "@playwright/test";

/**
 * Admin course management acceptance at 390 px (mobile) and 1360 px (desktop): course list, builder, lesson editor,
 * review/publish controls and confirmation dialogs. Runs after the other moodle specs on the same throwaway rig.
 */
const ON = process.env.E2E_MOODLE === "1";
const PASSWORD = "Test@12345";
const STAFF = process.env.E2E_BASE_URL ?? "http://127.0.0.1:5180";
const EVID = "evidence-moodle";
const TITLE = "Synthetic Systems 101";

test.describe.configure({ mode: "serial", timeout: 180000 });
test.skip(!ON, "set E2E_MOODLE=1 against the throwaway rig");
if (ON) fs.mkdirSync(EVID, { recursive: true });

const go = (page: Page, path: string) =>
  page.evaluate((to) => {
    window.history.pushState({}, "", to);
    window.dispatchEvent(new PopStateEvent("popstate"));
  }, path);
const shot = (page: Page, name: string) => page.screenshot({ path: `${EVID}/${name}.png`, fullPage: true });
async function noOverflow(page: Page, what: string) {
  const o = await page.evaluate(() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth }));
  expect(o.sw, `${what}: horizontal overflow (scrollWidth ${o.sw} > ${o.iw})`).toBeLessThanOrEqual(o.iw + 1);
}
async function dialogFits(page: Page, what: string) {
  const dlg = page.getByRole("dialog").or(page.getByRole("alertdialog")).first();
  await expect(dlg).toBeVisible();
  const box = (await dlg.boundingBox())!;
  const vp = page.viewportSize()!;
  expect(box.x, `${what}: dialog left edge`).toBeGreaterThanOrEqual(-1);
  expect(box.x + box.width, `${what}: dialog right edge`).toBeLessThanOrEqual(vp.width + 1);
  expect(box.y, `${what}: dialog top`).toBeGreaterThanOrEqual(-1);
  expect(box.y + box.height, `${what}: dialog bottom`).toBeLessThanOrEqual(vp.height + 1);
}
async function loginAdmin(page: Page) {
  await page.goto(`${STAFF}/login`);
  await page.getByLabel("Email").fill("admin@synthetic-uni.test");
  await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.waitForURL(/\/app/);
}

for (const vp of [
  { name: "mobile", width: 390, height: 844, touch: true },
  { name: "desktop", width: 1360, height: 900, touch: false },
]) {
  test(`admin course management at ${vp.name} (${vp.width}px)`, async ({ browser }) => {
    const ctx = await browser.newContext({
      viewport: { width: vp.width, height: vp.height },
      hasTouch: vp.touch,
      isMobile: vp.touch,
    });
    const page = await ctx.newPage();
    await loginAdmin(page);
    const tag = vp.name;

    // 1. course list
    await go(page, "/app/lms/courses");
    await expect(page.getByText(TITLE).first()).toBeVisible({ timeout: 45000 });
    await noOverflow(page, "course list");
    await shot(page, `30-${tag}-course-list`);
    const actions = page.getByRole("button", { name: `Actions for ${TITLE}` });
    await expect(actions.first()).toBeVisible();
    const ab = (await actions.first().boundingBox())!;
    expect(ab.x + ab.width, "row actions button reachable on screen").toBeLessThanOrEqual(vp.width + 1);
    if (vp.touch) expect(Math.min(ab.width, ab.height), "touch target").toBeGreaterThanOrEqual(32);

    // the course must be published to exercise unpublish (earlier runs may have left it as a draft)
    const rowOf = () => page.getByRole("row").filter({ hasText: TITLE });
    if (/draft/i.test(await rowOf().innerText())) {
      await actions.first().click();
      await page.getByRole("menuitem", { name: "Publish course" }).click();
      await expect(rowOf()).toContainText(/published/i, { timeout: 20000 });
    }
    // 2. row menu, unpublish confirmation, assign dialog
    await actions.first().click();
    await shot(page, `31-${tag}-row-menu`);
    const unpublish = page.getByRole("menuitem", { name: "Unpublish course" });
    await expect(unpublish).toBeVisible();
    await unpublish.click();
    await dialogFits(page, "unpublish confirmation");
    await shot(page, `32-${tag}-unpublish-confirm`);
    await expect(page.getByRole("alertdialog")).toContainText(/Students will stop seeing this course/);
    await page.getByRole("alertdialog").getByRole("button", { name: "Cancel" }).click();
    await expect(page.getByRole("alertdialog")).toBeHidden();
    await expect(page.getByRole("row").filter({ hasText: TITLE })).toContainText(/published/i); // cancel changed nothing
    // confirming really unpublishes; then publish again so the rig stays as the other specs expect
    await actions.first().click();
    await unpublish.click();
    await page.getByRole("alertdialog").getByRole("button", { name: "Unpublish course" }).click();
    await expect(page.getByRole("row").filter({ hasText: TITLE })).toContainText(/draft/i, { timeout: 20000 });
    await actions.first().click();
    await page.getByRole("menuitem", { name: "Publish course" }).click();
    await expect(page.getByRole("row").filter({ hasText: TITLE })).toContainText(/published/i, { timeout: 20000 });
    await actions.first().click();
    await page.getByRole("menuitem", { name: "Assign to students" }).click();
    await dialogFits(page, "assign dialog");
    await shot(page, `33-${tag}-assign-dialog`);
    await page.keyboard.press("Escape");
    await expect(page.getByRole("dialog")).toBeHidden();

    // 3. builder
    await actions.first().click();
    await page.getByRole("menuitem", { name: "Open content builder" }).click();
    await page.waitForURL(/\/content$/);
    await expect(page.getByText("Foundations").first()).toBeVisible();
    await noOverflow(page, "builder");
    await shot(page, `34-${tag}-builder`);

    // 4. outline action menus (module / section) and the lesson editor
    await page.getByRole("button", { name: "Actions for module General" }).click();
    await shot(page, `35-${tag}-module-menu`);
    await page.keyboard.press("Escape");
    await page.getByRole("button", { name: /Read the course guide first\./ }).first().click();
    const editor = page.getByLabel("Lesson editor");
    await expect(editor.getByRole("button").first()).toBeVisible({ timeout: 20000 });
    // on a phone the editor is stacked under the outline: choosing a lesson must bring it into view
    await expect(editor).toBeInViewport({ timeout: 10000 });
    await noOverflow(page, "lesson editor");
    await shot(page, `36-${tag}-lesson-editor`);
    const publish = editor.getByRole("button", { name: "Publish", exact: true }).first();
    await editor.getByLabel("Minutes").fill("7"); // an unsaved edit enables Save draft / Publish (never saved here)
    await expect(publish).toBeEnabled();
    {
      await publish.click();
      await dialogFits(page, "lesson publish dialog");
      await shot(page, `37-${tag}-lesson-publish-dialog`);
      await page.getByRole("dialog").getByRole("button", { name: /Cancel/ }).click();
      await expect(page.getByRole("dialog")).toBeHidden();
    }
    await noOverflow(page, "builder after dialogs");
    await ctx.close();
  });
}
