// Loading, empty and error states shared by every page and table (spec 12: every view has all
// three). The error state shows the request id so a support conversation can find the log line.
import { Inbox, RefreshCw, TriangleAlert } from "lucide-react";
import type { ReactNode } from "react";

import { ApiError } from "@/api/client";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/primitives";

export function LoadingState({ label = "Loading…", rows = 3 }: { label?: string; rows?: number }) {
  return (
    <div role="status" aria-live="polite" className="space-y-2">
      <span className="sr-only">{label}</span>
      {Array.from({ length: rows }, (_, index) => (
        <Skeleton key={index} className="h-8 w-full" />
      ))}
    </div>
  );
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description?: string;
  action?: ReactNode;
}) {
  return (
    <div className="flex flex-col items-center gap-2 px-4 py-10 text-center">
      <Inbox className="size-8 text-muted-foreground" aria-hidden="true" />
      <p className="font-medium">{title}</p>
      {description ? <p className="max-w-md text-sm text-muted-foreground">{description}</p> : null}
      {action}
    </div>
  );
}

// A safe sentence for an error. `byCode` maps specific server error codes to a page's own wording;
// the server's raw message is never shown for server errors.
export function describeError(error: unknown, byCode: Record<string, string> = {}): string {
  if (error instanceof ApiError) {
    const specific = byCode[error.code];
    if (specific) {
      return specific;
    }
    if (error.code === "NETWORK_ERROR") {
      return "The server could not be reached. Check your connection and try again.";
    }
    if (error.status === 403) {
      return "You do not have permission to see this.";
    }
    if (error.status === 404) {
      return "This item no longer exists.";
    }
    if (error.status === 429) {
      return "Too many requests. Wait a moment and try again.";
    }
    if (error.status >= 500) {
      return "The server had a problem. Try again in a moment.";
    }
    return error.message;
  }
  return "Something went wrong. Please try again.";
}

export function ErrorState({ error, onRetry }: { error: unknown; onRetry?: () => void }) {
  const requestId = error instanceof ApiError ? error.requestId : null;
  return (
    <div role="alert" className="flex flex-col items-center gap-2 px-4 py-10 text-center">
      <TriangleAlert className="size-8 text-danger" aria-hidden="true" />
      <p className="font-medium">Could not load this</p>
      <p className="max-w-md text-sm text-muted-foreground">{describeError(error)}</p>
      {requestId ? <p className="text-xs text-muted-foreground">Request ID: {requestId}</p> : null}
      {onRetry ? (
        <Button variant="outline" size="sm" onClick={onRetry}>
          <RefreshCw className="size-4" aria-hidden="true" />
          Try again
        </Button>
      ) : null}
    </div>
  );
}
