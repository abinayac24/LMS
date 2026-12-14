// Where to go after signing in. Only a same-origin path is accepted, so a crafted
// "/login?next=https://evil.example" (or "//evil.example", or "/\evil.example") can never send a
// user off-site. Anything else falls back to the dashboard.
export const DEFAULT_LANDING = "/dashboard";

export function safeReturnTo(value: string | null | undefined): string {
  if (!value) {
    return DEFAULT_LANDING;
  }
  if (!value.startsWith("/") || value.startsWith("//") || value.includes("\\")) {
    return DEFAULT_LANDING;
  }
  // Control characters (including tabs/newlines browsers strip) could hide a scheme.
  for (let index = 0; index < value.length; index += 1) {
    const code = value.charCodeAt(index);
    if (code < 0x20 || code === 0x7f) {
      return DEFAULT_LANDING;
    }
  }
  if (value === "/login" || value.startsWith("/login?") || value.startsWith("/accept-invitation")) {
    return DEFAULT_LANDING;
  }
  return value;
}
