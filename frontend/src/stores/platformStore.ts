import { create } from "zustand";
import { configurePlatformApi, platformRequest } from "@/lib/platformApi";
import { queryClient } from "@/lib/queryClient";

export interface PlatformAdmin {
  id: string;
  email: string;
  fullName: string;
}

interface PlatformState {
  status: "anonymous" | "authenticated";
  admin: PlatformAdmin | null;
  login: (email: string, password: string) => Promise<void>;
  logout: () => void;
}

let token: string | null = null;

/** Platform session. Memory only on purpose: no refresh cookie, so a reload signs out. */
export const usePlatform = create<PlatformState>((set) => {
  const clear = () => {
    token = null;
    queryClient.removeQueries({ queryKey: ["platform"] });
    set({ status: "anonymous", admin: null });
  };
  configurePlatformApi({ getToken: () => token, onUnauthorized: clear });
  return {
    status: "anonymous",
    admin: null,
    login: async (email, password) => {
      const { data } = await platformRequest<{ accessToken: string; admin: PlatformAdmin }>("/auth/login", {
        method: "POST",
        body: { email, password },
        auth: false,
      });
      token = data.accessToken;
      set({ status: "authenticated", admin: data.admin });
    },
    logout: clear,
  };
});
