import { useMutation, useQuery } from "@tanstack/react-query";
import { Lock, Pencil, Plus, Power, Trash2 } from "lucide-react";
import * as React from "react";
import { toast } from "sonner";
import { ConfirmDialog, FieldShell, PageHeader, PermissionGate, SearchBox } from "@/components/app/Common";
import { DataTable } from "@/components/app/DataTable";
import { ErrorState, InlineError } from "@/components/app/States";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input, Select, Textarea } from "@/components/ui/form-controls";
import { useOptions } from "@/features/people/shared";
import { useInvalidate, type Row } from "@/features/resource/ResourcePage";
import { api, errorMessage, fieldErrors } from "@/lib/api";
import { P } from "@/lib/permissions";
import { formatDate } from "@/lib/utils";
import { useAuth } from "@/stores/authStore";

const SCOPE_SOURCES: Record<string, { endpoint: string; label: (r: any) => string }> = {
  campus: { endpoint: "/campuses", label: (r) => `${r.name} (${r.code})` },
  department: { endpoint: "/departments", label: (r) => `${r.name} (${r.code})` },
  program: { endpoint: "/programs", label: (r) => `${r.name} (${r.code})` },
  batch: { endpoint: "/batches", label: (r) => `${r.programName} · ${r.name}` },
  section: { endpoint: "/sections", label: (r) => `${r.programName} · ${r.batchName} · ${r.name}` },
};

