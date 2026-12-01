// Route guards. RequireAuth decides signed-in or not; RequirePermission hides a page the user may
// not use (rendering the Forbidden page and fetching nothing). Both are visibility only: the
// server refuses the same requests on its own (spec 12.6).
import { useEffect, type ReactNode } from "react";
import { Navigate, useLocation } from "react-router";

import { useAuth } from "@/auth/AuthProvider";
import { canAny } from "@/auth/permissions";
import { ForbiddenPage } from "@/pages/system/ForbiddenPage";
import { CenteredMessage, SessionLoading } from "@/pages/system/SessionScreens";

export function RequireAuth({ children }: { children: ReactNode }) {
  const { state, start, retry, signOut } = useAuth();
  const location = useLocation();

  useEffect(() => {
    start();
  }, [start]);

  switch (state.kind) {
    case "idle":
    case "checking":
      return <SessionLoading />;
    case "anonymous": {
      // The path to come back to travels in the URL; the token never does.
      const next = `${location.pathname}${location.search}`;
      return <Navigate to={`/login?next=${encodeURIComponent(next)}`} replace />;
    }
    case "denied":
      return (
        <CenteredMessage
          title="No Super Admin access"
          message="Your account does not have an active Super Admin role. Ask a platform owner for access."
          actionLabel="Sign out"
          onAction={() => void signOut()}
        />
      );
    case "error":
      return (
        <CenteredMessage
          title="Something went wrong"
          message="The server could not be reached. Check your connection and try again."
          actionLabel="Try again"
          onAction={retry}
        />
      );
    case "signedIn":
      return <>{children}</>;
  }
}

export function RequirePermission({
  anyOf,
  children,
}: {
  anyOf: readonly string[];
  children: ReactNode;
}) {
  const { permissions } = useAuth();
  if (!canAny(permissions, anyOf)) {
    return <ForbiddenPage />;
  }
  return <>{children}</>;
}
