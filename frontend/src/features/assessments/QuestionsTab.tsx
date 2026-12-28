import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowDown, ArrowUp, Dices, FolderOpen, Plus, Save, Trash2 } from "lucide-react";
import * as React from "react";
import { toast } from "sonner";
import { InlineError } from "@/components/app/States";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle,
} from "@/components/ui/dialog";
import { Input, Label, Select } from "@/components/ui/form-controls";
import { Skeleton } from "@/components/ui/skeleton";
import { api, errorMessage } from "@/lib/api";
import { cn } from "@/lib/utils";
import {
  QUESTION_TYPES, typeLabel,
  type AssessmentDetail, type AssessmentItem, type Bank, type StaffQuestion,
} from "./types";

/** One row while editing. Fixed rows keep the display fields the server returned. */
interface DraftItem {
  key: string;
  kind: "fixed" | "pool";
  questionId?: string;
  stem?: string | null;
  qtype?: string | null;
  qdifficulty?: string | null;
  inactive?: boolean;
  questionMarks?: number; // the question's own marks (shown as the default)
  marks: string; // fixed: override ("" = use the question's); pool: marks for each picked question
  bankId?: string;
  bankName?: string | null;
  pickCount?: number;
  difficulty?: string | null;
  tags?: string[];
  poolQtype?: string | null;
  eligible?: number | null;
  timeSec?: string; // per-question time limit in seconds ("" = none); a pool applies it to each picked question
}
interface DraftSection { key: string; title: string; instructions: string; timeMin?: string; allowBack?: boolean; items: DraftItem[] }

/** "" / blank / junk -> null (no limit). */
const toLimit = (v: string | undefined): number | null => {
  const n = Number((v ?? "").trim());
  return v && v.trim() && Number.isFinite(n) && n > 0 ? Math.round(n) : null;
};
const fmtSec = (n: number) => (n % 60 === 0 ? `${n / 60} min` : n >= 60 ? `${Math.floor(n / 60)} min ${n % 60} s` : `${n} s`);

let seq = 0;
const nextKey = () => `k${++seq}`;

function fromServer(d: AssessmentDetail): DraftSection[] {
  const sections = d.sections.map((s) => ({
    key: s.id,
    title: s.title,
    instructions: s.instructions ?? "",
    timeMin: s.timeLimitMinutes != null ? String(s.timeLimitMinutes) : "",
    allowBack: !!s.allowBackQuestions,
    items: s.items.map((i: AssessmentItem): DraftItem =>
      i.kind === "pool"
        ? {
            key: i.id, kind: "pool", marks: String(i.marks), bankId: i.bankId ?? undefined, bankName: i.bankName,
            pickCount: i.pickCount ?? 1, difficulty: i.poolDifficulty, tags: i.poolTags, poolQtype: i.poolQtype,
            eligible: i.eligible, timeSec: i.timeLimitSeconds != null ? String(i.timeLimitSeconds) : "",
          }
        : {
            key: i.id, kind: "fixed", questionId: i.questionId ?? undefined, stem: i.stem, qtype: i.qtype,
            qdifficulty: i.difficulty, inactive: i.inactive, marks: i.marksOverride != null ? String(i.marksOverride) : "",
            questionMarks: i.marksOverride != null ? undefined : i.marks,
            timeSec: i.timeLimitSeconds != null ? String(i.timeLimitSeconds) : "",
          },
    ),
  }));
  return sections;
}

function toPayload(sections: DraftSection[], version: number) {
  return {
    version,
    sections: sections.map((s) => ({
      title: s.title.trim(),
      instructions: s.instructions.trim() || null,
      timeLimitMinutes: toLimit(s.timeMin),
      // only meaningful when a question has its own time
      allowBackQuestions: !!s.allowBack && s.items.some((i) => !!toLimit(i.timeSec)),
      items: s.items.map((i) =>
        i.kind === "fixed"
          ? { kind: "fixed", questionId: i.questionId, marks: i.marks.trim() ? Number(i.marks) : null, timeLimitSeconds: toLimit(i.timeSec) }
          : {
              kind: "pool", bankId: i.bankId, pickCount: i.pickCount, marks: Number(i.marks), timeLimitSeconds: toLimit(i.timeSec),
              difficulty: i.difficulty || null, tags: i.tags ?? [], qtype: i.poolQtype || null,
            },
      ),
    })),
  };
}

