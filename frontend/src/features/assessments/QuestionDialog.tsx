import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Plus, Trash2 } from "lucide-react";
import * as React from "react";
import { toast } from "sonner";
import { InlineError } from "@/components/app/States";
import { Button } from "@/components/ui/button";
import {
  Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle,
} from "@/components/ui/dialog";
import { Input, Label, Select, Textarea } from "@/components/ui/form-controls";
import { MarkdownView } from "@/features/lms/builder/MarkdownView";
import { api, errorMessage } from "@/lib/api";
import { QUESTION_TYPES, type QuestionType, type StaffQuestion } from "./types";

interface Draft {
  qtype: QuestionType;
  stem: string;
  passage: string;
  difficulty: "easy" | "medium" | "hard";
  topic: string;
  tags: string;
  marks: string;
  options: string[];
  correct: number[];
  answers: string[]; // one comma-separated line per blank / one for short answer
  caseSensitive: boolean;
  numeric: boolean;
  tolerance: string;
  explanation: string;
  rubric: string;
}

const blank = (): Draft => ({
  qtype: "single_mcq", stem: "", passage: "", difficulty: "medium", topic: "", tags: "", marks: "1",
  options: ["", ""], correct: [], answers: [""], caseSensitive: false, numeric: false, tolerance: "0",
  explanation: "", rubric: "",
});

function fromQuestion(q: StaffQuestion): Draft {
  return {
    qtype: q.qtype, stem: q.stem, passage: q.passage ?? "", difficulty: q.difficulty, topic: q.topic ?? "",
    tags: q.tags.join(", "), marks: String(q.marks),
    options: q.qtype === "true_false" ? ["", ""] : q.options.length ? q.options : ["", ""],
    correct: q.key.correct ?? [],
    answers: q.key.answers ? q.key.answers.map((g) => g.join(", ")) : [""],
    caseSensitive: !!q.key.caseSensitive, numeric: !!q.key.numeric, tolerance: String(q.key.tolerance ?? 0),
    explanation: q.explanation ?? "", rubric: q.key.rubric ?? "",
  };
}

const BLANKS = /_{3,}|\{\{\s*\d*\s*\}\}/g;
const blankCount = (s: string) => (s.match(BLANKS) ?? []).length;

function toPayload(d: Draft) {
  const base = {
    qtype: d.qtype, stem: d.stem.trim(), passage: d.passage.trim() || null, difficulty: d.difficulty,
    topic: d.topic.trim() || null, marks: Number(d.marks) || 1, explanation: d.explanation.trim() || null,
    tags: d.tags.split(",").map((t) => t.trim()).filter(Boolean),
  };
  if (d.qtype === "single_mcq" || d.qtype === "multi_mcq") {
    return { ...base, options: d.options.map((o) => o.trim()), correct: d.correct };
  }
  if (d.qtype === "true_false") return { ...base, options: [], correct: d.correct };
  if (d.qtype === "descriptive") return { ...base, rubric: d.rubric.trim() || null };
  const count = d.qtype === "fill_blank" ? blankCount(d.stem) : 1;
  const answers = Array.from({ length: count }, (_, i) =>
    (d.answers[i] ?? "").split(",").map((a) => a.trim()).filter(Boolean));
  return {
    ...base, answers, caseSensitive: d.caseSensitive, numeric: d.numeric,
    tolerance: d.numeric ? Number(d.tolerance) || 0 : 0,
  };
}

