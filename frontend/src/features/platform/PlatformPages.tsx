import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Building, CheckCircle2, MailCheck, PauseCircle, Plus, ShieldCheck, Users } from "lucide-react";
import * as React from "react";
import { Link, Navigate, useNavigate, useParams } from "react-router-dom";
import { toast } from "sonner";
import { actionLabel } from "@/components/app/AuditHistory";
import { Breadcrumbs, ConfirmDialog, FieldShell, PageHeader, SearchBox, StatusBadge } from "@/components/app/Common";
import { DataTable, type DataColumn, type SortState } from "@/components/app/DataTable";
import { FormDialog, type FieldConfig } from "@/components/app/FormDialog";
import { ErrorState, InlineError } from "@/components/app/States";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Select } from "@/components/ui/form-controls";
import { Skeleton } from "@/components/ui/skeleton";
import { ApiError, errorMessage } from "@/lib/api";
import { platformApi } from "@/lib/platformApi";
import { formatDate, formatDateTime } from "@/lib/utils";
import { usePlatform } from "@/stores/platformStore";

/* ------------------------------------------------------------------ guard + login */
export function PlatformGuard({ children }: { children: React.ReactNode }) {
  const status = usePlatform((s) => s.status);
  if (status !== "authenticated") return <Navigate to="/platform/login" replace />;
  return <>{children}</>;
}

export function PlatformLoginPage() {
  const status = usePlatform((s) => s.status);
  const login = usePlatform((s) => s.login);
  const navigate = useNavigate();
  const [email, setEmail] = React.useState("");
  const [password, setPassword] = React.useState("");
  const [error, setError] = React.useState<string | null>(null);
  const [busy, setBusy] = React.useState(false);
  if (status === "authenticated") return <Navigate to="/platform" replace />;

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      await login(email, password);
      navigate("/platform", { replace: true });
    } catch (err) {
      setError(err instanceof ApiError && err.status === 401 ? "Incorrect email or password." : errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <main className="flex min-h-screen items-center justify-center bg-background px-4 py-10">
      <div className="w-full max-w-md space-y-6">
        <div className="flex flex-col items-center gap-3 text-center">
          <span className="flex size-12 items-center justify-center rounded-xl bg-primary text-primary-foreground shadow-sm">
            <ShieldCheck className="size-6" aria-hidden />
          </span>
          <div>
            <h1 className="text-2xl font-semibold tracking-tight">Platform administration</h1>
            <p className="text-sm text-muted-foreground">AgnoHire LMS — for platform operators only</p>
          </div>
        </div>
        <Card>
          <CardHeader>
            <CardTitle>Sign in</CardTitle>
            <CardDescription>Institution administrators sign in on their own institution's page.</CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={submit} className="space-y-4">
              <FieldShell id="pf-email" label="Email">
                <Input id="pf-email" type="email" autoComplete="username" autoFocus required value={email} onChange={(e) => setEmail(e.target.value)} />
              </FieldShell>
              <FieldShell id="pf-password" label="Password">
                <Input id="pf-password" type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} />
              </FieldShell>
              <InlineError message={error} />
              <Button type="submit" className="w-full" loading={busy}>Sign in</Button>
            </form>
          </CardContent>
        </Card>
      </div>
    </main>
  );
}

/* ---------------------------------------------------------------------- dashboard */
interface Summary { id: string; name: string; slug: string; institutionType: string; status: string; createdAt: string }
interface Dashboard {
  totalInstitutions: number; activeInstitutions: number; inactiveInstitutions: number; totalUsers: number;
  recentInstitutions: Summary[];
}

function Stat({ label, value, icon: Icon, loading }: { label: string; value?: number; icon: React.ElementType; loading: boolean }) {
  return (
    <Card>
      <CardContent className="flex items-center gap-4 p-5">
        <span className="flex size-10 items-center justify-center rounded-lg bg-accent text-accent-foreground"><Icon className="size-5" aria-hidden /></span>
        <div>
          <p className="text-sm text-muted-foreground">{label}</p>
          {loading ? <Skeleton className="mt-1 h-7 w-16" /> : <p className="text-2xl font-semibold tabular-nums">{value ?? 0}</p>}
        </div>
      </CardContent>
    </Card>
  );
}

