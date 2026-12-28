import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Archive, Ban, MoreHorizontal, Pencil, Plus, Trash2, Undo2 } from "lucide-react";
import * as React from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { toast } from "sonner";
import { ConfirmDialog, PageHeader, SearchBox } from "@/components/app/Common";
import { EmptyState, ErrorState } from "@/components/app/States";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle,
} from "@/components/ui/dialog";
import { Input, Label, Select } from "@/components/ui/form-controls";
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator, DropdownMenuTrigger } from "@/components/ui/dropdown-menu";
import { Skeleton } from "@/components/ui/skeleton";
import { api, errorMessage } from "@/lib/api";
import { P } from "@/lib/permissions";
import { useAuth } from "@/stores/authStore";
import { ACTION_DONE, ACTION_LABEL, ACTION_TITLE, actionDescription, blockedReason, type AssessmentAction } from "./assessmentActions";
import { AssessmentStatusBadge } from "./AssessmentStatusBadge";
import type { AssessmentDetail, AssessmentSummary, Preset } from "./types";

export function usePresets() {
  return useQuery({
    queryKey: ["assessments", "presets"],
    staleTime: 10 * 60_000,
    queryFn: async () => (await api.get<Preset[]>("/assessments/presets")).data,
  });
}

function fmtWindow(a: AssessmentSummary) {
  const f = (s?: string | null) => (s ? new Date(s).toLocaleString([], { dateStyle: "medium", timeStyle: "short" }) : null);
  const o = f(a.openAt), c = f(a.closeAt);
  if (!o && !c) return "Always open";
  return `${o ?? "Anytime"} → ${c ?? "No close date"}`;
}

/** Where an assessment opens: inside its course when it has one, else the standalone editor. */
export const editorPath = (a: { id: string; courseId?: string | null }) =>
  a.courseId ? `/app/lms/courses/${a.courseId}/assessments/${a.id}` : `/app/lms/assessments/${a.id}`;

