import { zodResolver } from "@hookform/resolvers/zod";
import { useQuery } from "@tanstack/react-query";
import * as React from "react";
import { useForm, type FieldValues } from "react-hook-form";
import { z } from "zod";
import { FieldShell } from "@/components/app/Common";
import { InlineError } from "@/components/app/States";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input, Select, Textarea } from "@/components/ui/form-controls";
import { api, errorMessage, fieldErrors, type Query } from "@/lib/api";

export type FieldType = "text" | "email" | "number" | "date" | "time" | "textarea" | "select" | "password";

export interface FieldConfig {
  name: string;
  label: string;
  type?: FieldType;
  required?: boolean;
  hint?: string;
  placeholder?: string;
  maxLength?: number;
  min?: number;
  max?: number;
  /** Only shown/sent when creating (immutable parents, codes, ...). */
  createOnly?: boolean;
  /** Only shown/sent when editing. */
  editOnly?: boolean;
  options?: { value: string; label: string }[];
  /** Options loaded from the API (active records only). */
  optionsFrom?: {
    endpoint: string;
    label: (row: any) => string;
    /** Include inactive/non-active records too (default: active only). */
    anyStatus?: boolean;
    /** Client-side filter on the loaded rows. */
    filter?: (row: any) => boolean;
    /** Static or derived from the current form values (dependent dropdowns). */
    params?: Query | ((values: Record<string, any>) => Query);
  };
  /** Hide the field unless this returns true for the current form values. */
  visibleWhen?: (values: Record<string, any>) => boolean;
  /** Section heading shown above the first field of each group. */
  group?: string;
  /** Select fields: shows a search box that narrows the options. */
  searchable?: boolean;
}

function schemaFor(fields: FieldConfig[]) {
  const shape: Record<string, z.ZodTypeAny> = {};
  for (const f of fields) {
    let s: z.ZodTypeAny;
    switch (f.type) {
      case "number": {
        let n = z.coerce.number({ invalid_type_error: "Enter a number" });
        if (f.min !== undefined) n = n.min(f.min, `Minimum is ${f.min}`);
        if (f.max !== undefined) n = n.max(f.max, `Maximum is ${f.max}`);
        s = f.required ? n : z.union([z.literal(""), n]).optional();
        break;
      }
      case "date":
        s = f.required
          ? z.string().regex(/^\d{4}-\d{2}-\d{2}$/, "Choose a date")
          : z.string().regex(/^(\d{4}-\d{2}-\d{2})?$/, "Choose a date").optional();
        break;
      case "time": // HH:MM from the browser's time input (seconds optional)
        s = f.required
          ? z.string().regex(/^\d{2}:\d{2}(:\d{2})?$/, "Choose a time")
          : z.string().regex(/^(\d{2}:\d{2}(:\d{2})?)?$/, "Choose a time").optional();
        break;
      case "email":
        s = z.string().trim().email("Enter a valid email address");
        if (!f.required) s = z.union([z.literal(""), s]).optional();
        break;
      default: {
        let t = z.string().trim();
        if (f.maxLength) t = t.max(f.maxLength, `At most ${f.maxLength} characters`);
        s = f.required ? t.min(1, "This field is required") : t.optional();
      }
    }
    shape[f.name] = s;
  }
  return z.object(shape);
}

function useFieldOptions(field: FieldConfig, values: Record<string, any>) {
  const src = field.optionsFrom;
  const extra = typeof src?.params === "function" ? src.params(values) : src?.params;
  // A dependent dropdown stays disabled until the field it depends on has a value.
  const blocked = !!extra && Object.values(extra).some((v) => v === "");
  const query = useQuery({
    queryKey: ["options", src?.endpoint, extra],
    enabled: !!src && !blocked,
    queryFn: async () => (await api.get<any[]>(src!.endpoint, { pageSize: 200, ...(src!.anyStatus ? {} : { status: "active" }), ...extra })).data,
  });
  if (!src) return { options: field.options ?? [], loading: false, blocked: false };
  return {
    options: blocked ? [] : (query.data ?? []).filter((r) => !src.filter || src.filter(r)).map((r) => ({ value: r.id as string, label: src.label(r) })),
    loading: query.isLoading && !blocked,
    blocked,
  };
}

