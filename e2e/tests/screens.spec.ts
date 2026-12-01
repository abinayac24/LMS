import { expect, test } from "@playwright/test";
import { clientNavigate, login, navLink, PASSWORD } from "./helpers";

// Opt-in: saves screenshots of the Sprint 4 screens (read-only; nothing is created or changed).
//   E2E_SCREENSHOTS=1 E2E_PASSWORD=... pnpm test screens
test.skip(!PASSWORD || process.env.E2E_SCREENSHOTS !== "1", "Set E2E_SCREENSHOTS=1 and E2E_PASSWORD to capture screenshots");

const dir = process.env.E2E_SCREENSHOT_DIR ?? "./screenshots";

test("admin screens", async ({ page }) => {
  await login(page, "admin");

  await navLink(page, "Settings").click();
  await expect(page.getByRole("heading", { name: "Settings", exact: true })).toBeVisible();
  await expect(page.getByRole("switch").first()).toBeVisible();
  await page.screenshot({ path: `${dir}/admin-settings.png`, fullPage: true });

  await navLink(page, "Campuses").click();
  await expect(page.getByRole("button", { name: "Export CSV" })).toBeVisible();
  await page.screenshot({ path: `${dir}/admin-campuses-export.png` });

  await navLink(page, "Audit history").click();
  await page.getByLabel("Outcome").selectOption("denied");
  // the dev data may have no refused entries yet: the table (rows or empty state) is what matters
  await expect(page.getByRole("table")).toBeVisible();
  await page.waitForTimeout(800);
  await page.screenshot({ path: `${dir}/admin-audit-refused.png`, fullPage: true });

  await navLink(page, "Academic calendar").click();
  await page.getByRole("button", { name: "Month" }).click();
  for (let i = 0; i < 6; i++) await page.getByRole("button", { name: "Next month" }).click();
  await expect(page.getByRole("status").filter({ hasText: /No events in/ })).toBeVisible();
  await page.screenshot({ path: `${dir}/admin-calendar-empty-month.png` });
});

test("student calendar", async ({ page }) => {
  await login(page, "student");
  await page.getByRole("link", { name: "Calendar", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Academic calendar" })).toBeVisible();
  await page.screenshot({ path: `${dir}/student-calendar-list.png` });
  await page.getByRole("button", { name: "Month" }).click();
  await clientNavigate(page, "/student/calendar");
  await page.screenshot({ path: `${dir}/student-calendar-month.png` });
});
