import { useQuery } from "@tanstack/react-query";
import { Plus } from "lucide-react";
import * as React from "react";
import { useParams } from "react-router-dom";
import { Breadcrumbs, PageHeader } from "@/components/app/Common";
import { Button } from "@/components/ui/button";
import { CourseTabs } from "@/features/lms/progress/CourseProgressPage";
import { api } from "@/lib/api";
import { P } from "@/lib/permissions";
import { useAuth } from "@/stores/authStore";
import { AssessmentList, NewAssessmentDialog } from "./AssessmentsPage";

/** The "Assessments" tab of a course: same engine as Learning → Assessments, fixed to this course. */
export function CourseAssessmentsPage() {
  const { courseId = "" } = useParams();
  const can = useAuth((s) => s.can);
  const [creating, setCreating] = React.useState(false);
  const course = useQuery({
    queryKey: ["/courses", courseId, "outline"],
    queryFn: async () => (await api.get<{ courseTitle: string; courseCode: string }>(`/courses/${courseId}/outline`)).data,
  });
  const newButton = can(P.ASSESSMENT_MANAGE) ? <Button onClick={() => setCreating(true)}><Plus /> New assessment</Button> : undefined;
  return (
    <div className="space-y-4">
      <Breadcrumbs items={[{ label: "Courses", to: "/app/lms/courses" }, { label: course.data?.courseCode ?? "Course" }, { label: "Assessments" }]} />
      <PageHeader
        title={course.data?.courseTitle ?? "Assessments"}
        description="Quizzes, tests and examinations for this course. Build one from your question banks, choose which of the course's batches and sections take it, then publish."
        actions={newButton}
      />
      <CourseTabs courseId={courseId} />
      <AssessmentList courseId={courseId} courseScoped onCreate={() => setCreating(true)} />
      <NewAssessmentDialog open={creating} onClose={() => setCreating(false)} defaultCourseId={courseId} fixedCourse />
    </div>
  );
}
