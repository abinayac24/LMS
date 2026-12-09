import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, ArrowRight, Check, ExternalLink, ListTree, RotateCcw } from "lucide-react";
import * as React from "react";
import { toast } from "sonner";
import { Link, useParams } from "react-router-dom";
import { ErrorState } from "@/components/app/States";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { CurriculumTree } from "@/features/learning/CurriculumTree";
import {
  ProgressBar, flattenLessons, formatMinutes,
  type Completion, type LearnCourseDetail, type LearnLesson,
} from "@/features/learning/learningShared";
import { LESSON_TYPE_LABEL, type FileAccess, type Resource } from "@/features/lms/builder/builderTypes";
import { FileResourceView } from "@/features/lms/builder/FileResourceView";
import { MarkdownView, embeddedImageIds } from "@/features/lms/builder/MarkdownView";
import { api, errorMessage } from "@/lib/api";

/** One resource as a learner gets it: files through the signed-URL API, links as external links. */
function LearnerResource({ courseId, resource }: { courseId: string; resource: Resource }) {
  if (resource.kind === "link") {
    return (
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-md border border-border p-3 text-sm">
        <span className="font-medium">{resource.title}</span>
        <Button asChild size="sm" variant="outline">
          <a href={resource.url ?? "#"} target="_blank" rel="noopener noreferrer">
            <ExternalLink /> {resource.isPrimary ? "Open" : "Open link"}
          </a>
        </Button>
      </div>
    );
  }
  const fileId = resource.fileId!;
  return (
    <FileResourceView
      courseId={courseId}
      resource={resource}
      autoOpen={resource.isPrimary}
      canDownload={resource.isDownloadable}
      getAccess={async (purpose) =>
        (await api.post<FileAccess>(`/learn/files/${fileId}/access`, { purpose })).data}
    />
  );
}

