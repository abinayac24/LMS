import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Archive, CalendarClock, History, Lock, LockOpen, MoreHorizontal, Pencil, Plus, RotateCcw, Send, Trash2, Users } from "lucide-react";
import * as React from "react";
import { Link, useParams } from "react-router-dom";
import { toast } from "sonner";
import { Breadcrumbs, ConfirmDialog, PageHeader } from "@/components/app/Common";
import { EmptyState, ErrorState } from "@/components/app/States";
import { Button } from "@/components/ui/button";
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator, DropdownMenuTrigger } from "@/components/ui/dropdown-menu";
import { Input, Select } from "@/components/ui/form-controls";
import { Skeleton } from "@/components/ui/skeleton";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { AssignmentDialog } from "@/features/lms/coursework/AssignmentDialog";
import {
  fmtDateTime, LIFECYCLE_LABEL, LifecycleBadge, openFile, timeLeft, type Assignment, type Lifecycle,
} from "@/features/lms/coursework/courseworkShared";
import { HistoryDialog, LifecycleDialog } from "@/features/lms/coursework/LifecycleDialogs";
import { CourseTabs } from "@/features/lms/progress/CourseProgressPage";
import { api, errorMessage } from "@/lib/api";
import { P } from "@/lib/permissions";
import { useAuth } from "@/stores/authStore";

type Confirm = { kind: "close" | "archive" | "restore" | "delete"; a: Assignment } | null;

const CONFIRM_COPY: Record<NonNullable<Confirm>["kind"], { title: string; text: string; cta: string; destructive?: boolean }> = {
  close: { title: "Close submissions?", text: "Students can no longer submit. They keep access to their submissions and results. You can reopen it later.", cta: "Close submissions" },
  archive: { title: "Archive this assignment?", text: "It is hidden from students and from the active list. Submissions, marks and history are kept.", cta: "Archive" },
  restore: { title: "Restore this assignment?", text: "It returns as a draft (never published) or closed (published before). Reopen it deliberately if students should submit again.", cta: "Restore" },
  delete: { title: "Delete this draft?", text: "The draft is removed. Uploaded reference files stay in the course library.", cta: "Delete", destructive: true },
};

function Progress({ value, total }: { value: number; total: number }) {
  const pct = total ? Math.round((100 * value) / total) : 0;
  return (
    <div className="min-w-24 space-y-1">
      <div className="h-1.5 overflow-hidden rounded-full bg-muted" role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100} aria-label="Submission rate">
        <div className="h-full rounded-full bg-primary" style={{ width: `${pct}%` }} />
      </div>
      <p className="text-xs text-muted-foreground tabular-nums">{value} / {total} · {pct}%</p>
    </div>
  );
}

