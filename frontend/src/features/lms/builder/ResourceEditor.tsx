import { useQuery } from "@tanstack/react-query";
import { FileText, Film, Link2, Plus, Trash2 } from "lucide-react";
import { FieldShell } from "@/components/app/Common";
import { Button } from "@/components/ui/button";
import { Input, Select } from "@/components/ui/form-controls";
import {
  DOCUMENT_ACCEPT, FILE_ACCEPT, VIDEO_ACCEPT, formatBytes, type CourseFile, type LessonType, type Resource,
} from "@/features/lms/builder/builderTypes";
import { FileUploader } from "@/features/lms/builder/FileUploader";
import { api } from "@/lib/api";

export function isHttpUrl(value: string): boolean {
  try {
    const u = new URL(value.trim());
    return u.protocol === "http:" || u.protocol === "https:";
  } catch {
    return false;
  }
}

const MAX_RESOURCES = 20;

const HINT: Record<LessonType, string> = {
  text: "Optional supporting materials for learners (files and links).",
  document: "The primary resource is the document itself (PDF or Office file). A document lesson can be published once a primary file is attached.",
  video: "The primary resource is the video: upload an MP4/WebM file or add an external video link.",
  link: "The primary resource is the external link learners open.",
};

/**
 * Resources of a lesson revision: uploaded files (stored outside the database), external links,
 * a primary resource (what the lesson is about) and supporting materials. Resources are part of the
 * draft: they are saved with it and only reach learners when the revision is published.
 */