// ---------------------------------------------------------------------------- pickers
function QuestionPicker({
  open, onClose, taken, onAdd,
}: { open: boolean; onClose: () => void; taken: Set<string>; onAdd: (qs: StaffQuestion[]) => void }) {
  const [bankId, setBankId] = React.useState("");
  const [q, setQ] = React.useState("");
  const [picked, setPicked] = React.useState<Map<string, StaffQuestion>>(new Map());
  React.useEffect(() => { if (open) { setPicked(new Map()); setQ(""); } }, [open]);
  const banks = useQuery({
    queryKey: ["assessments", "banks", "picker"],
    enabled: open,
    queryFn: async () => (await api.get<Bank[]>("/question-banks", { pageSize: 200, status: "active" })).data,
  });
  React.useEffect(() => { if (!bankId && banks.data?.length) setBankId(banks.data[0].id); }, [banks.data, bankId]);
  const qs = useQuery({
    queryKey: ["assessments", "picker-questions", bankId, q],
    enabled: open && !!bankId,
    queryFn: async () =>
      (await api.get<StaffQuestion[]>(`/question-banks/${bankId}/questions`, { pageSize: 100, q: q || undefined })).data,
  });
  const toggle = (x: StaffQuestion) =>
    setPicked((m) => { const n = new Map(m); if (n.has(x.id)) n.delete(x.id); else n.set(x.id, x); return n; });
  return (
    <Dialog open={open} onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="max-w-2xl">
        <DialogHeader>
          <DialogTitle>Add questions from a bank</DialogTitle>
          <DialogDescription>Tick the questions to add. Their current version is pinned when you publish.</DialogDescription>
        </DialogHeader>
        {banks.data && banks.data.length === 0 ? (
          <p className="text-sm text-muted-foreground">There are no question banks yet. Create one under Learning → Question bank first.</p>
        ) : (
          <div className="space-y-3">
            <div className="flex flex-wrap gap-2">
              <Select aria-label="Question bank" className="w-64" value={bankId} onChange={(e) => setBankId(e.target.value)}>
                {(banks.data ?? []).map((b) => <option key={b.id} value={b.id}>{b.name} ({b.questionCount})</option>)}
              </Select>
              <Input aria-label="Search questions" className="w-56" placeholder="Search text" value={q} onChange={(e) => setQ(e.target.value)} />
            </div>
            <div className="max-h-80 overflow-y-auto rounded-md border border-border">
              {qs.isLoading ? <Skeleton className="m-3 h-16" /> : !qs.data?.length ? (
                <p className="p-4 text-sm text-muted-foreground">No questions here.</p>
              ) : (
                <ul className="divide-y divide-border">
                  {qs.data.map((x) => {
                    const used = taken.has(x.id);
                    return (
                      <li key={x.id}>
                        <label className={cn("flex cursor-pointer items-start gap-3 p-3 hover:bg-muted/40", used && "cursor-not-allowed opacity-50")}>
                          <input type="checkbox" className="mt-1 size-4" disabled={used} checked={picked.has(x.id)} onChange={() => toggle(x)} />
                          <span className="min-w-0 flex-1">
                            <span className="line-clamp-2 text-sm">{x.stem}</span>
                            <span className="mt-1 flex flex-wrap gap-1.5">
                              <Badge variant="neutral">{typeLabel(x.qtype)}</Badge>
                              <Badge variant="neutral" className="capitalize">{x.difficulty}</Badge>
                              <Badge variant="info">{x.marks} marks</Badge>
                              {used && <Badge variant="warning">Already added</Badge>}
                            </span>
                          </span>
                        </label>
                      </li>
                    );
                  })}
                </ul>
              )}
            </div>
          </div>
        )}
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>Cancel</Button>
          <Button disabled={!picked.size} onClick={() => { onAdd([...picked.values()]); onClose(); }}>
            Add {picked.size || ""} question{picked.size === 1 ? "" : "s"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

function PoolDialog({
  open, onClose, onAdd,
}: { open: boolean; onClose: () => void; onAdd: (p: DraftItem) => void }) {
  const [bankId, setBankId] = React.useState("");
  const [pick, setPick] = React.useState("5");
  const [marks, setMarks] = React.useState("1");
  const [difficulty, setDifficulty] = React.useState("");
  const [qtype, setQtype] = React.useState("");
  const [tags, setTags] = React.useState("");
  const [error, setError] = React.useState<string | null>(null);
  React.useEffect(() => { if (open) { setPick("5"); setMarks("1"); setDifficulty(""); setQtype(""); setTags(""); setError(null); } }, [open]);
  const banks = useQuery({
    queryKey: ["assessments", "banks", "picker"],
    enabled: open,
    queryFn: async () => (await api.get<Bank[]>("/question-banks", { pageSize: 200, status: "active" })).data,
  });
  React.useEffect(() => { if (!bankId && banks.data?.length) setBankId(banks.data[0].id); }, [banks.data, bankId]);
  const submit = () => {
    const n = Number(pick), m = Number(marks);
    if (!bankId) return setError("Choose a bank");
    if (!Number.isInteger(n) || n < 1) return setError("Pick at least 1 question");
    if (!(m > 0)) return setError("Marks must be greater than zero");
    const bank = banks.data?.find((b) => b.id === bankId);
    onAdd({
      key: nextKey(), kind: "pool", bankId, bankName: bank?.name, pickCount: n, marks: String(m),
      difficulty: difficulty || null, poolQtype: qtype || null,
      tags: tags.split(",").map((t) => t.trim().toLowerCase()).filter(Boolean), eligible: null,
    });
    onClose();
  };
  return (
    <Dialog open={open} onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="max-w-md">
        <DialogHeader>
          <DialogTitle>Add a random pool</DialogTitle>
          <DialogDescription>Each student gets N questions drawn at random from the matching questions in a bank.</DialogDescription>
        </DialogHeader>
        <div className="space-y-3">
          <div className="space-y-1.5">
            <Label htmlFor="pool-bank">Bank</Label>
            <Select id="pool-bank" value={bankId} onChange={(e) => setBankId(e.target.value)}>
              {(banks.data ?? []).map((b) => <option key={b.id} value={b.id}>{b.name} ({b.questionCount})</option>)}
            </Select>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1.5">
              <Label htmlFor="pool-n">Questions to pick</Label>
              <Input id="pool-n" type="number" min={1} value={pick} onChange={(e) => setPick(e.target.value)} />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="pool-m">Marks for each</Label>
              <Input id="pool-m" type="number" min={0} step="0.5" value={marks} onChange={(e) => setMarks(e.target.value)} />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="pool-d">Difficulty</Label>
              <Select id="pool-d" value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
                <option value="">Any</option><option value="easy">Easy</option><option value="medium">Medium</option><option value="hard">Hard</option>
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="pool-t">Question type</Label>
              <Select id="pool-t" value={qtype} onChange={(e) => setQtype(e.target.value)}>
                <option value="">Any</option>
                {QUESTION_TYPES.map((t) => <option key={t.value} value={t.value}>{t.label}</option>)}
              </Select>
            </div>
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="pool-tags">Tags (optional, all must match)</Label>
            <Input id="pool-tags" value={tags} onChange={(e) => setTags(e.target.value)} placeholder="algebra, percentages" />
          </div>
          <InlineError message={error} />
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>Cancel</Button>
          <Button onClick={submit}>Add pool</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

// ---------------------------------------------------------------------------- tab
export function QuestionsTab({ detail, editable }: { detail: AssessmentDetail; editable: boolean }) {
  const qc = useQueryClient();
  const [sections, setSections] = React.useState<DraftSection[]>(() => fromServer(detail));
  const [dirty, setDirty] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);
  const [pickerFor, setPickerFor] = React.useState<string | null>(null);
  const [poolFor, setPoolFor] = React.useState<string | null>(null);

  // A fresh server copy (after save / refetch) replaces the local one unless there are unsaved edits.
  React.useEffect(() => {
    if (!dirty) setSections(fromServer(detail));
  }, [detail, dirty]);

  const change = (fn: (s: DraftSection[]) => DraftSection[]) => { setSections(fn); setDirty(true); };
  const patchSection = (key: string, p: Partial<DraftSection>) =>
    change((s) => s.map((x) => (x.key === key ? { ...x, ...p } : x)));
  const patchItem = (sk: string, ik: string, p: Partial<DraftItem>) =>
    change((s) => s.map((x) => (x.key === sk ? { ...x, items: x.items.map((i) => (i.key === ik ? { ...i, ...p } : i)) } : x)));
  const move = (sk: string, idx: number, dir: -1 | 1) =>
    change((s) => s.map((x) => {
      if (x.key !== sk) return x;
      const items = [...x.items]; const j = idx + dir;
      if (j < 0 || j >= items.length) return x;
      [items[idx], items[j]] = [items[j], items[idx]];
      return { ...x, items };
    }));
  const addQuestions = (sk: string, qs: StaffQuestion[]) =>
    change((s) => s.map((x) => x.key === sk ? {
      ...x,
      items: [...x.items, ...qs.map((q): DraftItem => ({
        key: nextKey(), kind: "fixed", questionId: q.id, stem: q.stem, qtype: q.qtype, qdifficulty: q.difficulty,
        marks: "", questionMarks: q.marks, timeSec: "",
      }))],
    } : x));

  const taken = new Set(sections.flatMap((s) => s.items.filter((i) => i.kind === "fixed").map((i) => i.questionId!)));
  const emptyTitle = sections.some((s) => !s.title.trim());

  const save = useMutation({
    mutationFn: async () => (await api.put<AssessmentDetail>(`/assessments/${detail.id}/structure`, toPayload(sections, detail.version))).data,
    onSuccess: (d) => {
      qc.setQueryData(["assessments", "detail", detail.id], d);
      void qc.invalidateQueries({ queryKey: ["assessments", "list"] });
      setDirty(false);
      setError(null);
      toast.success("Questions saved");
    },
    onError: (e) => setError(errorMessage(e)),
  });

  const total = sections.reduce((sum, s) => sum + s.items.reduce((a, i) => {
    const m = Number(i.marks || i.questionMarks || 0);
    return a + (i.kind === "pool" ? m * (i.pickCount ?? 0) : m);
  }, 0), 0);

  const sectionMinutes = sections.reduce((a, s) => a + (toLimit(s.timeMin) ?? 0), 0);
  const overDuration = !!detail.durationMinutes && sectionMinutes > detail.durationMinutes;

  /** Equal split of a section's time: a pool counts each picked question; floor keeps the total within the limit. */
  const splitInfo = (s: DraftSection): { share: number; n: number; block: string | null } => {
    const limit = toLimit(s.timeMin);
    const n = s.items.reduce((a, i) => a + (i.kind === "pool" ? (i.pickCount ?? 0) : 1), 0);
    if (!limit) return { share: 0, n, block: "Set a section time limit first." };
    if (n < 1) return { share: 0, n, block: "Add questions to this section first." };
    const share = Math.floor((limit * 60) / n);
    if (share < 10) {
      return { share, n, block: `Not enough time: ${n} questions in ${limit} min gives only ${share} s each (minimum 10 s). Increase the section time or remove questions.` };
    }
    return { share, n, block: null };
  };

  return (
    <div className="space-y-4">
      {!editable && (
        <p className="rounded-md border border-border bg-muted/40 px-3 py-2 text-sm text-muted-foreground">
          The questions are frozen once an assessment is published, so a student can never see a paper change underneath them.
          Fixed questions are pinned to the version that was current at publishing; a later edit in the bank does not affect this paper.
        </p>
      )}
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-sm text-muted-foreground">Total: <strong className="text-foreground">{Math.round(total * 100) / 100} marks</strong></span>
        {sectionMinutes > 0 && (
          <span className="text-sm text-muted-foreground">
            Section limits: <strong className={cn(overDuration ? "text-destructive" : "text-foreground")}>{sectionMinutes} min</strong>
            {detail.durationMinutes ? <> of {detail.durationMinutes} min overall</> : <> (the overall time, as none is set in Settings)</>}
            {overDuration && " — too long: reduce a section or raise the overall duration"}
          </span>
        )}
        {dirty && <Badge variant="warning">Unsaved changes</Badge>}
        <div className="ml-auto flex gap-2">
          {editable && (
            <>
              <Button variant="outline" onClick={() => change((s) => [...s, { key: nextKey(), title: `Section ${s.length + 1}`, instructions: "", items: [] }])}>
                <Plus /> Add section
              </Button>
              <Button loading={save.isPending} disabled={!dirty || emptyTitle || !sections.length} onClick={() => { setError(null); save.mutate(); }}>
                <Save /> Save questions
              </Button>
            </>
          )}
        </div>
      </div>
      <InlineError message={error} />

      {!sections.length && (
        <div className="rounded-lg border border-dashed border-border bg-card px-6 py-10 text-center text-sm text-muted-foreground">
          {editable ? "No sections yet. Click “Add section”, then add questions from your banks." : "This assessment has no questions."}
        </div>
      )}

      {sections.map((s, si) => (
        <section key={s.key} className="space-y-3 rounded-lg border border-border bg-card p-4">
          <div className="flex flex-wrap items-center gap-2">
            {editable ? (
              <Input aria-label="Section title" className="max-w-sm font-medium" value={s.title} maxLength={160} onChange={(e) => patchSection(s.key, { title: e.target.value })} />
            ) : <h3 className="font-medium">{s.title}</h3>}
            {editable && (
              <div className="ml-auto flex flex-wrap gap-2">
                <Button size="sm" variant="outline" onClick={() => setPickerFor(s.key)}><FolderOpen /> From bank</Button>
                <Button size="sm" variant="outline" onClick={() => setPoolFor(s.key)}><Dices /> Random pool</Button>
                <Button size="sm" variant="ghost" aria-label={`Remove section ${s.title}`} onClick={() => change((all) => all.filter((x) => x.key !== s.key))}><Trash2 /></Button>
              </div>
            )}
          </div>
          {editable && (
            <Input aria-label="Section instructions" placeholder="Instructions for this section (optional)" value={s.instructions} maxLength={4000} onChange={(e) => patchSection(s.key, { instructions: e.target.value })} />
          )}
          {(editable || toLimit(s.timeMin)) && (
            <div className="flex flex-wrap items-end gap-3 rounded-md bg-muted/40 px-3 py-2">
              <div className="w-40">
                <Label htmlFor={`st-${s.key}`} className="text-xs">Section time limit (min)</Label>
                <Input
                  id={`st-${s.key}`} type="number" min={1} max={1440} step={1} disabled={!editable} placeholder="No limit"
                  value={s.timeMin ?? ""} onChange={(e) => patchSection(s.key, { timeMin: e.target.value })}
                />
              </div>
              {editable && s.items.length > 0 && (
                <Button
                  size="sm" variant="outline" disabled={!toLimit(s.timeMin) && !s.items.some((i) => toLimit(i.timeSec))}
                  title="Copy the time of the first timed question to every question in this section"
                  onClick={() => {
                    const first = s.items.find((i) => toLimit(i.timeSec))?.timeSec ?? "";
                    change((all) => all.map((x) => x.key === s.key ? { ...x, items: x.items.map((i) => ({ ...i, timeSec: first })) } : x));
                  }}
                >
                  Apply first question time to all
                </Button>
              )}
              {editable && s.items.length > 0 && (
                <Button
                  size="sm" variant="outline" disabled={!!splitInfo(s).block}
                  title={splitInfo(s).block ?? `Give every question the same time: ${splitInfo(s).share} s each (section time ÷ ${splitInfo(s).n} questions)`}
                  onClick={() => {
                    const { share, block } = splitInfo(s);
                    if (block) return;
                    change((all) => all.map((x) => x.key === s.key ? { ...x, items: x.items.map((i) => ({ ...i, timeSec: String(share) })) } : x));
                  }}
                >
                  Split section time equally
                </Button>
              )}
              {editable && !!toLimit(s.timeMin) && s.items.length > 0 && splitInfo(s).block && (
                <p className="basis-full text-xs text-destructive">{splitInfo(s).block}</p>
              )}
              {s.items.some((i) => toLimit(i.timeSec)) && (
                <>
                  <label htmlFor={`sb-${s.key}`} className="flex basis-full items-start gap-2 text-sm">
                    <input
                      id={`sb-${s.key}`} type="checkbox" className="mt-0.5 size-4" disabled={!editable}
                      checked={!!s.allowBack} onChange={(e) => patchSection(s.key, { allowBack: e.target.checked })}
                    />
                    <span>
                      Allow going back to previous questions
                      <span className="block text-xs text-muted-foreground">
                        Off (default): one-way. A question locks for good when its time is up or the student presses Next.
                        On: after Next, a student can return to an earlier question and change the answer until that question's own timer runs out. Timers keep running while a student is on another question.
                      </span>
                    </span>
                  </label>
                  {!toLimit(s.timeMin) && (
                    <p className="basis-full text-xs text-muted-foreground">
                      This section has no section limit, so its time is the sum of its question limits.
                    </p>
                  )}
                </>
              )}
              {!!toLimit(s.timeMin) && !s.items.some((i) => toLimit(i.timeSec)) && (
                <p className="basis-full text-xs text-muted-foreground">
                  Students can move freely between these questions until the section time ends; the section is then locked for good.
                </p>
              )}
            </div>
          )}
          {!s.items.length ? (
            <p className="text-sm text-muted-foreground">No questions in this section yet.</p>
          ) : (
            <ol className="space-y-2">
              {s.items.map((it, idx) => (
                <li key={it.key} className="flex items-start gap-3 rounded-md border border-border p-3">
                  <span className="mt-0.5 w-6 shrink-0 text-sm tabular-nums text-muted-foreground">{si + 1}.{idx + 1}</span>
                  <div className="min-w-0 flex-1 space-y-1">
                    {it.kind === "fixed" ? (
                      <>
                        <p className="line-clamp-2 text-sm">{it.stem ?? "Question unavailable"}</p>
                        <div className="flex flex-wrap gap-1.5">
                          {it.qtype && <Badge variant="neutral">{typeLabel(it.qtype)}</Badge>}
                          {it.qdifficulty && <Badge variant="neutral" className="capitalize">{it.qdifficulty}</Badge>}
                          {it.inactive && <Badge variant="danger">Archived or removed: replace it</Badge>}
                        </div>
                      </>
                    ) : (
                      <>
                        <p className="text-sm font-medium"><Dices className="mr-1 inline size-4" aria-hidden />Pick {it.pickCount} random from “{it.bankName ?? "bank"}”</p>
                        <div className="flex flex-wrap gap-1.5">
                          {it.difficulty && <Badge variant="neutral" className="capitalize">{it.difficulty}</Badge>}
                          {it.poolQtype && <Badge variant="neutral">{typeLabel(it.poolQtype)}</Badge>}
                          {(it.tags ?? []).map((t) => <Badge key={t} variant="info">{t}</Badge>)}
                          {it.eligible != null && (
                            <Badge variant={it.eligible >= (it.pickCount ?? 0) ? "success" : "danger"}>{it.eligible} match now</Badge>
                          )}
                          {it.eligible == null && <Badge variant="neutral">Save to see how many match</Badge>}
                        </div>
                      </>
                    )}
                  </div>
                  <div className="w-28 shrink-0">
                    <Label htmlFor={`t-${it.key}`} className="text-xs">{it.kind === "pool" ? "Seconds each" : "Seconds"}</Label>
                    <Input
                      id={`t-${it.key}`} type="number" min={10} max={86400} step={1} disabled={!editable} placeholder="No limit"
                      value={it.timeSec ?? ""} onChange={(e) => patchItem(s.key, it.key, { timeSec: e.target.value })}
                    />
                    {toLimit(it.timeSec) != null && toLimit(it.timeSec)! >= 60 && (
                      <p className="mt-0.5 text-xs text-muted-foreground">{fmtSec(toLimit(it.timeSec)!)}</p>
                    )}
                  </div>
                  <div className="w-28 shrink-0">
                    <Label htmlFor={`m-${it.key}`} className="text-xs">{it.kind === "pool" ? "Marks each" : "Marks"}</Label>
                    <Input
                      id={`m-${it.key}`} type="number" min={0} step="0.5" disabled={!editable}
                      placeholder={it.questionMarks != null ? String(it.questionMarks) : ""}
                      value={it.marks} onChange={(e) => patchItem(s.key, it.key, { marks: e.target.value })}
                    />
                  </div>
                  {editable && (
                    <div className="flex shrink-0 flex-col gap-1">
                      <Button size="sm" variant="ghost" aria-label="Move up" disabled={idx === 0} onClick={() => move(s.key, idx, -1)}><ArrowUp /></Button>
                      <Button size="sm" variant="ghost" aria-label="Move down" disabled={idx === s.items.length - 1} onClick={() => move(s.key, idx, 1)}><ArrowDown /></Button>
                      <Button size="sm" variant="ghost" aria-label="Remove question" onClick={() => change((all) => all.map((x) => x.key === s.key ? { ...x, items: x.items.filter((i) => i.key !== it.key) } : x))}><Trash2 /></Button>
                    </div>
                  )}
                </li>
              ))}
            </ol>
          )}
        </section>
      ))}

      <QuestionPicker
        open={pickerFor !== null} onClose={() => setPickerFor(null)} taken={taken}
        onAdd={(qs) => pickerFor && addQuestions(pickerFor, qs)}
      />
      <PoolDialog
        open={poolFor !== null} onClose={() => setPoolFor(null)}
        onAdd={(p) => poolFor && change((all) => all.map((x) => x.key === poolFor ? { ...x, items: [...x.items, p] } : x))}
      />
    </div>
  );
}
