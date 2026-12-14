import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";

import { ApiError } from "@/api/client";
import {
  getEmailSettings,
  resetEmailSettings,
  saveEmailSettings,
  sendTestEmail,
  type EmailSettings,
  type MailSecurity,
} from "@/api/platform";
import { useAuth } from "@/auth/AuthProvider";
import { can } from "@/auth/permissions";
import { ConfirmDialog } from "@/components/shared/ConfirmDialog";
import { Field } from "@/components/shared/Field";
import { FormSection } from "@/components/shared/FormSection";
import { useNotify } from "@/components/shared/Notifications";
import { PageHeader } from "@/components/shared/PageHeader";
import { describeError, ErrorState, LoadingState } from "@/components/shared/States";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { PasswordInput } from "@/components/ui/PasswordInput";
import { Badge, Card, NativeSelect } from "@/components/ui/primitives";
import { fieldErrorsFrom } from "@/lib/errors";
import { formatDateTime } from "@/lib/format";
import {
  EMAIL_ERROR_MESSAGES,
  EMAIL_SETTINGS_KEY,
  PROVIDER_PRESETS,
  SECURITY_OPTIONS,
  testFailureMessage,
} from "@/modules/notifications/queries";

const HOST_SHAPE = /^[A-Za-z0-9]([A-Za-z0-9._-]*[A-Za-z0-9])?$/;
const ADDRESS_SHAPE = /^[^@\s]+@[^@\s]+$/;

export function NotificationsPage() {
  const query = useQuery({ queryKey: EMAIL_SETTINGS_KEY, queryFn: getEmailSettings });
  return (
    <div className="space-y-6">
      <PageHeader
        title="Notification Management"
        description="How the platform sends email, such as invitations."
      />
      {query.isPending ? <LoadingState label="Loading email settings…" rows={5} /> : null}
      {query.isError ? (
        <ErrorState error={query.error} onRetry={() => void query.refetch()} />
      ) : null}
      {query.data ? (
        // A new version (after a save, a reset or a reload) rebuilds the form from the server.
        <EmailDelivery
          key={`${query.data.source}-${query.data.version ?? 0}`}
          settings={query.data}
        />
      ) : null}
      <Card className="p-4">
        <h2 className="text-sm font-medium">Coming later</h2>
        <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-muted-foreground">
          <li>Email templates: edit the wording of the messages the platform sends.</li>
          <li>Delivery logs: see which messages were sent and which failed.</li>
        </ul>
      </Card>
    </div>
  );
}

interface FieldErrors {
  host?: string;
  port?: string;
  username?: string;
  password?: string;
  mail_from?: string;
}

