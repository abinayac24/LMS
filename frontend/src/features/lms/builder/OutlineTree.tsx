import {
  ArrowDown, ArrowUp, Eye, EyeOff, FileText, Link2, MoreHorizontal, MoveRight, Pencil, Plus, Trash2, Video,
} from "lucide-react";
import * as React from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator, DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import {
  LESSON_TYPE_LABEL, STATE_LABEL, type LessonState, type LessonType, type Outline, type OutlineLesson,
  type OutlineModule, type OutlineSection,
} from "@/features/lms/builder/builderTypes";
import { cn } from "@/lib/utils";

export interface OutlineActions {
  canEdit: boolean;
  canPublish: boolean;
  selectedLessonId: string | null;
  onSelectLesson: (id: string) => void;
  onAddModule: () => void;
  onAddSection: (m: OutlineModule) => void;
  onAddLesson: (m: OutlineModule, s: OutlineSection | null) => void;
  onEditModule: (m: OutlineModule) => void;
  onEditSection: (s: OutlineSection) => void;
  onDeleteModule: (m: OutlineModule) => void;
  onDeleteSection: (s: OutlineSection) => void;
  onDeleteLesson: (l: OutlineLesson) => void;
  onTogglePublishModule: (m: OutlineModule) => void;
  onTogglePublishSection: (s: OutlineSection) => void;
  onTogglePublishLesson: (l: OutlineLesson) => void;
  onMoveModule: (index: number, delta: -1 | 1) => void;
  onMoveSection: (m: OutlineModule, index: number, delta: -1 | 1) => void;
  onMoveLesson: (m: OutlineModule, s: OutlineSection | null, index: number, delta: -1 | 1) => void;
  onMoveLessonTo: (l: OutlineLesson, m: OutlineModule, s: OutlineSection | null) => void;
}

const TYPE_ICON: Record<LessonType, React.ReactNode> = {
  text: <FileText />,
  document: <FileText />,
  video: <Video />,
  link: <Link2 />,
};

const STATE_VARIANT: Record<LessonState, "neutral" | "success" | "warning" | "info"> = {
  draft: "neutral",
  published: "success",
  published_with_draft: "warning",
  hidden: "info",
};

function Arrows({
  index, count, label, onMove, disabled,
}: { index: number; count: number; label: string; onMove: (d: -1 | 1) => void; disabled?: boolean }) {
  return (
    <span className="flex">
      <Button
        variant="ghost" size="icon" className="size-7" aria-label={`Move ${label} up`}
        disabled={disabled || index === 0} onClick={() => onMove(-1)}
      >
        <ArrowUp />
      </Button>
      <Button
        variant="ghost" size="icon" className="size-7" aria-label={`Move ${label} down`}
        disabled={disabled || index === count - 1} onClick={() => onMove(1)}
      >
        <ArrowDown />
      </Button>
    </span>
  );
}

function PublishBadge({ published }: { published: boolean }) {
  return <Badge variant={published ? "success" : "neutral"}>{published ? "Published" : "Hidden"}</Badge>;
}

function LessonRow({
  lesson, index, count, module, section, a, dirty,
}: {
  lesson: OutlineLesson; index: number; count: number; module: OutlineModule; section: OutlineSection | null;
  a: OutlineActions; dirty: boolean;
}) {
  const selected = a.selectedLessonId === lesson.id;
  return (
    <li
      className={cn(
        "group flex items-center gap-1 rounded-md border border-transparent pr-1",
        selected ? "border-primary bg-accent" : "hover:bg-accent/50",
      )}
    >
      <button
        type="button"
        onClick={() => a.onSelectLesson(lesson.id)}
        aria-current={selected ? "true" : undefined}
        className="flex min-w-0 flex-1 items-center gap-2 px-2 py-1.5 text-left text-sm"
      >
        <span className="text-muted-foreground [&_svg]:size-4" title={LESSON_TYPE_LABEL[lesson.lessonType]}>
          {TYPE_ICON[lesson.lessonType]}
        </span>
        <span className="min-w-0 flex-1 truncate">{lesson.title || "Untitled lesson"}</span>
        {selected && dirty && <span className="size-2 rounded-full bg-warning" title="Unsaved changes" aria-label="Unsaved changes" />}
        <Badge variant={STATE_VARIANT[lesson.state]} className="hidden shrink-0 xl:inline-flex">
          {STATE_LABEL[lesson.state]}
        </Badge>
      </button>
      {a.canEdit && (
        <>
          <Arrows
            index={index} count={count} label={`lesson ${lesson.title}`}
            onMove={(d) => a.onMoveLesson(module, section, index, d)}
          />
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button variant="ghost" size="icon" className="size-7" aria-label={`Actions for lesson ${lesson.title}`}>
                <MoreHorizontal />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end">
              <DropdownMenuItem onSelect={() => a.onSelectLesson(lesson.id)}>
                <Pencil className="mr-2 size-4" /> Open editor
              </DropdownMenuItem>
              <DropdownMenuItem onSelect={() => a.onMoveLessonTo(lesson, module, section)}>
                <MoveRight className="mr-2 size-4" /> Move to…
              </DropdownMenuItem>
              {a.canPublish && lesson.hasPublished && (
                <DropdownMenuItem onSelect={() => a.onTogglePublishLesson(lesson)}>
                  {lesson.isPublished ? <EyeOff className="mr-2 size-4" /> : <Eye className="mr-2 size-4" />}
                  {lesson.isPublished ? "Hide from learners" : "Show to learners"}
                </DropdownMenuItem>
              )}
              <DropdownMenuSeparator />
              <DropdownMenuItem destructive onSelect={() => a.onDeleteLesson(lesson)}>
                <Trash2 className="mr-2 size-4" /> Delete lesson
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </>
      )}
    </li>
  );
}

