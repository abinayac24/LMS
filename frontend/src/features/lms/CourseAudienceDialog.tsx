import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import * as React from "react";
import { toast } from "sonner";
import { MultiSelect, type MultiOption } from "@/components/app/MultiSelect";
import { ErrorState } from "@/components/app/States";
import { Button } from "@/components/ui/button";
import {
  Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle,
} from "@/components/ui/dialog";
import { Skeleton } from "@/components/ui/skeleton";
import { api, errorMessage } from "@/lib/api";

interface AssignedBatch { id: string; name: string; status?: string; campusId?: string; programId?: string }
interface AssignedSection {
  id: string; name: string; sectionName?: string; status?: string; batchId?: string; campusId?: string;
  programId?: string;
}
interface Assignments {
  batchIds: string[];
  sectionIds: string[];
  batches?: AssignedBatch[];
  sections?: AssignedSection[];
}
interface CampusRow { id: string; name: string }
interface DepartmentRow { id: string; name: string; campusId: string }
interface ProgramRow { id: string; name: string; departmentId: string }
interface BatchRow {
  id: string; name: string; campusId: string; campusName?: string | null; status?: string;
  programName?: string | null; programId?: string; departmentId?: string;
}
interface SectionRow { id: string; name: string; batchId: string; campusId?: string | null; status?: string }

const OTHER = "Other (inactive)";

/**
 * Who may see a course once it is published. Campus, department and program are only FILTERS (each narrows
 * the next list: campus -> department -> program -> batch -> section); what is
 * saved is whole batches and/or single sections, exactly as before:
 *  - a batch with no section ticked = ALL of its sections;
 *  - a batch with some sections ticked = ONLY those sections.
 * Students see a published course only while they hold an ACTIVE enrolment in an assigned, open batch
 * (or in an assigned section of one). Unticking and saving hides it from them on their next request.
 * The API checks every change against the caller's own scope.
 */
