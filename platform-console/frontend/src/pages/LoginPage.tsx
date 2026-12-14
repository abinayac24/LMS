import { useState, type FormEvent } from "react";

import { ApiError } from "@/api/client";
import { Field } from "@/components/shared/Field";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { PasswordInput } from "@/components/ui/PasswordInput";
import { signIn } from "@/auth/session";
import { AuthLayout } from "@/layouts/AuthLayout";
import { ForgotPasswordModal } from "@/pages/ForgotPasswordModal";

interface LoginPageProps {
  // Called after the server accepted the credentials; the app then loads the signed-in user.
  onSignedIn: () => void;
}

interface FieldErrors {
  email?: string;
  password?: string;
}

const EMAIL_SHAPE = /^[^@\s]+@[^@\s]+$/;

function validate(email: string, password: string): FieldErrors {
  const errors: FieldErrors = {};
  if (!email.trim()) {
    errors.email = "Enter your email address.";
  } else if (!EMAIL_SHAPE.test(email.trim())) {
    errors.email = "Enter a valid email address.";
  }
  if (!password) {
    errors.password = "Enter your password.";
  }
  return errors;
}

function describeFailure(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.code === "INVALID_CREDENTIALS") {
      // The server answers identically for every cause, so this page must not guess one.
      return "Invalid email or password.";
    }
    if (error.code === "NETWORK_ERROR") {
      return "The server could not be reached. Check your connection and try again.";
    }
    if (error.status === 429) {
      return "Too many attempts. Wait a moment and try again.";
    }
  }
  return "Something went wrong. Please try again.";
}

export function LoginPage({ onSignedIn }: LoginPageProps) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [errors, setErrors] = useState<FieldErrors>({});
  const [failure, setFailure] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [forgotPasswordOpen, setForgotPasswordOpen] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (submitting) {
      return;
    }
    const found = validate(email, password);
    setErrors(found);
    setFailure(null);
    if (found.email || found.password) {
      return;
    }
    setSubmitting(true);
    try {
      await signIn(email.trim(), password);
      onSignedIn();
    } catch (error) {
      setFailure(describeFailure(error));
      setPassword(""); // never leave a rejected password sitting in the field
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AuthLayout title="Super Admin sign in" description="Sign in to manage the AgnoHire platform.">
      <form onSubmit={handleSubmit} noValidate className="space-y-4">
        {failure ? (
          <Alert variant="danger" role="alert">
            {failure}
          </Alert>
        ) : null}
        <Field id="email" label="Email" error={errors.email}>
          {(control) => (
            <Input
              {...control}
              type="email"
              autoComplete="username"
              autoFocus
              value={email}
              disabled={submitting}
              onChange={(event) => setEmail(event.target.value)}
            />
          )}
        </Field>
        <Field id="password" label="Password" error={errors.password}>
          {(control) => (
            <PasswordInput
              {...control}
              autoComplete="current-password"
              value={password}
              disabled={submitting}
              onChange={(event) => setPassword(event.target.value)}
            />
          )}
        </Field>
        <div className="flex justify-end">
          <button
            type="button"
            onClick={() => setForgotPasswordOpen(true)}
            className="text-xs text-primary hover:underline font-medium cursor-pointer"
          >
            Forgot password?
          </button>
        </div>
        <Button type="submit" className="w-full" disabled={submitting}>
          {submitting ? "Signing in…" : "Sign in"}
        </Button>
      </form>
      <ForgotPasswordModal
        open={forgotPasswordOpen}
        onClose={() => setForgotPasswordOpen(false)}
        defaultEmail={email}
      />
    </AuthLayout>
  );
}