export function PlatformDashboard() {
  const q = useQuery({ queryKey: ["platform", "dashboard"], queryFn: async () => (await platformApi.get<Dashboard>("/dashboard")).data });
  return (
    <div className="space-y-6">
      <PageHeader
        title="Platform overview"
        description="All institutions on the platform. Figures are read from the database."
      />
      {q.error ? <ErrorState error={q.error} onRetry={() => q.refetch()} /> : (
        <>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <Stat label="Total institutions" value={q.data?.totalInstitutions} icon={Building} loading={q.isLoading} />
            <Stat label="Active institutions" value={q.data?.activeInstitutions} icon={CheckCircle2} loading={q.isLoading} />
            <Stat label="Inactive institutions" value={q.data?.inactiveInstitutions} icon={PauseCircle} loading={q.isLoading} />
            <Stat label="Registered users (active)" value={q.data?.totalUsers} icon={Users} loading={q.isLoading} />
          </div>
          <Card>
            <CardHeader>
              <CardTitle>Recently created institutions</CardTitle>
              <CardDescription>The five newest.</CardDescription>
            </CardHeader>
            <CardContent>
              {q.isLoading ? <Skeleton className="h-24 w-full" /> : (q.data?.recentInstitutions.length ?? 0) === 0 ? (
                <p className="text-sm text-muted-foreground">No institutions yet.</p>
              ) : (
                <ul className="divide-y divide-border">
                  {q.data!.recentInstitutions.map((i) => (
                    <li key={i.id} className="flex items-center justify-between gap-3 py-2.5">
                      <div className="min-w-0">
                        <Link to={`/platform/institutions/${i.id}`} className="font-medium hover:underline">{i.name}</Link>
                        <p className="text-xs text-muted-foreground">{i.slug} · created {formatDate(i.createdAt)}</p>
                      </div>
                      <StatusBadge status={i.status} />
                    </li>
                  ))}
                </ul>
              )}
            </CardContent>
          </Card>
        </>
      )}
    </div>
  );
}

/* -------------------------------------------------------------------- institutions */
const TYPES = [
  { value: "university", label: "University" },
  { value: "college", label: "College" },
  { value: "institute", label: "Institute" },
  { value: "school", label: "School" },
  { value: "other", label: "Other" },
];
const typeLabel = (v: string) => TYPES.find((t) => t.value === v)?.label ?? v;

const createFields: FieldConfig[] = [
  { name: "name", label: "Institution name", required: true, maxLength: 160 },
  { name: "code", label: "Institution code", required: true, maxLength: 32, hint: "3-32 letters, digits or hyphens. Becomes the institution's web address and cannot be changed." },
  { name: "institutionType", label: "Institution type", type: "select", required: true, options: TYPES },
  { name: "contactEmail", label: "Contact email", type: "email", required: true },
  { name: "contactPhone", label: "Contact number", maxLength: 40 },
  { name: "address", label: "Address", type: "textarea", maxLength: 300 },
  { name: "adminName", label: "Institution Admin name", required: true, maxLength: 120 },
  { name: "adminEmail", label: "Institution Admin email", type: "email", required: true, hint: "An invitation to set a password is sent here." },
];
const editFields: FieldConfig[] = [
  { name: "name", label: "Institution name", required: true, maxLength: 160 },
  { name: "institutionType", label: "Institution type", type: "select", required: true, options: TYPES },
  { name: "contactEmail", label: "Contact email", type: "email", required: true },
  { name: "contactPhone", label: "Contact number", maxLength: 40 },
  { name: "address", label: "Address", type: "textarea", maxLength: 300 },
];

