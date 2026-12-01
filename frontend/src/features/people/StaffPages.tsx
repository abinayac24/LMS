import { useMutation, useQuery } from "@tanstack/react-query";
import { Trash2, UserCog, UsersRound } from "lucide-react";
import * as React from "react";
import { toast } from "sonner";
import { ConfirmDialog, PageHeader, PermissionGate, StatusBadge } from "@/components/app/Common";
import { DataTable } from "@/components/app/DataTable";
import { FormDialog, type FieldConfig } from "@/components/app/FormDialog";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { ErrorState } from "@/components/app/States";
import { Select } from "@/components/ui/form-controls";
import { FieldShell } from "@/components/app/Common";
import { AssignRoleDialog } from "@/features/people/AccessPages";
import { CredentialsDialog, useCredentials, useOptions } from "@/features/people/shared";
import { ResourcePage, useInvalidate, type ResourceConfig, type Row } from "@/features/resource/ResourcePage";
import { api, errorMessage } from "@/lib/api";
import { P } from "@/lib/permissions";
import { formatDateTime } from "@/lib/utils";

const strong = (v: React.ReactNode) => <span className="font-medium">{v}</span>;
const dash = (v: unknown) => (v ? (v as React.ReactNode) : <span className="text-muted-foreground">—</span>);
const person = (r: Row) => (
  <div>
    <div className="font-medium">{r.fullName}</div>
    <div className="text-xs text-muted-foreground">{r.email}</div>
  </div>
);

/* ------------------------------------------------------------ staff users */
export function UsersPage() {
  const cred = useCredentials();
  const [roleUser, setRoleUser] = React.useState<Row | null>(null);
  const config: ResourceConfig = {
    title: "Staff users", singular: "user", endpoint: "/users", defaultSort: "fullName",
    exportable: true, emptyTitle: "No staff users added yet.", emptyDescription: "Create staff accounts for administrators, officers and other non-teaching staff.",
    description: "Staff accounts (administrators, faculty, trainers and officers). Students are managed under Students.",
    readPermission: P.USER_READ, managePermission: P.USER_MANAGE,
    statusOptions: [{ value: "active", label: "Active" }, { value: "suspended", label: "Deactivated" }],
    inactiveStatuses: ["suspended", "removed"],
    filters: [{ name: "roleKey", label: "Role", optionsFrom: { endpoint: "/roles", label: (r) => r.name } }],
    columns: [
      { id: "person", header: "Name", sortKey: "fullName", cell: person },
      { id: "dept", header: "Department / title", cell: (r) => dash([r.designation, r.departmentName].filter(Boolean).join(" · ")) },
      {
        id: "roles", header: "Roles",
        cell: (r) => (
          <div className="flex flex-wrap gap-1">
            {(r.roles as any[]).filter((a) => a.roleKey !== "staff").map((a) => (
              <Badge key={a.id} variant="primary">{a.roleName}{a.scopeName ? ` · ${a.scopeName}` : ""}</Badge>
            ))}
            {(r.roles as any[]).filter((a) => a.roleKey !== "staff").length === 0 && <span className="text-muted-foreground">Baseline access</span>}
          </div>
        ),
      },
      { id: "login", header: "Last sign-in", sortKey: "lastLoginAt", cell: (r) => formatDateTime(r.lastLoginAt) },
      { id: "status", header: "Status", sortKey: "status", cell: (r) => <StatusBadge status={r.status === "suspended" ? "inactive" : r.status} /> },
    ],
    fields: [
      { name: "email", label: "Email", type: "email", required: true, createOnly: true },
      { name: "fullName", label: "Full name", required: true, maxLength: 120 },
      { name: "phone", label: "Phone", maxLength: 40 },
      { name: "employeeNo", label: "Employee number", maxLength: 40 },
      { name: "designation", label: "Designation", maxLength: 160 },
      { name: "departmentId", label: "Department", type: "select", optionsFrom: { endpoint: "/departments", label: (r) => `${r.name} (${r.code})` } },
      { name: "password", label: "Initial password", type: "password", createOnly: true, hint: "Leave empty to generate a secure temporary password." },
    ],
    onCreated: cred.show,
    rowActions: [{ label: "Manage roles", icon: <UserCog />, permission: P.ROLE_MANAGE, run: (r) => setRoleUser(r) }],
  };
  return (
    <>
      <ResourcePage config={config} />
      <CredentialsDialog credentials={cred.credentials} onClose={cred.close} />
      <AssignRoleDialog user={roleUser} onClose={() => setRoleUser(null)} />
    </>
  );
}

