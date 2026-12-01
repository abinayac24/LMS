import { useEffect } from "react";
import { Navigate, useNavigate, useSearchParams } from "react-router";

import { useAuth } from "@/auth/AuthProvider";
import { safeReturnTo } from "@/lib/returnTo";
import { LoginPage } from "@/pages/LoginPage";
import { SessionLoading } from "@/pages/system/SessionScreens";

// /login: show the form to a signed-out visitor, and send a signed-in one on to where they were
// going (`?next=`, accepted only as a same-origin path) or to the dashboard.
export function LoginRoute() {
  const { state, start, completeSignIn } = useAuth();
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const target = safeReturnTo(params.get("next"));

  useEffect(() => {
    start();
  }, [start]);

  if (state.kind === "signedIn") {
    return <Navigate to={target} replace />;
  }
  if (state.kind === "anonymous") {
    return (
      <LoginPage
        onSignedIn={() => {
          void completeSignIn().then(() => navigate(target, { replace: true }));
        }}
      />
    );
  }
  if (state.kind === "denied" || state.kind === "error") {
    // Let the guarded shell explain it (no role / unreachable) and offer sign out or retry.
    return <Navigate to={target} replace />;
  }
  return <SessionLoading />;
}
