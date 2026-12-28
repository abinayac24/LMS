import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Archive, CheckCircle2, Lock, Rocket, Save, Trash2, TriangleAlert, Undo2 } from "lucide-react";
import * as React from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { toast } from "sonner";
import { Breadcrumbs, ConfirmDialog, PageHeader } from "@/components/app/Common";
import { MultiSelect, type MultiOption } from "@/components/app/MultiSelect";
import { ErrorState, InlineError } from "@/components/app/States";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input, Label, Select, Textarea } from "@/components/ui/form-controls";
import { Skeleton } from "@/components/ui/skeleton";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { ApiError, api, errorMessage } from "@/lib/api";
import { P } from "@/lib/permissions";
import { useAuth } from "@/stores/authStore";
import { ACTION_DONE, ACTION_LABEL, ACTION_TITLE, actionDescription, blockedReason, type AssessmentAction } from "./assessmentActions";
import { AssessmentStatusBadge } from "./AssessmentStatusBadge";
import { CourseTabs } from "@/features/lms/progress/CourseProgressPage";
import { usePresets } from "./AssessmentsPage";
import { AnalyticsTab } from "./AnalyticsTab";
import { GradingTab } from "./GradingTab";
import { ProctoringTab } from "./ProctoringTab";
import { QuestionsTab } from "./QuestionsTab";
import { REVIEW_LABEL, type AssessmentDetail, type Calculator, type Proctoring, type ReviewPolicy } from "./types";

const KEY = (id: string) => ["assessments", "detail", id];

