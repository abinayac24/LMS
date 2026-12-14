import { ApiError } from "@/api/client";
import type { MailSecurity } from "@/api/platform";

export const EMAIL_SETTINGS_KEY = ["email-settings"] as const;

// Starting points for the common providers. They only fill in the form; nothing here is sent to
// the server, and every value can be changed afterwards.
export interface ProviderPreset {
  id: string;
  label: string;
  host: string;
  port: number;
  security: MailSecurity;
  // What this provider needs from the person, in one or two sentences.
  note: string;
}

export const PROVIDER_PRESETS: readonly ProviderPreset[] = [
  {
    id: "gmail",
    label: "Gmail or Google Workspace",
    host: "smtp.gmail.com",
    port: 587,
    security: "starttls",
    note: "Use your full address as the username and a Google app password (not your normal password). The account needs 2-Step Verification.",
  },
  {
    id: "microsoft",
    label: "Microsoft 365 or Outlook",
    host: "smtp.office365.com",
    port: 587,
    security: "starttls",
    note: "Use the mailbox address as the username and sender. Your Microsoft administrator must allow SMTP AUTH for that mailbox; sign-in with Microsoft OAuth is not supported yet.",
  },
  {
    id: "brevo",
    label: "Brevo",
    host: "smtp-relay.brevo.com",
    port: 587,
    security: "starttls",
    note: "Use the SMTP login shown in your Brevo account as the username and an SMTP key as the password. The sender address must be a verified sender in Brevo.",
  },
  {
    id: "other",
    label: "Other SMTP server",
    host: "",
    port: 587,
    security: "starttls",
    note: "Ask your mail provider for the host, port and whether it uses STARTTLS (usually port 587) or SSL (usually port 465).",
  },
];

export const SECURITY_OPTIONS: ReadonlyArray<{ value: MailSecurity; label: string }> = [
  { value: "starttls", label: "STARTTLS (usually port 587)" },
  { value: "ssl", label: "SSL/TLS (usually port 465)" },
  { value: "none", label: "None (unencrypted, internal relay only)" },
];

// What the server's refusals mean, in words. The server never names the host or the login.
export const EMAIL_ERROR_MESSAGES = {
  VERSION_CONFLICT:
    "Someone else changed these settings. The page has been reloaded: check them and save again.",
  ENCRYPTION_NOT_CONFIGURED:
    "The server has no encryption key, so a password cannot be saved. Ask whoever runs the server to set one.",
  EMAIL_NOT_CONFIGURED:
    "Email delivery is not configured, or the saved settings cannot be used. Save the settings first.",
  EMAIL_SETTINGS_NOT_FOUND: "There are no saved settings to remove.",
  RATE_LIMITED: "Too many test emails. Wait a minute and try again.",
  ESCALATION_DENIED: "This would exceed your own permissions.",
} as const;

// Why a test email failed, from the short reason the server returns.
const TEST_FAILURES: Record<string, string> = {
  login_refused: "The mail server refused the username or password.",
  login_or_tls_not_supported:
    "The mail server does not support this sign-in or security setting. Check the security option.",
  tls_failed:
    "A secure connection could not be set up. Check the security option and that the port matches it.",
  connection_failed:
    "The mail server could not be reached. Check the host and port, and that the server can connect out.",
  host_not_found: "The host name could not be found. Check the spelling.",
  sender_refused: "The mail server does not accept this sender address. Check the sender address.",
  recipient_refused: "The mail server refused to deliver to your address.",
  message_refused: "The mail server refused the message.",
  delivery_failed: "The test email could not be sent.",
};

export function testFailureMessage(error: unknown): string | null {
  if (error instanceof ApiError && error.code === "EMAIL_TEST_FAILED") {
    const reason = error.details[0]?.["reason"];
    return TEST_FAILURES[typeof reason === "string" ? reason : "delivery_failed"] ?? null;
  }
  return null;
}
