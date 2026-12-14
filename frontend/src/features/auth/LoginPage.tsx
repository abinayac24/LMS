import { zodResolver } from "@hookform/resolvers/zod";
import { useQuery } from "@tanstack/react-query";
import { GraduationCap } from "lucide-react";
import * as React from "react";
import { useForm } from "react-hook-form";
import { Navigate, useNavigate, useParams } from "react-router-dom";
import { z } from "zod";
import { FieldShell } from "@/components/app/Common";
import { InlineError } from "@/components/app/States";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/form-controls";
import { ApiError, errorMessage, fetchTenantInfo, getDevTenantSlug, normalizeTenantSlug, PORTAL, setTenantOverride } from "@/lib/api";
import { useAuth } from "@/stores/authStore";

const schema = z.object({
  email: z.string().trim().min(1, "Enter your email").email("Enter a valid email address"),
  password: z.string().min(1, "Enter your password"),
});
type Values = z.infer<typeof schema>;

export function homeFor(userType?: string) {
  return userType === "student" ? "/student" : "/app";
}

const STUDENT = PORTAL === "student";

export function LoginPage() {
  const status = useAuth((s) => s.status);
  const session = useAuth((s) => s.session);
  const login = useAuth((s) => s.login);
  const navigate = useNavigate();
  const [error, setError] = React.useState<string | null>(null);
  const { tenant: tenantParam } = useParams();
  // Development only: /login/<institution-code> picks the institution (production resolves it from the host).
  const urlSlug = import.meta.env.DEV && tenantParam ? normalizeTenantSlug(tenantParam) : undefined;
  const badCode = import.meta.env.DEV && !!tenantParam && !urlSlug;
  if (urlSlug) setTenantOverride(urlSlug);
  const activeSlug = getDevTenantSlug();
  const tenant = useQuery({
    queryKey: ["tenant-info", activeSlug ?? null],
    queryFn: async () => (await fetchTenantInfo()).data,
    retry: false,
    enabled: !badCode,
  });
  const form = useForm<Values>({ resolver: zodResolver(schema), defaultValues: { email: "", password: "" } });

  // Remember the institution only once the server has confirmed that it exists.
  React.useEffect(() => {
    if (urlSlug && tenant.data) setTenantOverride(urlSlug, true);
  }, [urlSlug, tenant.data]);

  if (status === "authenticated" && session) return <Navigate to={homeFor(session.user.userType)} replace />;

  const onSubmit = form.handleSubmit(async (values) => {
    setError(null);
    try {
      await login(values.email, values.password);
      navigate("/", { replace: true });
    } catch (e) {
      // The API answers identically for unknown users and wrong passwords; mirror that.
      setError(e instanceof ApiError && e.status === 401 ? "Incorrect email or password." : errorMessage(e));
    }
  });

  const tenantProblem = badCode
    ? "That is not a valid institution code."
    : tenant.error instanceof ApiError
      ? tenant.error.status === 404
        ? "Unknown institution. Check the institution code."
        : tenant.error.message
      : null;

  return (
    <main className="flex min-h-screen items-center justify-center bg-background px-4 py-10">
      <div className="w-full max-w-md space-y-6">
        <div className="flex flex-col items-center gap-3 text-center">
          <span className="flex size-12 items-center justify-center rounded-xl bg-primary text-primary-foreground shadow-sm">
            <GraduationCap className="size-6" aria-hidden />
          </span>
          <div>
            <h1 className="text-2xl font-semibold tracking-tight">{tenant.data?.name ?? "AgnoHire LMS"}</h1>
            <p className="text-sm text-muted-foreground">{STUDENT ? "Sign in to the Student Portal" : "Sign in to your institution workspace"}</p>
          </div>
        </div>
        <Card>
          <CardHeader>
            <CardTitle>Welcome back</CardTitle>
            <CardDescription>{STUDENT ? "Use the username and temporary password from your welcome email, or the password you chose." : "Use the email and password provided by your institution."}</CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={onSubmit} noValidate className="space-y-4">
              <FieldShell id="login-email" label={STUDENT ? "Username (your email)" : "Email"} error={form.formState.errors.email?.message}>
                <Input id="login-email" type="email" autoComplete="username" autoFocus aria-invalid={!!form.formState.errors.email} {...form.register("email")} />
              </FieldShell>
              <FieldShell id="login-password" label="Password" error={form.formState.errors.password?.message}>
                <Input id="login-password" type="password" autoComplete="current-password" aria-invalid={!!form.formState.errors.password} {...form.register("password")} />
              </FieldShell>
              <InlineError message={error ?? tenantProblem} />
              <Button type="submit" className="w-full" loading={form.formState.isSubmitting}>
                Sign in
              </Button>
            </form>
            {/* Opt-in for a developer machine with the optional demo seed (VITE_SHOW_DEMO_HINT=true); never in a customer build. */}
            {import.meta.env.DEV && import.meta.env.VITE_SHOW_DEMO_HINT === "true" && (
              <p className="mt-4 rounded-md bg-muted p-3 text-xs text-muted-foreground">
                Development only — demo accounts: <code>admin@demo.edu</code>, <code>campusadmin@demo.edu</code>, <code>faculty@demo.edu</code>,{" "}
                <code>student@demo.edu</code> (password printed by the seed script).
              </p>
            )}
          </CardContent>
        </Card>
      </div>
    </main>
  );
}
