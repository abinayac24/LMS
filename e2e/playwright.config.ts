import { defineConfig } from "@playwright/test";

/**
 * End-to-end tests run against an already running dev stack (docker compose up + `pnpm dev`),
 * with the demo accounts from `backend/app/scripts/seed_demo.py`. They use the machine's installed
 * Google Chrome (`channel: "chrome"`), so no browser download is needed.
 *
 *   E2E_BASE_URL   default http://localhost:5173
 *   E2E_PASSWORD   the seeded demo password (see seed_demo.py). Never committed; tests skip without it.
 */
export default defineConfig({
  testDir: "./tests",
  fullyParallel: false,
  workers: 1, // the login endpoint is rate limited per IP; tests log in once each
  retries: 0,
  expect: { timeout: 30_000 }, // cold dev servers and catalogue scans are slow on first load
  reporter: [["list"]],
  outputDir: "./test-results",
  use: {
    baseURL: process.env.E2E_BASE_URL ?? "http://localhost:5173",
    channel: "chrome",
    screenshot: "only-on-failure",
    trace: "retain-on-failure",
  },
});
