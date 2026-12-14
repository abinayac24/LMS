import { execFileSync } from "node:child_process";
import fs from "node:fs";

import { expect, test, type Page } from "@playwright/test";

/**
 * Second browser acceptance for controlled user acceptance (UAT), synthetic data only, throwaway rig only.
 * Runs after moodle-import.spec.ts on the same rig (the main package is already imported and published there).
 *  A. a FAILED import (licence withdrawn after the job was queued), its message, Retry refused while the withdrawal
 *     stands, re-approval, Retry succeeds, no duplicate course -- all at a 390 px (mobile) viewport
 *  B. faculty cannot reach Dataset setup nor publish
 * Opt-in: E2E_MOODLE=1. The rig's worker container and decision script are driven with docker (rig names only).
 */
const ON = process.env.E2E_MOODLE === "1";
const PASSWORD = "Test@12345";
const STAFF = process.env.E2E_BASE_URL ?? "http://127.0.0.1:5180";
const EVID = "evidence-moodle";
const RETRY_TITLE = "Synthetic Retry Lab 202";
const RETRY_KEY = "moodle-synthetic-retry-lab";

test.describe.configure({ mode: "serial", timeout: 240000 });
test.skip(!ON, "set E2E_MOODLE=1 against the throwaway rig");
if (ON) fs.mkdirSync(EVID, { recursive: true });

const docker = (...args: string[]) => execFileSync("docker", args, { encoding: "utf-8", env: { ...process.env, MSYS_NO_PATHCONV: "1" } });
const decide = (decision: "revoked" | "approved") =>
  docker("exec", "-e", "PYTHONPATH=/srv", "lmsbr-backend", "python", "/srv/rig/decide_browser.py", RETRY_KEY, decision);

async function login(page: Page, email: string) {
  await page.goto(`${STAFF}/login`);
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.waitForURL(/\/(app|student)(\/|$)/);
}
const go = (page: Page, path: string) =>
  page.evaluate((to) => {
    window.history.pushState({}, "", to);
    window.dispatchEvent(new PopStateEvent("popstate"));
  }, path);
const shot = (page: Page, name: string) => page.screenshot({ path: `${EVID}/${name}.png`, fullPage: true });
const card = (page: Page) =>
  page.locator("li").filter({ has: page.getByRole("button", { name: `Details of ${RETRY_TITLE}` }) });
async function noHorizontalOverflow(page: Page, label: string) {
  const o = await page.evaluate(() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth }));
  expect(o.sw, `${label}: page is wider than the viewport (${o.sw} > ${o.iw})`).toBeLessThanOrEqual(o.iw + 1);
}

test("A1 mobile: catalogue, selection and import summary fit a 390 px screen; the import is queued", async ({ browser }) => {
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true });
  const page = await ctx.newPage();
  (globalThis as any).__mobile = page;
  await login(page, "admin@synthetic-uni.test");
  await go(page, "/app/institution/dataset-setup");
  await expect(page.getByText(/\d+ of \d+ datasets/)).toBeVisible({ timeout: 45000 });
  await noHorizontalOverflow(page, "dataset setup");
  await shot(page, "20-mobile-catalogue");
  const c = card(page);
  await expect(c).toContainText("Review approved");
  await expect(c.getByRole("button", { name: `Select ${RETRY_TITLE} for import` })).toBeVisible();
  // hold the worker so the job stays queued while the licence is withdrawn
  docker("stop", "lmsbr-worker");
  await c.getByRole("button", { name: `Select ${RETRY_TITLE} for import` }).click();
  await page.getByRole("button", { name: /^Review import/ }).click();
  const dlg = page.getByRole("dialog");
  await expect(dlg).toContainText("Import summary");
  const box = await dlg.boundingBox();
  expect(box && box.x >= 0 && box.x + box.width <= 391, "summary dialog is inside the screen").toBeTruthy();
  await shot(page, "21-mobile-import-summary");
  await dlg.getByRole("button", { name: "Start import" }).click();
  await expect(dlg).toBeHidden({ timeout: 60000 });
  await expect(card(page)).toContainText(/Queued|Importing/, { timeout: 30000 });
  await noHorizontalOverflow(page, "queued state");
  await shot(page, "22-mobile-queued");
});

test("A2 licence withdrawn after queueing: the import FAILS with a readable error; nothing was imported", async () => {
  const page: Page = (globalThis as any).__mobile;
  decide("revoked");
  docker("start", "lmsbr-worker");
  // the page polls while a run is active; reload once to be independent of timing
  await expect
    .poll(async () => {
      await page.reload();
      await page.getByText(/\d+ of \d+ datasets/).waitFor({ timeout: 45000 });
      return /import failed/i.test(await card(page).innerText());
    }, { timeout: 120000, intervals: [4000] })
    .toBe(true);
  const text = await card(page).innerText();
  expect(text, "the failed card must say why").toMatch(/Approval revoked|cannot be imported/i);
  await expect(page.getByText(/No course was created/).first()).toBeVisible();
  await expect(page.getByText(/GOVERNANCE_BLOCKED/).first()).toBeVisible();
  await noHorizontalOverflow(page, "failed state");
  await shot(page, "23-mobile-failed");
  // no course was created for it
  await go(page, "/app/lms/courses");
  await expect(page.getByText(RETRY_TITLE)).toHaveCount(0);
});

