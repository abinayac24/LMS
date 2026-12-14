import { useQuery } from "@tanstack/react-query";

import { listPlans, type PlanListItem } from "@/api/platform";
import { Label } from "@/components/ui/label";
import { NativeSelect } from "@/components/ui/primitives";
import { formatDuration } from "@/lib/duration";
import { formatPrice, PLANS_KEY } from "@/modules/plans/queries";

interface PlanSelectProps {
  id: string;
  /** The chosen plan id, or "" for none. */
  value: string;
  onChange: (planId: string) => void;
  /** Label of the empty choice; omit when a plan is required (an institution already on a plan). */
  noneLabel?: string;
  /** Extra line under the select, e.g. what changing the plan does. */
  hint?: string;
}

function describe(plan: PlanListItem): string {
  return `${formatPrice(plan.price_minor, plan.currency)} · term: ${formatDuration(plan.term_seconds)} · ${plan.feature_count} features`;
}

// Only active plans can be chosen. Shared by Create and Edit organization.
export function PlanSelect({ id, value, onChange, noneLabel, hint }: PlanSelectProps) {
  const query = useQuery({
    queryKey: [...PLANS_KEY, "active"],
    queryFn: () => listPlans("active"),
  });
  const plans = query.data ?? [];
  const chosen = plans.find((plan) => plan.id === value);

  return (
    <div>
      <Label htmlFor={id}>Plan</Label>
      <NativeSelect
        id={id}
        value={value}
        disabled={query.isPending}
        onChange={(e) => onChange(e.target.value)}
      >
        {noneLabel !== undefined ? <option value="">{noneLabel}</option> : null}
        {plans.map((plan) => (
          <option key={plan.id} value={plan.id}>
            {plan.name}
          </option>
        ))}
      </NativeSelect>
      {query.isError ? (
        <p role="alert" className="mt-1 text-xs text-danger">
          Plans could not be loaded. Reload the page to try again.
        </p>
      ) : chosen ? (
        <p className="mt-1 text-xs text-muted-foreground">{describe(chosen)}</p>
      ) : null}
      {hint ? <p className="mt-1 text-xs text-muted-foreground">{hint}</p> : null}
    </div>
  );
}