export function CourseAssignmentsPage() {
  const { courseId = "" } = useParams();
  const qc = useQueryClient();
  const can = useAuth((s) => s.can);
  const canManage = can(P.COURSE_CONTENT_MANAGE);
  const canPublish = can(P.COURSE_PUBLISH);
  const [search, setSearch] = React.useState("");
  const [filter, setFilter] = React.useState<"active" | "all" | Lifecycle>("active");
  const [grading, setGrading] = React.useState(false);
  const [form, setForm] = React.useState<{ editing: Assignment | null } | null>(null);
  const [dialog, setDialog] = React.useState<{ kind: "publish" | "extend" | "reopen"; a: Assignment } | null>(null);
  const [history, setHistory] = React.useState<Assignment | null>(null);
  const [confirm, setConfirm] = React.useState<Confirm>(null);

  const key = React.useMemo(() => ["/courses", courseId, "coursework"] as const, [courseId]);
  const list = useQuery({ queryKey: key, queryFn: async () => (await api.get<Assignment[]>(`/courses/${courseId}/coursework`)).data });
  const course = useQuery({
    queryKey: ["/courses", courseId, "outline"],
    queryFn: async () => (await api.get<{ courseTitle: string; courseCode: string }>(`/courses/${courseId}/outline`)).data,
  });
  const refresh = () => qc.invalidateQueries({ queryKey: key });

  const run = useMutation({
    mutationFn: async (c: NonNullable<Confirm>) => {
      if (c.kind === "delete") return api.del(`/coursework/${c.a.id}`);
      return api.post(`/coursework/${c.a.id}/${c.kind}`);
    },
    onSuccess: (_d, c) => {
      toast.success({ close: "Submissions closed", archive: "Assignment archived", restore: "Assignment restored", delete: "Draft deleted" }[c.kind]);
      setConfirm(null);
      refresh();
    },
    onError: (e) => { toast.error(errorMessage(e)); setConfirm(null); },
  });

  const rows = (list.data ?? []).filter((a) => {
    if (filter === "active" ? a.status === "archived" : filter !== "all" && a.status !== filter) return false;
    if (grading && !(a.pendingEvaluation ?? 0)) return false;
    return !search || a.title.toLowerCase().includes(search.toLowerCase());
  });

  const actions = (a: Assignment) => (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button size="icon" variant="ghost" aria-label={`Actions for ${a.title}`}><MoreHorizontal /></Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end">
        {canManage && a.status === "draft" && <DropdownMenuItem onSelect={() => setForm({ editing: a })}><Pencil /> Edit</DropdownMenuItem>}
        {canManage && a.status === "scheduled" && <DropdownMenuItem onSelect={() => setForm({ editing: a })}><Pencil /> Edit</DropdownMenuItem>}
        {canManage && (a.status === "draft" || a.status === "scheduled") && (
          <DropdownMenuItem onSelect={() => setDialog({ kind: "publish", a })}><Send /> {a.status === "draft" ? "Publish or schedule…" : "Publish now…"}</DropdownMenuItem>
        )}
        {canManage && a.status === "published" && (
          <>
            <DropdownMenuItem onSelect={() => setDialog({ kind: "extend", a })}><CalendarClock /> Extend deadline…</DropdownMenuItem>
            <DropdownMenuItem onSelect={() => setConfirm({ kind: "close", a })}><Lock /> Close submissions</DropdownMenuItem>
          </>
        )}
        {canManage && canPublish && a.status === "closed" && (
          <DropdownMenuItem onSelect={() => setDialog({ kind: "reopen", a })}><LockOpen /> Reopen…</DropdownMenuItem>
        )}
        {canManage && canPublish && a.status === "archived" && (
          <DropdownMenuItem onSelect={() => setConfirm({ kind: "restore", a })}><RotateCcw /> Restore</DropdownMenuItem>
        )}
        <DropdownMenuItem onSelect={() => setHistory(a)}><History /> Change history</DropdownMenuItem>
        {canManage && a.status !== "archived" && (
          <>
            <DropdownMenuSeparator />
            <DropdownMenuItem onSelect={() => setConfirm({ kind: "archive", a })}><Archive /> Archive</DropdownMenuItem>
          </>
        )}
        {canManage && a.status === "draft" && (
          <DropdownMenuItem onSelect={() => setConfirm({ kind: "delete", a })}><Trash2 /> Delete draft</DropdownMenuItem>
        )}
      </DropdownMenuContent>
    </DropdownMenu>
  );

  const newButton = canManage ? <Button onClick={() => setForm({ editing: null })}><Plus /> New assignment</Button> : undefined;
  return (
    <div className="space-y-4">
      <Breadcrumbs items={[{ label: "Courses", to: "/app/lms/courses" }, { label: course.data?.courseCode ?? "Course" }, { label: "Assignments" }]} />
      <PageHeader
        title={course.data?.courseTitle ?? "Assignments"}
        description="Create, schedule and publish assignments, then review and grade the submissions."
        actions={newButton}
      />
      <CourseTabs courseId={courseId} />

      {list.isError ? (
        <ErrorState error={list.error} onRetry={() => list.refetch()} />
      ) : list.isLoading ? (
        <Skeleton className="h-48 w-full" />
      ) : (list.data ?? []).length === 0 ? (
        <EmptyState title="No assignments yet" description="Create an assignment, attach reference documents and publish it when it is ready." action={newButton} />
      ) : (
        <>
          <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
            <Input aria-label="Search assignments" type="search" placeholder="Search assignments…" className="sm:w-72" value={search} onChange={(e) => setSearch(e.target.value)} />
            <Select aria-label="Status" className="sm:w-44" value={filter} onChange={(e) => setFilter(e.target.value as typeof filter)}>
              <option value="active">Status: active</option>
              <option value="all">Status: all</option>
              {(Object.keys(LIFECYCLE_LABEL) as Lifecycle[]).map((s) => <option key={s} value={s}>{LIFECYCLE_LABEL[s]}</option>)}
            </Select>
            <label className="flex items-center gap-2 text-sm">
              <input type="checkbox" className="size-4 accent-primary" checked={grading} onChange={(e) => setGrading(e.target.checked)} /> Needs grading
            </label>
          </div>
          <div className="overflow-x-auto rounded-lg border border-border bg-card shadow-sm">
            <Table>
              <TableHeader>
                <TableRow className="hover:bg-transparent">
                  <TableHead>Assignment</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Deadline</TableHead>
                  <TableHead className="text-right">Marks</TableHead>
                  <TableHead>Submitted</TableHead>
                  <TableHead className="text-right">Late</TableHead>
                  <TableHead className="text-right">To grade</TableHead>
                  <TableHead className="text-right">Avg. marks</TableHead>
                  <TableHead><span className="sr-only">Actions</span></TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {rows.length === 0 && (
                  <TableRow className="hover:bg-transparent"><TableCell colSpan={9} className="py-10 text-center text-sm text-muted-foreground">No assignments match these filters.</TableCell></TableRow>
                )}
                {rows.map((a) => {
                  const live = a.status === "published" || a.status === "closed";
                  const left = a.status === "published" ? timeLeft(a.dueAt) : null;
                  return (
                    <TableRow key={a.id}>
                      <TableCell className="max-w-72">
                        <p className="truncate font-medium">{a.title}</p>
                        <p className="truncate text-xs text-muted-foreground">
                          {[a.allowText && "text", a.allowFile && "files"].filter(Boolean).join(" + ")}
                          {a.rubric.length > 0 ? " · rubric" : ""}{a.allowLate ? " · late OK" : ""}{a.allowResubmission ? " · resubmit" : ""}
                          {a.resources.length > 0 && (
                            <> · <button type="button" className="underline-offset-2 hover:underline" onClick={() => openFile(`/courses/${courseId}/files/${a.resources[0].id}/access`).catch((e) => toast.error(errorMessage(e)))}>{a.resources.length} reference file{a.resources.length > 1 ? "s" : ""}</button></>
                          )}
                        </p>
                      </TableCell>
                      <TableCell>
                        <LifecycleBadge status={a.status} />
                        {a.status === "scheduled" && <p className="mt-1 text-xs text-muted-foreground">{fmtDateTime(a.publishAt)}</p>}
                      </TableCell>
                      <TableCell className="whitespace-nowrap">
                        <p className="text-sm">{a.dueAt ? fmtDateTime(a.dueAt) : "No deadline"}</p>
                        {left && <p className={left.overdue ? "text-xs text-danger-text" : "text-xs text-muted-foreground"}>{left.text}</p>}
                      </TableCell>
                      <TableCell className="text-right tabular-nums">{a.maxMarks}</TableCell>
                      <TableCell>{live ? <Progress value={a.submitted ?? 0} total={a.enrolled ?? 0} /> : <span className="text-muted-foreground">—</span>}</TableCell>
                      <TableCell className="text-right tabular-nums">{live ? a.late ?? 0 : "—"}</TableCell>
                      <TableCell className="text-right tabular-nums">{live ? a.pendingEvaluation ?? 0 : "—"}</TableCell>
                      <TableCell className="text-right tabular-nums">{live && a.averageMarks != null ? a.averageMarks : "—"}</TableCell>
                      <TableCell>
                        <div className="flex items-center justify-end gap-1">
                          {(live || a.status === "archived") && canManage && (
                            <Button asChild size="sm" variant="outline">
                              <Link to={`/app/lms/courses/${courseId}/assignments/${a.id}/submissions`}><Users /> Submissions</Link>
                            </Button>
                          )}
                          {actions(a)}
                        </div>
                      </TableCell>
                    </TableRow>
                  );
                })}
              </TableBody>
            </Table>
          </div>
        </>
      )}

      <AssignmentDialog courseId={courseId} editing={form?.editing ?? null} open={!!form} onClose={() => setForm(null)} onSaved={refresh} />
      <LifecycleDialog kind={dialog?.kind ?? null} assignment={dialog?.a ?? null} onClose={() => setDialog(null)} onDone={refresh} />
      <HistoryDialog assignment={history} onClose={() => setHistory(null)} />
      <ConfirmDialog
        open={!!confirm}
        title={confirm ? CONFIRM_COPY[confirm.kind].title : ""}
        description={confirm ? CONFIRM_COPY[confirm.kind].text : ""}
        confirmLabel={confirm ? CONFIRM_COPY[confirm.kind].cta : "Confirm"}
        destructive={confirm ? CONFIRM_COPY[confirm.kind].destructive : false}
        loading={run.isPending}
        onConfirm={() => confirm && run.mutate(confirm)}
        onOpenChange={(o) => !o && setConfirm(null)}
      />
    </div>
  );
}