/* ---------------------------------------------------------------- faculty */
function FacultyAssignments({ faculty, onClose }: { faculty: Row | null; onClose: () => void }) {
  const invalidate = useInvalidate();
  const [adding, setAdding] = React.useState(false);
  const [remove, setRemove] = React.useState<any | null>(null);
  const path = `/faculty/${faculty?.id}/assignments`;
  const q = useQuery({ queryKey: [path], enabled: !!faculty, queryFn: async () => (await api.get<any[]>(path)).data });
  const add = useMutation({
    mutationFn: (payload: Record<string, any>) => api.post(path, payload),
    onSuccess: () => { q.refetch(); invalidate("/faculty"); toast.success("Teaching assignment added"); },
  });
  const del = useMutation({
    mutationFn: (id: string) => api.del(`/faculty-assignments/${id}`),
    onSuccess: () => { q.refetch(); invalidate("/faculty"); toast.success("Assignment removed"); setRemove(null); },
    onError: (e) => { toast.error(errorMessage(e)); setRemove(null); },
  });
  const fields: FieldConfig[] = [
    { name: "sectionId", label: "Section", type: "select", required: true, optionsFrom: { endpoint: "/sections", label: (r) => `${r.programName} · ${r.batchName} · ${r.name}` } },
    { name: "subjectLabel", label: "Subject / course", maxLength: 120, hint: "Free text for now; linked to courses in the learning module." },
    { name: "assignmentRole", label: "Role", type: "select", required: true, options: [{ value: "instructor", label: "Instructor" }, { value: "assistant", label: "Assistant" }] },
  ];
  return (
    <Dialog open={!!faculty} onOpenChange={(o) => !o && onClose()}>
      <DialogContent wide>
        <DialogHeader>
          <DialogTitle>Teaching assignments · {faculty?.fullName}</DialogTitle>
          <DialogDescription>
            Faculty can only see the sections and students they are assigned to. Each assignment grants access to exactly that section.
          </DialogDescription>
        </DialogHeader>
        <div className="flex justify-end">
          <PermissionGate permission={P.FACULTY_MANAGE}>
            <Button size="sm" onClick={() => setAdding(true)}>Assign to a section</Button>
          </PermissionGate>
        </div>
        {q.error ? <ErrorState error={q.error} onRetry={() => q.refetch()} /> : (
          <DataTable
            columns={[
              { id: "program", header: "Program", cell: (r: any) => r.programName },
              { id: "batch", header: "Batch", cell: (r: any) => r.batchName },
              { id: "section", header: "Section", cell: (r: any) => strong(r.sectionName) },
              { id: "subject", header: "Subject", cell: (r: any) => dash(r.subjectLabel) },
              { id: "role", header: "Role", cell: (r: any) => <span className="capitalize">{r.assignmentRole}</span> },
              { id: "x", header: "", className: "w-12", cell: (r: any) => (
                <PermissionGate permission={P.FACULTY_MANAGE}>
                  <Button variant="ghost" size="icon" aria-label="Remove assignment" onClick={() => setRemove(r)}><Trash2 /></Button>
                </PermissionGate>
              ) },
            ]}
            rows={q.data ?? []} rowKey={(r: any) => r.id} loading={q.isLoading}
            total={q.data?.length ?? 0} page={1} pageSize={Math.max(q.data?.length ?? 1, 1)} onPageChange={() => {}}
            emptyTitle="No assignments yet" emptyDescription="Assign this faculty member to a section to give them access."
          />
        )}
        <FormDialog open={adding} onOpenChange={setAdding} title="Assign to a section" fields={fields} submitLabel="Assign" onSubmit={(p) => add.mutateAsync(p)} />
        <ConfirmDialog
          open={!!remove} onOpenChange={(o) => !o && setRemove(null)} destructive title="Remove this assignment?"
          description="The faculty member loses access to this section and its students immediately."
          confirmLabel="Remove" loading={del.isPending} onConfirm={() => remove && del.mutate(remove.id)}
        />
      </DialogContent>
    </Dialog>
  );
}

