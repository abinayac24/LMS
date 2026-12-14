// Permission checks for the UI. Visibility only: the server enforces every request (spec 12.6).
// The UI never branches on role names, only on the permission codes from /platform/auth/me.

export type PermissionSet = ReadonlySet<string>;

export function permissionSet(codes: readonly string[]): PermissionSet {
  return new Set(codes);
}

export function can(permissions: PermissionSet, code: string): boolean {
  return permissions.has(code);
}

export function canAny(permissions: PermissionSet, codes: readonly string[]): boolean {
  return codes.some((code) => permissions.has(code));
}
