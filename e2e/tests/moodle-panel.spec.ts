import { expect, test, type Browser, type Page } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";

/**
 * Browser verification of the "Moodle course backups" section of Dataset Setup.
 * Opt-in (E2E_MOODLE=1) and ONLY for the throwaway rig (database lms_browser, synthetic tenants and packages built from
 * the converter's own test fixture, an INVENTED reviewer). No real Moodle backup is involved and nothing is published.
 * Rig: staff app of tenant "synthetic-uni" on :5180, student portal :5181, rig dataset folder in RIG_DATASETS.
 */
const ON = process.env.E2E_MOODLE === "1";
const PASSWORD = "Test@12345"; // the throwaway rig's synthetic password
const STAFF = process.env.E2E_BASE_URL ?? "http://127.0.0.1:5180";
const STUDENT = process.env.E2E_STUDENT_URL ?? "http://127.0.0.1:5181";
const DATASETS = process.env.RIG_DATASETS ?? "";
const EVID = process.env.EVIDENCE_DIR ?? "evidence-moodle-ui-run2"; // the baseline run1 folder is never overwritten

test.describe.configure({ mode: "serial", timeout: 240000 });
test.skip(!ON, "set E2E_MOODLE=1 against the throwaway rig");
if (ON) fs.mkdirSync(EVID, { recursive: true });

const K = {
  ready: "moodle-synthetic-systems-101",
  ready2: "moodle-synthetic-retry-lab",
  pending: "moodle-synthetic-systems-101-unapproved",
  revoked: "moodle-synthetic-revoked",
  infected: "moodle-synthetic-infected",
  tampered: "moodle-synthetic-tampered",
};
const TITLE = "Synthetic Systems 101";

async function login(page: Page, base: string, email: string, landing: RegExp) {
  await page.goto(`${base}/login`);
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.waitForURL(landing);
}
const go = (page: Page, p: string) =>
  page.evaluate((to) => {
    window.history.pushState({}, "", to);
    window.dispatchEvent(new PopStateEvent("popstate"));
  }, p);
const shot = (page: Page, name: string) => page.screenshot({ path: `${EVID}/${name}.png`, fullPage: true });
const panel = (page: Page) => page.locator("#moodle-import");
const pkg = (page: Page, key: string) => panel(page).locator(`[data-dataset-key="${key}"]`);
const stages = (card: ReturnType<typeof pkg>) => card.locator("ol > li");
async function open(card: ReturnType<typeof pkg>) {
  const d = card.locator("details").first();
  if (!(await d.evaluate((el) => (el as HTMLDetailsElement).open))) await card.locator("details > summary").click();
  await expect(d).toHaveJSProperty("open", true);
}
async function stageStates(card: ReturnType<typeof pkg>): Promise<string[]> {
  const out: string[] = [];
  const n = await stages(card).count();
  for (let i = 0; i < n; i++) {
    const t = (await stages(card).nth(i).innerText()).replace(/\s+/g, " ");
    out.push(/Not started/.test(t) ? "waiting" : /Blocked/.test(t) ? "blocked" : /In progress/.test(t) ? "active" : /Pending/.test(t) ? "pending" : /Done\b/.test(t.replace("Done by:", "")) ? "done" : "?");
  }
  return out;
}

// everything the browser reports while the admin session is open
const consoleProblems: string[] = [];
const failedRequests: string[] = [];
const apiErrors: string[] = [];
const apiCalls = new Map<string, number>();
function watch(page: Page) {
  page.on("console", (m) => { if (m.type() === "error" || m.type() === "warning") consoleProblems.push(`${m.type()}: ${m.text()}`); });
  page.on("pageerror", (e) => consoleProblems.push(`pageerror: ${e.message}`));
  page.on("requestfailed", (r) => failedRequests.push(`${r.method()} ${r.url()} ${r.failure()?.errorText}`));
  page.on("response", (r) => {
    const u = new URL(r.url());
    if (!u.pathname.startsWith("/api/")) return;
    const key = `${r.request().method()} ${u.pathname.replace(/[0-9a-f-]{36}/g, ":id")}`;
    apiCalls.set(key, (apiCalls.get(key) ?? 0) + 1);
    if (r.status() >= 400) apiErrors.push(`${r.status()} ${key}`);
  });
}