export function ResourceEditor({
  courseId, lessonType, resources, onChange, disabled,
}: {
  courseId: string;
  lessonType: LessonType;
  resources: Resource[];
  onChange: (r: Resource[]) => void;
  disabled?: boolean;
}) {
  const hasPrimaryType = lessonType !== "text";
  const files = useQuery({
    queryKey: ["/courses", courseId, "files"],
    queryFn: async () => (await api.get<CourseFile[]>(`/courses/${courseId}/files`)).data,
    enabled: !disabled,
  });
  const attached = new Set(resources.map((r) => r.fileId).filter(Boolean));
  const available = (files.data ?? []).filter((f) => !attached.has(f.id));
  const full = resources.length >= MAX_RESOURCES;

  const update = (index: number, patch: Partial<Resource>) =>
    onChange(resources.map((r, i) => (i === index ? { ...r, ...patch } : r)));
  const makePrimary = (index: number) => onChange(resources.map((r, i) => ({ ...r, isPrimary: i === index })));
  const remove = (index: number) => {
    const next = resources.filter((_, i) => i !== index);
    if (hasPrimaryType && next.length > 0 && !next.some((r) => r.isPrimary)) next[0] = { ...next[0], isPrimary: true };
    onChange(next);
  };

  const fileResource = (f: CourseFile, primary: boolean): Resource => ({
    kind: "file", fileId: f.id, title: f.filename, isPrimary: primary,
    isDownloadable: !primary, fileName: f.filename, fileCategory: f.category,
    fileContentType: f.contentType, fileSizeBytes: f.sizeBytes, fileStatus: f.status,
  });
  const uploadedPrimary = (f: CourseFile) =>
    onChange([fileResource(f, true), ...resources.filter((r) => !r.isPrimary)]); // replaces the old primary
  const addSupporting = (f: CourseFile) => onChange([...resources, fileResource(f, false)]);
  const addLink = () =>
    onChange([
      ...resources,
      {
        kind: "link", url: "", title: "", isDownloadable: false,
        isPrimary: hasPrimaryType && !resources.some((r) => r.isPrimary),
      },
    ]);

  return (
    <section className="space-y-3" aria-label="Lesson resources">
      <div>
        <p className="text-sm font-medium">Resources</p>
        <p className="text-xs text-muted-foreground">{HINT[lessonType]}</p>
      </div>

      {!disabled && (
        <div className="flex flex-wrap items-start gap-2">
          {lessonType === "document" && (
            <FileUploader
              courseId={courseId} accept={DOCUMENT_ACCEPT} disabled={full}
              label={resources.some((r) => r.isPrimary && r.kind === "file") ? "Replace document" : "Upload document"}
              onUploaded={uploadedPrimary}
            />
          )}
          {lessonType === "video" && (
            <FileUploader
              courseId={courseId} accept={VIDEO_ACCEPT} disabled={full}
              label={resources.some((r) => r.isPrimary && r.kind === "file") ? "Replace video" : "Upload video"}
              onUploaded={uploadedPrimary}
            />
          )}
          <FileUploader
            courseId={courseId} accept={FILE_ACCEPT} disabled={full}
            label={hasPrimaryType ? "Add supporting file" : "Upload file"}
            onUploaded={addSupporting}
          />
          <Button type="button" size="sm" variant="outline" onClick={addLink} disabled={full}>
            <Plus /> {lessonType === "video" ? "Add video / external link" : "Add link"}
          </Button>
          {available.length > 0 && (
            <Select
              aria-label="Attach a file already uploaded to this course"
              className="h-8 w-56 text-xs" value="" disabled={full}
              onChange={(e) => {
                const f = available.find((x) => x.id === e.target.value);
                if (f) addSupporting(f);
              }}
            >
              <option value="">Attach an uploaded file…</option>
              {available.map((f) => (
                <option key={f.id} value={f.id}>{f.filename} ({formatBytes(f.sizeBytes)})</option>
              ))}
            </Select>
          )}
        </div>
      )}

      {resources.length === 0 && (
        <p className="text-sm text-muted-foreground">
          Nothing attached yet.{hasPrimaryType ? " A primary resource is required to publish." : ""}
        </p>
      )}

      {resources.map((r, i) => {
        const urlBad = r.kind === "link" && !!r.url && !isHttpUrl(r.url);
        const Icon = r.kind === "link" ? Link2 : r.fileCategory === "video" ? Film : FileText;
        return (
          <div key={r.id ?? `${r.fileId ?? "link"}-${i}`} className="grid gap-3 rounded-md border border-border p-3 sm:grid-cols-[1fr_1.4fr_auto]">
            <FieldShell id={`res-title-${i}`} label="Title" required>
              <Input
                id={`res-title-${i}`} value={r.title} maxLength={200} disabled={disabled}
                onChange={(e) => update(i, { title: e.target.value })}
              />
            </FieldShell>
            {r.kind === "link" ? (
              <FieldShell
                id={`res-url-${i}`} label="URL" required
                error={urlBad ? "Enter a full http:// or https:// address" : undefined}
              >
                <Input
                  id={`res-url-${i}`} type="url" inputMode="url" value={r.url ?? ""} maxLength={2000}
                  placeholder="https://" aria-invalid={urlBad} disabled={disabled}
                  onChange={(e) => update(i, { url: e.target.value })}
                />
              </FieldShell>
            ) : (
              <div className="space-y-1.5">
                <span className="text-sm font-medium">File</span>
                <p className="flex items-center gap-2 text-sm">
                  <Icon className="size-4 shrink-0 text-muted-foreground" aria-hidden />
                  <span className="truncate">{r.fileName ?? r.title}</span>
                  <span className="shrink-0 text-xs text-muted-foreground">{formatBytes(r.fileSizeBytes)}</span>
                </p>
              </div>
            )}
            <div className="flex flex-wrap items-end gap-3">
              {hasPrimaryType && (
                <label className="flex h-9 items-center gap-1.5 text-sm">
                  <input type="radio" name="primary-resource" checked={r.isPrimary} disabled={disabled} onChange={() => makePrimary(i)} />
                  Primary
                </label>
              )}
              {r.kind === "file" && (
                <label className="flex h-9 items-center gap-1.5 text-sm" title="Learners can download this file">
                  <input
                    type="checkbox" checked={r.isDownloadable} disabled={disabled}
                    onChange={(e) => update(i, { isDownloadable: e.target.checked })}
                  />
                  Downloadable
                </label>
              )}
              <Button
                type="button" size="icon" variant="ghost" disabled={disabled}
                aria-label={`Remove ${r.title || "resource"}`} onClick={() => remove(i)}
              >
                <Trash2 />
              </Button>
            </div>
          </div>
        );
      })}
    </section>
  );
}
