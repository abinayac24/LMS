import { Loader2, Upload, X } from "lucide-react";
import * as React from "react";
import { Button } from "@/components/ui/button";
import { formatBytes, type CourseFile } from "@/features/lms/builder/builderTypes";
import { api, ApiError, errorMessage, putBinary } from "@/lib/api";

type Phase = "idle" | "uploading" | "finishing" | "failed";

const MAX_PART_RETRIES = 3;

/**
 * Chunked upload to the course's file store: declare -> parts (each small request, retried on
 * network errors, resumable after a failure) -> complete. Shows progress, can be cancelled (the
 * unfinished upload is removed) and surfaces the server's validation errors (type, size, content).
 */
export function FileUploader({
  courseId, accept, label, disabled, onUploaded,
}: {
  courseId: string;
  accept: string;
  label: string;
  disabled?: boolean;
  onUploaded: (file: CourseFile) => void;
}) {
  const input = React.useRef<HTMLInputElement>(null);
  const [phase, setPhase] = React.useState<Phase>("idle");
  const [progress, setProgress] = React.useState(0);
  const [error, setError] = React.useState<string | null>(null);
  const [name, setName] = React.useState("");
  const abort = React.useRef<AbortController | null>(null);
  const pending = React.useRef<{ file: File; declared: CourseFile } | null>(null);
  const base = `/courses/${courseId}/files`;

  const run = async (file: File, declared: CourseFile) => {
    pending.current = { file, declared };
    setPhase("uploading");
    setError(null);
    const controller = new AbortController();
    abort.current = controller;
    try {
      // resume: ask the server which parts it already has
      const state = (await api.get<CourseFile>(`${base}/${declared.id}`)).data;
      const have = new Set(state.receivedParts);
      const size = declared.partSizeBytes;
      for (let n = 1; n <= declared.partCount; n++) {
        if (have.has(n)) {
          setProgress(Math.round((n / declared.partCount) * 100));
          continue;
        }
        const blob = file.slice((n - 1) * size, Math.min(n * size, file.size));
        for (let attempt = 1; ; attempt++) {
          try {
            await putBinary(`${base}/${declared.id}/parts/${n}`, blob, { signal: controller.signal });
            break;
          } catch (e) {
            if (controller.signal.aborted) throw e;
            // validation / authorization errors will not get better by retrying; network errors might
            if (e instanceof ApiError || attempt >= MAX_PART_RETRIES) throw e;
            await new Promise((r) => setTimeout(r, 500 * attempt));
          }
        }
        setProgress(Math.round((n / declared.partCount) * 100));
      }
      setPhase("finishing");
      const done = (await api.post<CourseFile>(`${base}/${declared.id}/complete`)).data;
      pending.current = null;
      setPhase("idle");
      setProgress(0);
      onUploaded(done);
    } catch (e) {
      if (controller.signal.aborted) return;
      setPhase("failed");
      setError(e instanceof ApiError ? e.message : `${errorMessage(e)} - check your connection and retry.`);
      // a server-side refusal (type, size, content) ends this upload; a network problem can be resumed
      if (e instanceof ApiError && e.status !== 401 && e.status !== 429 && e.status < 500) pending.current = null;
    }
  };

  const start = async (file: File) => {
    setName(file.name);
    setError(null);
    setProgress(0);
    try {
      setPhase("uploading");
      const declared = (await api.post<CourseFile>(base, { filename: file.name, sizeBytes: file.size })).data;
      await run(file, declared);
    } catch (e) {
      setPhase("failed");
      setError(errorMessage(e));
    }
  };

  const cancel = async () => {
    abort.current?.abort();
    const current = pending.current;
    pending.current = null;
    setPhase("idle");
    setProgress(0);
    setError(null);
    if (current) {
      try {
        await api.del(`${base}/${current.declared.id}`);
      } catch {
        /* the server removes abandoned uploads on its own after a day */
      }
    }
  };

  const busy = phase === "uploading" || phase === "finishing";

  return (
    <div className="space-y-2">
      <input
        ref={input}
        type="file"
        accept={accept}
        className="sr-only"
        aria-label={label}
        tabIndex={-1}
        onChange={(e) => {
          const file = e.target.files?.[0];
          e.target.value = "";
          if (file) void start(file);
        }}
      />
      {!busy && (
        <Button type="button" variant="outline" size="sm" disabled={disabled} onClick={() => input.current?.click()}>
          <Upload /> {label}
        </Button>
      )}
      {busy && (
        <div className="space-y-1.5 rounded-md border border-border p-3" role="status" aria-live="polite">
          <div className="flex items-center justify-between gap-2 text-sm">
            <span className="flex min-w-0 items-center gap-2">
              <Loader2 className="size-4 animate-spin" aria-hidden />
              <span className="truncate">{phase === "finishing" ? "Checking " : "Uploading "}{name}</span>
            </span>
            <Button type="button" variant="ghost" size="sm" onClick={() => void cancel()}>
              <X /> Cancel
            </Button>
          </div>
          <div className="h-2 overflow-hidden rounded-full bg-muted" aria-hidden>
            <div className="h-full bg-primary transition-all" style={{ width: `${progress}%` }} />
          </div>
          <p className="text-xs text-muted-foreground">
            {progress}%{pending.current ? ` of ${formatBytes(pending.current.file.size)}` : ""}
          </p>
        </div>
      )}
      {phase === "failed" && error && (
        <div role="alert" className="flex flex-wrap items-center gap-2 rounded-md border border-danger/30 bg-danger-subtle px-3 py-2 text-sm text-danger-text">
          <span className="min-w-0 flex-1">{name ? `${name}: ` : ""}{error}</span>
          {pending.current && (
            <Button type="button" size="sm" variant="outline" onClick={() => void run(pending.current!.file, pending.current!.declared)}>
              Retry
            </Button>
          )}
          <Button type="button" size="sm" variant="ghost" onClick={() => void cancel()}>Dismiss</Button>
        </div>
      )}
    </div>
  );
}
