import { useQuery } from "@tanstack/react-query";
import { CheckCircle2, GraduationCap } from "lucide-react";
import * as React from "react";
import { Link, useSearchParams } from "react-router-dom";
import { FieldShell } from "@/components/app/Common";
import { InlineError } from "@/components/app/States";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/form-controls";
import { ApiError, fetchTenantInfo, request, setTenantOverride } from "@/lib/api";

const UNAVAILABLE = "The service is temporarily unavailable. Your invitation link is still valid: wait a minute and try again.";

/** Turns every failure of the activation call into a message that says what to do next. */
function activationError(err: unknown): string {
  if (err instanceof ApiError) {
    if (err.status >= 500 || err.code === "HTTP_ERROR") return UNAVAILABLE;
    if (err.code === "INVITATION_EXPIRED") return "This invitation link has expired. Ask your administrator to send you a new one.";
    if (err.code === "INVITATION_USED") return "This invitation has already been used. Go to sign in and use your email and the password you chose.";
    if (err.code === "INVITATION_INVALID") return "This invitation link is not valid. Open the link from your latest invitation email, or ask your administrator for a new one.";
    if (err.code === "RATE_LIMITED" || err.status === 429) return "Too many attempts. Wait a minute and try again.";
    return err.message;
  }
  return UNAVAILABLE; // network failure / proxy error page
}

/** Public page opened from the invitation email: choose a password and activate the account. */
export function AcceptInvitationPage() {
  const [params] = useSearchParams();
  // The token is in the URL fragment (#token=...) so it never reaches a server log; links sent
  // earlier carry it in the query string. It is read once, then removed from the address bar.
  const [token] = React.useState(() => new URLSearchParams(window.location.hash.replace(/^#/, "")).get("token") ?? params.get("token") ?? "");
  React.useEffect(() => {
    if (!token) return;
    const url = new URL(window.location.href);
    url.hash = "";
    url.searchParams.delete("token");
    window.history.replaceState(null, "", url.pathname + url.search);
  }, [token]);
  setTenantOverride(params.get("tenant") ?? undefined); // development proxy only
  const tenant = useQuery({ queryKey: ["tenant-info", params.get("tenant")], queryFn: async () => (await fetchTenantInfo()).data, retry: false });
  const [password, setPassword] = React.useState("");
  const [confirm, setConfirm] = React.useState("");
  const [error, setError] = React.useState<string | null>(null);
  const [busy, setBusy] = React.useState(false);
  const [done, setDone] = React.useState(false);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (password.length < 10 || !/[A-Za-z]/.test(password) || !/\d/.test(password)) {
      setError("Use at least 10 characters with letters and digits.");
      return;
    }
    if (password !== confirm) {
      setError("The two passwords do not match.");
      return;
    }
    setBusy(true);
    try {
      await request("/auth/accept-invitation", { method: "POST", body: { token, password }, auth: false });
      setDone(true);
    } catch (err) {
      setError(activationError(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <main className="flex min-h-screen items-center justify-center bg-background px-4 py-10">
      <div className="w-full max-w-md space-y-6">
        <div className="flex flex-col items-center gap-3 text-center">
          <span className="flex size-12 items-center justify-center rounded-xl bg-primary text-primary-foreground shadow-sm">
            <GraduationCap className="size-6" aria-hidden />
          </span>
          <h1 className="text-2xl font-semibold tracking-tight">{tenant.data?.name ?? "AgnoHire LMS"}</h1>
        </div>
        <Card>
          {done ? (
            <>
              <CardHeader>
                <CardTitle className="flex items-center gap-2"><CheckCircle2 className="size-5 text-success" aria-hidden /> Account activated</CardTitle>
                <CardDescription>Your password is set. You can sign in now.</CardDescription>
              </CardHeader>
              <CardContent>
                <Button asChild className="w-full"><Link to="/login">Go to sign in</Link></Button>
              </CardContent>
            </>
          ) : (
            <>
              <CardHeader>
                <CardTitle>Activate your account</CardTitle>
                <CardDescription>Choose the password you will use to sign in.</CardDescription>
              </CardHeader>
              <CardContent>
                {tenant.isError && !(tenant.error instanceof ApiError && tenant.error.status < 500 && tenant.error.code !== "HTTP_ERROR") ? (
                  <InlineError message={UNAVAILABLE} />
                ) : !token ? (
                  <InlineError message="This link is incomplete. Open the link from your invitation email again." />
                ) : (
                  <form onSubmit={submit} className="space-y-4">
                    <FieldShell id="inv-password" label="New password" hint="At least 10 characters, with letters and digits.">
                      <Input id="inv-password" type="password" autoComplete="new-password" autoFocus required value={password} onChange={(e) => setPassword(e.target.value)} />
                    </FieldShell>
                    <FieldShell id="inv-confirm" label="Repeat password">
                      <Input id="inv-confirm" type="password" autoComplete="new-password" required value={confirm} onChange={(e) => setConfirm(e.target.value)} />
                    </FieldShell>
                    <InlineError message={error} />
                    <Button type="submit" className="w-full" loading={busy}>Activate account</Button>
                  </form>
                )}
              </CardContent>
            </>
          )}
        </Card>
      </div>
    </main>
  );
}
