import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ChevronDown, ChevronUp, ShieldAlert } from "lucide-react";
import * as React from "react";
import { toast } from "sonner";
import { PageHeader } from "@/components/app/Common";
import { EmptyState, ErrorState, InlineError } from "@/components/app/States";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Textarea } from "@/components/ui/form-controls";
import { Skeleton } from "@/components/ui/skeleton";
import { errorMessage } from "@/lib/api";
import { platformApi } from "@/lib/platformApi";
import { formatDateTime } from "@/lib/utils";
import {
  REASON_MAX, STATE_LABEL, canRelease, courseLabel, reasonProblem, releaseConsequence, shortSha, stateBadge,
  summary, type QuarantineCopy, type QuarantineList,
} from "./quarantine";

const KEY = ["platform", "quarantines"] as const;

function History({ copy }: { copy: QuarantineCopy }) {
  return (
    <ol className="space-y-2 border-t border-border pt-3 text-sm" aria-label="History">
      {copy.history.map((event, index) => (
        <li key={index} className="flex flex-col gap-0.5 sm:flex-row sm:gap-3">
          <span className="w-44 shrink-0 text-muted-foreground">{formatDateTime(event.at)}</span>
          <span>
            <span className="font-medium">{event.action === "quarantined" ? "Quarantined" : "Released"}</span>
            {" by "}
            {event.actor ?? "unknown administrator"}
            <span className="block text-muted-foreground">{event.reason}</span>
          </span>
        </li>
      ))}
    </ol>
  );
}

function ReleaseDialog({ copy, onClose }: { copy: QuarantineCopy | null; onClose: () => void }) {
  const qc = useQueryClient();
  const [reason, setReason] = React.useState("");
  const [touched, setTouched] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);
  React.useEffect(() => { setReason(""); setTouched(false); setError(null); }, [copy?.courseId]);

  const release = useMutation({
    mutationFn: async () => {
      if (!copy) return;
      await platformApi.post(`/dataset-governance/${encodeURIComponent(copy.datasetKey)}/release-quarantine`, {
        tenantId: copy.tenantId,
        reason: reason.trim(),
      });
    },
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: KEY });
      toast.success("Quarantine released. The course stays archived.");
      onClose();
    },
    onError: (err) => setError(errorMessage(err)),
  });

  const problem = reasonProblem(reason);
  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    setTouched(true);
    setError(null);
    if (!problem) release.mutate();
  };

  return (
    <Dialog open={copy !== null} onOpenChange={(open) => { if (!open && !release.isPending) onClose(); }}>
      <DialogContent>
        {copy && (
          <form onSubmit={submit} noValidate className="space-y-4">
            <DialogHeader>
              <DialogTitle>Release quarantine</DialogTitle>
              <DialogDescription>
                {courseLabel(copy)} at {copy.institution}
              </DialogDescription>
            </DialogHeader>
            <ul className="list-disc space-y-1 pl-5 text-sm">
              {releaseConsequence(copy).map((line) => <li key={line}>{line}</li>)}
            </ul>
            <div className="space-y-1.5">
              <label htmlFor="release-reason" className="text-sm font-medium">Reason for releasing (required)</label>
              <Textarea
                id="release-reason"
                value={reason}
                maxLength={REASON_MAX}
                rows={4}
                aria-invalid={touched && !!problem}
                onChange={(e) => setReason(e.target.value)}
                onBlur={() => setTouched(true)}
              />
              {touched && problem && <p role="alert" className="text-sm text-danger-text">{problem}</p>}
            </div>
            <InlineError message={error} />
            <DialogFooter>
              <Button type="button" variant="outline" onClick={onClose} disabled={release.isPending}>Cancel</Button>
              <Button type="submit" disabled={release.isPending}>{release.isPending ? "Releasing…" : "Release quarantine"}</Button>
            </DialogFooter>
          </form>
        )}
      </DialogContent>
    </Dialog>
  );
}

export function PlatformQuarantinePage() {
  const query = useQuery({
    queryKey: KEY,
    queryFn: async () => (await platformApi.get<QuarantineList>("/dataset-governance/quarantines")).data,
    // a security console must show the current state every time it is opened, not a cached copy
    staleTime: 0,
    refetchOnMount: "always",
  });
  const [open, setOpen] = React.useState<Record<string, boolean>>({});
  const [target, setTarget] = React.useState<QuarantineCopy | null>(null);
  const data = query.data;

  return (
    <div className="space-y-5">
      <PageHeader
        title="Quarantined course copies"
        description="Institution copies of a dataset whose approval was revoked. Quarantine archives the course and stops anyone at the institution from restoring or publishing it. Releasing only lifts that lock: the course stays archived and nothing is restored, published or deleted for you."
      />
      {query.isLoading ? (
        <Skeleton className="h-48 w-full" />
      ) : query.error ? (
        <ErrorState error={query.error} onRetry={() => query.refetch()} />
      ) : data && data.copies.length === 0 ? (
        <EmptyState title="Nothing is quarantined" description={summary(data)} />
      ) : data ? (
        <>
          <p role="status" className="text-sm text-muted-foreground">{summary(data)}</p>
          <ul className="space-y-3">
            {data.copies.map((copy) => {
              const expanded = !!open[copy.courseId];
              return (
                <li key={`${copy.tenantId}:${copy.courseId}`}>
                  <Card>
                    <CardContent className="space-y-3 p-4">
                      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                        <div className="space-y-1">
                          <div className="flex flex-wrap items-center gap-2">
                            <ShieldAlert className="size-4 text-danger-text" aria-hidden />
                            <h2 className="font-medium">{courseLabel(copy)}</h2>
                            <Badge variant={stateBadge(copy.state)}>{STATE_LABEL[copy.state]}</Badge>
                          </div>
                          <p className="text-sm text-muted-foreground">
                            {copy.institution} · dataset {copy.datasetKey} · package {shortSha(copy.packageSha256)} · course status {copy.courseStatus ?? "unknown"}
                          </p>
                          <p className="text-sm">
                            <span className="font-medium">{copy.latest.action === "quarantined" ? "Quarantined" : "Released"}</span>
                            {" by "}{copy.latest.actor ?? "unknown administrator"} on {formatDateTime(copy.latest.at)}
                          </p>
                          <p className="text-sm text-muted-foreground">Reason: {copy.latest.reason}</p>
                        </div>
                        <div className="flex shrink-0 gap-2">
                          <Button
                            variant="outline"
                            size="sm"
                            aria-expanded={expanded}
                            onClick={() => setOpen((o) => ({ ...o, [copy.courseId]: !expanded }))}
                          >
                            {expanded ? <ChevronUp className="size-4" aria-hidden /> : <ChevronDown className="size-4" aria-hidden />}
                            History ({copy.history.length})
                          </Button>
                          {canRelease(copy) && (
                            <Button size="sm" onClick={() => setTarget(copy)}>Release…</Button>
                          )}
                        </div>
                      </div>
                      {expanded && <History copy={copy} />}
                    </CardContent>
                  </Card>
                </li>
              );
            })}
          </ul>
        </>
      ) : null}
      <ReleaseDialog copy={target} onClose={() => setTarget(null)} />
    </div>
  );
}
