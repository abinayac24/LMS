import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { StrictMode } from "react";
import { expect, it, vi } from "vitest";

import { takeInvitationFromFragment } from "@/auth/fragment";
import { AcceptInvitationPage } from "@/pages/AcceptInvitationPage";
import { callsTo, everythingPersisted, failure, ok, stubApi } from "@/test/api";

const TOKEN = "0b1d7a54-2b8c-4a35-9a43-3f2e5c3c8a11.QUJDREVGR0hJSktMTU5PUFFSU1RVVldYWVowMTIzNDU";
const PREVIEW = "POST /api/v1/invitations/preview";
const ACCEPT = "POST /api/v1/invitations/accept";
const PREVIEW_OK = ok({
  email: "new-admin@example.test",
  scope: "platform",
  expires_at: "2099-01-01T00:00:00Z",
});
const STRONG = "orange giraffe ladder 1979";

function openLink(hash = `#token=${TOKEN}&name=Ada%20Admin`) {
  window.history.replaceState(null, "", `/accept-invitation${hash}`);
}

function fill(label: string, value: string) {
  fireEvent.change(screen.getByLabelText(label), { target: { value } });
}

async function renderReady() {
  const onGoToLogin = vi.fn();
  render(<AcceptInvitationPage onGoToLogin={onGoToLogin} />);
  await screen.findByRole("heading", { name: "Set up your account" });
  return onGoToLogin;
}

function fillValid() {
  fill("Full name", "Ada Admin");
  fill("Password", STRONG);
  fill("Confirm password", STRONG);
}

function create() {
  fireEvent.click(screen.getByRole("button", { name: /create account|creating/i }));
}

it("reads the token from the fragment, clears the address bar and previews the invitation", async () => {
  openLink();
  const calls = stubApi({ [PREVIEW]: PREVIEW_OK });
  await renderReady();
  expect(window.location.hash).toBe("");
  expect(window.location.href).not.toContain(TOKEN);
  expect(callsTo(calls, PREVIEW)[0]?.body).toEqual({ token: TOKEN });
  // The token is never shown on the page.
  expect(document.body.innerHTML).not.toContain(TOKEN);
});

it("works under React StrictMode, which renders twice and erases the fragment on the first read", async () => {
  openLink();
  stubApi({ [PREVIEW]: PREVIEW_OK });
  render(
    <StrictMode>
      <AcceptInvitationPage onGoToLogin={() => {}} />
    </StrictMode>,
  );
  await screen.findByRole("heading", { name: "Set up your account" });
  expect(window.location.hash).toBe("");
});

it("shows the locked email and pre-fills the suggested name", async () => {
  openLink();
  stubApi({ [PREVIEW]: PREVIEW_OK });
  await renderReady();
  const email = screen.getByLabelText("Email") as HTMLInputElement;
  expect(email.value).toBe("new-admin@example.test");
  expect(email.readOnly).toBe(true);
  expect((screen.getByLabelText("Full name") as HTMLInputElement).value).toBe("Ada Admin");
  expect((screen.getByLabelText("Password") as HTMLInputElement).autocomplete).toBe("new-password");
});

it("shows a loading state while the invitation is being checked", async () => {
  openLink();
  let release: () => void = () => {};
  const gate = new Promise<void>((resolve) => {
    release = resolve;
  });
  stubApi({
    [PREVIEW]: async () => {
      await gate;
      return PREVIEW_OK.clone();
    },
  });
  render(<AcceptInvitationPage onGoToLogin={() => {}} />);
  expect(screen.getByRole("status").textContent).toBe("Checking your invitation…");
  release();
  await screen.findByRole("heading", { name: "Set up your account" });
});

it("validates inline and sends nothing while the form is incomplete", async () => {
  openLink("#token=" + TOKEN);
  const calls = stubApi({ [PREVIEW]: PREVIEW_OK });
  await renderReady();
  create();
  expect(screen.getByText("Enter your full name.")).toBeTruthy();
  expect(screen.getByText(/Use at least 8 characters/)).toBeTruthy();
  fill("Full name", "Ada Admin");
  fill("Password", STRONG);
  fill("Confirm password", STRONG + "x");
  create();
  expect(screen.getByText("The passwords do not match.")).toBeTruthy();
  expect(callsTo(calls, ACCEPT)).toHaveLength(0);
});