export function FacultyPage() {
  const cred = useCredentials();
  const [assign, setAssign] = React.useState<Row | null>(null);
  const config: ResourceConfig = {
    title: "Faculty", singular: "faculty member", endpoint: "/faculty", defaultSort: "fullName",
    exportable: true, emptyTitle: "No faculty added yet.", emptyDescription: "Add faculty members, then assign them to sections.",
    description: "Teaching staff, their departments and section assignments.",
    readPermission: P.FACULTY_READ, managePermission: P.FACULTY_MANAGE,
    filters: [{ name: "departmentId", label: "Department", optionsFrom: { endpoint: "/departments", label: (r) => r.name } }],
    columns: [
      { id: "person", header: "Name", sortKey: "fullName", cell: person },
      { id: "emp", header: "Employee no.", sortKey: "employeeNo", cell: (r) => r.employeeNo },
      { id: "dept", header: "Department", sortKey: "departmentName", cell: (r) => <div>{r.departmentName}<div className="text-xs text-muted-foreground">{r.campusName}</div></div> },
      { id: "title", header: "Designation", cell: (r) => dash(r.designation) },
      { id: "assign", header: "Sections", cell: (r) => r.assignmentCount },
      { id: "status", header: "Status", sortKey: "status", cell: (r) => <StatusBadge status={r.status} /> },
    ],
    fields: [
      { name: "email", label: "Email", type: "email", required: true, createOnly: true },
      { name: "fullName", label: "Full name", required: true, maxLength: 120 },
      { name: "employeeNo", label: "Employee number", required: true, createOnly: true, maxLength: 40 },
      { name: "departmentId", label: "Department", type: "select", required: true, createOnly: true, optionsFrom: { endpoint: "/departments", label: (r) => `${r.name} (${r.code})` } },
      { name: "phone", label: "Phone", maxLength: 40 },
      { name: "designation", label: "Designation", maxLength: 160 },
      { name: "qualifications", label: "Qualifications", maxLength: 300 },
      { name: "password", label: "Initial password", type: "password", createOnly: true, hint: "Leave empty to generate a secure temporary password." },
    ],
    onCreated: cred.show,
    rowActions: [{ label: "Teaching assignments", icon: <UsersRound />, permission: P.FACULTY_READ, run: (r) => setAssign(r) }],
    onRowClick: (r) => setAssign(r),
  };
  return (
    <>
      <ResourcePage config={config} />
      <CredentialsDialog credentials={cred.credentials} onClose={cred.close} />
      <FacultyAssignments faculty={assign} onClose={() => setAssign(null)} />
    </>
  );
}

