import { useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, Mail, Send, XCircle } from "lucide-react";
import * as React from "react";
import { toast } from "sonner";
import { FieldShell, PageHeader } from "@/components/app/Common";
import { ErrorState, InlineError } from "@/components/app/States";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Select } from "@/components/ui/form-controls";
import { Skeleton } from "@/components/ui/skeleton";
import { api, errorMessage, fieldErrors } from "@/lib/api";

interface EmailSettings {
  enabled: boolean;
  host: string | null;
  port: number;
  security: "starttls" | "ssl" | "none";
  username: string | null;
  passwordSet: boolean;
  fromAddress: string | null;
  fromName: string | null;
  signInUrl: string | null;
  activeSource: "institution" | "platform" | "none";
  platformDefaultAvailable: boolean;
}
interface TestResult { sent: boolean; to: string; source: string; error?: string | null }

const PRESETS: { label: string; host: string; port: number; security: EmailSettings["security"] }[] = [
  { label: "Gmail / Google Workspace", host: "smtp.gmail.com", port: 587, security: "starttls" },
  { label: "Microsoft 365", host: "smtp.office365.com", port: 587, security: "starttls" },
  { label: "Amazon SES (us-east-1)", host: "email-smtp.us-east-1.amazonaws.com", port: 587, security: "starttls" },
  { label: "SendGrid", host: "smtp.sendgrid.net", port: 587, security: "starttls" },
];

interface Form {
  enabled: boolean; host: string; port: string; security: EmailSettings["security"]; username: string;
  password: string; clearPassword: boolean; fromAddress: string; fromName: string; signInUrl: string;
}

const toForm = (s: EmailSettings): Form => ({
  enabled: s.enabled, host: s.host ?? "", port: String(s.port ?? 587), security: s.security ?? "starttls",
  username: s.username ?? "", password: "", clearPassword: false, fromAddress: s.fromAddress ?? "",
  fromName: s.fromName ?? "", signInUrl: s.signInUrl ?? "",
});

const SOURCE_TEXT: Record<EmailSettings["activeSource"], string> = {
  institution: "Using this institution's own SMTP settings.",
  platform: "Using the platform's default mail server (this institution has no settings of its own).",
  none: "Email is not configured. New users' temporary passwords will be shown to you instead of emailed.",
};

