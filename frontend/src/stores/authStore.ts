import { create } from "zustand";
import { configureApi, logoutRequest, refreshSession, request } from "@/lib/api";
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
  accessToken: string;
}

interface AuthState {
  status: "loading" | "authenticated" | "anonymous";
  session: Omit<Session, "accessToken"> | null;
  bootstrap: () => Promise<void>;
  login: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  passwordChanged: () => void;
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
    passwordChanged: () => set((s) => (s.session ? { session: { ...s.session, mustChangePassword: false } } : s)),
    can: (permission) => !!get().session?.permissions.includes(permission),
    canAny: (permissions) => permissions.some((p) => get().session?.permissions.includes(p)),
  };
});