/* --------------------------------------------------------------- trainers */
function TrainerAssignments({ trainer, onClose }: { trainer: Row | null; onClose: () => void }) {
  const invalidate = useInvalidate();
  const [adding, setAdding] = React.useState(false);
  const [remove, setRemove] = React.useState<any | null>(null);
  const path = `/trainers/${trainer?.id}/assignments`;
  const q = useQuery({ queryKey: [path], enabled: !!trainer, queryFn: async () => (await api.get<any[]>(path)).data });
  const add = useMutation({
    mutationFn: (payload: Record<string, any>) => {
      const { target, ...rest } = payload;
      const [kind, id] = String(target).split(":");
      return api.post(path, { ...rest, [kind === "batch" ? "batchId" : "sectionId"]: id });
    },
    onSuccess: () => { q.refetch(); invalidate("/trainers"); toast.success("Training assignment added"); },
  });
  const del = useMutation({
    mutationFn: (id: string) => api.del(`/trainer-assignments/${id}`),
    onSuccess: () => { q.refetch(); invalidate("/trainers"); toast.success("Assignment removed"); setRemove(null); },
    onError: (e) => { toast.error(errorMessage(e)); setRemove(null); },
  });
  const batches = useOptions("/batches", (r) => `Batch · ${r.programName} · ${r.name}`, { status: "active" }, !!trainer && adding);
  const sections = useOptions("/sections", (r) => `Section · ${r.programName} · ${r.batchName} · ${r.name}`, { status: "active" }, !!trainer && adding);
  const fields: FieldConfig[] = [
    {
      name: "target", label: "Batch or section", type: "select", required: true,
      options: [...batches.options.map((o) => ({ value: `batch:${o.value}`, label: o.label })), ...sections.options.map((o) => ({ value: `section:${o.value}`, label: o.label }))],
    },
    { name: "focusLabel", label: "Training focus", maxLength: 120, placeholder: "e.g. Quantitative aptitude" },
  ];
  return (
    <Dialog open={!!trainer} onOpenChange={(o) => !o && onClose()}>
      <DialogContent wide>
        <DialogHeader>
          <DialogTitle>Training assignments · {trainer?.fullName}</DialogTitle>
          <DialogDescription>Trainers only reach the batches and sections they are assigned to.</DialogDescription>
        </DialogHeader>
        <div className="flex justify-end">
          <PermissionGate permission={P.TRAINER_MANAGE}>
            <Button size="sm" onClick={() => setAdding(true)}>Assign</Button>
          </PermissionGate>
        </div>
        {q.error ? <ErrorState error={q.error} onRetry={() => q.refetch()} /> : (
          <DataTable
            columns={[
              { id: "target", header: "Assigned to", cell: (r: any) => strong(r.sectionName ? `${r.programName} · ${r.batchName} · Section ${r.sectionName}` : `${r.programName} · Batch ${r.batchName}`) },
              { id: "focus", header: "Focus", cell: (r: any) => dash(r.focusLabel) },
              { id: "x", header: "", className: "w-12", cell: (r: any) => (
                <PermissionGate permission={P.TRAINER_MANAGE}>
                  <Button variant="ghost" size="icon" aria-label="Remove assignment" onClick={() => setRemove(r)}><Trash2 /></Button>
                </PermissionGate>
              ) },
            ]}
            rows={q.data ?? []} rowKey={(r: any) => r.id} loading={q.isLoading}
            total={q.data?.length ?? 0} page={1} pageSize={Math.max(q.data?.length ?? 1, 1)} onPageChange={() => {}}
            emptyTitle="No assignments yet" emptyDescription="Assign this trainer to a batch or section."
          />
        )}
        <FormDialog open={adding} onOpenChange={setAdding} title="Assign trainer" fields={fields} submitLabel="Assign" onSubmit={(p) => add.mutateAsync(p)} />
        <ConfirmDialog
          open={!!remove} onOpenChange={(o) => !o && setRemove(null)} destructive title="Remove this assignment?"
          description="The trainer loses access to this batch/section immediately."
          confirmLabel="Remove" loading={del.isPending} onConfirm={() => remove && del.mutate(remove.id)}
        />
      </DialogContent>
    </Dialog>
  );
}

