import type { ReactNode } from "react";

interface FormSectionProps {
  title: string;
  description?: string;
  children: ReactNode;
}

// A titled group of fields in a conventional form (spec 12.4: sections, no wizards). Fields are
// laid out in two columns on wide screens and one on small screens.
export function FormSection({ title, description, children }: FormSectionProps) {
  return (
    <fieldset className="grid gap-4 border-t border-border pt-5 first:border-t-0 first:pt-0 md:grid-cols-3">
      <legend className="sr-only">{title}</legend>
      <div aria-hidden="true">
        <p className="text-sm font-medium">{title}</p>
        {description ? <p className="mt-1 text-sm text-muted-foreground">{description}</p> : null}
      </div>
      <div className="grid gap-4 md:col-span-2">{children}</div>
    </fieldset>
  );
}
