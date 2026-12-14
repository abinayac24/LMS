import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ExternalLink, History, Save, Send, Undo2 } from "lucide-react";
import * as React from "react";
import { toast } from "sonner";
import { ConfirmDialog, FieldShell } from "@/components/app/Common";
import { ErrorState } from "@/components/app/States";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle,
} from "@/components/ui/dialog";
import { Input, Select, Textarea } from "@/components/ui/form-controls";
import { Skeleton } from "@/components/ui/skeleton";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
  LESSON_TYPE_LABEL, STATE_LABEL, type FileAccess, type LessonDetail, type LessonType, type Resource, type Revision,
} from "@/features/lms/builder/builderTypes";
import { MarkdownEditor } from "@/features/lms/builder/MarkdownEditor";
import { MarkdownView, embeddedImageIds } from "@/features/lms/builder/MarkdownView";
import { FileResourceView } from "@/features/lms/builder/FileResourceView";
import { isHttpUrl, ResourceEditor } from "@/features/lms/builder/ResourceEditor";
import { RevisionHistoryDialog } from "@/features/lms/builder/RevisionHistoryDialog";
import { api, ApiError, errorMessage } from "@/lib/api";
import { formatDateTime } from "@/lib/utils";

interface FormState {
  title: string;
  lessonType: LessonType;
  body: string;
  duration: string;
  resources: Resource[];
}

function toForm(rev: Revision | null | undefined): FormState {
  return {
    title: rev?.title ?? "",
    lessonType: rev?.lessonType ?? "text",
    body: rev?.bodyMarkdown ?? "",
    duration: rev?.durationMinutes != null ? String(rev.durationMinutes) : "",
    resources: (rev?.resources ?? []).map((r) => ({
      kind: r.kind, url: r.url, fileId: r.fileId, title: r.title, isPrimary: r.isPrimary,
      isDownloadable: r.isDownloadable, fileName: r.fileName, fileCategory: r.fileCategory,
      fileContentType: r.fileContentType, fileSizeBytes: r.fileSizeBytes, fileStatus: r.fileStatus,
    })),
  };
}

const snapshot = (f: FormState) => JSON.stringify(f);

function problemsOf(error: unknown): string[] {
  if (error instanceof ApiError && error.details.length > 0) return error.details.map((d) => d.message);
  return [errorMessage(error)];
}

