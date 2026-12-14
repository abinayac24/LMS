import { expect, test, type Page } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";

/** Course Library on the THROWAWAY rig (E2E_MOODLE=1): platform publishes, an institution imports, another sees nothing of it. */
const ON = process.env.E2E_MOODLE === "1";
const STAFF = process.env.E2E_BASE_URL ?? "http://127.0.0.1:5180";
const OTHER = process.env.E2E_OTHER_URL ?? "http://127.0.0.1:5182";
const API = process.env.E2E_API_URL ?? "http://127.0.0.1:8100";
const EVID = process.env.EVIDENCE_DIR ?? "evidence-library-ui";
const REVIEWER = { email: "reviewer@rig.platform.test", password: "Platf0rm!Secret99" };
const KEY = "python-fundamentals";
test.describe.configure({ mode: "serial", timeout: 240000 });
test.skip(!ON, "set E2E_MOODLE=1 against the throwaway rig");
if (ON) fs.mkdirSync(EVID, { recursive: true });

const go = (p: Page, to: string) => p.evaluate((x) => { window.history.pushState({}, "", x); window.dispatchEvent(new PopStateEvent("popstate")); }, to);
async function tenantLogin(page: Page, slug: string, base: string) {
  await page.goto(`${base}/login`);
  await page.getByLabel("Email").fill(`admin@${slug}.test`);
  await page.getByLabel("Password", { exact: true }).fill("Test@12345");
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.waitForURL(/\/app/);
}
function sha(): string {
  const dir = path.resolve("..", "datasets", KEY, "dist");
  const f = fs.readdirSync(dir).find((x) => x.endsWith(".sha256"))!;
  return fs.readFileSync(path.join(dir, f), "utf8").trim().split(/\s+/)[0];
}

test("1. platform admin builds and publishes a catalogue entry (evidence first)", async ({ browser, request }) => {
  const login = await request.post(`${API}/api/v1/platform/auth/login`, { data: REVIEWER });
  const token = (await login.json()).data.accessToken as string;
  const h = { Authorization: `Bearer ${token}` };
  const call = async (p: string, body: unknown) => { const r = await request.post(`${API}/api/v1/platform/library${p}`, { headers: h, data: body }); expect(r.status(), p).toBeLessThan(300); return (await r.json()).data; };
  const prov = await call("/providers", { key: "agnohire-ui", name: "AgnoHire", providerType: "agnohire" });
  const c = await call("/courses", { slug: "library-ui-course", providerId: prov.id, title: "Library UI Course", summary: "Synthetic catalogue entry for the browser test", subject: "Programming", level: "beginner", language: "en" });
  // publishing without evidence must fail
  const v = await call(`/courses/${c.id}/versions`, { versionLabel: "1.0", datasetKey: KEY, packageSha256: sha() });
  const early = await request.post(`${API}/api/v1/platform/library/courses/${c.id}/versions/${v.id}/publish`, { headers: h, data: {} });
  expect(early.status()).toBe(422);
  await call(`/courses/${c.id}/licence`, { licenceName: "Test Licence 1.0", rightsHolder: "AgnoHire", evidenceReference: "UI-TEST-1", redistributionAllowed: true, commercialUseAllowed: true, modificationAllowed: true });
  await call(`/courses/${c.id}/versions/${v.id}/publish`, {});
  const pl = await (await browser.newContext({ viewport: { width: 1360, height: 900 } })).newPage();
  await pl.goto(`${STAFF}/platform/login`);
  await pl.getByLabel("Email").fill(REVIEWER.email);
  await pl.getByLabel("Password", { exact: true }).fill(REVIEWER.password);
  await pl.getByRole("button", { name: "Sign in" }).click();
  await pl.waitForURL(/\/platform/);
  await pl.getByRole("link", { name: "Course library" }).click();
  const row = pl.getByTestId("platform-library-row").filter({ hasText: "Library UI Course" });
  await expect(row).toBeVisible({ timeout: 60000 });
  await expect(row).toContainText("draft");
  await pl.screenshot({ path: `${EVID}/1-platform-library-draft.png`, fullPage: true });
  await row.getByRole("button", { name: "Manage" }).click();
  await expect(pl.getByTestId("platform-library-manage")).toContainText("Redistribution currently evidenced");
  await pl.getByRole("button", { name: "Publish to all institutions" }).click();
  await expect(pl.getByTestId("platform-library-manage")).toContainText("published", { timeout: 30000 });
  await pl.screenshot({ path: `${EVID}/2-platform-library-manage.png`, fullPage: true });
});

test("2. institution browses, previews and imports; the import ends as a draft course", async ({ browser }) => {
  const page = await (await browser.newContext({ viewport: { width: 1360, height: 900 } })).newPage();
  await tenantLogin(page, "synthetic-uni", STAFF);
  await page.getByRole("button", { name: "Administration" }).first().click();
  await page.getByRole("link", { name: "Course library" }).first().click();
  await expect(page.getByRole("heading", { name: "Course library", level: 1 })).toBeVisible({ timeout: 60000 });
  const card = page.getByTestId("library-card").filter({ hasText: "Library UI Course" });
  await expect(card).toBeVisible({ timeout: 60000 });
  await page.getByLabel("Search courses").fill("library ui");
  await expect(page.getByTestId("library-card")).toHaveCount(1);
  await page.screenshot({ path: `${EVID}/3-institution-library.png`, fullPage: true });
  await card.getByRole("button", { name: "Details" }).click();
  const d = page.getByTestId("library-detail");
  await expect(d.getByTestId("library-licence")).toContainText("Test Licence 1.0");
  await page.screenshot({ path: `${EVID}/4-institution-detail.png` });
  await d.getByTestId("library-import").click();
  await expect(d.getByTestId("library-state")).not.toContainText("Not selected", { timeout: 30000 });
  await page.screenshot({ path: `${EVID}/5-import-requested.png` });
  await page.keyboard.press("Escape");
  await expect.poll(async () => {
    await page.getByLabel("Search courses").fill("library ui ");
    await page.getByLabel("Search courses").fill("library ui");
    return card.textContent();
  }, { timeout: 180000, intervals: [5000] }).toContain("Imported (draft course)");
  await page.screenshot({ path: `${EVID}/6-imported-draft.png`, fullPage: true });
  await card.getByRole("button", { name: "Details" }).click();
  await expect(page.getByTestId("library-import")).toHaveCount(0); // duplicate import is not offered
});

test("3. another institution sees the same catalogue and nothing of the first one's import; mobile fits", async ({ browser }) => {
  const other = await (await browser.newContext({ viewport: { width: 390, height: 844 } })).newPage();
  await tenantLogin(other, "other-uni", OTHER);
  await go(other, "/app/institution/course-library");
  const card = other.getByTestId("library-card").filter({ hasText: "Library UI Course" });
  await expect(card).toBeVisible({ timeout: 60000 });
  await expect(card).toContainText("Not selected");
  expect(await other.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(2);
  await other.screenshot({ path: `${EVID}/7-other-institution-mobile.png`, fullPage: true });
});

test("4. an institution token is refused by the platform library API", async ({ request }) => {
  const r = await request.post(`${API}/api/v1/auth/login`, { headers: { "X-Tenant-Slug": "synthetic-uni", "X-Portal": "admin" }, data: { email: "admin@synthetic-uni.test", password: "Test@12345" } });
  const t = (await r.json()).data.accessToken as string;
  const res = await request.get(`${API}/api/v1/platform/library/courses`, { headers: { "X-Tenant-Slug": "synthetic-uni", Authorization: `Bearer ${t}` } });
  expect([401, 403]).toContain(res.status());
});
