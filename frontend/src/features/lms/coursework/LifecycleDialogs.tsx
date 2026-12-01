import { useQuery } from "@tanstack/react-query";
import * as React from "react";
import { toast } from "sonner";
import { ErrorState } from "@/components/app/States";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input, Label, Textarea } from "@/components/ui/form-controls";
import { Skeleton } from "@/components/ui/skeleton";
import { fmtDateTime, fromLocalInput, LIFECYCLE_LABEL, type Assignment, type Lifecycle } from "@/features/lms/coursework/courseworkShared";
import { api, errorMessage } from "@/lib/api";

type Kind = "publish" | "extend" | "reopen";

/** One dialog for the three actions that need input: publish/schedule, extend, reopen. */
export function LifecycleDialog({
  kind, assignment, onClose, onDone,
}: { kind: Kind | null; assignment: Assignment | null; onClose: () => void; onDone: () => void }) {
  const [when, setWhen] = React.useState("");
  const [schedule, setSchedule] = React.useState(false);
  const [reason, setReason] = React.useState("");
  const [error, setError] = React.useState<string | null>(null);
  const [busy, setBusy] = React.useState(false);
  React.useEffect(() => { setWhen(""); setSchedule(false); setReason(""); setError(null); }, [kind, assignment?.id]);
  if (!kind || !assignment) return null;
  const a = assignment;

  const copy = {
    publish: { title: "Publish assignment", cta: schedule ? "Schedule" : "Publish now" },
    extend: { title: "Extend deadline", cta: "Extend deadline" },
    reopen: { title: "Reopen assignment", cta: "Reopen" },
  }[kind];

  const submit = async () => {
    setError(null);
    const iso = fromLocalInput(when);
    try {
      setBusy(true);
      if (kind === "publish") {
        if (schedule && (!iso || new Date(iso) <= new Date())) throw new Error("Choose a publish time in the future.");
        await api.post(`/coursework/${a.id}/publish`, { publishAt: schedule ? iso : null });
        toast.success(schedule ? "Publication scheduled" : "Assignment published to the course's students");
      } else if (kind === "extend") {
        if (!iso) throw new Error("Choose the new deadline.");
        await api.post(`/coursework/${a.id}/extend`, { dueAt: iso, reason: reason.trim() || null });
        toast.success("Deadline extended. Students are being notified.");
      } else {
        if (reason.trim().length < 3) throw new Error("Give a reason for reopening.");
        if (iso && new Date(iso) <= new Date()) throw new Error("The new deadline must be in the future.");
        await api.post(`/coursework/${a.id}/reopen`, { dueAt: iso, reason: reason.trim() });
        toast.success("Assignment reopened");
      }
      onDone();
      onClose();
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Dialog open onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="max-w-md">
        <DialogHeader>
          <DialogTitle>{copy.title}</DialogTitle>
          <DialogDescription>{a.title}</DialogDescription>
        </DialogHeader>
        <div className="space-y-4">
          {kind === "publish" && (
            <>
              <p className="text-sm text-muted-foreground">
                Once published, the assignment can no longer be edited or deleted. You can still extend the deadline, close it or archive it.
              </p>
              <label className="flex items-center gap-2 text-sm">
                <input type="checkbox" className="size-4 accent-primary" checked={schedule} onChange={(e) => setSchedule(e.target.checked)} />
                Schedule for later instead of publishing now
              </label>
              {schedule && (
                <div className="space-y-1.5">
                  <Label htmlFor="lc-when">Publish at</Label>
                  <Input id="lc-when" type="datetime-local" value={when} onChange={(e) => setWhen(e.target.value)} />
                </div>
              )}
            </>
          )}
          {kind === "extend" && (
            <>
              <p className="text-sm text-muted-foreground">Current deadline: <strong>{fmtDateTime(a.dueAt)}</strong>. Students are notified by e-mail.</p>
              <div className="space-y-1.5">
                <Label htmlFor="lc-when">New deadline</Label>
                <Input id="lc-when" type="datetime-local" value={when} onChange={(e) => setWhen(e.target.value)} />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="lc-reason">Reason (optional)</Label>
                <Textarea id="lc-reason" rows={2} maxLength={500} value={reason} onChange={(e) => setReason(e.target.value)} />
              </div>
            </>
          )}
          {kind === "reopen" && (
            <>
              <p className="text-sm text-muted-foreground">Reopening lets students submit again. Existing submissions and results are not changed.</p>
              <div className="space-y-1.5">
                <Label htmlFor="lc-when">New deadline (optional)</Label>
                <Input id="lc-when" type="datetime-local" value={when} onChange={(e) => setWhen(e.target.value)} />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="lc-reason">Reason</Label>
                <Textarea id="lc-reason" rows={2} maxLength={500} value={reason} onChange={(e) => setReason(e.target.value)} />
              </div>
            </>
          )}
          {error && <p role="alert" className="rounded-md bg-danger-subtle px-3 py-2 text-sm text-danger-text">{error}</p>}
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>Cancel</Button>
          <Button onClick={submit} loading={busy}>{copy.cta}</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

interface HistoryEvent {
  id: string;
  event: string;
  fromStatus?: Lifecycle | null;
  toStatus?: Lifecycle | null;
  details: Record<string, unknown>;
  actorName?: string | null;
  createdAt: string;
}

const EVENT_LABEL: Record<string, string> = {
  created: "Created", updated: "Edited", resources_changed: "Reference files changed", scheduled: "Scheduled",
  published: "Published", closed: "Closed", deadline_extended: "Deadline extended", reopened: "Reopened",
  archived: "Archived", restored: "Restored",
};

export function HistoryDialog({ assignment, onClose }: { assignment: Assignment | null; onClose: () => void }) {
  const q = useQuery({
    queryKey: ["/coursework", assignment?.id, "history"],
    enabled: !!assignment,
    queryFn: async () => (await api.get<HistoryEvent[]>(`/coursework/${assignment!.id}/history`)).data,
  });
  return (
    <Dialog open={!!assignment} onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="max-h-[85vh] max-w-lg overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Change history</DialogTitle>
          <DialogDescription>{assignment?.title}</DialogDescription>
        </DialogHeader>
        {q.isError ? (
          <ErrorState error={q.error} onRetry={() => q.refetch()} />
        ) : !q.data ? (
          <Skeleton className="h-40 w-full" />
        ) : (
          <ol className="space-y-3">
            {q.data.map((e) => {
              const d = e.details as { from?: string; to?: string; reason?: string; publishAt?: string; fields?: string[] };
              return (
                <li key={e.id} className="border-l-2 border-border pl-3">
                  <p className="text-sm font-medium">
                    {EVENT_LABEL[e.event] ?? e.event}
                    {e.fromStatus && e.toStatus && e.fromStatus !== e.toStatus && (
                      <span className="font-normal text-muted-foreground"> · {LIFECYCLE_LABEL[e.fromStatus]} → {LIFECYCLE_LABEL[e.toStatus]}</span>
                    )}
                  </p>
                  <p className="text-xs text-muted-foreground">{e.actorName ?? "System"} · {fmtDateTime(e.createdAt)}</p>
                  {e.event === "deadline_extended" && d.from && d.to && (
                    <p className="text-xs">{fmtDateTime(d.from)} → {fmtDateTime(d.to)}</p>
                  )}
                  {e.event === "scheduled" && d.publishAt && <p className="text-xs">Publishes {fmtDateTime(d.publishAt)}</p>}
                  {e.event === "updated" && d.fields && <p className="text-xs text-muted-foreground">Changed: {d.fields.join(", ")}</p>}
                  {d.reason && <p className="text-xs italic">“{d.reason}”</p>}
                </li>
              );
            })}
          </ol>
        )}
      </DialogContent>
    </Dialog>
  );
}
