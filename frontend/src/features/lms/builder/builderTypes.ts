export type LessonType = "text" | "document" | "video" | "link";
export type LessonState = "draft" | "published" | "published_with_draft" | "hidden";

export const LESSON_TYPE_LABEL: Record<LessonType, string> = {
  text: "Text",
  document: "Document",
  video: "Video",
  link: "External link",
};

export interface OutlineLesson {
  id: string;
  title: string;
  lessonType: LessonType;
  position: number;
  isPublished: boolean;
  isRequired: boolean;
  hasDraft: boolean;
  hasPublished: boolean;
  state: LessonState;
  version: number;
}

export interface OutlineSection {
  id: string;
  title: string;
  position: number;
  isPublished: boolean;
  version: number;
  lessons: OutlineLesson[];
}

export interface OutlineModule {
  id: string;
  title: string;
  position: number;
  isPublished: boolean;
  version: number;
  lessons: OutlineLesson[]; // loose lessons, listed before the sections
  sections: OutlineSection[];
}

export interface Outline {
  courseId: string;
  courseTitle: string;
  courseCode: string;
  courseStatus: "draft" | "published" | "archived";
  modules: OutlineModule[];
}

export interface Resource {
  id?: string;
  kind: "file" | "link";
  url?: string | null;
  fileId?: string | null;
  title: string;
  isPrimary: boolean;
  isDownloadable: boolean;
  position?: number;
  // kind = file (filled by the API)
  fileName?: string | null;
  fileCategory?: "document" | "video" | "image" | "other" | null;
  fileContentType?: string | null;
  fileSizeBytes?: number | null;
  fileStatus?: string | null;
}

export interface CourseFile {
  id: string;
  courseId: string;
  filename: string;
  extension: string;
  category: "document" | "video" | "image" | "other";
  contentType: string;
  status: "pending" | "ready" | "deleted";
  declaredSizeBytes: number;
  sizeBytes?: number | null;
  partSizeBytes: number;
  partCount: number;
  receivedParts: number[];
  inUse: boolean;
  inline: boolean;
  createdAt: string;
}

export interface FileAccess {
  url: string;
  expiresAt: string;
  purpose: "view" | "download" | "preview";
  inline: boolean;
  contentType: string;
  filename: string;
  sizeBytes?: number | null;
}

export function formatBytes(n?: number | null): string {
  if (!n) return "";
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(0)} KB`;
  if (n < 1024 * 1024 * 1024) return `${(n / 1024 / 1024).toFixed(1)} MB`;
  return `${(n / 1024 / 1024 / 1024).toFixed(2)} GB`;
}

/** Mirrors the server allow-list (the server stays authoritative). */
export const FILE_ACCEPT = ".pdf,.doc,.docx,.ppt,.pptx,.xls,.xlsx,.txt,.csv,.png,.jpg,.jpeg,.gif,.webp,.mp4,.webm";
export const DOCUMENT_ACCEPT = ".pdf,.doc,.docx,.ppt,.pptx,.xls,.xlsx";
export const VIDEO_ACCEPT = ".mp4,.webm";

export interface RevisionSummary {
  id: string;
  revisionNumber: number;
  state: "draft" | "published" | "superseded";
  title: string;
  lessonType: LessonType;
  changeNote?: string | null;
  restoredFromRevisionId?: string | null;
  createdByName?: string | null;
  createdAt: string;
  publishedAt?: string | null;
  publishedByName?: string | null;
  version: number;
}

export interface Revision extends RevisionSummary {
  bodyMarkdown: string;
  durationMinutes?: number | null;
  resources: Resource[];
}

export interface LessonDetail {
  id: string;
  courseId: string;
  moduleId: string;
  sectionId?: string | null;
  position: number;
  isPublished: boolean;
  isRequired: boolean;
  hasDraft: boolean;
  hasPublished: boolean;
  state: LessonState;
  version: number;
  draft?: Revision | null;
  published?: Revision | null;
}

export interface Impact {
  canDelete: boolean;
  requiresPublishPermission: boolean;
  moduleCount: number;
  sectionCount: number;
  lessonCount: number;
  publishedLessonCount: number;
  blockers: string[];
  warnings: string[];
}

export interface OrderPayload {
  modules: { id: string; lessonIds: string[]; sections: { id: string; lessonIds: string[] }[] }[];
}

export const STATE_LABEL: Record<LessonState, string> = {
  draft: "Draft",
  published: "Published",
  published_with_draft: "Published · unpublished changes",
  hidden: "Hidden",
};

export function outlineToOrder(outline: Outline): OrderPayload {
  return {
    modules: outline.modules.map((m) => ({
      id: m.id,
      lessonIds: m.lessons.map((l) => l.id),
      sections: m.sections.map((s) => ({ id: s.id, lessonIds: s.lessons.map((l) => l.id) })),
    })),
  };
}

/** Move the item at `index` by `delta` inside `list`; returns null when it cannot move. */
export function moved<T>(list: T[], index: number, delta: -1 | 1): T[] | null {
  const to = index + delta;
  if (to < 0 || to >= list.length) return null;
  const next = [...list];
  [next[index], next[to]] = [next[to], next[index]];
  return next;
}