/* ------------------------------------------------------- assign a role */
export function AssignRoleDialog({
  user, onClose, pickUser,
}: { user: Row | null; onClose: () => void; pickUser?: boolean }) {
  const open = !!user || !!pickUser;
  const invalidate = useInvalidate();
  const [userId, setUserId] = React.useState("");
  const [roleId, setRoleId] = React.useState("");
  const [scopeType, setScopeType] = React.useState("tenant");
  const [scopeId, setScopeId] = React.useState("");
  const [error, setError] = React.useState<string | null>(null);
  const [revoke, setRevoke] = React.useState<any | null>(null);

  React.useEffect(() => {
    if (open) { setUserId(user?.id ?? ""); setRoleId(""); setScopeType("tenant"); setScopeId(""); setError(null); }
  }, [open, user]);

  const roles = useQuery({ queryKey: ["roles"], enabled: open, queryFn: async () => (await api.get<any[]>("/roles")).data });
  const users = useOptions("/users", (r) => `${r.fullName} <${r.email}>`, { status: "active" }, open && !!pickUser);
  const effectiveUser = user?.id ?? userId;
  const current = useQuery({
    queryKey: ["/role-assignments", { userId: effectiveUser }],
    enabled: open && !!effectiveUser,
    queryFn: async () => (await api.get<any[]>("/role-assignments", { userId: effectiveUser, pageSize: 100 })).data,
  });

  const role = roles.data?.find((r) => r.id === roleId);
  const staffRoles = (roles.data ?? []).filter((r) => r.key !== "student");
  const allowed: string[] = (role?.allowedScopeTypes ?? []).filter((s: string) => s === "tenant" || SCOPE_SOURCES[s]);
  const scopeSource = SCOPE_SOURCES[scopeType];
  const scopes = useOptions(scopeSource?.endpoint ?? "/campuses", scopeSource?.label ?? (() => ""), { status: "active" }, open && !!scopeSource);

  React.useEffect(() => {
    if (role) { setScopeType(allowed[0] ?? "tenant"); setScopeId(""); }
  }, [roleId]); // eslint-disable-line react-hooks/exhaustive-deps

  const assign = useMutation({
    mutationFn: () => api.post("/role-assignments", { userId: effectiveUser, roleId, scopeType, ...(scopeType !== "tenant" ? { scopeId } : {}) }),
    onSuccess: () => { toast.success("Role assigned"); current.refetch(); invalidate("/users", "/role-assignments", "/roles"); setRoleId(""); },
    onError: (e) => { const f = fieldErrors(e); setError(Object.values(f)[0] ?? errorMessage(e)); },
  });
  const del = useMutation({
    mutationFn: (id: string) => api.del(`/role-assignments/${id}`),
    onSuccess: () => { toast.success("Assignment revoked"); current.refetch(); invalidate("/users", "/role-assignments", "/roles"); setRevoke(null); },
    onError: (e) => { toast.error(errorMessage(e)); setRevoke(null); },
  });

  return (
    <Dialog open={open} onOpenChange={(o) => !o && onClose()}>
      <DialogContent wide>
        <DialogHeader>
          <DialogTitle>Roles & access{user ? ` · ${user.fullName}` : ""}</DialogTitle>
          <DialogDescription>
            Roles grant permissions; the scope limits <em>where</em> they apply. Scoped roles such as Faculty or Campus Admin can never be institution-wide.
          </DialogDescription>
        </DialogHeader>

        {effectiveUser && (
          <div className="space-y-2">
            <h3 className="text-sm font-semibold">Current assignments</h3>
            {current.error ? <ErrorState error={current.error} onRetry={() => current.refetch()} /> : (
              <ul className="divide-y divide-border rounded-md border border-border">
                {(current.data ?? []).map((a) => (
                  <li key={a.id} className="flex items-center justify-between gap-3 px-3 py-2 text-sm">
                    <span>
                      <span className="font-medium">{a.roleName}</span>{" "}
                      <Badge variant="outline">{a.scopeType === "tenant" ? "Institution-wide" : `${a.scopeType}: ${a.scopeName ?? "—"}`}</Badge>
                    </span>
                    <PermissionGate permission={P.ROLE_MANAGE}>
                      <Button variant="ghost" size="icon" aria-label={`Revoke ${a.roleName}`} onClick={() => setRevoke(a)}><Trash2 /></Button>
                    </PermissionGate>
                  </li>
                ))}
                {current.data?.length === 0 && <li className="px-3 py-3 text-sm text-muted-foreground">No roles assigned.</li>}
              </ul>
            )}
          </div>
        )}

        <PermissionGate permission={P.ROLE_MANAGE}>
          <div className="space-y-3 rounded-md bg-muted/60 p-4">
            <h3 className="text-sm font-semibold">Assign a role</h3>
            <div className="grid gap-3 sm:grid-cols-2">
              {pickUser && (
                <div className="sm:col-span-2">
                  <FieldShell id="assign-user" label="Staff user" required>
                    <Select id="assign-user" value={userId} onChange={(e) => setUserId(e.target.value)}>
                      <option value="">{users.loading ? "Loading…" : "Select…"}</option>
                      {users.options.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
                    </Select>
                  </FieldShell>
                </div>
              )}
              <FieldShell id="assign-role" label="Role" required>
                <Select id="assign-role" value={roleId} onChange={(e) => setRoleId(e.target.value)}>
                  <option value="">Select…</option>
                  {staffRoles.map((r) => <option key={r.id} value={r.id}>{r.name}{r.isSystem ? "" : " (custom)"}</option>)}
                </Select>
              </FieldShell>
              <FieldShell id="assign-scope-type" label="Scope" required>
                <Select id="assign-scope-type" value={scopeType} onChange={(e) => { setScopeType(e.target.value); setScopeId(""); }} disabled={!role}>
                  {(allowed.length ? allowed : ["tenant"]).map((s) => <option key={s} value={s}>{s === "tenant" ? "Whole institution" : s[0].toUpperCase() + s.slice(1)}</option>)}
                </Select>
              </FieldShell>
              {scopeType !== "tenant" && (
                <div className="sm:col-span-2">
                  <FieldShell id="assign-scope" label={`Which ${scopeType}?`} required>
                    <Select id="assign-scope" value={scopeId} onChange={(e) => setScopeId(e.target.value)}>
                      <option value="">{scopes.loading ? "Loading…" : "Select…"}</option>
                      {scopes.options.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
                    </Select>
                  </FieldShell>
                </div>
              )}
            </div>
            {role && allowed.length === 0 && <p className="text-sm text-muted-foreground">This role is scoped to resources that arrive in a later module and cannot be assigned yet.</p>}
            <InlineError message={error} />
            <Button loading={assign.isPending} disabled={!effectiveUser || !roleId || allowed.length === 0 || (scopeType !== "tenant" && !scopeId)} onClick={() => { setError(null); assign.mutate(); }}>
              <Plus /> Assign role
            </Button>
          </div>
        </PermissionGate>
        <DialogFooter><Button variant="outline" onClick={onClose}>Close</Button></DialogFooter>

        <ConfirmDialog
          open={!!revoke} onOpenChange={(o) => !o && setRevoke(null)} destructive title="Revoke this role?"
          description="Access changes take effect immediately." confirmLabel="Revoke" loading={del.isPending}
          onConfirm={() => revoke && del.mutate(revoke.id)}
        />
      </DialogContent>
    </Dialog>
  );
}

/* ---------------------------------------------------------- assignments */
export function AssignmentsPage() {
  const [page, setPage] = React.useState(1);
  const [q, setQ] = React.useState("");
  const [open, setOpen] = React.useState(false);
  const list = useQuery({
    queryKey: ["/role-assignments", { page, q }],
    queryFn: () => api.get<any[]>("/role-assignments", { page, pageSize: 25, q }),
  });
  return (
    <div className="space-y-5">
      <PageHeader
        title="Role assignments" description="Who holds which role, and where it applies."
        actions={<PermissionGate permission={P.ROLE_MANAGE}><Button onClick={() => setOpen(true)}><Plus /> Assign role</Button></PermissionGate>}
      />
      <SearchBox value={q} onChange={(v) => { setQ(v); setPage(1); }} placeholder="Search by person or role…" />
      <DataTable
        columns={[
          { id: "user", header: "Person", cell: (r: any) => <div><div className="font-medium">{r.userName}</div><div className="text-xs text-muted-foreground">{r.userEmail}</div></div> },
          { id: "role", header: "Role", cell: (r: any) => r.roleName },
          { id: "scope", header: "Scope", cell: (r: any) => <Badge variant="outline">{r.scopeType === "tenant" ? "Whole institution" : `${r.scopeType}: ${r.scopeName ?? "—"}`}</Badge> },
          { id: "since", header: "Since", cell: (r: any) => formatDate(r.validFrom) },
          { id: "until", header: "Until", cell: (r: any) => (r.validTo ? formatDate(r.validTo) : <span className="text-muted-foreground">No expiry</span>) },
        ]}
        rows={list.data?.data ?? []} rowKey={(r: any) => r.id} loading={list.isFetching} error={list.error} onRetry={() => list.refetch()}
        total={list.data?.meta.total ?? 0} page={page} pageSize={25} onPageChange={setPage}
        emptyTitle="No assignments found"
      />
      <AssignRoleDialog user={null} pickUser={open} onClose={() => setOpen(false)} />
    </div>
  );
}

/* ---------------------------------------------------------------- roles */
const titleCase = (s: string) => s.replace(/[._-]+/g, " ").replace(/^./, (c) => c.toUpperCase());

function groupByDomain(perms: { key: string; domain: string; description: string; scoped: boolean }[]) {
  const groups: Record<string, typeof perms> = {};
  for (const p of perms) (groups[p.domain] ??= []).push(p);
  return groups;
}

function RoleDialog({ role, creating, onClose }: { role: any | null; creating: boolean; onClose: () => void }) {
  const open = creating || !!role;
  const invalidate = useInvalidate();
  const can = useAuth((s) => s.can);
  const catalogue = useQuery({ queryKey: ["permissions"], enabled: open, queryFn: async () => (await api.get<any[]>("/permissions")).data });
  const [name, setName] = React.useState("");
  const [description, setDescription] = React.useState("");
  const [active, setActive] = React.useState(true);
  const [selected, setSelected] = React.useState<Set<string>>(new Set());
  const [errors, setErrors] = React.useState<Record<string, string>>({});
  const [error, setError] = React.useState<string | null>(null);
  const [confirm, setConfirm] = React.useState(false);
  const systemRole = !!role?.isSystem;
  // Custom roles can be edited at any time, also while assigned, as long as every permission in
  // them is one the signed-in administrator holds (the API enforces the same rule).
  const readOnly = systemRole || (!!role && !role.canEdit);

  React.useEffect(() => {
    if (open) {
      setName(role?.name ?? ""); setDescription(role?.description ?? ""); setActive((role?.status ?? "active") === "active");
      setSelected(new Set(role?.permissions ?? [])); setErrors({}); setError(null); setConfirm(false);
    }
  }, [open, role]);

  const before = new Set<string>(role?.permissions ?? []);
  const added = [...selected].filter((k) => !before.has(k));
  const removed = [...before].filter((k) => !selected.has(k));
  const statusChanged = !!role && active !== (role.status === "active");
  const users: number = role?.userCount ?? 0;
  const significant = !!role && users > 0 && (added.length > 0 || removed.length > 0 || statusChanged);

  const save = useMutation({
    mutationFn: () => {
      const body = { name, description, permissions: [...selected], status: active ? "active" : "inactive" };
      return role ? api.patch(`/roles/${role.id}`, body) : api.post("/roles", body);
    },
    onSuccess: () => { toast.success(role ? "Role updated. Changes apply to everyone who has it." : "Role created"); invalidate("/roles"); onClose(); },
    onError: (e) => { setConfirm(false); const f = fieldErrors(e); setErrors(f); setError(Object.keys(f).length ? null : errorMessage(e)); },
  });

  const toggleGroup = (perms: { key: string }[], on: boolean) =>
    setSelected((s) => {
      const n = new Set(s);
      for (const p of perms) if (can(p.key)) { if (on) n.add(p.key); else n.delete(p.key); }
      return n;
    });

  const groups = groupByDomain(catalogue.data ?? []);
  return (
    <Dialog open={open} onOpenChange={(o) => !o && onClose()}>
      <DialogContent wide>
        <DialogHeader>
          <DialogTitle>{creating ? "New custom role" : role?.name}</DialogTitle>
          <DialogDescription>
            {systemRole
              ? "System roles are maintained by the platform and cannot be edited."
              : readOnly
                ? "This role contains permissions you do not hold, so you can view it but not change it."
                : "Choose what this role can do. You can only grant permissions you hold yourself. Changes apply immediately to everyone who has the role."}
          </DialogDescription>
        </DialogHeader>
        <div className="grid gap-4 sm:grid-cols-2">
          <FieldShell id="role-name" label="Role name" required error={errors.name}>
            <Input id="role-name" value={name} disabled={readOnly} onChange={(e) => setName(e.target.value)} maxLength={80} />
          </FieldShell>
          {!systemRole && (
            <div className="flex items-end pb-1.5">
              <label className="flex items-center gap-2 text-sm font-medium">
                <input type="checkbox" className="size-4 accent-[var(--primary)]" disabled={readOnly} checked={active} onChange={(e) => setActive(e.target.checked)} />
                Role is active
              </label>
            </div>
          )}
          <div className="sm:col-span-2">
            <FieldShell id="role-desc" label="Description">
              <Textarea id="role-desc" value={description} disabled={readOnly} onChange={(e) => setDescription(e.target.value)} maxLength={300} />
            </FieldShell>
          </div>
        </div>
        {!active && !readOnly && (
          <p className="rounded-md border border-warning/40 bg-warning-subtle p-3 text-sm text-warning-text">
            An inactive role grants nothing. People keep the assignment and get the access back when the role is activated again.
          </p>
        )}
        {systemRole && role?.allowedScopeTypes && (
          <p className="text-sm text-muted-foreground">
            Assignable at: {role.allowedScopeTypes.map((s: string) => (s === "tenant" ? "whole institution" : s)).join(", ")}
          </p>
        )}
        <fieldset className="space-y-3">
          <legend className="text-sm font-semibold">Permissions ({selected.size} selected)</legend>
          {catalogue.error ? <ErrorState error={catalogue.error} /> : (
            <div className="grid gap-4 sm:grid-cols-2">
              {Object.entries(groups).map(([domain, perms]) => {
                const grantable = perms.filter((p) => can(p.key));
                const picked = perms.filter((p) => selected.has(p.key)).length;
                return (
                  <div key={domain} className="rounded-md border border-border p-3">
                    <div className="mb-2 flex items-center justify-between gap-2">
                      <h4 className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                        {titleCase(domain)} <span className="font-normal normal-case">({picked}/{perms.length})</span>
                      </h4>
                      {!readOnly && grantable.length > 0 && (
                        <span className="flex gap-1 text-xs">
                          <button type="button" className="rounded px-1.5 py-0.5 text-primary hover:bg-accent" onClick={() => toggleGroup(perms, true)}>Select all</button>
                          <button type="button" className="rounded px-1.5 py-0.5 text-muted-foreground hover:bg-accent" onClick={() => toggleGroup(perms, false)}>Deselect all</button>
                        </span>
                      )}
                    </div>
                    <ul className="space-y-1.5">
                      {perms.map((p) => {
                        const held = can(p.key);
                        return (
                          <li key={p.key}>
                            <label className="flex cursor-pointer items-start gap-2 text-sm">
                              <input
                                type="checkbox" className="mt-0.5 size-4 accent-[var(--primary)]" disabled={readOnly || (!held && !selected.has(p.key))}
                                checked={selected.has(p.key)}
                                onChange={(e) => setSelected((s) => { const n = new Set(s); if (e.target.checked) n.add(p.key); else n.delete(p.key); return n; })}
                              />
                              <span>
                                <span className="font-medium">{p.key}</span>
                                {p.scoped && <Badge variant="info" className="ml-1.5">scoped</Badge>}
                                {!held && !readOnly && <Badge variant="neutral" className="ml-1.5">you do not hold this</Badge>}
                                <span className="block text-xs text-muted-foreground">{p.description}</span>
                              </span>
                            </label>
                          </li>
                        );
                      })}
                    </ul>
                  </div>
                );
              })}
            </div>
          )}
        </fieldset>
        {errors.permissions && <p role="alert" className="text-sm text-danger-text">{errors.permissions}</p>}
        <InlineError message={error} />
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>{readOnly ? "Close" : "Cancel"}</Button>
          {!readOnly && (
            <Button loading={save.isPending} disabled={!name.trim()} onClick={() => (significant ? setConfirm(true) : save.mutate())}>
              {creating ? "Create role" : "Save changes"}
            </Button>
          )}
        </DialogFooter>
        <ConfirmDialog
          open={confirm} onOpenChange={setConfirm} title="Apply these changes now?"
          description={`${users} ${users === 1 ? "person has" : "people have"} this role and will be affected immediately.${added.length ? ` Permissions added: ${added.length}.` : ""}${removed.length ? ` Permissions removed: ${removed.length}.` : ""}${statusChanged ? (active ? " The role will be activated." : " The role will be deactivated, so it grants nothing until reactivated.") : ""} Their role assignments are kept.`}
          confirmLabel="Save changes" destructive={removed.length > 0 || (statusChanged && !active)}
          loading={save.isPending} onConfirm={() => save.mutate()}
        />
      </DialogContent>
    </Dialog>
  );
}

export function RolesPage() {
  const invalidate = useInvalidate();
  const roles = useQuery({ queryKey: ["/roles"], queryFn: async () => (await api.get<any[]>("/roles")).data });
  const [selected, setSelected] = React.useState<any | null>(null);
  const [creating, setCreating] = React.useState(false);
  const [remove, setRemove] = React.useState<any | null>(null);
  const [toggle, setToggle] = React.useState<any | null>(null);
  const del = useMutation({
    mutationFn: (id: string) => api.del(`/roles/${id}`),
    onSuccess: () => { toast.success("Role deleted"); invalidate("/roles"); setRemove(null); },
    onError: (e) => { toast.error(errorMessage(e)); setRemove(null); },
  });
  const setStatus = useMutation({
    mutationFn: (r: any) => api.patch(`/roles/${r.id}`, { status: r.status === "active" ? "inactive" : "active" }),
    onSuccess: () => { toast.success("Role updated"); invalidate("/roles"); setToggle(null); },
    onError: (e) => { toast.error(errorMessage(e)); setToggle(null); },
  });
  const custom = (roles.data ?? []).filter((r) => !r.isSystem);
  const system = (roles.data ?? []).filter((r) => r.isSystem);
  const newButton = <PermissionGate permission={P.ROLE_MANAGE}><Button onClick={() => setCreating(true)}><Plus /> New custom role</Button></PermissionGate>;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Roles & permissions"
        description="Create roles for your institution and choose their permissions. You can edit a role at any time, even after people have been given it."
        actions={newButton}
      />

      <section className="space-y-2" aria-labelledby="custom-roles">
        <h2 id="custom-roles" className="text-sm font-semibold">Custom roles</h2>
        <DataTable
          columns={[
            { id: "name", header: "Role", cell: (r: any) => <div><div className="font-medium">{r.name}</div><div className="max-w-md text-xs text-muted-foreground">{r.description}</div></div> },
            { id: "status", header: "Status", cell: (r: any) => <Badge variant={r.status === "active" ? "success" : "neutral"} dot>{r.status === "active" ? "Active" : "Inactive"}</Badge> },
            { id: "perms", header: "Permissions", cell: (r: any) => r.permissions.length },
            { id: "users", header: "People", cell: (r: any) => r.userCount },
            { id: "x", header: "", className: "w-40", cell: (r: any) => (
              <PermissionGate permission={P.ROLE_MANAGE}>
                <div className="flex justify-end gap-1" onClick={(e) => e.stopPropagation()}>
                  <Button variant="ghost" size="icon" aria-label={`${r.canEdit ? "Edit" : "View"} ${r.name}`} onClick={() => setSelected(r)}><Pencil /></Button>
                  {r.canEdit && <Button variant="ghost" size="icon" aria-label={`${r.status === "active" ? "Deactivate" : "Activate"} ${r.name}`} onClick={() => setToggle(r)}><Power /></Button>}
                  {r.canEdit && <Button variant="ghost" size="icon" aria-label={`Delete ${r.name}`} onClick={() => setRemove(r)}><Trash2 /></Button>}
                </div>
              </PermissionGate>
            ) },
          ]}
          rows={custom} rowKey={(r: any) => r.id} loading={roles.isFetching} error={roles.error} onRetry={() => roles.refetch()}
          total={custom.length} page={1} pageSize={Math.max(custom.length, 1)} onPageChange={() => {}}
          onRowClick={setSelected}
          emptyTitle="No custom roles created yet."
          emptyDescription="Create a role to give people a tailored set of permissions."
          emptyAction={newButton}
        />
      </section>

      <section className="space-y-2" aria-labelledby="system-roles">
        <h2 id="system-roles" className="text-sm font-semibold">Built-in administrator role</h2>
        <p className="text-xs text-muted-foreground">Required by the platform for the institution's first administrator. It cannot be edited. Everything else is a custom role you create above.</p>
        <DataTable
          columns={[
            { id: "name", header: "Role", cell: (r: any) => <div><div className="flex items-center gap-1.5 font-medium"><Lock className="size-3.5 text-muted-foreground" aria-label="System role" />{r.name}</div><div className="max-w-md text-xs text-muted-foreground">{r.description}</div></div> },
            { id: "scope", header: "Scope", cell: (r: any) => <span className="text-xs text-muted-foreground">{r.allowedScopeTypes.map((s: string) => (s === "tenant" ? "institution" : s)).join(", ")}</span> },
            { id: "perms", header: "Permissions", cell: (r: any) => r.permissions.length },
            { id: "users", header: "People", cell: (r: any) => r.userCount },
          ]}
          rows={system} rowKey={(r: any) => r.id} loading={roles.isFetching} error={roles.error} onRetry={() => roles.refetch()}
          total={system.length} page={1} pageSize={Math.max(system.length, 1)} onPageChange={() => {}}
          onRowClick={setSelected} emptyTitle="No built-in roles"
        />
      </section>

      <RoleDialog role={selected} creating={creating} onClose={() => { setSelected(null); setCreating(false); }} />
      <ConfirmDialog
        open={!!remove} onOpenChange={(o) => !o && setRemove(null)} destructive title={`Delete “${remove?.name}”?`}
        description="Only custom roles that nobody has can be deleted. Deactivate a role instead to keep it." confirmLabel="Delete" loading={del.isPending}
        onConfirm={() => remove && del.mutate(remove.id)}
      />
      <ConfirmDialog
        open={!!toggle} onOpenChange={(o) => !o && setToggle(null)} destructive={toggle?.status === "active"}
        title={`${toggle?.status === "active" ? "Deactivate" : "Activate"} “${toggle?.name}”?`}
        description={toggle?.status === "active"
          ? `${toggle?.userCount ?? 0} people have this role. They keep the assignment but get none of its permissions until it is activated again.`
          : "The role works again for everyone who has it."}
        confirmLabel={toggle?.status === "active" ? "Deactivate" : "Activate"} loading={setStatus.isPending}
        onConfirm={() => toggle && setStatus.mutate(toggle)}
      />
    </div>
  );
}
