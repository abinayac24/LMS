import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCheck, Pencil, RotateCcw, Trash2, X } from "lucide-react";
import * as React from "react";
import { useNavigate, useParams } from "react-router-dom";
import { toast } from "sonner";
import { Breadcrumbs, PageHeader } from "@/components/app/Common";
import { EmptyState, ErrorState } from "@/components/app/States";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle,
} from "@/components/ui/dialog";
import { Skeleton } from "@/components/ui/skeleton";
import { MarkdownView } from "@/features/lms/builder/MarkdownView";
import { api, errorMessage } from "@/lib/api";
import { P } from "@/lib/permissions";
import { cn } from "@/lib/utils";
import { useAuth } from "@/stores/authStore";
import { QuestionDialog } from "./QuestionDialog";
import { typeLabel, type ImportDetail, type QuestionDraftRow, type StaffQuestion } from "./types";

type Filter = "all" | "ready" | "fix" | "approved" | "rejected";

const isReady = (d: QuestionDraftRow) => d.status === "needs_review" && d.errors.length === 0;
const needsFix = (d: QuestionDraftRow) => d.status === "needs_review" && d.errors.length > 0;

/** Draft -> the shape QuestionDialog edits (it only reads these fields). */
function asQuestion(d: QuestionDraftRow, bankId: string): StaffQuestion {
  const p = d.payload;
  return {
    id: d.id, bankId, status: "active", version: 0, versionNo: 0, qtype: p.qtype, stem: p.stem ?? "",
    passage: p.passage ?? null, difficulty: p.difficulty ?? "medium", topic: p.topic ?? null,
    tags: p.tags ?? [], marks: p.marks ?? 1, options: p.options ?? [],
    key: {
      correct: p.correct ?? [], answers: p.answers, caseSensitive: p.caseSensitive,
      numeric: p.numeric, tolerance: p.tolerance, rubric: p.rubric ?? undefined,
    },
    explanation: p.explanation ?? null, updatedAt: "",
  };
}

function DraftCard({
  d, canManage, selected, onSelect, onEdit, onReject, onRestore,
}: {
  d: QuestionDraftRow; canManage: boolean; selected: boolean;
  onSelect: (v: boolean) => void; onEdit: () => void; onReject: () => void; onRestore: () => void;
}) {
  const p = d.payload;
  const correct = new Set(p.correct ?? []);
  const pct = Math.round(d.confidence * 100);
  return (
    <article className={cn("space-y-2 rounded-lg border bg-card p-4", needsFix(d) ? "border-danger/40" : "border-border", d.status === "rejected" && "opacity-60")}>
      <div className="flex flex-wrap items-center gap-2">
        {canManage && d.status === "needs_review" && (
          <input type="checkbox" className="size-4" aria-label={`Select ${d.sourceRef ?? `question ${d.position}`}`}
            checked={selected} disabled={needsFix(d)} onChange={(e) => onSelect(e.target.checked)} />
        )}
        <span className="text-sm font-medium">{d.sourceRef ?? `#${d.position}`}</span>
        <Badge variant="primary">{typeLabel(p.qtype)}</Badge>
        <span className="text-xs text-muted-foreground">{p.marks ?? 1} mark{(p.marks ?? 1) === 1 ? "" : "s"}</span>
        <Badge variant={pct >= 85 ? "success" : pct >= 60 ? "warning" : "danger"}>Confidence {pct}%</Badge>
        {d.status === "approved" && <Badge variant="success">Added to bank</Badge>}
        {d.status === "rejected" && <Badge variant="neutral">Rejected</Badge>}
        {needsFix(d) && <Badge variant="danger">Needs fixing</Badge>}
        {isReady(d) && <Badge variant="info">Ready to approve</Badge>}
        {canManage && d.status !== "approved" && (
          <span className="ml-auto flex gap-1">
            <Button variant="ghost" size="sm" onClick={onEdit}><Pencil className="size-4" /> {needsFix(d) ? "Fix" : "Edit"}</Button>
            {d.status === "rejected"
              ? <Button variant="ghost" size="sm" onClick={onRestore}><RotateCcw className="size-4" /> Restore</Button>
              : <Button variant="ghost" size="sm" onClick={onReject}><X className="size-4" /> Reject</Button>}
          </span>
        )}
      </div>
      <MarkdownView source={p.stem ?? ""} className="[&_p]:my-1" />
      {!!p.options?.length && (
        <ul className="space-y-1 text-sm">
          {p.options.map((o, i) => (
            <li key={i} className={cn("rounded px-2 py-1", correct.has(i) ? "bg-success-subtle text-success-text" : "text-muted-foreground")}>
              {String.fromCharCode(65 + i)}. {o} {correct.has(i) && <span className="sr-only">(correct)</span>}
            </li>
          ))}
        </ul>
      )}
      {p.qtype === "true_false" && p.correct?.length ? (
        <p className="text-sm text-success-text">Correct: {p.correct[0] === 0 ? "True" : "False"}</p>
      ) : null}
      {!!p.answers?.length && (
        <p className="text-sm text-success-text">Accepted: {p.answers.map((g) => g.join(" / ")).join("  |  ")}</p>
      )}
      {p.explanation && <p className="border-l-2 border-border pl-3 text-xs text-muted-foreground">Explanation: {p.explanation}</p>}
      {d.errors.length > 0 && (
        <ul role="alert" className="list-disc space-y-0.5 rounded-md bg-danger-subtle p-2 pl-6 text-sm text-danger-text">
          {d.errors.map((e, i) => <li key={i}>{e}</li>)}
        </ul>
      )}
      {d.warnings.length > 0 && (
        <ul className="list-disc space-y-0.5 rounded-md border border-warning/40 bg-warning-subtle p-2 pl-6 text-sm">
          {d.warnings.map((w, i) => <li key={i}>{w}</li>)}
        </ul>
      )}
    </article>
  );
}

