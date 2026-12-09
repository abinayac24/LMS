import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import * as React from "react";
import { toast } from "sonner";
import { ConfirmDialog } from "@/components/app/Common";
import { ErrorState } from "@/components/app/States";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Skeleton } from "@/components/ui/skeleton";
import {
  LESSON_TYPE_LABEL, type FileAccess, type LessonDetail, type Revision, type RevisionSummary,
} from "@/features/lms/builder/builderTypes";
import { MarkdownView } from "@/features/lms/builder/MarkdownView";
import { api, ApiError, errorMessage } from "@/lib/api";
import { formatDateTime } from "@/lib/utils";

const STATE_BADGE = { draft: "warning", published: "success", superseded: "neutral" } as const;

export function RevisionHistoryDialog({
  courseId, lessonId, open, onOpenChange, canEdit, onRestored,
}: {
  courseId: string;
  lessonId: string;
  open: boolean;
  onOpenChange: (o: boolean) => void;
  canEdit: boolean;
  onRestored: (lesson: LessonDetail) => void;
}) {
  const qc = useQueryClient();
  const [selected, setSelected] = React.useState<string | null>(null);
  const [replaceFor, setReplaceFor] = React.useState<string | null>(null);
  const base = `/courses/${courseId}/lessons/${lessonId}`;

  const history = useQuery({
    queryKey: ["/courses", courseId, "lessons", lessonId, "revisions"],
    queryFn: async () => (await api.get<RevisionSummary[]>(`${base}/revisions`)).data,
    enabled: open,
  });
  const detail = useQuery({
    queryKey: ["/courses", courseId, "lessons", lessonId, "revisions", selected],
    queryFn: async () => (await api.get<Revision>(`${base}/revisions/${selected}`)).data,
    enabled: open && !!selected,
  });

  React.useEffect(() => {
    if (open && !selected && history.data?.length) setSelected(history.data[0].id);
  }, [open, selected, history.data]);

  const restore = useMutation({
    mutationFn: async ({ id, replaceDraft }: { id: string; replaceDraft: boolean }) =>
      (await api.post<LessonDetail>(`${base}/revisions/${id}/restore`, { replaceDraft })).data,
    onSuccess: (lesson) => {
      toast.success("Restored as a new draft. Review it, then publish when ready.");
      setReplaceFor(null);
      qc.invalidateQueries({ queryKey: ["/courses", courseId] });
      onRestored(lesson);
      onOpenChange(false);
    },
    onError: (e, vars) => {
      if (e instanceof ApiError && e.code === "DRAFT_EXISTS" && !vars.replaceDraft) setReplaceFor(vars.id);
      else toast.error(errorMessage(e));
    },
  });

  return (
    <>
      <Dialog open={open} onOpenChange={onOpenChange}>
        <DialogContent wide>
          <DialogHeader>
            <DialogTitle>Revision history</DialogTitle>
            <DialogDescription>
              Published revisions never change. Restoring copies a revision into a new draft.
            </DialogDescription>
          </DialogHeader>
          {history.isError ? (
            <ErrorState error={history.error} onRetry={() => history.refetch()} />
          ) : history.isLoading ? (
            <Skeleton className="h-48 w-full" />
          ) : (
            <div className="grid gap-4 md:grid-cols-[14rem_1fr]">
              <ul className="max-h-80 space-y-1 overflow-y-auto" aria-label="Revisions">
                {(history.data ?? []).map((r) => (
                  <li key={r.id}>
                    <button
                      type="button"
                      onClick={() => setSelected(r.id)}
                      aria-current={selected === r.id}
                      className={`w-full rounded-md border px-3 py-2 text-left text-sm ${
                        selected === r.id ? "border-primary bg-accent" : "border-border hover:bg-accent/50"
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-medium">Revision {r.revisionNumber}</span>
                        <Badge variant={STATE_BADGE[r.state]}>{r.state}</Badge>
                      </div>
                      <div className="mt-0.5 text-xs text-muted-foreground">
                        {r.publishedAt ? `Published ${formatDateTime(r.publishedAt)}` : `Saved ${formatDateTime(r.createdAt)}`}
                        {(r.publishedByName ?? r.createdByName) && ` · ${r.publishedByName ?? r.createdByName}`}
                      </div>
                    </button>
                  </li>
                ))}
              </ul>
              <div className="min-h-48 space-y-3">
                {detail.isLoading && <Skeleton className="h-40 w-full" />}
                {detail.isError && <ErrorState error={detail.error} onRetry={() => detail.refetch()} />}
                {detail.data && (
                  <>
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <p className="font-semibold">{detail.data.title}</p>
                        <p className="text-xs text-muted-foreground">
                          {LESSON_TYPE_LABEL[detail.data.lessonType]} · revision {detail.data.revisionNumber}
                          {detail.data.changeNote && ` · “${detail.data.changeNote}”`}
                        </p>
                      </div>
                      {canEdit && (
                        <Button
                          size="sm"
                          variant="outline"
                          loading={restore.isPending}
                          onClick={() => restore.mutate({ id: detail.data!.id, replaceDraft: false })}
                        >
                          Restore as new draft
                        </Button>
                      )}
                    </div>
                    {detail.data.resources.length > 0 && (
                      <ul className="space-y-1 text-sm">
                        {detail.data.resources.map((r) => (
                          <li key={r.id} className="truncate">
                            {r.isPrimary && <Badge variant="primary" className="mr-2">Primary</Badge>}
                            {r.title} <span className="text-muted-foreground">{r.url ?? r.fileName}</span>
                          </li>
                        ))}
                      </ul>
                    )}
                    <div className="max-h-64 overflow-y-auto rounded-md border border-border p-3">
                      <MarkdownView
                        source={detail.data.bodyMarkdown}
                        imageSource={async (fileId) =>
                          (await api.post<FileAccess>(`/courses/${courseId}/files/${fileId}/access`, { purpose: "view" })).data.url}
                      />
                    </div>
                  </>
                )}
              </div>
            </div>
          )}
        </DialogContent>
      </Dialog>
      <ConfirmDialog
        open={!!replaceFor}
        onOpenChange={(o) => !o && setReplaceFor(null)}
        destructive
        title="Replace the current draft?"
        description="This lesson already has an unpublished draft. Restoring will overwrite it with the selected revision."
        confirmLabel="Replace draft"
        loading={restore.isPending}
        onConfirm={() => replaceFor && restore.mutate({ id: replaceFor, replaceDraft: true })}
      />
    </>
  );
}
