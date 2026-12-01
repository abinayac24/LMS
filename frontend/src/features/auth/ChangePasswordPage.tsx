import { zodResolver } from "@hookform/resolvers/zod";
import { Check, Circle, KeyRound } from "lucide-react";
import * as React from "react";
import { useForm, useWatch } from "react-hook-form";
import { Navigate, useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { z } from "zod";
import { FieldShell } from "@/components/app/Common";
import { InlineError } from "@/components/app/States";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/form-controls";
import { homeFor } from "@/features/auth/LoginPage";
import { ApiError, api, errorMessage, fieldErrors } from "@/lib/api";
import { useAuth } from "@/stores/authStore";

const schema = z
  .object({
    currentPassword: z.string().min(1, "Enter your current password"),
    newPassword: z
      .string()
      .min(10, "Use at least 10 characters")
      .regex(/[A-Za-z]/, "Include at least one letter")
      .regex(/\d/, "Include at least one digit"),
    confirm: z.string().min(1, "Re-enter the new password"),
  })
  .refine((v) => v.newPassword === v.confirm, { path: ["confirm"], message: "Passwords do not match" })
  .refine((v) => v.newPassword !== v.currentPassword, {
    path: ["newPassword"],
    message: "The new password must differ from the old one",
  });
type Values = z.infer<typeof schema>;

function Rule({ ok, children }: { ok: boolean; children: React.ReactNode }) {
  return (
    <li className={`flex items-center gap-2 ${ok ? "text-success-text" : "text-muted-foreground"}`}>
      {ok ? <Check className="size-3.5" aria-hidden /> : <Circle className="size-3.5" aria-hidden />}
      {children}
    </li>
  );
}

/** Forced after an administrator creates the account (temporary password); also reachable voluntarily. */
export function ChangePasswordPage() {
  const status = useAuth((s) => s.status);
  const session = useAuth((s) => s.session);
  const passwordChanged = useAuth((s) => s.passwordChanged);
  const logout = useAuth((s) => s.logout);
  const navigate = useNavigate();
  const [error, setError] = React.useState<string | null>(null);
  const form = useForm<Values>({
    resolver: zodResolver(schema),
    defaultValues: { currentPassword: "", newPassword: "", confirm: "" },
  });
  const pw = useWatch({ control: form.control, name: "newPassword" }) ?? "";

  if (status === "anonymous") return <Navigate to="/login" replace />;
  if (!session) return null;
  const forced = session.mustChangePassword;

  const onSubmit = form.handleSubmit(async (values) => {
    setError(null);
    try {
      await api.post("/auth/change-password", {
        currentPassword: values.currentPassword,
        newPassword: values.newPassword,
      });
      passwordChanged();
      toast.success("Password updated");
      navigate(homeFor(session.user.userType), { replace: true });
    } catch (e) {
      const fe = e instanceof ApiError ? fieldErrors(e) : {};
      if (fe.currentPassword) form.setError("currentPassword", { message: fe.currentPassword });
      else if (fe.newPassword) form.setError("newPassword", { message: fe.newPassword });
      else setError(errorMessage(e));
    }
  });

  return (
    <main className="flex min-h-screen items-center justify-center bg-background px-4 py-10">
      <div className="w-full max-w-md space-y-6">
        <div className="flex flex-col items-center gap-3 text-center">
          <span className="flex size-12 items-center justify-center rounded-xl bg-primary text-primary-foreground shadow-sm">
            <KeyRound className="size-6" aria-hidden />
          </span>
          <div>
            <h1 className="text-2xl font-semibold tracking-tight">{forced ? "Set a new password" : "Change password"}</h1>
            <p className="text-sm text-muted-foreground">{session.tenant.name}</p>
          </div>
        </div>
        <Card>
          <CardHeader>
            <CardTitle>{forced ? `Welcome, ${session.user.fullName}` : "Update your password"}</CardTitle>
            <CardDescription>
              {forced
                ? "You signed in with a temporary password. Choose a new, secure password to continue; you cannot use the platform until you do."
                : "Your other devices will be signed out after you change it."}
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={onSubmit} noValidate className="space-y-4">
              <FieldShell
                id="cp-current"
                label={forced ? "Temporary password (from your email)" : "Current password"}
                error={form.formState.errors.currentPassword?.message}
              >
                <Input id="cp-current" type="password" autoComplete="current-password" autoFocus aria-invalid={!!form.formState.errors.currentPassword} {...form.register("currentPassword")} />
              </FieldShell>
              <FieldShell id="cp-new" label="New password" error={form.formState.errors.newPassword?.message}>
                <Input id="cp-new" type="password" autoComplete="new-password" aria-invalid={!!form.formState.errors.newPassword} {...form.register("newPassword")} />
              </FieldShell>
              <ul className="space-y-1 text-xs" aria-label="Password requirements">
                <Rule ok={pw.length >= 10}>At least 10 characters</Rule>
                <Rule ok={/[A-Za-z]/.test(pw)}>Contains a letter</Rule>
                <Rule ok={/\d/.test(pw)}>Contains a digit</Rule>
              </ul>
              <FieldShell id="cp-confirm" label="Confirm new password" error={form.formState.errors.confirm?.message}>
                <Input id="cp-confirm" type="password" autoComplete="new-password" aria-invalid={!!form.formState.errors.confirm} {...form.register("confirm")} />
              </FieldShell>
              <InlineError message={error} />
              <Button type="submit" className="w-full" loading={form.formState.isSubmitting}>
                {forced ? "Save and continue" : "Change password"}
              </Button>
              {forced ? (
                <Button type="button" variant="ghost" className="w-full" onClick={async () => { await logout(); navigate("/login"); }}>
                  Sign out
                </Button>
              ) : (
                <Button type="button" variant="ghost" className="w-full" onClick={() => navigate(-1)}>
                  Cancel
                </Button>
              )}
            </form>
          </CardContent>
        </Card>
      </div>
    </main>
  );
}
