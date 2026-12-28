import { useQuery } from "@tanstack/react-query";
import * as React from "react";
import { ErrorState } from "@/components/app/States";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog";
import { Skeleton } from "@/components/ui/skeleton";
import { api } from "@/lib/api";
import { typeLabel } from "./types";

interface Row {
  questionId: string; stem: string; qtype: string; difficulty: string; topic?: string | null;
  assessments: number; attempts: number; correctPercent?: number | null; averagePercent?: number | null; neverUsed: boolean;
}
interface Reuse { total: number; neverUsed: number; rows: Row[] }

export function BankReuseDialog({ open, bankId, bankName, onClose }: { open: boolean; bankId: string; bankName: string; onClose: () => void }) {
  const [onlyUnused, setOnlyUnused] = React.useState(false);
  const q = useQuery({
    queryKey: ["assessments", "bank", bankId, "reuse"],
    enabled: open,
    queryFn: async () => (await api.get<Reuse>(`/question-banks/${bankId}/reuse`)).data,
  });
  const rows = (q.data?.rows ?? []).filter((r) => !onlyUnused || r.neverUsed);
  return (
    <Dialog open={open} onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="max-w-4xl">
        <DialogTitle>Usage report: {bankName}</DialogTitle>
        <DialogDescription>How often each question was put on a published assessment and how students did on it.</DialogDescription>
        {q.isPending ? <Skeleton className="h-48 w-full" /> : q.isError ? <ErrorState error={q.error} onRetry={() => q.refetch()} /> : (
          <div className="space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2 text-sm">
              <span>{q.data.total} questions · <strong>{q.data.neverUsed}</strong> never used</span>
              <Button size="sm" variant={onlyUnused ? "default" : "outline"} aria-pressed={onlyUnused} onClick={() => setOnlyUnused((v) => !v)}>Never used only</Button>
            </div>
            <div className="max-h-[55vh] overflow-auto rounded-lg border border-border">
              <table className="w-full text-sm">
                <caption className="sr-only">Question usage</caption>
                <thead className="sticky top-0 bg-muted text-left text-xs text-muted-foreground">
                  <tr>
                    <th scope="col" className="p-2 font-medium">Question</th><th scope="col" className="p-2 font-medium">Type</th>
                    <th scope="col" className="p-2 font-medium">Used in</th><th scope="col" className="p-2 font-medium">Answers</th>
                    <th scope="col" className="p-2 font-medium">Correct</th><th scope="col" className="p-2 font-medium">Avg score</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.length === 0 ? <tr><td colSpan={6} className="p-6 text-center text-muted-foreground">No questions to show.</td></tr> : rows.map((r) => (
                    <tr key={r.questionId} className="border-t border-border align-top">
                      <td className="max-w-md p-2"><span className="line-clamp-2">{r.stem}</span></td>
                      <td className="p-2 whitespace-nowrap">{typeLabel(r.qtype)}</td>
                      <td className="p-2 whitespace-nowrap">{r.neverUsed ? <Badge variant="warning">Never used</Badge> : `${r.assessments} assessment${r.assessments === 1 ? "" : "s"}`}</td>
                      <td className="p-2 tabular-nums">{r.attempts}</td>
                      <td className="p-2 tabular-nums">{r.correctPercent != null ? `${r.correctPercent}%` : "—"}</td>
                      <td className="p-2 tabular-nums">{r.averagePercent != null ? `${r.averagePercent}%` : "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
}