let admin: Page;
test.beforeAll(async ({ browser }: { browser: Browser }) => {
  admin = await (await browser.newContext({ viewport: { width: 1360, height: 900 } })).newPage();
  watch(admin);
  await login(admin, STAFF, "admin@synthetic-uni.test", /\/app/);
  await go(admin, "/app/institution/dataset-setup");
  await expect(panel(admin)).toBeVisible({ timeout: 60000 });
  await expect(pkg(admin, K.ready)).toBeVisible({ timeout: 90000 }); // cold catalogue scan
});

test("1 the Moodle section is visible, distinct from native packages, and explains how Moodle backups are checked", async () => {
  await expect(panel(admin).getByRole("heading", { name: "Moodle course backups" })).toBeVisible();
  await expect(panel(admin)).toContainText("approved by a platform reviewer");
  await expect(panel(admin)).toContainText("draft");
  // the approved and unapproved fixtures are told apart on screen (catalog.json title only; same package, key unchanged)
  await expect(pkg(admin, K.ready).getByRole("heading", { name: "Synthetic Systems 101", exact: true })).toBeVisible();
  await expect(pkg(admin, K.pending).getByRole("heading", { name: "Synthetic Systems 101 (unapproved copy)", exact: true })).toBeVisible();
  await expect(panel(admin).locator("input[type=file]")).toHaveCount(0);
  await expect(panel(admin).getByRole("button", { name: /upload/i })).toHaveCount(0);
  // 6 synthetic Moodle packages: 2 ready, 1 waiting, 3 blocked (revoked, infected scan, tampered review)
  const sum = panel(admin).getByLabel("Moodle packages by status");
  await expect(sum).toContainText("6 listed");
  await expect(sum).toContainText("2 ready");
  await expect(sum).toContainText("1 waiting for platform review");
  await expect(sum).toContainText("3 blocked");
  await expect(sum).toContainText("0 imported as draft");
  // no native package leaks into the Moodle section
  for (const t of ["Python Fundamentals", "C Programming", "Java Basics"]) await expect(panel(admin)).not.toContainText(t);
  await shot(admin, "01-moodle-section-desktop");
});

test("2 a ready package shows all 9 stages with their real states", async () => {
  const c = pkg(admin, K.ready);
  await expect(c).toContainText("Ready to import");
  await expect(c).toContainText("Moodle backup");
  await expect(c).toContainText("Incomplete conversion");
  await expect(c).toContainText("Progress: 7 of 9 steps done");
  await open(c);
  await expect(stages(c)).toHaveCount(9);
  expect(await stageStates(c)).toEqual(["done", "done", "done", "done", "done", "done", "done", "pending", "waiting"]);
  const t = (await c.innerText()).replace(/\s+/g, " ");
  for (const s of [
    "Moodle backup converted to a course package", "Package structure validated", "Source, copyright and licence", "Privacy review",
    "Unsupported Moodle activities reviewed", "Malware scan by the server", "Approval by an authorised platform reviewer",
    "Imported into your institution as a draft course", "Review the draft, then publish and assign it",
  ]) expect(t).toContain(s);
  expect(t).toContain("Detected by conversion: ");         // incomplete conversion is reported with counts
  expect(t).toMatch(/\d+ unsupported activities/);
  expect(t).toContain("Reviewer decisions: 16 item(s): 16 accepted");
  expect(t).toContain("Counted separately from the activities detected by conversion");
  expect(t).toContain("Nothing unsupported is shown to learners");
  expect(t).toContain("Synthetic Test Org");               // rights holder (invented)
  expect(t).toContain("16 item(s): 16 accepted");          // unsupported activities, all dispositioned
  expect(t).toMatch(/clean · clamav ClamAV/i);                     // the server scan record
  expect(t).toContain("Done by: Platform operator");
  expect(t).toContain("Done by: Your staff");
  await shot(admin, "02-ready-package-9-stages");
});

