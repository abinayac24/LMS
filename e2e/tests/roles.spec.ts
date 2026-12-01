import { expect, test } from "@playwright/test";
import { clientNavigate, expectForbidden, login, navLink, PASSWORD } from "./helpers";

test.skip(!PASSWORD, "Set E2E_PASSWORD to the seeded demo password to run the role tests");

// A record created during manual verification; if it exists in the dev data, students must not see it.
const STAFF_ONLY_EVENT = process.env.E2E_STAFF_ONLY_EVENT ?? "S3 Staff Meeting";

test.describe("admin", () => {
  test("sees every institution area, settings, export and the refused-only audit filter", async ({ page }) => {
    await login(page, "admin");
    for (const label of ["Campuses", "Batches", "Sections", "Settings", "Audit history"]) {
      await expect(navLink(page, label)).toBeVisible();
    }

    await navLink(page, "Settings").click();
    await expect(page.getByRole("heading", { name: "Settings", exact: true })).toBeVisible();
    await expect(page.getByRole("switch")).not.toHaveCount(0);
    await expect(page.getByRole("button", { name: /Save changes/ })).toBeDisabled(); // nothing changed yet

    await navLink(page, "Campuses").click();
    await expect(page.getByRole("button", { name: "New campus" })).toBeVisible();
    await expect(page.getByRole("button", { name: "Export CSV" })).toBeVisible();

    await navLink(page, "Audit history").click();
    await expect(page.getByLabel("Outcome")).toBeVisible();
    await page.getByLabel("Outcome").selectOption("denied");
    await expect(page.getByRole("heading", { name: "Audit history" })).toBeVisible();
  });

  test("can download a CSV export of the campuses list", async ({ page }) => {
    await login(page, "admin");
    await navLink(page, "Campuses").click();
    const download = page.waitForEvent("download");
    await page.getByRole("button", { name: "Export CSV" }).click();
    expect((await download).suggestedFilename()).toBe("campuses.csv");
  });
});

test.describe("faculty", () => {
  test("only sees teaching areas and is turned away from administration pages", async ({ page }) => {
    await login(page, "faculty");
    await expect(navLink(page, "My sections")).toBeVisible();
    for (const label of ["Settings", "Audit history", "Campuses", "Batches"]) {
      await expect(navLink(page, label)).toHaveCount(0);
    }
    await expectForbidden(page, "/app/institution/settings");
    await expectForbidden(page, "/app/institution/audit");
  });

  test("can read the calendar but not manage or export it", async ({ page }) => {
    await login(page, "faculty");
    await navLink(page, "Academic calendar").click();
    await expect(page.getByRole("heading", { name: "Academic calendar" })).toBeVisible();
    await expect(page.getByRole("button", { name: "New event" })).toHaveCount(0);
    await expect(page.getByRole("button", { name: "Export CSV" })).toHaveCount(0);
  });
});

test.describe("student", () => {
  test("lands in the student portal and cannot open staff pages", async ({ page }) => {
    await login(page, "student");
    await expect(page).toHaveURL(/\/student/);
    await clientNavigate(page, "/app/institution/settings");
    // either bounced back to the student portal or shown the access message; never the settings page
    await expect
      .poll(async () => /\/student/.test(page.url()) || (await page.getByText("You don't have access to this page").isVisible()))
      .toBe(true);
    await expect(page.getByRole("heading", { name: "Settings", exact: true })).toHaveCount(0);
  });

  test("sees a read-only calendar without staff-only or inactive events", async ({ page }) => {
    await login(page, "student");
    await page.getByRole("link", { name: "Calendar", exact: true }).click();
    await expect(page.getByRole("heading", { name: "Academic calendar" })).toBeVisible();
    await expect(page.getByRole("table")).toBeVisible();

    // read-only: no create, no export, no status filter, no per-row actions menu
    await expect(page.getByRole("button", { name: "New event" })).toHaveCount(0);
    await expect(page.getByRole("button", { name: "Export CSV" })).toHaveCount(0);
    await expect(page.getByLabel("Status")).toHaveCount(0);
    await expect(page.getByRole("button", { name: /^Actions for/ })).toHaveCount(0);

    // audience and status are enforced by the API: nothing staff-only or inactive is listed
    await expect(page.getByText(STAFF_ONLY_EVENT)).toHaveCount(0);
    await expect(page.getByText("Inactive", { exact: true })).toHaveCount(0);

    // the month view works too and stays read-only
    await page.getByRole("button", { name: "Month" }).click();
    await expect(page.getByText(STAFF_ONLY_EVENT)).toHaveCount(0);
  });
});