export function TrainersPage() {
  const cred = useCredentials();
  const [assign, setAssign] = React.useState<Row | null>(null);
  const config: ResourceConfig = {
    title: "Trainers", singular: "trainer", endpoint: "/trainers", defaultSort: "fullName",
    exportable: true, emptyTitle: "No trainers added yet.", emptyDescription: "Add internal or external trainers, then assign them to batches or sections.",
    description: "Aptitude, technical and communication trainers (internal or external).",
    readPermission: P.TRAINER_READ, managePermission: P.TRAINER_MANAGE,
    filters: [{ name: "trainerType", label: "Type", options: [{ value: "internal", label: "Internal" }, { value: "external", label: "External" }] }],
    columns: [
      { id: "person", header: "Name", sortKey: "fullName", cell: person },
      { id: "emp", header: "Employee no.", sortKey: "employeeNo", cell: (r) => r.employeeNo },
      { id: "spec", header: "Specialization", cell: (r) => dash(r.specialization) },
      { id: "type", header: "Type", sortKey: "trainerType", cell: (r) => <Badge variant={r.trainerType === "internal" ? "primary" : "info"} className="capitalize">{r.trainerType}</Badge> },
      { id: "assign", header: "Assignments", cell: (r) => r.assignmentCount },
      { id: "status", header: "Status", sortKey: "status", cell: (r) => <StatusBadge status={r.status} /> },
    ],
    fields: [
      { name: "email", label: "Email", type: "email", required: true, createOnly: true },
      { name: "fullName", label: "Full name", required: true, maxLength: 120 },
      { name: "employeeNo", label: "Employee number", required: true, createOnly: true, maxLength: 40 },
      { name: "phone", label: "Phone", maxLength: 40 },
      { name: "specialization", label: "Specialization", maxLength: 160, placeholder: "Aptitude, Programming, Communication…" },
      { name: "trainerType", label: "Type", type: "select", required: true, options: [{ value: "internal", label: "Internal" }, { value: "external", label: "External" }] },
      { name: "password", label: "Initial password", type: "password", createOnly: true, hint: "Leave empty to generate a secure temporary password." },
    ],
    onCreated: cred.show,
    rowActions: [{ label: "Training assignments", icon: <UsersRound />, permission: P.TRAINER_READ, run: (r) => setAssign(r) }],
    onRowClick: (r) => setAssign(r),
  };
  return (
    <>
      <ResourcePage config={config} />
      <CredentialsDialog credentials={cred.credentials} onClose={cred.close} />
      <TrainerAssignments trainer={assign} onClose={() => setAssign(null)} />
    </>
  );
}