test("3 pending review, revoked approval, infected scan and tampered review are blocked, never selectable", async () => {
  // waiting for the platform
  const p = pkg(admin, K.pending);
  await expect(p).toContainText("Waiting for platform review");
  await expect(p).toContainText("Import blocked. Review the blocking reason below.");
  await expect(p.getByRole("button", { name: /Select .* for import/ })).toHaveCount(0);
  await open(p);
  const ps = await stageStates(p);
  expect(ps[7]).toBe("waiting"); // import not started
  expect(ps).not.toEqual(Array(9).fill("done"));
  // revoked
  const r = pkg(admin, K.revoked);
  await expect(r).toContainText("Approval revoked");
  await expect(r.getByRole("button", { name: /Select .* for import/ })).toHaveCount(0);
  await open(r);
  expect((await stageStates(r))[6]).toBe("blocked"); // approval stage
  expect(await r.innerText()).toMatch(/approval was revoked/i);
  // infected server scan
  const i = pkg(admin, K.infected);
  await expect(i).toContainText("Review blocked");
  await expect(i.getByRole("button", { name: /Select .* for import/ })).toHaveCount(0);
  await open(i);
  expect((await stageStates(i))[5]).toBe("blocked"); // malware scan stage
  expect(await i.innerText()).toMatch(/infected/);
  // review edited after sealing
  const t = pkg(admin, K.tampered);
  await expect(t).toContainText("Review invalid");
  await expect(t.getByRole("button", { name: /Select .* for import/ })).toHaveCount(0);
  await open(t);
  expect(await stageStates(t)).not.toEqual(Array(9).fill("done"));
  // every blocked card uses the same permanent wording and never the old temporary wording
  for (const k of [K.pending, K.revoked, K.infected, K.tampered]) {
    await expect(pkg(admin, k)).toContainText("Import blocked. Review the blocking reason below.");
    await expect(pkg(admin, k)).not.toContainText("This package cannot be imported yet");
    await expect(pkg(admin, k)).not.toContainText("until then");
  }
  // permanent states (revoked, infected scan, tampered review) never use temporary wording at all.
  // The pending package is genuinely temporary (a reviewer has not finished), so "yet" is accurate there.
  for (const k of [K.revoked, K.infected, K.tampered]) {
    const text = await pkg(admin, k).innerText();
    expect(text, k).not.toMatch(/\byet\b|for now|until then/i);
  }
  // the ready packages carry no blocked notice
  for (const k of [K.ready, K.ready2]) await expect(pkg(admin, k)).not.toContainText("Import blocked");
  await shot(admin, "03-blocked-states");
});

test("4 Details of a Moodle package shows its source, rights, scan and approval", async () => {
  await pkg(admin, K.ready).getByRole("button", { name: `Details of ${TITLE}` }).click();
  const dlg = admin.getByRole("dialog");
  await expect(dlg).toContainText("Source and governance");
  await expect(dlg).toContainText("Moodle course backup (converted)");
  await expect(dlg).toContainText("Synthetic Test Org");
  await expect(dlg).toContainText("CC-BY-4.0");
  await expect(dlg).toContainText("Unsupported activities detected by conversion");
  await expect(dlg).toContainText("Unsupported items needing a reviewer decision");
  await expect(dlg).toContainText("Counted separately");
  await expect(dlg).toContainText("Malware scan (server)");
  await expect(dlg).toContainText("Authorised approval");
  await shot(admin, "04-details-ready");
  await admin.keyboard.press("Escape");
  await pkg(admin, K.revoked).getByRole("button", { name: "Details of Synthetic Revoked Course 301" }).click();
  await expect(admin.getByRole("dialog")).toContainText("Approval revoked");
  await expect(admin.getByRole("dialog")).toContainText("cannot be selected for import");
  await shot(admin, "05-details-revoked");
  await admin.keyboard.press("Escape");
});

