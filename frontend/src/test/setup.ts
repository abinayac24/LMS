import { cleanup, configure } from "@testing-library/react";
import { afterEach, vi } from "vitest";

import { forgetInvitationFragment } from "@/auth/fragment";
import { clearSession } from "@/auth/session";

// The default 1 s wait is too tight for the full app (router, providers, 18-module menu) on a busy
// machine or a cold CI runner. This only bounds how long a lookup may poll; every assertion about
// what must (or must not) be on screen is unchanged.
configure({ asyncUtilTimeout: 5000 });

// jsdom lacks a few browser APIs that Radix (menus, tooltips, selects) relies on.
if (typeof window !== "undefined") {
  class ResizeObserverStub {
    observe() {}
    unobserve() {}
    disconnect() {}
  }
  window.ResizeObserver ??= ResizeObserverStub;
  window.HTMLElement.prototype.hasPointerCapture ??= () => false;
  window.HTMLElement.prototype.setPointerCapture ??= () => {};
  window.HTMLElement.prototype.releasePointerCapture ??= () => {};
  window.HTMLElement.prototype.scrollIntoView ??= () => {};
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  // Every test starts signed out, with no stored data and a clean address bar. A few test files
  // run in the plain Node environment (no DOM), where there is nothing to reset.
  clearSession();
  forgetInvitationFragment();
  if (typeof window !== "undefined") {
    window.localStorage.clear();
    window.sessionStorage.clear();
    window.history.replaceState(null, "", "/");
  }
});
