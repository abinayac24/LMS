import { FileText, Plus, Trash2, X } from "lucide-react";
import * as React from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input, Label, Textarea } from "@/components/ui/form-controls";
import { formatBytes, type CourseFile } from "@/features/lms/builder/builderTypes";
import { FileUploader } from "@/features/lms/builder/FileUploader";
import { fromLocalInput, toLocalInput, type Assignment, type Criterion, type FileRef } from "@/features/lms/coursework/courseworkShared";
import { api, errorMessage } from "@/lib/api";

/** File groups a faculty member can restrict submissions to (empty = every supported type). */
const TYPE_GROUPS: { id: string; label: string; ext: string[] }[] = [
  { id: "pdf", label: "PDF", ext: ["pdf"] },
  { id: "word", label: "Word", ext: ["doc", "docx"] },
  { id: "sheet", label: "Excel / CSV", ext: ["xls", "xlsx", "csv"] },
  { id: "slides", label: "PowerPoint", ext: ["ppt", "pptx"] },
  { id: "text", label: "Text", ext: ["txt"] },
  { id: "image", label: "Images", ext: ["png", "jpg", "jpeg", "webp"] },
];

interface FormState {
  title: string;
  instructions: string;
  maxMarks: string;
  dueAt: string;
  allowText: boolean;
  allowFile: boolean;
  allowLate: boolean;
  allowResubmission: boolean;
  maxFiles: string;
  maxFileMb: string;
  groups: string[];
  useRubric: boolean;
  rubric: { title: string; description: string; maxMarks: string }[];
  resources: FileRef[];
}

const EMPTY: FormState = {
  title: "", instructions: "", maxMarks: "100", dueAt: "", allowText: true, allowFile: true, allowLate: false,
  allowResubmission: false, maxFiles: "5", maxFileMb: "25", groups: [], useRubric: false, rubric: [], resources: [],
};

function toForm(a: Assignment): FormState {
  const exts = new Set(a.allowedExtensions ?? []);
  return {
    title: a.title, instructions: a.instructions, maxMarks: String(a.maxMarks), dueAt: toLocalInput(a.dueAt),
    allowText: a.allowText, allowFile: a.allowFile, allowLate: a.allowLate, allowResubmission: a.allowResubmission,
    maxFiles: String(a.maxFiles), maxFileMb: String(a.maxFileMb),
    groups: TYPE_GROUPS.filter((g) => g.ext.every((e) => exts.has(e))).map((g) => g.id),
    useRubric: a.rubric.length > 0,
    rubric: a.rubric.map((c) => ({ title: c.title, description: c.description ?? "", maxMarks: String(c.maxMarks) })),
    resources: a.resources,
  };
}

function Check({ id, label, checked, onChange, hint }: { id: string; label: string; checked: boolean; onChange: (v: boolean) => void; hint?: string }) {
  return (
    <label htmlFor={id} className="flex items-start gap-2 text-sm">
      <input id={id} type="checkbox" className="mt-0.5 size-4 accent-primary" checked={checked} onChange={(e) => onChange(e.target.checked)} />
      <span>
        {label}
        {hint && <span className="block text-xs text-muted-foreground">{hint}</span>}
      </span>
    </label>
  );
}

function Section({ title, hint, children }: { title: string; hint?: string; children: React.ReactNode }) {
  return (
    <section className="space-y-3 border-t border-border pt-4 first:border-t-0 first:pt-0">
      <div>
        <h3 className="text-sm font-semibold">{title}</h3>
        {hint && <p className="text-xs text-muted-foreground">{hint}</p>}
      </div>
      {children}
    </section>
  );
}

