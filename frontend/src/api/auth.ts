// Super Admin authentication and invitation calls (spec section 17: API access is not in pages).
import { CSRF_HEADERS, jsonBody, request } from "@/api/client";

const PLATFORM_AUTH = "/api/v1/platform/auth";
const INVITATIONS = "/api/v1/invitations";

export interface TokenData {
  access_token: string;
  token_type: string;
  expires_in: number;
  expires_at: string;
  session_id: string;
  next_step: string;
}

export interface MeData {
  user_id: string;
  email: string;
  full_name: string;
  account_type: "TENANT" | "PLATFORM";
  organizations: string[];
  workspaces: Array<{ organization_id: string; workspace_id: string }>;
  platform_roles: string[];
  // The permission codes the caller holds right now. The UI hides what these do not allow; the
  // server still checks every request.
  permissions: string[];
}

export interface InvitationPreview {
  email: string;
  scope: string;
  expires_at: string;
}

export function loginRequest(email: string, password: string): Promise<TokenData> {
  return request<TokenData>(`${PLATFORM_AUTH}/login`, jsonBody({ email, password }, CSRF_HEADERS));
}

export function refreshRequest(): Promise<TokenData> {
  return request<TokenData>(`${PLATFORM_AUTH}/refresh`, { method: "POST", headers: CSRF_HEADERS });
}

export function logoutRequest(): Promise<{ status: string }> {
  return request<{ status: string }>(`${PLATFORM_AUTH}/logout`, {
    method: "POST",
    headers: CSRF_HEADERS,
  });
}

export function meRequest(accessToken: string): Promise<MeData> {
  return request<MeData>(`${PLATFORM_AUTH}/me`, {
    headers: { Authorization: `Bearer ${accessToken}` },
  });
}

export function previewInvitationRequest(token: string): Promise<InvitationPreview> {
  return request<InvitationPreview>(`${INVITATIONS}/preview`, jsonBody({ token }));
}

export function acceptInvitationRequest(input: {
  token: string;
  fullName: string;
  password: string;
}): Promise<{ status: string }> {
  return request<{ status: string }>(
    `${INVITATIONS}/accept`,
    jsonBody({ token: input.token, full_name: input.fullName, password: input.password }),
  );
}

export function requestPasswordResetOtp(
  email: string,
): Promise<{ status: string; cooldown_seconds: number }> {
  return request<{ status: string; cooldown_seconds: number }>(
    `${PLATFORM_AUTH}/password-reset/request-otp`,
    jsonBody({ email }, CSRF_HEADERS),
  );
}

export function verifyOtpAndResetPassword(input: {
  email: string;
  otp: string;
  new_password: string;
}): Promise<{ status: string }> {
  return request<{ status: string }>(
    `${PLATFORM_AUTH}/password-reset/verify`,
    jsonBody(input, CSRF_HEADERS),
  );
}
