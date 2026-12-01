# authorization

Permission-based RBAC with ABAC refinements. Never branches on role names (spec section 4).

- `policy.py`: the pure decision `evaluate(subject, action, resource, grants)`. Rules are listed in
  its docstring; unknown conditions deny.
- `grants.py`: loads a user's CURRENT grants on every request (no caching), honouring assignment
  status, `expires_at`, soft delete and role soft delete.
- `dependencies.py`: `require_platform_permission("x.y")`, the gate for the Super Admin surface.
  The tenant gate arrives with the tenant context (Phase 2, Step 4).
- `assignments.py`: grant / suspend / restore / revoke platform role assignments, audited.
