import { Download, ExternalLink, Eye, FileText, Film, Play } from "lucide-react";
import * as React from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { formatBytes, type FileAccess, type Resource } from "@/features/lms/builder/builderTypes";
import { PdfViewer } from "@/features/lms/builder/PdfViewer";
import { api, errorMessage } from "@/lib/api";

/**
 * Staff view of an uploaded file inside the lesson preview. Bytes are never fetched with the bearer
 * token: the API hands out a short-lived signed URL (re-authorised on every request) that media
 * elements and links can use. Learners get the same mechanism through their own endpoint.
 */
export function FileResourceView({
  courseId, resource, getAccess, autoOpen, canDownload = true,
}: {
  courseId: string;
  resource: Resource;
  /** Issues a signed URL; defaults to the staff endpoint. Learner screens pass `/learn/files/{id}/access`. */
  getAccess?: (purpose: "view" | "download" | "preview") => Promise<FileAccess>;
  /** Learner view: show the document / video / image straight away instead of behind a button. */
  autoOpen?: boolean;
  /** Hide the Download button (learners only get it for files marked downloadable). */
  canDownload?: boolean;
}) {
  const [video, setVideo] = React.useState<FileAccess | null>(null);
  const [image, setImage] = React.useState<FileAccess | null>(null);
  const [busy, setBusy] = React.useState(false);
  const [pdfOpen, setPdfOpen] = React.useState(false);
  const retried = React.useRef(false);
  const fileId = resource.fileId!;

  const access = async (purpose: "view" | "download" | "preview") =>
    getAccess ? getAccess(purpose) : (await api.post<FileAccess>(`/courses/${courseId}/files/${fileId}/access`, { purpose })).data;

  const open = async (purpose: "view" | "download" | "preview") => {
    setBusy(true);
    try {
      const a = await access(purpose);
      const link = document.createElement("a");
      link.href = a.url;
      if (purpose === "view") {
        link.target = "_blank";
        link.rel = "noopener noreferrer";
      }
      document.body.appendChild(link);
      link.click();
      link.remove();
    } catch (e) {
      toast.error(errorMessage(e));
    } finally {
      setBusy(false);
    }
  };

  const loadMedia = async (kind: "video" | "image") => {
    setBusy(true);
    try {
      const a = await access("view");
      retried.current = false;
      if (kind === "video") setVideo(a);
      else setImage(a);
    } catch (e) {
      toast.error(errorMessage(e));
    } finally {
      setBusy(false);
    }
  };

  const category = resource.fileCategory;
  const Icon = category === "video" ? Film : FileText;
  const ext = (resource.fileName ?? "").split(".").pop()?.toLowerCase() ?? "";
  const isPdf = resource.fileContentType === "application/pdf";
  // Office/text files are converted to PDF by the server and shown in the same viewer
  const converted = ["doc", "docx", "ppt", "pptx", "xls", "xlsx", "txt", "csv"].includes(ext);
  React.useEffect(() => {
    if (!autoOpen) return;
    if (isPdf || converted) setPdfOpen(true);
    else if (category === "video") void loadMedia("video");
    else if (category === "image") void loadMedia("image");
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [autoOpen, fileId]);
  const noPreview = category !== "video" && category !== "image" && !isPdf && !converted;

  return (
    <div className="space-y-3 rounded-md border border-border p-3">
      <div className="flex flex-wrap items-center gap-2 text-sm">
        <Icon className="size-4 text-muted-foreground" aria-hidden />
        <span className="font-medium">{resource.title || resource.fileName}</span>
        <span className="text-xs text-muted-foreground">
          {resource.fileName} · {formatBytes(resource.fileSizeBytes)}
        </span>
      </div>

      {category === "video" && !video && (
        <Button type="button" size="sm" variant="outline" loading={busy} onClick={() => void loadMedia("video")}>
          <Play /> Play video
        </Button>
      )}
      {category === "video" && video && (
        <video
          key={video.url}
          controls
          preload="metadata"
          className="max-h-96 w-full rounded-md bg-black"
          src={video.url}
          onError={() => {
            // the signed URL is short-lived: ask for a fresh one once (e.g. after a long pause)
            if (retried.current) return;
            retried.current = true;
            void loadMedia("video");
          }}
        >
          Your browser cannot play this video.
        </video>
      )}

      {category === "image" && !image && (
        <Button type="button" size="sm" variant="outline" loading={busy} onClick={() => void loadMedia("image")}>
          Show image
        </Button>
      )}
      {category === "image" && image && <img src={image.url} alt={resource.title} className="max-h-96 rounded-md" />}

      {(isPdf || converted) && pdfOpen && (
        <PdfViewer
          title={resource.title || resource.fileName || "Document"}
          getUrl={async () => (await access(isPdf ? "view" : "preview")).url}
        />
      )}
      {noPreview && (
        <p className="text-sm text-muted-foreground">
          A preview is not available for this file type. Use Download to open it.
        </p>
      )}

      <div className="flex flex-wrap gap-2">
        {(isPdf || converted) && (
          <Button type="button" size="sm" variant="outline" onClick={() => setPdfOpen((o) => !o)}>
            <Eye /> {pdfOpen ? "Hide preview" : "Preview"}
          </Button>
        )}
        {(isPdf || converted) && (
          <Button type="button" size="sm" variant="outline" disabled={busy} onClick={() => void open(isPdf ? "view" : "preview")}>
            <ExternalLink /> Open in new tab
          </Button>
        )}
        {canDownload && (
          <Button type="button" size="sm" variant="outline" disabled={busy} onClick={() => void open("download")}>
            <Download /> Download
          </Button>
        )}
      </div>
    </div>
  );
}
