# tenancy

- `context.py`, `session.py`: `TenantContext` and `tenant_session()` (transaction-local RLS context,
  ADR-0017).
- `dependencies.py`: `WorkspaceAccessDep`, the only place a request becomes a workspace-bearing
  context. The path workspace id is a claim: it is proven by the caller's own ACTIVE workspace
  membership, then the workspace and its organization must be ACTIVE. Every refusal is one 403
  (`WORKSPACE_ACCESS_DENIED`) and every outcome runs the same statements. An organization membership
  alone never opens a workspace. Client-supplied organization/workspace/user ids are never trusted.
