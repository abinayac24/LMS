import { expect, it } from "vitest";

import { canAny, permissionSet } from "@/auth/permissions";
import { MODULES, moduleForPath } from "@/modules/registry";

it("lists exactly the 18 Super Admin modules, numbered 1 to 18 in order", () => {
  expect(MODULES.map((m) => m.number)).toEqual(Array.from({ length: 18 }, (_, i) => i + 1));
  expect(new Set(MODULES.map((m) => m.id)).size).toBe(18);
  expect(new Set(MODULES.map((m) => m.path)).size).toBe(18);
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

it("gives every unbuilt module a phase to show on its placeholder", () => {
  for (const module of MODULES.filter((m) => m.status === "placeholder")) {
    expect(module.phase, module.id).toBeTruthy();
  }
});

it("finds the module for a path, including sub-pages that belong to it", () => {
  expect(moduleForPath("/dashboard")?.id).toBe("dashboard");
  expect(moduleForPath("/platform-users/invitations")?.id).toBe("platform-users");
  expect(moduleForPath("/platform-users/abc")?.id).toBe("platform-users");
  expect(moduleForPath("/permissions")?.id).toBe("roles");
  expect(moduleForPath("/authorization-history")?.id).toBe("roles");
  expect(moduleForPath("/nope")).toBeUndefined();
});

it("canAny is true when any one code is held, false otherwise", () => {
  const held = permissionSet(["user.view_all"]);
  expect(canAny(held, ["role.view_all", "user.view_all"])).toBe(true);
  expect(canAny(held, ["role.view_all"])).toBe(false);
  expect(canAny(held, [])).toBe(false);
});
