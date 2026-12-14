// @vitest-environment node
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { expect, it } from "vitest";

// Read the raw file (the Tailwind Vite plugin would transform a ?raw import).
const css = readFileSync(fileURLToPath(new URL("./globals.css", import.meta.url)), "utf8");

// Guards the Arctic palette from spec section 12.1 against accidental edits.
const ARCTIC: Record<string, string> = {
  "--primary": "#3b6cf6",
  "--background": "#f7f9fc",
  "--card": "#ffffff",
  "--border": "#e2e8f0",
  "--foreground": "#0f172a",
  "--muted-foreground": "#475569",
  "--success": "#16a34a",
  "--warning": "#d97706",
  "--danger": "#dc2626",
  "--info": "#2563eb",
};

it.each(Object.entries(ARCTIC))("defines %s as %s", (token, value) => {
  expect(css).toContain(`${token}: ${value};`);
});
