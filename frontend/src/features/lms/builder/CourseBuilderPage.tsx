import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Archive, Users } from "lucide-react";
import * as React from "react";
import { useBlocker, useParams, useSearchParams } from "react-router-dom";
import { toast } from "sonner";
import { Breadcrumbs, ConfirmDialog, PageHeader } from "@/components/app/Common";
import { EmptyState, ErrorState } from "@/components/app/States";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import {
  moved, outlineToOrder, type Impact, type Outline, type OutlineLesson, type OutlineModule, type OutlineSection,
  type OrderPayload,
} from "@/features/lms/builder/builderTypes";
import { LessonEditor } from "@/features/lms/builder/LessonEditor";
import { CourseTabs } from "@/features/lms/progress/CourseProgressPage";
import { OutlineTree, type OutlineActions } from "@/features/lms/builder/OutlineTree";
import {
  MoveLessonDialog, StructureFormDialog, type StructureValues,
} from "@/features/lms/builder/StructureDialogs";
import { api, errorMessage } from "@/lib/api";
import { P } from "@/lib/permissions";
import { useAuth } from "@/stores/authStore";

type Target =
  | { kind: "module"; item: OutlineModule }
  | { kind: "section"; item: OutlineSection }
  | { kind: "lesson"; item: OutlineLesson };

type FormState =
  | { kind: "module"; mode: "create" }
  | { kind: "module"; mode: "edit"; item: OutlineModule }
  | { kind: "section"; mode: "create"; module: OutlineModule }
  | { kind: "section"; mode: "edit"; item: OutlineSection }
  | { kind: "lesson"; mode: "create"; module: OutlineModule; section: OutlineSection | null };

