import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, Clock, PlayCircle, Target, UserRound } from "lucide-react";
import { Link, useParams } from "react-router-dom";
import { EmptyState, ErrorState } from "@/components/app/States";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { CurriculumTree } from "@/features/learning/CurriculumTree";
import { CourseThumb } from "@/features/learning/MyLearningPage";
import { ProgressBar, type LearnCourseDetail } from "@/features/learning/learningShared";
import { api } from "@/lib/api";

export function CourseDetailPage() {
  const { courseId = "" } = useParams();
  const course = useQuery({
    queryKey: ["/learn/courses", courseId],
    queryFn: async () => (await api.get<LearnCourseDetail>(`/learn/courses/${courseId}`)).data,
    enabled: !!courseId,
  });

  const back = (
    <Button asChild variant="ghost" size="sm" className="-ml-2">
      <Link to="/student/learning"><ArrowLeft /> My Learning</Link>
    </Button>
  );

  if (course.isError) {
    return (
      <div className="space-y-4">
        {back}
        <ErrorState error={course.error} onRetry={() => course.refetch()} />
      </div>
    );
  }
  if (course.isLoading || !course.data) {
    return (
      <div className="space-y-4" aria-busy>
        {back}
        <Skeleton className="h-40 w-full" />
        <Skeleton className="h-64 w-full" />
      </div>
    );
  }

  const c = course.data;
  const first = c.nextLessonId;
  return (
    <div className="space-y-6">
      {back}
      <header className="overflow-hidden rounded-lg border border-border bg-card shadow-sm">
        <div className="grid gap-0 md:grid-cols-[18rem_1fr]">
          <CourseThumb course={c} className="h-40 w-full object-cover md:h-full" />
          <div className="space-y-3 p-5">
            <div className="flex flex-wrap items-center gap-2">
              {c.categoryName && <Badge variant="primary">{c.categoryName}</Badge>}
              <Badge variant="outline">{c.code}</Badge>
              {c.status === "completed" && <Badge variant="success">Completed</Badge>}
              {c.status === "in_progress" && <Badge variant="outline">In progress</Badge>}
            </div>
            <h1 className="text-2xl font-semibold tracking-tight">{c.title}</h1>
            <div className="flex flex-wrap gap-x-4 gap-y-1 text-sm text-muted-foreground">
              {c.instructors.length > 0 && (
                <span className="flex items-center gap-1.5"><UserRound className="size-4" aria-hidden />{c.instructors.join(", ")}</span>
              )}
              {c.duration && <span className="flex items-center gap-1.5"><Clock className="size-4" aria-hidden />{c.duration}</span>}
            </div>
            <div className="max-w-md space-y-1.5">
              <ProgressBar percent={c.progressPercent} />
              <p className="text-xs text-muted-foreground">
                {c.totalLessons === 0
                  ? "No required lessons yet"
                  : `${c.completedLessons} of ${c.totalLessons} required lessons complete · ${c.progressPercent}%`}
                {c.status === "completed" && c.completedAt ? ` · Completed ${new Date(c.completedAt).toLocaleDateString()}` : ""}
              </p>
            </div>
            {first ? (
              <Button asChild>
                <Link to={`/student/learning/${c.id}/lessons/${first}`}>
                  <PlayCircle /> {c.started ? "Continue learning" : "Start learning"}
                </Link>
              </Button>
            ) : c.status === "completed" && c.lastLessonId ? (
              <Button asChild variant="secondary">
                <Link to={`/student/learning/${c.id}/lessons/${c.lastLessonId}`}>
                  <PlayCircle /> Review course
                </Link>
              </Button>
            ) : null}
          </div>
        </div>
      </header>

      <div className="grid gap-6 lg:grid-cols-[1fr_22rem]">
        <div className="space-y-6">
          {(c.description || c.summary) && (
            <section aria-labelledby="about" className="space-y-2">
              <h2 id="about" className="text-lg font-semibold">About this course</h2>
              <p className="whitespace-pre-line text-sm leading-relaxed text-muted-foreground">{c.description || c.summary}</p>
            </section>
          )}
          {c.learningObjectives.length > 0 && (
            <section aria-labelledby="objectives" className="space-y-2">
              <h2 id="objectives" className="flex items-center gap-2 text-lg font-semibold">
                <Target className="size-5 text-primary" aria-hidden /> What you will learn
              </h2>
              <ul className="list-disc space-y-1 pl-6 text-sm">
                {c.learningObjectives.map((o, i) => <li key={i}>{o}</li>)}
              </ul>
            </section>
          )}
        </div>
        <section aria-labelledby="curriculum" className="rounded-lg border border-border bg-card p-3 lg:order-last">
          <h2 id="curriculum" className="px-2 pb-2 text-lg font-semibold">Curriculum</h2>
          {c.modules.length === 0 ? (
            <EmptyState title="Nothing published yet" description="Lessons will appear here when your instructor publishes them." />
          ) : (
            <CurriculumTree courseId={c.id} modules={c.modules} />
          )}
        </section>
      </div>
    </div>
  );
}
