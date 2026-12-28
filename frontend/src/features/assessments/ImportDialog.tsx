import { useMutation, useQuery } from "@tanstack/react-query";
import { Download, FileSpreadsheet, FileText, Upload } from "lucide-react";
import * as React from "react";
import { Link, useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { InlineError } from "@/components/app/States";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle,
} from "@/components/ui/dialog";
import { api, downloadFile, errorMessage, postBinary } from "@/lib/api";
import type { ImportBatch } from "./types";

const MAX_MB = 10;

async function saveTemplate(format: "csv" | "xlsx") {
  const { blob, filename } = await downloadFile("/question-imports/template", { format });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename.replace(/\.[^.]+$/, "") + "." + format;
  a.click();
  URL.revokeObjectURL(url);
}

/** Upload a PDF / CSV / Excel file into a bank. The extracted questions open on the review page. */
export function ImportDialog({
  open, bankId, bankName, onClose,
}: { open: boolean; bankId: string; bankName: string; onClose: () => void }) {
  const navigate = useNavigate();
  const input = React.useRef<HTMLInputElement>(null);
  const [file, setFile] = React.useState<File | null>(null);
  const [error, setError] = React.useState<string | null>(null);

  React.useEffect(() => {
    if (open) { setFile(null); setError(null); }
  }, [open]);

  const recent = useQuery({
    queryKey: ["assessments", "imports", bankId],
    enabled: open,
    queryFn: async () => (await api.get<ImportBatch[]>(`/question-banks/${bankId}/imports`)).data,
  });

  const upload = useMutation({
    mutationFn: async () => {
      if (!file) throw new Error("Choose a file first");
      return (await postBinary<ImportBatch>(`/question-banks/${bankId}/imports`, file, { filename: file.name })).data;
    },
    onSuccess: (b) => {
      toast.success(b.replayed
        ? "This exact file was already imported; opening the existing review."
        : `${b.total} question${b.total === 1 ? "" : "s"} extracted. Review them before they enter the bank.`);
      onClose();
      navigate(`/app/lms/question-bank/imports/${b.id}`);
    },
    onError: (e) => setError(errorMessage(e)),
  });

  const pick = (f: File | null) => {
    setError(null);
    if (f && f.size > MAX_MB * 1024 * 1024) { setError(`The file is larger than ${MAX_MB} MB.`); setFile(null); return; }
    setFile(f);
  };

  return (
    <Dialog open={open} onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="max-h-[90vh] max-w-xl overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Import questions into “{bankName}”</DialogTitle>
          <DialogDescription>
            Upload a PDF, CSV or Excel file. Nothing is added to the bank until you review and approve each question.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4">
          <div className="space-y-2 rounded-md border border-border p-3 text-sm">
            <p className="font-medium">Need a format?</p>
            <p className="text-muted-foreground">
              The template shows every column with one example per question type.
            </p>
            <div className="flex flex-wrap gap-2">
              <Button variant="outline" size="sm" onClick={() => void saveTemplate("csv").catch((e) => toast.error(errorMessage(e)))}>
                <Download className="size-4" /> CSV template
              </Button>
              <Button variant="outline" size="sm" onClick={() => void saveTemplate("xlsx").catch((e) => toast.error(errorMessage(e)))}>
                <FileSpreadsheet className="size-4" /> Excel template
              </Button>
            </div>
            <p className="text-xs text-muted-foreground">
              PDFs work best with numbered questions (1. 2. 3.), options (a) (b) (c) (d), and optional
              “Answer:” / “Explanation:” lines or an “Answer Key” at the end. Scanned (image-only) PDFs are not supported.
            </p>
          </div>

          <div>
            <input
              ref={input} type="file" className="sr-only" aria-label="Choose a file to import"
              accept=".pdf,.csv,.xlsx,application/pdf,text/csv,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
              onChange={(e) => pick(e.target.files?.[0] ?? null)}
            />
            <button
              type="button" onClick={() => input.current?.click()}
              className="flex w-full flex-col items-center gap-1 rounded-md border border-dashed border-input p-6 text-sm hover:bg-muted"
            >
              {file ? <FileText className="size-6 text-primary" /> : <Upload className="size-6 text-muted-foreground" />}
              <span className="font-medium">{file ? file.name : "Choose a PDF, CSV or Excel file"}</span>
              <span className="text-xs text-muted-foreground">
                {file ? `${(file.size / 1024).toFixed(0)} KB` : `Up to ${MAX_MB} MB, 1000 questions`}
              </span>
            </button>
          </div>

          <InlineError message={error} />

          {!!recent.data?.length && (
            <div className="space-y-1">
              <p className="text-sm font-medium">Recent imports</p>
              <ul className="space-y-1 text-sm">
                {recent.data.slice(0, 5).map((b) => (
                  <li key={b.id} className="flex items-center gap-2">
                    <Link className="truncate text-primary hover:underline" to={`/app/lms/question-bank/imports/${b.id}`} onClick={onClose}>
                      {b.filename}
                    </Link>
                    <Badge variant="neutral" className="uppercase">{b.source}</Badge>
                    <span className="ml-auto whitespace-nowrap text-xs text-muted-foreground">
                      {b.counts.approved}/{b.total} approved
                    </span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={onClose} disabled={upload.isPending}>Cancel</Button>
          <Button onClick={() => { setError(null); upload.mutate(); }} disabled={!file || upload.isPending}>
            {upload.isPending ? "Reading file…" : "Upload and extract"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
