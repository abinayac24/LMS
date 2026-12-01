import { useMutation } from "@tanstack/react-query";
import { CalendarClock, CheckCircle2, Lock, RotateCcw, Undo2 } from "lucide-react";
import * as React from "react";
import { toast } from "sonner";
import { FieldShell } from "@/components/app/Common";
import { hasBlockers, ImpactPanel, useImpact } from "@/components/app/ImpactPanel";
import { InlineError } from "@/components/app/States";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Textarea } from "@/components/ui/form-controls";
import { useInvalidate, type RowAction, type Row } from "@/features/resource/ResourcePage";
import { api, errorMessage } from "@/lib/api";

export const LIFECYCLE_OPTIONS = [
  { value: "draft", label: "Draft" },
  { value: "scheduled", label: "Scheduled" },
  { value: "active", label: "Active" },
  { value: "closed", label: "Closed" },
];

interface Props {
  endpoint: string;
  singular: string;
  /** Permission per action: draft, schedule, activate, close, reopen. */
  perms: Record<"draft" | "schedule" | "activate" | "close" | "reopen", string>;
  /** Show what closing affects (the `{endpoint}/{id}/dependents` impact) and block on blockers. */
  impactOnClose?: boolean;
  deletable?: boolean;
}

/**
 * Row actions for draft -> scheduled -> active -> closed records. The API validates every move
 * (and checks the permission); these only decide which buttons make sense for the current status.
 */
export function useLifecycle({ endpoint, singular, perms, impactOnClose }: Props): { rowActions: RowAction[]; dialog: React.ReactNode } {
  const invalidate = useInvalidate();
  const [pending, setPending] = React.useState<{ row: Row; action: "close" | "reopen" } | null>(null);
  const [reason, setReason] = React.useState("");
  const [error, setError] = React.useState<string | null>(null);

  const closing = !!impactOnClose && pending?.action === "close";
  const impact = useImpact(closing ? `${endpoint}/${pending!.row.id}/dependents` : null);

  const run = useMutation({
    mutationFn: ({ id, action, why }: { id: string; action: string; why?: string }) =>
      api.post(`${endpoint}/${id}/${action}`, why ? { reason: why } : {}),
    onSuccess: (_, { action }) => {
      invalidate(endpoint);
      toast.success(`${singular[0].toUpperCase()}${singular.slice(1)} updated (${action})`);
      setPending(null);
    },
    onError: (e) => {
      if (pending) setError(errorMessage(e));
      else toast.error(errorMessage(e));
    },
  });

  const go = (r: Row, action: string) => run.mutate({ id: r.id, action });
  const rowActions: RowAction[] = [
    { label: "Schedule", icon: <CalendarClock />, permission: perms.schedule, when: (r) => r.status === "draft", run: (r) => go(r, "schedule") },
    { label: "Back to draft", icon: <Undo2 />, permission: perms.draft, when: (r) => r.status === "scheduled", run: (r) => go(r, "draft") },
    { label: "Activate", icon: <CheckCircle2 />, permission: perms.activate, when: (r) => r.status === "scheduled", run: (r) => go(r, "activate") },
    {
      label: "Close…", icon: <Lock />, destructive: true, permission: perms.close,
      when: (r) => r.status !== "closed",
      run: (r) => { setReason(""); setError(null); setPending({ row: r, action: "close" }); },
    },
    {
      label: "Reopen…", icon: <RotateCcw />, permission: perms.reopen, when: (r) => r.status === "closed",
      run: (r) => { setReason(""); setError(null); setPending({ row: r, action: "reopen" }); },
    },
  ];

  const reopening = pending?.action === "reopen";
  const dialog = (
    <Dialog open={!!pending} onOpenChange={(o) => !o && setPending(null)}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{reopening ? `Reopen this ${singular}?` : `Close this ${singular}?`}</DialogTitle>
          <DialogDescription>
            {reopening
              ? "A closed record is reopened only for corrections. The reason is kept in the audit history."
              : "Nothing is deleted. A closed record can no longer be edited until it is reopened."}
          </DialogDescription>
        </DialogHeader>
        <FieldShell id="lifecycle-reason" label={reopening ? "Reason" : "Reason (optional)"} required={reopening}>
          <Textarea id="lifecycle-reason" value={reason} maxLength={500} onChange={(e) => setReason(e.target.value)} />
        </FieldShell>
        {closing && <ImpactPanel impact={impact.data} loading={impact.isLoading} error={impact.error} />}
        <InlineError message={error} />
        <DialogFooter>
          <Button type="button" variant="outline" onClick={() => setPending(null)}>Cancel</Button>
          <Button
            type="button"
            variant={reopening ? "default" : "destructive"}
            loading={run.isPending}
            disabled={(reopening && !reason.trim()) || (closing && (impact.isLoading || impact.isError || hasBlockers(impact.data)))}
            onClick={() => pending && run.mutate({ id: pending.row.id, action: pending.action, why: reason.trim() || undefined })}
          >
            {reopening ? "Reopen" : "Close"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
  return { rowActions, dialog };
}
