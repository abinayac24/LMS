import { expect, it } from "vitest";

import { forgetInvitationFragment, takeInvitationFromFragment } from "@/auth/fragment";

const TOKEN = "0b1d7a54-2b8c-4a35-9a43-3f2e5c3c8a11.QUJDREVGR0hJSktMTU5PUFFSU1RVVldYWVowMTIzNDU";

function openAt(url: string) {
  window.history.replaceState(null, "", url);
}

it("reads the token and the name from the fragment", () => {
  openAt(`/accept-invitation#token=${TOKEN}&name=Ada%20Admin`);
  expect(takeInvitationFromFragment()).toEqual({ token: TOKEN, name: "Ada Admin" });
});

it("erases the fragment from the address bar as soon as it has been read", () => {
  openAt(`/accept-invitation?x=1#token=${TOKEN}&name=Ada`);
  takeInvitationFromFragment();
  expect(window.location.hash).toBe("");
  expect(window.location.href).not.toContain(TOKEN);
  // The rest of the address is left alone.
  expect(window.location.pathname).toBe("/accept-invitation");
  expect(window.location.search).toBe("?x=1");
});

it("replaces the history entry instead of adding one (Back cannot bring the token back)", () => {
  openAt(`/accept-invitation#token=${TOKEN}`);
  const before = window.history.length;
  takeInvitationFromFragment();
  expect(window.history.length).toBe(before);
});

it("returns the same answer when read again (React StrictMode renders twice)", () => {
  openAt(`/accept-invitation#token=${TOKEN}&name=Ada`);
  const first = takeInvitationFromFragment();
  const second = takeInvitationFromFragment();
  expect(second).toBe(first);
  expect(second?.token).toBe(TOKEN);
});

it("has no name when none was given", () => {
  openAt(`/accept-invitation#token=${TOKEN}`);
  expect(takeInvitationFromFragment()).toEqual({ token: TOKEN, name: null });
});

it("finds nothing when there is no token, and does not accept one in the query string", () => {
  openAt("/accept-invitation");
  expect(takeInvitationFromFragment()).toBeNull();
  forgetInvitationFragment();
  openAt(`/accept-invitation?token=${TOKEN}`);
  expect(takeInvitationFromFragment()).toBeNull();
  forgetInvitationFragment();
  openAt("/accept-invitation#name=Ada");
  expect(takeInvitationFromFragment()).toBeNull();
  expect(window.location.hash).toBe(""); // even an unusable fragment is cleared
});

it("forgets the cached token on request", () => {
  openAt(`/accept-invitation#token=${TOKEN}`);
  takeInvitationFromFragment();
  forgetInvitationFragment();
  expect(takeInvitationFromFragment()).toBeNull(); // the address bar is already clean
});
