import { useEffect, useState, type FormEvent } from "react";

import { acceptInvitationRequest, previewInvitationRequest } from "@/api/auth";
import { ApiError } from "@/api/client";
import { Field } from "@/components/shared/Field";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { PasswordInput } from "@/components/ui/PasswordInput";
import { forgetInvitationFragment, takeInvitationFromFragment } from "@/auth/fragment";
import { AuthLayout } from "@/layouts/AuthLayout";

// Mirrors the server's minimum so people see the rule early; the server is the authority.
const MIN_PASSWORD_LENGTH = 8;

type Phase =
  | { kind: "incomplete" }
  | { kind: "loading" }
  | { kind: "ready"; email: string; expiresAt: string }
  | { kind: "invalid" }
  | { kind: "unavailable" }
  | { kind: "done" };

interface FieldErrors {
  fullName?: string;
  password?: string;
  confirm?: string;
}

interface AcceptInvitationPageProps {
  onGoToLogin: () => void;
}

function serverPasswordMessages(error: ApiError): string {
  const messages = error.details
    .map((detail) => (typeof detail.message === "string" ? detail.message : ""))
    .filter(Boolean);
  return messages.length > 0 ? messages.join(" ") : "Choose a stronger password.";
}

export function AcceptInvitationPage({ onGoToLogin }: AcceptInvitationPageProps) {
  // Reads the token from the address-bar fragment and erases it from the address bar. The token
  // stays in memory only (state below), is never rendered, and never reaches storage.
  const [invitation] = useState(() => takeInvitationFromFragment());
  const [phase, setPhase] = useState<Phase>(
    invitation ? { kind: "loading" } : { kind: "incomplete" },
  );
  const [attempt, setAttempt] = useState(0);
  const [fullName, setFullName] = useState(invitation?.name ?? "");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [errors, setErrors] = useState<FieldErrors>({});
  const [failure, setFailure] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (!invitation) {
      return;
    }
    let cancelled = false;
    setPhase({ kind: "loading" });
    previewInvitationRequest(invitation.token)
      .then((preview) => {
        if (!cancelled) {
          setPhase({ kind: "ready", email: preview.email, expiresAt: preview.expires_at });
        }
      })
      .catch((error: unknown) => {
        if (cancelled) {
          return;
        }
        const invalid = error instanceof ApiError && error.code === "INVALID_INVITATION";
        setPhase(invalid ? { kind: "invalid" } : { kind: "unavailable" });
      });
    return () => {
      cancelled = true;
    };
  }, [invitation, attempt]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (submitting || !invitation || phase.kind !== "ready") {
      return;
    }
    const found: FieldErrors = {};
    if (!fullName.trim()) {
      found.fullName = "Enter your full name.";
    }
    if (password.length < MIN_PASSWORD_LENGTH) {
      found.password = `Use at least ${MIN_PASSWORD_LENGTH} characters. A passphrase works well.`;
    }
    if (confirm !== password) {
      found.confirm = "The passwords do not match.";
    }
    setErrors(found);
    setFailure(null);
    if (found.fullName || found.password || found.confirm) {
      return;
    }
    setSubmitting(true);
    try {
      await acceptInvitationRequest({
        token: invitation.token,
        fullName: fullName.trim(),
        password,
      });
      forgetInvitationFragment(); // the token is spent; drop it from memory too
      setPassword("");
      setConfirm("");
      setPhase({ kind: "done" });
    } catch (error) {
      setPassword("");
      setConfirm("");
      if (error instanceof ApiError && error.code === "WEAK_PASSWORD") {
        setErrors({ password: serverPasswordMessages(error) });
      } else if (error instanceof ApiError && error.code === "INVALID_INVITATION") {
        setPhase({ kind: "invalid" });
      } else if (error instanceof ApiError && error.code === "NETWORK_ERROR") {
        setFailure("The server could not be reached. Check your connection and try again.");
      } else {
        setFailure("Something went wrong. Please try again.");
      }
    } finally {
      setSubmitting(false);
    }
  }

  if (phase.kind === "incomplete") {
    return (
      <AuthLayout title="Invitation link incomplete">
        <Alert variant="danger" role="alert">
          This link is missing its invitation. Open the full link you were given, or ask for a new
          one.
        </Alert>
      </AuthLayout>
    );
  }

  if (phase.kind === "loading") {
    return (
      <AuthLayout title="Checking your invitation">
        <p role="status" className="text-sm text-muted-foreground">
          Checking your invitation…
        </p>
      </AuthLayout>
    );
  }

  if (phase.kind === "invalid") {
    return (
      <AuthLayout title="Invitation not valid">
        <Alert variant="danger" role="alert">
          This invitation link is invalid or has expired. Ask for a new one.
        </Alert>
      </AuthLayout>
    );
  }

  if (phase.kind === "unavailable") {
    return (
      <AuthLayout title="Something went wrong">
        <Alert variant="danger" role="alert">
          We could not check your invitation. Check your connection and try again.
        </Alert>
        <Button variant="outline" className="mt-4" onClick={() => setAttempt((n) => n + 1)}>
          Try again
        </Button>
      </AuthLayout>
    );
  }

  if (phase.kind === "done") {
    return (
      <AuthLayout title="Your account is ready">
        <Alert variant="success" role="status">
          Your password is set. You can now sign in.
        </Alert>
        <Button className="mt-4 w-full" onClick={onGoToLogin}>
          Go to sign in
        </Button>
      </AuthLayout>
    );
  }

  return (
    <AuthLayout
      title="Set up your account"
      description={`Choose your name and a password to finish joining AgnoHire. This invitation expires ${new Date(
        phase.expiresAt,
      ).toLocaleString()}.`}
    >
      <form onSubmit={handleSubmit} noValidate className="space-y-4">
        {failure ? (
          <Alert variant="danger" role="alert">
            {failure}
          </Alert>
        ) : null}
        <Field id="email" label="Email" hint="Set by your invitation; it cannot be changed.">
          {(control) => <Input {...control} type="email" value={phase.email} readOnly />}
        </Field>
        <Field id="full-name" label="Full name" error={errors.fullName}>
          {(control) => (
            <Input
              {...control}
              autoComplete="name"
              autoFocus
              value={fullName}
              disabled={submitting}
              onChange={(event) => setFullName(event.target.value)}
            />
          )}
        </Field>
        <Field
          id="password"
          label="Password"
          hint={`At least ${MIN_PASSWORD_LENGTH} characters.`}
          error={errors.password}
        >
          {(control) => (
            <PasswordInput
              {...control}
              autoComplete="new-password"
              value={password}
              disabled={submitting}
              onChange={(event) => setPassword(event.target.value)}
            />
          )}
        </Field>
        <Field id="confirm-password" label="Confirm password" error={errors.confirm}>
          {(control) => (
            <PasswordInput
              {...control}
              autoComplete="new-password"
              value={confirm}
              disabled={submitting}
              onChange={(event) => setConfirm(event.target.value)}
            />
          )}
        </Field>
        <Button type="submit" className="w-full" disabled={submitting}>
          {submitting ? "Creating your account…" : "Create account"}
        </Button>
      </form>
    </AuthLayout>
  );
}
