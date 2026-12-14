import type { ReactNode } from "react";

interface PageHeaderProps {
  title: string;
  description?: string;
  // Primary page actions (buttons), right-aligned on wide screens.
  actions?: ReactNode;
}

// The title block at the top of every page. The <h1> is the page's only level-one heading.
export function PageHeader({ title, description, actions }: PageHeaderProps) {
  return (
    <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
      <div>
        <h1 className="text-2xl font-semibold">{title}</h1>
        {description ? <p className="mt-1 text-sm text-muted-foreground">{description}</p> : null}
      </div>
      {actions ? <div className="flex flex-wrap gap-2">{actions}</div> : null}
    </div>
  );
}
