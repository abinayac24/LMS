import { Search } from "lucide-react";
import * as React from "react";
import { Link } from "react-router-dom";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogTitle,
} from "@/components/ui/dialog";
import { Input, Label } from "@/components/ui/form-controls";
import { useAuth } from "@/stores/authStore";
import { cn } from "@/lib/utils";

export function PageHeader({
  title, description, actions,
}: { title: string; description?: string; actions?: React.ReactNode }) {
  return (
    <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
      <div className="space-y-1">
        <h1 className="text-2xl font-semibold tracking-tight">{title}</h1>
        {description && <p className="max-w-2xl text-sm text-muted-foreground">{description}</p>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </div>
  );
}

const STATUS_VARIANT: Record<string, "success" | "warning" | "danger" | "info" | "neutral" | "primary"> = {
  scheduled: "info", closed: "neutral", active: "success", verified: "success", committed: "success", completed: "info", validated: "info",
  inactive: "neutral", draft: "neutral", pending: "warning", invited: "warning", on_leave: "warning", applied: "info",
  suspended: "danger", rejected: "danger", dropped: "danger", withdrawn: "danger", ended: "neutral",
  graduated: "primary", alumni: "primary",
};

export function StatusBadge({ status }: { status?: string | null }) {
  if (!status) return <span className="text-muted-foreground">—</span>;
  const label = status.replace(/_/g, " ");
  return (
    <Badge variant={STATUS_VARIANT[status] ?? "neutral"} dot className="capitalize">
      {label}
    </Badge>
  );
}

export function PermissionGate({ permission, anyOf, children }: { permission?: string; anyOf?: string[]; children: React.ReactNode }) {
  const can = useAuth((s) => s.can);
  const ok = permission ? can(permission) : anyOf ? anyOf.some(can) : true;
  return ok ? <>{children}</> : null;
}

export function SearchBox({
  value, onChange, placeholder = "Search…",
}: { value: string; onChange: (v: string) => void; placeholder?: string }) {
  const [local, setLocal] = React.useState(value);
  React.useEffect(() => setLocal(value), [value]);
  React.useEffect(() => {
    const id = setTimeout(() => local !== value && onChange(local), 300); // debounce
    return () => clearTimeout(id);
  }, [local]); // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <div className="relative w-full sm:w-72">
      <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" aria-hidden />
      <Label htmlFor="table-search" className="sr-only">Search</Label>
      <Input id="table-search" type="search" className="pl-9" value={local} placeholder={placeholder} onChange={(e) => setLocal(e.target.value)} />
    </div>
  );
}

export function ConfirmDialog({
  open, onOpenChange, title, description, confirmLabel = "Confirm", destructive, loading, onConfirm, confirmDisabled, children,
}: {
  open: boolean; onOpenChange: (o: boolean) => void; title: string; description: React.ReactNode;
  confirmLabel?: string; destructive?: boolean; loading?: boolean; onConfirm: () => void; confirmDisabled?: boolean;
  /** Rendered below the description (block content such as an impact panel). */
  children?: React.ReactNode;
}) {
  return (
    <AlertDialog open={open} onOpenChange={onOpenChange}>
      <AlertDialogContent>
        <div className="space-y-2">
          <AlertDialogTitle className="text-lg font-semibold">{title}</AlertDialogTitle>
          <AlertDialogDescription className="text-sm text-muted-foreground">{description}</AlertDialogDescription>
          {children}
        </div>
        <div className="flex justify-end gap-2">
          <AlertDialogCancel>Cancel</AlertDialogCancel>
          <AlertDialogAction asChild>
            <Button
              variant={destructive ? "destructive" : "default"}
              loading={loading}
              disabled={confirmDisabled}
              onClick={(e) => {
                e.preventDefault(); // keep the dialog open until the mutation settles
                onConfirm();
              }}
            >
              {confirmLabel}
            </Button>
          </AlertDialogAction>
        </div>
      </AlertDialogContent>
    </AlertDialog>
  );
}

export function FieldShell({
  id, label, required, error, hint, children,
}: { id: string; label: string; required?: boolean; error?: string; hint?: string; children: React.ReactNode }) {
  return (
    <div className="space-y-1.5">
      <Label htmlFor={id}>
        {label}
        {required && <span className="text-danger" aria-hidden> *</span>}
      </Label>
      {children}
      {hint && !error && <p className="text-xs text-muted-foreground">{hint}</p>}
      {error && (
        <p id={`${id}-error`} role="alert" className={cn("text-xs text-danger-text")}>
          {error}
        </p>
      )}
    </div>
  );
}

export function Breadcrumbs({ items }: { items: { label: string; to?: string }[] }) {
  return (
    <nav aria-label="Breadcrumb" className="text-sm text-muted-foreground">
      <ol className="flex flex-wrap items-center gap-1.5">
        {items.map((item, i) => (
          <li key={`${item.label}-${i}`} className="flex items-center gap-1.5">
            {i > 0 && <span aria-hidden>/</span>}
            {item.to ? (
              <Link to={item.to} className="hover:text-foreground hover:underline">
                {item.label}
              </Link>
            ) : (
              <span aria-current={i === items.length - 1 ? "page" : undefined} className={i === items.length - 1 ? "text-foreground" : undefined}>
                {item.label}
              </span>
            )}
          </li>
        ))}
      </ol>
    </nav>
  );
}
