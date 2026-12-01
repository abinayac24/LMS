import { screen, waitFor, within } from "@testing-library/react";
import { expect, it } from "vitest";

import {
  ALL_PERMISSIONS,
  callsTo,
  everythingPersisted,
  failure,
  ok,
  stubSignedIn,
} from "@/test/api";
import { renderApp } from "@/test/render";

const SETTINGS = "GET /api/v1/platform/notification-settings/email";
const SAVE = "PUT /api/v1/platform/notification-settings/email";
const RESET = "DELETE /api/v1/platform/notification-settings/email";
const TEST = "POST /api/v1/platform/notification-settings/email/test";
const SECRET = "hunter2-not-real";

function view(over: Record<string, unknown> = {}) {
  return {
    source: "portal",
    host: "smtp.example.test",
    port: 587,
    security: "starttls",
    username: "robot",
    password_set: true,
    mail_from: "lms@example.test",
    version: 3,
    updated_at: "2026-11-01T10:00:00Z",
    encryption_available: true,
    ...over,
  };
}

const NOTHING = view({
  source: "none",
  host: null,
  port: null,
  security: null,
  username: null,
  password_set: false,
  mail_from: null,
  version: null,
  updated_at: null,
});

function open(
  settings: Record<string, unknown>,
  extra: Record<string, Response | (() => Response)> = {},
  permissions = ALL_PERMISSIONS,
) {
  return stubSignedIn({ [SETTINGS]: ok(settings), ...extra }, permissions);
}

async function loaded() {
  await screen.findByRole("heading", { name: "Email delivery" });
}

