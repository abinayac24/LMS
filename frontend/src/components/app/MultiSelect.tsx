import { Check, ChevronDown } from "lucide-react";
import * as React from "react";
import { cn } from "@/lib/utils";

export interface MultiOption {
  value: string;
  label: string;
  /** Small grey text after the label (e.g. "Closed"). */
  hint?: string;
  /** Options sharing a group are listed under one header (give them adjacent positions). */
  group?: string;
}

/**
 * Dropdown with checkboxes: select / deselect several options. The list opens inline (no floating
 * layer), so it works inside a scrolling dialog without being clipped. Closes on Escape or an
 * outside click.
 */
export function MultiSelect({
  label, options, selected, onChange, placeholder, emptyText, disabled,
}: {
  label: string;
  options: MultiOption[];
  selected: Set<string>;
  onChange: (next: Set<string>) => void;
  placeholder: string;
  emptyText: string;
  disabled?: boolean;
}) {
  const [open, setOpen] = React.useState(false);
  const root = React.useRef<HTMLDivElement>(null);

  React.useEffect(() => {
    if (!open) return;
    const away = (e: MouseEvent) => { if (!root.current?.contains(e.target as Node)) setOpen(false); };
    document.addEventListener("mousedown", away);
    return () => document.removeEventListener("mousedown", away);
  }, [open]);

  const chosen = options.filter((o) => selected.has(o.value));
  const summary = chosen.length === 0
    ? placeholder
    : chosen.length <= 2 ? chosen.map((o) => o.label).join(", ") : `${chosen.length} selected`;

  const flip = (value: string) => {
    const next = new Set(selected);
    if (next.has(value)) next.delete(value); else next.add(value);
    onChange(next);
  };

  return (
    <div ref={root} className="space-y-1.5" onKeyDown={(e) => { if (e.key === "Escape" && open) { e.stopPropagation(); setOpen(false); } }}>
      <span className="text-sm font-medium">{label}</span>
      <button
        type="button"
        disabled={disabled}
        aria-expanded={open}
        aria-haspopup="listbox"
        onClick={() => setOpen((o) => !o)}
        className="flex h-9 w-full items-center justify-between rounded-md border border-input bg-card px-3 text-sm shadow-sm focus-visible:outline-2 focus-visible:outline-ring disabled:cursor-not-allowed disabled:opacity-60"
      >
        <span className={cn("truncate", chosen.length === 0 && "text-muted-foreground")}>{summary}</span>
        <ChevronDown className={cn("size-4 shrink-0 text-muted-foreground transition-transform", open && "rotate-180")} aria-hidden />
      </button>
      {open && (
        <div className="rounded-md border border-input bg-card shadow-sm">
          {options.length === 0 ? (
            <p className="px-3 py-2 text-sm text-muted-foreground">{emptyText}</p>
          ) : (
            <>
              <div className="flex gap-3 border-b border-border px-3 py-1.5 text-xs">
                <button type="button" className="text-primary hover:underline" onClick={() => onChange(new Set(options.map((o) => o.value)))}>
                  Select all
                </button>
                <button type="button" className="text-primary hover:underline" onClick={() => onChange(new Set())}>
                  Clear
                </button>
              </div>
              <ul role="listbox" aria-multiselectable="true" className="max-h-44 overflow-y-auto py-1">
                {options.map((o, i) => {
                  const on = selected.has(o.value);
                  const header = o.group && o.group !== options[i - 1]?.group ? o.group : null;
                  const members = header ? options.filter((x) => x.group === o.group) : [];
                  const allOn = members.length > 0 && members.every((x) => selected.has(x.value));
                  return (
                    <li key={o.value} role="option" aria-selected={on}>
                      {header ? (
                        <div className="flex items-center justify-between bg-muted/50 px-3 py-1 text-xs font-medium text-muted-foreground">
                          <span className="truncate">{header}</span>
                          <button
                            type="button"
                            className="text-primary hover:underline"
                            onClick={() => {
                              const next = new Set(selected);
                              for (const x of members) { if (allOn) next.delete(x.value); else next.add(x.value); }
                              onChange(next);
                            }}
                          >
                            {allOn ? "Clear group" : "Select group"}
                          </button>
                        </div>
                      ) : null}
                      <label className={cn("flex cursor-pointer items-center gap-2 py-1.5 pr-3 text-sm hover:bg-muted", o.group ? "pl-5" : "pl-3")}>
                        <input type="checkbox" checked={on} onChange={() => flip(o.value)} />
                        <span className="min-w-0 flex-1 truncate">{o.label}</span>
                        {o.hint ? <span className="text-xs text-muted-foreground">{o.hint}</span> : null}
                        {on ? <Check className="size-3.5 text-primary" aria-hidden /> : null}
                      </label>
                    </li>
                  );
                })}
              </ul>
            </>
          )}
        </div>
      )}
    </div>
  );
}
