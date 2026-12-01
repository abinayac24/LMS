import { useQuery } from "@tanstack/react-query";
import { BookOpen, GraduationCap, PlayCircle } from "lucide-react";
import * as React from "react";
import { Link } from "react-router-dom";
import { EmptyState, ErrorState } from "@/components/app/States";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { ProgressBar, type LearnCourse } from "@/features/learning/learningShared";
import { api } from "@/lib/api";

/** Course art: the thumbnail when it loads, otherwise a calm Arctic tile with the course code. */
export function CourseThumb({ course, className }: { course: Pick<LearnCourse, "thumbnailUrl" | "code" | "title">; className?: string }) {
  const [failed, setFailed] = React.useState(false);
  const url = course.thumbnailUrl && /^https?:\/\//i.test(course.thumbnailUrl) ? course.thumbnailUrl : null;
  if (url && !failed) {
    return <img src={url} alt="" loading="lazy" onError={() => setFailed(true)} className={className} />;
  }
  return (
    <div className={`flex items-center justify-center bg-gradient-to-br from-primary to-primary-hover text-primary-foreground ${className ?? ""}`} aria-hidden>
      <span className="text-2xl font-semibold tracking-wide opacity-90">{course.code.slice(0, 6)}</span>
    </div>
  );
}

function CourseCard({ course }: { course: LearnCourse }) {
  const done = course.status === "completed";
  return (
    <article className="flex flex-col overflow-hidden rounded-lg border border-border bg-card shadow-sm">
      <CourseThumb course={course} className="h-32 w-full object-cover" />
      <div className="flex flex-1 flex-col gap-3 p-4">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            {course.categoryName && <Badge variant="primary">{course.categoryName}</Badge>}
            {done && <Badge variant="success">Completed</Badge>}
            {course.status === "in_progress" && <Badge variant="outline">In progress</Badge>}
            {course.status === "not_started" && <Badge variant="outline">Not started</Badge>}
          </div>
          <h2 className="text-base font-semibold leading-snug">
            <Link to={`/student/learning/${course.id}`} className="hover:underline">{course.title}</Link>
          </h2>
          {course.instructors.length > 0 && (
            <p className="text-xs text-muted-foreground">{course.instructors.join(", ")}</p>
          )}
          {(course.summary || course.description) && (
            <p className="line-clamp-2 text-sm text-muted-foreground">{course.summary || course.description}</p>
          )}
        </div>
        <div className="mt-auto space-y-1.5">
          <ProgressBar percent={course.progressPercent} label={`${course.title} progress`} />
          <p className="text-xs text-muted-foreground">
            {course.totalLessons === 0
              ? "No required lessons yet"
              : `${course.completedLessons} of ${course.totalLessons} required lessons · ${course.progressPercent}%`}
            {done && course.completedAt ? ` · Completed ${new Date(course.completedAt).toLocaleDateString()}` : ""}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {course.nextLessonId ? (
            <Button asChild size="sm">
              <Link to={`/student/learning/${course.id}/lessons/${course.nextLessonId}`}>
                <PlayCircle /> {course.started ? "Continue learning" : "Start learning"}
              </Link>
            </Button>
          ) : done && course.lastLessonId ? (
            <Button asChild size="sm" variant="secondary">
              <Link to={`/student/learning/${course.id}/lessons/${course.lastLessonId}`}>
                <PlayCircle /> Review course
              </Link>
            </Button>
          ) : null}
          <Button asChild size="sm" variant="outline">
            <Link to={`/student/learning/${course.id}`}>View course</Link>
          </Button>
        </div>
      </div>
    </article>
  );
}

export function MyLearningPage() {
  const courses = useQuery({
    queryKey: ["/learn/courses"],
    queryFn: async () => (await api.get<LearnCourse[]>("/learn/courses")).data,
  });

  const list = courses.data ?? [];
  // The course I opened most recently that still has somewhere to resume.
  const resume = list
    .filter((c) => c.nextLessonId && c.lastAccessedAt)
    .sort((a, b) => (b.lastAccessedAt ?? "").localeCompare(a.lastAccessedAt ?? ""))[0]
    ?? list.find((c) => c.started && c.nextLessonId);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-semibold tracking-tight">
          <GraduationCap className="size-6 text-primary" aria-hidden /> My Learning
        </h1>
        <p className="text-sm text-muted-foreground">Your courses, with your progress in each.</p>
      </div>

      {courses.isError ? (
        <ErrorState error={courses.error} onRetry={() => courses.refetch()} />
      ) : courses.isLoading ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3" aria-busy>
          {[0, 1, 2].map((i) => <Skeleton key={i} className="h-72 w-full" />)}
        </div>
      ) : list.length === 0 ? (
        <EmptyState
          title="No courses yet"
          description="Courses appear here once your institution assigns them to your batch or section and publishes them."
        />
      ) : (
        <>
          {resume && (
            <section className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-border bg-accent/40 p-4" aria-label="Continue where you left off">
              <div className="min-w-0">
                <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">Pick up where you left off</p>
                <p className="truncate font-semibold">{resume.title}</p>
              </div>
              <Button asChild>
                <Link to={`/student/learning/${resume.id}/lessons/${resume.nextLessonId}`}>
                  <BookOpen /> Continue learning
                </Link>
              </Button>
            </section>
          )}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {list.map((c) => <CourseCard key={c.id} course={c} />)}
          </div>
        </>
      )}
    </div>
  );
}
