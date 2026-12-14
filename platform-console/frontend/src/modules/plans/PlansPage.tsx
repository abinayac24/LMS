import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router";

import {
  applyPlan,
  archivePlan,
  deletePlan,
  listPlans,
  type PlanListItem,
  type PlanStatus,
} from "@/api/platform";
import { useAuth } from "@/auth/AuthProvider";
import { can } from "@/auth/permissions";
import { ConfirmDialog } from "@/components/shared/ConfirmDialog";
import { useNotify } from "@/components/shared/Notifications";
import { PageHeader } from "@/components/shared/PageHeader";
import { describeError, EmptyState, ErrorState, LoadingState } from "@/components/shared/States";
import { Button, buttonVariants } from "@/components/ui/button";
import {
  Badge,
  Card,
  Checkbox,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/primitives";
import { formatDuration } from "@/lib/duration";
import { DefaultGraceCard } from "@/modules/plans/DefaultGraceCard";
import { formatPrice, PLAN_ERROR_MESSAGES, PLANS_KEY } from "@/modules/plans/queries";

type Pending = { kind: "archive" | "restore" | "delete" | "apply"; plan: PlanListItem } | null;

export function PlansPage() {
  const { permissions } = useAuth();
  const notify = useNotify();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [showArchived, setShowArchived] = useState(false);
  const [pending, setPending] = useState<Pending>(null);
  const status: PlanStatus | undefined = showArchived ? undefined : "active";
  const query = useQuery({
    queryKey: [...PLANS_KEY, status ?? "all"],
    queryFn: () => listPlans(status),
  });

  const act = useMutation({
    mutationFn: async (target: NonNullable<Pending>) => {
      switch (target.kind) {
        case "archive":
          return archivePlan(target.plan.id, true);
        case "restore":
          return archivePlan(target.plan.id, false);
        case "delete":
          return deletePlan(target.plan.id);
        case "apply":
          return applyPlan(target.plan.id);
      }
    },
  });

  async function confirm() {
    if (!pending) {
      return;
    }
    try {
      const result = await act.mutateAsync(pending);
      void queryClient.invalidateQueries({ queryKey: PLANS_KEY });
      const name = pending.plan.name;
      if (pending.kind === "apply" && result && "pushed" in result) {
        notify({
          title: "Plan applied",
          description: `${result.pushed} institution(s) updated${result.failed ? `, ${result.failed} failed` : ""}.`,
        });
      } else {
        const done = {
          archive: "archived",
          restore: "restored",
          delete: "deleted",
          apply: "applied",
        };
        notify({
          title: `Plan ${done[pending.kind]}`,
          description: `${name} was ${done[pending.kind]}.`,
        });
      }
    } catch (error) {
      notify({
        tone: "error",
        title: "Could not complete that",
        description: describeError(error, PLAN_ERROR_MESSAGES),
      });
      throw error;
    }
  }

  const copy: Record<NonNullable<Pending>["kind"], { title: string; label: string; text: string }> =
    {
      archive: {
        title: "Archive this plan?",
        label: "Archive plan",
        text: "Institutions already on it keep it. It can no longer be chosen for new institutions.",
      },
      restore: {
        title: "Restore this plan?",
        label: "Restore plan",
        text: "It can be chosen for institutions again.",
      },
      delete: {
        title: "Delete this plan?",
        label: "Delete plan",
        text: "This cannot be undone. A plan that institutions are on cannot be deleted: archive it instead.",
      },
      apply: {
        title: "Apply the current plan to its institutions?",
        label: "Apply to institutions",
        text: "Every institution on this plan receives its latest features and limits. Editing a plan alone never changes institutions that are already on it.",
      },
    };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Plans"
        description="What each plan includes: features, limits, term and what stays available after the grace period. Names can be edited, including for built-in plans."
        actions={
          can(permissions, "plan.create") ? (
            <Link to="/plans/new" className={buttonVariants()}>
              <Plus className="size-4" aria-hidden="true" />
              Create plan
            </Link>
          ) : null
        }
      />
      <DefaultGraceCard />
      <label className="flex items-center gap-2 text-sm">
        <Checkbox checked={showArchived} onChange={(e) => setShowArchived(e.target.checked)} />
        Show archived plans
      </label>
      {query.isPending ? (
        <LoadingState label="Loading plans…" rows={4} />
      ) : query.isError ? (
        <ErrorState error={query.error} onRetry={() => void query.refetch()} />
      ) : query.data.length === 0 ? (
        <EmptyState title="No plans" description="Create the first plan." />
      ) : (
        <Card>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Plan</TableHead>
                <TableHead>Price</TableHead>
                <TableHead>Term</TableHead>
                <TableHead>Features</TableHead>
                <TableHead>Institutions</TableHead>
                <TableHead>Status</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {query.data.map((plan) => (
                <TableRow key={plan.id}>
                  <TableCell>
                    <Link
                      to={`/plans/${plan.id}`}
                      className="font-medium text-primary hover:underline"
                    >
                      {plan.name}
                    </Link>
                    <p className="text-xs text-muted-foreground">
                      {plan.code}
                      {plan.is_builtin ? " · built-in" : ""}
                    </p>
                  </TableCell>
                  <TableCell>{formatPrice(plan.price_minor, plan.currency)}</TableCell>
                  <TableCell>{formatDuration(plan.term_seconds)}</TableCell>
                  <TableCell>{plan.feature_count}</TableCell>
                  <TableCell>{plan.subscribers}</TableCell>
                  <TableCell>
                    <Badge tone={plan.status === "active" ? "success" : "neutral"}>
                      {plan.status === "active" ? "Active" : "Archived"}
                    </Badge>
                  </TableCell>
                  <TableCell className="text-right">
                    <div className="flex flex-wrap justify-end gap-1">
                      {can(permissions, "plan.update") ? (
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => navigate(`/plans/${plan.id}`)}
                        >
                          Edit
                        </Button>
                      ) : null}
                      {can(permissions, "plan.update") && plan.subscribers > 0 ? (
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => setPending({ kind: "apply", plan })}
                        >
                          Apply
                        </Button>
                      ) : null}
                      {can(permissions, "plan.delete") ? (
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() =>
                            setPending({
                              kind: plan.status === "active" ? "archive" : "restore",
                              plan,
                            })
                          }
                        >
                          {plan.status === "active" ? "Archive" : "Restore"}
                        </Button>
                      ) : null}
                      {can(permissions, "plan.delete") && plan.subscribers === 0 ? (
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => setPending({ kind: "delete", plan })}
                        >
                          Delete
                        </Button>
                      ) : null}
                    </div>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </Card>
      )}
      <ConfirmDialog
        open={pending !== null}
        onOpenChange={(open) => !open && setPending(null)}
        title={pending ? copy[pending.kind].title : ""}
        description={pending ? `${pending.plan.name}: ${copy[pending.kind].text}` : ""}
        confirmLabel={pending ? copy[pending.kind].label : "Confirm"}
        destructive={pending?.kind === "delete"}
        onConfirm={confirm}
      />
    </div>
  );
}