function EmailDelivery({ settings }: { settings: EmailSettings }) {
  const { permissions } = useAuth();
  const notify = useNotify();
  const queryClient = useQueryClient();
  const editable = can(permissions, "notification.update_settings");

  const [provider, setProvider] = useState("");
  const [host, setHost] = useState(settings.host ?? "");
  const [port, setPort] = useState(String(settings.port ?? 587));
  const [security, setSecurity] = useState<MailSecurity>(settings.security ?? "starttls");
  const [username, setUsername] = useState(settings.username ?? "");
  const [password, setPassword] = useState("");
  const [mailFrom, setMailFrom] = useState(settings.mail_from ?? "");
  const [errors, setErrors] = useState<FieldErrors>({});
  const [failure, setFailure] = useState<string | null>(null);
  const [outcome, setOutcome] = useState<{ ok: boolean; text: string } | null>(null);
  const [resetting, setResetting] = useState(false);

  const preset = PROVIDER_PRESETS.find((item) => item.id === provider);
  const storedPassword = settings.source === "portal" && settings.password_set;
  const dirty =
    host.trim() !== (settings.host ?? "") ||
    port !== String(settings.port ?? 587) ||
    security !== (settings.security ?? "starttls") ||
    username.trim() !== (settings.username ?? "") ||
    password !== "" ||
    mailFrom.trim() !== (settings.mail_from ?? "");

  function choosePreset(id: string) {
    setProvider(id);
    const chosen = PROVIDER_PRESETS.find((item) => item.id === id);
    if (chosen) {
      setHost(chosen.host);
      setPort(String(chosen.port));
      setSecurity(chosen.security);
    }
  }

  const save = useMutation({
    mutationFn: () =>
      saveEmailSettings({
        host: host.trim(),
        port: Number(port),
        security,
        username: username.trim() || null,
        // Typed again only to replace it; left empty keeps the stored one.
        ...(username.trim() && password ? { password } : {}),
        mail_from: mailFrom.trim(),
        version: settings.source === "portal" ? settings.version : null,
      }),
    onSuccess: (saved) => {
      queryClient.setQueryData(EMAIL_SETTINGS_KEY, saved);
      notify({ title: "Email settings saved", description: "New emails will use these settings." });
    },
    onError: (error) => {
      const fields = fieldErrorsFrom(error);
      const named: FieldErrors = {};
      for (const name of ["host", "port", "username", "password", "mail_from"] as const) {
        const message = fields[name];
        if (message) {
          named[name] = message;
        }
      }
      setErrors(named);
      if (error instanceof ApiError && error.code === "VERSION_CONFLICT") {
        // Reloading rebuilds the form, which would drop an inline message: say it in a toast.
        notify({
          tone: "error",
          title: "These settings changed",
          description: EMAIL_ERROR_MESSAGES.VERSION_CONFLICT,
        });
        void queryClient.invalidateQueries({ queryKey: EMAIL_SETTINGS_KEY });
      } else if (Object.keys(named).length === 0) {
        setFailure(describeError(error, EMAIL_ERROR_MESSAGES));
      }
    },
  });

  const test = useMutation({
    mutationFn: sendTestEmail,
    onSuccess: (result) => {
      setOutcome({
        ok: true,
        text: `A test email was sent to your own address using the ${
          result.source === "portal" ? "settings saved in the portal" : "server's settings"
        }. Check your inbox.`,
      });
    },
    onError: (error) => {
      setOutcome({
        ok: false,
        text: testFailureMessage(error) ?? describeError(error, EMAIL_ERROR_MESSAGES),
      });
    },
  });

  const reset = useMutation({ mutationFn: resetEmailSettings });

  async function confirmReset() {
    try {
      const view = await reset.mutateAsync();
      queryClient.setQueryData(EMAIL_SETTINGS_KEY, view);
      notify({
        title: "Using the server's settings",
        description: "The saved settings were removed.",
      });
    } catch (error) {
      notify({
        tone: "error",
        title: "Could not remove the saved settings",
        description: describeError(error, EMAIL_ERROR_MESSAGES),
      });
      throw error;
    }
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (save.isPending || !editable) {
      return;
    }
    const found: FieldErrors = {};
    if (!HOST_SHAPE.test(host.trim()) || host.trim().length > 253) {
      found.host = "Enter a host name such as smtp.example.com.";
    }
    const portNumber = Number(port);
    if (!Number.isInteger(portNumber) || portNumber < 1 || portNumber > 65535) {
      found.port = "Enter a port between 1 and 65535.";
    }
    if (!ADDRESS_SHAPE.test(mailFrom.trim())) {
      found.mail_from = "Enter a valid email address.";
    }
    if (username.trim() && !password && !storedPassword) {
      found.password = "Enter the password for this username.";
    }
    setErrors(found);
    setFailure(null);
    setOutcome(null);
    if (Object.keys(found).length === 0) {
      save.mutate();
    }
  }

  return (
    <>
      <Card
        className="flex flex-wrap items-center gap-3 p-4"
        aria-label="Current delivery settings"
      >
        {settings.source === "portal" ? (
          <>
            <Badge tone="success">Saved in the portal</Badge>
            <p className="text-sm text-muted-foreground">
              Emails use these settings. Last changed {formatDateTime(settings.updated_at)}.
            </p>
          </>
        ) : null}
        {settings.source === "environment" ? (
          <>
            <Badge tone="info">From the server</Badge>
            <p className="text-sm text-muted-foreground">
              Nothing is saved in the portal, so emails use the server&apos;s own configuration.
              Save settings below to replace it.
            </p>
          </>
        ) : null}
        {settings.source === "none" ? (
          <>
            <Badge tone="warning">Not configured</Badge>
            <p className="text-sm text-muted-foreground">
              Invitation emails cannot be sent until you save the settings below.
            </p>
          </>
        ) : null}
      </Card>

      <form onSubmit={submit} noValidate className="space-y-6" aria-label="Email delivery">
        <h2 className="text-lg font-semibold">Email delivery</h2>
        {!editable ? (
          <Alert variant="info" role="status">
            You can view these settings but not change them.
          </Alert>
        ) : null}
        {!settings.encryption_available ? (
          <Alert variant="danger" role="alert">
            This server has no encryption key, so a password cannot be saved. Settings that need no
            password can still be saved.
          </Alert>
        ) : null}
        {failure ? (
          <Alert variant="danger" role="alert">
            {failure}
          </Alert>
        ) : null}

        <FormSection
          title="Mail server"
          description="Where the platform hands its email over for delivery."
        >
          <Field
            id="email-provider"
            label="Provider"
            hint={preset?.note ?? "Choose one to fill in the usual host and port."}
          >
            {(control) => (
              <NativeSelect
                {...control}
                value={provider}
                disabled={!editable || save.isPending}
                onChange={(event) => choosePreset(event.target.value)}
              >
                <option value="">Choose a provider (optional)</option>
                {PROVIDER_PRESETS.map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.label}
                  </option>
                ))}
              </NativeSelect>
            )}
          </Field>
          <Field id="email-host" label="Host" error={errors.host}>
            {(control) => (
              <Input
                {...control}
                autoComplete="off"
                value={host}
                disabled={!editable || save.isPending}
                onChange={(event) => setHost(event.target.value)}
              />
            )}
          </Field>
          <Field id="email-port" label="Port" error={errors.port}>
            {(control) => (
              <Input
                {...control}
                inputMode="numeric"
                autoComplete="off"
                value={port}
                disabled={!editable || save.isPending}
                onChange={(event) => setPort(event.target.value)}
              />
            )}
          </Field>
          <Field
            id="email-security"
            label="Security"
            hint="Use STARTTLS on port 587 or SSL on port 465 for any real mail server."
          >
            {(control) => (
              <NativeSelect
                {...control}
                value={security}
                disabled={!editable || save.isPending}
                onChange={(event) => setSecurity(event.target.value as MailSecurity)}
              >
                {SECURITY_OPTIONS.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </NativeSelect>
            )}
          </Field>
        </FormSection>

        <FormSection
          title="Sign-in"
          description="Leave the username empty if the server needs no sign-in."
        >
          <Field id="email-username" label="Username" error={errors.username}>
            {(control) => (
              <Input
                {...control}
                autoComplete="off"
                value={username}
                disabled={!editable || save.isPending}
                onChange={(event) => setUsername(event.target.value)}
              />
            )}
          </Field>
          <Field
            id="email-password"
            label="Password"
            hint={
              storedPassword
                ? "A password is saved. Leave this empty to keep it, or type a new one to replace it."
                : "Stored encrypted and never shown again."
            }
            error={errors.password}
          >
            {(control) => (
              <PasswordInput
                {...control}
                autoComplete="new-password"
                value={password}
                disabled={!editable || save.isPending || !settings.encryption_available}
                onChange={(event) => setPassword(event.target.value)}
              />
            )}
          </Field>
        </FormSection>

        <FormSection title="Sender" description="The address the emails come from.">
          <Field
            id="email-from"
            label="Sender address"
            hint="Some providers only accept an address you have verified with them."
            error={errors.mail_from}
          >
            {(control) => (
              <Input
                {...control}
                type="email"
                autoComplete="off"
                value={mailFrom}
                disabled={!editable || save.isPending}
                onChange={(event) => setMailFrom(event.target.value)}
              />
            )}
          </Field>
        </FormSection>

        {outcome ? (
          <Alert variant={outcome.ok ? "success" : "danger"} role={outcome.ok ? "status" : "alert"}>
            {outcome.text}
          </Alert>
        ) : null}

        {editable ? (
          <div className="flex flex-wrap items-center justify-end gap-2">
            {settings.source === "portal" ? (
              <Button
                type="button"
                variant="outline"
                disabled={save.isPending}
                onClick={() => setResetting(true)}
              >
                Use the server&apos;s settings
              </Button>
            ) : null}
            <Button
              type="button"
              variant="outline"
              disabled={test.isPending || save.isPending || dirty || settings.source === "none"}
              title={dirty ? "Save your changes first, then test them." : undefined}
              onClick={() => {
                setOutcome(null);
                test.mutate();
              }}
            >
              {test.isPending ? "Sending…" : "Send test email"}
            </Button>
            <Button type="submit" disabled={save.isPending}>
              {save.isPending ? "Saving…" : "Save settings"}
            </Button>
          </div>
        ) : null}
        {editable && dirty ? (
          <p className="text-right text-xs text-muted-foreground">
            You have unsaved changes. The test email uses the saved settings.
          </p>
        ) : null}
      </form>

      <ConfirmDialog
        open={resetting}
        onOpenChange={setResetting}
        title="Use the server's settings?"
        description="The settings saved in the portal, including the stored password, will be removed. Emails go back to the server's own configuration."
        confirmLabel="Remove saved settings"
        destructive
        onConfirm={confirmReset}
      />
    </>
  );
}