export function CourseAudienceDialog({
  course, onClose,
}: { course: { id: string; title: string } | null; onClose: () => void }) {
  const open = !!course;
  const qc = useQueryClient();
  const [campuses, setCampuses] = React.useState<Set<string>>(new Set());
  const [departments, setDepartments] = React.useState<Set<string>>(new Set());
  const [programs, setPrograms] = React.useState<Set<string>>(new Set());
  const [batches, setBatches] = React.useState<Set<string>>(new Set());
  const [sections, setSections] = React.useState<Set<string>>(new Set());

  const current = useQuery({
    queryKey: ["/courses", course?.id, "assignments"],
    enabled: open,
    queryFn: async () => (await api.get<Assignments>(`/courses/${course!.id}/assignments`)).data,
  });
  const campusList = useQuery({
    queryKey: ["/campuses", "assignable"],
    enabled: open,
    queryFn: async () => (await api.get<CampusRow[]>("/campuses", { pageSize: 200, status: "active" })).data,
  });
  const deptList = useQuery({
    queryKey: ["/departments", "assignable"],
    enabled: open,
    queryFn: async () => (await api.get<DepartmentRow[]>("/departments", { pageSize: 200, status: "active" })).data,
  });
  const programList = useQuery({
    queryKey: ["/programs", "assignable"],
    enabled: open,
    queryFn: async () => (await api.get<ProgramRow[]>("/programs", { pageSize: 200, status: "active" })).data,
  });
  const batchList = useQuery({
    queryKey: ["/batches", "assignable"],
    enabled: open,
    queryFn: async () => (await api.get<BatchRow[]>("/batches", { pageSize: 200, status: "active" })).data,
  });
  const sectionList = useQuery({
    queryKey: ["/sections", "assignable"],
    enabled: open,
    queryFn: async () => (await api.get<SectionRow[]>("/sections", { pageSize: 200, status: "active" })).data,
  });

  // Every batch / section we know about: the active ones to pick from, plus the ones already assigned
  // (they may be closed / inactive, and must stay visible so they can be un-assigned).
  const batchInfo = React.useMemo(() => {
    const m = new Map<string, { name: string; campusId: string; programId: string; status: string }>();
    for (const b of current.data?.batches ?? []) {
      m.set(b.id, { name: b.name, campusId: b.campusId ?? "", programId: b.programId ?? "", status: b.status ?? "active" });
    }
    for (const b of batchList.data ?? []) {
      m.set(b.id, { name: b.name, campusId: b.campusId, programId: b.programId ?? "", status: b.status ?? "active" });
    }
    return m;
  }, [current.data, batchList.data]);

  const sectionInfo = React.useMemo(() => {
    const m = new Map<string, { name: string; batchId: string; status: string }>();
    for (const s of current.data?.sections ?? []) {
      m.set(s.id, { name: s.sectionName ?? s.name, batchId: s.batchId ?? "", status: s.status ?? "active" });
    }
    for (const s of sectionList.data ?? []) {
      m.set(s.id, { name: s.name, batchId: s.batchId, status: s.status ?? "active" });
    }
    return m;
  }, [current.data, sectionList.data]);

  const deptInfo = React.useMemo(() => {
    const m = new Map<string, { name: string; campusId: string }>();
    for (const d of deptList.data ?? []) m.set(d.id, { name: d.name, campusId: d.campusId });
    return m;
  }, [deptList.data]);
  // A program that is no longer active (but still has an assigned batch) has no department here.
  const programInfo = React.useMemo(() => {
    const m = new Map<string, { name: string; departmentId: string }>();
    for (const p of programList.data ?? []) m.set(p.id, { name: p.name, departmentId: p.departmentId });
    for (const b of batchInfo.values()) if (b.programId && !m.has(b.programId)) m.set(b.programId, { name: "Program", departmentId: "" });
    return m;
  }, [programList.data, batchInfo]);

  // Start from what is saved: campuses of the assigned batches / sections, whole batches, and only
  // those sections whose batch is not already assigned as a whole.
  React.useEffect(() => {
    const d = current.data;
    if (!d) return;
    const whole = new Set(d.batchIds);
    const b = new Set(d.batchIds);
    const sec = new Set<string>();
    const camp = new Set<string>();
    const prog = new Set<string>();
    for (const x of d.batches ?? []) { if (x.campusId) camp.add(x.campusId); if (x.programId) prog.add(x.programId); }
    for (const s of d.sections ?? []) {
      if (s.campusId) camp.add(s.campusId);
      if (s.programId) prog.add(s.programId);
      if (s.batchId) {
        b.add(s.batchId);
        if (!whole.has(s.batchId)) sec.add(s.id);
      }
    }
    setCampuses(camp);
    setPrograms(prog);
    setBatches(b);
    setSections(sec);
  }, [current.data]);

  // Departments follow from the programs once both lists are loaded.
  React.useEffect(() => {
    if (!current.data || programList.isLoading) return;
    const dep = new Set<string>();
    for (const id of programs) { const d = programInfo.get(id)?.departmentId; if (d) dep.add(d); }
    setDepartments(dep);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [current.data, programList.isLoading]);

  const campusOptions: MultiOption[] = React.useMemo(() => {
    const seen = new Map<string, string>();
    for (const c of campusList.data ?? []) seen.set(c.id, c.name);
    for (const b of batchList.data ?? []) if (!seen.has(b.campusId)) seen.set(b.campusId, b.campusName ?? "Campus");
    for (const info of batchInfo.values()) if (info.campusId && !seen.has(info.campusId)) seen.set(info.campusId, "Other campus");
    return [...seen].map(([value, label]) => ({ value, label })).sort((a, b) => a.label.localeCompare(b.label));
  }, [campusList.data, batchList.data, batchInfo]);

  const departmentOptions: MultiOption[] = React.useMemo(
    () =>
      [...deptInfo]
        .filter(([, d]) => campuses.has(d.campusId))
        .map(([value, d]) => ({ value, label: d.name }))
        .sort((a, b) => a.label.localeCompare(b.label)),
    [deptInfo, campuses],
  );

  // Programs are listed under their department; a department tick narrows them.
  const programOptions: MultiOption[] = React.useMemo(
    () =>
      [...programInfo]
        .filter(([, p]) => p.departmentId === "" || departments.has(p.departmentId))
        .map(([value, p]) => ({
          value,
          label: p.name,
          group: p.departmentId ? (deptInfo.get(p.departmentId)?.name ?? "Department") : OTHER,
        }))
        .sort((a, b) => a.group.localeCompare(b.group) || a.label.localeCompare(b.label)),
    [programInfo, departments, deptInfo],
  );

  const batchOptions: MultiOption[] = React.useMemo(
    () =>
      [...batchInfo]
        .filter(([, b]) => campuses.has(b.campusId) && programs.has(b.programId))
        .map(([value, b]) => ({ value, label: b.name, hint: b.status === "active" ? undefined : "Closed" }))
        .sort((a, b) => a.label.localeCompare(b.label)),
    [batchInfo, campuses, programs],
  );

  const sectionOptions: MultiOption[] = React.useMemo(
    () =>
      [...sectionInfo]
        .filter(([, s]) => batches.has(s.batchId))
        .map(([value, s]) => ({
          value,
          label: `${batchInfo.get(s.batchId)?.name ?? "Batch"} / ${s.name}`,
          hint: s.status === "active" ? undefined : "Inactive",
        }))
        .sort((a, b) => a.label.localeCompare(b.label)),
    [sectionInfo, batches, batchInfo],
  );

  // Narrowing a parent also drops the children that no longer belong to it, all the way down.
  const trim = (c: Set<string>, d: Set<string>, p: Set<string>) => {
    const keepD = new Set([...d].filter((id) => c.has(deptInfo.get(id)?.campusId ?? "")));
    const keepP = new Set(
      [...p].filter((id) => {
        const dep = programInfo.get(id)?.departmentId ?? "";
        return dep === "" || keepD.has(dep);
      }),
    );
    const keepB = new Set(
      [...batches].filter((id) => {
        const b = batchInfo.get(id);
        return !!b && c.has(b.campusId) && keepP.has(b.programId);
      }),
    );
    setCampuses(c);
    setDepartments(keepD);
    setPrograms(keepP);
    setBatches(keepB);
    setSections(new Set([...sections].filter((id) => keepB.has(sectionInfo.get(id)?.batchId ?? ""))));
  };
  const changeCampuses = (next: Set<string>) => trim(next, departments, programs);
  const changeDepartments = (next: Set<string>) => trim(campuses, next, programs);
  const changePrograms = (next: Set<string>) => trim(campuses, departments, next);
  const changeBatches = (next: Set<string>) => {
    setBatches(next);
    setSections(new Set([...sections].filter((id) => next.has(sectionInfo.get(id)?.batchId ?? ""))));
  };

  // What is saved: a batch with no ticked section = the whole batch, otherwise only the ticked sections.
  const payload = React.useMemo(() => {
    const batchIds: string[] = [];
    const sectionIds: string[] = [];
    for (const b of batches) {
      const own = [...sections].filter((s) => sectionInfo.get(s)?.batchId === b);
      if (own.length === 0) batchIds.push(b); else sectionIds.push(...own);
    }
    return { batchIds, sectionIds };
  }, [batches, sections, sectionInfo]);

  const save = useMutation({
    mutationFn: async () => (await api.put<Assignments>(`/courses/${course!.id}/assignments`, payload)).data,
    onSuccess: () => {
      toast.success("Audience saved");
      qc.invalidateQueries({ queryKey: ["/courses", course?.id, "assignments"] });
      qc.invalidateQueries({ queryKey: ["/courses"] });
      onClose();
    },
    onError: (e) => toast.error(errorMessage(e)),
  });

  const failed = current.error ?? campusList.error ?? deptList.error ?? programList.error ?? batchList.error ?? sectionList.error;
  const loading = current.isLoading || campusList.isLoading || deptList.isLoading || programList.isLoading || batchList.isLoading || sectionList.isLoading;
  const total = payload.batchIds.length + payload.sectionIds.length;

  return (
    <Dialog open={open} onOpenChange={(o) => !o && onClose()}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Who can learn this course</DialogTitle>
          <DialogDescription>
            {course?.title}. Pick campuses, departments, programs and batches, then (optionally) sections. Only students with an active
            enrolment in what you select see the course once it is published.
          </DialogDescription>
        </DialogHeader>
        {failed ? (
          <ErrorState
            error={failed}
            onRetry={() => { void current.refetch(); void campusList.refetch(); void deptList.refetch(); void programList.refetch(); void batchList.refetch(); void sectionList.refetch(); }}
          />
        ) : loading ? (
          <Skeleton className="h-40 w-full" />
        ) : (
          <div className="max-h-[26rem] space-y-4 overflow-y-auto pr-1">
            <MultiSelect
              label="Campuses"
              options={campusOptions}
              selected={campuses}
              onChange={changeCampuses}
              placeholder="Select campuses"
              emptyText="No active campuses."
            />
            <MultiSelect
              label="Departments"
              options={departmentOptions}
              selected={departments}
              onChange={changeDepartments}
              placeholder={campuses.size === 0 ? "Select a campus first" : "Select departments"}
              emptyText="No active departments in the selected campuses."
              disabled={campuses.size === 0}
            />
            <MultiSelect
              label="Programs"
              options={programOptions}
              selected={programs}
              onChange={changePrograms}
              placeholder={departments.size === 0 && programs.size === 0 ? "Select a department first" : "Select programs"}
              emptyText="The selected departments have no active programs."
              disabled={departments.size === 0 && programs.size === 0}
            />
            <MultiSelect
              label="Batches"
              options={batchOptions}
              selected={batches}
              onChange={changeBatches}
              placeholder={programs.size === 0 ? "Select a program first" : "Select batches"}
              emptyText="No active batches for the selected programs at these campuses."
              disabled={programs.size === 0}
            />
            <MultiSelect
              label="Sections (optional)"
              options={sectionOptions}
              selected={sections}
              onChange={setSections}
              placeholder={batches.size === 0 ? "Select a batch first" : "All sections of the selected batches"}
              emptyText={batches.size === 0 ? "Select a batch first." : "The selected batches have no active sections."}
              disabled={batches.size === 0}
            />
            {batches.size > 0 && (
              <ul className="space-y-0.5 rounded-md bg-muted/50 px-3 py-2 text-xs text-muted-foreground">
                {[...batches].map((b) => {
                  const n = [...sections].filter((s) => sectionInfo.get(s)?.batchId === b).length;
                  return (
                    <li key={b}>
                      <span className="font-medium text-foreground">{batchInfo.get(b)?.name ?? "Batch"}</span>
                      {" · "}{n === 0 ? "all sections included" : `${n} section${n === 1 ? "" : "s"} only`}
                    </li>
                  );
                })}
              </ul>
            )}
          </div>
        )}
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>Cancel</Button>
          <Button loading={save.isPending} disabled={loading || !!failed} onClick={() => save.mutate()}>
            {total === 0 ? "Remove all students" : "Save audience"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