export function InstitutionsPage() {
  const navigate = useNavigate();
  const client = useQueryClient();
  const [q, setQ] = React.useState("");
  const [status, setStatus] = React.useState("");
  const [type, setType] = React.useState("");
  const [page, setPage] = React.useState(1);
  const [sort, setSort] = React.useState<SortState | null>(null);
  const [creating, setCreating] = React.useState(() => new URLSearchParams(window.location.search).get("new") === "1");

  const params = { q, status, type, page, pageSize: 20, sort: sort ? `${sort.desc ? "-" : ""}${sort.key}` : undefined };
  const list = useQuery({
    queryKey: ["platform", "institutions", params],
    queryFn: async () => platformApi.get<Summary[]>("/institutions", params),
    placeholderData: (prev) => prev,
  });

  const columns: DataColumn<Summary>[] = [
    { id: "name", header: "Institution", sortKey: "name", cell: (r) => <Link to={`/platform/institutions/${r.id}`} className="font-medium hover:underline">{r.name}</Link> },
    { id: "slug", header: "Code", sortKey: "slug", cell: (r) => <code className="text-xs">{r.slug}</code> },
    { id: "type", header: "Type", cell: (r) => typeLabel(r.institutionType) },
    { id: "status", header: "Status", sortKey: "status", cell: (r) => <StatusBadge status={r.status} /> },
    { id: "created", header: "Created", sortKey: "createdAt", cell: (r) => formatDate(r.createdAt) },
  ];

  const create = async (payload: Record<string, any>) => {
    const { data } = await platformApi.post<{ institution: { id: string; admins: { email: string }[] }; invitationEmailSent: boolean }>("/institutions", payload);
    client.invalidateQueries({ queryKey: ["platform"] });
    if (data.invitationEmailSent) toast.success(`Institution created. Invitation sent to ${payload.adminEmail}.`);
    else toast.warning("Institution created, but the invitation email could not be sent. Open the institution and resend it.");
    navigate(`/platform/institutions/${data.institution.id}`);
  };

  const filtered = !!(q || status || type);
  return (
    <div className="space-y-5">
      <PageHeader
        title="Institutions"
        description="Every institution on the platform. Each is fully isolated from the others."
        actions={<Button onClick={() => setCreating(true)}><Plus /> New institution</Button>}
      />
      <div className="flex flex-col gap-2 sm:flex-row sm:flex-wrap sm:items-center">
        <SearchBox value={q} placeholder="Search name or code…" onChange={(v) => { setQ(v); setPage(1); }} />
        <Select aria-label="Status" value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }} className="w-full sm:w-40">
          <option value="">Status: all</option>
          <option value="active">Active</option>
          <option value="inactive">Inactive</option>
        </Select>
        <Select aria-label="Type" value={type} onChange={(e) => { setType(e.target.value); setPage(1); }} className="w-full sm:w-40">
          <option value="">Type: all</option>
          {TYPES.map((t) => <option key={t.value} value={t.value}>{t.label}</option>)}
        </Select>
      </div>
      <DataTable
        columns={columns}
        rows={list.data?.data ?? []}
        rowKey={(r) => r.id}
        loading={list.isFetching}
        error={list.error}
        onRetry={() => list.refetch()}
        total={list.data?.meta.total ?? 0}
        page={page}
        pageSize={20}
        onPageChange={setPage}
        sort={sort}
        onSortChange={(s) => { setSort(s); setPage(1); }}
        emptyTitle={filtered ? "No institutions match your filters" : "No institutions yet"}
        emptyDescription={filtered ? "Try clearing the search or filters." : "Create the first institution to onboard its administrator."}
        onRowClick={(r) => navigate(`/platform/institutions/${r.id}`)}
      />
      <FormDialog
        open={creating}
        onOpenChange={setCreating}
        title="New institution"
        description="Creates the institution, its roles and its first Institution Admin, and emails that person an invitation."
        fields={createFields}
        submitLabel="Create institution"
        onSubmit={create}
        wide
      />
    </div>
  );
}

/* ----------------------------------------------------------------- institution detail */
interface AdminRow { userId: string; fullName: string; email: string; state: string; invitationExpiresAt?: string | null }
interface Detail extends Summary {
  institutionCode?: string | null; contactEmail?: string | null; contactPhone?: string | null; address?: string | null;
  timezone: string; memberCount: number; admins: AdminRow[];
}

const ADMIN_STATE: Record<string, { label: string; variant: "success" | "warning" | "danger" | "neutral" }> = {
  active: { label: "Active", variant: "success" },
  invited: { label: "Invitation pending", variant: "warning" },
  invitation_expired: { label: "Invitation expired", variant: "danger" },
  suspended: { label: "Suspended", variant: "neutral" },
};

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div>
      <dt className="text-xs font-medium uppercase tracking-wide text-muted-foreground">{label}</dt>
      <dd className="mt-0.5 text-sm">{children || <span className="text-muted-foreground">—</span>}</dd>
    </div>
  );
}