test("5 native packages are unchanged: still listed and badged as native, with no governance state", async () => {
  const cat = admin.locator("section, div").filter({ has: admin.getByRole("heading", { name: "Dataset catalogue" }) }).last();
  for (const t of ["Python Fundamentals", "C Programming", "Java Basics"]) {
    const row = admin.locator("li").filter({ has: admin.getByRole("button", { name: `Details of ${t}` }) });
    await expect(row).toHaveCount(1);
    await expect(row).toContainText("Native package");
    await expect(row).toContainText("Available");
    await expect(row).not.toContainText("Moodle backup");
    await expect(row).not.toContainText("Review pending");
  }
  // Moodle packages are badged in the catalogue as well
  const m = admin.locator("li").filter({ has: admin.getByRole("button", { name: "Details of Synthetic Revoked Course 301" }) });
  await expect(m.filter({ hasText: "Moodle backup" }).first()).toBeVisible();
  void cat;
  await shot(admin, "06-catalogue-native-and-moodle");
});

test("6 Select for import is disabled until Default dataset is saved, then works and survives the same selection state", async () => {
  const sel = pkg(admin, K.ready).getByRole("button", { name: `Select ${TITLE} for import` });
  await expect(sel).toBeDisabled();
  await expect(pkg(admin, K.ready)).toContainText("Choose Default dataset under Content sources and save to import.");
  await admin.locator('input[name="courses-mode"]').first().check(); // Default dataset
  await admin.locator('input[name="coding-mode"]').first().check();
  await admin.getByRole("button", { name: "Save configuration" }).click();
  await expect(admin.getByText("Not configured")).toHaveCount(0, { timeout: 15000 });
  await expect(sel).toBeEnabled();
  await sel.click();
  await expect(sel).toHaveAttribute("aria-pressed", "true");
  await expect(sel).toContainText("Selected for import");
  // blocked packages still cannot be selected even though selection is now on
  for (const k of [K.pending, K.revoked, K.infected, K.tampered]) await expect(pkg(admin, k).getByRole("button", { name: /Select .* for import/ })).toHaveCount(0);
  await shot(admin, "07-selected-for-import");
});

test("7 import creates a DRAFT course only; the Moodle card moves to 'Imported as draft'; nothing is published", async () => {
  await admin.getByRole("button", { name: /^Review import/ }).click();
  const dlg = admin.getByRole("dialog");
  await expect(dlg).toContainText("Import summary");
  await expect(dlg).toContainText(TITLE);
  await shot(admin, "08-import-summary");
  await dlg.getByRole("button", { name: "Start import" }).click();
  await expect(dlg).toBeHidden({ timeout: 60000 });
  const c = pkg(admin, K.ready);
  await expect(c).toContainText("Imported as draft", { timeout: 150000 }); // real worker
  await expect(c.getByRole("button", { name: /Select .* for import/ })).toHaveCount(0);
  await expect(c.getByRole("link", { name: "Review draft course" })).toBeVisible();
  await open(c);
  const st = await stageStates(c);
  expect(st[7]).toBe("done");     // imported
  expect(st[8]).toBe("pending");  // staff review still to do: never auto-published
  expect(await c.innerText()).toContain("It is not published");
  await expect(panel(admin).getByLabel("Moodle packages by status")).toContainText("1 imported as draft");
  await shot(admin, "09-imported-draft");
});