export function AssignmentDialog({
  courseId, editing, open, onClose, onSaved,
}: { courseId: string; editing: Assignment | null; open: boolean; onClose: () => void; onSaved: () => void }) {
  const [form, setForm] = React.useState<FormState>(EMPTY);
  const [error, setError] = React.useState<string | null>(null);
  const [saving, setSaving] = React.useState(false);
  React.useEffect(() => {
    if (open) { setForm(editing ? toForm(editing) : EMPTY); setError(null); }
  }, [open, editing]);
  const set = <K extends keyof FormState>(key: K, value: FormState[K]) => setForm((f) => ({ ...f, [key]: value }));

  const rubricTotal = form.rubric.reduce((sum, c) => sum + (Number(c.maxMarks) || 0), 0);
  const marks = Number(form.maxMarks);
  const rubricOk = !form.useRubric || (form.rubric.length > 0 && Math.abs(rubricTotal - marks) < 0.005);

  const save = async () => {
    setError(null);
    if (!form.title.trim()) return setError("Enter a title.");
    if (!Number.isFinite(marks) || marks <= 0) return setError("Maximum marks must be greater than 0.");
    if (!form.allowText && !form.allowFile) return setError("Allow at least one submission type.");
    if (form.useRubric) {
      if (form.rubric.length === 0 || form.rubric.some((c) => !c.title.trim() || !(Number(c.maxMarks) > 0)))
        return setError("Every rubric criterion needs a name and marks above 0.");
      if (!rubricOk) return setError(`The criteria add up to ${rubricTotal} but the assignment is worth ${marks}.`);
    }
    const maxFiles = Number(form.maxFiles);
    const maxFileMb = Number(form.maxFileMb);
    if (!Number.isInteger(maxFiles) || maxFiles < 1 || maxFiles > 10) return setError("Files per submission must be between 1 and 10.");
    if (!Number.isInteger(maxFileMb) || maxFileMb < 1 || maxFileMb > 200) return setError("Maximum file size must be between 1 and 200 MB.");
    const allowedExtensions = form.groups.length ? TYPE_GROUPS.filter((g) => form.groups.includes(g.id)).flatMap((g) => g.ext) : null;
    const rubric: Criterion[] = form.useRubric
      ? form.rubric.map((c) => ({ title: c.title.trim(), description: c.description.trim() || null, maxMarks: Number(c.maxMarks) }))
      : [];
    const payload = {
      title: form.title.trim(), instructions: form.instructions, maxMarks: marks, dueAt: fromLocalInput(form.dueAt),
      allowText: form.allowText, allowFile: form.allowFile, allowLate: form.allowLate, allowResubmission: form.allowResubmission,
      maxFiles, maxFileMb, allowedExtensions, rubric,
    };
    setSaving(true);
    try {
      const saved = editing
        ? (await api.patch<Assignment>(`/coursework/${editing.id}`, { ...payload, version: editing.version })).data
        : (await api.post<Assignment>(`/courses/${courseId}/coursework`, payload)).data;
      await api.put(`/coursework/${saved.id}/resources`, { fileIds: form.resources.map((r) => r.id) });
      toast.success(editing ? "Assignment saved" : "Draft assignment created");
      onSaved();
      onClose();
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setSaving(false);
    }
  };

  const attach = (f: CourseFile) =>
    set("resources", [
      ...form.resources,
      { id: f.id, filename: f.filename, extension: f.extension, contentType: f.contentType, sizeBytes: f.sizeBytes, inline: f.inline },
    ]);
  const setCriterion = (i: number, patch: Partial<FormState["rubric"][number]>) =>
    set("rubric", form.rubric.map((c, j) => (j === i ? { ...c, ...patch } : c)));

  return (
    <Dialog open={open} onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="max-h-[92vh] max-w-3xl overflow-y-auto">
        <DialogHeader>
          <DialogTitle>{editing ? "Edit assignment" : "New assignment"}</DialogTitle>
          <DialogDescription>Students see it only after you publish it. Drafts and scheduled assignments can be edited.</DialogDescription>
        </DialogHeader>
        <div className="space-y-4">
          <Section title="Basics">
            <div className="space-y-1.5">
              <Label htmlFor="as-title">Title</Label>
              <Input id="as-title" value={form.title} maxLength={200} onChange={(e) => set("title", e.target.value)} />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="as-instr">Instructions</Label>
              <Textarea id="as-instr" rows={6} value={form.instructions} onChange={(e) => set("instructions", e.target.value)} placeholder="What should students do? Markdown is supported." />
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-1.5">
                <Label htmlFor="as-marks">Maximum marks</Label>
                <Input id="as-marks" type="number" min={1} step="0.5" value={form.maxMarks} onChange={(e) => set("maxMarks", e.target.value)} />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="as-due">Submission deadline</Label>
                <Input id="as-due" type="datetime-local" value={form.dueAt} onChange={(e) => set("dueAt", e.target.value)} />
                <p className="text-xs text-muted-foreground">Your local time ({Intl.DateTimeFormat().resolvedOptions().timeZone}); stored as an exact instant.</p>
              </div>
            </div>
          </Section>

          <Section title="Submission rules">
            <div className="grid gap-x-8 gap-y-2 sm:grid-cols-2">
              <Check id="as-text" label="Allow a text response" checked={form.allowText} onChange={(v) => set("allowText", v)} />
              <Check id="as-file" label="Allow file uploads" checked={form.allowFile} onChange={(v) => set("allowFile", v)} />
              <Check id="as-late" label="Accept late submissions" hint="They are flagged as late." checked={form.allowLate} onChange={(v) => set("allowLate", v)} />
              <Check id="as-resub" label="Allow resubmission" hint="Until the result is returned. Every attempt is kept." checked={form.allowResubmission} onChange={(v) => set("allowResubmission", v)} />
            </div>
            {form.allowFile && (
              <div className="space-y-3">
                <div className="grid gap-4 sm:grid-cols-2">
                  <div className="space-y-1.5">
                    <Label htmlFor="as-files">Files per submission</Label>
                    <Input id="as-files" type="number" min={1} max={10} value={form.maxFiles} onChange={(e) => set("maxFiles", e.target.value)} />
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor="as-mb">Maximum size per file (MB)</Label>
                    <Input id="as-mb" type="number" min={1} max={200} value={form.maxFileMb} onChange={(e) => set("maxFileMb", e.target.value)} />
                  </div>
                </div>
                <fieldset>
                  <legend className="mb-1.5 text-sm font-medium">Accepted file types <span className="font-normal text-muted-foreground">(none selected = all supported types)</span></legend>
                  <div className="flex flex-wrap gap-x-5 gap-y-2">
                    {TYPE_GROUPS.map((g) => (
                      <Check key={g.id} id={`as-type-${g.id}`} label={g.label} checked={form.groups.includes(g.id)}
                        onChange={(v) => set("groups", v ? [...form.groups, g.id] : form.groups.filter((x) => x !== g.id))} />
                    ))}
                  </div>
                </fieldset>
              </div>
            )}
          </Section>

          <Section title="Evaluation" hint="Use a rubric to grade by criteria, or leave it off for a single mark and feedback.">
            <Check id="as-rubric" label="Grade with a rubric" checked={form.useRubric}
              onChange={(v) => setForm((f) => ({ ...f, useRubric: v, rubric: v && f.rubric.length === 0 ? [{ title: "", description: "", maxMarks: "" }] : f.rubric }))} />
            {form.useRubric && (
              <div className="space-y-2">
                {form.rubric.map((c, i) => (
                  <div key={i} className="grid items-start gap-2 rounded-md border border-border p-2.5 sm:grid-cols-[1fr_7rem_auto]">
                    <div className="space-y-1.5">
                      <Input aria-label={`Criterion ${i + 1} name`} placeholder="Criterion, e.g. Correctness" value={c.title} maxLength={200} onChange={(e) => setCriterion(i, { title: e.target.value })} />
                      <Input aria-label={`Criterion ${i + 1} description`} placeholder="What earns full marks (optional)" value={c.description} maxLength={1000} onChange={(e) => setCriterion(i, { description: e.target.value })} />
                    </div>
                    <Input aria-label={`Criterion ${i + 1} marks`} type="number" min={0.5} step="0.5" placeholder="Marks" value={c.maxMarks} onChange={(e) => setCriterion(i, { maxMarks: e.target.value })} />
                    <Button type="button" size="icon" variant="ghost" aria-label={`Remove criterion ${i + 1}`} onClick={() => set("rubric", form.rubric.filter((_, j) => j !== i))}><Trash2 /></Button>
                  </div>
                ))}
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <Button type="button" size="sm" variant="outline" disabled={form.rubric.length >= 20} onClick={() => set("rubric", [...form.rubric, { title: "", description: "", maxMarks: "" }])}><Plus /> Add criterion</Button>
                  <p className={rubricOk ? "text-sm text-muted-foreground" : "text-sm font-medium text-danger-text"} aria-live="polite">
                    Total {rubricTotal} / {Number.isFinite(marks) ? marks : 0} marks{rubricOk ? "" : " — must match"}
                  </p>
                </div>
              </div>
            )}
          </Section>

          <Section title="Reference documents">
            {form.resources.length > 0 && (
              <ul className="space-y-1">
                {form.resources.map((r) => (
                  <li key={r.id} className="flex items-center gap-2 rounded-md border border-border px-2.5 py-1.5 text-sm">
                    <FileText className="size-4 text-muted-foreground" aria-hidden />
                    <span className="min-w-0 flex-1 truncate">{r.filename}</span>
                    <span className="text-xs text-muted-foreground">{formatBytes(r.sizeBytes)}</span>
                    <Button type="button" size="icon" variant="ghost" aria-label={`Remove ${r.filename}`} onClick={() => set("resources", form.resources.filter((x) => x.id !== r.id))}><X /></Button>
                  </li>
                ))}
              </ul>
            )}
            <FileUploader courseId={courseId} accept=".pdf,.doc,.docx,.ppt,.pptx,.xls,.xlsx,.txt,.csv,.png,.jpg,.jpeg,.webp" label="Upload reference document" onUploaded={attach} />
          </Section>
          {error && <p role="alert" className="rounded-md bg-danger-subtle px-3 py-2 text-sm text-danger-text">{error}</p>}
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>Cancel</Button>
          <Button onClick={save} loading={saving}>{editing ? "Save changes" : "Create draft"}</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
