// How THIS institution may buy a plan (Phase 8b-4). Empty = each plan's own Purchase method applies.
// "Blocked" stops both Buy now and plan requests (for example a frozen or disputed account).
// View needs `subscription.view`, saving `subscription.manage` (the server enforces both).
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";

import { getPurchasePolicy, savePurchasePolicy, type PurchaseOverride } from "@/api/platform";
import { useNotify } from "@/components/shared/Notifications";
import { describeError, ErrorState, LoadingState } from "@/components/shared/States";
import { Button } from "@/components/ui/button";
import { Card, NativeSelect } from "@/components/ui/primitives";

const KEY = (orgId: string) => ["platform", "purchase-policy", orgId];

export function PurchaseMethodCard({ orgId, canManage }: { orgId: string; canManage: boolean }) {
  const notify = useNotify();
  const queryClient = useQueryClient();
  const query = useQuery({ queryKey: KEY(orgId), queryFn: () => getPurchasePolicy(orgId) });
  const [value, setValue] = useState<string>("");

  useEffect(() => {
    if (query.data) setValue(query.data.purchase_method ?? "");
  }, [query.data]);

  const save = useMutation({
    mutationFn: () => savePurchasePolicy(orgId, value === "" ? null : (value as PurchaseOverride)),
    onSuccess: () => {
      notify({ title: "Purchase method saved", tone: "success" });
      void queryClient.invalidateQueries({ queryKey: KEY(orgId) });
    },
    onError: (e) => notify({ title: "Not saved", description: describeError(e), tone: "error" }),
  });

  if (query.isError) return <ErrorState error={query.error} onRetry={() => void query.refetch()} />;
  if (!query.data) return <LoadingState />;

  return (
    <Card className="space-y-3 p-6">
      <h2 className="text-base font-semibold text-foreground">How this institution buys plans</h2>
      <p className="text-sm text-muted-foreground">
        Overrides the Purchase method of every plan for this institution only. Leave it on the
        default to follow each plan. “Blocked” stops both Buy now and plan requests.
      </p>
      <div className="flex flex-wrap items-center gap-3">
        <NativeSelect
          aria-label="Purchase method for this institution"
          value={value}
          disabled={!canManage}
          onChange={(e) => setValue(e.target.value)}
        >
          <option value="">Follow each plan (default)</option>
          <option value="approval">Request and approval only</option>
          <option value="self_serve">Self-serve online only</option>
          <option value="both">Both</option>
          <option value="blocked">Blocked</option>
        </NativeSelect>
        {canManage ? (
          <Button
            disabled={save.isPending || value === (query.data.purchase_method ?? "")}
            onClick={() => save.mutate()}
          >
            {save.isPending ? "Saving…" : "Save"}
          </Button>
        ) : null}
      </div>
    </Card>
  );
}
