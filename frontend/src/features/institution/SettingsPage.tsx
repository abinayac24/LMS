import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import * as React from "react";
import { toast } from "sonner";
import { Breadcrumbs, PageHeader } from "@/components/app/Common";
import { ErrorState, InlineError } from "@/components/app/States";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Select } from "@/components/ui/form-controls";
import { Skeleton } from "@/components/ui/skeleton";
import { api, errorMessage } from "@/lib/api";
import { P } from "@/lib/permissions";
import { useAuth } from "@/stores/authStore";

interface Setting {
  key: string;
  group: string;
  label: string;
  description: string;
  type: "boolean" | "choice";
  options: string[];
  default: unknown;
  value: unknown;
  isDefault: boolean;
  version: number;
}

const OPTION_LABELS: Record<string, string> = { all: "Everyone", staff: "Staff only", students: "Students and staff" };

/** Institution settings: typed switches and choices, grouped; changes are audited by the API. */
export function SettingsPage() {
  const qc = useQueryClient();
  const canEdit = useAuth((s) => s.can)(P.SETTINGS_UPDATE);
  const query = useQuery({ queryKey: ["/institution/settings"], queryFn: async () => (await api.get<Setting[]>("/institution/settings")).data });
  const [draft, setDraft] = React.useState<Record<string, unknown>>({});
  const [error, setError] = React.useState<string | null>(null);
  const settings = query.data ?? [];
  const changed = settings.filter((s) => s.key in draft && draft[s.key] !== s.value);

  const save = useMutation({
    mutationFn: () =>
      api.patch<Setting[]>("/institution/settings", {
        items: changed.map((s) => ({ key: s.key, value: draft[s.key], version: s.version })),
      }),
    onSuccess: ({ data }) => {
      qc.setQueryData(["/institution/settings"], data);
      setDraft({});
      setError(null);
      toast.success("Settings saved");
    },
    onError: (e) => setError(errorMessage(e)),
  });

  const groups = [...new Set(settings.map((s) => s.group))];
  const valueOf = (s: Setting) => (s.key in draft ? draft[s.key] : s.value);

  return (
    <div className="space-y-5">
      <Breadcrumbs items={[{ label: "Institution" }, { label: "Settings" }]} />
      <PageHeader
        title="Settings"
        description="Rules that apply to the whole institution. Each change is recorded in the audit history."
        actions={
          canEdit ? (
            <Button onClick={() => save.mutate()} loading={save.isPending} disabled={changed.length === 0}>
              Save changes{changed.length > 0 ? ` (${changed.length})` : ""}
            </Button>
          ) : undefined
        }
      />
      {!canEdit && <p className="text-sm text-muted-foreground">You can view these settings but not change them.</p>}
      <InlineError message={error} />
      {query.isLoading ? (
        <Skeleton className="h-64 w-full" />
      ) : query.error ? (
        <ErrorState error={query.error} onRetry={() => query.refetch()} />
      ) : (
        groups.map((group) => (
          <Card key={group}>
            <CardHeader>
              <CardTitle>{group}</CardTitle>
              <CardDescription>
                {group === "Notifications" ? "Emails use the institution's email settings." : "Applies to new and edited records."}
              </CardDescription>
            </CardHeader>
            <CardContent className="divide-y">
              {settings
                .filter((s) => s.group === group)
                .map((s) => {
                  const id = `setting-${s.key}`;
                  const value = valueOf(s);
                  return (
                    <div key={s.key} className="flex flex-col gap-2 py-3 first:pt-0 last:pb-0 sm:flex-row sm:items-center sm:justify-between">
                      <div className="space-y-0.5">
                        <label htmlFor={id} className="text-sm font-medium">
                          {s.label}
                        </label>
                        <p className="max-w-xl text-sm text-muted-foreground">{s.description}</p>
                        {!s.isDefault && <Badge variant="info">Changed from the default</Badge>}
                      </div>
                      {s.type === "boolean" ? (
                        <input
                          id={id}
                          type="checkbox"
                          role="switch"
                          className="size-5 accent-primary"
                          checked={value === true}
                          disabled={!canEdit}
                          onChange={(e) => setDraft((d) => ({ ...d, [s.key]: e.target.checked }))}
                        />
                      ) : (
                        <Select id={id} value={String(value)} disabled={!canEdit} className="w-full sm:w-56" onChange={(e) => setDraft((d) => ({ ...d, [s.key]: e.target.value }))}>
                          {s.options.map((o) => (
                            <option key={o} value={o}>
                              {OPTION_LABELS[o] ?? o}
                            </option>
                          ))}
                        </Select>
                      )}
                    </div>
                  );
                })}
            </CardContent>
          </Card>
        ))
      )}
    </div>
  );
}
