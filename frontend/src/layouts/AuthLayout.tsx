import type { ReactNode } from "react";

interface AuthLayoutProps {
  title: string;
  description?: string;
  children: ReactNode;
}

// Centered card for the pages shown before sign-in (login, accept invitation).
export function AuthLayout({ title, description, children }: AuthLayoutProps) {
  return (
    <main className="flex min-h-screen items-center justify-center bg-background p-4 text-foreground">
      <div className="w-full max-w-md">
        <div className="mb-6 text-center text-lg font-semibold text-primary">AgnoHire LMS</div>
        <section
          className="rounded-md border border-border bg-card p-6"
          aria-labelledby="auth-title"
        >
          <h1 id="auth-title" className="text-xl font-semibold">
            {title}
          </h1>
          {description ? <p className="mt-1 text-sm text-muted-foreground">{description}</p> : null}
          <div className="mt-6">{children}</div>
        </section>
      </div>
    </main>
  );
}
