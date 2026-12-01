import { expect, type Page } from "@playwright/test";

/** The seeded demo password (backend/app/scripts/seed_demo.py). Supplied by the environment. */
export const PASSWORD = process.env.E2E_PASSWORD ?? "";

export const ACCOUNTS = {
  admin: "admin@demo.edu",
  faculty: "faculty@demo.edu",
  student: "student@demo.edu",
} as const;

/** Signs in through the real login form and waits for the role's landing page. */
export async function login(page: Page, role: keyof typeof ACCOUNTS): Promise<void> {
  await page.goto("/login");
  await page.getByLabel("Email").fill(ACCOUNTS[role]);
  await page.getByLabel("Password").fill(PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.waitForURL(/\/(app|student)(\/|$)/);
}

/**
 * Navigates inside the single-page app without reloading it. A full reload re-runs the silent
 * token refresh, and the refresh endpoint is rate limited (10/min per IP), so tests that reload
 * repeatedly would log themselves out.
 */
export async function clientNavigate(page: Page, path: string): Promise<void> {
  await page.evaluate((to) => {
    window.history.pushState({}, "", to);
    window.dispatchEvent(new PopStateEvent("popstate"));
  }, path);
}

export const FORBIDDEN_TEXT = "You don't have access to this page";

/** Sidebar link by its visible label. */
export const navLink = (page: Page, label: string) => page.getByRole("link", { name: label, exact: true });

export async function expectForbidden(page: Page, path: string): Promise<void> {
  await clientNavigate(page, path);
  await expect(page.getByText(FORBIDDEN_TEXT)).toBeVisible();
}