export function ImportReviewPage() {
  const { batchId } = useParams();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const canManage = useAuth((s) => s.can(P.ASSESSMENT_MANAGE));
  const [filter, setFilter] = React.useState<Filter>("all");
  const [selected, setSelected] = React.useState<Set<string>>(new Set());
  const [editing, setEditing] = React.useState<QuestionDraftRow | null>(null);
  const [confirmDiscard, setConfirmDiscard] = React.useState(false);

  const q = useQuery({
    queryKey: ["assessments", "import", batchId],
    enabled: !!batchId,
    queryFn: async () => (await api.get<ImportDetail>(`/question-imports/${batchId}`)).data,
  });
  const batch = q.data;
  const refresh = () => void qc.invalidateQueries({ queryKey: ["assessments"] });

  const approve = useMutation({
    mutationFn: async (ids: string[] | null) =>
      (await api.post<{ approved: number; skipped: number; skippedReasons: string[] }>(
        `/question-imports/${batchId}/approve`, { draftIds: ids })).data,
    onSuccess: (r) => {
      toast.success(`${r.approved} question${r.approved === 1 ? "" : "s"} added to the bank`);
      if (r.skipped) toast.warning(`${r.skipped} skipped: ${r.skippedReasons[0]}`);
      setSelected(new Set());
      refresh();
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  const setStatus = useMutation({
    mutationFn: (v: { id: string; status: "rejected" | "needs_review" }) =>
      api.post(`/question-drafts/${v.id}/status`, { status: v.status }),
    onSuccess: refresh,
    onError: (e) => toast.error(errorMessage(e)),
  });
  const discard = useMutation({
    mutationFn: () => api.del(`/question-imports/${batchId}`),
    onSuccess: () => {
      toast.success("Import discarded");
      refresh();
      navigate("/app/lms/question-bank");
    },
    onError: (e) => toast.error(errorMessage(e)),
  });

  const drafts = batch?.drafts ?? [];
  const shown = drafts.filter((d) =>
    filter === "all" ? true : filter === "ready" ? isReady(d) : filter === "fix" ? needsFix(d)
      : filter === "approved" ? d.status === "approved" : d.status === "rejected");
  const readyIds = drafts.filter(isReady).map((d) => d.id);
  const c = batch?.counts;
  const tabs: { key: Filter; label: string; n: number }[] = [
    { key: "all", label: "All", n: drafts.length },
    { key: "ready", label: "Ready", n: c?.ready ?? 0 },
    { key: "fix", label: "Needs fixing", n: c?.withErrors ?? 0 },
    { key: "approved", label: "Approved", n: c?.approved ?? 0 },
    { key: "rejected", label: "Rejected", n: c?.rejected ?? 0 },
  ];

  return (
    <div className="space-y-5">
      <Breadcrumbs items={[{ label: "Question bank", to: "/app/lms/question-bank" }, { label: "Import review" }]} />
      <PageHeader
        title={batch ? `Review: ${batch.filename}` : "Review import"}
        description="These questions were extracted automatically and may contain mistakes. Check each one, fix or reject it, then add the good ones to the bank."
        actions={canManage && batch ? (
          <Button variant="outline" onClick={() => setConfirmDiscard(true)}><Trash2 className="size-4" /> Discard import</Button>
        ) : undefined}
      />

      {q.isLoading && <Skeleton className="h-40 w-full" />}
      {q.error && <ErrorState error={q.error} onRetry={() => void q.refetch()} />}

      {batch && (
        <>
          {batch.warnings.length > 0 && (
            <ul className="list-disc rounded-md border border-warning/40 bg-warning-subtle p-3 pl-7 text-sm">
              {batch.warnings.map((w, i) => <li key={i}>{w}</li>)}
            </ul>
          )}

          <div className="flex flex-wrap items-center gap-2">
            <div role="tablist" aria-label="Filter drafts" className="flex flex-wrap gap-1">
              {tabs.map((t) => (
                <button key={t.key} role="tab" aria-selected={filter === t.key} type="button" onClick={() => setFilter(t.key)}
                  className={cn("rounded-md border px-3 py-1.5 text-sm", filter === t.key ? "border-primary bg-accent font-medium" : "border-border bg-card hover:bg-muted")}>
                  {t.label} <span className="text-muted-foreground">{t.n}</span>
                </button>
              ))}
            </div>
            {canManage && (
              <span className="ml-auto flex flex-wrap gap-2">
                <Button variant="outline" disabled={selected.size === 0 || approve.isPending}
                  onClick={() => approve.mutate([...selected])}>
                  Approve selected ({selected.size})
                </Button>
                <Button disabled={readyIds.length === 0 || approve.isPending} onClick={() => approve.mutate(null)}>
                  <CheckCheck className="size-4" /> Approve all ready ({readyIds.length})
                </Button>
              </span>
            )}
          </div>

          {shown.length === 0 && <EmptyState title="Nothing here" description="No drafts match this filter." />}
          <div className="space-y-3">
            {shown.map((d) => (
              <DraftCard key={d.id} d={d} canManage={canManage} selected={selected.has(d.id)}
                onSelect={(v) => setSelected((s) => { const n = new Set(s); if (v) n.add(d.id); else n.delete(d.id); return n; })}
                onEdit={() => setEditing(d)}
                onReject={() => setStatus.mutate({ id: d.id, status: "rejected" })}
                onRestore={() => setStatus.mutate({ id: d.id, status: "needs_review" })} />
            ))}
          </div>
        </>
      )}

      {batch && (
        <QuestionDialog
          open={!!editing} bankId={batch.bankId} draftMode
          question={editing ? asQuestion(editing, batch.bankId) : null}
          onClose={() => setEditing(null)}
          submit={(payload) => api.patch(`/question-drafts/${editing?.id}`, payload)}
        />
      )}

      <Dialog open={confirmDiscard} onOpenChange={setConfirmDiscard}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle>Discard this import?</DialogTitle>
            <DialogDescription>
              The unapproved drafts are deleted. Questions you already approved stay in the bank.
              You can upload the file again afterwards.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" onClick={() => setConfirmDiscard(false)}>Keep reviewing</Button>
            <Button variant="destructive" disabled={discard.isPending} onClick={() => discard.mutate()}>Discard</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
