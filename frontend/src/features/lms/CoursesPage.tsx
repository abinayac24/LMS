import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Archive,
  Copy,
  BarChart3,
  ClipboardList,
  BookOpenCheck,
  Download,
  MoreHorizontal,
  Pencil,
  Plus,
  RotateCcw,
  Trash2,
  Users,
} from "lucide-react";
import * as React from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { Breadcrumbs, ConfirmDialog, PageHeader, PermissionGate, SearchBox, StatusBadge } from "@/components/app/Common";
import { DataTable, type DataColumn, type SortState } from "@/components/app/DataTable";
import { ErrorState } from "@/components/app/States";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Input, Select } from "@/components/ui/form-controls";
import { CourseFormDialog } from "@/features/lms/CourseFormDialog";
import { CourseAudienceDialog } from "@/features/lms/CourseAudienceDialog";
import { CourseInstructorsDialog } from "@/features/lms/CourseInstructorsDialog";
import { api, downloadFile, errorMessage, type Query } from "@/lib/api";
import { P } from "@/lib/permissions";
import { formatDate } from "@/lib/utils";

export interface InstructorSummary {
  userId: string;
  fullName: string;
  email: string;
  isPrimary: boolean;
}

export interface CourseRow {
  id: string;
  title: string;
  code: string;
  summary?: string | null;
  description?: string | null;
  categoryId?: string | null;
  categoryName?: string | null;
  departmentId?: string | null;
  departmentName?: string | null;
  campusId?: string | null;
  campusName?: string | null;
  learningObjectives?: string[];
  duration?: string | null;
  thumbnailUrl?: string | null;
  status: "draft" | "published" | "active" | "archived";
  version: number;
  instructors?: InstructorSummary[];
  assignedSections?: string[];
  assignedBatches?: string[];
  createdAt: string;
  updatedAt: string;
}