export function InstitutionDetailPage() {
  const { id } = useParams();
  const client = useQueryClient();
  const [editing, setEditing] = React.useState(false);
  const [toggle, setToggle] = React.useState<"activate" | "deactivate" | null>(null);
  const [error, setError] = React.useState<string | null>(null);
  const key = ["platform", "institution", id];
  const q = useQuery({ queryKey: key, queryFn: async () => (await platformApi.get<Detail>(`/institutions/${id}`)).data });
  const refresh = (d: Detail) => {
    client.setQueryData(key, d);
    client.invalidateQueries({ queryKey: ["platform", "institutions"] });
    client.invalidateQueries({ queryKey: ["platform", "dashboard"] });
  };

  const status = useMutation({
    mutationFn: async (action: "activate" | "deactivate") => (await platformApi.post<Detail>(`/institutions/${id}/${action}`)).data,
    onSuccess: (d, action) => { refresh(d); setToggle(null); setError(null); toast.success(action === "activate" ? "Institution activated" : "Institution deactivated"); },
    onError: (e) => { setError(errorMessage(e)); setToggle(null); },
  });
  const resend = useMutation({
    mutationFn: async (userId: string) => (await platformApi.post<{ invitationEmailSent: boolean }>(`/institutions/${id}/admins/${userId}/invitation`)).data,
    onSuccess: (d) => {
      client.invalidateQueries({ queryKey: key });
      client.invalidateQueries({ queryKey: ["platform", "audit"] });
      if (d.invitationEmailSent) toast.success("A new invitation was sent");
      else toast.warning("The invitation was created but the email could not be sent");
    },
    onError: (e) => toast.error(errorMessage(e)),
  });

  if (q.error) return <ErrorState error={q.error} onRetry={() => q.refetch()} />;
  const d = q.data;
  const inactive = d ? d.status !== "active" : false;

  return (
    <div className="space-y-6">
      <Breadcrumbs items={[{ label: "Institutions", to: "/platform/institutions" }, { label: d?.name ?? "…" }]} />
      <PageHeader
        title={d?.name ?? "Institution"}
        description={d ? `${typeLabel(d.institutionType)} · created ${formatDate(d.createdAt)}` : undefined}
        actions={d && (
          <>
            <StatusBadge status={d.status} />
            <Button variant="outline" onClick={() => setEditing(true)}>Edit</Button>
            {inactive ? (
              <Button onClick={() => setToggle("activate")}>Activate</Button>
            ) : (
              <Button variant="destructive" onClick={() => setToggle("deactivate")}>Deactivate</Button>
            )}
          </>
        )}
      />
      <InlineError message={error} />
      {!d ? <Skeleton className="h-48 w-full" /> : (
        <>
          <Card>
            <CardHeader><CardTitle>Details</CardTitle></CardHeader>
            <CardContent>
              <dl className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                <Field label="Institution code">{d.institutionCode}</Field>
                <Field label="Web address name">{d.slug}</Field>
                <Field label="Type">{typeLabel(d.institutionType)}</Field>
                <Field label="Contact email">{d.contactEmail}</Field>
                <Field label="Contact number">{d.contactPhone}</Field>
                <Field label="Time zone">{d.timezone}</Field>
                <Field label="Active users">{String(d.memberCount)}</Field>
                <Field label="Created">{formatDateTime(d.createdAt)}</Field>
                <div className="sm:col-span-2 lg:col-span-3"><Field label="Address">{d.address}</Field></div>
              </dl>
              {inactive && (
                <p className="mt-4 rounded-md bg-muted p-3 text-sm text-muted-foreground">
                  This institution is inactive: nobody can sign in and existing sessions have ended. All of its data is preserved and returns when it is activated.
                </p>
              )}
            </CardContent>
          </Card>
          <Card>
            <CardHeader>
              <CardTitle>Institution administrators</CardTitle>
              <CardDescription>Administrators activate their account from the emailed invitation and choose their own password.</CardDescription>
            </CardHeader>
            <CardContent>
              {d.admins.length === 0 ? <p className="text-sm text-muted-foreground">No administrators.</p> : (
                <ul className="divide-y divide-border">
                  {d.admins.map((a) => {
                    const s = ADMIN_STATE[a.state] ?? { label: a.state, variant: "neutral" as const };
                    return (
                      <li key={a.userId} className="flex flex-wrap items-center justify-between gap-3 py-3">
                        <div className="min-w-0">
                          <p className="font-medium">{a.fullName}</p>
                          <p className="text-sm text-muted-foreground">{a.email}{a.invitationExpiresAt ? ` · link valid until ${formatDateTime(a.invitationExpiresAt)}` : ""}</p>
                        </div>
                        <div className="flex items-center gap-2">
                          <Badge variant={s.variant} dot>{s.label}</Badge>
                          {(a.state === "invited" || a.state === "invitation_expired") && (
                            <Button size="sm" variant="outline" loading={resend.isPending && resend.variables === a.userId} onClick={() => resend.mutate(a.userId)}>
                              <MailCheck /> Resend invitation
                            </Button>
                          )}
                        </div>
                      </li>
                    );
                  })}
                </ul>
              )}
            </CardContent>
          </Card>
          <p className="text-sm text-muted-foreground">
            Audit trail for this institution: <Link className="underline" to={`/platform/audit?tenantId=${d.id}`}>view platform audit</Link>
          </p>
        </>
      )}

      <FormDialog
        open={editing}
        onOpenChange={setEditing}
        title="Edit institution"
        description="The institution code cannot be changed."
        fields={editFields}
        initial={d ? { name: d.name, institutionType: d.institutionType, contactEmail: d.contactEmail ?? "", contactPhone: d.contactPhone ?? "", address: d.address ?? "" } : null}
        onSubmit={async (payload) => { refresh((await platformApi.patch<Detail>(`/institutions/${id}`, payload)).data); toast.success("Institution updated"); }}
        wide
      />
      <ConfirmDialog
        open={toggle !== null}
        onOpenChange={(o) => !o && setToggle(null)}
        title={toggle === "deactivate" ? "Deactivate this institution?" : "Activate this institution?"}
        description={toggle === "deactivate"
          ? "Everyone at this institution is signed out immediately and cannot sign in until it is activated again. No data is deleted."
          : "People at this institution will be able to sign in again."}
        confirmLabel={toggle === "deactivate" ? "Deactivate" : "Activate"}
        destructive={toggle === "deactivate"}
        loading={status.isPending}
        onConfirm={() => toggle && status.mutate(toggle)}
      />
    </div>
  );
}

