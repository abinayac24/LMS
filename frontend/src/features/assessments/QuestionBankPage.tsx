import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Archive, ArchiveRestore, BarChart3, FileUp, FolderPlus, Pencil, Plus, Search } from "lucide-react";
import * as React from "react";
import { toast } from "sonner";
import { PageHeader } from "@/components/app/Common";
import { EmptyState, ErrorState } from "@/components/app/States";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle,
} from "@/components/ui/dialog";
import { Input, Label, Select } from "@/components/ui/form-controls";
import { Skeleton } from "@/components/ui/skeleton";
import { MarkdownView } from "@/features/lms/builder/MarkdownView";
import { api, errorMessage } from "@/lib/api";
import { P } from "@/lib/permissions";
import { cn } from "@/lib/utils";
import { useAuth } from "@/stores/authStore";
import { BankReuseDialog } from "./BankReuseDialog";
import { ImportDialog } from "./ImportDialog";
import { QuestionDialog } from "./QuestionDialog";
import { QUESTION_TYPES, typeLabel, type Bank, type StaffQuestion } from "./types";

const DIFF_VARIANT = { easy: "success", medium: "warning", hard: "danger" } as const;

function BankDialog({ open, bank, onClose }: { open: boolean; bank: Bank | null; onClose: () => void }) {
  const qc = useQueryClient();
  const [name, setName] = React.useState("");
  const [description, setDescription] = React.useState("");
  const [error, setError] = React.useState<string | null>(null);
  React.useEffect(() => {
    if (open) { setName(bank?.name ?? ""); setDescription(bank?.description ?? ""); setError(null); }
  }, [open, bank]);
  const save = useMutation({
    mutationFn: () =>
      bank
        ? api.patch(`/question-banks/${bank.id}`, { name: name.trim(), description: description.trim() || null, version: bank.version })
        : api.post("/question-banks", { name: name.trim(), description: description.trim() || null }),
    onSuccess: () => {
      toast.success(bank ? "Bank updated" : "Bank created");
      void qc.invalidateQueries({ queryKey: ["assessments"] });
      onClose();
    },
    onError: (e) => setError(errorMessage(e)),
  });
  return (
    <Dialog open={open} onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="max-w-md">
        <DialogHeader><DialogTitle>{bank ? "Edit question bank" : "New question bank"}</DialogTitle></DialogHeader>
        <div className="space-y-3">
          <div className="space-y-1.5">
            <Label htmlFor="bank-name">Name</Label>
            <Input id="bank-name" value={name} maxLength={160} onChange={(e) => setName(e.target.value)} placeholder="e.g. Quantitative Aptitude" />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="bank-desc">Description (optional)</Label>
            <Input id="bank-desc" value={description} maxLength={2000} onChange={(e) => setDescription(e.target.value)} />
          </div>
          {error && <p role="alert" className="text-sm text-danger-text">{error}</p>}
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>Cancel</Button>
          <Button disabled={!name.trim() || save.isPending} onClick={() => { setError(null); save.mutate(); }}>Save</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

function QuestionCard({ q, canManage, onEdit, onToggle }: {
  q: StaffQuestion; canManage: boolean; onEdit: () => void; onToggle: () => void;
}) {
  const correct = new Set(q.key.correct ?? []);
  return (
    <article className="space-y-2 rounded-lg border border-border bg-card p-4">
      <div className="flex flex-wrap items-center gap-2">
        <Badge variant="primary">{typeLabel(q.qtype)}</Badge>
        <Badge variant={DIFF_VARIANT[q.difficulty]} className="capitalize">{q.difficulty}</Badge>
        <span className="text-xs text-muted-foreground">{q.marks} mark{q.marks === 1 ? "" : "s"} · v{q.versionNo}</span>
        {q.topic && <Badge variant="outline">{q.topic}</Badge>}
        {q.tags.map((t) => <Badge key={t} variant="neutral">#{t}</Badge>)}
        {canManage && (
          <span className="ml-auto flex gap-1">
            <Button variant="ghost" size="sm" onClick={onEdit} disabled={q.status === "archived"}><Pencil className="size-4" /> Edit</Button>
            <Button variant="ghost" size="sm" onClick={onToggle}>
              {q.status === "active" ? <><Archive className="size-4" /> Archive</> : <><ArchiveRestore className="size-4" /> Restore</>}
            </Button>
          </span>
        )}
      </div>
      {q.passage && <p className="rounded-md bg-muted p-2 text-xs text-muted-foreground line-clamp-3">{q.passage}</p>}
      <MarkdownView source={q.stem} className="[&_p]:my-1" />
      {q.options.length > 0 && (
        <ul className="space-y-1 text-sm">
          {q.options.map((o, i) => (
            <li key={i} className={cn("rounded px-2 py-1", correct.has(i) ? "bg-success-subtle text-success-text" : "text-muted-foreground")}>
              {String.fromCharCode(65 + i)}. {o} {correct.has(i) && <span className="sr-only">(correct)</span>}
            </li>
          ))}
        </ul>
      )}
      {q.qtype === "true_false" && <p className="text-sm text-success-text">Correct: {q.key.correct?.[0] === 0 ? "True" : "False"}</p>}
      {q.key.answers && (
        <p className="text-sm text-success-text">Accepted: {q.key.answers.map((g) => g.join(" / ")).join("  |  ")}</p>
      )}
      {q.explanation && <p className="border-l-2 border-border pl-3 text-xs text-muted-foreground">Explanation: {q.explanation}</p>}
    </article>
  );
}

export function QuestionBankPage() {
  const qc = useQueryClient();
  const canManage = useAuth((s) => s.can(P.ASSESSMENT_MANAGE));
  const [bankId, setBankId] = React.useState<string | null>(null);
  const [showArchivedBanks, setShowArchivedBanks] = React.useState(false);
  const [bankDialog, setBankDialog] = React.useState<{ open: boolean; bank: Bank | null }>({ open: false, bank: null });
  const [qDialog, setQDialog] = React.useState<{ open: boolean; q: StaffQuestion | null }>({ open: false, q: null });
  const [importOpen, setImportOpen] = React.useState(false);
  const [reuseOpen, setReuseOpen] = React.useState(false);
  const [search, setSearch] = React.useState("");
  const [type, setType] = React.useState("");
  const [difficulty, setDifficulty] = React.useState("");
  const [showArchived, setShowArchived] = React.useState(false);

  const banks = useQuery({
    queryKey: ["assessments", "banks", showArchivedBanks],
    queryFn: async () =>
      (await api.get<Bank[]>("/question-banks", { pageSize: 200, status: showArchivedBanks ? "archived" : "active" })).data,
  });
  const bank = banks.data?.find((b) => b.id === bankId) ?? null;
  React.useEffect(() => {
    if (!bankId && banks.data?.length) setBankId(banks.data[0].id);
  }, [banks.data, bankId]);

  const questions = useQuery({
    queryKey: ["assessments", "questions", bankId, search, type, difficulty, showArchived],
    enabled: !!bankId,
    queryFn: async () =>
      (await api.get<StaffQuestion[]>(`/question-banks/${bankId}/questions`, {
        pageSize: 100, q: search || undefined, qtype: type || undefined, difficulty: difficulty || undefined,
        status: showArchived ? "archived" : "active",
      })).data,
  });

  const toggleQuestion = useMutation({
    mutationFn: (q: StaffQuestion) =>
      api.post(`/questions/${q.id}/status`, { status: q.status === "active" ? "archived" : "active", version: q.version }),
    onSuccess: () => void qc.invalidateQueries({ queryKey: ["assessments"] }),
    onError: (e) => toast.error(errorMessage(e)),
  });
  const toggleBank = useMutation({
    mutationFn: (b: Bank) =>
      api.patch(`/question-banks/${b.id}`, { status: b.status === "active" ? "archived" : "active", version: b.version }),
    onSuccess: () => { setBankId(null); void qc.invalidateQueries({ queryKey: ["assessments"] }); },
    onError: (e) => toast.error(errorMessage(e)),
  });

  return (
    <div className="space-y-5">
      <PageHeader
        title="Question bank"
        description="Reusable questions for quizzes, tests and exams. Editing a question creates a new version, so published assessments never change."
        actions={canManage ? (
          <Button onClick={() => setBankDialog({ open: true, bank: null })}><FolderPlus className="size-4" /> New bank</Button>
        ) : undefined}
      />

      <div className="grid gap-5 lg:grid-cols-[18rem_1fr]">
        <aside aria-label="Question banks" className="space-y-2">
          {banks.isLoading && <Skeleton className="h-24 w-full" />}
          {banks.error && <ErrorState error={banks.error} onRetry={() => void banks.refetch()} />}
          {banks.data?.length === 0 && (
            <EmptyState title={showArchivedBanks ? "No archived banks" : "No question banks yet"}
              description={canManage ? "Create a bank, then add questions to it." : undefined} />
          )}
          <ul className="space-y-1">
            {banks.data?.map((b) => (
              <li key={b.id}>
                <button
                  type="button" onClick={() => setBankId(b.id)} aria-current={b.id === bankId}
                  className={cn("flex w-full items-center justify-between rounded-md border px-3 py-2 text-left text-sm transition-colors",
                    b.id === bankId ? "border-primary bg-accent" : "border-border bg-card hover:bg-muted")}
                >
                  <span className="truncate font-medium">{b.name}</span>
                  <Badge variant="neutral">{b.questionCount}</Badge>
                </button>
              </li>
            ))}
          </ul>
          <label className="flex items-center gap-2 text-xs text-muted-foreground">
            <input type="checkbox" className="size-3.5" checked={showArchivedBanks} onChange={(e) => { setShowArchivedBanks(e.target.checked); setBankId(null); }} />
            Show archived banks
          </label>
        </aside>

        <section aria-label="Questions" className="min-w-0 space-y-4">
          {!bank ? (
            <EmptyState title="Select a question bank" description="Pick a bank on the left to see and add its questions." />
          ) : (
            <>
              <div className="flex flex-wrap items-center gap-2">
                <h2 className="text-lg font-semibold">{bank.name}</h2>
                {canManage && (
                  <>
                    <Button variant="ghost" size="sm" onClick={() => setBankDialog({ open: true, bank })}><Pencil className="size-4" /> Rename</Button>
                    <Button variant="ghost" size="sm" onClick={() => setReuseOpen(true)}><BarChart3 className="size-4" /> Usage report</Button>
                    <Button variant="ghost" size="sm" onClick={() => toggleBank.mutate(bank)}>
                      {bank.status === "active" ? <><Archive className="size-4" /> Archive bank</> : <><ArchiveRestore className="size-4" /> Restore bank</>}
                    </Button>
                    {bank.status === "active" && (
                      <span className="ml-auto flex gap-2">
                        <Button variant="outline" onClick={() => setImportOpen(true)}><FileUp className="size-4" /> Import</Button>
                        <Button onClick={() => setQDialog({ open: true, q: null })}><Plus className="size-4" /> Add question</Button>
                      </span>
                    )}
                  </>
                )}
              </div>
              {bank.description && <p className="text-sm text-muted-foreground">{bank.description}</p>}

              <div className="flex flex-wrap items-center gap-2">
                <div className="relative min-w-48 flex-1">
                  <Search className="pointer-events-none absolute left-2.5 top-2.5 size-4 text-muted-foreground" aria-hidden />
                  <Input className="pl-8" placeholder="Search questions or topics" aria-label="Search questions" value={search} onChange={(e) => setSearch(e.target.value)} />
                </div>
                <Select className="w-44" aria-label="Filter by type" value={type} onChange={(e) => setType(e.target.value)}>
                  <option value="">All types</option>
                  {QUESTION_TYPES.map((t) => <option key={t.value} value={t.value}>{t.label}</option>)}
                </Select>
                <Select className="w-36" aria-label="Filter by difficulty" value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
                  <option value="">Any difficulty</option>
                  <option value="easy">Easy</option><option value="medium">Medium</option><option value="hard">Hard</option>
                </Select>
                <label className="flex items-center gap-2 text-sm">
                  <input type="checkbox" className="size-4" checked={showArchived} onChange={(e) => setShowArchived(e.target.checked)} /> Archived
                </label>
              </div>

              {questions.isLoading && <Skeleton className="h-32 w-full" />}
              {questions.error && <ErrorState error={questions.error} onRetry={() => void questions.refetch()} />}
              {questions.data?.length === 0 && (
                <EmptyState title="No questions found" description={canManage ? "Add the first question with the button above." : undefined} />
              )}
              <div className="space-y-3">
                {questions.data?.map((q) => (
                  <QuestionCard key={q.id} q={q} canManage={canManage}
                    onEdit={() => setQDialog({ open: true, q })} onToggle={() => toggleQuestion.mutate(q)} />
                ))}
              </div>
            </>
          )}
        </section>
      </div>

      <BankDialog open={bankDialog.open} bank={bankDialog.bank} onClose={() => setBankDialog({ open: false, bank: null })} />
      {bankId && bank && <ImportDialog open={importOpen} bankId={bankId} bankName={bank.name} onClose={() => setImportOpen(false)} />}
      {bankId && bank && <BankReuseDialog open={reuseOpen} bankId={bankId} bankName={bank.name} onClose={() => setReuseOpen(false)} />}
      {bankId && (
        <QuestionDialog open={qDialog.open} bankId={bankId} question={qDialog.q} onClose={() => setQDialog({ open: false, q: null })} />
      )}
    </div>
  );
}
