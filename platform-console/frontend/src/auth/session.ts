// The browser session. The access token lives ONLY in this module's memory: never in
// localStorage, sessionStorage, IndexedDB, a cookie or the URL. A page reload loses it, and the
// httpOnly refresh cookie (which JavaScript cannot read) is used to get a new one (ADR-0025).
import {
  loginRequest,
  logoutRequest,
  meRequest,
  refreshRequest,
  type MeData,
  type TokenData,
} from "@/api/auth";
import { ApiError } from "@/api/client";

interface Session {
  accessToken: string;
  expiresAt: number; // ms since the epoch
}

export type RefreshResult = "ok" | "anonymous" | "error";

const EXPIRY_MARGIN_MS = 30_000;

let session: Session | null = null;
let refreshing: Promise<RefreshResult> | null = null;

function store(data: TokenData): void {
  session = { accessToken: data.access_token, expiresAt: Date.now() + data.expires_in * 1000 };
}

export function clearSession(): void {
  session = null;
}

export function hasSession(): boolean {
  return session !== null;
}

export function getAccessToken(): string | null {
  return session?.accessToken ?? null;
}

// Refresh tokens are single use and the server treats a repeat as theft (it ends the whole
// session), so concurrent callers MUST share one request. React StrictMode runs effects twice in
// development, which is exactly this case.
export function refreshSession(): Promise<RefreshResult> {
  if (refreshing) {
    return refreshing;
  }
  refreshing = (async (): Promise<RefreshResult> => {
    try {
      store(await refreshRequest());
      return "ok";
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) {
        clearSession();
        return "anonymous";
      }
      return "error";
    } finally {
      refreshing = null;
    }
  })();
  return refreshing;
}

export async function signIn(email: string, password: string): Promise<void> {
  store(await loginRequest(email, password));
}

export async function signOut(): Promise<void> {
  try {
    await logoutRequest();
  } catch {
    // The local session ends regardless; an unreachable server cannot keep the user signed in.
  } finally {
    clearSession();
  }
}

async function validAccessToken(): Promise<string | null> {
  if (session && session.expiresAt - Date.now() > EXPIRY_MARGIN_MS) {
    return session.accessToken;
  }
  return (await refreshSession()) === "ok" ? getAccessToken() : null;
}

// Run an authenticated call. Refreshes an expiring token first (through the single-flight
// refresh), and once more on a 401. The token is handed to `call` and goes nowhere else.
export async function withAccessToken<T>(call: (token: string) => Promise<T>): Promise<T> {
  for (let attempt = 0; attempt < 2; attempt += 1) {
    const token = await validAccessToken();
    if (!token) {
      break;
    }
    try {
      return await call(token);
    } catch (error) {
      if (error instanceof ApiError && error.status === 401 && attempt === 0) {
        session = null; // force a refresh on the next pass
        continue;
      }
      throw error;
    }
  }
  throw new ApiError(401, "NOT_AUTHENTICATED", "Authentication required");
}

// The authenticated Super Admin.
export function fetchCurrentUser(): Promise<MeData> {
  return withAccessToken(meRequest);
}
