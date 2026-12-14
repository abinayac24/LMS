// The invitation link carries its token in the URL fragment (#token=...). Browsers never send the
// fragment to servers, so it stays out of access logs and Referer headers. This module reads it
// ONCE and immediately removes it from the address bar and history entry (replaceState), so the
// token is not left visible, bookmarked or shared by accident.
export interface InvitationFragment {
  token: string;
  name: string | null;
}

// undefined = not read yet; null = read, nothing usable. The result is cached in memory (never in
// storage) because React StrictMode renders twice in development and the first read erases the
// fragment: the second render must get the same answer.
let captured: InvitationFragment | null | undefined;

export function takeInvitationFromFragment(): InvitationFragment | null {
  if (captured !== undefined) {
    return captured;
  }
  const params = new URLSearchParams(window.location.hash.replace(/^#/, ""));
  const token = params.get("token");
  captured = token ? { token, name: params.get("name") } : null;
  if (window.location.hash) {
    window.history.replaceState(null, "", window.location.pathname + window.location.search);
  }
  return captured;
}

// Drop the in-memory copy (after the invitation is used, and between tests).
export function forgetInvitationFragment(): void {
  captured = undefined;
}