test("A3 Retry is NOT offered while the withdrawal stands (explained); after re-approval Retry recovers; exactly one course", async () => {
  const page: Page = (globalThis as any).__mobile;
  await go(page, "/app/institution/dataset-setup");
  await expect(page.getByText(/\d+ of \d+ datasets/)).toBeVisible({ timeout: 45000 });
  // while revoked the card is blocked: no select / import control may be offered
  await expect(card(page).getByRole("button", { name: /Select .* for import/ })).toHaveCount(0);
  // governance blocks the package: NO actionable Retry; the page explains and points to the platform administrator
  await expect(page.getByRole("button", { name: /Retry failed/ })).toHaveCount(0);
  await expect(page.getByRole("alert").filter({ hasText: /cannot be retried/i })).toContainText(/platform administrator/i);
  await expect(page.getByText(/cannot be retried until the platform approves/i).first()).toBeVisible();
  await expect(card(page)).not.toContainText("Imported");
  await noHorizontalOverflow(page, "retry blocked");
  await shot(page, "24-mobile-retry-blocked-notice");
  decide("approved");
  // the page is a snapshot: after re-approval a reload shows Retry again (poll in case a reload races a cold validation)
  await expect.poll(async () => {
    await page.reload(); // real reload: client-side navigation would serve the 15 s query cache
    await page.getByText(/\d+ of \d+ datasets/).waitFor({ timeout: 45000 });
    return page.getByRole("button", { name: /Retry failed/ }).count();
  }, { timeout: 120000, intervals: [3000] }).toBeGreaterThan(0);
  await expect(page.getByRole("alert").filter({ hasText: /cannot be retried/i })).toHaveCount(0);
  await page.getByRole("button", { name: /Retry failed/ }).click();
  await expect(card(page)).toContainText("Imported", { timeout: 120000 });
  await noHorizontalOverflow(page, "recovered state");
  await shot(page, "25-mobile-recovered");
  // duplicate protection: one course with that title, and the retry control is gone
  await go(page, "/app/lms/courses");
  await expect(page.getByRole("row").filter({ hasText: RETRY_TITLE })).toHaveCount(1, { timeout: 45000 });
  await go(page, "/app/institution/dataset-setup");
  await expect(page.getByRole("button", { name: /Retry failed/ })).toHaveCount(0);
  await expect(card(page).getByRole("button", { name: /Select .* for import/ })).toHaveCount(0);
});

test("B faculty cannot reach Dataset setup or publish; no publish control is offered", async ({ browser, request }) => {
  const ctx = await browser.newContext({ viewport: { width: 1360, height: 900 } });
  const page = await ctx.newPage();
  await login(page, "faculty@synthetic-uni.test");
  await expect(page.getByRole("link", { name: "Dataset setup", exact: true })).toHaveCount(0);
  await go(page, "/app/institution/dataset-setup");
  await expect(page.getByText("You don't have access to this page")).toBeVisible();
  await shot(page, "26-faculty-dataset-setup-denied");
  // the server refuses too, whatever the screen shows
  const login1 = await request.post(`${STAFF}/api/v1/auth/login`, {
    headers: { "X-Tenant-Slug": "synthetic-uni" }, data: { email: "faculty@synthetic-uni.test", password: PASSWORD },
  });
  const token = (await login1.json()).data.accessToken as string;
  const admin = await request.post(`${STAFF}/api/v1/auth/login`, {
    headers: { "X-Tenant-Slug": "synthetic-uni" }, data: { email: "admin@synthetic-uni.test", password: PASSWORD },
  });
  const adminToken = (await admin.json()).data.accessToken as string;
  const courses = (await (await request.get(`${STAFF}/api/v1/courses`, { headers: { Authorization: `Bearer ${adminToken}`, "X-Tenant-Slug": "synthetic-uni" } })).json()).data as { id: string }[];
  expect(courses.length).toBeGreaterThanOrEqual(2);
  const hdr = { Authorization: `Bearer ${token}`, "X-Tenant-Slug": "synthetic-uni" };
  const start = await request.post(`${STAFF}/api/v1/dataset-setup/start`, { headers: hdr, data: { keys: [RETRY_KEY] } });
  expect([401, 403]).toContain(start.status());
  const unpublish = await request.post(`${STAFF}/api/v1/courses/${courses[0].id}/unpublish`, { headers: hdr });
  expect([403, 404]).toContain(unpublish.status());
  const publish = await request.post(`${STAFF}/api/v1/courses/${courses[0].id}/publish`, { headers: hdr });
  expect([403, 404]).toContain(publish.status());
  // and the Courses page, if the role may see it, offers no publish action
  await go(page, "/app/lms/courses");
  await page.waitForTimeout(2500);
  await shot(page, "27-faculty-courses");
  expect(await page.getByRole("menuitem", { name: "Publish course" }).count()).toBe(0);
});