function ContainerMenu({
  label, published, canPublish, onAddLesson, onAddSection, onEdit, onDelete, onTogglePublish,
}: {
  label: string; published: boolean; canPublish: boolean; onAddLesson: () => void; onAddSection?: () => void;
  onEdit: () => void; onDelete: () => void; onTogglePublish: () => void;
}) {
  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button variant="ghost" size="icon" className="size-7" aria-label={`Actions for ${label}`}>
          <MoreHorizontal />
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end">
        <DropdownMenuItem onSelect={onAddLesson}>
          <Plus className="mr-2 size-4" /> Add lesson
        </DropdownMenuItem>
        {onAddSection && (
          <DropdownMenuItem onSelect={onAddSection}>
            <Plus className="mr-2 size-4" /> Add section
          </DropdownMenuItem>
        )}
        <DropdownMenuItem onSelect={onEdit}>
          <Pencil className="mr-2 size-4" /> Edit details
        </DropdownMenuItem>
        {canPublish && (
          <DropdownMenuItem onSelect={onTogglePublish}>
            {published ? <EyeOff className="mr-2 size-4" /> : <Eye className="mr-2 size-4" />}
            {published ? "Hide from learners" : "Publish to learners"}
          </DropdownMenuItem>
        )}
        <DropdownMenuSeparator />
        <DropdownMenuItem destructive onSelect={onDelete}>
          <Trash2 className="mr-2 size-4" /> Delete
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}

export function OutlineTree({
  outline, actions, dirtyLessonId,
}: { outline: Outline; actions: OutlineActions; dirtyLessonId: string | null }) {
  const a = actions;
  return (
    <nav aria-label="Course outline" className="space-y-3">
      <div className="flex items-center justify-between gap-2">
        <h2 className="text-sm font-semibold">Course content</h2>
        {a.canEdit && (
          <Button size="sm" variant="outline" onClick={a.onAddModule}>
            <Plus /> Module
          </Button>
        )}
      </div>
      {outline.modules.length === 0 && (
        <p className="rounded-md border border-dashed border-border p-4 text-sm text-muted-foreground">
          No modules yet.{a.canEdit ? " Add a module to start building the course." : ""}
        </p>
      )}
      <ol className="space-y-3">
        {outline.modules.map((m, mi) => (
          <li key={m.id} className="rounded-lg border border-border bg-card">
            <div className="flex items-center gap-1 border-b border-border px-2 py-1.5">
              <span className="min-w-0 flex-1 truncate text-sm font-semibold" title={m.title}>
                {m.title}
              </span>
              <PublishBadge published={m.isPublished} />
              {a.canEdit && (
                <>
                  <Arrows
                    index={mi} count={outline.modules.length} label={`module ${m.title}`}
                    onMove={(d) => a.onMoveModule(mi, d)}
                  />
                  <ContainerMenu
                    label={`module ${m.title}`}
                    published={m.isPublished}
                    canPublish={a.canPublish}
                    onAddLesson={() => a.onAddLesson(m, null)}
                    onAddSection={() => a.onAddSection(m)}
                    onEdit={() => a.onEditModule(m)}
                    onDelete={() => a.onDeleteModule(m)}
                    onTogglePublish={() => a.onTogglePublishModule(m)}
                  />
                </>
              )}
            </div>
            <div className="space-y-2 p-2">
              {m.lessons.length === 0 && m.sections.length === 0 && (
                <p className="px-2 py-1 text-xs text-muted-foreground">This module is empty.</p>
              )}
              {m.lessons.length > 0 && (
                <ul className="space-y-0.5">
                  {m.lessons.map((l, li) => (
                    <LessonRow
                      key={l.id} lesson={l} index={li} count={m.lessons.length} module={m} section={null}
                      a={a} dirty={dirtyLessonId === l.id}
                    />
                  ))}
                </ul>
              )}
              {m.sections.map((s, si) => (
                <div key={s.id} className="rounded-md border border-border/70">
                  <div className="flex items-center gap-1 bg-muted/40 px-2 py-1">
                    <span className="min-w-0 flex-1 truncate text-xs font-semibold uppercase tracking-wide text-muted-foreground" title={s.title}>
                      {s.title}
                    </span>
                    <PublishBadge published={s.isPublished} />
                    {a.canEdit && (
                      <>
                        <Arrows
                          index={si} count={m.sections.length} label={`section ${s.title}`}
                          onMove={(d) => a.onMoveSection(m, si, d)}
                        />
                        <ContainerMenu
                          label={`section ${s.title}`}
                          published={s.isPublished}
                          canPublish={a.canPublish}
                          onAddLesson={() => a.onAddLesson(m, s)}
                          onEdit={() => a.onEditSection(s)}
                          onDelete={() => a.onDeleteSection(s)}
                          onTogglePublish={() => a.onTogglePublishSection(s)}
                        />
                      </>
                    )}
                  </div>
                  <ul className="space-y-0.5 p-1">
                    {s.lessons.length === 0 && (
                      <li className="px-2 py-1 text-xs text-muted-foreground">No lessons in this section.</li>
                    )}
                    {s.lessons.map((l, li) => (
                      <LessonRow
                        key={l.id} lesson={l} index={li} count={s.lessons.length} module={m} section={s}
                        a={a} dirty={dirtyLessonId === l.id}
                      />
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          </li>
        ))}
      </ol>
    </nav>
  );
}