export function CourseBuilderPage() {
  const { courseId = "" } = useParams();
  const qc = useQueryClient();
  const can = useAuth((s) => s.can);
  const [params, setParams] = useSearchParams();
  const selectedLessonId = params.get("lesson");

  const outlineKey = React.useMemo(() => ["/courses", courseId, "outline"] as const, [courseId]);
  const outlineQuery = useQuery({
    queryKey: outlineKey,
    queryFn: async () => (await api.get<Outline>(`/courses/${courseId}/outline`)).data,
  });
  const outline = outlineQuery.data;

  const assignmentsQuery = useQuery({
    queryKey: ["/courses", courseId, "assignments"],
    enabled: !!courseId,
    queryFn: async () =>
      (
        await api.get<{
          batchIds: string[];
          sectionIds: string[];
          batches: { id: string; name: string }[];
          sections: { id: string; name: string }[];
        }>(`/courses/${courseId}/assignments`)
      ).data,
  });

  const archived = outline?.courseStatus === "archived";
  const canEdit = can(P.COURSE_CONTENT_MANAGE) && !archived;
  const canPublish = can(P.COURSE_PUBLISH) && !archived;

  // ---- unsaved changes guard
  const [dirty, setDirty] = React.useState(false);
  const [pendingSelect, setPendingSelect] = React.useState<string | null>(null);
  const blocker = useBlocker(dirty);
  React.useEffect(() => {
    if (!dirty) return;
    const handler = (e: BeforeUnloadEvent) => {
      e.preventDefault();
      e.returnValue = "";
    };
    window.addEventListener("beforeunload", handler);
    return () => window.removeEventListener("beforeunload", handler);
  }, [dirty]);

  const select = (id: string | null) => {
    const next = new URLSearchParams(params);
    if (id) next.set("lesson", id);
    else next.delete("lesson");
    setParams(next, { replace: true });
  };
  const requestSelect = (id: string) => {
    if (id === selectedLessonId) return;
    if (dirty) setPendingSelect(id);
    else select(id);
  };

  const refresh = () => qc.invalidateQueries({ queryKey: outlineKey });

  // Below the lg breakpoint the editor is stacked UNDER the outline: bring it into view when a lesson is chosen,
  // otherwise tapping a lesson on a phone appears to do nothing.
  const editorRef = React.useRef<HTMLElement | null>(null);
  React.useEffect(() => {
    if (!selectedLessonId || typeof window === "undefined" || !window.matchMedia) return;
    if (!window.matchMedia("(max-width: 1023px)").matches) return;
    editorRef.current?.scrollIntoView({ block: "start", behavior: "smooth" });
  }, [selectedLessonId]);

  // ---- structure mutations
  const [form, setForm] = React.useState<FormState | null>(null);
  const [moveTarget, setMoveTarget] = React.useState<{ lesson: OutlineLesson; module: OutlineModule; section: OutlineSection | null } | null>(null);
  const [deleteTarget, setDeleteTarget] = React.useState<Target | null>(null);

  const submitForm = useMutation({
    mutationFn: async (values: StructureValues) => {
      const f = form!;
      if (f.kind === "module" && f.mode === "create")
        return api.post(`/courses/${courseId}/modules`, { title: values.title, description: values.description });
      if (f.kind === "module")
        return api.patch(`/courses/${courseId}/modules/${f.item.id}`, {
          title: values.title, version: f.item.version,
        });
      if (f.kind === "section" && f.mode === "create")
        return api.post(`/courses/${courseId}/modules/${f.module.id}/sections`, {
          title: values.title, description: values.description,
        });
      if (f.kind === "section")
        return api.patch(`/courses/${courseId}/sections/${f.item.id}`, {
          title: values.title, version: f.item.version,
        });
      return api.post<{ id: string }>(`/courses/${courseId}/lessons`, {
        moduleId: f.module.id, sectionId: f.section?.id ?? null, title: values.title, lessonType: values.lessonType,
      });
    },
    onSuccess: (res) => {
      const f = form!;
      setForm(null);
      refresh();
      if (f.kind === "lesson") {
        const id = (res.data as { id: string }).id;
        select(id);
        toast.success("Lesson added as a draft");
      } else toast.success(f.mode === "create" ? `${f.kind === "module" ? "Module" : "Section"} added` : "Saved");
    },
    onError: (e) => toast.error(errorMessage(e)),
  });

  const reorder = useMutation({
    mutationFn: async (order: OrderPayload) => (await api.put<Outline>(`/courses/${courseId}/outline/order`, order)).data,
    onSuccess: (next) => {
      qc.setQueryData(outlineKey, next);
      setMoveTarget(null);
    },
    onError: (e) => {
      toast.error(errorMessage(e));
      refresh();
    },
  });

  const togglePublish = useMutation({
    mutationFn: async (t: Target) => {
      const path = `/courses/${courseId}/${t.kind === "module" ? "modules" : t.kind === "section" ? "sections" : "lessons"}/${t.item.id}`;
      return api.patch(path, { isPublished: !t.item.isPublished, version: t.item.version });
    },
    onSuccess: (_r, t) => {
      refresh();
      if (t.kind === "lesson") qc.invalidateQueries({ queryKey: ["/courses", courseId, "lessons", t.item.id] });
      toast.success(t.item.isPublished ? "Hidden from learners" : "Visible to learners");
    },
    onError: (e) => {
      toast.error(errorMessage(e));
      refresh();
    },
  });

  const impactPath = deleteTarget
    ? `/courses/${courseId}/${deleteTarget.kind === "module" ? "modules" : deleteTarget.kind === "section" ? "sections" : "lessons"}/${deleteTarget.item.id}`
    : "";
  const impactQuery = useQuery({
    queryKey: ["/courses", courseId, "impact", impactPath],
    queryFn: async () => (await api.get<Impact>(`${impactPath}/dependents`)).data,
    enabled: !!deleteTarget,
  });
  const deleteMutation = useMutation({
    mutationFn: async () => api.del(`${impactPath}?confirm=true`),
    onSuccess: () => {
      if (deleteTarget?.kind === "lesson" && deleteTarget.item.id === selectedLessonId) select(null);
      if (deleteTarget && deleteTarget.kind !== "lesson") {
        const ids = new Set<string>();
        if (deleteTarget.kind === "module") {
          deleteTarget.item.lessons.forEach((l) => ids.add(l.id));
          deleteTarget.item.sections.forEach((s) => s.lessons.forEach((l) => ids.add(l.id)));
        } else deleteTarget.item.lessons.forEach((l) => ids.add(l.id));
        if (selectedLessonId && ids.has(selectedLessonId)) select(null);
      }
      setDeleteTarget(null);
      refresh();
      toast.success("Deleted");
    },
    onError: (e) => toast.error(errorMessage(e)),
  });

  // ---- reorder helpers (build the desired tree from the current outline)
  const order = () => outlineToOrder(outline!);
  const actions: OutlineActions = {
    canEdit,
    canPublish,
    selectedLessonId,
    onSelectLesson: requestSelect,
    onAddModule: () => setForm({ kind: "module", mode: "create" }),
    onAddSection: (module) => setForm({ kind: "section", mode: "create", module }),
    onAddLesson: (module, section) => setForm({ kind: "lesson", mode: "create", module, section }),
    onEditModule: (item) => setForm({ kind: "module", mode: "edit", item }),
    onEditSection: (item) => setForm({ kind: "section", mode: "edit", item }),
    onDeleteModule: (item) => setDeleteTarget({ kind: "module", item }),
    onDeleteSection: (item) => setDeleteTarget({ kind: "section", item }),
    onDeleteLesson: (item) => setDeleteTarget({ kind: "lesson", item }),
    onTogglePublishModule: (item) => togglePublish.mutate({ kind: "module", item }),
    onTogglePublishSection: (item) => togglePublish.mutate({ kind: "section", item }),
    onTogglePublishLesson: (item) => togglePublish.mutate({ kind: "lesson", item }),
    onMoveModule: (index, delta) => {
      const o = order();
      const next = moved(o.modules, index, delta);
      if (next) reorder.mutate({ modules: next });
    },
    onMoveSection: (m, index, delta) => {
      const o = order();
      const target = o.modules.find((x) => x.id === m.id)!;
      const next = moved(target.sections, index, delta);
      if (next) {
        target.sections = next;
        reorder.mutate(o);
      }
    },
    onMoveLesson: (m, s, index, delta) => {
      const o = order();
      const mod = o.modules.find((x) => x.id === m.id)!;
      if (s) {
        const sec = mod.sections.find((x) => x.id === s.id)!;
        const next = moved(sec.lessonIds, index, delta);
        if (next) sec.lessonIds = next;
        else return;
      } else {
        const next = moved(mod.lessonIds, index, delta);
        if (next) mod.lessonIds = next;
        else return;
      }
      reorder.mutate(o);
    },
    onMoveLessonTo: (lesson, module, section) => setMoveTarget({ lesson, module, section }),
  };

  const moveLessonTo = (target: { moduleId: string; sectionId: string | null }) => {
    if (!moveTarget) return;
    const id = moveTarget.lesson.id;
    const o = order();
    for (const m of o.modules) {
      m.lessonIds = m.lessonIds.filter((x) => x !== id);
      for (const s of m.sections) s.lessonIds = s.lessonIds.filter((x) => x !== id);
    }
    const mod = o.modules.find((m) => m.id === target.moduleId)!;
    if (target.sectionId) mod.sections.find((s) => s.id === target.sectionId)!.lessonIds.push(id);
    else mod.lessonIds.push(id);
    reorder.mutate(o);
  };

  // ---- render
  if (outlineQuery.isError) {
    return (
      <div className="space-y-5">
        <Breadcrumbs items={[{ label: "Courses", to: "/app/lms/courses" }, { label: "Content" }]} />
        <ErrorState error={outlineQuery.error} onRetry={() => outlineQuery.refetch()} />
      </div>
    );
  }
  if (!outline) {
    return (
      <div className="space-y-5">
        <Skeleton className="h-8 w-64" />
        <div className="grid gap-5 lg:grid-cols-[22rem_1fr]">
          <Skeleton className="h-96 w-full" />
          <Skeleton className="h-96 w-full" />
        </div>
      </div>
    );
  }

  const selectedExists = !!selectedLessonId && [
    ...outline.modules.flatMap((m) => [...m.lessons, ...m.sections.flatMap((s) => s.lessons)]),
  ].some((l) => l.id === selectedLessonId);
  const dirtyLessonId = dirty ? selectedLessonId : null;

  const impact = impactQuery.data;
  const deleteWhat = deleteTarget?.kind ?? "item";

  return (
    <div className="space-y-5">
      <Breadcrumbs
        items={[
          { label: "Courses", to: "/app/lms/courses" },
          { label: outline.courseCode },
          { label: "Content" },
        ]}
      />
      <PageHeader
        title={outline.courseTitle}
        description="Organise the course into modules, sections and lessons, then write and publish the lesson content."
      />
      <CourseTabs courseId={courseId} />
      {/* Audience Banner: shows which student sections/batches see these lessons */}
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-md border border-border/70 bg-card/60 px-3.5 py-2.5 text-xs">
        <div className="flex flex-wrap items-center gap-2">
          <Users className="size-4 text-muted-foreground" aria-hidden />
          <span className="font-semibold text-foreground">Who sees these lessons:</span>
          {assignmentsQuery.isLoading ? (
            <span className="text-muted-foreground">Loading assigned sections...</span>
          ) : (assignmentsQuery.data?.batches?.length ?? 0) === 0 && (assignmentsQuery.data?.sections?.length ?? 0) === 0 ? (
            <span className="text-amber-600 dark:text-amber-400 font-medium">
              No sections assigned yet — students in batches/sections will not see this course or its lessons until assigned.
            </span>
          ) : (
            <div className="flex flex-wrap gap-1.5">
              {assignmentsQuery.data?.batches?.map((b) => (
                <Badge key={b.id} variant="outline" className="text-[11px] bg-secondary/30">
                  Batch {b.name}
                </Badge>
              ))}
              {assignmentsQuery.data?.sections?.map((s) => (
                <Badge key={s.id} variant="primary" className="text-[11px]">
                  Section {s.name}
                </Badge>
              ))}
            </div>
          )}
        </div>
      </div>
      {archived && (
        <div role="status" className="flex items-center gap-2 rounded-md border border-border bg-muted/40 px-3 py-2 text-sm">
          <Archive className="size-4" aria-hidden />
          This course is archived, so its content is read-only. Restore it from the course list to make changes.
        </div>
      )}
      {!canEdit && !archived && (
        <div role="status" className="rounded-md border border-border bg-muted/40 px-3 py-2 text-sm">
          You can view this course’s content but do not have permission to change it.
        </div>
      )}

      <div className="grid items-start gap-5 lg:grid-cols-[22rem_minmax(0,1fr)]">
        <aside className="max-h-[calc(100vh-9rem)] overflow-y-auto rounded-lg border border-border bg-card p-3 lg:sticky lg:top-4">
          <OutlineTree outline={outline} actions={actions} dirtyLessonId={dirtyLessonId} />
        </aside>
        <section ref={editorRef} aria-label="Lesson editor" className="min-w-0 scroll-mt-4 rounded-lg border border-border bg-card p-5">
          {selectedExists && selectedLessonId ? (
            <LessonEditor
              key={selectedLessonId}
              courseId={courseId}
              lessonId={selectedLessonId}
              canEdit={canEdit}
              canPublish={canPublish}
              onDirtyChange={setDirty}
              onOutlineChange={refresh}
            />
          ) : (
            <EmptyState
              title={outline.modules.length === 0 ? "Start with a module" : "Select a lesson"}
              description={
                outline.modules.length === 0
                  ? canEdit
                    ? "Add a module, then add lessons to it."
                    : "This course has no content yet."
                  : "Choose a lesson from the outline to read or edit it."
              }
            />
          )}
        </section>
      </div>

      <StructureFormDialog
        open={!!form}
        onOpenChange={(o) => !o && setForm(null)}
        kind={form?.kind ?? "module"}
        mode={form?.mode ?? "create"}
        initial={form && form.mode === "edit" ? { title: form.item.title } : undefined}
        loading={submitForm.isPending}
        onSubmit={(values) => submitForm.mutate(values)}
      />

      {moveTarget && (
        <MoveLessonDialog
          open
          onOpenChange={(o) => !o && setMoveTarget(null)}
          outline={outline}
          lessonTitle={moveTarget.lesson.title}
          current={{ moduleId: moveTarget.module.id, sectionId: moveTarget.section?.id ?? null }}
          loading={reorder.isPending}
          onMove={moveLessonTo}
        />
      )}

      <ConfirmDialog
        open={!!deleteTarget}
        onOpenChange={(o) => !o && setDeleteTarget(null)}
        destructive
        title={`Delete ${deleteWhat} “${deleteTarget?.item.title || "Untitled"}”?`}
        description={
          impactQuery.isLoading
            ? "Checking what this removes…"
            : "This permanently deletes it, including all drafts and revision history. This cannot be undone."
        }
        confirmLabel={`Delete ${deleteWhat}`}
        loading={deleteMutation.isPending}
        confirmDisabled={impactQuery.isLoading || impactQuery.isError || (!!impact && !impact.canDelete)}
        onConfirm={() => deleteMutation.mutate()}
      >
        {impactQuery.isError && <p role="alert" className="text-sm text-danger-text">{errorMessage(impactQuery.error)}</p>}
        {impact && impact.warnings.length > 0 && (
          <ul className="list-disc space-y-1 rounded-md border border-warning/30 bg-warning-subtle py-2 pl-7 pr-3 text-sm text-warning-text">
            {impact.warnings.map((w) => <li key={w}>{w}</li>)}
          </ul>
        )}
        {impact?.requiresPublishPermission && !canPublish && (
          <p role="alert" className="text-sm text-danger-text">
            Deleting published content needs the publish permission, so the request will be refused for your account.
          </p>
        )}
      </ConfirmDialog>

      <ConfirmDialog
        open={!!pendingSelect}
        onOpenChange={(o) => !o && setPendingSelect(null)}
        destructive
        title="Discard unsaved changes?"
        description="You have edits in this lesson that are not saved as a draft. Switching lessons will lose them."
        confirmLabel="Discard and switch"
        onConfirm={() => {
          const id = pendingSelect;
          setPendingSelect(null);
          setDirty(false);
          if (id) select(id);
        }}
      />

      <ConfirmDialog
        open={blocker.state === "blocked"}
        onOpenChange={(o) => !o && blocker.state === "blocked" && blocker.reset()}
        destructive
        title="Leave without saving?"
        description="You have unsaved changes in the lesson editor. If you leave this page they will be lost."
        confirmLabel="Leave page"
        onConfirm={() => blocker.state === "blocked" && blocker.proceed()}
      />

      <p className="sr-only" aria-live="polite">
        {dirty ? "Unsaved changes" : ""}
      </p>
    </div>
  );
}