export function LessonPage() {
  const { courseId = "", lessonId = "" } = useParams();
  const qc = useQueryClient();
  const [showTree, setShowTree] = React.useState(false);

  const course = useQuery({
    queryKey: ["/learn/courses", courseId],
    queryFn: async () => (await api.get<LearnCourseDetail>(`/learn/courses/${courseId}`)).data,
  });
  const lesson = useQuery({
    queryKey: ["/learn/courses", courseId, "lessons", lessonId],
    queryFn: async () => (await api.get<LearnLesson>(`/learn/courses/${courseId}/lessons/${lessonId}`)).data,
  });

  React.useEffect(() => {
    window.scrollTo({ top: 0 });
    setShowTree(false);
  }, [lessonId]);

  const toggle = useMutation({
    mutationFn: async (complete: boolean) =>
      (complete
        ? await api.post<Completion>(`/learn/lessons/${lessonId}/complete`)
        : await api.del<Completion>(`/learn/lessons/${lessonId}/complete`)).data,
    onSuccess: (r) => {
      toast.success(r.completed ? "Marked as complete" : "Marked as not complete");
      qc.invalidateQueries({ queryKey: ["/learn/courses"] });
    },
    onError: (e) => toast.error(errorMessage(e)),
  });

  const modules = course.data?.modules ?? [];
  const flat = React.useMemo(() => flattenLessons(modules), [modules]);
  const index = flat.findIndex((l) => l.id === lessonId);
  const prev = index > 0 ? flat[index - 1] : null;
  const next = index >= 0 && index < flat.length - 1 ? flat[index + 1] : null;
  const href = (id: string) => `/student/learning/${courseId}/lessons/${id}`;

  const error = course.error ?? lesson.error;
  const l = lesson.data;
  const done = l?.completed ?? false;
  // images embedded in the text are shown there, not repeated in the materials list
  const embedded = React.useMemo(() => embeddedImageIds(l?.bodyMarkdown ?? ""), [l?.bodyMarkdown]);
  const resources = [...(l?.resources ?? [])]
    .filter((r) => r.isPrimary || r.kind !== "file" || !r.fileId || !embedded.has(r.fileId.toLowerCase()))
    .sort((a, b) => Number(b.isPrimary) - Number(a.isPrimary));
  const imageSource = React.useCallback(
    async (fileId: string) =>
      (await api.post<FileAccess>(`/learn/files/${fileId}/access`, { purpose: "view" })).data.url,
    [],
  );

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <Button asChild variant="ghost" size="sm" className="-ml-2">
          <Link to="/student/learning"><ArrowLeft /> My Learning</Link>
        </Button>
        <div className="flex items-center gap-2">
          <Button asChild variant="ghost" size="sm">
            <Link to={`/student/learning/${courseId}`}>Course overview</Link>
          </Button>
          <Button variant="outline" size="sm" className="lg:hidden" aria-expanded={showTree} onClick={() => setShowTree((o) => !o)}>
            <ListTree /> Curriculum
          </Button>
        </div>
      </div>

      {error ? (
        <ErrorState error={error} onRetry={() => { void course.refetch(); void lesson.refetch(); }} />
      ) : (
        <div className="grid gap-6 lg:grid-cols-[20rem_1fr]">
          <aside
            aria-label="Course navigation"
            className={`${showTree ? "block" : "hidden"} h-fit rounded-lg border border-border bg-card p-3 lg:sticky lg:top-4 lg:block lg:max-h-[calc(100vh-2rem)] lg:overflow-y-auto`}
          >
            {course.isLoading || !course.data ? (
              <Skeleton className="h-48 w-full" />
            ) : (
              <>
                <p className="px-2 text-sm font-semibold">{course.data.title}</p>
                <div className="space-y-1 px-2 pb-3 pt-2">
                  <ProgressBar percent={course.data.progressPercent} />
                  <p className="text-xs text-muted-foreground">
                    {course.data.completedLessons}/{course.data.totalLessons} complete · {course.data.progressPercent}%
                  </p>
                </div>
                <CurriculumTree courseId={courseId} modules={modules} current={lessonId} onNavigate={() => setShowTree(false)} compact />
              </>
            )}
          </aside>

          <article className="min-w-0 space-y-5" aria-live="polite">
            {lesson.isLoading || !l ? (
              <div className="space-y-3" aria-busy>
                <Skeleton className="h-8 w-2/3" />
                <Skeleton className="h-64 w-full" />
              </div>
            ) : (
              <>
                <header className="space-y-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge variant="primary">{LESSON_TYPE_LABEL[l.lessonType]}</Badge>
                    {formatMinutes(l.durationMinutes) && <Badge variant="outline">{formatMinutes(l.durationMinutes)}</Badge>}
                    {!l.isRequired && <Badge variant="neutral">Optional</Badge>}
                    {done && <Badge variant="success">Completed</Badge>}
                  </div>
                  <h1 className="text-2xl font-semibold tracking-tight">{l.title}</h1>
                </header>

                {resources.length > 0 && (
                  <section className="space-y-3" aria-label="Lesson materials">
                    {resources.map((r) => (
                      <LearnerResource key={r.id ?? `${r.fileId ?? r.url}`} courseId={courseId} resource={r} />
                    ))}
                  </section>
                )}

                {l.bodyMarkdown.trim() && (
                  <section className="rounded-lg border border-border bg-card p-5">
                    <MarkdownView source={l.bodyMarkdown} imageSource={imageSource} />
                  </section>
                )}

                <footer className="flex flex-wrap items-center justify-between gap-3 border-t border-border pt-4">
                  <Button
                    variant={done ? "outline" : "default"} loading={toggle.isPending}
                    onClick={() => toggle.mutate(!done)}
                  >
                    {done ? <><RotateCcw /> Mark as not complete</> : <><Check /> Mark as complete</>}
                  </Button>
                  <div className="flex gap-2">
                    {prev ? (
                      <Button asChild variant="outline"><Link to={href(prev.id)}><ArrowLeft /> Previous</Link></Button>
                    ) : (
                      <Button variant="outline" disabled><ArrowLeft /> Previous</Button>
                    )}
                    {next ? (
                      <Button asChild variant="outline"><Link to={href(next.id)}>Next <ArrowRight /></Link></Button>
                    ) : (
                      <Button variant="outline" disabled>Next <ArrowRight /></Button>
                    )}
                  </div>
                </footer>
              </>
            )}
          </article>
        </div>
      )}
    </div>
  );
}