test("8 staff review: the course is a Draft with hidden lessons, learners see nothing", async () => {
  await pkg(admin, K.ready).getByRole("link", { name: "Review draft course" }).click();
  await admin.waitForURL(/\/app\/lms\/courses/);
  const row = admin.getByRole("row").filter({ hasText: TITLE });
  await expect(row).toHaveCount(1);
  await expect(row).toContainText(/draft/i);
  await expect(row).not.toContainText(/published/i);
  await shot(admin, "10-course-draft");
  await row.getByRole("button", { name: `Actions for ${TITLE}` }).click();
  await admin.getByRole("menuitem", { name: "Open content builder" }).click();
  await admin.waitForURL(/\/content$/);
  for (const t of ["General", "Foundations", "Materials"]) await expect(admin.getByText(t).first()).toBeVisible();
  await expect(admin.getByText(/Hidden|Draft/).first()).toBeVisible();
  await shot(admin, "11-builder-draft-lessons");
  // a student of the same institution does not see the draft
  const sctx = await admin.context().browser()!.newContext({ viewport: { width: 1280, height: 800 } });
  const student = await sctx.newPage();
  await login(student, STUDENT, "student@synthetic-uni.test", /\/student/);
  await go(student, "/student/learning");
  // wait for the learner screen to finish loading its courses (the dev server never reaches "network idle")
  await expect(student.getByText("No courses yet")).toBeVisible({ timeout: 30000 });
  await expect(student.getByText(TITLE)).toHaveCount(0);
  await shot(student, "12-student-sees-no-draft");
  await sctx.close();
  await go(admin, "/app/institution/dataset-setup");
  await expect(pkg(admin, K.ready)).toBeVisible({ timeout: 60000 });
});

test("9 a native package still imports exactly as before (draft course, history row)", async () => {
  const row = admin.locator("li").filter({ has: admin.getByRole("button", { name: "Details of C Programming" }) });
  await row.getByRole("button", { name: "Select C Programming for import" }).click();
  await admin.getByRole("button", { name: /^Review import/ }).click();
  await expect(admin.getByRole("dialog")).toContainText("C Programming");
  await admin.getByRole("dialog").getByRole("button", { name: "Start import" }).click();
  await expect(admin.getByRole("dialog")).toBeHidden({ timeout: 60000 });
  await expect(row).toContainText("Imported", { timeout: 180000 });
  await expect(admin.getByText("Imported datasets and history")).toBeVisible();
  await shot(admin, "13-native-imported");
  // and it is not shown in the Moodle section
  await expect(panel(admin)).not.toContainText("C Programming");
});

test("10 mobile (390 px): no horizontal overflow, stages readable, Details reachable", async ({ browser }) => {
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
  const m = await ctx.newPage();
  watch(m);
  await login(m, STAFF, "admin@synthetic-uni.test", /\/app/);
  await go(m, "/app/institution/dataset-setup");
  await expect(pkg(m, K.revoked)).toBeVisible({ timeout: 90000 });
  const over = await m.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(over).toBeLessThanOrEqual(1);
  await pkg(m, K.revoked).scrollIntoViewIfNeeded();
  await open(pkg(m, K.revoked));
  await expect(stages(pkg(m, K.revoked))).toHaveCount(9);
  // every stage's text fits the card (no clipped overflow)
  const clipped = await pkg(m, K.revoked).evaluate((el) => [...el.querySelectorAll("*")].filter((n) => (n as HTMLElement).scrollWidth > (n as HTMLElement).clientWidth + 1 && getComputedStyle(n).overflowX === "visible" && n.clientWidth > 0 && n.getBoundingClientRect().right > window.innerWidth + 1).length);
  expect(clipped).toBe(0);
  await shot(m, "14-mobile-blocked-stages");
  await pkg(m, K.ready).scrollIntoViewIfNeeded();
  await open(pkg(m, K.ready));
  await shot(m, "15-mobile-ready-package");
  await pkg(m, K.revoked).getByRole("button", { name: "Details of Synthetic Revoked Course 301" }).click();
  await expect(m.getByRole("dialog")).toContainText("Approval revoked");
  const dOver = await m.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(dOver).toBeLessThanOrEqual(1);
  await shot(m, "16-mobile-details-dialog");
  await ctx.close();
});

