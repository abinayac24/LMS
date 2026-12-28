import { useMutation, useQuery } from "@tanstack/react-query";
import { ArrowRightLeft, Eye, FilePlus2, Repeat, Send } from "lucide-react";
import * as React from "react";
import { useAuth } from "@/stores/authStore";
import { useSearchParams } from "react-router-dom";
import { toast } from "sonner";
import { ConfirmDialog, FieldShell, PermissionGate, StatusBadge } from "@/components/app/Common";
import { FormDialog, type FieldConfig } from "@/components/app/FormDialog";
import { ErrorState, InlineError } from "@/components/app/States";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Select, Textarea } from "@/components/ui/form-controls";
import { Skeleton } from "@/components/ui/skeleton";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { CredentialsDialog, useCredentials } from "@/features/people/shared";
import { ResourcePage, useInvalidate, type ResourceConfig, type Row } from "@/features/resource/ResourcePage";
import { ImportPage } from "@/features/people/ImportPage";
import { api, errorMessage } from "@/lib/api";
import { P } from "@/lib/permissions";
import { formatDate } from "@/lib/utils";

const dash = (v: unknown) => (v ? (v as React.ReactNode) : <span className="text-muted-foreground">—</span>);
const STUDENT_STATUSES = [
  { value: "applied", label: "Applied" },
  { value: "active", label: "Active" },
  { value: "on_leave", label: "On leave" },
  { value: "graduated", label: "Graduated" },
  { value: "dropped", label: "Dropped" },
  { value: "alumni", label: "Alumni" },
];

const enrollmentFields = (): FieldConfig[] => [
  { name: "programId", label: "Program", type: "select", required: true, optionsFrom: { endpoint: "/programs", label: (r) => `${r.name} (${r.code})` } },
  { name: "batchId", label: "Batch", type: "select", required: true, optionsFrom: { endpoint: "/batches", label: (r) => r.name, params: (v) => ({ programId: v.programId ?? "" }) } },
  { name: "sectionId", label: "Section", type: "select", optionsFrom: { endpoint: "/sections", label: (r) => r.name, params: (v) => ({ batchId: v.batchId ?? "" }) }, hint: "Optional. Faculty see students through sections." },
  { name: "academicYearId", label: "Academic year", type: "select", required: true, optionsFrom: { endpoint: "/academic-years", label: (r) => r.label } },
  { name: "startedOn", label: "Start date", type: "date" },
];

/* --------------------------------------------------------- enroll dialog */
function EnrollDialog({ student, open, onOpenChange }: { student: Row | null; open: boolean; onOpenChange: (o: boolean) => void }) {
  const invalidate = useInvalidate();
  const transfer = !!student?.enrollmentId;
  const run = useMutation({
    mutationFn: (payload: Record<string, any>) =>
      transfer ? api.post(`/students/${student!.id}/transfer`, payload) : api.post(`/students/${student!.id}/enrollments`, { ...payload, activate: true }),
    onSuccess: () => { invalidate("/students", `/students/${student?.id}`); toast.success(transfer ? "Student transferred" : "Student enrolled"); },
  });
  return (
    <FormDialog
      open={open} onOpenChange={onOpenChange} fields={enrollmentFields()}
      title={transfer ? `Transfer ${student?.fullName}` : `Enroll ${student?.fullName}`}
      description={transfer ? "The current enrollment is completed and a new active enrollment is created." : "Place the student in a program, batch and section."}
      submitLabel={transfer ? "Transfer" : "Enroll"}
      onSubmit={(p) => run.mutateAsync(p)}
    />
  );
}

/* -------------------------------------------------------- status dialog */
/** Permanent delete (Institution Admin only). Plain Confirm / Cancel: the API removes the student and their records. */
function DeleteStudentDialog({ student, onClose }: { student: Row | null; onClose: () => void }) {
  const invalidate = useInvalidate();
  const run = useMutation({
    mutationFn: () => api.del(`/students/${student!.id}`),
    onSuccess: () => { invalidate("/students", `/students/${student?.id}`); toast.success("Student deleted"); onClose(); },
    onError: (e) => { toast.error(errorMessage(e)); onClose(); },
  });
  return (
    <ConfirmDialog
      open={!!student} onOpenChange={(o) => !o && onClose()} destructive
      title={`Delete ${student?.fullName ?? "this student"}?`}
      description="This permanently deletes the student and all of their records: enrollments, documents, progress and submissions. This cannot be undone. To keep the records, change the status instead."
      confirmLabel="Delete" loading={run.isPending} onConfirm={() => run.mutate()}
    />
  );
}

