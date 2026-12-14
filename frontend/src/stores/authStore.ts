import { create } from "zustand";
import { configureApi, logoutRequest, refreshSession, request, setTenantOverride } from "@/lib/api";
import { queryClient } from "@/lib/queryClient";

export interface SessionUser {
  id: string;
  email: string;
  fullName: string;
  userType: "staff" | "student";
}
export interface SessionRole {
  key: string;
  name: string;
  scopeType: string;
  scopeId?: string | null;
}
export interface Session {
  user: SessionUser;
  tenant: { slug: string; name: string; type: string; branding: Record<string, string> };
  roles: SessionRole[];
  permissions: string[];
  /** True while the account still uses an administrator-issued temporary password. */
  mustChangePassword: boolean;
  /** Plan effect on this user (UI only): features that are not fully available. Students get nothing else. */
  entitlements?: {
    featureAccess?: Record<string, string>;
    /** Staff only (students never receive these): plan summary for the banner. */
    planName?: string;
    state?: "active" | "grace" | "restricted";
    termEnd?: string | null;
    graceEndsAt?: string | null;
    /** Staff only: the Super Admin suspended the license, so every change is refused (view only). */
    licenseSuspended?: boolean;
  } | null;
  accessToken: string;
}

interface AuthState {
  status: "loading" | "authenticated" | "anonymous";
  session: Omit<Session, "accessToken"> | null;
  bootstrap: () => Promise<void>;
  login: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  passwordChanged: () => void;
  /**
   * Re-read the plan banner and feature access from the server (`/auth/me`). The session carries them
   * from sign-in, so without this a plan bought or renewed in this very session would keep showing the
   * old banner and old restrictions until a reload. The LMS copy of the plan is pushed a moment after
   * the payment is confirmed, so `untilChangedFrom` keeps asking (2, 5, 10, 20 s) until the term or
   * plan differs from what was shown. Returns true once it differs (or no wait was asked for).
   */
  refreshEntitlements: (untilChangedFrom?: { termEnd?: string | null; planName?: string } | "current") => Promise<boolean>;
  /** UI gating only - the API enforces every permission again on the server. */
  can: (permission: string) => boolean;
  canAny: (permissions: string[]) => boolean;
}

let token: string | null = null;

export const useAuth = create<AuthState>((set, get) => {
  const apply = (raw: unknown) => {
    if (!raw) {
      token = null;
      set({ status: "anonymous", session: null });
      queryClient.clear();
      return;
    }
    const { accessToken, ...session } = raw as Session;
    token = accessToken;
    // Development: remember the institution this session really belongs to (reloads, silent refresh).
    setTenantOverride(session.tenant?.slug, true);
    set({ status: "authenticated", session });
  };
  configureApi({ getToken: () => token, setSession: apply });

  return {
    status: "loading",
    session: null,
    bootstrap: async () => {
      // Silent refresh restores the session from the HttpOnly cookie after a reload.
      const ok = await refreshSession();
      if (!ok) set({ status: "anonymous", session: null });
    },
    login: async (email, password) => {
      const { data } = await request<Session>("/auth/login", {
        method: "POST",
        body: { email, password },
        auth: false,
      });
      queryClient.clear();
      apply(data);
    },
    logout: async () => {
      await logoutRequest();
      apply(null);
    },
    refreshEntitlements: async (untilChangedFrom) => {
      const before =
        untilChangedFrom === "current"
          ? { termEnd: get().session?.entitlements?.termEnd, planName: get().session?.entitlements?.planName }
          : untilChangedFrom;
      const waits = before ? [0, 2000, 5000, 10000, 20000] : [0];
      for (const wait of waits) {
        if (wait) await new Promise((r) => setTimeout(r, wait));
        if (get().status !== "authenticated") return false;
        try {
          const { data } = await request<{ entitlements?: Session["entitlements"] }>("/auth/me");
          const next = data.entitlements ?? null;
          set((s) => (s.session ? { session: { ...s.session, entitlements: next } } : s));
          if (!before) return true;
          if (next?.termEnd !== before.termEnd || next?.planName !== before.planName) return true;
        } catch {
          // a slow or unreachable server: the next attempt (or the next page visit) tries again
        }
      }
      return false;
    },
    passwordChanged: () => set((s) => (s.session ? { session: { ...s.session, mustChangePassword: false } } : s)),
    can: (permission) => !!get().session?.permissions.includes(permission),
    canAny: (permissions) => permissions.some((p) => get().session?.permissions.includes(p)),
  };
});
