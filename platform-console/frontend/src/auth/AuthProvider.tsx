// Who is signed in, for the whole app. The access token itself stays in `auth/session.ts` memory;
// this context only holds the signed-in user (from /platform/auth/me) and its permission codes.
//
// The session is restored LAZILY: only a guarded page or the sign-in page calls `start()`. The
// public invitation page never does, so it never triggers a refresh (it has no session to use).
import {
  createContext,
  useCallback,
  useContext,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";

import type { MeData } from "@/api/auth";
import { ApiError } from "@/api/client";
import { permissionSet, type PermissionSet } from "@/auth/permissions";
import { fetchCurrentUser, refreshSession, signOut as endSession } from "@/auth/session";

export type AuthState =
  | { kind: "idle" }
  | { kind: "checking" }
  | { kind: "anonymous" }
  | { kind: "signedIn"; me: MeData }
  | { kind: "denied" }
  | { kind: "error" };

interface AuthContextValue {
  state: AuthState;
  permissions: PermissionSet;
  // Restore a session from the refresh cookie (once; later calls are no-ops).
  start: () => void;
  // After a successful sign-in: load the user behind the new token.
  completeSignIn: () => Promise<void>;
  // Reload the user (e.g. after own roles change).
  reload: () => Promise<void>;
  retry: () => void;
  signOut: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);
const NO_PERMISSIONS = permissionSet([]);

async function loadCurrentUser(): Promise<AuthState> {
  try {
    return { kind: "signedIn", me: await fetchCurrentUser() };
  } catch (error) {
    if (error instanceof ApiError) {
      if (error.status === 403) {
        return { kind: "denied" }; // a platform account without an active Super Admin role
      }
      if (error.status === 401) {
        return { kind: "anonymous" };
      }
    }
    return { kind: "error" };
  }
}

async function restoreSession(): Promise<AuthState> {
  const refreshed = await refreshSession();
  if (refreshed === "anonymous") {
    return { kind: "anonymous" };
  }
  if (refreshed === "error") {
    return { kind: "error" };
  }
  return loadCurrentUser();
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<AuthState>({ kind: "idle" });
  const started = useRef(false);

  const run = useCallback((work: () => Promise<AuthState>) => {
    setState({ kind: "checking" });
    void work().then(setState);
  }, []);

  const start = useCallback(() => {
    if (started.current) {
      return;
    }
    started.current = true;
    run(restoreSession);
  }, [run]);

  const completeSignIn = useCallback(async () => {
    started.current = true;
    setState({ kind: "checking" });
    setState(await loadCurrentUser());
  }, []);

  const reload = useCallback(async () => {
    setState(await loadCurrentUser());
  }, []);

  const retry = useCallback(() => run(restoreSession), [run]);

  const signOut = useCallback(async () => {
    await endSession();
    started.current = true;
    setState({ kind: "anonymous" });
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({
      state,
      permissions: state.kind === "signedIn" ? permissionSet(state.me.permissions) : NO_PERMISSIONS,
      start,
      completeSignIn,
      reload,
      retry,
      signOut,
    }),
    [state, start, completeSignIn, reload, retry, signOut],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const value = useContext(AuthContext);
  if (!value) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return value;
}

export function useCurrentUser(): MeData {
  const { state } = useAuth();
  if (state.kind !== "signedIn") {
    throw new Error("useCurrentUser needs a signed-in user (use it below RequireAuth)");
  }
  return state.me;
}

export function usePermissions(): PermissionSet {
  return useAuth().permissions;
}