export function NewAssessmentDialog({
  open, onClose, defaultCourseId, fixedCourse,
}: { open: boolean; onClose: () => void; defaultCourseId: string; fixedCourse?: boolean }) {
  const nav = useNavigate();
  const qc = useQueryClient();
  const presets = usePresets();
  const [title, setTitle] = React.useState("");
  const [atype, setAtype] = React.useState("graded_quiz");
  const [courseId, setCourseId] = React.useState("");
  const [error, setError] = React.useState<string | null>(null);
  const courses = useQuery({
    queryKey: ["/courses", "assessment-picker"],
    enabled: open && !fixedCourse,
    queryFn: async () =>
      (await api.get<{ id: string; title: string; code?: string }[]>("/courses", { pageSize: 200 })).data,
  });
  React.useEffect(() => {
    if (open) { setTitle(""); setAtype("graded_quiz"); setCourseId(defaultCourseId); setError(null); }
  }, [open, defaultCourseId]);
  const hint = presets.data?.find((p) => p.atype === atype)?.hint;
  const create = useMutation({
    mutationFn: async () =>
      (await api.post<AssessmentDetail>("/assessments", {
        title: title.trim(), atype, courseId: courseId || undefined,
      })).data,
    onSuccess: (a) => {
      toast.success("Draft created. Now add questions and choose who can take it.");
      void qc.invalidateQueries({ queryKey: ["assessments"] });
      onClose();
      nav(editorPath(a));
    },
    onError: (e) => setError(errorMessage(e)),
  });
  return (
    <Dialog open={open} onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="max-w-md">
        <DialogHeader><DialogTitle>New assessment</DialogTitle></DialogHeader>
        <div className="space-y-3">
          <div className="space-y-1.5">
            <Label htmlFor="as-title">Title</Label>
            <Input id="as-title" value={title} maxLength={200} onChange={(e) => setTitle(e.target.value)} placeholder="e.g. Aptitude Test 1" />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="as-type">Type</Label>
            <Select id="as-type" value={atype} onChange={(e) => setAtype(e.target.value)}>
              {(presets.data ?? []).map((p) => <option key={p.atype} value={p.atype}>{p.label}</option>)}
            </Select>
            {hint && <p className="text-xs text-muted-foreground">{hint} The type only pre-fills the settings; you can change every one of them.</p>}
          </div>
          {fixedCourse ? (
            <p className="rounded-md border border-border bg-muted/40 px-3 py-2 text-sm">
              This assessment will be linked to this course, so it can only be offered to batches or sections that already have the course.
            </p>
          ) : (
            <div className="space-y-1.5">
              <Label htmlFor="as-course">Course</Label>
              <Select id="as-course" value={courseId} onChange={(e) => setCourseId(e.target.value)}>
                <option value="">Standalone (not tied to a course)</option>
                {(courses.data ?? []).map((c) => <option key={c.id} value={c.id}>{c.code ? `${c.code} · ` : ""}{c.title}</option>)}
              </Select>
              <p className="text-xs text-muted-foreground">A course-linked assessment can only be offered to batches or sections that already have the course. This cannot be changed later.</p>
            </div>
          )}
          {error && <p role="alert" className="text-sm text-danger-text">{error}</p>}
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>Cancel</Button>
          <Button loading={create.isPending} disabled={!title.trim()} onClick={() => { setError(null); create.mutate(); }}>Create draft</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

/** Filters + list. `courseScoped` = shown inside a course tab (only that course's assessments). */
export function AssessmentList({ courseId, courseScoped, onCreate }: { courseId: string; courseScoped?: boolean; onCreate: () => void }) {
  const can = useAuth((s) => s.can);
  const [q, setQ] = React.useState("");
  const [status, setStatus] = React.useState("");
  const [atype, setAtype] = React.useState("");
  const [scope, setScope] = React.useState<"all" | "standalone">("all");
  const presets = usePresets();
  const typeName = (t: string) => presets.data?.find((p) => p.atype === t)?.label ?? t;
  const nav = useNavigate();
  const qc = useQueryClient();
  const canManage = can(P.ASSESSMENT_MANAGE);
  const [pending, setPending] = React.useState<{ what: AssessmentAction; a: AssessmentSummary } | null>(null);
  const run = useMutation({
    mutationFn: async ({ what, a }: { what: AssessmentAction; a: AssessmentSummary }) => {
      if (what === "delete") await api.del(`/assessments/${a.id}`);
      else await api.post(`/assessments/${a.id}/${what}`, { version: a.version });
    },
    onSuccess: (_d, { what, a }) => {
      toast.success(ACTION_DONE[what]);
      setPending(null);
      void qc.invalidateQueries({ queryKey: ["assessments"] });
      if (what === "unpublish") nav(editorPath(a)); // straight to the editor: that is why you unpublished
    },
    onError: (e) => {
      setPending(null);
      toast.error(errorMessage(e));
      void qc.invalidateQueries({ queryKey: ["assessments"] });
    },
  });
  /** One menu entry: runs after a confirmation, or shows why it is unavailable. */
  const entry = (what: AssessmentAction, a: AssessmentSummary, icon: React.ReactNode, destructive?: boolean) => {
    const why = blockedReason(what, a);
    return (
      <DropdownMenuItem key={what} destructive={destructive} disabled={!!why} title={why ?? undefined} onSelect={() => setPending({ what, a })}>
        {icon}
        {ACTION_LABEL[what]}
        {why && (a.attemptCount ?? 0) > 0 && (what === "unpublish" || what === "delete") && <span className="ml-1 text-xs text-muted-foreground">(has attempts)</span>}
      </DropdownMenuItem>
    );
  };

  const list = useQuery({
    queryKey: ["assessments", "list", { q, status, atype, scope, courseId }],
    queryFn: async () =>
      (await api.get<AssessmentSummary[]>("/assessments", {
        pageSize: 100, q: q || undefined, status: status || undefined, atype: atype || undefined,
        courseId: courseId || undefined, standalone: scope === "standalone" ? "true" : undefined,
      })).data,
  });

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center gap-2">
        <SearchBox value={q} onChange={setQ} placeholder="Search by title" />
        <Select aria-label="Status" className="w-40" value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="">Not archived</option>
          <option value="draft">Draft</option>
          <option value="published">Published</option>
          <option value="closed">Closed</option>
          <option value="archived">Archived</option>
        </Select>
        <Select aria-label="Type" className="w-52" value={atype} onChange={(e) => setAtype(e.target.value)}>
          <option value="">All types</option>
          {(presets.data ?? []).map((p) => <option key={p.atype} value={p.atype}>{p.label}</option>)}
        </Select>
        {!courseScoped && (
          <Select aria-label="Scope" className="w-48" value={scope} onChange={(e) => setScope(e.target.value as "all" | "standalone")}>
            <option value="all">Course-linked and standalone</option>
            <option value="standalone">Standalone only</option>
          </Select>
        )}
        {courseId && !courseScoped && <Badge variant="info">Filtered to one course · <Link className="underline" to="/app/lms/assessments">clear</Link></Badge>}
      </div>

      {list.isLoading ? (
        <div className="space-y-2">{[0, 1, 2].map((i) => <Skeleton key={i} className="h-20 w-full" />)}</div>
      ) : list.isError ? (
        <ErrorState error={list.error} onRetry={() => void list.refetch()} />
      ) : !list.data?.length ? (
        <EmptyState
          title="No assessments yet"
          description={can(P.ASSESSMENT_MANAGE) ? "Create your first assessment. Questions come from your question banks." : "Nothing matches these filters."}
          action={can(P.ASSESSMENT_MANAGE) ? <Button onClick={onCreate}><Plus /> New assessment</Button> : undefined}
        />
      ) : (
        <ul className="space-y-2">
          {list.data.map((a) => (
            <li key={a.id} className="relative">
              <Link
                to={editorPath(a)}
                className={`block rounded-lg border border-border bg-card p-4 shadow-sm transition-colors hover:bg-muted/40 focus-visible:outline-2 focus-visible:outline-ring ${canManage ? "pr-14" : ""}`}
              >
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-medium">{a.title}</span>
                  <AssessmentStatusBadge status={a.status} />
                  <Badge variant="neutral">{typeName(a.atype)}</Badge>
                  {!courseScoped && <Badge variant={a.courseId ? "info" : "primary"}>{a.courseId ? (a.courseTitle ?? "Course") : "Standalone"}</Badge>}
                </div>
                <p className="mt-1.5 text-sm text-muted-foreground">
                  {a.questionCount} question{a.questionCount === 1 ? "" : "s"} · {a.totalMarks} marks ·{" "}
                  {a.durationMinutes ? `${a.durationMinutes} min` : "No time limit"} · {a.audienceCount} batch/section target{a.audienceCount === 1 ? "" : "s"}
                </p>
                <p className="text-xs text-muted-foreground">{fmtWindow(a)}</p>
              </Link>
              {canManage && (
                <div className="absolute right-2 top-3">
                  <DropdownMenu>
                    <DropdownMenuTrigger asChild>
                      <Button variant="ghost" size="icon" aria-label={`Actions for ${a.title}`}><MoreHorizontal /></Button>
                    </DropdownMenuTrigger>
                    <DropdownMenuContent align="end">
                      <DropdownMenuItem onSelect={() => nav(editorPath(a))}><Pencil />{a.status === "draft" ? "Edit" : "Open"}</DropdownMenuItem>
                      {a.status === "published" && entry("unpublish", a, <Undo2 />)}
                      {a.status === "published" && entry("close", a, <Ban />)}
                      {(a.status === "draft" || a.status === "closed") && entry("archive", a, <Archive />)}
                      <DropdownMenuSeparator />
                      {entry("delete", a, <Trash2 />, true)}
                    </DropdownMenuContent>
                  </DropdownMenu>
                </div>
              )}
            </li>
          ))}
        </ul>
      )}

      <ConfirmDialog
        open={pending !== null}
        onOpenChange={(o) => !o && setPending(null)}
        loading={run.isPending}
        destructive={pending?.what === "delete"}
        title={pending ? `${ACTION_TITLE[pending.what].replace("this assessment", `"${pending.a.title}"`)}` : ""}
        description={pending ? actionDescription(pending.what, pending.a.status) : ""}
        confirmLabel={pending ? (pending.what === "unpublish" ? "Unpublish" : ACTION_LABEL[pending.what]) : "Confirm"}
        onConfirm={() => pending && run.mutate(pending)}
      />
    </div>
  );
}

export function AssessmentsPage() {
  const can = useAuth((s) => s.can);
  const [params] = useSearchParams();
  const courseId = params.get("courseId") ?? "";
  const [creating, setCreating] = React.useState(false);
  return (
    <div className="space-y-5">
      <PageHeader
        title="Assessments"
        description="Quizzes, tests and examinations. Build one from your question banks, choose who can take it, then publish. Assignments are separate and unchanged."
        actions={can(P.ASSESSMENT_MANAGE) && (
          <Button onClick={() => setCreating(true)}><Plus /> New assessment</Button>
        )}
      />
      <AssessmentList courseId={courseId} onCreate={() => setCreating(true)} />
      <NewAssessmentDialog open={creating} onClose={() => setCreating(false)} defaultCourseId={courseId} />
    </div>
  );
}
