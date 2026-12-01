import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import * as React from "react";
import { toast } from "sonner";
import { ErrorState } from "@/components/app/States";
import { Button } from "@/components/ui/button";
import {
  Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle,
} from "@/components/ui/dialog";
import { Skeleton } from "@/components/ui/skeleton";
import { api, errorMessage } from "@/lib/api";

interface Assignments {
  batchIds: string[];
  sectionIds: string[];
}
interface BatchRow { id: string; name: string; batchCode?: string; programName?: string | null }
interface SectionRow { id: string; name: string; batchId: string }

/**
 * Who may see a course once it is published: whole batches and/or single sections. Students see a
 * published course only while they hold an ACTIVE enrolment in an assigned batch or section. The API
 * checks every change against the caller's own scope.
 */
export function CourseAudienceDialog({
  course, onClose,
}: { course: { id: string; title: string } | null; onClose: () => void }) {
  const open = !!course;
  const qc = useQueryClient();
  const [batches, setBatches] = React.useState<Set<string>>(new Set());
  const [sections, setSections] = React.useState<Set<string>>(new Set());

  const current = useQuery({
    queryKey: ["/courses", course?.id, "assignments"],
    enabled: open,
    queryFn: async () => (await api.get<Assignments>(`/courses/${course!.id}/assignments`)).data,
  });
  const batchList = useQuery({
    queryKey: ["/batches", "assignable"],
    enabled: open,
    queryFn: async () => (await api.get<BatchRow[]>("/batches", { pageSize: 200, status: "active" })).data,
  });
  const sectionList = useQuery({
    queryKey: ["/sections", "assignable"],
    enabled: open,
    queryFn: async () => (await api.get<SectionRow[]>("/sections", { pageSize: 200, status: "active" })).data,
  });

  React.useEffect(() => {
    if (current.data) {
      setBatches(new Set(current.data.batchIds));
      setSections(new Set(current.data.sectionIds));
    }
  }, [current.data]);

  const save = useMutation({
    mutationFn: async () =>
      (await api.put<Assignments>(`/courses/${course!.id}/assignments`, {
        batchIds: [...batches], sectionIds: [...sections],
      })).data,
    onSuccess: () => {
      toast.success("Audience saved");
      qc.invalidateQueries({ queryKey: ["/courses", course?.id, "assignments"] });
      onClose();
    },
    onError: (e) => toast.error(errorMessage(e)),
  });

  const flip = (set: Set<string>, id: string) => {
    const next = new Set(set);
    if (next.has(id)) next.delete(id); else next.add(id);
    return next;
  };
  const batchName = new Map((batchList.data ?? []).map((b) => [b.id, b.name]));
  const failed = current.error ?? batchList.error ?? sectionList.error;
  const loading = current.isLoading || batchList.isLoading || sectionList.isLoading;

  return (
    <Dialog open={open} onOpenChange={(o) => !o && onClose()}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Who can learn this course</DialogTitle>
          <DialogDescription>
            {course?.title}. Students with an active enrolment in a selected batch or section see the course
            once it is published.
          </DialogDescription>
        </DialogHeader>
        {failed ? (
          <ErrorState error={failed} onRetry={() => { void current.refetch(); void batchList.refetch(); void sectionList.refetch(); }} />
        ) : loading ? (
          <Skeleton className="h-40 w-full" />
        ) : (
          <div className="max-h-80 space-y-4 overflow-y-auto pr-1">
            <fieldset className="space-y-1.5">
              <legend className="text-sm font-medium">Batches</legend>
              {(batchList.data ?? []).length === 0 && <p className="text-sm text-muted-foreground">No active batches.</p>}
              {(batchList.data ?? []).map((b) => (
                <label key={b.id} className="flex items-center gap-2 text-sm">
                  <input type="checkbox" checked={batches.has(b.id)} onChange={() => setBatches(flip(batches, b.id))} />
                  <span>{b.name}{b.programName ? <span className="text-muted-foreground"> · {b.programName}</span> : null}</span>
                </label>
              ))}
            </fieldset>
            <fieldset className="space-y-1.5">
              <legend className="text-sm font-medium">Sections</legend>
              {(sectionList.data ?? []).length === 0 && <p className="text-sm text-muted-foreground">No active sections.</p>}
              {(sectionList.data ?? []).map((s) => (
                <label key={s.id} className="flex items-center gap-2 text-sm">
                  <input type="checkbox" checked={sections.has(s.id)} onChange={() => setSections(flip(sections, s.id))} />
                  <span>{batchName.get(s.batchId) ? `${batchName.get(s.batchId)} / ` : ""}{s.name}</span>
                </label>
              ))}
            </fieldset>
          </div>
        )}
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>Cancel</Button>
          <Button loading={save.isPending} disabled={loading || !!failed} onClick={() => save.mutate()}>Save audience</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
