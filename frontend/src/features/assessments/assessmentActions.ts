import type { AssessmentStatus } from "./types";

/** Lifecycle actions a faculty member can run on an assessment, shared by the list menu and the editor. */
export type AssessmentAction = "publish" | "unpublish" | "close" | "archive" | "delete";

export interface ActionTarget {
  status: AssessmentStatus;
  /** Attempts any student has started. Results are never destroyed, so attempts block unpublish and delete. */
  attemptCount?: number;
}

/** Why an action is not available right now (null = it is). */
export function blockedReason(what: AssessmentAction, t: ActionTarget): string | null {
  const attempts = t.attemptCount ?? 0;
  switch (what) {
    case "publish":
      return t.status === "draft" ? null : "Only a draft can be published.";
    case "unpublish":
      if (t.status !== "published") return "Only a published assessment can be unpublished.";
      return attempts ? "Students have already started it, so the questions can no longer change." : null;
    case "close":
      return t.status === "published" ? null : "Only a published assessment can be closed.";
    case "archive":
      return t.status === "draft" || t.status === "closed" ? null : "Close it first, then archive it.";
    case "delete":
      return attempts ? "Students have attempted it. Close it, then archive it; their results are kept." : null;
  }
}

export const ACTION_LABEL: Record<AssessmentAction, string> = {
  publish: "Publish", unpublish: "Unpublish to edit", close: "Close", archive: "Archive", delete: "Delete",
};

export const ACTION_TITLE: Record<AssessmentAction, string> = {
  publish: "Publish this assessment?",
  unpublish: "Unpublish this assessment?",
  close: "Close this assessment?",
  archive: "Archive this assessment?",
  delete: "Delete this assessment?",
};

export function actionDescription(what: AssessmentAction, status: AssessmentStatus): string {
  switch (what) {
    case "publish":
      return "The questions and their current versions are frozen. Duration, marking, shuffling, calculator and proctoring become locked. Students in the audience can then start it during its schedule window.";
    case "unpublish":
      return "It goes back to draft and students can no longer see or start it. You can then change the questions and every setting, and publish again. Allowed only because nobody has started it yet.";
    case "close":
      return "No new attempts can start. This cannot be undone.";
    case "archive":
      return "It disappears from the default list. You can still find it with the Archived filter.";
    case "delete":
      return status === "draft"
        ? "The draft and its question list are removed. Your question banks are not affected."
        : "The assessment, its questions list and its audience are removed for good. Nobody has attempted it, so no student results are lost. Your question banks are not affected.";
  }
}

export const ACTION_DONE: Record<AssessmentAction, string> = {
  publish: "Published", unpublish: "Back to draft: you can edit it now", close: "Closed", archive: "Archived", delete: "Deleted",
};