function StatusDialog({ student, onClose }: { student: Row | null; onClose: () => void }) {
  const invalidate = useInvalidate();
  const [status, setStatus] = React.useState("");
  const [error, setError] = React.useState<string | null>(null);
  React.useEffect(() => { setStatus(student?.status ?? ""); setError(null); }, [student]);
  const run = useMutation({
    mutationFn: () => api.post(`/students/${student!.id}/status`, { status }),
    onSuccess: () => { invalidate("/students", `/students/${student?.id}`); toast.success("Student status updated"); onClose(); },
    onError: (e) => setError(errorMessage(e)),
  });
  return (
    <Dialog open={!!student} onOpenChange={(o) => !o && onClose()}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Change status · {student?.fullName}</DialogTitle>
          <DialogDescription>Marking a student as dropped blocks their sign-in immediately; reinstating restores it.</DialogDescription>
        </DialogHeader>
        <FieldShell id="student-status" label="Status">
          <Select id="student-status" value={status} onChange={(e) => setStatus(e.target.value)}>
            {STUDENT_STATUSES.map((s) => <option key={s.value} value={s.value}>{s.label}</option>)}
          </Select>
        </FieldShell>
        <InlineError message={error} />
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>Cancel</Button>
          <Button loading={run.isPending} disabled={status === student?.status} onClick={() => run.mutate()}>Update status</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

/* --------------------------------------------------------- detail dialog */
function StudentDetail({ studentId, onClose, onEnroll }: { studentId: string | null; onClose: () => void; onEnroll: (s: Row) => void }) {
  const invalidate = useInvalidate();
  const q = useQuery({ queryKey: [`/students/${studentId}`], enabled: !!studentId, queryFn: async () => (await api.get<any>(`/students/${studentId}`)).data });
  const s = q.data;
  const [docOpen, setDocOpen] = React.useState(false);
  const [transition, setTransition] = React.useState<{ id: string; action: "complete" | "withdraw" | "activate" } | null>(null);

  const addDoc = useMutation({
    mutationFn: (p: Record<string, any>) => api.post(`/students/${studentId}/documents`, p),
    onSuccess: () => { q.refetch(); toast.success("Document recorded"); },
  });
  const review = useMutation({
    mutationFn: ({ id, status }: { id: string; status: string }) => api.patch(`/student-documents/${id}`, { status }),
    onSuccess: () => { q.refetch(); toast.success("Document updated"); },
    onError: (e) => toast.error(errorMessage(e)),
  });
  const move = useMutation({
    mutationFn: () => api.post(`/enrollments/${transition!.id}/transition`, { action: transition!.action }),
    onSuccess: () => { q.refetch(); invalidate("/students"); toast.success("Enrollment updated"); setTransition(null); },
    onError: (e) => { toast.error(errorMessage(e)); setTransition(null); },
  });

  const docFields: FieldConfig[] = [
    { name: "docType", label: "Type", type: "select", required: true, options: [
      { value: "id_proof", label: "ID proof" }, { value: "transcript", label: "Transcript" },
      { value: "certificate", label: "Certificate" }, { value: "photo", label: "Photo" }, { value: "other", label: "Other" } ] },
    { name: "title", label: "Title", required: true, maxLength: 160 },
    { name: "reference", label: "Reference / location", maxLength: 500, hint: "File upload arrives with the storage service; record where the document is kept." },
  ];

  return (
    <Dialog open={!!studentId} onOpenChange={(o) => !o && onClose()}>
      <DialogContent wide>
        <DialogHeader>
          <DialogTitle>{s?.fullName ?? "Student"}</DialogTitle>
          <DialogDescription>{s ? `${s.email} · ${s.enrollmentNo}` : "Loading…"}</DialogDescription>
        </DialogHeader>
        {q.isLoading ? <Skeleton className="h-64 w-full" /> : q.error ? <ErrorState error={q.error} onRetry={() => q.refetch()} /> : s && (
          <Tabs defaultValue="overview">
            <TabsList>
              <TabsTrigger value="overview">Overview</TabsTrigger>
              <TabsTrigger value="enrollments">Enrollments ({s.enrollments.length})</TabsTrigger>
              <TabsTrigger value="documents">Documents ({s.documents.length})</TabsTrigger>
            </TabsList>
            <TabsContent value="overview">
              <dl className="grid gap-x-6 gap-y-3 text-sm sm:grid-cols-2">
                {[
                  ["Status", <StatusBadge key="s" status={s.status} />], ["Account", <StatusBadge key="a" status={s.membershipStatus} />],
                  ["Invitation", s.invitationStatus ? <Badge key="i" variant={s.invitationStatus === "sent" || s.invitationStatus === "pending" ? "success" : "warning"} dot>{INVITATION_LABEL[s.invitationStatus] ?? s.invitationStatus}</Badge> : dash(null)],
                  ["Program", dash(s.programName)], ["Department", dash(s.departmentName)], ["Campus", dash(s.campusName)],
                  ["Batch", dash(s.batchName)], ["Section", dash(s.sectionName)], ["Phone", dash(s.phone)],
                  ["Gender", dash(s.gender)], ["Date of birth", s.dateOfBirth ? formatDate(s.dateOfBirth) : dash(null)],
                  ["Guardian", dash([s.guardianName, s.guardianPhone].filter(Boolean).join(" · "))], ["Address", dash(s.address)],
                ].map(([k, v]) => (
                  <div key={String(k)}><dt className="text-xs uppercase tracking-wide text-muted-foreground">{k}</dt><dd className="mt-0.5 font-medium">{v}</dd></div>
                ))}
              </dl>
            </TabsContent>
            <TabsContent value="enrollments" className="space-y-3">
              <PermissionGate permission={P.ENROLLMENT_MANAGE}>
                <div className="flex justify-end">
                  <Button size="sm" onClick={() => onEnroll({ ...s, enrollmentId: s.enrollmentId })}>
                    {s.enrollmentId ? <><Repeat /> Transfer</> : <><ArrowRightLeft /> Enroll</>}
                  </Button>
                </div>
              </PermissionGate>
              <ul className="divide-y divide-border rounded-md border border-border">
                {s.enrollments.map((e: any) => (
                  <li key={e.id} className="flex flex-wrap items-center justify-between gap-2 px-3 py-2.5 text-sm">
                    <div>
                      <div className="font-medium">{e.programName} · {e.batchName}{e.sectionName ? ` · Section ${e.sectionName}` : ""}</div>
                      <div className="text-xs text-muted-foreground">{e.academicYearLabel} · {formatDate(e.startedOn)}{e.endedOn ? ` → ${formatDate(e.endedOn)}` : ""}</div>
                    </div>
                    <div className="flex items-center gap-2">
                      <StatusBadge status={e.status} />
                      <PermissionGate permission={P.ENROLLMENT_MANAGE}>
                        {e.status === "draft" && <Button size="sm" variant="outline" onClick={() => setTransition({ id: e.id, action: "activate" })}>Activate</Button>}
                        {e.status === "active" && <Button size="sm" variant="outline" onClick={() => setTransition({ id: e.id, action: "complete" })}>Complete</Button>}
                        {(e.status === "draft" || e.status === "active") && <Button size="sm" variant="ghost" onClick={() => setTransition({ id: e.id, action: "withdraw" })}>Withdraw</Button>}
                      </PermissionGate>
                    </div>
                  </li>
                ))}
                {s.enrollments.length === 0 && <li className="px-3 py-4 text-sm text-muted-foreground">Not enrolled in any program yet.</li>}
              </ul>
            </TabsContent>
            <TabsContent value="documents" className="space-y-3">
              <PermissionGate permission={P.STUDENT_MANAGE}>
                <div className="flex justify-end"><Button size="sm" onClick={() => setDocOpen(true)}><FilePlus2 /> Add document</Button></div>
              </PermissionGate>
              <ul className="divide-y divide-border rounded-md border border-border">
                {s.documents.map((d: any) => (
                  <li key={d.id} className="flex flex-wrap items-center justify-between gap-2 px-3 py-2.5 text-sm">
                    <div>
                      <div className="font-medium">{d.title} <Badge variant="outline" className="ml-1 capitalize">{d.docType.replace("_", " ")}</Badge></div>
                      <div className="text-xs text-muted-foreground">{d.reference ?? "No reference"} · added {formatDate(d.createdAt)}</div>
                    </div>
                    <div className="flex items-center gap-2">
                      <StatusBadge status={d.status} />
                      <PermissionGate permission={P.STUDENT_MANAGE}>
                        {d.status !== "verified" && <Button size="sm" variant="outline" onClick={() => review.mutate({ id: d.id, status: "verified" })}>Verify</Button>}
                        {d.status !== "rejected" && <Button size="sm" variant="ghost" onClick={() => review.mutate({ id: d.id, status: "rejected" })}>Reject</Button>}
                      </PermissionGate>
                    </div>
                  </li>
                ))}
                {s.documents.length === 0 && <li className="px-3 py-4 text-sm text-muted-foreground">No documents recorded.</li>}
              </ul>
            </TabsContent>
          </Tabs>
        )}
        <FormDialog open={docOpen} onOpenChange={setDocOpen} title="Record a document" fields={docFields} submitLabel="Save" onSubmit={(p) => addDoc.mutateAsync(p)} />
        <ConfirmDialog
          open={!!transition} onOpenChange={(o) => !o && setTransition(null)} destructive={transition?.action === "withdraw"}
          title={`${transition?.action === "withdraw" ? "Withdraw" : transition?.action === "complete" ? "Complete" : "Activate"} this enrollment?`}
          description={transition?.action === "withdraw" ? "The student will no longer be placed in this batch/section." : "This updates the student's academic placement."}
          confirmLabel="Confirm" loading={move.isPending} onConfirm={() => move.mutate()}
        />
      </DialogContent>
    </Dialog>
  );
}

/* --------------------------------------------------------------- pages */
const studentColumns: ResourceConfig["columns"] = [
  { id: "person", header: "Student", sortKey: "fullName", cell: (r) => <div><div className="font-medium">{r.fullName}</div><div className="text-xs text-muted-foreground">{r.email}</div></div> },
  { id: "no", header: "Student ID", sortKey: "enrollmentNo", cell: (r) => r.enrollmentNo },
  { id: "campus", header: "Campus", sortKey: "campusName", cell: (r) => (r.campusName ? r.campusName : <span className="text-muted-foreground italic">Not assigned</span>) },
  { id: "program", header: "Program", sortKey: "programName", cell: (r) => <div>{dash(r.programName)}<div className="text-xs text-muted-foreground">{r.departmentName}</div></div> },
  { id: "batch", header: "Batch / section", cell: (r) => (r.batchName ? `${r.batchName}${r.sectionName ? ` · ${r.sectionName}` : ""}` : dash(null)) },
  { id: "status", header: "Status", sortKey: "status", cell: (r) => <StatusBadge status={r.status} /> },
];

const studentFilters: ResourceConfig["filters"] = [
  { name: "campusId", label: "Campus", optionsFrom: { endpoint: "/campuses", label: (r) => r.name } },
  { name: "programId", label: "Program", optionsFrom: { endpoint: "/programs", label: (r) => r.name } },
  { name: "sectionId", label: "Section", optionsFrom: { endpoint: "/sections", label: (r) => `${r.batchName} · ${r.name}` } },
  { name: "status", label: "Student status", options: STUDENT_STATUSES },
];

/** Generates a new temporary password and queues a new welcome email (students who have not signed in yet). */
async function resendInvitation(r: Row) {
  try {
    await api.post(`/students/${r.id}/resend-invitation`);
    toast.success(`A new invitation is being emailed to ${r.email}. The previous temporary password no longer works.`);
  } catch (e) {
    toast.error(errorMessage(e));
  }
}

const INVITATION_LABEL: Record<string, string> = { pending: "Email queued", sent: "Email sent", failed: "Email failed - resend", expired: "Expired - resend" };

type StudentTab = "all" | "import";

function StudentStats() {
  const count = (status?: string) => useQuery({
    queryKey: ["/students/stat", status ?? "all"],
    queryFn: async () => (await api.get<any[]>("/students", { pageSize: 1, ...(status ? { status } : {}) })).meta.total as number,
  });
  const total = count(); const active = count("active");
  const items: [string, number | undefined][] = [["Total students", total.data], ["Active", active.data], ["Inactive / other", total.data !== undefined && active.data !== undefined ? total.data - active.data : undefined]];
  return (
    <div className="grid gap-3 sm:grid-cols-3" data-testid="student-stats">
      {items.map(([k, v]) => (
        <div key={k} className="rounded-md border border-border bg-card px-4 py-3">
          <div className="text-xs uppercase tracking-wide text-muted-foreground">{k}</div>
          <div className="mt-1 text-2xl font-semibold tabular-nums">{v ?? "—"}</div>
        </div>
      ))}
    </div>
  );
}

export function StudentsPage() {
  const cred = useCredentials();
  const can = useAuth((st) => st.can);
  const [params, setParams] = useSearchParams();
  const tab: StudentTab = params.get("tab") === "import" && can(P.IMPORT_MANAGE) ? "import" : "all";
  const [createSignal, setCreateSignal] = React.useState(0);
  const mayCreate = can(P.STUDENT_MANAGE);
  const mayImport = can(P.IMPORT_MANAGE);
  const [detail, setDetail] = React.useState<string | null>(null);
  const [enroll, setEnroll] = React.useState<Row | null>(null);
  const [status, setStatus] = React.useState<Row | null>(null);
  const [removing, setRemoving] = React.useState<Row | null>(null);

  const config: ResourceConfig = {
    title: "Students", singular: "student", endpoint: "/students", defaultSort: "fullName",
    exportable: true, emptyTitle: "No students added yet.", emptyDescription: "Add a student, or use Bulk import to add many at once.",
    description: "Student profiles, academic placement and documents.",
    readPermission: P.STUDENT_READ, managePermission: P.STUDENT_MANAGE, statusActions: false, wideForm: true,
    searchPlaceholder: "Search name, email or enrollment number…",
    filters: studentFilters,
    columns: studentColumns,
    fields: [
      { name: "fullName", label: "Full name", required: true, maxLength: 120, group: "Personal information" },
      { name: "email", label: "Email", type: "email", required: true, createOnly: true, group: "Personal information" },
      { name: "phone", label: "Phone", maxLength: 40, group: "Personal information" },
      { name: "gender", label: "Gender", type: "select", group: "Personal information", options: [{ value: "female", label: "Female" }, { value: "male", label: "Male" }, { value: "other", label: "Other" }, { value: "undisclosed", label: "Prefer not to say" }] },
      { name: "dateOfBirth", label: "Date of birth", type: "date", group: "Personal information" },
      { name: "guardianName", label: "Guardian name", maxLength: 120, group: "Personal information" },
      { name: "guardianPhone", label: "Guardian phone", maxLength: 40, group: "Personal information" },
      { name: "address", label: "Address", type: "textarea", maxLength: 300, group: "Personal information" },
      { name: "enrollmentNo", label: "Student ID / enrollment number", required: true, createOnly: true, maxLength: 40, group: "Academic and institution information" },
      { name: "campusId", label: "Campus", type: "select", required: true, searchable: true, group: "Academic and institution information", optionsFrom: { endpoint: "/campuses", label: (r) => `${r.name} (${r.code})` }, hint: "Only active campuses of this institution." },
      ...enrollmentFields().map((f) => ({ ...f, required: false, createOnly: true, group: "Academic and institution information", label: `Enroll · ${f.label}` })),
    ],
    transformCreate: (p) => {
      const { programId, batchId, sectionId, academicYearId, startedOn, ...rest } = p;
      if (!programId && !batchId && !academicYearId) return rest;
      return { ...rest, enrollment: { programId, batchId, sectionId, academicYearId, startedOn } };
    },
    onCreated: cred.show,
    rowActions: [
      { label: "View profile", icon: <Eye />, permission: P.STUDENT_READ, run: (r) => setDetail(r.id) },
      { label: "Enroll / transfer", icon: <ArrowRightLeft />, permission: P.ENROLLMENT_MANAGE, run: (r) => setEnroll(r) },
      { label: "Change status", permission: P.STUDENT_MANAGE, run: (r) => setStatus(r) },
      {
        label: "Resend invitation", icon: <Send />, permission: P.STUDENT_MANAGE,
        run: (r) => { void resendInvitation(r); },
      },
      { label: "Delete student", destructive: true, permission: P.STUDENT_DELETE, run: (r) => setRemoving(r) },
    ],
    onRowClick: (r) => setDetail(r.id),
  };
  const onTab = (v: string) => {
    if (v === "add") { setParams({}); setCreateSignal((n) => n + 1); return; }
    setParams(v === "import" ? { tab: "import" } : {});
  };
  return (
    <>
      <Tabs value={tab} onValueChange={onTab} className="mb-4">
        <TabsList aria-label="Student sections">
          <TabsTrigger value="all">All students</TabsTrigger>
          {mayCreate && <TabsTrigger value="add">Add student</TabsTrigger>}
          {mayImport && <TabsTrigger value="import">Bulk import</TabsTrigger>}
        </TabsList>
      </Tabs>
      {tab === "import" ? <ImportPage embedded /> : (
        <>
          <div className="mb-4"><StudentStats /></div>
          <ResourcePage config={{ ...config, statusActions: false, createSignal }} />
        </>
      )}
      <CredentialsDialog credentials={cred.credentials} onClose={cred.close} />
      <StudentDetail studentId={detail} onClose={() => setDetail(null)} onEnroll={(s) => setEnroll(s)} />
      <EnrollDialog student={enroll} open={!!enroll} onOpenChange={(o) => !o && setEnroll(null)} />
      <StatusDialog student={status} onClose={() => setStatus(null)} />
      <DeleteStudentDialog student={removing} onClose={() => setRemoving(null)} />
    </>
  );
}

export function EnrollmentPage() {
  const [enroll, setEnroll] = React.useState<Row | null>(null);
  const [detail, setDetail] = React.useState<string | null>(null);
  const config: ResourceConfig = {
    title: "Student enrollment", singular: "student", endpoint: "/students", defaultSort: "fullName",
    description: "Place students into programs, batches and sections, or transfer them.",
    readPermission: P.ENROLLMENT_READ, managePermission: P.ENROLLMENT_MANAGE, statusActions: false, canCreate: false,
    filters: studentFilters,
    columns: [
      ...studentColumns!.slice(0, 2),
      { id: "placement", header: "Current placement", cell: (r) => (r.programName ? `${r.programName} · ${r.batchName}${r.sectionName ? ` · ${r.sectionName}` : ""}` : <Badge variant="warning">Not enrolled</Badge>) },
      { id: "status", header: "Status", cell: (r) => <StatusBadge status={r.status} /> },
    ],
    fields: [],
    rowActions: [
      { label: "Enroll / transfer", icon: <ArrowRightLeft />, permission: P.ENROLLMENT_MANAGE, run: (r) => setEnroll(r) },
      { label: "View enrollments", icon: <Eye />, run: (r) => setDetail(r.id) },
    ],
    onRowClick: (r) => setEnroll(r),
    emptyDescription: "Create students first under Students.",
  };
  return (
    <>
      <ResourcePage config={config} />
      <EnrollDialog student={enroll} open={!!enroll} onOpenChange={(o) => !o && setEnroll(null)} />
      <StudentDetail studentId={detail} onClose={() => setDetail(null)} onEnroll={(s) => { setDetail(null); setEnroll(s); }} />
    </>
  );
}

export { Textarea };
