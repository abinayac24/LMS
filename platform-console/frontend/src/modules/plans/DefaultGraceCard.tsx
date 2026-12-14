// The platform-wide default grace period (Super Admin). An institution's own grace overrides it.
// Reading needs `subscription.view`; saving needs `subscription.manage`.
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";

import { getBillingSettings, setDefaultGrace } from "@/api/platform";
import { useAuth } from "@/auth/AuthProvider";
import { can } from "@/auth/permissions";
import {
  DurationField,
  durationToSeconds,
  type DurationValue,
} from "@/components/shared/DurationField";
import { useNotify } from "@/components/shared/Notifications";
import { describeError } from "@/components/shared/States";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/primitives";
import { formatDuration, splitDuration } from "@/lib/duration";

const KEY = ["platform", "billing-settings"] as const;

export function DefaultGraceCard() {
  const { permissions } = useAuth();
  const notify = useNotify();
  const queryClient = useQueryClient();
  const canView = can(permissions, "subscription.view");
  const canManage = can(permissions, "subscription.manage");
  const query = useQuery({ queryKey: KEY, queryFn: getBillingSettings, enabled: canView });
  const [value, setValue] = useState<DurationValue>({ amount: "7", unit: "days" });
  const [error, setError] = useState<string | null>(null);
  const current = query.data?.default_grace_seconds;

  useEffect(() => {
    if (current !== undefined) {
      const { amount, unit } = splitDuration(current);
      setValue({
        amount: String(current === 0 ? 0 : amount),
        unit: current === 0 ? "seconds" : unit,
      });
    }
  }, [current]);

  const save = useMutation({
    mutationFn: (seconds: number) => setDefaultGrace(seconds),
    onSuccess: (result) => {
      void queryClient.invalidateQueries({ queryKey: KEY });
      notify({
        title: "Default grace saved",
        description: `${result.affected} institution(s) follow the new default.`,
      });
    },
  });

  if (!canView || current === undefined) return null;

  async function submit() {
    const seconds = durationToSeconds(value, 0);
    if (seconds === null) {
      setError("Enter a whole number, 0 or more.");
      return;
    }
    setError(null);
    try {
      await save.mutateAsync(seconds);
    } catch (err) {
      setError(
        describeError(err, { INVALID_GRACE: "Grace must be between 0 seconds and 10 years." }),
      );
    }
  }

  return (
    <Card className="p-5 space-y-3">
      <div>
        <h2 className="text-base font-semibold text-foreground">Default grace period</h2>
        <p className="text-sm text-muted-foreground">
          After a term ends, an institution keeps working normally for this long before the plan's
          restrictions begin. Currently {formatDuration(current)}. An institution can have its own
          grace set on its page.
        </p>
      </div>
      {canManage ? (
        <div className="flex flex-wrap items-center gap-3">
          <DurationField
            id="default-grace"
            label="Default grace"
            value={value}
            onChange={setValue}
          />
          <Button onClick={() => void submit()} disabled={save.isPending}>
            {save.isPending ? "Saving…" : "Save"}
          </Button>
        </div>
      ) : null}
      {error ? (
        <p role="alert" className="text-sm text-danger">
          {error}
        </p>
      ) : null}
    </Card>
  );
}
