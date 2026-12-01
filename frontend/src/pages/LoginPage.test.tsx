import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { expect, it, vi } from "vitest";

import { hasSession } from "@/auth/session";
import { LoginPage } from "@/pages/LoginPage";
import { callsTo, everythingPersisted, failure, ok, stubApi, TOKEN } from "@/test/api";

const LOGIN = "POST /api/v1/platform/auth/login";

function fill(label: string, value: string) {
  fireEvent.change(screen.getByLabelText(label), { target: { value } });
}

function submit() {
  fireEvent.click(screen.getByRole("button", { name: /sign in|signing in/i }));
}

function renderPage() {
  const onSignedIn = vi.fn();
  render(<LoginPage onSignedIn={onSignedIn} />);
  return onSignedIn;
}

it("shows a conventional, labelled form", () => {
  renderPage();
  expect(screen.getByRole("heading", { name: "Super Admin sign in" })).toBeTruthy();
  const email = screen.getByLabelText("Email") as HTMLInputElement;
  const password = screen.getByLabelText("Password") as HTMLInputElement;
  expect(email.type).toBe("email");
  expect(email.autocomplete).toBe("username");
  expect(password.type).toBe("password");
  expect(password.autocomplete).toBe("current-password");
  expect(screen.getByRole("button", { name: "Sign in" })).toBeTruthy();
});

it("validates inline and sends nothing while the form is incomplete", () => {
  const calls = stubApi({});
  renderPage();
  submit();
  expect(screen.getByText("Enter your email address.")).toBeTruthy();
  expect(screen.getByText("Enter your password.")).toBeTruthy();
  expect(screen.getByLabelText("Email").getAttribute("aria-invalid")).toBe("true");
  expect(screen.getByLabelText("Email").getAttribute("aria-describedby")).toBe("email-error");
  fill("Email", "not-an-email");
  fill("Password", "x");
  submit();
  expect(screen.getByText("Enter a valid email address.")).toBeTruthy();
  expect(calls).toHaveLength(0);
});

it("signs in with the trimmed email, stores the token in memory only, and reports success", async () => {
  const calls = stubApi({ [LOGIN]: ok(TOKEN) });
  const onSignedIn = renderPage();
  fill("Email", "  admin@example.test ");
  fill("Password", "a long passphrase 42");
  submit();
  await waitFor(() => expect(onSignedIn).toHaveBeenCalledTimes(1));
  const [call] = callsTo(calls, LOGIN);
  expect(call?.body).toEqual({ email: "admin@example.test", password: "a long passphrase 42" });
  expect(call?.headers["x-requested-with"]).toBe("agnohire");
  expect(hasSession()).toBe(true);
  expect(everythingPersisted()).not.toContain("access-token-1");
  expect(everythingPersisted()).not.toContain("a long passphrase 42");
});

it("shows a loading state and ignores a second submit while the request is running", async () => {
  let release: () => void = () => {};
  const gate = new Promise<void>((resolve) => {
    release = resolve;
  });
  const calls = stubApi({
    [LOGIN]: async () => {
      await gate;
      return ok(TOKEN);
    },
  });
  const onSignedIn = renderPage();
  fill("Email", "admin@example.test");
  fill("Password", "a long passphrase 42");
  submit();
  const button = (await screen.findByRole("button", { name: "Signing in…" })) as HTMLButtonElement;
  expect(button.disabled).toBe(true);
  expect((screen.getByLabelText("Email") as HTMLInputElement).disabled).toBe(true);
  fireEvent.submit(button.closest("form") as HTMLFormElement);
  expect(callsTo(calls, LOGIN)).toHaveLength(1);
  release();
  await waitFor(() => expect(onSignedIn).toHaveBeenCalledTimes(1));
});

it("shows one generic error for refused credentials and clears the password", async () => {
  stubApi({ [LOGIN]: failure(401, "INVALID_CREDENTIALS", "Invalid email or password") });
  const onSignedIn = renderPage();
  fill("Email", "admin@example.test");
  fill("Password", "the wrong password");
  submit();
  const alert = await screen.findByRole("alert");
  expect(alert.textContent).toBe("Invalid email or password.");
  expect((screen.getByLabelText("Password") as HTMLInputElement).value).toBe("");
  expect((screen.getByLabelText("Email") as HTMLInputElement).value).toBe("admin@example.test");
  expect(onSignedIn).not.toHaveBeenCalled();
  expect(hasSession()).toBe(false);
  // The message never repeats what was typed, and the button is usable again.
  expect(alert.textContent).not.toContain("admin@example.test");
  expect((screen.getByRole("button", { name: "Sign in" }) as HTMLButtonElement).disabled).toBe(
    false,
  );
});

it("explains an unreachable server, rate limiting and other failures plainly", async () => {
  stubApi({
    [LOGIN]: () => {
      throw new TypeError("network down");
    },
  });
  renderPage();
  fill("Email", "admin@example.test");
  fill("Password", "a long passphrase 42");
  submit();
  expect((await screen.findByRole("alert")).textContent).toContain("could not be reached");

  stubApi({ [LOGIN]: failure(429, "RATE_LIMITED", "Too many requests") });
  fill("Password", "a long passphrase 42");
  submit();
  await waitFor(() => expect(screen.getByRole("alert").textContent).toContain("Too many attempts"));

  stubApi({ [LOGIN]: failure(500, "INTERNAL_ERROR", "An unexpected error occurred") });
  fill("Password", "a long passphrase 42");
  submit();
  await waitFor(() =>
    expect(screen.getByRole("alert").textContent).toBe("Something went wrong. Please try again."),
  );
});
