import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Link, useNavigate, useParams } from "react-router";

import {
  createPlan,
  getPlan,
  getPlanCatalog,
  updatePlan,
  type AfterGrace,
  type PlanDetail,
  type PlanFeature,
  type PlanInput,
  type PurchaseMethod,
} from "@/api/platform";
import { Field } from "@/components/shared/Field";
import { FormSection } from "@/components/shared/FormSection";
import { useNotify } from "@/components/shared/Notifications";
import { PageHeader } from "@/components/shared/PageHeader";
import { describeError, ErrorState, LoadingState } from "@/components/shared/States";
import { Alert } from "@/components/ui/alert";
import { Button, buttonVariants } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Badge,
  Card,
  Checkbox,
  NativeSelect,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
  Textarea,
} from "@/components/ui/primitives";
import { DURATION_UNITS, splitDuration, unitSeconds, type DurationUnit } from "@/lib/duration";
import {
  AFTER_GRACE_OPTIONS,
  PLAN_CATALOG_KEY,
  PLAN_ERROR_MESSAGES,
  PLAN_KEY,
  PLANS_KEY,
} from "@/modules/plans/queries";

const CODE_SHAPE = /^[a-z][a-z0-9_]{1,40}$/;

export function PlanFormPage() {
  const { planId } = useParams();
  if (!planId) {
    return <CreatePlan />;
  }
  return <EditPlan planId={planId} />;
}

function CreatePlan() {
  const catalog = useQuery({
    queryKey: PLAN_CATALOG_KEY,
    queryFn: getPlanCatalog,
    staleTime: 60_000,
  });
  if (catalog.isPending) {
    return <LoadingState label="Loading the catalogue…" rows={4} />;
  }
  if (catalog.isError) {
    return <ErrorState error={catalog.error} onRetry={() => void catalog.refetch()} />;
  }
  const blank: PlanDetail = {
    id: "",
    code: "",
    name: "",
    description: "",
    status: "active",
    is_builtin: false,
    price_minor: 0,
    currency: "USD",
    term_seconds: 31_536_000,
    export_when_restricted: true,
    visible_to_institutions: true,
    purchase_method: "approval",
    version: 1,
    subscribers: 0,
    feature_count: 0,
    created_at: "",
    updated_at: "",
    features: catalog.data.features.map((f) => ({
      ...f,
      included: f.is_core,
      staff_after_grace: "view_only",
      student_after_grace: "view_only",
    })),
    limits: catalog.data.limits.map((limit) => ({ ...limit, value: null })),
  };
  return <PlanForm plan={blank} creating />;
}

function EditPlan({ planId }: { planId: string }) {
  const query = useQuery({ queryKey: [...PLAN_KEY, planId], queryFn: () => getPlan(planId) });
  if (query.isPending) {
    return <LoadingState label="Loading the plan…" rows={4} />;
  }
  if (query.isError) {
    return <ErrorState error={query.error} onRetry={() => void query.refetch()} />;
  }
  return <PlanForm key={`${query.data.id}-${query.data.version}`} plan={query.data} />;
}

interface FeatureState {
  included: boolean;
  staff: AfterGrace;
  student: AfterGrace;
}

interface LimitState {
  unlimited: boolean;
  value: string;
}