export function EmailSettingsPage() {
  const qc = useQueryClient();
  const query = useQuery({ queryKey: ["email-settings"], queryFn: async () => (await api.get<EmailSettings>("/institution/email-settings")).data });
  const [form, setForm] = React.useState<Form | null>(null);
  const [errors, setErrors] = React.useState<Record<string, string>>({});
  const [formError, setFormError] = React.useState<string | null>(null);
  const [saving, setSaving] = React.useState(false);
  const [testing, setTesting] = React.useState(false);
  const [test, setTest] = React.useState<TestResult | null>(null);

  React.useEffect(() => { if (query.data) setForm(toForm(query.data)); }, [query.data]);

  const set = <K extends keyof Form>(key: K, value: Form[K]) => setForm((f) => (f ? { ...f, [key]: value } : f));

  async function save(e: React.FormEvent) {
    e.preventDefault();
    if (!form) return;
    setErrors({}); setFormError(null); setSaving(true);
    try {
      await api.put("/institution/email-settings", {
        enabled: form.enabled,
        host: form.host || null,
        port: Number(form.port) || 0,
        security: form.security,
        username: form.username || null,
        password: form.password || null,
        clearPassword: form.clearPassword,
        fromAddress: form.fromAddress || null,
        fromName: form.fromName || null,
        signInUrl: form.signInUrl || null,
      });
      await qc.invalidateQueries({ queryKey: ["email-settings"] });
      setTest(null);
      toast.success("Email settings saved");
    } catch (err) {
      const mapped = fieldErrors(err);
      setErrors(mapped);
      if (Object.keys(mapped).length === 0) setFormError(errorMessage(err));
    } finally {
      setSaving(false);
    }
  }

  async function sendTest() {
    setTesting(true); setTest(null); setFormError(null);
    try {
      setTest((await api.post<TestResult>("/institution/email-settings/test")).data);
    } catch (err) {
      setFormError(errorMessage(err));
    } finally {
      setTesting(false);
    }
  }

  const data = query.data;
  const dirty = !!(data && form && JSON.stringify(toForm(data)) !== JSON.stringify(form));

  return (
    <div className="space-y-5">
      <PageHeader
        title="Email settings"
        description="The mail server used to send login details to new users and other notifications."
      />
      {query.isLoading || !form ? (
        query.error ? <ErrorState error={query.error} onRetry={() => query.refetch()} /> : <Skeleton className="h-96 w-full" />
      ) : (
        <>
          <div role="status" className="flex items-start gap-2 rounded-md border border-border bg-card p-3 text-sm">
            <Mail className="mt-0.5 size-4 text-primary" aria-hidden />
            <span>{data ? SOURCE_TEXT[data.activeSource] : null}</span>
          </div>

          <Card>
            <CardHeader>
              <CardTitle>SMTP server</CardTitle>
              <CardDescription>
                Your password is encrypted before it is stored and is never shown again. Use an app password or a
                dedicated SMTP account, not a personal password.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <form onSubmit={save} className="grid gap-4 sm:grid-cols-2" noValidate>
                <label className="flex items-center gap-2 text-sm font-medium sm:col-span-2">
                  <input type="checkbox" className="size-4 accent-primary" checked={form.enabled} onChange={(e) => set("enabled", e.target.checked)} />
                  Send email using these settings
                </label>

                <div className="sm:col-span-2">
                  <FieldShell id="smtp-preset" label="Quick fill (optional)">
                    <Select
                      id="smtp-preset"
                      value=""
                      onChange={(e) => {
                        const p = PRESETS.find((x) => x.label === e.target.value);
                        if (p) setForm((f) => (f ? { ...f, host: p.host, port: String(p.port), security: p.security } : f));
                      }}
                    >
                      <option value="">Choose a provider…</option>
                      {PRESETS.map((p) => <option key={p.label} value={p.label}>{p.label}</option>)}
                    </Select>
                  </FieldShell>
                </div>

                <FieldShell id="smtp-host" label="SMTP host" required error={errors.host}>
                  <Input id="smtp-host" value={form.host} placeholder="smtp.example.com" aria-invalid={!!errors.host} onChange={(e) => set("host", e.target.value)} />
                </FieldShell>
                <div className="grid grid-cols-2 gap-4">
                  <FieldShell id="smtp-port" label="Port" error={errors.port}>
                    <Input id="smtp-port" inputMode="numeric" value={form.port} aria-invalid={!!errors.port} onChange={(e) => set("port", e.target.value)} />
                  </FieldShell>
                  <FieldShell id="smtp-security" label="Security">
                    <Select id="smtp-security" value={form.security} onChange={(e) => set("security", e.target.value as Form["security"])}>
                      <option value="starttls">STARTTLS (587)</option>
                      <option value="ssl">SSL/TLS (465)</option>
                      <option value="none">None (testing only)</option>
                    </Select>
                  </FieldShell>
                </div>

                <FieldShell id="smtp-username" label="Username" error={errors.username} hint="Leave empty if the server needs no login.">
                  <Input id="smtp-username" autoComplete="off" value={form.username} aria-invalid={!!errors.username} onChange={(e) => set("username", e.target.value)} />
                </FieldShell>
                <FieldShell
                  id="smtp-password"
                  label="Password"
                  error={errors.password}
                  hint={data?.passwordSet && !form.clearPassword ? "A password is saved. Leave blank to keep it." : undefined}
                >
                  <Input
                    id="smtp-password" type="password" autoComplete="new-password" value={form.password}
                    placeholder={data?.passwordSet ? "•••••••• (saved)" : ""} aria-invalid={!!errors.password}
                    onChange={(e) => set("password", e.target.value)}
                  />
                </FieldShell>
                {data?.passwordSet && (
                  <label className="flex items-center gap-2 text-xs text-muted-foreground sm:col-span-2">
                    <input type="checkbox" className="size-3.5 accent-primary" checked={form.clearPassword} onChange={(e) => set("clearPassword", e.target.checked)} />
                    Remove the saved password
                  </label>
                )}

                <FieldShell id="smtp-from-address" label="Sender address" required error={errors.fromAddress} hint="Must be allowed by your mail provider.">
                  <Input id="smtp-from-address" type="email" value={form.fromAddress} placeholder="no-reply@yourcollege.edu" aria-invalid={!!errors.fromAddress} onChange={(e) => set("fromAddress", e.target.value)} />
                </FieldShell>
                <FieldShell id="smtp-from-name" label="Sender name" error={errors.fromName}>
                  <Input id="smtp-from-name" value={form.fromName} placeholder={data ? "Your institution" : ""} onChange={(e) => set("fromName", e.target.value)} />
                </FieldShell>
                <div className="sm:col-span-2">
                  <FieldShell
                    id="smtp-signin" label="Sign-in link in emails" error={errors.signInUrl}
                    hint="Where the email sends people to sign in. Use {slug} for this institution's identifier."
                  >
                    <Input id="smtp-signin" value={form.signInUrl} placeholder="https://lms.yourcollege.edu/login" aria-invalid={!!errors.signInUrl} onChange={(e) => set("signInUrl", e.target.value)} />
                  </FieldShell>
                </div>

                <div className="space-y-3 sm:col-span-2">
                  <InlineError message={formError} />
                  <div className="flex flex-wrap gap-2">
                    <Button type="submit" loading={saving}>Save settings</Button>
                    <Button type="button" variant="outline" loading={testing} disabled={dirty || data?.activeSource === "none"} onClick={sendTest}>
                      <Send /> Send test email to me
                    </Button>
                  </div>
                  {dirty && <p className="text-xs text-muted-foreground">Save your changes before sending a test email.</p>}
                  {test && (
                    <div
                      role="status"
                      className={`flex items-start gap-2 rounded-md border p-3 text-sm ${test.sent ? "border-success/40 bg-success-subtle text-success-text" : "border-danger/40 bg-danger-subtle text-danger-text"}`}
                    >
                      {test.sent ? <CheckCircle2 className="mt-0.5 size-4" aria-hidden /> : <XCircle className="mt-0.5 size-4" aria-hidden />}
                      <span>
                        {test.sent ? <>Test email sent to <strong>{test.to}</strong>. Check your inbox (and spam folder).</> : <>The test email could not be sent: <code className="break-all">{test.error}</code></>}
                      </span>
                    </div>
                  )}
                </div>
              </form>
            </CardContent>
          </Card>
        </>
      )}
    </div>
  );
}