it("says nothing is configured and starts with sensible defaults", async () => {
  open(NOTHING);
  renderApp("/notifications");
  await loaded();
  expect(screen.getByText("Not configured")).toBeTruthy();
  expect((screen.getByLabelText("Port") as HTMLInputElement).value).toBe("587");
  expect((screen.getByLabelText("Security") as HTMLSelectElement).value).toBe("starttls");
  expect((screen.getByLabelText("Host") as HTMLInputElement).value).toBe("");
  // Nothing can be tested until something is saved.
  expect(
    (screen.getByRole("button", { name: "Send test email" }) as HTMLButtonElement).disabled,
  ).toBe(true);
  expect(screen.queryByRole("button", { name: /server's settings/ })).toBeNull();
});

it("shows what is saved, and never a password", async () => {
  open(view());
  renderApp("/notifications");
  await loaded();
  expect(screen.getByText("Saved in the portal")).toBeTruthy();
  expect((screen.getByLabelText("Host") as HTMLInputElement).value).toBe("smtp.example.test");
  expect((screen.getByLabelText("Username") as HTMLInputElement).value).toBe("robot");
  expect((screen.getByLabelText("Sender address") as HTMLInputElement).value).toBe(
    "lms@example.test",
  );
  expect((screen.getByLabelText("Password") as HTMLInputElement).value).toBe("");
  expect(screen.getByText(/A password is saved\. Leave this empty to keep it/)).toBeTruthy();
});

it("says when the server's own configuration is in use", async () => {
  open(view({ source: "environment", version: null, updated_at: null }));
  renderApp("/notifications");
  await loaded();
  expect(screen.getByText("From the server")).toBeTruthy();
  expect(screen.queryByRole("button", { name: /server's settings/ })).toBeNull();
});

it("validates inline and sends nothing", async () => {
  const calls = open(NOTHING);
  const { user: person } = renderApp("/notifications");
  await loaded();
  await person.type(screen.getByLabelText("Host"), "bad host!");
  await person.clear(screen.getByLabelText("Port"));
  await person.type(screen.getByLabelText("Port"), "70000");
  await person.type(screen.getByLabelText("Username"), "robot");
  await person.type(screen.getByLabelText("Sender address"), "not-an-address");
  await person.click(screen.getByRole("button", { name: "Save settings" }));
  expect(screen.getByText("Enter a host name such as smtp.example.com.")).toBeTruthy();
  expect(screen.getByText("Enter a port between 1 and 65535.")).toBeTruthy();
  expect(screen.getByText("Enter a valid email address.")).toBeTruthy();
  expect(screen.getByText("Enter the password for this username.")).toBeTruthy();
  expect(callsTo(calls, SAVE)).toHaveLength(0);
});

it("fills the usual host, port and security for a provider and explains what it needs", async () => {
  open(NOTHING);
  const { user: person } = renderApp("/notifications");
  await loaded();
  await person.selectOptions(screen.getByLabelText("Provider"), "gmail");
  expect((screen.getByLabelText("Host") as HTMLInputElement).value).toBe("smtp.gmail.com");
  expect((screen.getByLabelText("Port") as HTMLInputElement).value).toBe("587");
  expect(screen.getByText(/Google app password/)).toBeTruthy();
  await person.selectOptions(screen.getByLabelText("Provider"), "microsoft");
  expect((screen.getByLabelText("Host") as HTMLInputElement).value).toBe("smtp.office365.com");
  expect(screen.getByText(/SMTP AUTH/)).toBeTruthy();
  await person.selectOptions(screen.getByLabelText("Provider"), "brevo");
  expect((screen.getByLabelText("Host") as HTMLInputElement).value).toBe("smtp-relay.brevo.com");
  await person.selectOptions(screen.getByLabelText("Provider"), "other");
  expect((screen.getByLabelText("Host") as HTMLInputElement).value).toBe("");
});

it("saves a first configuration, trimmed, with no version, and shows the result", async () => {
  const saved = view({ version: 1 });
  const calls = open(NOTHING, { [SAVE]: ok(saved) });
  const { user: person } = renderApp("/notifications");
  await loaded();
  await person.type(screen.getByLabelText("Host"), "  smtp.example.test ");
  await person.type(screen.getByLabelText("Username"), "robot");
  await person.type(screen.getByLabelText("Password"), SECRET);
  await person.type(screen.getByLabelText("Sender address"), "lms@example.test");
  await person.click(screen.getByRole("button", { name: "Save settings" }));

  await waitFor(() => expect(callsTo(calls, SAVE)).toHaveLength(1));
  expect(callsTo(calls, SAVE)[0]!.body).toEqual({
    host: "smtp.example.test",
    port: 587,
    security: "starttls",
    username: "robot",
    password: SECRET,
    mail_from: "lms@example.test",
    version: null,
  });
  expect(await screen.findByText("Email settings saved")).toBeTruthy();
  expect(await screen.findByText("Saved in the portal")).toBeTruthy();
  // The form was rebuilt from the server's answer: the typed password is gone.
  expect((screen.getByLabelText("Password") as HTMLInputElement).value).toBe("");
  expect(everythingPersisted()).not.toContain(SECRET);
});

it("keeps the stored password when none is typed, sending the version it loaded", async () => {
  const calls = open(view({ version: 3 }), { [SAVE]: ok(view({ version: 4 })) });
  const { user: person } = renderApp("/notifications");
  await loaded();
  await person.clear(screen.getByLabelText("Sender address"));
  await person.type(screen.getByLabelText("Sender address"), "other@example.test");
  await person.click(screen.getByRole("button", { name: "Save settings" }));
  await waitFor(() => expect(callsTo(calls, SAVE)).toHaveLength(1));
  const body = callsTo(calls, SAVE)[0]!.body as Record<string, unknown>;
  expect(body["version"]).toBe(3);
  expect(body["mail_from"]).toBe("other@example.test");
  expect("password" in body).toBe(false);
});

it("replaces the password when a new one is typed", async () => {
  const calls = open(view(), { [SAVE]: ok(view({ version: 4 })) });
  const { user: person } = renderApp("/notifications");
  await loaded();
  await person.type(screen.getByLabelText("Password"), "a-new-one");
  await person.click(screen.getByRole("button", { name: "Save settings" }));
  await waitFor(() => expect(callsTo(calls, SAVE)).toHaveLength(1));
  expect((callsTo(calls, SAVE)[0]!.body as Record<string, unknown>)["password"]).toBe("a-new-one");
});

it("sends no password and no login when the username is cleared", async () => {
  const calls = open(view(), {
    [SAVE]: ok(view({ version: 4, username: null, password_set: false })),
  });
  const { user: person } = renderApp("/notifications");
  await loaded();
  await person.clear(screen.getByLabelText("Username"));
  await person.type(screen.getByLabelText("Password"), "ignored-without-a-username");
  await person.click(screen.getByRole("button", { name: "Save settings" }));
  await waitFor(() => expect(callsTo(calls, SAVE)).toHaveLength(1));
  const body = callsTo(calls, SAVE)[0]!.body as Record<string, unknown>;
  expect(body["username"]).toBeNull();
  expect("password" in body).toBe(false);
});

it("shows the server's field messages next to the field", async () => {
  open(NOTHING, {
    [SAVE]: failure(422, "VALIDATION_ERROR", "Request validation failed", [
      { field: "host", location: "body", message: "This address cannot be used as a mail server." },
    ]),
  });
  const { user: person } = renderApp("/notifications");
  await loaded();
  await person.type(screen.getByLabelText("Host"), "127.0.0.1");
  await person.type(screen.getByLabelText("Sender address"), "lms@example.test");
  await person.click(screen.getByRole("button", { name: "Save settings" }));
  expect(await screen.findByText("This address cannot be used as a mail server.")).toBeTruthy();
});

it("explains a version conflict and reloads the settings", async () => {
  let reads = 0;
  const calls = open(view({ version: 3 }), {
    [SETTINGS]: () => ok(view({ version: reads++ === 0 ? 3 : 4 })),
    [SAVE]: failure(409, "VERSION_CONFLICT", "The settings changed; reload"),
  });
  const { user: person } = renderApp("/notifications");
  await loaded();
  await person.click(screen.getByRole("button", { name: "Save settings" }));
  expect(await screen.findByText("These settings changed")).toBeTruthy();
  expect(screen.getByText(/Someone else changed these settings/)).toBeTruthy();
  await waitFor(() => expect(callsTo(calls, SETTINGS).length).toBeGreaterThan(1));
});

it("explains a missing encryption key and blocks the password field", async () => {
  open(view({ encryption_available: false, password_set: false, username: null }));
  renderApp("/notifications");
  await loaded();
  expect(screen.getByText(/no encryption key, so a password cannot be saved/)).toBeTruthy();
  expect((screen.getByLabelText("Password") as HTMLInputElement).disabled).toBe(true);
  expect((screen.getByLabelText("Host") as HTMLInputElement).disabled).toBe(false);
});

// ----------------------------------------- test email -----------------------------------------

it("sends a test email with no recipient field and reports success", async () => {
  const calls = open(view(), { [TEST]: ok({ source: "portal" }) });
  const { user: person } = renderApp("/notifications");
  await loaded();
  expect(screen.queryByLabelText(/recipient|send to|to address/i)).toBeNull();
  await person.click(screen.getByRole("button", { name: "Send test email" }));
  expect(await screen.findByText(/sent to your own address/)).toBeTruthy();
  expect(callsTo(calls, TEST)).toHaveLength(1);
  expect(callsTo(calls, TEST)[0]!.body).toBeUndefined();
});

it("keeps the test button off while there are unsaved changes", async () => {
  const calls = open(view(), { [TEST]: ok({ source: "portal" }) });
  const { user: person } = renderApp("/notifications");
  await loaded();
  const button = screen.getByRole("button", { name: "Send test email" }) as HTMLButtonElement;
  expect(button.disabled).toBe(false);
  await person.type(screen.getByLabelText("Host"), "x");
  expect(button.disabled).toBe(true);
  expect(screen.getByText(/You have unsaved changes/)).toBeTruthy();
  expect(callsTo(calls, TEST)).toHaveLength(0);
});

it.each([
  ["login_refused", /refused the username or password/],
  ["tls_failed", /secure connection could not be set up/],
  ["connection_failed", /could not be reached/],
  ["host_not_found", /host name could not be found/],
  ["sender_refused", /does not accept this sender address/],
  ["delivery_failed", /could not be sent/],
])("explains a failed test (%s) in words, without server detail", async (reason, words) => {
  open(view(), {
    [TEST]: failure(502, "EMAIL_TEST_FAILED", "The test email could not be sent", [{ reason }]),
  });
  const { user: person } = renderApp("/notifications");
  await loaded();
  await person.click(screen.getByRole("button", { name: "Send test email" }));
  const alert = await screen.findByText(words);
  expect(alert.closest("[role=alert]")).not.toBeNull();
  expect(document.body.textContent).not.toContain("smtp.example.test:");
});

it("says so when too many tests were sent", async () => {
  open(view(), { [TEST]: failure(429, "RATE_LIMITED", "Too many requests. Try again later.") });
  const { user: person } = renderApp("/notifications");
  await loaded();
  await person.click(screen.getByRole("button", { name: "Send test email" }));
  expect(await screen.findByText(/Too many test emails/)).toBeTruthy();
});

// ------------------------------------------- reset --------------------------------------------

it("goes back to the server's settings only after confirmation", async () => {
  const calls = open(view(), {
    [RESET]: ok(view({ source: "environment", version: null, updated_at: null })),
  });
  const { user: person } = renderApp("/notifications");
  await loaded();
  await person.click(screen.getByRole("button", { name: "Use the server's settings" }));
  const dialog = await screen.findByRole("alertdialog");
  await person.click(within(dialog).getByRole("button", { name: "Cancel" }));
  expect(callsTo(calls, RESET)).toHaveLength(0);

  await person.click(screen.getByRole("button", { name: "Use the server's settings" }));
  const again = await screen.findByRole("alertdialog");
  await person.click(within(again).getByRole("button", { name: "Remove saved settings" }));
  await waitFor(() => expect(callsTo(calls, RESET)).toHaveLength(1));
  expect(await screen.findByText("From the server")).toBeTruthy();
});

// ------------------------------------ permissions and access ----------------------------------

it("is read-only without the update permission", async () => {
  open(
    view(),
    {},
    ALL_PERMISSIONS.filter((code) => code !== "notification.update_settings"),
  );
  renderApp("/notifications");
  await loaded();
  expect(screen.getByText("You can view these settings but not change them.")).toBeTruthy();
  for (const label of ["Host", "Port", "Username", "Password", "Sender address"]) {
    expect((screen.getByLabelText(label) as HTMLInputElement).disabled).toBe(true);
  }
  expect(screen.queryByRole("button", { name: "Save settings" })).toBeNull();
  expect(screen.queryByRole("button", { name: "Send test email" })).toBeNull();
  expect(screen.queryByRole("button", { name: /server's settings/ })).toBeNull();
});

it("shows Forbidden and fetches nothing without the view permission", async () => {
  const calls = open(
    view(),
    {},
    ALL_PERMISSIONS.filter((code) => !code.startsWith("notification.")),
  );
  renderApp("/notifications");
  expect(
    await screen.findByRole("heading", { name: "You do not have access to this page" }),
  ).toBeTruthy();
  expect(callsTo(calls, SETTINGS)).toHaveLength(0);
});

it("shows an error with a retry when the settings cannot be loaded", async () => {
  open(view(), { [SETTINGS]: failure(500, "INTERNAL_ERROR", "boom") });
  renderApp("/notifications");
  expect(await screen.findByText("Could not load this")).toBeTruthy();
  expect(screen.getByRole("button", { name: "Try again" })).toBeTruthy();
});

it("lists templates and delivery logs as coming later", async () => {
  open(NOTHING);
  renderApp("/notifications");
  await loaded();
  expect(screen.getByText("Coming later")).toBeTruthy();
  expect(screen.getByText(/Email templates/)).toBeTruthy();
  expect(screen.getByText(/Delivery logs/)).toBeTruthy();
});