export function LessonPreview({
  courseId, title, lessonType, duration, body, resources,
}: {
  courseId: string; title: string; lessonType: LessonType; duration?: string | number | null; body: string;
  resources: Resource[];
}) {
  const imageSource = React.useCallback(
    async (fileId: string) =>
      (await api.post<FileAccess>(`/courses/${courseId}/files/${fileId}/access`, { purpose: "view" })).data.url,
    [courseId],
  );
  // like the learner page: images shown inside the text are not repeated in the materials list
  const embedded = embeddedImageIds(body);
  const shown = resources.filter(
    (r) => r.isPrimary || r.kind !== "file" || !r.fileId || !embedded.has(r.fileId.toLowerCase()),
  );
  return (
    <article className="space-y-4">
      <header className="space-y-1">
        <p className="text-xs uppercase tracking-wide text-muted-foreground">
          {LESSON_TYPE_LABEL[lessonType]}
          {duration ? ` · ${duration} min` : ""}
        </p>
        <h2 className="text-2xl font-semibold">{title || "Untitled lesson"}</h2>
      </header>
      {shown.length > 0 && (
        <ul className="space-y-2">
          {shown.map((r, i) => (
            <li key={i}>
              {r.kind === "file" && r.fileId ? (
                <FileResourceView courseId={courseId} resource={r} />
              ) : (
                <div className="flex items-center gap-2 rounded-md border border-border p-3 text-sm">
                  <ExternalLink className="size-4 text-muted-foreground" aria-hidden />
                  {r.url && isHttpUrl(r.url) ? (
                    <a href={r.url} target="_blank" rel="noopener noreferrer nofollow" className="text-primary underline">
                      {r.title || r.url}
                    </a>
                  ) : (
                    <span>{r.title}</span>
                  )}
                  {r.isPrimary && <Badge variant="primary">Primary</Badge>}
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
      <MarkdownView source={body} imageSource={imageSource} />
    </article>
  );
}

export function LessonEditor({
  courseId, lessonId, canEdit, canPublish, onDirtyChange, onOutlineChange,
}: {
  courseId: string;
  lessonId: string;
  canEdit: boolean;
  canPublish: boolean;
  onDirtyChange: (dirty: boolean) => void;
  onOutlineChange: () => void;
}) {
  const qc = useQueryClient();
  const key = React.useMemo(() => ["/courses", courseId, "lessons", lessonId] as const, [courseId, lessonId]);
  const base = `/courses/${courseId}/lessons/${lessonId}`;

  const lessonQuery = useQuery({
    queryKey: key,
    queryFn: async () => (await api.get<LessonDetail>(base)).data,
    refetchOnWindowFocus: false, // never replace what the author is typing
  });
  const lesson = lessonQuery.data;

  const [form, setForm] = React.useState<FormState>(() => toForm(null));
  const baseline = React.useRef(snapshot(toForm(null)));
  const loadedKey = React.useRef<string>("");
  const [tab, setTab] = React.useState("edit");
  const [historyOpen, setHistoryOpen] = React.useState(false);
  const [publishOpen, setPublishOpen] = React.useState(false);
  const [changeNote, setChangeNote] = React.useState("");
  const [publishProblems, setPublishProblems] = React.useState<string[]>([]);
  const [discardOpen, setDiscardOpen] = React.useState(false);

  const dirty = canEdit && snapshot(form) !== baseline.current;

  const adopt = React.useCallback((next: LessonDetail) => {
    const f = toForm(next.draft ?? next.published);
    baseline.current = snapshot(f);
    loadedKey.current = `${next.id}:${next.version}:${next.draft?.id}:${next.draft?.version}:${next.published?.id}`;
    setForm(f);
  }, []);

  // Load a lesson into the form when it changes; never overwrite unsaved edits of the same lesson.
  React.useEffect(() => {
    if (!lesson) return;
    const k = `${lesson.id}:${lesson.version}:${lesson.draft?.id}:${lesson.draft?.version}:${lesson.published?.id}`;
    if (k === loadedKey.current) return;
    const sameLesson = loadedKey.current.startsWith(`${lesson.id}:`);
    if (!sameLesson || snapshot(form) === baseline.current) adopt(lesson);
  }, [lesson]); // eslint-disable-line react-hooks/exhaustive-deps

  React.useEffect(() => {
    setTab("edit");
    loadedKey.current = "";
  }, [lessonId]);

  React.useEffect(() => {
    onDirtyChange(dirty);
  }, [dirty]); // eslint-disable-line react-hooks/exhaustive-deps
  React.useEffect(() => () => onDirtyChange(false), []); // eslint-disable-line react-hooks/exhaustive-deps

  const set = (patch: Partial<FormState>) => setForm((f) => ({ ...f, ...patch }));

  const validate = (): string | null => {
    if (!form.title.trim()) return "The lesson needs a title.";
    if (form.duration && !/^\d{1,6}$/.test(form.duration)) return "Duration must be a whole number of minutes.";
    for (const r of form.resources) {
      if (!r.title.trim()) return "Every resource needs a title.";
      if (r.kind === "link" && (!r.url || !isHttpUrl(r.url))) return "Every link needs a full http:// or https:// address.";
    }
    return null;
  };

  const store = (next: LessonDetail) => {
    qc.setQueryData(key, next);
    adopt(next);
    qc.invalidateQueries({ queryKey: ["/courses", courseId, "outline"] });
    qc.invalidateQueries({ queryKey: [...key, "revisions"] });
    onOutlineChange();
  };

  const saveMutation = useMutation({
    mutationFn: async () =>
      (
        await api.put<LessonDetail>(`${base}/draft`, {
          title: form.title.trim(),
          lessonType: form.lessonType,
          bodyMarkdown: form.body,
          durationMinutes: form.duration ? Number(form.duration) : null,
          resources: form.resources.map((r) =>
            r.kind === "file"
              ? { kind: "file", fileId: r.fileId, title: r.title.trim(), isPrimary: r.isPrimary, isDownloadable: r.isDownloadable }
              : { kind: "link", url: r.url?.trim(), title: r.title.trim(), isPrimary: r.isPrimary, isDownloadable: false },
          ),
          ...(lesson?.draft ? { version: lesson.draft.version } : {}),
        })
      ).data,
    onSuccess: (next) => {
      store(next);
      toast.success("Draft saved");
    },
    onError: (e) => {
      if (e instanceof ApiError && e.code === "STALE_VERSION") {
        toast.error("This lesson was changed by someone else. Reload it to continue (your text is kept below).");
        qc.invalidateQueries({ queryKey: key });
      } else toast.error(problemsOf(e).join(" "));
    },
  });

  const save = () => {
    const problem = validate();
    if (problem) return toast.error(problem);
    saveMutation.mutate();
  };

  const publishMutation = useMutation({
    mutationFn: async () => {
      let current = lesson!;
      if (dirty || !current.draft) {
        const problem = validate();
        if (problem) throw new Error(problem);
        if (dirty) current = await saveMutation.mutateAsync();
      }
      return (
        await api.post<LessonDetail>(`${base}/draft/publish`, {
          version: current.draft!.version,
          changeNote: changeNote.trim() || undefined,
        })
      ).data;
    },
    onSuccess: (next) => {
      store(next);
      setPublishOpen(false);
      setChangeNote("");
      toast.success("Published. Learners now see this version.");
    },
    onError: (e) => setPublishProblems(problemsOf(e)),
  });

  const discardMutation = useMutation({
    mutationFn: async () => (await api.del<LessonDetail>(`${base}/draft`)).data,
    onSuccess: async () => {
      setDiscardOpen(false);
      const fresh = (await api.get<LessonDetail>(base)).data;
      store(fresh);
      toast.success("Draft discarded");
    },
    onError: (e) => toast.error(errorMessage(e)),
  });

  const requiredMutation = useMutation({
    mutationFn: async (isRequired: boolean) =>
      (await api.patch<LessonDetail>(base, { isRequired, version: lesson!.version })).data,
    onSuccess: (next) => {
      qc.setQueryData(key, next);
      loadedKey.current = `${next.id}:${next.version}:${next.draft?.id}:${next.draft?.version}:${next.published?.id}`;
      onOutlineChange();
    },
    onError: (e) => toast.error(errorMessage(e)),
  });

  if (lessonQuery.isError) return <ErrorState error={lessonQuery.error} onRetry={() => lessonQuery.refetch()} />;
  if (!lesson) return <Skeleton className="h-96 w-full" />;

  const editable = canEdit;
  const hasChangesToPublish = !!lesson.draft || dirty;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          <Badge variant={lesson.state === "published" ? "success" : lesson.state === "draft" ? "neutral" : "warning"}>
            {STATE_LABEL[lesson.state]}
          </Badge>
          {dirty && <Badge variant="warning">Unsaved changes</Badge>}
          {lesson.published?.publishedAt && (
            <span className="text-xs text-muted-foreground">
              Published {formatDateTime(lesson.published.publishedAt)}
              {lesson.published.publishedByName ? ` by ${lesson.published.publishedByName}` : ""}
            </span>
          )}
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Button variant="ghost" size="sm" onClick={() => setHistoryOpen(true)}>
            <History /> History
          </Button>
          {editable && lesson.hasDraft && lesson.hasPublished && (
            <Button variant="outline" size="sm" onClick={() => setDiscardOpen(true)}>
              <Undo2 /> Discard draft
            </Button>
          )}
          {editable && (
            <Button variant="outline" size="sm" onClick={save} loading={saveMutation.isPending} disabled={!dirty}>
              <Save /> Save draft
            </Button>
          )}
          {editable && canPublish && (
            <Button
              size="sm"
              disabled={!hasChangesToPublish || saveMutation.isPending}
              onClick={() => {
                const problem = validate();
                if (problem) return toast.error(problem);
                setPublishProblems([]);
                setPublishOpen(true);
              }}
            >
              <Send /> Publish
            </Button>
          )}
        </div>
      </div>

      {editable && !canPublish && (
        <p className="rounded-md border border-border bg-muted/40 px-3 py-2 text-xs text-muted-foreground">
          You can edit and save drafts. Someone with the publish permission releases them to learners.
        </p>
      )}

      <Tabs value={tab} onValueChange={setTab} className="space-y-4">
        <TabsList>
          <TabsTrigger value="edit">{editable ? "Edit" : "Content"}</TabsTrigger>
          <TabsTrigger value="preview">Preview</TabsTrigger>
          {lesson.published && lesson.hasDraft && <TabsTrigger value="published">Published version</TabsTrigger>}
        </TabsList>

        <TabsContent value="edit" className="space-y-5">
          <div className="grid gap-4 sm:grid-cols-[1fr_12rem_8rem]">
            <FieldShell id="lesson-title" label="Title" required>
              <Input
                id="lesson-title" value={form.title} maxLength={200} disabled={!editable}
                onChange={(e) => set({ title: e.target.value })}
              />
            </FieldShell>
            <FieldShell id="lesson-type" label="Lesson type">
              <Select
                id="lesson-type" value={form.lessonType} disabled={!editable}
                onChange={(e) => set({ lessonType: e.target.value as LessonType })}
              >
                {(Object.keys(LESSON_TYPE_LABEL) as LessonType[]).map((t) => (
                  <option key={t} value={t}>{LESSON_TYPE_LABEL[t]}</option>
                ))}
              </Select>
            </FieldShell>
            <FieldShell id="lesson-duration" label="Minutes">
              <Input
                id="lesson-duration" inputMode="numeric" value={form.duration} disabled={!editable}
                onChange={(e) => set({ duration: e.target.value.replace(/\D/g, "").slice(0, 6) })}
              />
            </FieldShell>
          </div>

          <ResourceEditor
            courseId={courseId}
            lessonType={form.lessonType}
            resources={form.resources}
            disabled={!editable}
            onChange={(resources) => set({ resources })}
          />

          <div className="space-y-1.5">
            <label htmlFor="lesson-body" className="text-sm font-medium">
              {form.lessonType === "text" ? "Lesson content" : "Description and notes"}
            </label>
            <MarkdownEditor value={form.body} disabled={!editable} onChange={(body) => set({ body })} />
          </div>

          {editable && (
            <label className="flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                checked={lesson.isRequired}
                disabled={requiredMutation.isPending}
                onChange={(e) => requiredMutation.mutate(e.target.checked)}
              />
              Required lesson
              <span className="text-xs text-muted-foreground">(used for progress tracking later)</span>
            </label>
          )}
        </TabsContent>

        <TabsContent value="preview">
          <div className="rounded-md border border-border bg-card p-5">
            <LessonPreview
              courseId={courseId} title={form.title} lessonType={form.lessonType} duration={form.duration}
              body={form.body} resources={form.resources}
            />
          </div>
          <p className="mt-2 text-xs text-muted-foreground">
            This is how the lesson will look to learners, using your current (possibly unsaved) text.
          </p>
        </TabsContent>

        {lesson.published && (
          <TabsContent value="published">
            <div className="rounded-md border border-border bg-card p-5">
              <LessonPreview
                courseId={courseId} title={lesson.published.title} lessonType={lesson.published.lessonType}
                duration={lesson.published.durationMinutes} body={lesson.published.bodyMarkdown}
                resources={lesson.published.resources}
              />
            </div>
            <p className="mt-2 text-xs text-muted-foreground">The version learners currently see.</p>
          </TabsContent>
        )}
      </Tabs>

      <RevisionHistoryDialog
        courseId={courseId}
        lessonId={lessonId}
        open={historyOpen}
        onOpenChange={setHistoryOpen}
        canEdit={editable}
        onRestored={(next) => {
          store(next);
          setTab("edit");
        }}
      />

      <Dialog open={publishOpen} onOpenChange={setPublishOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>{lesson.hasPublished ? "Publish changes" : "Publish lesson"}</DialogTitle>
            <DialogDescription>
              {lesson.hasPublished
                ? "Learners will switch to this version. The previous published version stays in the history."
                : "The lesson becomes visible to eligible learners once the module and course are live."}
            </DialogDescription>
          </DialogHeader>
          {dirty && (
            <p className="rounded-md bg-warning-subtle px-3 py-2 text-sm text-warning-text">
              Your unsaved edits will be saved first.
            </p>
          )}
          {publishProblems.length > 0 && (
            <ul role="alert" className="list-disc space-y-1 rounded-md border border-danger/30 bg-danger-subtle py-2 pl-7 pr-3 text-sm text-danger-text">
              {publishProblems.map((p) => <li key={p}>{p}</li>)}
            </ul>
          )}
          <FieldShell id="change-note" label="Change note (optional)">
            <Textarea
              id="change-note" maxLength={500} value={changeNote} className="min-h-16"
              onChange={(e) => setChangeNote(e.target.value)}
            />
          </FieldShell>
          <DialogFooter>
            <Button variant="outline" onClick={() => setPublishOpen(false)}>Cancel</Button>
            <Button loading={publishMutation.isPending} onClick={() => publishMutation.mutate()}>Publish</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      <ConfirmDialog
        open={discardOpen}
        onOpenChange={setDiscardOpen}
        destructive
        title="Discard the draft?"
        description="Your unpublished changes are deleted. The published version stays as it is."
        confirmLabel="Discard draft"
        loading={discardMutation.isPending}
        onConfirm={() => discardMutation.mutate()}
      />
    </div>
  );
}
