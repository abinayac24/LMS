import * as React from "react";
import { FieldShell } from "@/components/app/Common";
import { Button } from "@/components/ui/button";
import {
  Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle,
} from "@/components/ui/dialog";
import { Input, Select, Textarea } from "@/components/ui/form-controls";
import {
  LESSON_TYPE_LABEL, type LessonType, type Outline,
} from "@/features/lms/builder/builderTypes";

export interface StructureValues {
  title: string;
  description?: string;
  lessonType?: LessonType;
}

/** Create/edit dialog shared by modules, sections and lessons. */
export function StructureFormDialog({
  open, onOpenChange, kind, mode, initial, loading, onSubmit,
}: {
  open: boolean;
  onOpenChange: (o: boolean) => void;
  kind: "module" | "section" | "lesson";
  mode: "create" | "edit";
  initial?: { title: string; description?: string | null };
  loading?: boolean;
  onSubmit: (values: StructureValues) => void;
}) {
  const [title, setTitle] = React.useState("");
  const [description, setDescription] = React.useState("");
  const [lessonType, setLessonType] = React.useState<LessonType>("text");
  const [touched, setTouched] = React.useState(false);

  React.useEffect(() => {
    if (open) {
      setTitle(initial?.title ?? "");
      setDescription(initial?.description ?? "");
      setLessonType("text");
      setTouched(false);
    }
  }, [open, initial?.title, initial?.description]);

  const invalid = title.trim().length === 0;
  const noun = kind[0].toUpperCase() + kind.slice(1);

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <form
          className="grid gap-4"
          onSubmit={(e) => {
            e.preventDefault();
            setTouched(true);
            if (invalid) return;
            onSubmit({
              title: title.trim(),
              description: kind === "lesson" || mode === "edit" ? undefined : description.trim() || undefined,
              lessonType: kind === "lesson" ? lessonType : undefined,
            });
          }}
        >
          <DialogHeader>
            <DialogTitle>
              {mode === "create" ? `Add ${kind}` : `Edit ${kind}`}
            </DialogTitle>
            <DialogDescription>
              {kind === "lesson" && mode === "create"
                ? "The lesson starts as an unpublished draft."
                : `${noun} details are visible to learners once published.`}
            </DialogDescription>
          </DialogHeader>
          <FieldShell
            id="structure-title"
            label="Title"
            required
            error={touched && invalid ? "A title is required" : undefined}
          >
            <Input
              id="structure-title"
              autoFocus
              maxLength={200}
              value={title}
              aria-invalid={touched && invalid}
              onChange={(e) => setTitle(e.target.value)}
            />
          </FieldShell>
          {kind === "lesson" && mode === "create" && (
            <FieldShell id="structure-type" label="Lesson type" required>
              <Select
                id="structure-type"
                value={lessonType}
                onChange={(e) => setLessonType(e.target.value as LessonType)}
              >
                {(Object.keys(LESSON_TYPE_LABEL) as LessonType[]).map((t) => (
                  <option key={t} value={t}>
                    {LESSON_TYPE_LABEL[t]}
                  </option>
                ))}
              </Select>
            </FieldShell>
          )}
          {kind !== "lesson" && mode === "create" && (
            <FieldShell id="structure-description" label="Description (optional)">
              <Textarea
                id="structure-description"
                maxLength={2000}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
              />
            </FieldShell>
          )}
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => onOpenChange(false)}>
              Cancel
            </Button>
            <Button type="submit" loading={loading}>
              {mode === "create" ? `Add ${kind}` : "Save"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}

/** Choose another module/section to move a lesson into (it is appended there). */
export function MoveLessonDialog({
  open, onOpenChange, outline, lessonTitle, current, loading, onMove,
}: {
  open: boolean;
  onOpenChange: (o: boolean) => void;
  outline: Outline;
  lessonTitle: string;
  current: { moduleId: string; sectionId: string | null };
  loading?: boolean;
  onMove: (target: { moduleId: string; sectionId: string | null }) => void;
}) {
  const options = outline.modules.flatMap((m) => [
    { key: `${m.id}:`, label: `${m.title}`, moduleId: m.id, sectionId: null as string | null },
    ...m.sections.map((s) => ({
      key: `${m.id}:${s.id}`,
      label: `${m.title} › ${s.title}`,
      moduleId: m.id,
      sectionId: s.id as string | null,
    })),
  ]);
  const currentKey = `${current.moduleId}:${current.sectionId ?? ""}`;
  const [key, setKey] = React.useState(currentKey);
  React.useEffect(() => {
    if (open) setKey(currentKey);
  }, [open, currentKey]);
  const target = options.find((o) => o.key === key);

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Move lesson</DialogTitle>
          <DialogDescription>Choose where “{lessonTitle}” should go. It is added at the end.</DialogDescription>
        </DialogHeader>
        <FieldShell id="move-target" label="Destination">
          <Select id="move-target" value={key} onChange={(e) => setKey(e.target.value)}>
            {options.map((o) => (
              <option key={o.key} value={o.key}>
                {o.label}
              </option>
            ))}
          </Select>
        </FieldShell>
        <DialogFooter>
          <Button variant="outline" onClick={() => onOpenChange(false)}>
            Cancel
          </Button>
          <Button
            loading={loading}
            disabled={!target || key === currentKey}
            onClick={() => target && onMove({ moduleId: target.moduleId, sectionId: target.sectionId })}
          >
            Move
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
