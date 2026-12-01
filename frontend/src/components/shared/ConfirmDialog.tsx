// Confirmation for destructive or significant actions (spec 12.4). Optionally asks for a reason
// from a fixed list (never free text, so nothing personal ends up in the audit trail).
import { useEffect, useState, type ReactNode } from "react";

import {
  AlertDialog,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { NativeSelect } from "@/components/ui/primitives";

export interface ReasonOption {
  value: string;
  label: string;
}

interface ConfirmDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  title: string;
  description: ReactNode;
  confirmLabel: string;
  destructive?: boolean;
  reasons?: readonly ReasonOption[];
  // Resolves when done; a rejection keeps the dialog open (the caller shows the error).
  onConfirm: (reason: string | null) => Promise<void> | void;
}

export function ConfirmDialog({
  open,
  onOpenChange,
  title,
  description,
  confirmLabel,
  destructive = false,
  reasons,
  onConfirm,
}: ConfirmDialogProps) {
  const [reason, setReason] = useState("");
  const [reasonError, setReasonError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (open) {
      setReason("");
      setReasonError(null);
      setBusy(false);
    }
  }, [open]);

  async function confirm() {
    if (reasons && !reason) {
      setReasonError("Choose a reason.");
      return;
    }
    setBusy(true);
    try {
      await onConfirm(reasons ? reason : null);
      onOpenChange(false);
    } catch {
      // The caller reports the failure; the dialog stays open so the user can retry or cancel.
    } finally {
      setBusy(false);
    }
  }

  return (
    <AlertDialog open={open} onOpenChange={(next) => !busy && onOpenChange(next)}>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>{title}</AlertDialogTitle>
          <AlertDialogDescription>{description}</AlertDialogDescription>
        </AlertDialogHeader>
        {reasons ? (
          <div className="space-y-1.5">
            <Label htmlFor="confirm-reason">Reason</Label>
            <NativeSelect
              id="confirm-reason"
              value={reason}
              aria-invalid={Boolean(reasonError)}
              aria-describedby={reasonError ? "confirm-reason-error" : undefined}
              onChange={(event) => {
                setReason(event.target.value);
                setReasonError(null);
              }}
            >
              <option value="">Select a reason</option>
              {reasons.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </NativeSelect>
            {reasonError ? (
              <p id="confirm-reason-error" className="text-xs text-danger">
                {reasonError}
              </p>
            ) : null}
          </div>
        ) : null}
        <AlertDialogFooter>
          <AlertDialogCancel disabled={busy}>Cancel</AlertDialogCancel>
          <Button
            variant={destructive ? "destructive" : "default"}
            disabled={busy}
            onClick={() => void confirm()}
          >
            {busy ? "Working…" : confirmLabel}
          </Button>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  );
}
