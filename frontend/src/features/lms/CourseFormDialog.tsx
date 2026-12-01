import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, Trash2 } from "lucide-react";
import * as React from "react";
import { toast } from "sonner";
import { FieldShell } from "@/components/app/Common";
import { InlineError } from "@/components/app/States";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input, Select, Textarea } from "@/components/ui/form-controls";
import { api, errorMessage, fieldErrors } from "@/lib/api";

export interface CourseData {
  id?: string;
  title: string;
  code: string;
  summary?: string | null;
  description?: string | null;
  categoryId?: string | null;
  departmentId?: string | null;
  campusId?: string | null;
  learningObjectives?: string[];
  duration?: string | null;
  thumbnailUrl?: string | null;
  version?: number;
}

interface CourseFormDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  initial?: CourseData | null;
  onSuccess?: () => void;
}

interface BatchOption {
  id: string;
  name: string;
  batchCode?: string;
  programName?: string | null;
}

interface SectionOption {
  id: string;
  name: string;
  batchId: string;
}

interface CourseAssignments {
  batchIds: string[];
  sectionIds: string[];
}

export function CourseFormDialog({ open, onOpenChange, initial, onSuccess }: CourseFormDialogProps) {
  const qc = useQueryClient();
  const isEdit = !!initial?.id;

  const [title, setTitle] = React.useState("");
  const [code, setCode] = React.useState("");
  const [summary, setSummary] = React.useState("");
  const [description, setDescription] = React.useState("");
  const [categoryId, setCategoryId] = React.useState("");
  const [departmentId, setDepartmentId] = React.useState("");
  const [campusId, setCampusId] = React.useState("");
  const [duration, setDuration] = React.useState("");
  const [thumbnailUrl, setThumbnailUrl] = React.useState("");
  const [objectives, setObjectives] = React.useState<string[]>([]);
  const [newObjective, setNewObjective] = React.useState("");

  const [selectedBatches, setSelectedBatches] = React.useState<Set<string>>(new Set());
  const [selectedSections, setSelectedSections] = React.useState<Set<string>>(new Set());

  const [formErrors, setFormErrors] = React.useState<Record<string, string>>({});
  const [globalError, setGlobalError] = React.useState<string | null>(null);

  // Sync form state when dialog opens or initial data changes
  React.useEffect(() => {
    if (open) {
      setTitle(initial?.title ?? "");
      setCode(initial?.code ?? "");
      setSummary(initial?.summary ?? "");
      setDescription(initial?.description ?? "");
      setCategoryId(initial?.categoryId ?? "");
      setDepartmentId(initial?.departmentId ?? "");
      setCampusId(initial?.campusId ?? "");
      setDuration(initial?.duration ?? "");
      setThumbnailUrl(initial?.thumbnailUrl ?? "");
      setObjectives(initial?.learningObjectives ? [...initial.learningObjectives] : []);
      setNewObjective("");
      setFormErrors({});
      setGlobalError(null);
      if (!isEdit) {
        setSelectedBatches(new Set());
        setSelectedSections(new Set());
      }
    }
  }, [open, initial, isEdit]);

  // Options queries
  const categoriesQuery = useQuery({
    queryKey: ["/course-categories", "options"],
    enabled: open,
    queryFn: async () => (await api.get<any[]>("/course-categories", { pageSize: 200 })).data,
  });

  const departmentsQuery = useQuery({
    queryKey: ["/departments", "options"],
    enabled: open,
    queryFn: async () => (await api.get<any[]>("/departments", { pageSize: 200, status: "active" })).data,
  });

  const campusesQuery = useQuery({
    queryKey: ["/campuses", "options"],
    enabled: open,
    queryFn: async () => (await api.get<any[]>("/campuses", { pageSize: 200, status: "active" })).data,
  });

  const batchesQuery = useQuery({
    queryKey: ["/batches", "form-options"],
    enabled: open,
    queryFn: async () => (await api.get<BatchOption[]>("/batches", { pageSize: 200, status: "active" })).data,
  });

  const sectionsQuery = useQuery({
    queryKey: ["/sections", "form-options"],
    enabled: open,
    queryFn: async () => (await api.get<SectionOption[]>("/sections", { pageSize: 200, status: "active" })).data,
  });

  const assignmentsQuery = useQuery({
    queryKey: ["/courses", initial?.id, "assignments"],
    enabled: open && isEdit,
    queryFn: async () => (await api.get<CourseAssignments>(`/courses/${initial!.id}/assignments`)).data,
  });

  React.useEffect(() => {
    if (open && isEdit && assignmentsQuery.data) {
      setSelectedBatches(new Set(assignmentsQuery.data.batchIds));
      setSelectedSections(new Set(assignmentsQuery.data.sectionIds));
    }
  }, [open, isEdit, assignmentsQuery.data]);

  const handleAddObjective = () => {
    const trimmed = newObjective.trim();
    if (!trimmed) return;
    setObjectives((prev) => [...prev, trimmed]);
    setNewObjective("");
  };

  const handleRemoveObjective = (index: number) => {
    setObjectives((prev) => prev.filter((_, i) => i !== index));
  };

  const mutation = useMutation({
    mutationFn: async () => {
      const payload: Record<string, any> = {
        title: title.trim(),
        code: code.trim().toUpperCase(),
        summary: summary.trim() || null,
        description: description.trim() || null,
        categoryId: categoryId || null,
        departmentId: departmentId || null,
        campusId: campusId || null,
        duration: duration.trim() || null,
        thumbnailUrl: thumbnailUrl.trim() || null,
        learningObjectives: objectives,
      };

      let savedCourseId = initial?.id;
      if (isEdit) {
        payload.version = initial?.version;
        const res = await api.patch<{ id: string }>(`/courses/${initial!.id}`, payload);
        savedCourseId = res.data?.id || initial!.id;
      } else {
        const res = await api.post<{ id: string }>("/courses", payload);
        savedCourseId = res.data?.id;
      }

      if (savedCourseId) {
        try {
          await api.put(`/courses/${savedCourseId}/assignments`, {
            batchIds: Array.from(selectedBatches),
            sectionIds: Array.from(selectedSections),
          });
        } catch (assignErr) {
          console.error("Failed to update course assignments", assignErr);
          toast.warning("Course saved, but failed to update assigned sections: " + errorMessage(assignErr));
        }
      }
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["/courses"] });
      if (initial?.id) {
        qc.invalidateQueries({ queryKey: ["/courses", initial.id, "assignments"] });
      }
      toast.success(isEdit ? "Course updated successfully" : "Course created successfully");
      onOpenChange(false);
      onSuccess?.();
    },
    onError: (err: any) => {
      const errCode = err?.code || err?.response?.data?.error?.code;
      if (errCode === "STALE_VERSION") {
        setGlobalError("The course was modified by another user. Please close this dialog, refresh, and try again.");
        toast.error("Stale version: The course was modified elsewhere.");
        return;
      }

      const fe = fieldErrors(err);
      if (Object.keys(fe).length > 0) {
        setFormErrors(fe);
      } else {
        setGlobalError(errorMessage(err));
      }
      toast.error(errorMessage(err));
    },
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setFormErrors({});
    setGlobalError(null);

    const errors: Record<string, string> = {};
    if (!title.trim()) errors.title = "Course title is required";
    if (!code.trim()) errors.code = "Course code is required";

    if (Object.keys(errors).length > 0) {
      setFormErrors(errors);
      return;
    }

    mutation.mutate();
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent wide>
        <form onSubmit={handleSubmit}>
          <DialogHeader>
            <DialogTitle>{isEdit ? `Edit Course · ${initial?.code}` : "New Course"}</DialogTitle>
            <DialogDescription>
              {isEdit
                ? "Update course syllabus, categorization, and learning objectives."
                : "Create a new course in draft status. Draft courses can be published or archived later."}
            </DialogDescription>
          </DialogHeader>

          {globalError && (
            <div className="my-3">
              <InlineError message={globalError} />
            </div>
          )}

          <div className="grid gap-4 py-4 max-h-[70vh] overflow-y-auto px-1">
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div className="sm:col-span-2">
                <FieldShell id="course-title" label="Course title" error={formErrors.title}>
                  <Input
                    id="course-title"
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                    placeholder="e.g. Introduction to Computer Science"
                    maxLength={200}
                    required
                  />
                </FieldShell>
              </div>

              <div>
                <FieldShell
                  id="course-code"
                  label="Course code"
                  hint="Uppercase unique code, e.g. CS101"
                  error={formErrors.code}
                >
                  <Input
                    id="course-code"
                    value={code}
                    onChange={(e) => setCode(e.target.value.toUpperCase())}
                    placeholder="CS101"
                    maxLength={32}
                    required
                  />
                </FieldShell>
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div>
                <FieldShell id="course-category" label="Category" error={formErrors.categoryId}>
                  <Select id="course-category" value={categoryId} onChange={(e) => setCategoryId(e.target.value)}>
                    <option value="">Select category...</option>
                    {(categoriesQuery.data ?? []).map((cat) => (
                      <option key={cat.id} value={cat.id}>
                        {cat.name}
                      </option>
                    ))}
                  </Select>
                </FieldShell>
              </div>

              <div>
                <FieldShell id="course-department" label="Department (Optional)" error={formErrors.departmentId}>
                  <Select id="course-department" value={departmentId} onChange={(e) => setDepartmentId(e.target.value)}>
                    <option value="">Institution-wide (No department)</option>
                    {(departmentsQuery.data ?? []).map((dept) => (
                      <option key={dept.id} value={dept.id}>
                        {dept.name} ({dept.code})
                      </option>
                    ))}
                  </Select>
                </FieldShell>
              </div>

              <div>
                <FieldShell id="course-campus" label="Campus (Optional)" error={formErrors.campusId}>
                  <Select id="course-campus" value={campusId} onChange={(e) => setCampusId(e.target.value)}>
                    <option value="">All Campuses</option>
                    {(campusesQuery.data ?? []).map((camp) => (
                      <option key={camp.id} value={camp.id}>
                        {camp.name}
                      </option>
                    ))}
                  </Select>
                </FieldShell>
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <FieldShell id="course-duration" label="Duration" hint="e.g. 12 weeks, 40 hours" error={formErrors.duration}>
                  <Input
                    id="course-duration"
                    value={duration}
                    onChange={(e) => setDuration(e.target.value)}
                    placeholder="e.g. 10 weeks"
                    maxLength={64}
                  />
                </FieldShell>
              </div>

              <div>
                <FieldShell id="course-thumbnail" label="Thumbnail URL" hint="Image URL for course card" error={formErrors.thumbnailUrl}>
                  <Input
                    id="course-thumbnail"
                    value={thumbnailUrl}
                    onChange={(e) => setThumbnailUrl(e.target.value)}
                    placeholder="https://..."
                    maxLength={500}
                  />
                </FieldShell>
              </div>
            </div>

            <div>
              <FieldShell id="course-summary" label="Summary" hint="Brief overview (max 500 chars)" error={formErrors.summary}>
                <Input
                  id="course-summary"
                  value={summary}
                  onChange={(e) => setSummary(e.target.value)}
                  placeholder="One or two sentences summarizing this course..."
                  maxLength={500}
                />
              </FieldShell>
            </div>

            <div>
              <FieldShell id="course-description" label="Description / Full Syllabus" error={formErrors.description}>
                <Textarea
                  id="course-description"
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder="Detailed description, prerequisites, and syllabus outline..."
                  rows={4}
                />
              </FieldShell>
            </div>

            {/* Target Audience / Sections */}
            <div className="space-y-3 rounded-md border border-border p-3.5 bg-muted/20">
              <div className="flex items-center justify-between">
                <div>
                  <label className="text-sm font-medium">Target Sections (Audience)</label>
                  <p className="text-xs text-muted-foreground">
                    Select which student sections or whole batches can see this course and its lessons when published.
                  </p>
                </div>
                {(selectedSections.size > 0 || selectedBatches.size > 0) && (
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    className="h-7 text-xs text-muted-foreground hover:text-foreground"
                    onClick={() => {
                      setSelectedSections(new Set());
                      setSelectedBatches(new Set());
                    }}
                  >
                    Clear selection
                  </Button>
                )}
              </div>

              {batchesQuery.isLoading || sectionsQuery.isLoading ? (
                <p className="text-xs text-muted-foreground py-2">Loading available sections...</p>
              ) : (batchesQuery.data?.length === 0 && sectionsQuery.data?.length === 0) ? (
                <p className="text-xs text-muted-foreground py-1">No active batches or sections found.</p>
              ) : (
                <div className="space-y-3 max-h-48 overflow-y-auto pr-1">
                  {(batchesQuery.data ?? []).map((b) => {
                    const batchSections = (sectionsQuery.data ?? []).filter((s) => s.batchId === b.id);
                    const isBatchSelected = selectedBatches.has(b.id);

                    return (
                      <div key={b.id} className="rounded border border-border/70 bg-background/80 p-2.5 space-y-2">
                        <div className="flex items-center justify-between">
                          <label className="flex items-center gap-2 text-xs font-semibold cursor-pointer">
                            <input
                              type="checkbox"
                              className="rounded border-border text-primary focus:ring-primary h-3.5 w-3.5"
                              checked={isBatchSelected}
                              onChange={() => {
                                const next = new Set(selectedBatches);
                                if (next.has(b.id)) next.delete(b.id);
                                else next.add(b.id);
                                setSelectedBatches(next);
                              }}
                            />
                            <span>
                              Batch {b.name}
                              {b.programName && <span className="font-normal text-muted-foreground ml-1.5">({b.programName})</span>}
                            </span>
                          </label>
                          <span className="text-[11px] text-muted-foreground">
                            {isBatchSelected ? "Entire batch assigned" : `${batchSections.length} section(s)`}
                          </span>
                        </div>

                        {batchSections.length > 0 && (
                          <div className="pl-5 pt-1.5 grid grid-cols-2 sm:grid-cols-3 gap-2 border-t border-border/40">
                            {batchSections.map((sec) => {
                              const isChecked = isBatchSelected || selectedSections.has(sec.id);
                              return (
                                <label
                                  key={sec.id}
                                  className={`flex items-center gap-2 text-xs cursor-pointer p-1 rounded hover:bg-muted/40 ${
                                    isBatchSelected ? "opacity-60 cursor-not-allowed" : ""
                                  }`}
                                  title={isBatchSelected ? "Included via entire batch" : undefined}
                                >
                                  <input
                                    type="checkbox"
                                    className="rounded border-border text-primary focus:ring-primary h-3.5 w-3.5"
                                    checked={isChecked}
                                    disabled={isBatchSelected}
                                    onChange={() => {
                                      const next = new Set(selectedSections);
                                      if (next.has(sec.id)) next.delete(sec.id);
                                      else next.add(sec.id);
                                      setSelectedSections(next);
                                    }}
                                  />
                                  <span className="font-medium">Section {sec.name}</span>
                                </label>
                              );
                            })}
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              )}
            </div>

            {/* Learning Objectives List */}
            <div className="space-y-2 rounded-md border border-border p-3 bg-muted/20">
              <label className="text-sm font-medium">Learning Objectives</label>
              <p className="text-xs text-muted-foreground">
                Key competencies and learning outcomes students will achieve.
              </p>

              {objectives.length > 0 && (
                <ul className="space-y-1.5 pt-1">
                  {objectives.map((obj, idx) => (
                    <li
                      key={idx}
                      className="flex items-center justify-between gap-2 rounded bg-background p-2 text-xs border border-border"
                    >
                      <span className="flex-1">{obj}</span>
                      <Button
                        type="button"
                        variant="ghost"
                        size="icon"
                        className="h-6 w-6 text-destructive"
                        onClick={() => handleRemoveObjective(idx)}
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </Button>
                    </li>
                  ))}
                </ul>
              )}

              <div className="flex items-center gap-2 pt-2">
                <Input
                  value={newObjective}
                  onChange={(e) => setNewObjective(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter") {
                      e.preventDefault();
                      handleAddObjective();
                    }
                  }}
                  placeholder="Add an objective (press Enter or Add)..."
                  className="text-xs"
                />
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={handleAddObjective}
                  disabled={!newObjective.trim()}
                >
                  <Plus className="h-3.5 w-3.5 mr-1" /> Add
                </Button>
              </div>
            </div>
          </div>

          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => onOpenChange(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={mutation.isPending}>
              {mutation.isPending ? "Saving..." : isEdit ? "Save Changes" : "Create Course"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