/* ------------------------------------------------------------------------- audit */
interface AuditRow {
  id: string; occurredAt: string; action: string; tenantId?: string | null; tenantName?: string | null;
  actorName?: string | null; outcome: string; metadata: Record<string, any>;
}

function summarize(meta: Record<string, any>) {
  const parts: string[] = [];
  if (Array.isArray(meta.fields) && meta.fields.length) parts.push(`Changed: ${meta.fields.join(", ")}`);
  if (meta.from && meta.to) parts.push(`${meta.from} → ${meta.to}`);
  if (meta.admin_email) parts.push(String(meta.admin_email));
  if (meta.email) parts.push(String(meta.email));
  if (meta.code) parts.push(`code ${meta.code}`);
  if (meta.delivered !== undefined) parts.push(meta.delivered ? "delivered" : "not delivered");
  if (meta.reason) parts.push(String(meta.reason).replace(/_/g, " "));
  return parts.join(" · ");
}

export function PlatformAuditPage() {
  const [action, setAction] = React.useState("");
  const [outcome, setOutcome] = React.useState("");
  const [page, setPage] = React.useState(1);
  const tenantId = new URLSearchParams(window.location.search).get("tenantId") ?? "";
  const params = { action, outcome, tenantId, page, pageSize: 20 };
  const list = useQuery({
    queryKey: ["platform", "audit", params],
    queryFn: async () => platformApi.get<AuditRow[]>("/audit", params),
    placeholderData: (prev) => prev,
  });
  const columns: DataColumn<AuditRow>[] = [
    { id: "when", header: "When", cell: (r) => <span className="whitespace-nowrap">{formatDateTime(r.occurredAt)}</span> },
    { id: "action", header: "Event", cell: (r) => <span className="font-medium">{actionLabel(r.action)}</span> },
    { id: "inst", header: "Institution", cell: (r) => (r.tenantId ? <Link className="hover:underline" to={`/platform/institutions/${r.tenantId}`}>{r.tenantName ?? "—"}</Link> : "—") },
    { id: "actor", header: "By", cell: (r) => r.actorName ?? "—" },
    { id: "outcome", header: "Outcome", cell: (r) => <Badge variant={r.outcome === "success" ? "success" : "danger"} dot className="capitalize">{r.outcome}</Badge> },
    { id: "details", header: "Details", cell: (r) => <span className="text-sm text-muted-foreground">{summarize(r.metadata)}</span> },
  ];
  return (
    <div className="space-y-5">
      <PageHeader title="Platform audit" description="Institution onboarding and administration events. Separate from each institution's own audit history." />
      <div className="flex flex-col gap-2 sm:flex-row sm:flex-wrap sm:items-center">
        <SearchBox value={action} placeholder="Search action…" onChange={(v) => { setAction(v); setPage(1); }} />
        <Select aria-label="Outcome" value={outcome} onChange={(e) => { setOutcome(e.target.value); setPage(1); }} className="w-full sm:w-40">
          <option value="">Outcome: all</option>
          <option value="success">Success</option>
          <option value="failed">Failed</option>
        </Select>
        {tenantId && <Button variant="outline" size="sm" asChild><Link to="/platform/audit">Clear institution filter</Link></Button>}
      </div>
      <DataTable
        columns={columns}
        rows={list.data?.data ?? []}
        rowKey={(r) => r.id}
        loading={list.isFetching}
        error={list.error}
        onRetry={() => list.refetch()}
        total={list.data?.meta.total ?? 0}
        page={page}
        pageSize={20}
        onPageChange={setPage}
        emptyTitle="No audit events"
        emptyDescription="Events appear here as institutions are created and managed."
      />
    </div>
  );
}
