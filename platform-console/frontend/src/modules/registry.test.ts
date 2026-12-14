import { expect, it } from "vitest";

import { canAny, permissionSet } from "@/auth/permissions";
import { MODULES, moduleForPath } from "@/modules/registry";

it("lists exactly the built modules, numbered in order, with unique ids and paths", () => {
  expect(MODULES.map((m) => m.number)).toEqual(
    Array.from({ length: MODULES.length }, (_, i) => i + 1),
  );
  expect(new Set(MODULES.map((m) => m.id)).size).toBe(MODULES.length);
  expect(new Set(MODULES.map((m) => m.path)).size).toBe(MODULES.length);
  expect(MODULES.map((m) => m.id)).toEqual([
    "dashboard",
    "organizations",
    "plans",
    "licenses",
    "analytics",
    "platform-users",
    "roles",
    "notifications",
    "audit",
  ]);
});

it("has no unbuilt ('Soon') module: every entry is a real page", () => {
  for (const module of MODULES) {
    expect(Object.keys(module), module.id).not.toContain("status");
    expect(Object.keys(module), module.id).not.toContain("phase");
  }
});

it("opens every module with at least one well-formed permission code", () => {
  for (const module of MODULES) {
    expect(module.anyOf.length, module.id).toBeGreaterThan(0);
    for (const code of module.anyOf) {
      expect(code, module.id).toMatch(/^[a-z][a-z_]*\.[a-z][a-z_]*$/);
    }
  }
});

it("never names a role: gating is by permission codes only", () => {
  const text = JSON.stringify(MODULES.map(({ anyOf, links }) => ({ anyOf, links })));
  expect(text).not.toMatch(/platform_owner|platform_security_admin|platform_auditor|admin_role/);
});

it("finds the module for a path, including sub-pages that belong to it", () => {
  expect(moduleForPath("/dashboard")?.id).toBe("dashboard");
  expect(moduleForPath("/plans/new")?.id).toBe("plans");
  expect(moduleForPath("/audit")?.id).toBe("audit");
  expect(moduleForPath("/platform-users/invitations")?.id).toBe("platform-users");
  expect(moduleForPath("/platform-users/abc")?.id).toBe("platform-users");
  expect(moduleForPath("/permissions")?.id).toBe("roles");
  expect(moduleForPath("/authorization-history")?.id).toBe("roles");
  expect(moduleForPath("/nope")).toBeUndefined();
  expect(moduleForPath("/licenses")?.id).toBe("licenses");
  expect(moduleForPath("/licenses/abc")?.id).toBe("licenses");
  expect(moduleForPath("/analytics")?.id).toBe("analytics");
  expect(moduleForPath("/analytics/abc")?.id).toBe("analytics");
});

it("canAny is true when any one code is held, false otherwise", () => {
  const held = permissionSet(["user.view_all"]);
  expect(canAny(held, ["role.view_all", "user.view_all"])).toBe(true);
  expect(canAny(held, ["role.view_all"])).toBe(false);
  expect(canAny(held, [])).toBe(false);
});
