import { Construction } from "lucide-react";

import { PageHeader } from "@/components/shared/PageHeader";
import { Card } from "@/components/ui/primitives";
import type { ModuleDefinition } from "@/modules/registry";

// A module that is not built yet: a clear "coming later" page, never a broken link.
export function PlaceholderPage({ module }: { module: ModuleDefinition }) {
  return (
    <div className="space-y-6">
      <PageHeader title={module.title} description={module.summary} />
      <Card className="flex flex-col items-center gap-3 px-6 py-14 text-center">
        <Construction className="size-10 text-muted-foreground" aria-hidden="true" />
        <p className="text-lg font-medium">Coming in {module.phase ?? "a later phase"}</p>
        <p className="max-w-md text-sm text-muted-foreground">
          This module is part of the Super Admin portal but has not been built yet. Nothing here
          reads or changes any data.
        </p>
      </Card>
    </div>
  );
}