/* ----------------------------- placement officers & department heads (roles) */
function AppointPage({
  title, description, endpoint, managePermission, withDepartment, singular, removeBy,
}: {
  title: string; description: string; endpoint: string; readPermission: string; managePermission: string;
  withDepartment: boolean; singular: string; removeBy: "userId" | "id";
}) {
  const invalidate = useInvalidate();
  const q = useQuery({ queryKey: [endpoint], queryFn: async () => (await api.get<any[]>(endpoint)).data });
  const [open, setOpen] = React.useState(false);
  const [remove, setRemove] = React.useState<any | null>(null);
  const [userId, setUserId] = React.useState("");
  const [departmentId, setDepartmentId] = React.useState("");
  const [error, setError] = React.useState<string | null>(null);
  const users = useOptions("/users", (r) => `${r.fullName} <${r.email}>`, { status: "active" }, open);
  const departments = useOptions("/departments", (r) => `${r.name} (${r.code})`, { status: "active" }, open && withDepartment);

  const appoint = useMutation({
    mutationFn: () => api.post(endpoint, withDepartment ? { userId, departmentId } : { userId }),
    onSuccess: () => { q.refetch(); invalidate("/users"); toast.success(`${singular} appointed`); setOpen(false); setUserId(""); setDepartmentId(""); },
    onError: (e) => setError(errorMessage(e)),
  });
  const del = useMutation({
    mutationFn: (row: any) => api.del(`${endpoint}/${row[removeBy]}`),
    onSuccess: () => { q.refetch(); invalidate("/users"); toast.success(`${singular} removed`); setRemove(null); },
    onError: (e) => { toast.error(errorMessage(e)); setRemove(null); },
  });

  return (
    <div className="space-y-5">
      <PageHeader
        title={title} description={description}
        actions={<PermissionGate permission={managePermission}><Button onClick={() => { setError(null); setOpen(true); }}>Appoint {singular.toLowerCase()}</Button></PermissionGate>}
      />
      {q.error ? <ErrorState error={q.error} onRetry={() => q.refetch()} /> : (
        <DataTable
          columns={[
            { id: "person", header: "Name", cell: (r: any) => <div><div className="font-medium">{r.userName}</div><div className="text-xs text-muted-foreground">{r.userEmail}</div></div> },
            ...(withDepartment ? [{ id: "dept", header: "Department", cell: (r: any) => dash(r.scopeName) }] : []),
            { id: "since", header: "Since", cell: (r: any) => formatDateTime(r.validFrom) },
            { id: "x", header: "", className: "w-12", cell: (r: any) => (
              <PermissionGate permission={managePermission}>
                <Button variant="ghost" size="icon" aria-label={`Remove ${r.userName}`} onClick={() => setRemove(r)}><Trash2 /></Button>
              </PermissionGate>
            ) },
          ]}
          rows={q.data ?? []} rowKey={(r: any) => r.id} loading={q.isLoading}
          total={q.data?.length ?? 0} page={1} pageSize={Math.max(q.data?.length ?? 1, 1)} onPageChange={() => {}}
          emptyTitle={`No ${title.toLowerCase()} appointed yet.`} emptyDescription={`Appoint an existing staff user as ${singular.toLowerCase()}.`}
        />
      )}
      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Appoint {singular.toLowerCase()}</DialogTitle>
            <DialogDescription>Choose an active staff user{withDepartment ? " and the department they will lead" : ""}. Create the user first under Staff users if needed.</DialogDescription>
          </DialogHeader>
          <div className="grid gap-4">
            <FieldShell id="appoint-user" label="Staff user" required>
              <Select id="appoint-user" value={userId} onChange={(e) => setUserId(e.target.value)}>
                <option value="">{users.loading ? "Loading…" : "Select…"}</option>
                {users.options.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
              </Select>
            </FieldShell>
            {withDepartment && (
              <FieldShell id="appoint-dept" label="Department" required>
                <Select id="appoint-dept" value={departmentId} onChange={(e) => setDepartmentId(e.target.value)}>
                  <option value="">{departments.loading ? "Loading…" : "Select…"}</option>
                  {departments.options.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
                </Select>
              </FieldShell>
            )}
            {error && <p role="alert" className="rounded-md bg-danger-subtle px-3 py-2 text-sm text-danger-text">{error}</p>}
            <div className="flex justify-end gap-2">
              <Button variant="outline" onClick={() => setOpen(false)}>Cancel</Button>
              <Button loading={appoint.isPending} disabled={!userId || (withDepartment && !departmentId)} onClick={() => { setError(null); appoint.mutate(); }}>Appoint</Button>
            </div>
          </div>
        </DialogContent>
      </Dialog>
      <ConfirmDialog
        open={!!remove} onOpenChange={(o) => !o && setRemove(null)} destructive title={`Remove ${singular.toLowerCase()}?`}
        description={`${remove?.userName ?? "This person"} will lose the access this role gave them.`}
        confirmLabel="Remove" loading={del.isPending} onConfirm={() => remove && del.mutate(remove)}
      />
    </div>
  );
}

export const OfficersPage = () => (
  <AppointPage
    title="Placement officers" singular="Placement officer" endpoint="/placement-officers"
    description="Staff who run placement operations for the whole institution."
    readPermission={P.OFFICER_READ} managePermission={P.OFFICER_MANAGE} withDepartment={false} removeBy="userId"
  />
);
export const HeadsPage = () => (
  <AppointPage
    title="Department heads" singular="Department head" endpoint="/department-heads"
    description="Each head oversees one department and can only act inside it."
    readPermission={P.HEAD_READ} managePermission={P.HEAD_MANAGE} withDepartment removeBy="id"
  />
);