it("accepts with exactly the token, the name and the password, then offers sign in", async () => {
  openLink();
  const calls = stubApi({ [PREVIEW]: PREVIEW_OK, [ACCEPT]: ok({ status: "accepted" }) });
  const onGoToLogin = await renderReady();
  fillValid();
  create();
  await screen.findByRole("heading", { name: "Your account is ready" });
  expect(callsTo(calls, ACCEPT)[0]?.body).toEqual({
    token: TOKEN,
    full_name: "Ada Admin",
    password: STRONG,
  });
  // Nothing sensitive is persisted anywhere, and the spent token is dropped from memory.
  expect(everythingPersisted()).not.toContain(STRONG);
  expect(everythingPersisted()).not.toContain(TOKEN);
  expect(takeInvitationFromFragment()).toBeNull();
  fireEvent.click(screen.getByRole("button", { name: "Go to sign in" }));
  expect(onGoToLogin).toHaveBeenCalledTimes(1);
});

it("shows a loading state while creating the account and ignores a second submit", async () => {
  openLink();
  let release: () => void = () => {};
  const gate = new Promise<void>((resolve) => {
    release = resolve;
  });
  const calls = stubApi({
    [PREVIEW]: PREVIEW_OK,
    [ACCEPT]: async () => {
      await gate;
      return ok({ status: "accepted" });
    },
  });
  await renderReady();
  fillValid();
  create();
  const button = (await screen.findByRole("button", {
    name: "Creating your account…",
  })) as HTMLButtonElement;
  expect(button.disabled).toBe(true);
  fireEvent.submit(button.closest("form") as HTMLFormElement);
  expect(callsTo(calls, ACCEPT)).toHaveLength(1);
  release();
  await screen.findByRole("heading", { name: "Your account is ready" });
});

it("shows the server's password rule inline, clears the fields and keeps the form", async () => {
  openLink();
  stubApi({
    [PREVIEW]: PREVIEW_OK,
    [ACCEPT]: failure(422, "WEAK_PASSWORD", "Password does not meet the password policy", [
      { field: "password", code: "too_common", message: "This password is too easy to guess." },
    ]),
  });
  await renderReady();
  fillValid();
  create();
  expect(await screen.findByText("This password is too easy to guess.")).toBeTruthy();
  expect((screen.getByLabelText("Password") as HTMLInputElement).value).toBe("");
  expect((screen.getByLabelText("Confirm password") as HTMLInputElement).value).toBe("");
  expect(screen.getByRole("heading", { name: "Set up your account" })).toBeTruthy();
});

it("says the link is invalid when the server refuses it at preview time", async () => {
  openLink();
  stubApi({ [PREVIEW]: failure(400, "INVALID_INVITATION", "This invitation link is invalid") });
  render(<AcceptInvitationPage onGoToLogin={() => {}} />);
  expect(await screen.findByRole("heading", { name: "Invitation not valid" })).toBeTruthy();
  expect(screen.getByRole("alert").textContent).toContain("invalid or has expired");
  expect(document.body.innerHTML).not.toContain(TOKEN);
});

it("says the link is invalid when it stops working before the form is sent", async () => {
  openLink();
  stubApi({
    [PREVIEW]: PREVIEW_OK,
    [ACCEPT]: failure(400, "INVALID_INVITATION", "This invitation link is invalid"),
  });
  await renderReady();
  fillValid();
  create();
  expect(await screen.findByRole("heading", { name: "Invitation not valid" })).toBeTruthy();
});

it("explains a missing token and sends nothing", () => {
  openLink("");
  const calls = stubApi({});
  render(<AcceptInvitationPage onGoToLogin={() => {}} />);
  expect(screen.getByRole("heading", { name: "Invitation link incomplete" })).toBeTruthy();
  expect(screen.getByRole("alert")).toBeTruthy();
  expect(calls).toHaveLength(0);
});

it("does not accept a token placed in the query string", () => {
  openLink(`?token=${TOKEN}`);
  const calls = stubApi({});
  render(<AcceptInvitationPage onGoToLogin={() => {}} />);
  expect(screen.getByRole("heading", { name: "Invitation link incomplete" })).toBeTruthy();
  expect(calls).toHaveLength(0);
});

it("offers to try again when the server cannot be reached, and recovers", async () => {
  openLink();
  let attempts = 0;
  stubApi({
    [PREVIEW]: () => {
      attempts += 1;
      if (attempts === 1) {
        throw new TypeError("network down");
      }
      return PREVIEW_OK.clone();
    },
  });
  render(<AcceptInvitationPage onGoToLogin={() => {}} />);
  expect(await screen.findByRole("heading", { name: "Something went wrong" })).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "Try again" }));
  await waitFor(() =>
    expect(screen.getByRole("heading", { name: "Set up your account" })).toBeTruthy(),
  );
});
