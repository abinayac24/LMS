import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Crown, Plus, Trash2, UserCheck } from "lucide-react";
import * as React from "react";
import { toast } from "sonner";
import { ConfirmDialog, FieldShell, PermissionGate } from "@/components/app/Common";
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
import { Select } from "@/components/ui/form-controls";
import { api, errorMessage } from "@/lib/api";
import { P } from "@/lib/permissions";
import { formatDate } from "@/lib/utils";

export interface InstructorRecord {
  id: string;
  courseId: string;
  userId: string;
  fullName: string;
  email: string;
  departmentName?: string | null;
  isPrimary: boolean;
  assignedAt: string;
}

interface CourseInstructorsDialogProps {
  course: { id: string; title: string; code: string } | null;
  onClose: () => void;
}

export function CourseInstructorsDialog({ course, onClose }: CourseInstructorsDialogProps) {
  const open = !!course;
  const qc = useQueryClient();
  const [selectedUserId, setSelectedUserId] = React.useState<string>("");
  const [isPrimary, setIsPrimary] = React.useState<boolean>(false);
  const [deletingInstructor, setDeletingInstructor] = React.useState<InstructorRecord | null>(null);

  React.useEffect(() => {
    if (open) {
      setSelectedUserId("");
      setIsPrimary(false);
      setDeletingInstructor(null);
    }
  }, [open, course?.id]);

  // Fetch assigned instructors
  const instructorsQuery = useQuery({
    queryKey: ["/courses", course?.id, "instructors"],
    enabled: open && !!course?.id,
    queryFn: async () => {
      const res = await api.get<InstructorRecord[]>(`/courses/${course!.id}/instructors`);
      return res.data;
    },
  });

  // Fetch candidate users (active staff/faculty)
  const usersQuery = useQuery({
    queryKey: ["/users", "candidates"],
    enabled: open,
    queryFn: async () => {
      const res = await api.get<any[]>("/users", { pageSize: 200, status: "active" });
      return res.data;
    },
  });

  // Invalidate queries helper
  const invalidate = () => {
    qc.invalidateQueries({ queryKey: ["/courses", course?.id, "instructors"] });
    qc.invalidateQueries({ queryKey: ["/courses"] });
  };

  // Mutation: Assign instructor
  const assignMutation = useMutation({
    mutationFn: async () => {
      if (!selectedUserId || !course) return;
      return api.post(`/courses/${course.id}/instructors`, {
        userId: selectedUserId,
        isPrimary,
      });
    },
    onSuccess: () => {
      toast.success("Instructor assigned successfully");
      setSelectedUserId("");
      setIsPrimary(false);
      invalidate();
    },
    onError: (e) => toast.error(errorMessage(e)),
  });

  // Mutation: Remove instructor
  const removeMutation = useMutation({
    mutationFn: async (userId: string) => {
      if (!course) return;
      return api.del(`/courses/${course.id}/instructors/${userId}`);
    },
    onSuccess: () => {
      toast.success("Instructor removed from course");
      setDeletingInstructor(null);
      invalidate();
    },
    onError: (e) => toast.error(errorMessage(e)),
  });

  const assigned = instructorsQuery.data ?? [];
  const assignedUserIds = new Set(assigned.map((a) => a.userId));
  const availableUsers = (usersQuery.data ?? []).filter((u) => !assignedUserIds.has(u.id));

  return (
    <>
      <Dialog open={open} onOpenChange={(o) => !o && onClose()}>
        <DialogContent wide>
          <DialogHeader>
            <DialogTitle>
              Course Instructors · {course?.title} ({course?.code})
            </DialogTitle>
            <DialogDescription>
              Assign instructors to this course. Assigned faculty automatically receive scoped access to manage course content and view enrolled students.
            </DialogDescription>
          </DialogHeader>

          <div className="space-y-6 py-2">
            {/* List of current instructors */}
            <div className="space-y-3">
              <h3 className="text-sm font-semibold flex items-center gap-2">
                <UserCheck className="h-4 w-4" /> Assigned Instructors ({assigned.length})
              </h3>

              {instructorsQuery.isLoading ? (
                <div className="text-sm text-muted-foreground py-4 text-center">Loading instructors...</div>
              ) : instructorsQuery.isError ? (
                <ErrorState error={instructorsQuery.error} onRetry={() => instructorsQuery.refetch()} />
              ) : assigned.length === 0 ? (
                <div className="rounded-md border border-dashed p-4 text-center text-sm text-muted-foreground">
                  No instructors have been assigned to this course yet.
                </div>
              ) : (
                <div className="rounded-md border border-border divide-y divide-border">
                  {assigned.map((inst) => (
                    <div key={inst.id} className="flex items-center justify-between p-3 text-sm">
                      <div className="flex flex-col">
                        <div className="flex items-center gap-2">
                          <span className="font-medium text-foreground">{inst.fullName}</span>
                          {inst.isPrimary && (
                            <Badge variant="primary" className="flex items-center gap-1 text-xs">
                              <Crown className="h-3 w-3" /> Primary Instructor
                            </Badge>
                          )}
                        </div>
                        <div className="text-xs text-muted-foreground flex items-center gap-2">
                          <span>{inst.email}</span>
                          {inst.departmentName && <span>· {inst.departmentName}</span>}
                          <span>· Assigned {formatDate(inst.assignedAt)}</span>
                        </div>
                      </div>

                      <PermissionGate permission={P.COURSE_INSTRUCTOR_MANAGE}>
                        <Button
                          variant="ghost"
                          size="icon"
                          aria-label={`Remove ${inst.fullName}`}
                          onClick={() => setDeletingInstructor(inst)}
                        >
                          <Trash2 className="h-4 w-4 text-destructive" />
                        </Button>
                      </PermissionGate>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Assign new instructor form */}
            <PermissionGate permission={P.COURSE_INSTRUCTOR_MANAGE}>
              <div className="rounded-md bg-muted/40 p-4 border border-border space-y-4">
                <h4 className="text-sm font-semibold">Assign New Instructor</h4>

                <div className="grid gap-3 sm:grid-cols-3 items-end">
                  <div className="sm:col-span-2">
                    <FieldShell id="faculty-select" label="Faculty member">
                      <Select
                        id="faculty-select"
                        value={selectedUserId}
                        onChange={(e) => setSelectedUserId(e.target.value)}
                        disabled={assignMutation.isPending || usersQuery.isLoading}
                      >
                        <option value="">Select faculty member...</option>
                        {availableUsers.map((u) => (
                          <option key={u.id} value={u.id}>
                            {u.fullName} ({u.email})
                          </option>
                        ))}
                      </Select>
                    </FieldShell>
                  </div>

                  <div className="flex items-center gap-2 pb-2">
                    <label className="flex items-center gap-2 text-sm cursor-pointer select-none">
                      <input
                        type="checkbox"
                        checked={isPrimary}
                        onChange={(e) => setIsPrimary(e.target.checked)}
                        className="rounded border-border text-primary focus:ring-primary h-4 w-4"
                      />
                      <span>Make Primary</span>
                    </label>
                  </div>
                </div>

                <div className="flex justify-end">
                  <Button
                    type="button"
                    disabled={!selectedUserId || assignMutation.isPending}
                    onClick={() => assignMutation.mutate()}
                  >
                    <Plus className="h-4 w-4 mr-1.5" />
                    {assignMutation.isPending ? "Assigning..." : "Assign Instructor"}
                  </Button>
                </div>
              </div>
            </PermissionGate>
          </div>

          <DialogFooter>
            <Button variant="outline" onClick={onClose}>
              Close
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Confirmation dialog for instructor removal */}
      <ConfirmDialog
        open={!!deletingInstructor}
        onOpenChange={(o) => !o && setDeletingInstructor(null)}
        destructive
        title={`Remove ${deletingInstructor?.fullName}?`}
        description="This instructor will be unassigned from this course and their scoped course permissions will be revoked."
        confirmLabel="Remove"
        loading={removeMutation.isPending}
        onConfirm={() => deletingInstructor && removeMutation.mutate(deletingInstructor.userId)}
      />
    </>
  );
}