export function CoursesPage() {
  const qc = useQueryClient();
  const navigate = useNavigate();

  // Search, pagination, filter state
  const [q, setQ] = React.useState("");
  const [statusFilter, setStatusFilter] = React.useState<string>("");
  const [categoryFilter, setCategoryFilter] = React.useState<string>("");
  const [departmentFilter, setDepartmentFilter] = React.useState<string>("");
  const [page, setPage] = React.useState(1);
  const pageSize = 20;
  const [sort, setSort] = React.useState<SortState | null>({ key: "title", desc: false });

  // Dialog states
  const [formOpen, setFormOpen] = React.useState(false);
  const [editingCourse, setEditingCourse] = React.useState<CourseRow | null>(null);
  const [instructorCourse, setInstructorCourse] = React.useState<CourseRow | null>(null);

  // Duplicate state
  const [duplicatingCourse, setDuplicatingCourse] = React.useState<CourseRow | null>(null);
  const [duplicateTitle, setDuplicateTitle] = React.useState("");
  const [duplicateCode, setDuplicateCode] = React.useState("");

  // Dependents / Delete state
  const [deletingCourse, setDeletingCourse] = React.useState<CourseRow | null>(null);
  const [unpublishingCourse, setUnpublishingCourse] = React.useState<CourseRow | null>(null);
  const [dependentsData, setDependentsData] = React.useState<{
    canDelete: boolean;
    blockers: string[];
    warnings: string[];
  } | null>(null);
  const [checkingDependents, setCheckingDependents] = React.useState(false);

  // Export state
  const [isExporting, setIsExporting] = React.useState(false);

  // Dropdown options queries
  const categoriesQuery = useQuery({
    queryKey: ["/course-categories", "filter-options"],
    queryFn: async () => (await api.get<any[]>("/course-categories", { pageSize: 200 })).data,
  });

  const departmentsQuery = useQuery({
    queryKey: ["/departments", "filter-options"],
    queryFn: async () => (await api.get<any[]>("/departments", { pageSize: 200, status: "active" })).data,
  });

  // Build query parameters
  const queryParams: Query = {
    page,
    pageSize,
    sort: sort ? `${sort.desc ? "-" : ""}${sort.key}` : undefined,
  };
  if (q.trim()) queryParams.q = q.trim();
  if (statusFilter) queryParams.status = statusFilter;
  if (categoryFilter) queryParams.categoryId = categoryFilter;
  if (departmentFilter) queryParams.departmentId = departmentFilter;

  // Main Courses query
  const coursesQuery = useQuery({
    queryKey: ["/courses", queryParams],
    queryFn: async () => {
      const res = await api.get<CourseRow[]>("/courses", queryParams);
      return res;
    },
    placeholderData: keepPreviousData,
  });

  const invalidate = () => {
    qc.invalidateQueries({ queryKey: ["/courses"] });
  };

  // Archive / Restore mutations
  const archiveMutation = useMutation({
    mutationFn: (id: string) => api.post(`/courses/${id}/archive`),
    onSuccess: () => {
      toast.success("Course archived");
      invalidate();
    },
    onError: (e) => toast.error(errorMessage(e)),
  });

  const restoreMutation = useMutation({
    mutationFn: (id: string) => api.post(`/courses/${id}/restore`),
    onSuccess: () => {
      toast.success("Course restored to draft");
      invalidate();
    },
    onError: (e) => toast.error(errorMessage(e)),
  });

  const publishMutation = useMutation({
    mutationFn: ({ id, publish }: { id: string; publish: boolean }) =>
      api.post(`/courses/${id}/${publish ? "publish" : "unpublish"}`),
    onSuccess: (_d, v) => {
      toast.success(v.publish ? "Course published" : "Course unpublished: students no longer see it");
      invalidate();
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  const [audienceCourse, setAudienceCourse] = React.useState<{ id: string; title: string } | null>(null);

  // Duplicate mutation
  const duplicateMutation = useMutation({
    mutationFn: async () => {
      if (!duplicatingCourse) return;
      return api.post(`/courses/${duplicatingCourse.id}/duplicate`, {
        newTitle: duplicateTitle.trim() || undefined,
        newCode: duplicateCode.trim() || undefined,
      });
    },
    onSuccess: () => {
      toast.success("Course duplicated successfully as new draft");
      setDuplicatingCourse(null);
      invalidate();
    },
    onError: (e) => toast.error(errorMessage(e)),
  });

  // Check dependents before deleting
  const handleInitiateDelete = async (course: CourseRow) => {
    setDeletingCourse(course);
    setCheckingDependents(true);
    setDependentsData(null);
    try {
      const res = await api.get<any>(`/courses/${course.id}/dependents`);
      setDependentsData(res.data);
    } catch (e) {
      toast.error(errorMessage(e));
      setDeletingCourse(null);
    } finally {
      setCheckingDependents(false);
    }
  };

  // Delete mutation
  const deleteMutation = useMutation({
    mutationFn: (id: string) => api.del(`/courses/${id}`),
    onSuccess: () => {
      toast.success("Course deleted permanently");
      setDeletingCourse(null);
      invalidate();
    },
    onError: (e) => toast.error(errorMessage(e)),
  });

  // Export CSV handler
  const handleExport = async () => {
    setIsExporting(true);
    try {
      const { blob, filename, truncated } = await downloadFile("/courses/export", {
        q: q.trim() || undefined,
        status: statusFilter || undefined,
        categoryId: categoryFilter || undefined,
        departmentId: departmentFilter || undefined,
      });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      if (truncated) {
        toast.warning("Export truncated to first 5,000 records. Narrow filters for smaller sets.");
      } else {
        toast.success("Courses export downloaded successfully");
      }
    } catch (e) {
      toast.error(errorMessage(e));
    } finally {
      setIsExporting(false);
    }
  };

  // Table columns definition
  const columns: DataColumn<CourseRow>[] = [
    {
      id: "title",
      header: "Course",
      sortKey: "title",
      cell: (r) => (
        <div className="space-y-0.5">
          <div className="font-medium text-foreground flex items-center gap-2">
            <span>{r.title}</span>
            {r.duration && (
              <Badge variant="outline" className="text-[11px] font-normal">
                {r.duration}
              </Badge>
            )}
          </div>
          {r.summary && <div className="text-xs text-muted-foreground line-clamp-1">{r.summary}</div>}
        </div>
      ),
    },
    {
      id: "code",
      header: "Code",
      sortKey: "code",
      cell: (r) => <Badge variant="outline">{r.code}</Badge>,
    },
    {
      id: "category",
      header: "Category",
      cell: (r) => r.categoryName || <span className="text-muted-foreground">—</span>,
    },
    {
      id: "department",
      header: "Department",
      cell: (r) => r.departmentName || <span className="text-muted-foreground">—</span>,
    },
    {
      id: "campus",
      header: "Campus",
      cell: (r) => r.campusName || <span className="text-muted-foreground">—</span>,
    },
    {
      id: "instructors",
      header: "Instructors",
      cell: (r) => {
        const count = r.instructors?.length ?? 0;
        const primary = r.instructors?.find((i) => i.isPrimary);
        if (count === 0) {
          return <span className="text-muted-foreground text-xs">Unassigned</span>;
        }
        return (
          <div className="text-xs">
            {primary ? (
              <span className="font-medium text-foreground">{primary.fullName}</span>
            ) : (
              <span>{r.instructors![0].fullName}</span>
            )}
            {count > 1 && <span className="text-muted-foreground ml-1">(+{count - 1} more)</span>}
          </div>
        );
      },
    },
    {
      id: "audience",
      header: "Assigned Sections",
      cell: (r) => {
        const sections = r.assignedSections ?? [];
        const batches = r.assignedBatches ?? [];
        if (sections.length === 0 && batches.length === 0) {
          return (
            <button
              type="button"
              onClick={() => setAudienceCourse({ id: r.id, title: r.title })}
              className="text-xs text-muted-foreground hover:text-foreground underline decoration-dotted"
              title="Click to assign audience"
            >
              Unassigned
            </button>
          );
        }
        return (
          <div
            className="flex flex-wrap gap-1 max-w-[200px] cursor-pointer"
            onClick={() => setAudienceCourse({ id: r.id, title: r.title })}
            title="Click to edit audience"
          >
            {batches.map((b) => (
              <Badge key={b} variant="outline" className="text-[11px] bg-secondary/30">
                Batch {b}
              </Badge>
            ))}
            {sections.map((s) => (
              <Badge key={s} variant="primary" className="text-[11px]">
                {s}
              </Badge>
            ))}
          </div>
        );
      },
    },
    {
      id: "status",
      header: "Status",
      sortKey: "status",
      cell: (r) => {
        if (r.status === "draft") {
          return <Badge variant="outline">Draft</Badge>;
        }
        if (r.status === "archived") {
          return <Badge variant="outline" className="text-muted-foreground">Archived</Badge>;
        }
        return <StatusBadge status={r.status} />;
      },
    },
    {
      id: "version",
      header: "Ver",
      cell: (r) => <span className="text-xs font-mono text-muted-foreground">v{r.version}</span>,
    },
    {
      id: "updatedAt",
      header: "Updated",
      sortKey: "updatedAt",
      cell: (r) => formatDate(r.updatedAt),
    },
    {
      id: "actions",
      header: "",
      // sticky on the right so the row menu stays reachable on a narrow (mobile) screen where the table scrolls sideways
      className: "sticky right-0 z-10 w-10 bg-card text-right shadow-[-6px_0_6px_-6px_rgba(0,0,0,0.12)]",
      cell: (r) => (
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="ghost" size="icon" aria-label={`Actions for ${r.title}`}>
              <MoreHorizontal className="h-4 w-4" />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end">
            <DropdownMenuItem onSelect={() => navigate(`/app/lms/courses/${r.id}/content`)}>
              <BookOpenCheck className="h-4 w-4 mr-2" />
              Open content builder
            </DropdownMenuItem>
            <DropdownMenuItem onSelect={() => navigate(`/app/lms/courses/${r.id}/assignments`)}>
              <ClipboardList className="h-4 w-4 mr-2" />
              Assignments
            </DropdownMenuItem>
            <PermissionGate permission={P.ASSESSMENT_READ}>
              <DropdownMenuItem onSelect={() => navigate(`/app/lms/courses/${r.id}/assessments`)}>
                <ClipboardList className="h-4 w-4 mr-2" />
                Assessments
              </DropdownMenuItem>
            </PermissionGate>
            <DropdownMenuItem onSelect={() => navigate(`/app/lms/courses/${r.id}/progress`)}>
              <BarChart3 className="h-4 w-4 mr-2" />
              Student progress
            </DropdownMenuItem>

            <PermissionGate permission={P.COURSE_UPDATE}>
              <DropdownMenuItem
                onSelect={() => {
                  setEditingCourse(r);
                  setFormOpen(true);
                }}
              >
                <Pencil className="h-4 w-4 mr-2" />
                Edit course
              </DropdownMenuItem>
            </PermissionGate>

            <DropdownMenuItem onSelect={() => setInstructorCourse(r)}>
              <Users className="h-4 w-4 mr-2" />
              Manage instructors
            </DropdownMenuItem>

            <PermissionGate permission={P.COURSE_PUBLISH}>
              <DropdownMenuItem onSelect={() => setAudienceCourse(r)}>
                <Users className="h-4 w-4 mr-2" />
                Assign to students
              </DropdownMenuItem>
              {r.status === "draft" && (
                <DropdownMenuItem onSelect={() => publishMutation.mutate({ id: r.id, publish: true })}>
                  <BookOpenCheck className="h-4 w-4 mr-2" />
                  Publish course
                </DropdownMenuItem>
              )}
              {r.status === "published" && (
                <DropdownMenuItem onSelect={() => setUnpublishingCourse(r)}>
                  <RotateCcw className="h-4 w-4 mr-2" />
                  Unpublish course
                </DropdownMenuItem>
              )}
            </PermissionGate>

            <PermissionGate permission={P.COURSE_CREATE}>
              <DropdownMenuItem
                onSelect={() => {
                  setDuplicatingCourse(r);
                  setDuplicateTitle(`${r.title} (Copy)`);
                  setDuplicateCode(`${r.code}-COPY`);
                }}
              >
                <Copy className="h-4 w-4 mr-2" />
                Duplicate draft
              </DropdownMenuItem>
            </PermissionGate>

            <DropdownMenuSeparator />

            {r.status !== "archived" ? (
              <PermissionGate permission={P.COURSE_ARCHIVE}>
                <DropdownMenuItem onSelect={() => archiveMutation.mutate(r.id)}>
                  <Archive className="h-4 w-4 mr-2" />
                  Archive course
                </DropdownMenuItem>
              </PermissionGate>
            ) : (
              <PermissionGate permission={P.COURSE_ARCHIVE}>
                <DropdownMenuItem onSelect={() => restoreMutation.mutate(r.id)}>
                  <RotateCcw className="h-4 w-4 mr-2" />
                  Restore to draft
                </DropdownMenuItem>
              </PermissionGate>
            )}

            {r.status === "draft" && (
              <PermissionGate permission={P.COURSE_DELETE}>
                <DropdownMenuItem destructive onSelect={() => handleInitiateDelete(r)}>
                  <Trash2 className="h-4 w-4 mr-2" />
                  Delete draft
                </DropdownMenuItem>
              </PermissionGate>
            )}
          </DropdownMenuContent>
        </DropdownMenu>
      ),
    },
  ];

  const rows = coursesQuery.data?.data ?? [];
  const meta = coursesQuery.data?.meta;

  return (
    <div className="space-y-5">
      <Breadcrumbs items={[{ label: "Courses" }, { label: "All courses" }]} />

      <PageHeader
        title="Courses"
        description="Design and manage academic courses, syllabi, duration, and assigned faculty instructors."
        actions={
          <div className="flex items-center gap-2">
            <PermissionGate permission={P.EXPORT_DATA}>
              <Button
                variant="outline"
                size="sm"
                onClick={handleExport}
                disabled={isExporting || rows.length === 0}
              >
                <Download className="h-4 w-4 mr-1.5" />
                {isExporting ? "Exporting..." : "Export CSV"}
              </Button>
            </PermissionGate>

            <PermissionGate permission={P.COURSE_CREATE}>
              <Button
                size="sm"
                onClick={() => {
                  setEditingCourse(null);
                  setFormOpen(true);
                }}
              >
                <Plus className="h-4 w-4 mr-1.5" />
                Create course
              </Button>
            </PermissionGate>
          </div>
        }
      />

      {/* Filter bar */}
      <div className="flex flex-col sm:flex-row gap-3 items-stretch sm:items-center justify-between">
        <div className="w-full sm:w-72">
          <SearchBox
            value={q}
            onChange={(val) => {
              setQ(val);
              setPage(1);
            }}
            placeholder="Search title or code..."
          />
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Select
            value={statusFilter}
            onChange={(e) => {
              setStatusFilter(e.target.value);
              setPage(1);
            }}
            className="w-full sm:w-36 text-xs"
          >
            <option value="">All statuses</option>
            <option value="draft">Draft</option>
            <option value="active">Active</option>
            <option value="archived">Archived</option>
          </Select>

          <Select
            value={categoryFilter}
            onChange={(e) => {
              setCategoryFilter(e.target.value);
              setPage(1);
            }}
            className="w-full sm:w-44 text-xs"
          >
            <option value="">All categories</option>
            {(categoriesQuery.data ?? []).map((cat) => (
              <option key={cat.id} value={cat.id}>
                {cat.name}
              </option>
            ))}
          </Select>

          <Select
            value={departmentFilter}
            onChange={(e) => {
              setDepartmentFilter(e.target.value);
              setPage(1);
            }}
            className="w-full sm:w-44 text-xs"
          >
            <option value="">All departments</option>
            {(departmentsQuery.data ?? []).map((dept) => (
              <option key={dept.id} value={dept.id}>
                {dept.name}
              </option>
            ))}
          </Select>
        </div>
      </div>

      {/* Main Table */}
      {coursesQuery.isError ? (
        <ErrorState error={coursesQuery.error} onRetry={() => coursesQuery.refetch()} />
      ) : (
        <DataTable<CourseRow>
          columns={columns}
          rows={rows}
          rowKey={(r) => r.id}
          loading={coursesQuery.isLoading}
          sort={sort}
          onSortChange={setSort}
          page={page}
          pageSize={pageSize}
          total={meta?.total ?? rows.length}
          onPageChange={setPage}
          emptyTitle="No courses found"
          emptyDescription={
            q || statusFilter || categoryFilter || departmentFilter
              ? "No courses match the selected filters. Try broadening your search."
              : "No courses created yet. Click 'Create course' to define your first course curriculum."
          }
        />
      )}

      {/* Course Form Dialog (Create & Edit) */}
      <CourseFormDialog
        open={formOpen}
        onOpenChange={setFormOpen}
        initial={editingCourse}
      />

      <CourseAudienceDialog course={audienceCourse} onClose={() => setAudienceCourse(null)} />

      {/* Course Instructors Dialog */}
      <CourseInstructorsDialog
        course={instructorCourse}
        onClose={() => setInstructorCourse(null)}
      />

      {/* Duplicate Dialog */}
      <Dialog open={!!duplicatingCourse} onOpenChange={(o) => !o && setDuplicatingCourse(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Duplicate Course · {duplicatingCourse?.code}</DialogTitle>
            <DialogDescription>
              Create an exact copy of course metadata and syllabus as a new draft course.
            </DialogDescription>
          </DialogHeader>

          <div className="space-y-3 py-3">
            <div>
              <label className="text-xs font-medium text-foreground">New Course Title</label>
              <Input
                value={duplicateTitle}
                onChange={(e) => setDuplicateTitle(e.target.value)}
                placeholder="Course Title"
              />
            </div>
            <div>
              <label className="text-xs font-medium text-foreground">New Course Code</label>
              <Input
                value={duplicateCode}
                onChange={(e) => setDuplicateCode(e.target.value.toUpperCase())}
                placeholder="COURSE-CODE"
              />
            </div>
          </div>

          <DialogFooter>
            <Button variant="outline" onClick={() => setDuplicatingCourse(null)}>
              Cancel
            </Button>
            <Button
              disabled={!duplicateTitle.trim() || !duplicateCode.trim() || duplicateMutation.isPending}
              onClick={() => duplicateMutation.mutate()}
            >
              {duplicateMutation.isPending ? "Duplicating..." : "Duplicate as Draft"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Unpublishing hides the course from students at once, so it is confirmed first */}
      <ConfirmDialog
        open={!!unpublishingCourse}
        onOpenChange={(o) => !o && setUnpublishingCourse(null)}
        title={`Unpublish ${unpublishingCourse?.title ?? "this course"}?`}
        description="Students will stop seeing this course immediately. Its content, assignments and learner progress are kept, and you can publish it again at any time."
        confirmLabel="Unpublish course"
        loading={publishMutation.isPending}
        onConfirm={() =>
          unpublishingCourse &&
          publishMutation.mutate({ id: unpublishingCourse.id, publish: false }, { onSettled: () => setUnpublishingCourse(null) })
        }
      />

      {/* Delete Confirmation with Dependents Impact */}
      <ConfirmDialog
        open={!!deletingCourse}
        onOpenChange={(o) => !o && setDeletingCourse(null)}
        destructive
        title={`Delete draft course ${deletingCourse?.code}?`}
        description={
          checkingDependents
            ? "Checking course dependencies..."
            : dependentsData?.blockers && dependentsData.blockers.length > 0
            ? dependentsData.blockers.join(" ")
            : "This draft course will be deleted permanently. This action cannot be undone."
        }
        confirmLabel="Delete Course"
        loading={deleteMutation.isPending || checkingDependents}
        confirmDisabled={checkingDependents || (dependentsData !== null && !dependentsData.canDelete)}
        onConfirm={() => deletingCourse && deleteMutation.mutate(deletingCourse.id)}
      >
        {dependentsData?.warnings && dependentsData.warnings.length > 0 && (
          <div className="rounded-md bg-amber-500/10 border border-amber-500/20 p-2.5 text-xs text-amber-700 dark:text-amber-400 mt-2 space-y-1">
            <span className="font-medium">Notice:</span>
            <ul className="list-disc pl-4 space-y-0.5">
              {dependentsData.warnings.map((w, idx) => (
                <li key={idx}>{w}</li>
              ))}
            </ul>
          </div>
        )}
      </ConfirmDialog>
    </div>
  );
}