function PlanForm({ plan, creating = false }: { plan: PlanDetail; creating?: boolean }) {
  const notify = useNotify();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const initialTerm = plan.term_seconds === null ? null : splitDuration(plan.term_seconds);

  const [name, setName] = useState(plan.name);
  const [code, setCode] = useState(plan.code);
  const [description, setDescription] = useState(plan.description);
  const [price, setPrice] = useState((plan.price_minor / 100).toString());
  const [currency, setCurrency] = useState(plan.currency);
  const [neverExpires, setNeverExpires] = useState(plan.term_seconds === null);
  const [termAmount, setTermAmount] = useState(String(initialTerm?.amount ?? 365));
  const [termUnit, setTermUnit] = useState<DurationUnit>(initialTerm?.unit ?? "days");
  const [exportOk, setExportOk] = useState(plan.export_when_restricted);
  const [visible, setVisible] = useState(plan.visible_to_institutions);
  const [purchaseMethod, setPurchaseMethod] = useState<PurchaseMethod>(plan.purchase_method);
  const [features, setFeatures] = useState<Record<string, FeatureState>>(
    Object.fromEntries(
      plan.features.map((f) => [
        f.key,
        { included: f.included, staff: f.staff_after_grace, student: f.student_after_grace },
      ]),
    ),
  );
  const [limits, setLimits] = useState<Record<string, LimitState>>(
    Object.fromEntries(
      plan.limits.map((l) => [
        l.key,
        { unlimited: l.value === null, value: l.value === null ? "" : String(l.value) },
      ]),
    ),
  );
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [failure, setFailure] = useState<string | null>(null);

  function setFeature(key: string, change: Partial<FeatureState>) {
    setFeatures((current) => {
      const existing = current[key];
      if (!existing) {
        return current;
      }
      return { ...current, [key]: { ...existing, ...change } };
    });
  }

  function build(): { input: PlanInput; problems: Record<string, string> } {
    const problems: Record<string, string> = {};
    if (creating && !CODE_SHAPE.test(code)) {
      problems["code"] =
        "Use 2 to 41 characters: lowercase letters, digits or underscores, starting with a letter.";
    }
    const trimmed = name.trim();
    if (trimmed.length < 2 || trimmed.length > 80) {
      problems["name"] = "Use 2 to 80 characters.";
    }
    const priceNumber = Number(price);
    if (!Number.isFinite(priceNumber) || priceNumber < 0) {
      problems["price"] = "Enter a price of 0 or more.";
    }
    if (!/^[A-Z]{3}$/.test(currency)) {
      problems["currency"] = "Use a 3-letter code such as USD or INR.";
    }
    let termSeconds: number | null = null;
    if (!neverExpires) {
      const amount = Number(termAmount);
      if (!Number.isInteger(amount) || amount <= 0) {
        problems["term"] = "Enter a whole number greater than 0.";
      } else {
        termSeconds = amount * unitSeconds(termUnit);
      }
    }
    const limitValues: Record<string, number | null> = {};
    for (const limit of plan.limits) {
      const state = limits[limit.key];
      if (!state || state.unlimited) {
        limitValues[limit.key] = null;
        continue;
      }
      const value = Number(state.value);
      if (state.value.trim() === "" || !Number.isInteger(value) || value < 0) {
        problems[`limit_${limit.key}`] = "Enter a whole number of 0 or more, or choose Unlimited.";
      } else {
        limitValues[limit.key] = value;
      }
    }
    return {
      problems,
      input: {
        name: trimmed,
        description: description.trim(),
        price_minor: Math.round((Number.isFinite(priceNumber) ? priceNumber : 0) * 100),
        currency,
        term_seconds: termSeconds,
        export_when_restricted: exportOk,
        visible_to_institutions: visible,
        purchase_method: purchaseMethod,
        features: plan.features.map((f) => {
          const state = features[f.key];
          return {
            key: f.key,
            included: f.is_core || Boolean(state?.included),
            staff_after_grace: state?.staff ?? "view_only",
            student_after_grace: state?.student ?? "view_only",
          };
        }),
        limits: limitValues,
      },
    };
  }

  const save = useMutation({
    mutationFn: (input: PlanInput) =>
      creating
        ? createPlan({ ...input, code })
        : updatePlan(plan.id, { ...input, version: plan.version }),
    onSuccess: (saved) => {
      void queryClient.invalidateQueries({ queryKey: PLANS_KEY });
      void queryClient.invalidateQueries({ queryKey: PLAN_KEY });
      notify({
        title: creating ? "Plan created" : "Plan saved",
        description: creating
          ? `${saved.name} was created.`
          : `${saved.name} was saved. Institutions already on it keep their current version until you apply it.`,
      });
      navigate("/plans");
    },
    onError: (error) => setFailure(describeError(error, PLAN_ERROR_MESSAGES)),
  });

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (save.isPending) {
      return;
    }
    const { input, problems } = build();
    setErrors(problems);
    setFailure(null);
    if (Object.keys(problems).length === 0) {
      save.mutate(input);
    }
  }

  return (
    <div className="space-y-6">
      <Link
        to="/plans"
        className="inline-flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground"
      >
        <ArrowLeft className="size-4" aria-hidden="true" />
        All plans
      </Link>
      <PageHeader
        title={creating ? "Create plan" : `Edit ${plan.name}`}
        description={
          creating
            ? "Choose what the plan includes and what happens after the grace period."
            : `${plan.subscribers} institution(s) are on this plan. Saving does not change them until you apply the plan.`
        }
      />
      <form onSubmit={submit} className="space-y-6" noValidate>
        {failure ? (
          <Alert variant="danger" role="alert">
            {failure}
          </Alert>
        ) : null}

        <FormSection title="Details" description="The name can be changed at any time.">
          <Field id="plan-name" label="Plan name" error={errors["name"]}>
            {(control) => (
              <Input
                {...control}
                value={name}
                onChange={(e) => setName(e.target.value)}
                maxLength={80}
              />
            )}
          </Field>
          <Field
            id="plan-code"
            label="Plan code"
            hint={creating ? "Cannot be changed later." : "Fixed once created."}
            error={errors["code"]}
          >
            {(control) => (
              <Input
                {...control}
                value={code}
                onChange={(e) => setCode(e.target.value.toLowerCase())}
                disabled={!creating}
                maxLength={41}
              />
            )}
          </Field>
          <Field id="plan-description" label="Description">
            {(control) => (
              <Textarea
                {...control}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                maxLength={500}
                rows={2}
              />
            )}
          </Field>
        </FormSection>

        <FormSection
          title="Price and term"
          description="The term is counted from the purchase time."
        >
          <Field id="plan-price" label="Price" error={errors["price"]}>
            {(control) => (
              <Input
                {...control}
                inputMode="decimal"
                value={price}
                onChange={(e) => setPrice(e.target.value)}
              />
            )}
          </Field>
          <Field id="plan-currency" label="Currency" error={errors["currency"]}>
            {(control) => (
              <Input
                {...control}
                value={currency}
                onChange={(e) => setCurrency(e.target.value.toUpperCase())}
                maxLength={3}
              />
            )}
          </Field>
          <div className="space-y-2">
            <label className="flex items-center gap-2 text-sm">
              <Checkbox
                checked={neverExpires}
                onChange={(e) => setNeverExpires(e.target.checked)}
              />
              No end date (never expires)
            </label>
            {neverExpires ? null : (
              <div className="grid grid-cols-2 gap-2">
                <Field id="plan-term" label="Term length" error={errors["term"]}>
                  {(control) => (
                    <Input
                      {...control}
                      inputMode="numeric"
                      value={termAmount}
                      onChange={(e) => setTermAmount(e.target.value)}
                    />
                  )}
                </Field>
                <Field id="plan-term-unit" label="Unit">
                  {(control) => (
                    <NativeSelect
                      {...control}
                      value={termUnit}
                      onChange={(e) => setTermUnit(e.target.value as DurationUnit)}
                    >
                      {DURATION_UNITS.map((unit) => (
                        <option key={unit.value} value={unit.value}>
                          {unit.label}
                        </option>
                      ))}
                    </NativeSelect>
                  )}
                </Field>
              </div>
            )}
          </div>
          <label className="flex items-center gap-2 text-sm">
            <Checkbox checked={exportOk} onChange={(e) => setExportOk(e.target.checked)} />
            Institution admins can still export their data (CSV) after the grace period
          </label>
          <label className="flex items-center gap-2 text-sm">
            <Checkbox checked={visible} onChange={(e) => setVisible(e.target.checked)} />
            Institution admins can see this plan and ask for it (renew, upgrade or downgrade)
          </label>
          <Field
            id="plan-purchase-method"
            label="Purchase method"
            hint="Request and approval: the institution asks and you approve. Self-serve: the institution pays online and the plan starts at once, with no approval. Online payment must be switched on in Billing settings, and a free plan is never self-serve."
          >
            {(control) => (
              <NativeSelect
                {...control}
                value={purchaseMethod}
                onChange={(e) => setPurchaseMethod(e.target.value as PurchaseMethod)}
              >
                <option value="approval">Request and approval</option>
                <option value="self_serve">Self-serve online (Buy now)</option>
                <option value="both">Both</option>
              </NativeSelect>
            )}
          </Field>
        </FormSection>

        <section className="space-y-3 border-t border-border pt-5">
          <div>
            <p className="text-sm font-medium">Features</p>
            <p className="text-sm text-muted-foreground">
              Choose what the plan includes. The last two columns say what happens to a feature
              after the grace period ends: still fully usable, view only, or hidden.
            </p>
          </div>
          <Card>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Included</TableHead>
                  <TableHead>Feature</TableHead>
                  <TableHead>After grace: institution staff</TableHead>
                  <TableHead>After grace: students</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {plan.features.map((feature: PlanFeature) => {
                  const state = features[feature.key];
                  const included = feature.is_core || Boolean(state?.included);
                  return (
                    <TableRow key={feature.key}>
                      <TableCell>
                        <Checkbox
                          aria-label={`Include ${feature.name}`}
                          checked={included}
                          disabled={feature.is_core}
                          onChange={(e) => setFeature(feature.key, { included: e.target.checked })}
                        />
                      </TableCell>
                      <TableCell>
                        <p className="font-medium">
                          {feature.name}{" "}
                          {feature.is_core ? <Badge tone="info">Always on</Badge> : null}{" "}
                          {feature.status === "coming_soon" ? <Badge>Not built yet</Badge> : null}
                        </p>
                        <p className="text-xs text-muted-foreground">{feature.description}</p>
                      </TableCell>
                      <TableCell>
                        <NativeSelect
                          aria-label={`${feature.name}: after grace, staff`}
                          value={state?.staff ?? "view_only"}
                          disabled={!included || feature.portal === "student"}
                          onChange={(e) =>
                            setFeature(feature.key, { staff: e.target.value as AfterGrace })
                          }
                        >
                          {AFTER_GRACE_OPTIONS.map((o) => (
                            <option key={o.value} value={o.value}>
                              {o.label}
                            </option>
                          ))}
                        </NativeSelect>
                      </TableCell>
                      <TableCell>
                        <NativeSelect
                          aria-label={`${feature.name}: after grace, students`}
                          value={state?.student ?? "view_only"}
                          disabled={!included || feature.portal === "staff"}
                          onChange={(e) =>
                            setFeature(feature.key, { student: e.target.value as AfterGrace })
                          }
                        >
                          {AFTER_GRACE_OPTIONS.map((o) => (
                            <option key={o.value} value={o.value}>
                              {o.label}
                            </option>
                          ))}
                        </NativeSelect>
                      </TableCell>
                    </TableRow>
                  );
                })}
              </TableBody>
            </Table>
          </Card>
        </section>

        <FormSection title="Limits" description="Leave Unlimited ticked for no limit.">
          {plan.limits.map((limit) => {
            const state = limits[limit.key] ?? { unlimited: true, value: "" };
            return (
              <div key={limit.key} className="grid grid-cols-2 items-end gap-3">
                <Field
                  id={`limit-${limit.key}`}
                  label={`${limit.name}${limit.unit === "count" ? "" : ` (${limit.unit})`}`}
                  error={errors[`limit_${limit.key}`]}
                >
                  {(control) => (
                    <Input
                      {...control}
                      inputMode="numeric"
                      value={state.value}
                      disabled={state.unlimited}
                      onChange={(e) =>
                        setLimits((current) => ({
                          ...current,
                          [limit.key]: { unlimited: false, value: e.target.value },
                        }))
                      }
                    />
                  )}
                </Field>
                <label className="flex items-center gap-2 pb-2 text-sm">
                  <Checkbox
                    checked={state.unlimited}
                    onChange={(e) =>
                      setLimits((current) => ({
                        ...current,
                        [limit.key]: {
                          unlimited: e.target.checked,
                          value: e.target.checked ? "" : state.value,
                        },
                      }))
                    }
                  />
                  Unlimited
                </label>
              </div>
            );
          })}
        </FormSection>

        <div className="flex gap-2">
          <Button type="submit" disabled={save.isPending}>
            {save.isPending ? "Saving…" : creating ? "Create plan" : "Save plan"}
          </Button>
          <Link to="/plans" className={buttonVariants({ variant: "outline" })}>
            Cancel
          </Link>
        </div>
      </form>
    </div>
  );
}