function FieldControl({
  field, form, error, values,
}: { field: FieldConfig; form: ReturnType<typeof useForm<FieldValues>>; error?: string; values: Record<string, any> }) {
  const id = `field-${field.name}`;
  const { options, loading, blocked } = useFieldOptions(field, values);
  const common = { id, "aria-invalid": !!error, "aria-describedby": error ? `${id}-error` : undefined } as const;
  const reg = form.register(field.name);
  const [find, setFind] = React.useState("");
  const selected = values[field.name];
  const shown = field.searchable && find.trim()
    ? options.filter((o) => o.value === selected || o.label.toLowerCase().includes(find.trim().toLowerCase()))
    : options;
  return (
    <FieldShell id={id} label={field.label} required={field.required} error={error} hint={field.hint}>
      {field.type === "textarea" ? (
        <Textarea {...common} {...reg} placeholder={field.placeholder} maxLength={field.maxLength} />
      ) : field.type === "select" ? (
        <div className="space-y-1.5">
        {field.searchable && options.length > 5 && (
          <Input aria-label={`Search ${field.label}`} placeholder={`Search ${field.label.toLowerCase()}…`} value={find} onChange={(e) => setFind(e.target.value)} autoComplete="off" />
        )}
        <Select {...common} {...reg} disabled={loading || blocked}>
          <option value="">{loading ? "Loading…" : blocked ? "Choose the previous field first" : field.required ? "Select…" : "None"}</option>
          {shown.map((o) => (
            <option key={o.value} value={o.value}>
              {o.label}
            </option>
          ))}
        </Select>
        </div>
      ) : (
        <Input
          {...common}
          {...reg}
          type={field.type === "password" ? "password" : field.type ?? "text"}
          placeholder={field.placeholder}
          maxLength={field.maxLength}
          min={field.min}
          max={field.max}
          autoComplete={field.type === "password" ? "new-password" : "off"}
        />
      )}
    </FieldShell>
  );
}

interface Props {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  title: string;
  description?: string;
  fields: FieldConfig[];
  /** Existing record when editing. */
  initial?: Record<string, any> | null;
  submitLabel?: string;
  onSubmit: (payload: Record<string, any>) => Promise<unknown>;
  /** Reshape the flat form payload before sending (e.g. nest an enrollment object). */
  transform?: (payload: Record<string, any>) => Record<string, any>;
  wide?: boolean;
  /** Shown above the fields (e.g. an impact panel for the record being edited). */
  notice?: React.ReactNode;
  /** Disable the submit button (e.g. while blockers exist). */
  submitDisabled?: boolean;
}

export function FormDialog({ open, onOpenChange, title, description, fields, initial, submitLabel, onSubmit, transform, wide, notice, submitDisabled }: Props) {
  const editing = !!initial;
  const active = React.useMemo(
    () => fields.filter((f) => (editing ? !f.createOnly : !f.editOnly)),
    [fields, editing],
  );
  const form = useForm<FieldValues>({ resolver: zodResolver(schemaFor(active)) });
  const [serverError, setServerError] = React.useState<string | null>(null);
  const [busy, setBusy] = React.useState(false);
  const values = form.watch();

  React.useEffect(() => {
    if (!open) return;
    setServerError(null);
    form.reset(
      Object.fromEntries(
        active.map((f) => [f.name, initial?.[f.name] ?? ""]),
      ),
    );
  }, [open, initial]); // eslint-disable-line react-hooks/exhaustive-deps

  const submit = form.handleSubmit(async (raw) => {
    setServerError(null);
    setBusy(true);
    const payload: Record<string, any> = {};
    for (const f of active) {
      if (f.visibleWhen && !f.visibleWhen(raw)) continue;
      const v = raw[f.name];
      const had = initial?.[f.name];
      if (v === "" || v === undefined || v === null) {
        if (editing && had) payload[f.name] = f.type === "number" ? null : ""; // clear an existing value
        continue; // optional + empty: omit
      }
      payload[f.name] = f.type === "number" ? Number(v) : v;
    }
    try {
      await onSubmit(transform ? transform(payload) : payload);
      onOpenChange(false);
    } catch (e) {
      const mapped = fieldErrors(e);
      let placed = false;
      for (const [name, message] of Object.entries(mapped)) {
        if (active.some((f) => f.name === name)) {
          form.setError(name, { message });
          placed = true;
        }
      }
      setServerError(placed && Object.keys(mapped).length > 0 ? null : errorMessage(e));
    } finally {
      setBusy(false);
    }
  });

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent wide={wide}>
        <DialogHeader>
          <DialogTitle>{title}</DialogTitle>
          {description && <DialogDescription>{description}</DialogDescription>}
        </DialogHeader>
        <form onSubmit={submit} noValidate className="grid gap-4">
          {notice}
          <div className="grid gap-4 sm:grid-cols-2">
            {active
              .filter((f) => !f.visibleWhen || f.visibleWhen(values))
              .map((f, i, all) => (
                <React.Fragment key={f.name}>
                  {f.group && f.group !== all[i - 1]?.group && (
                    <h3 className="border-b border-border pb-1 text-sm font-semibold sm:col-span-2">{f.group}</h3>
                  )}
                  <div className={f.type === "textarea" ? "sm:col-span-2" : undefined}>
                    <FieldControl field={f} form={form} values={values} error={form.formState.errors[f.name]?.message as string | undefined} />
                  </div>
                </React.Fragment>
              ))}
          </div>
          <InlineError message={serverError} />
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => onOpenChange(false)}>
              Cancel
            </Button>
            <Button type="submit" loading={busy} disabled={submitDisabled}>
              {submitLabel ?? (editing ? "Save changes" : "Create")}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
