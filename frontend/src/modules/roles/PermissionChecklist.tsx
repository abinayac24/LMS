import { useId } from "react";

import type { Permission } from "@/api/platform";
import { Checkbox } from "@/components/ui/primitives";
import { actionLabel, resourceLabel } from "@/modules/roles/queries";

interface PermissionChecklistProps {
  catalog: readonly Permission[];
  selected: ReadonlySet<string>;
  // Codes the signed-in person holds. Anything else cannot be granted (the server refuses it too),
  // so it is shown but disabled; a permission already in the role stays visible and removable only
  // if held.
  held: ReadonlySet<string>;
  onChange: (next: Set<string>) => void;
  disabled?: boolean;
}

// The permission picker: one fieldset per resource, one checkbox per permission.
export function PermissionChecklist({
  catalog,
  selected,
  held,
  onChange,
  disabled = false,
}: PermissionChecklistProps) {
  const prefix = useId();
  const groups = new Map<string, Permission[]>();
  for (const permission of catalog) {
    groups.set(permission.resource, [...(groups.get(permission.resource) ?? []), permission]);
  }

  function toggle(code: string, checked: boolean) {
    const next = new Set(selected);
    if (checked) {
      next.add(code);
    } else {
      next.delete(code);
    }
    onChange(next);
  }

  return (
    <div className="space-y-4">
      {[...groups.entries()].map(([resource, items]) => (
        <fieldset key={resource} className="rounded-md border border-border p-3">
          <legend className="px-1 text-sm font-medium">{resourceLabel(resource)}</legend>
          <ul className="grid gap-2 sm:grid-cols-2">
            {items.map((permission) => {
              const id = `${prefix}-${permission.code}`;
              const cannotGrant = !held.has(permission.code);
              return (
                <li key={permission.code} className="flex items-start gap-2">
                  <Checkbox
                    id={id}
                    checked={selected.has(permission.code)}
                    disabled={disabled || cannotGrant}
                    aria-describedby={cannotGrant ? `${id}-note` : undefined}
                    onChange={(event) => toggle(permission.code, event.target.checked)}
                  />
                  <div className="text-sm">
                    <label htmlFor={id} className="font-medium">
                      {actionLabel(permission.action)}
                    </label>
                    <p className="text-xs text-muted-foreground">{permission.code}</p>
                    {cannotGrant ? (
                      <p id={`${id}-note`} className="text-xs text-muted-foreground">
                        You do not hold this permission, so you cannot grant it.
                      </p>
                    ) : null}
                  </div>
                </li>
              );
            })}
          </ul>
        </fieldset>
      ))}
    </div>
  );
}