// "2026-01-05T09:30:00Z" <-> the value of <input type="datetime-local"> (browser local time)
const toLocalInput = (iso?: string | null) => {
  if (!iso) return "";
  const d = new Date(iso);
  const p = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}T${p(d.getHours())}:${p(d.getMinutes())}`;
};
const fromLocalInput = (v: string) => (v ? new Date(v).toISOString() : null);

function Check({ id, label, checked, disabled, onChange, hint }: {
  id: string; label: string; checked: boolean; disabled?: boolean; onChange: (v: boolean) => void; hint?: string;
}) {
  return (
    <label htmlFor={id} className="flex items-start gap-2 text-sm">
      <input id={id} type="checkbox" className="mt-0.5 size-4" checked={checked} disabled={disabled} onChange={(e) => onChange(e.target.checked)} />
      <span>{label}{hint && <span className="block text-xs text-muted-foreground">{hint}</span>}</span>
    </label>
  );
}

// ---------------------------------------------------------------------------- settings
function SettingsTab({ detail, canEdit }: { detail: AssessmentDetail; canEdit: boolean }) {
  const qc = useQueryClient();
  const presets = usePresets();
  const draft = detail.status === "draft";
  const readOnly = !canEdit || detail.status === "closed" || detail.status === "archived";
  const lockSensitive = readOnly || !draft; // duration, marking, calculator, shuffling, proctoring
  const init = React.useCallback(() => ({
    title: detail.title,
    instructions: detail.instructions ?? "",
    openAt: toLocalInput(detail.openAt),
    closeAt: toLocalInput(detail.closeAt),
    duration: detail.durationMinutes != null ? String(detail.durationMinutes) : "",
    maxAttempts: String(detail.maxAttempts),
    passPercent: detail.passPercent != null ? String(detail.passPercent) : "",
    negative: String(Math.round(detail.negativeMarking * 100)),
    calculator: detail.calculator as Calculator,
    shuffleQuestions: detail.shuffleQuestions,
    shuffleOptions: detail.shuffleOptions,
    allowBackSections: !!detail.allowBackSections,
    review: detail.reviewPolicy as ReviewPolicy,
    proctoring: detail.proctoring as Proctoring,
  }), [detail]);
  const [f, setF] = React.useState(init);
  const [error, setError] = React.useState<string | null>(null);
  React.useEffect(() => setF(init()), [init]);
  const set = <K extends keyof ReturnType<typeof init>>(k: K, v: ReturnType<typeof init>[K]) => setF((x) => ({ ...x, [k]: v }));
  const setProc = (p: Partial<Proctoring>) => setF((x) => ({ ...x, proctoring: { ...x.proctoring, ...p } }));

  const applyPreset = () => {
    const d = presets.data?.find((p) => p.atype === detail.atype)?.defaults;
    if (!d) return;
    setF((x) => ({
      ...x,
      duration: d.durationMinutes != null ? String(d.durationMinutes) : "",
      maxAttempts: String(d.maxAttempts),
      passPercent: d.passPercent != null ? String(d.passPercent) : "",
      negative: String(Math.round(d.negativeMarking * 100)),
      calculator: d.calculator, shuffleQuestions: d.shuffleQuestions, shuffleOptions: d.shuffleOptions,
      allowBackSections: !!d.allowBackSections, review: d.reviewPolicy, proctoring: d.proctoring,
    }));
  };

  const save = useMutation({
    mutationFn: async () =>
      (await api.patch<AssessmentDetail>(`/assessments/${detail.id}`, {
        title: f.title.trim(),
        instructions: f.instructions.trim() || null,
        openAt: fromLocalInput(f.openAt),
        closeAt: fromLocalInput(f.closeAt),
        durationMinutes: f.duration.trim() ? Number(f.duration) : null,
        maxAttempts: Number(f.maxAttempts) || 1,
        passPercent: f.passPercent.trim() ? Number(f.passPercent) : null,
        negativeMarking: (Number(f.negative) || 0) / 100,
        calculator: f.calculator,
        shuffleQuestions: f.shuffleQuestions,
        shuffleOptions: f.shuffleOptions,
        allowBackSections: f.allowBackSections,
        reviewPolicy: f.review,
        proctoring: f.proctoring,
        version: detail.version,
      })).data,
    onSuccess: (d) => {
      qc.setQueryData(KEY(detail.id), d);
      void qc.invalidateQueries({ queryKey: ["assessments", "list"] });
      setError(null);
      toast.success("Settings saved");
    },
    onError: (e) => setError(errorMessage(e)),
  });

  const dis = readOnly;
  const sens = lockSensitive;
  return (
    <div className="space-y-6">
      {!draft && detail.status === "published" && (
        <p className="flex items-center gap-2 rounded-md border border-border bg-muted/40 px-3 py-2 text-sm text-muted-foreground">
          <Lock className="size-4" aria-hidden /> Duration, marking, calculator, shuffling, going back to sections and proctoring are locked after publishing. Title, instructions, schedule, attempts and answer review can still change.
        </p>
      )}
      <section className="space-y-3 rounded-lg border border-border bg-card p-4">
        <h3 className="font-medium">Basics</h3>
        <div className="space-y-1.5">
          <Label htmlFor="s-title">Title</Label>
          <Input id="s-title" disabled={dis} value={f.title} maxLength={200} onChange={(e) => set("title", e.target.value)} />
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="s-ins">Instructions for students</Label>
          <Textarea id="s-ins" disabled={dis} rows={4} value={f.instructions} maxLength={8000} onChange={(e) => set("instructions", e.target.value)} placeholder="Shown before the student starts. Markdown is supported." />
        </div>
      </section>

      <section className="space-y-3 rounded-lg border border-border bg-card p-4">
        <h3 className="font-medium">Schedule and attempts</h3>
        <div className="grid gap-3 sm:grid-cols-2">
          <div className="space-y-1.5">
            <Label htmlFor="s-open">Opens</Label>
            <Input id="s-open" type="datetime-local" disabled={dis} value={f.openAt} onChange={(e) => set("openAt", e.target.value)} />
            <p className="text-xs text-muted-foreground">Leave empty to open as soon as it is published.</p>
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="s-close">Closes</Label>
            <Input id="s-close" type="datetime-local" disabled={dis} value={f.closeAt} onChange={(e) => set("closeAt", e.target.value)} />
            <p className="text-xs text-muted-foreground">Attempts in progress end at this time at the latest.</p>
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="s-dur">Time limit (minutes)</Label>
            <Input id="s-dur" type="number" min={1} max={1440} disabled={sens} value={f.duration} onChange={(e) => set("duration", e.target.value)} placeholder="No limit" />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="s-att">Attempts allowed</Label>
            <Input id="s-att" type="number" min={1} max={20} disabled={dis} value={f.maxAttempts} onChange={(e) => set("maxAttempts", e.target.value)} />
          </div>
        </div>
      </section>

      <section className="space-y-3 rounded-lg border border-border bg-card p-4">
        <h3 className="font-medium">Marking</h3>
        <div className="grid gap-3 sm:grid-cols-2">
          <div className="space-y-1.5">
            <Label htmlFor="s-pass">Pass mark (%)</Label>
            <Input id="s-pass" type="number" min={0} max={100} disabled={sens} value={f.passPercent} onChange={(e) => set("passPercent", e.target.value)} placeholder="No pass mark" />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="s-neg">Negative marking (% of a question’s marks lost for a wrong answer)</Label>
            <Input id="s-neg" type="number" min={0} max={100} disabled={sens} value={f.negative} onChange={(e) => set("negative", e.target.value)} />
            <p className="text-xs text-muted-foreground">0 = none. 25 means a wrong 4-mark answer costs 1 mark. Unanswered questions never lose marks.</p>
          </div>
        </div>
      </section>

      <section className="space-y-3 rounded-lg border border-border bg-card p-4">
        <h3 className="font-medium">Student experience</h3>
        <div className="grid gap-3 sm:grid-cols-2">
          <div className="space-y-1.5">
            <Label htmlFor="s-calc">Calculator</Label>
            <Select id="s-calc" disabled={sens} value={f.calculator} onChange={(e) => set("calculator", e.target.value as Calculator)}>
              <option value="off">Not allowed</option>
              <option value="basic">Basic calculator</option>
              <option value="scientific">Scientific calculator</option>
            </Select>
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="s-rev">Answer review</Label>
            <Select id="s-rev" disabled={dis} value={f.review} onChange={(e) => set("review", e.target.value as ReviewPolicy)}>
              {(Object.keys(REVIEW_LABEL) as ReviewPolicy[]).map((k) => <option key={k} value={k}>{REVIEW_LABEL[k]}</option>)}
            </Select>
          </div>
        </div>
        <div className="grid gap-2 sm:grid-cols-2">
          <Check id="s-shq" label="Shuffle question order" disabled={sens} checked={f.shuffleQuestions} onChange={(v) => set("shuffleQuestions", v)} />
          <Check id="s-sho" label="Shuffle answer options" disabled={sens} checked={f.shuffleOptions} onChange={(v) => set("shuffleOptions", v)} />
        </div>
        <Check
          id="s-bks" label="Allow going back to previous sections (timed sections)" disabled={sens}
          checked={f.allowBackSections} onChange={(v) => set("allowBackSections", v)}
          hint="Only matters when a section or a question has a time limit. Off (default): a section locks for good once the student moves on. On: the student can return to an earlier section until that section's own time is up (a section without a limit stays open until the whole assessment ends). Section timers keep running meanwhile. Going back to earlier questions inside a section is set per section on the Questions tab."
        />
      </section>

      <section className="space-y-3 rounded-lg border border-border bg-card p-4">
        <h3 className="font-medium">Proctoring (browser only)</h3>
        <p className="text-xs text-muted-foreground">
          No camera or microphone is used. These checks watch the browser and are a deterrent, not a guarantee. They take effect when students sit the assessment.
        </p>
        <Check id="p-on" label="Turn proctoring on" disabled={sens} checked={f.proctoring.enabled} onChange={(v) => setProc({ enabled: v })} />
        <div className="grid gap-2 pl-6 sm:grid-cols-2">
          <Check id="p-fs" label="Require full screen" disabled={sens || !f.proctoring.enabled} checked={f.proctoring.fullscreen} onChange={(v) => setProc({ fullscreen: v })} />
          <Check id="p-tab" label="Detect tab or window switching" disabled={sens || !f.proctoring.enabled} checked={f.proctoring.detectTabSwitch} onChange={(v) => setProc({ detectTabSwitch: v })} />
          <Check id="p-cp" label="Block copy, cut and paste" disabled={sens || !f.proctoring.enabled} checked={f.proctoring.blockClipboard} onChange={(v) => setProc({ blockClipboard: v })} />
          <Check id="p-cm" label="Block right-click menu" disabled={sens || !f.proctoring.enabled} checked={f.proctoring.blockContextMenu} onChange={(v) => setProc({ blockContextMenu: v })} />
        </div>
        <div className="max-w-xs space-y-1.5 pl-6">
          <Label htmlFor="p-max">Auto-submit after this many violations</Label>
          <Input id="p-max" type="number" min={1} max={20} disabled={sens || !f.proctoring.enabled} value={f.proctoring.maxViolations} onChange={(e) => setProc({ maxViolations: Math.min(20, Math.max(1, Number(e.target.value) || 1)) })} />
        </div>
      </section>

      <InlineError message={error} />
      {canEdit && !readOnly && (
        <div className="flex flex-wrap gap-2">
          <Button loading={save.isPending} disabled={!f.title.trim()} onClick={() => { setError(null); save.mutate(); }}><Save /> Save settings</Button>
          {draft && <Button variant="outline" onClick={applyPreset}>Reset to {presets.data?.find((p) => p.atype === detail.atype)?.label ?? "type"} defaults</Button>}
        </div>
      )}
    </div>
  );
}

// ---------------------------------------------------------------------------- audience
interface Row { id: string; name: string; status?: string; batchId?: string }

function AudienceTab({ detail, canEdit }: { detail: AssessmentDetail; canEdit: boolean }) {
  const qc = useQueryClient();
  const locked = !canEdit || detail.status === "closed" || detail.status === "archived";
  const [batches, setBatches] = React.useState<Set<string>>(new Set(detail.audience.batchIds));
  const [sections, setSections] = React.useState<Set<string>>(new Set(detail.audience.sectionIds));
  const [error, setError] = React.useState<string | null>(null);
  React.useEffect(() => {
    setBatches(new Set(detail.audience.batchIds));
    setSections(new Set(detail.audience.sectionIds));
  }, [detail.audience]);

  const linked = !!detail.courseId;
  const course = useQuery({
    queryKey: ["/courses", detail.courseId, "assignments"],
    enabled: linked,
    queryFn: async () => (await api.get<{ batches?: Row[]; sections?: Row[]; batchIds: string[] }>(`/courses/${detail.courseId}/assignments`)).data,
  });
  const allBatches = useQuery({
    queryKey: ["/batches", "assessment-audience"],
    queryFn: async () => (await api.get<Row[]>("/batches", { pageSize: 200, status: "active" })).data,
  });
  const allSections = useQuery({
    queryKey: ["/sections", "assessment-audience"],
    queryFn: async () => (await api.get<Row[]>("/sections", { pageSize: 200, status: "active" })).data,
  });

  const batchName = new Map<string, string>();
  for (const b of allBatches.data ?? []) batchName.set(b.id, b.name);
  for (const b of detail.audience.batches) batchName.set(b.id, b.name);

  const courseBatchIds = new Set(course.data?.batchIds ?? []);
  const batchOptions: MultiOption[] = (linked ? (course.data?.batches ?? []) : (allBatches.data ?? []))
    .filter((b) => b.status === undefined || b.status === "active" || batches.has(b.id))
    .map((b) => ({ value: b.id, label: b.name, hint: b.status && b.status !== "active" ? b.status : undefined }));

  const sectionSource: Row[] = linked
    ? [
        ...(course.data?.sections ?? []).map((s) => ({ ...s, name: s.name })),
        // sections of a batch the course is assigned to as a whole are also valid
        ...(allSections.data ?? []).filter((s) => s.batchId && courseBatchIds.has(s.batchId)),
      ]
    : (allSections.data ?? []);
  const seen = new Set<string>();
  const sectionOptions: MultiOption[] = sectionSource
    .filter((s) => (seen.has(s.id) ? false : (seen.add(s.id), true)))
    .map((s) => ({
      value: s.id,
      label: s.name.includes(" / ") ? s.name : `${s.batchId ? (batchName.get(s.batchId) ?? "Batch") + " / " : ""}${s.name}`,
    }));
  for (const s of detail.audience.sections) {
    if (!seen.has(s.id)) sectionOptions.push({ value: s.id, label: s.name, hint: s.status !== "active" ? s.status : undefined });
  }

  const dirty =
    batches.size !== detail.audience.batchIds.length || sections.size !== detail.audience.sectionIds.length ||
    detail.audience.batchIds.some((i) => !batches.has(i)) || detail.audience.sectionIds.some((i) => !sections.has(i));

  const save = useMutation({
    mutationFn: async () => (await api.put(`/assessments/${detail.id}/audience`, { batchIds: [...batches], sectionIds: [...sections] })).data,
    onSuccess: () => {
      toast.success("Audience saved");
      setError(null);
      void qc.invalidateQueries({ queryKey: ["assessments"] });
    },
    onError: (e) => setError(errorMessage(e)),
  });

  return (
    <div className="space-y-4">
      <p className="text-sm text-muted-foreground">
        {linked
          ? "This assessment belongs to a course, so it can only be offered to batches and sections that already have that course."
          : "This is a standalone assessment. Choose any batches or sections of your institution."}{" "}
        A batch with nothing else ticked means every section of it. Students see it only while they are actively enrolled.
      </p>
      {linked && course.data && !batchOptions.length && !sectionOptions.length && (
        <p className="rounded-md border border-warning/40 bg-warning-subtle px-3 py-2 text-sm">
          The course is not assigned to any batch or section yet. Assign the course first under Courses → Audience.
        </p>
      )}
      <div className="grid gap-4 sm:grid-cols-2">
        <MultiSelect label="Batches" options={batchOptions} selected={batches} onChange={setBatches} placeholder="Choose batches" emptyText="No batches available" disabled={locked} />
        <MultiSelect label="Sections" options={sectionOptions} selected={sections} onChange={setSections} placeholder="Choose sections" emptyText="No sections available" disabled={locked} />
      </div>
      <InlineError message={error} />
      {!locked && <Button loading={save.isPending} disabled={!dirty} onClick={() => { setError(null); save.mutate(); }}><Save /> Save audience</Button>}
    </div>
  );
}

// ---------------------------------------------------------------------------- page
export function AssessmentEditorPage() {
  const { assessmentId = "", courseId: routeCourseId = "" } = useParams();
  const inCourse = !!routeCourseId;
  const listPath = inCourse ? `/app/lms/courses/${routeCourseId}/assessments` : "/app/lms/assessments";
  const courseInfo = useQuery({
    queryKey: ["/courses", routeCourseId, "outline"],
    enabled: inCourse,
    queryFn: async () => (await api.get<{ courseTitle: string; courseCode: string }>(`/courses/${routeCourseId}/outline`)).data,
  });
  const nav = useNavigate();
  const qc = useQueryClient();
  const can = useAuth((s) => s.can);
  const canEdit = can(P.ASSESSMENT_MANAGE);
  const presets = usePresets();
  const [confirm, setConfirm] = React.useState<null | AssessmentAction>(null);
  const [actionError, setActionError] = React.useState<string[] | null>(null);

  const q = useQuery({
    queryKey: KEY(assessmentId),
    queryFn: async () => (await api.get<AssessmentDetail>(`/assessments/${assessmentId}`)).data,
  });

  const act = useMutation({
    mutationFn: async (what: AssessmentAction) => {
      const d = q.data!;
      if (what === "delete") { await api.del(`/assessments/${d.id}`); return null; }
      return (await api.post<AssessmentDetail>(`/assessments/${d.id}/${what}`, { version: d.version })).data;
    },
    onSuccess: (d, what) => {
      void qc.invalidateQueries({ queryKey: ["assessments", "list"] });
      setConfirm(null);
      if (what === "delete") { toast.success(ACTION_DONE.delete); nav(listPath); return; }
      qc.setQueryData(KEY(assessmentId), d);
      toast.success(ACTION_DONE[what]);
    },
    onError: (e) => {
      setConfirm(null);
      const details = e instanceof ApiError ? e.details : undefined;
      setActionError(details?.length ? details.map((x) => x.message ?? "") : [errorMessage(e)]);
      void qc.invalidateQueries({ queryKey: KEY(assessmentId) });
    },
  });

  if (q.isLoading) return <div className="space-y-3"><Skeleton className="h-10 w-72" /><Skeleton className="h-64 w-full" /></div>;
  if (q.isError || !q.data) return <ErrorState error={q.error} onRetry={() => void q.refetch()} />;
  const d = q.data;
  const draft = d.status === "draft";
  const typeName = presets.data?.find((p) => p.atype === d.atype)?.label ?? d.atype;

  return (
    <div className="space-y-5">
      <Breadcrumbs
        items={inCourse
          ? [{ label: "Courses", to: "/app/lms/courses" }, { label: courseInfo.data?.courseCode ?? "Course" }, { label: "Assessments", to: listPath }, { label: d.title }]
          : [{ label: "Assessments", to: listPath }, { label: d.title }]}
      />
      <PageHeader
        title={d.title}
        description={`${typeName} · ${d.courseId ? `Course: ${d.courseTitle ?? ""}` : "Standalone"} · ${d.questionCount} questions · ${d.totalMarks} marks`}
        actions={canEdit && (
          <>
            {draft && <Button onClick={() => { setActionError(null); setConfirm("publish"); }}><Rocket /> Publish</Button>}
            {d.status === "published" && <Button variant="outline" onClick={() => setConfirm("close")}>Close assessment</Button>}
            {(draft || d.status === "closed") && <Button variant="outline" onClick={() => setConfirm("archive")}><Archive /> Archive</Button>}
            {d.status === "published" && !blockedReason("unpublish", d) && <Button variant="outline" onClick={() => { setActionError(null); setConfirm("unpublish"); }}><Undo2 /> Unpublish to edit</Button>}
            {!blockedReason("delete", d) && <Button variant="outline" onClick={() => setConfirm("delete")}><Trash2 /> Delete</Button>}
          </>
        )}
      />
      {inCourse && <CourseTabs courseId={routeCourseId} />}
      <div className="flex flex-wrap items-center gap-2">
        <AssessmentStatusBadge status={d.status} />
        {d.courseId && !inCourse && <Link className="text-sm text-primary underline" to={`/app/lms/courses/${d.courseId}/assessments`}>More in this course</Link>}
      </div>

      {draft && (
        d.issues.length ? (
          <div className="rounded-lg border border-warning/40 bg-warning-subtle p-4">
            <p className="flex items-center gap-2 font-medium"><TriangleAlert className="size-4" aria-hidden /> Not ready to publish yet</p>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-sm">{d.issues.map((m) => <li key={m}>{m}</li>)}</ul>
          </div>
        ) : (
          <p className="flex items-center gap-2 rounded-lg border border-success/40 bg-success-subtle px-4 py-3 text-sm">
            <CheckCircle2 className="size-4" aria-hidden /> Ready to publish. Publishing pins the questions so the paper can no longer change.
          </p>
        )
      )}
      {d.status === "published" && (
        (d.attemptCount ?? 0) > 0 ? (
          <p className="flex items-start gap-2 rounded-lg border border-border bg-muted/40 px-4 py-3 text-sm">
            <Lock className="mt-0.5 size-4 shrink-0" aria-hidden />
            <span>
              {d.attemptCount} attempt{d.attemptCount === 1 ? "" : "s"} started, so the questions, duration, marking, calculator, shuffling and proctoring are locked.
              You can still change the title, instructions, window, maximum attempts, review policy and audience. To stop new attempts use Close assessment; results are always kept.
            </span>
          </p>
        ) : (
          <p className="flex items-start gap-2 rounded-lg border border-border bg-muted/40 px-4 py-3 text-sm">
            <Lock className="mt-0.5 size-4 shrink-0" aria-hidden />
            <span>The questions are locked while published. Nobody has started it yet, so you can use <strong>Unpublish to edit</strong> to change anything, then publish again.</span>
          </p>
        )
      )}
      {actionError && (
        <div role="alert" className="rounded-lg border border-danger/30 bg-danger-subtle p-4 text-sm text-danger-text">
          <p className="font-medium">That did not work</p>
          <ul className="mt-1 list-disc pl-5">{actionError.map((m) => <li key={m}>{m}</li>)}</ul>
        </div>
      )}

      <Tabs defaultValue="questions">
        <TabsList>
          <TabsTrigger value="questions">Questions <Badge variant="neutral" className="ml-1.5">{d.questionCount}</Badge></TabsTrigger>
          <TabsTrigger value="settings">Settings</TabsTrigger>
          <TabsTrigger value="audience">Audience <Badge variant="neutral" className="ml-1.5">{d.audienceCount}</Badge></TabsTrigger>
          {!draft && can(P.ASSESSMENT_READ) && <TabsTrigger value="grading">Grading &amp; results</TabsTrigger>}
          {!draft && can(P.ASSESSMENT_READ) && <TabsTrigger value="proctoring">Proctoring report</TabsTrigger>}
          {!draft && can(P.ASSESSMENT_READ) && <TabsTrigger value="analytics">Analytics</TabsTrigger>}
        </TabsList>
        <TabsContent value="questions" className="pt-4"><QuestionsTab detail={d} editable={draft && canEdit} /></TabsContent>
        <TabsContent value="settings" className="pt-4"><SettingsTab detail={d} canEdit={canEdit} /></TabsContent>
        <TabsContent value="audience" className="pt-4"><AudienceTab detail={d} canEdit={canEdit} /></TabsContent>
        {!draft && <TabsContent value="grading" className="pt-4"><GradingTab detail={d} /></TabsContent>}
        {!draft && <TabsContent value="proctoring" className="pt-4"><ProctoringTab detail={d} /></TabsContent>}
        {!draft && can(P.ASSESSMENT_READ) && <TabsContent value="analytics" className="pt-4"><AnalyticsTab detail={d} /></TabsContent>}
      </Tabs>

      <ConfirmDialog
        open={confirm !== null}
        onOpenChange={(o) => !o && setConfirm(null)}
        loading={act.isPending}
        destructive={confirm === "delete"}
        title={ACTION_TITLE[confirm ?? "publish"]}
        description={actionDescription(confirm ?? "publish", d.status)}
        confirmLabel={ACTION_LABEL[confirm ?? "publish"].replace(" to edit", "")}
        onConfirm={() => confirm && act.mutate(confirm)}
      />
    </div>
  );
}
