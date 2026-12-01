import { useMutation, useQuery } from "@tanstack/react-query";
import * as React from "react";
import { toast } from "sonner";
import { hasBlockers, ImpactPanel, useImpact } from "@/components/app/ImpactPanel";
import { InlineError } from "@/components/app/States";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Skeleton } from "@/components/ui/skeleton";
import { useInvalidate } from "@/features/resource/ResourcePage";
import { api, errorMessage } from "@/lib/api";

interface ProgramCampus { campusId: string; campusName: string; campusCode: string; isDefault: boolean; status: string }
interface CampusOption { id: string; name: string; code: string }

/** Which campuses offer a program, and which one is the default. Saved with one PUT. */
export function ProgramCampusesDialog({ program, onClose }: { program: { id: string; name: string } | null; onClose: () => void }) {
  const invalidate = useInvalidate();
  const open = !!program;
  const current = useQuery({
    queryKey: ["program-campuses", program?.id],
    enabled: open,
    queryFn: async () => (await api.get<ProgramCampus[]>(`/programs/${program!.id}/campuses`)).data,
  });
  const campuses = useQuery({
    queryKey: ["options", "/campuses", "active-all"],
    enabled: open,
    queryFn: async () => (await api.get<CampusOption[]>("/campuses", { pageSize: 200, status: "active" })).data,
  });
  const [selected, setSelected] = React.useState<Set<string>>(new Set());
  const [defaultId, setDefaultId] = React.useState("");
  const [error, setError] = React.useState<string | null>(null);

  React.useEffect(() => {
    if (!current.data) return;
    const active = current.data.filter((c) => c.status === "active");
    setSelected(new Set(active.map((c) => c.campusId)));
    setDefaultId(active.find((c) => c.isDefault)?.campusId ?? "");
    setError(null);
  }, [current.data]);

  const body = {
    campusIds: [...selected].sort(),
    defaultCampusId: defaultId && selected.has(defaultId) ? defaultId : null,
  };
  // What the change would affect, from the same calculation the API enforces on save.
  const impact = useImpact(open && current.data && selected.size > 0 ? `/programs/${program!.id}/campuses/preview` : null, body);

  const save = useMutation({
    mutationFn: () => api.put(`/programs/${program!.id}/campuses`, body),
    onSuccess: () => {
      invalidate("/programs");
      toast.success("Campus availability saved");
      onClose();
    },
    onError: (e) => setError(errorMessage(e)),
  });

  const toggle = (id: string) =>
    setSelected((s) => {
      const next = new Set(s);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });

  return (
    <Dialog open={open} onOpenChange={(o) => !o && onClose()}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Campuses for {program?.name}</DialogTitle>
          <DialogDescription>Tick every campus where this program is offered. The default campus is used when none is chosen.</DialogDescription>
        </DialogHeader>
        {current.isLoading || campuses.isLoading ? (
          <Skeleton className="h-32 w-full" />
        ) : (
          <ul className="max-h-72 space-y-2 overflow-auto" aria-label="Campuses">
            {(campuses.data ?? []).map((c) => (
              <li key={c.id} className="flex items-center justify-between gap-3 rounded-md border border-border p-2">
                <label className="flex items-center gap-2 text-sm">
                  <input type="checkbox" className="size-4 accent-primary" checked={selected.has(c.id)} onChange={() => toggle(c.id)} />
                  {c.name} <span className="text-muted-foreground">({c.code})</span>
                </label>
                <label className="flex items-center gap-1.5 text-xs text-muted-foreground">
                  <input
                    type="radio" name="default-campus" className="accent-primary" disabled={!selected.has(c.id)}
                    checked={defaultId === c.id} onChange={() => setDefaultId(c.id)}
                  />
                  Default
                </label>
              </li>
            ))}
          </ul>
        )}
        {selected.size > 0 && <ImpactPanel impact={impact.data} loading={impact.isLoading} error={impact.error} />}
        <InlineError message={error} />
        <DialogFooter>
          <Button type="button" variant="outline" onClick={onClose}>Cancel</Button>
          <Button type="button" loading={save.isPending} disabled={selected.size === 0 || impact.isLoading || impact.isError || hasBlockers(impact.data)} onClick={() => save.mutate()}>
            Save campuses
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