test("11 empty catalogue: the Moodle section and the catalogue both say so (real, packages moved aside)", async () => {
  test.skip(!DATASETS, "set RIG_DATASETS to the rig dataset folder");
  const hold = `${DATASETS}-held`;
  fs.mkdirSync(hold, { recursive: true });
  const names = fs.readdirSync(DATASETS);
  try {
    for (const n of names) fs.renameSync(path.join(DATASETS, n), path.join(hold, n));
    await go(admin, "/app/lms/courses");
    await go(admin, "/app/institution/dataset-setup");
    await expect(panel(admin)).toContainText("No Moodle course backups are listed yet", { timeout: 90000 });
    await expect(admin.getByText("The catalogue is empty")).toBeVisible();
    await expect(pkg(admin, K.ready)).toHaveCount(0);
    await shot(admin, "17-empty-catalogue");
  } finally {
    for (const n of names) fs.renameSync(path.join(hold, n), path.join(DATASETS, n));
    fs.rmdirSync(hold);
  }
});

// Known, explained messages. Anything not listed here fails the test.
const EXPECTED_CONSOLE: { why: string; re: RegExp }[] = [
  { why: "the browser asks for /favicon.ico, which the app does not ship (pre-existing, unrelated)", re: /Failed to load resource: the server responded with a status of 404/ },
  { why: "Chrome echoes the pre-login token-refresh 401 (below) as a console error; the count is checked against the API log", re: /Failed to load resource: the server responded with a status of 401/ },
  { why: "React Router v6 future-flag deprecation notice (router configuration, pre-existing)", re: /React Router Future Flag Warning/ },
  { why: "the test navigates with history.pushState (same as the project helper clientNavigate), which the router warns about", re: /blocker on a POP navigation/ },
];
const EXPECTED_API: { why: string; re: RegExp }[] = [
  { why: "silent token refresh on the login page before anyone is signed in", re: /^401 POST \/api\/v1\/auth\/refresh$/ },
];

test("12 browser console, network and API errors (only the documented, explained items are allowed)", async () => {
  const explain = (list: string[], allow: { why: string; re: RegExp }[]) => {
    const unexplained = list.filter((x) => !allow.some((a) => a.re.test(x)));
    const explained = [...new Set(list.filter((x) => allow.some((a) => a.re.test(x))).map((x) => allow.find((a) => a.re.test(x))!.why))];
    return { unexplained, explained };
  };
  const c = explain(consoleProblems, EXPECTED_CONSOLE);
  const a = explain(apiErrors, EXPECTED_API);
  fs.writeFileSync(
    `${EVID}/console-network-report.json`,
    JSON.stringify({ consoleExplained: c.explained, consoleUnexplained: c.unexplained, apiErrorsExplained: a.explained, apiErrorsUnexplained: a.unexplained, failedRequests, apiCalls: Object.fromEntries(apiCalls), rawConsole: consoleProblems, rawApiErrors: apiErrors }, null, 2),
  );
  expect(c.unexplained, "unexplained console errors/warnings").toEqual([]);
  // each 401 console line must correspond to one logged refresh 401, so a different 401 cannot hide here
  const c401 = consoleProblems.filter((x) => /status of 401/.test(x)).length;
  expect(c401, "401 console errors vs refresh 401 responses").toBe(apiErrors.filter((x) => /^401 POST \/api\/v1\/auth\/refresh$/.test(x)).length);
  expect(failedRequests, "failed requests").toEqual([]);
  expect(a.unexplained, "unexplained API responses >= 400").toEqual([]);
});