/** The manual question builder: create a question in a bank, or edit one (which stores a new version). */
export function QuestionDialog({
  open, bankId, question, onClose, submit, draftMode = false,
}: {
  open: boolean; bankId: string; question: StaffQuestion | null; onClose: () => void;
  /** Draft review: save through this instead of the question endpoints (the type stays editable). */
  submit?: (payload: ReturnType<typeof toPayload>) => Promise<unknown>;
  draftMode?: boolean;
}) {
  const qc = useQueryClient();
  const [d, setD] = React.useState<Draft>(blank);
  const [error, setError] = React.useState<string | null>(null);
  const [preview, setPreview] = React.useState(false);

  React.useEffect(() => {
    if (open) {
      setD(question ? fromQuestion(question) : blank());
      setError(null);
      setPreview(false);
    }
  }, [open, question]);

  const set = <K extends keyof Draft>(k: K, v: Draft[K]) => setD((p) => ({ ...p, [k]: v }));
  const isOptions = d.qtype === "single_mcq" || d.qtype === "multi_mcq";
  const blanks = d.qtype === "fill_blank" ? blankCount(d.stem) : d.qtype === "short_answer" ? 1 : 0;

  const save = useMutation({
    mutationFn: async () => {
      const payload = toPayload(d);
      if (submit) return submit(payload);
      if (question) return api.put(`/questions/${question.id}`, { ...payload, version: question.version });
      return api.post(`/question-banks/${bankId}/questions`, payload);
    },
    onSuccess: () => {
      toast.success(draftMode ? "Draft saved" : question ? "Question saved as a new version" : "Question added");
      void qc.invalidateQueries({ queryKey: ["assessments"] });
      onClose();
    },
    onError: (e) => setError(errorMessage(e)),
  });

  const toggleCorrect = (i: number) =>
    set("correct", d.qtype === "multi_mcq"
      ? d.correct.includes(i) ? d.correct.filter((x) => x !== i) : [...d.correct, i]
      : [i]);

  return (
    <Dialog open={open} onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="max-h-[90vh] max-w-2xl overflow-y-auto">
        <DialogHeader>
          <DialogTitle>{draftMode ? "Review extracted question" : question ? "Edit question" : "Add a question"}</DialogTitle>
          <DialogDescription>
            {draftMode ? "Fix anything the import got wrong. This only changes the draft; nothing enters the bank until you approve it." : question
              ? `Saving creates version ${question.versionNo + 1}. Assessments that already use this question keep the version they were published with.`
              : "Answers and explanations are stored separately and are never shown to students before the review stage."}
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4">
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label htmlFor="q-type">Question type</Label>
              <Select
                id="q-type" value={d.qtype} disabled={!!question && !draftMode}
                onChange={(e) => setD((p) => ({ ...p, qtype: e.target.value as QuestionType, correct: [] }))}
              >
                {QUESTION_TYPES.map((t) => <option key={t.value} value={t.value}>{t.label}</option>)}
              </Select>
              <p className="text-xs text-muted-foreground">{QUESTION_TYPES.find((t) => t.value === d.qtype)?.hint}</p>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div className="space-y-1.5">
                <Label htmlFor="q-diff">Difficulty</Label>
                <Select id="q-diff" value={d.difficulty} onChange={(e) => set("difficulty", e.target.value as Draft["difficulty"])}>
                  <option value="easy">Easy</option><option value="medium">Medium</option><option value="hard">Hard</option>
                </Select>
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="q-marks">Marks</Label>
                <Input id="q-marks" type="number" min="0.5" step="0.5" value={d.marks} onChange={(e) => set("marks", e.target.value)} />
              </div>
            </div>
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="q-passage">Passage / context (optional)</Label>
            <Textarea id="q-passage" rows={2} maxLength={12000} value={d.passage} onChange={(e) => set("passage", e.target.value)}
              placeholder="Reading passage or data shared by logical / verbal questions" />
          </div>

          <div className="space-y-1.5">
            <div className="flex items-center justify-between">
              <Label htmlFor="q-stem">Question</Label>
              <button type="button" className="text-xs text-primary underline-offset-2 hover:underline" onClick={() => setPreview((p) => !p)}>
                {preview ? "Edit" : "Preview"}
              </button>
            </div>
            {preview
              ? <div className="rounded-md border border-border p-3"><MarkdownView source={d.stem} /></div>
              : <Textarea id="q-stem" rows={4} maxLength={8000} value={d.stem} onChange={(e) => set("stem", e.target.value)}
                  placeholder={d.qtype === "fill_blank" ? "The capital of France is ___." : "Type the question (Markdown supported)"} />}
          </div>

          {isOptions && (
            <fieldset className="space-y-2">
              <legend className="text-sm font-medium">Options — tick the correct {d.qtype === "multi_mcq" ? "ones" : "one"}</legend>
              {d.options.map((o, i) => (
                <div key={i} className="flex items-center gap-2">
                  <input
                    type={d.qtype === "multi_mcq" ? "checkbox" : "radio"} name="q-correct" className="size-4"
                    checked={d.correct.includes(i)} onChange={() => toggleCorrect(i)} aria-label={`Option ${i + 1} is correct`}
                  />
                  <Input value={o} maxLength={500} placeholder={`Option ${i + 1}`} aria-label={`Option ${i + 1}`}
                    onChange={(e) => set("options", d.options.map((x, j) => (j === i ? e.target.value : x)))} />
                  <Button type="button" variant="ghost" size="icon" aria-label={`Remove option ${i + 1}`} disabled={d.options.length <= 2}
                    onClick={() => setD((p) => ({
                      ...p, options: p.options.filter((_, j) => j !== i),
                      correct: p.correct.filter((c) => c !== i).map((c) => (c > i ? c - 1 : c)),
                    }))}>
                    <Trash2 className="size-4" />
                  </Button>
                </div>
              ))}
              {d.options.length < 10 && (
                <Button type="button" variant="outline" size="sm" onClick={() => set("options", [...d.options, ""])}>
                  <Plus className="size-4" /> Add option
                </Button>
              )}
            </fieldset>
          )}

          {d.qtype === "true_false" && (
            <fieldset className="space-y-2">
              <legend className="text-sm font-medium">Correct answer</legend>
              {["True", "False"].map((label, i) => (
                <label key={label} className="flex items-center gap-2 text-sm">
                  <input type="radio" name="q-tf" className="size-4" checked={d.correct[0] === i} onChange={() => set("correct", [i])} />
                  {label}
                </label>
              ))}
            </fieldset>
          )}

          {blanks > 0 && (
            <fieldset className="space-y-2">
              <legend className="text-sm font-medium">
                {d.qtype === "fill_blank" ? "Accepted answers per blank" : "Accepted answers"}
              </legend>
              {Array.from({ length: blanks }, (_, i) => (
                <div key={i} className="space-y-1">
                  <Input
                    value={d.answers[i] ?? ""} aria-label={`Accepted answers for ${d.qtype === "fill_blank" ? `blank ${i + 1}` : "the answer"}`}
                    placeholder={`${d.qtype === "fill_blank" ? `Blank ${i + 1}` : "Answer"}: separate alternatives with commas`}
                    onChange={(e) => setD((p) => {
                      const next = [...p.answers];
                      next[i] = e.target.value;
                      return { ...p, answers: next };
                    })}
                  />
                </div>
              ))}
              <div className="flex flex-wrap gap-4 text-sm">
                <label className="flex items-center gap-2"><input type="checkbox" className="size-4" checked={d.caseSensitive} onChange={(e) => set("caseSensitive", e.target.checked)} /> Case sensitive</label>
                <label className="flex items-center gap-2"><input type="checkbox" className="size-4" checked={d.numeric} onChange={(e) => set("numeric", e.target.checked)} /> Numeric answer</label>
                {d.numeric && (
                  <label className="flex items-center gap-2">Tolerance ±
                    <Input className="h-8 w-24" type="number" min="0" step="any" value={d.tolerance} onChange={(e) => set("tolerance", e.target.value)} />
                  </label>
                )}
              </div>
            </fieldset>
          )}

          {d.qtype === "fill_blank" && blanks === 0 && (
            <p className="text-xs text-warning-text">Add ___ (three underscores) in the question where each blank goes.</p>
          )}

          {d.qtype === "descriptive" && (
            <div className="space-y-1.5">
              <Label htmlFor="q-rubric">Grading guidance (optional, staff only)</Label>
              <Textarea id="q-rubric" rows={3} maxLength={4000} value={d.rubric} onChange={(e) => set("rubric", e.target.value)}
                placeholder="Points a good answer should cover" />
            </div>
          )}

          <div className="space-y-1.5">
            <Label htmlFor="q-expl">Explanation (shown only at the review stage)</Label>
            <Textarea id="q-expl" rows={2} maxLength={8000} value={d.explanation} onChange={(e) => set("explanation", e.target.value)} />
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label htmlFor="q-topic">Topic</Label>
              <Input id="q-topic" maxLength={120} value={d.topic} onChange={(e) => set("topic", e.target.value)} placeholder="e.g. Percentages" />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="q-tags">Tags</Label>
              <Input id="q-tags" value={d.tags} onChange={(e) => set("tags", e.target.value)} placeholder="comma separated, e.g. aptitude, quant" />
            </div>
          </div>

          <InlineError message={error} />
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={onClose} disabled={save.isPending}>Cancel</Button>
          <Button onClick={() => { setError(null); save.mutate(); }} disabled={save.isPending || !d.stem.trim()}>
            {save.isPending ? "Saving…" : draftMode ? "Save draft" : question ? "Save new version" : "Add question"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
