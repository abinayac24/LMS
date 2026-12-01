import { ChevronLeft, ChevronRight, Loader2, ZoomIn, ZoomOut } from "lucide-react";
import type { PDFDocumentProxy, RenderTask } from "pdfjs-dist";
import * as React from "react";
import { Button } from "@/components/ui/button";
import { ApiError, getDevTenantSlug } from "@/lib/api";

type Pdfjs = typeof import("pdfjs-dist");

let pdfjsPromise: Promise<Pdfjs> | null = null;
/** Loaded on first use only, so the library and its worker never weigh on the rest of the app. */
function loadPdfjs(): Promise<Pdfjs> {
  pdfjsPromise ??= (async () => {
    const lib = await import("pdfjs-dist");
    const worker = (await import("pdfjs-dist/build/pdf.worker.min.mjs?url")).default;
    lib.GlobalWorkerOptions.workerSrc = worker; // served from our own origin (CSP script-src 'self')
    return lib;
  })();
  return pdfjsPromise;
}

const ZOOMS = [0.5, 0.75, 1, 1.25, 1.5, 2, 3];

/**
 * In-app PDF reader (PDF.js): page navigation, zoom, scrolling. `getUrl` returns a freshly issued
 * signed file URL (the API re-authorises the request); the document is fetched once, whole, so the
 * short URL lifetime never interrupts reading. No bearer token or public URL is involved.
 */
export function PdfViewer({ getUrl, title }: { getUrl: () => Promise<string>; title: string }) {
  const canvas = React.useRef<HTMLCanvasElement>(null);
  const box = React.useRef<HTMLDivElement>(null);
  const [doc, setDoc] = React.useState<PDFDocumentProxy | null>(null);
  const [page, setPage] = React.useState(1);
  const [zoom, setZoom] = React.useState(1);
  const [error, setError] = React.useState<string | null>(null);
  const [rendering, setRendering] = React.useState(true);
  const getUrlRef = React.useRef(getUrl);
  getUrlRef.current = getUrl;

  React.useEffect(() => {
    let cancelled = false;
    let loaded: PDFDocumentProxy | null = null;
    (async () => {
      try {
        const [lib, url] = await Promise.all([loadPdfjs(), getUrlRef.current()]);
        const tenantSlug = getDevTenantSlug();
        const task = lib.getDocument({
          url,
          httpHeaders: tenantSlug ? { "X-Tenant-Slug": tenantSlug } : undefined,
          disableRange: true,
          disableStream: true,
          isEvalSupported: false,
        });
        loaded = await task.promise;
        if (cancelled) void loaded.destroy();
        else setDoc(loaded);
      } catch (e) {
        if (!cancelled) setError(e instanceof ApiError ? e.message : "This document could not be displayed.");
      }
    })();
    return () => {
      cancelled = true;
      void loaded?.destroy();
    };
  }, []);

  React.useEffect(() => {
    if (!doc || !canvas.current) return;
    let task: RenderTask | null = null;
    let stale = false;
    setRendering(true);
    (async () => {
      try {
        const p = await doc.getPage(page);
        const width = Math.max(240, (box.current?.clientWidth ?? 640) - 2);
        const base = width / p.getViewport({ scale: 1 }).width;
        const viewport = p.getViewport({ scale: base * zoom });
        const ratio = window.devicePixelRatio || 1;
        const el = canvas.current;
        if (!el || stale) return;
        el.width = Math.floor(viewport.width * ratio);
        el.height = Math.floor(viewport.height * ratio);
        el.style.width = `${Math.floor(viewport.width)}px`;
        el.style.height = `${Math.floor(viewport.height)}px`;
        const ctx = el.getContext("2d");
        if (!ctx) return;
        task = p.render({ canvasContext: ctx, viewport, transform: ratio !== 1 ? [ratio, 0, 0, ratio, 0, 0] : undefined });
        await task.promise;
        if (!stale) setRendering(false);
      } catch (e) {
        // a superseded render is cancelled on purpose; anything else is a real failure
        if (!stale && !(e instanceof Error && e.name === "RenderingCancelledException")) {
          setError("This page could not be displayed.");
        }
      }
    })();
    return () => {
      stale = true;
      task?.cancel();
    };
  }, [doc, page, zoom]);

  if (error) {
    return <p role="alert" className="rounded-md border border-danger/30 bg-danger-subtle px-3 py-2 text-sm text-danger-text">{error} Use Download to read it.</p>;
  }
  const pages = doc?.numPages ?? 0;
  const zi = ZOOMS.indexOf(zoom);

  return (
    <div className="space-y-2" aria-label={`PDF: ${title}`}>
      <div className="flex flex-wrap items-center gap-2 text-sm">
        <Button type="button" size="icon" variant="outline" aria-label="Previous page" disabled={!doc || page <= 1} onClick={() => setPage((p) => p - 1)}>
          <ChevronLeft />
        </Button>
        <label className="flex items-center gap-1">
          <span className="sr-only">Page</span>
          <input
            type="number" min={1} max={pages || 1} value={page} disabled={!doc}
            className="h-9 w-16 rounded-md border border-input bg-background px-2 text-center"
            onChange={(e) => {
              const n = Number(e.target.value);
              if (Number.isInteger(n) && n >= 1 && n <= pages) setPage(n);
            }}
          />
          <span className="text-muted-foreground">/ {pages || "–"}</span>
        </label>
        <Button type="button" size="icon" variant="outline" aria-label="Next page" disabled={!doc || page >= pages} onClick={() => setPage((p) => p + 1)}>
          <ChevronRight />
        </Button>
        <span className="mx-1 h-5 w-px bg-border" aria-hidden />
        <Button type="button" size="icon" variant="outline" aria-label="Zoom out" disabled={!doc || zi <= 0} onClick={() => setZoom(ZOOMS[Math.max(0, zi - 1)])}>
          <ZoomOut />
        </Button>
        <span className="w-12 text-center tabular-nums">{Math.round(zoom * 100)}%</span>
        <Button type="button" size="icon" variant="outline" aria-label="Zoom in" disabled={!doc || zi >= ZOOMS.length - 1} onClick={() => setZoom(ZOOMS[Math.min(ZOOMS.length - 1, zi + 1)])}>
          <ZoomIn />
        </Button>
        {(!doc || rendering) && <Loader2 className="size-4 animate-spin text-muted-foreground" aria-label="Loading" />}
      </div>
      <div ref={box} className="max-h-[70vh] overflow-auto rounded-md border border-border bg-muted p-1" tabIndex={0}>
        <canvas ref={canvas} className="mx-auto block bg-white" role="img" aria-label={`Page ${page} of ${title}`} />
      </div>
    </div>
  );
}
