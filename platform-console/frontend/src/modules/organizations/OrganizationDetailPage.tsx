import { ArrowLeft, Check, Edit, ExternalLink, Globe, Power, Trash2 } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router";

import { useAuth } from "@/auth/AuthProvider";
import { can } from "@/auth/permissions";
import { ConfirmDialog } from "@/components/shared/ConfirmDialog";
import { useNotify } from "@/components/shared/Notifications";
import { describeError, ErrorState, LoadingState } from "@/components/shared/States";
import { StatusBadge } from "@/components/shared/StatusBadge";
import { Button, buttonVariants } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Badge, Card, NativeSelect, Textarea } from "@/components/ui/primitives";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { formatDuration } from "@/lib/duration";
import { formatDate, formatDateTime } from "@/lib/format";
import {
  useActivateOrganization,
  useCrmProfile,
  useDeleteOrganization,
  useOrganization,
  useSuspendOrganization,
  useUpdateCrmProfile,
} from "@/modules/organizations/queries";
import { AuditPage } from "@/modules/audit/AuditPage";
import { PlanUsageTab } from "@/modules/organizations/PlanUsageTab";
import { PurchaseMethodCard } from "@/modules/organizations/PurchaseMethodCard";
import { SubscriptionCard } from "@/modules/organizations/SubscriptionCard";
import { usePlatformUserOptions } from "@/modules/platform-users/queries";

const SUSPEND_REASONS = [
  { value: "terms_violation", label: "Terms of service violation" },
  { value: "non_payment", label: "Non-payment / billing delinquent" },
  { value: "customer_request", label: "Customer requested temporary suspension" },
  { value: "security_concern", label: "Security concern or breach investigation" },
  { value: "other", label: "Other administrative reason" },
] as const;

const ACTIVATE_REASONS = [
  { value: "payment_received", label: "Payment received / account in good standing" },
  { value: "customer_request", label: "Customer requested reactivation" },
  { value: "investigation_cleared", label: "Security investigation cleared" },
  { value: "other", label: "Other administrative reason" },
] as const;

export function OrganizationDetailPage() {
  const { orgId = "" } = useParams();
  const navigate = useNavigate();
  const { permissions } = useAuth();
  const notify = useNotify();

  const canUpdate = can(permissions, "organization.update");
  const canManage = can(permissions, "organization.manage");
  // An organization owns an institution's records, so it is suspended, never deleted.
  const canDelete = false;
  const canViewCrm = can(permissions, "customer.view_all");
  const canViewSubscription = can(permissions, "subscription.view");
  const canViewAudit = can(permissions, "audit_event.view_all");
  const canUpdateCrm = can(permissions, "customer.update");

  const [confirmingAction, setConfirmingAction] = useState<
    "suspend" | "activate" | "delete" | null
  >(null);

  // CRM inline edit state
  const [editingCrm, setEditingCrm] = useState(false);
  const [crmLeadSource, setCrmLeadSource] = useState("");
  const [crmNotes, setCrmNotes] = useState("");
  const [crmAccountManagerId, setCrmAccountManagerId] = useState<string>("");

  const orgQuery = useOrganization(orgId);
  const crmQuery = useCrmProfile(orgId, canViewCrm);
  const usersQuery = usePlatformUserOptions(canUpdateCrm && editingCrm);

  const suspendMutation = useSuspendOrganization(orgId);
  const activateMutation = useActivateOrganization(orgId);
  const updateCrmMutation = useUpdateCrmProfile(orgId);
  const deleteMutation = useDeleteOrganization(orgId);

  const org = orgQuery.data;

  const handleStartEditCrm = () => {
    if (!crmQuery.data) return;
    setCrmLeadSource(crmQuery.data.lead_source || "");
    setCrmNotes(crmQuery.data.internal_notes || "");
    setCrmAccountManagerId(crmQuery.data.account_manager_id || "");
    setEditingCrm(true);
  };

  const handleSaveCrm = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!crmQuery.data) return;
    try {
      await updateCrmMutation.mutateAsync({
        version: crmQuery.data.version,
        lead_source: crmLeadSource.trim() || null,
        internal_notes: crmNotes.trim() || null,
        account_manager_id: crmAccountManagerId || null,
      });
      notify({
        tone: "success",
        title: "Customer CRM updated",
        description: "Customer profile has been updated.",
      });
      setEditingCrm(false);
    } catch (err) {
      notify({
        tone: "error",
        title: "Failed to update CRM profile",
        description: describeError(err),
      });
    }
  };

  const handleConfirmAction = async (reason: string | null) => {
    if (!confirmingAction) return;
    try {
      if (confirmingAction === "suspend") {
        await suspendMutation.mutateAsync(reason || "administrative");
        notify({
          tone: "success",
          title: "Organization suspended",
          description: `"${org?.name}" has been suspended.`,
        });
      } else if (confirmingAction === "activate") {
        await activateMutation.mutateAsync(reason || "administrative");
        notify({
          tone: "success",
          title: "Organization activated",
          description: `"${org?.name}" has been reactivated.`,
        });
      } else if (confirmingAction === "delete") {
        await deleteMutation.mutateAsync();
        notify({
          tone: "success",
          title: "Organization permanently deleted",
          description: `"${org?.name}" and all tenant records have been removed.`,
        });
        navigate("/organizations", { replace: true });
        return;
      }
      setConfirmingAction(null);
    } catch (err) {
      notify({
        tone: "error",
        title: `Failed to ${confirmingAction} organization`,
        description: describeError(err),
      });
    }
  };

  if (orgQuery.isPending) {
    return <LoadingState label="Loading organization details…" rows={5} />;
  }
  if (orgQuery.isError || !org) {
    return <ErrorState error={orgQuery.error} onRetry={() => void orgQuery.refetch()} />;
  }

  return (
    <div className="space-y-6 pb-12">
      {confirmingAction ? (
        <ConfirmDialog
          open={Boolean(confirmingAction)}
          onOpenChange={(open) => {
            if (!open) setConfirmingAction(null);
          }}
          title={
            confirmingAction === "delete"
              ? `Hard Delete ${org.name}?`
              : confirmingAction === "suspend"
                ? `Suspend ${org.name}?`
                : `Activate ${org.name}?`
          }
          description={
            confirmingAction === "delete"
              ? "WARNING: This permanently wipes the organization, customer profile, tenant workspaces, invitations, and memberships from the database. This action CANNOT be undone."
              : confirmingAction === "suspend"
                ? "Suspending this organization signs out everyone at the institution and blocks every login on the institution app. Super Admin access is unaffected and the data is kept."
                : "Activating this organization lets its administrators and members sign in to the institution app again."
          }
          confirmLabel={
            confirmingAction === "delete"
              ? "Permanently delete organization"
              : confirmingAction === "suspend"
                ? "Suspend organization"
                : "Activate organization"
          }
          destructive={confirmingAction === "suspend" || confirmingAction === "delete"}
          reasons={
            confirmingAction === "delete"
              ? undefined
              : confirmingAction === "suspend"
                ? SUSPEND_REASONS
                : ACTIVATE_REASONS
          }
          onConfirm={handleConfirmAction}
        />
      ) : null}

      <div className="flex items-center gap-4">
        <Link to="/organizations" className={buttonVariants({ variant: "ghost", size: "sm" })}>
          <ArrowLeft className="size-4" />
          All organizations
        </Link>
      </div>

      <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-semibold text-foreground">{org.name}</h1>
            <StatusBadge status={org.status} />
            <Badge tone="neutral">{org.type.replace(/_/g, " ")}</Badge>
          </div>
          <p className="mt-1 font-mono text-sm text-muted-foreground">{org.code}</p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {canUpdate ? (
            <Link
              to={`/organizations/${org.id}/edit`}
              className={buttonVariants({ variant: "outline", size: "sm" })}
            >
              <Edit className="size-3.5" />
              Edit Profile
            </Link>
          ) : null}

          {canManage ? (
            org.status === "ACTIVE" ? (
              <Button
                variant="destructive"
                size="sm"
                onClick={() => setConfirmingAction("suspend")}
              >
                <Power className="size-3.5" />
                Suspend
              </Button>
            ) : (
              <Button variant="default" size="sm" onClick={() => setConfirmingAction("activate")}>
                <Check className="size-3.5" />
                Activate
              </Button>
            )
          ) : null}

          {canDelete ? (
            <Button
              variant="outline"
              size="sm"
              className="text-destructive hover:bg-destructive/10 border-destructive/30"
              onClick={() => setConfirmingAction("delete")}
            >
              <Trash2 className="size-3.5" />
              Delete
            </Button>
          ) : null}
        </div>
      </div>

      <Tabs defaultValue="overview" className="space-y-6">
        <TabsList>
          <TabsTrigger value="overview">Overview</TabsTrigger>
          {canViewSubscription ? <TabsTrigger value="usage">Plan & Usage</TabsTrigger> : null}
          {canViewAudit ? <TabsTrigger value="activity">Activity</TabsTrigger> : null}
          <TabsTrigger value="legal">Legal & Address</TabsTrigger>
          <TabsTrigger value="contacts">Contacts & Billing</TabsTrigger>
          {canViewCrm ? <TabsTrigger value="crm">Customer CRM</TabsTrigger> : null}
        </TabsList>

        {/* Tab 1: Overview */}
        <TabsContent value="overview" className="space-y-6">
          <div className="grid gap-6 sm:grid-cols-3">
            <Card className="p-5 space-y-1">
              <span className="text-xs font-medium text-muted-foreground uppercase">Campuses</span>
              <p className="text-2xl font-bold text-foreground">
                {org.active_campuses}{" "}
                <span className="text-sm font-normal text-muted-foreground">
                  / {org.max_campuses} max
                </span>
              </p>
              <p className="text-xs text-muted-foreground">
                Provisioning status: {org.provisioning_status}
              </p>
            </Card>

            <Card className="p-5 space-y-1">
              <span className="text-xs font-medium text-muted-foreground uppercase">
                Localization
              </span>
              <p className="text-base font-semibold text-foreground">{org.timezone}</p>
              <p className="text-xs text-muted-foreground">
                Locale: {org.locale} | Format: {org.date_format}
              </p>
            </Card>

            <Card className="p-5 space-y-1">
              <span className="text-xs font-medium text-muted-foreground uppercase">Created</span>
              <p className="text-base font-semibold text-foreground">
                {formatDate(org.created_at)}
              </p>
              <p className="text-xs text-muted-foreground">
                Updated: {formatDateTime(org.updated_at)}
              </p>
            </Card>
          </div>

          {can(permissions, "subscription.view") ? (
            <SubscriptionCard orgId={org.id} />
          ) : (
            <Card className="p-6 space-y-4">
              <h2 className="text-base font-semibold text-foreground">Plan</h2>
              {org.subscription ? (
                <div className="grid gap-4 sm:grid-cols-3">
                  <div>
                    <Label className="text-muted-foreground">Plan</Label>
                    <p className="text-sm font-medium text-foreground">
                      {org.subscription.plan_name}
                    </p>
                  </div>
                  <div>
                    <Label className="text-muted-foreground">Term started</Label>
                    <p className="text-sm text-foreground">
                      {org.subscription.term_start
                        ? formatDateTime(org.subscription.term_start)
                        : "—"}
                    </p>
                  </div>
                  <div>
                    <Label className="text-muted-foreground">Term ends</Label>
                    <p className="text-sm text-foreground">
                      {org.subscription.term_end
                        ? formatDateTime(org.subscription.term_end)
                        : formatDuration(null)}
                    </p>
                  </div>
                </div>
              ) : (
                <p className="text-sm text-muted-foreground">
                  No plan is assigned, so this institution has no feature or usage restrictions.
                </p>
              )}
            </Card>
          )}

          <Card className="p-6 space-y-4">
            <h2 className="text-base font-semibold text-foreground">General Information</h2>
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <Label className="text-muted-foreground">Website</Label>
                {org.website ? (
                  <a
                    href={org.website}
                    target="_blank"
                    rel="noreferrer"
                    className="flex items-center gap-1.5 text-sm font-medium text-primary hover:underline"
                  >
                    <Globe className="size-3.5" />
                    {org.website}
                    <ExternalLink className="size-3" />
                  </a>
                ) : (
                  <p className="text-sm text-foreground">—</p>
                )}
              </div>
              <div>
                <Label className="text-muted-foreground">Billing Currency</Label>
                <p className="font-mono text-sm text-foreground">{org.billing_currency}</p>
              </div>
              <div className="sm:col-span-2">
                <Label className="text-muted-foreground">Description</Label>
                <p className="text-sm text-foreground">
                  {org.description || "No description provided."}
                </p>
              </div>
            </div>
          </Card>
        </TabsContent>

        {canViewSubscription ? (
          <TabsContent value="usage" className="space-y-6">
            <PlanUsageTab orgId={org.id} />
            <PurchaseMethodCard
              orgId={org.id}
              canManage={can(permissions, "subscription.manage")}
            />
          </TabsContent>
        ) : null}

        {canViewAudit ? (
          <TabsContent value="activity" className="space-y-6">
            <AuditPage organizationId={org.id} />
          </TabsContent>
        ) : null}

        {/* Tab 2: Legal & Address */}
        <TabsContent value="legal" className="space-y-6">
          <div className="grid gap-6 sm:grid-cols-2">
            <Card className="p-6 space-y-4">
              <h2 className="text-base font-semibold text-foreground">Legal & Registration</h2>
              <div className="space-y-3">
                <div>
                  <Label className="text-muted-foreground">Legal Entity Name</Label>
                  <p className="text-sm font-medium text-foreground">{org.legal_name || "—"}</p>
                </div>
                <div>
                  <Label className="text-muted-foreground">Registration Number</Label>
                  <p className="font-mono text-sm text-foreground">
                    {org.registration_number || "—"}
                  </p>
                </div>
                <div>
                  <Label className="text-muted-foreground">Tax ID / VAT</Label>
                  <p className="font-mono text-sm text-foreground">{org.tax_id || "—"}</p>
                </div>
              </div>
            </Card>

            <Card className="p-6 space-y-4">
              <h2 className="text-base font-semibold text-foreground">Registered Headquarters</h2>
              <div className="space-y-1 text-sm text-foreground">
                <p className="font-medium">
                  {org.registered_address_line1 || "No address on file"}
                </p>
                {org.registered_address_line2 ? <p>{org.registered_address_line2}</p> : null}
                <p>
                  {[org.registered_city, org.registered_state, org.registered_postal_code]
                    .filter(Boolean)
                    .join(", ")}
                </p>
                <p className="font-semibold text-muted-foreground">{org.country || "—"}</p>
              </div>
            </Card>
          </div>
        </TabsContent>

        {/* Tab 3: Contacts & Billing */}
        <TabsContent value="contacts" className="space-y-6">
          <div className="grid gap-6 sm:grid-cols-2">
            <Card className="p-6 space-y-4">
              <h2 className="text-base font-semibold text-foreground">Primary Contact</h2>
              <div className="space-y-3">
                <div>
                  <Label className="text-muted-foreground">Contact Name</Label>
                  <p className="text-sm font-medium text-foreground">
                    {org.primary_contact_name || "—"}
                  </p>
                  {org.primary_contact_designation ? (
                    <p className="text-xs text-muted-foreground">
                      {org.primary_contact_designation}
                    </p>
                  ) : null}
                </div>
                <div>
                  <Label className="text-muted-foreground">Email</Label>
                  <p className="text-sm text-foreground">{org.primary_contact_email || "—"}</p>
                </div>
                <div>
                  <Label className="text-muted-foreground">Phone Numbers</Label>
                  <p className="text-sm text-foreground">{org.primary_contact_phone || "—"}</p>
                  {org.primary_contact_alternate_phone ? (
                    <p className="text-xs text-muted-foreground">
                      Alt: {org.primary_contact_alternate_phone}
                    </p>
                  ) : null}
                </div>
              </div>
            </Card>

            <Card className="p-6 space-y-4">
              <h2 className="text-base font-semibold text-foreground">Billing Contact & Address</h2>
              <div className="space-y-3">
                <div>
                  <Label className="text-muted-foreground">Billing Contact</Label>
                  <p className="text-sm font-medium text-foreground">
                    {org.billing_contact_name || "—"}
                  </p>
                  <p className="text-xs text-muted-foreground">{org.billing_contact_email || ""}</p>
                  <p className="text-xs text-muted-foreground">{org.billing_contact_phone || ""}</p>
                </div>
                <div>
                  <Label className="text-muted-foreground">Billing Address</Label>
                  {org.billing_same_as_registered ? (
                    <Badge tone="info" className="mt-1">
                      Same as registered address
                    </Badge>
                  ) : (
                    <div className="mt-1 text-sm text-foreground">
                      <p>{org.billing_address_line1 || "—"}</p>
                      {org.billing_address_line2 ? <p>{org.billing_address_line2}</p> : null}
                      <p>
                        {[org.billing_city, org.billing_state, org.billing_postal_code]
                          .filter(Boolean)
                          .join(", ")}
                      </p>
                      <p className="font-semibold text-muted-foreground">
                        {org.billing_country || "—"}
                      </p>
                    </div>
                  )}
                </div>
              </div>
            </Card>
          </div>
        </TabsContent>

        {/* Tab 4: Customer CRM */}
        {canViewCrm ? (
          <TabsContent value="crm" className="space-y-6">
            <Card className="p-6 space-y-6">
              <div className="flex items-center justify-between border-b border-border pb-3">
                <div>
                  <h2 className="text-base font-semibold text-foreground">
                    Internal Customer CRM Profile
                  </h2>
                  <p className="text-xs text-muted-foreground">
                    Restricted internal metadata and commercial notes (ADR-0044).
                  </p>
                </div>
                {canUpdateCrm && !editingCrm ? (
                  <Button variant="outline" size="sm" onClick={handleStartEditCrm}>
                    <Edit className="size-3.5" />
                    Edit CRM Info
                  </Button>
                ) : null}
              </div>

              {editingCrm ? (
                <form onSubmit={handleSaveCrm} className="space-y-4">
                  <div className="grid gap-4 sm:grid-cols-2">
                    <div>
                      <Label htmlFor="crm-lead">Lead Source</Label>
                      <Input
                        id="crm-lead"
                        value={crmLeadSource}
                        onChange={(e) => setCrmLeadSource(e.target.value)}
                        placeholder="Inbound Website, Conference..."
                      />
                    </div>
                    <div>
                      <Label htmlFor="crm-account-manager">Account Manager</Label>
                      <NativeSelect
                        id="crm-account-manager"
                        value={crmAccountManagerId}
                        onChange={(e) => setCrmAccountManagerId(e.target.value)}
                      >
                        <option value="">Unassigned</option>
                        {(usersQuery.data?.items ?? []).map((user) => (
                          <option key={user.id} value={user.id}>
                            {user.full_name} ({user.email})
                          </option>
                        ))}
                      </NativeSelect>
                    </div>
                    <div className="sm:col-span-2">
                      <Label htmlFor="crm-notes">Internal Commercial Notes</Label>
                      <Textarea
                        id="crm-notes"
                        rows={4}
                        value={crmNotes}
                        onChange={(e) => setCrmNotes(e.target.value)}
                        placeholder="Account negotiation context, SLAs, compliance commitments..."
                      />
                    </div>
                  </div>

                  <div className="flex justify-end gap-2 pt-2">
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      onClick={() => setEditingCrm(false)}
                    >
                      Cancel
                    </Button>
                    <Button
                      type="submit"
                      variant="default"
                      size="sm"
                      disabled={updateCrmMutation.isPending}
                    >
                      Save CRM
                    </Button>
                  </div>
                </form>
              ) : (
                <div className="grid gap-4 sm:grid-cols-2">
                  <div>
                    <Label className="text-muted-foreground">Lead Source</Label>
                    <p className="text-sm text-foreground">{crmQuery.data?.lead_source || "—"}</p>
                  </div>
                  <div>
                    <Label className="text-muted-foreground">Account Manager</Label>
                    <p className="text-sm text-foreground">
                      {crmQuery.data?.account_manager_name || "Unassigned"}
                    </p>
                  </div>
                  <div className="sm:col-span-2">
                    <Label className="text-muted-foreground">Internal Notes</Label>
                    <p className="rounded-lg border border-border bg-muted/20 p-4 text-sm text-foreground whitespace-pre-wrap">
                      {crmQuery.data?.internal_notes || "No internal notes recorded."}
                    </p>
                  </div>
                  {crmQuery.data?.updated_at ? (
                    <div className="sm:col-span-2 text-xs text-muted-foreground">
                      Last CRM update: {formatDateTime(crmQuery.data.updated_at)}
                    </div>
                  ) : null}
                </div>
              )}
            </Card>
          </TabsContent>
        ) : null}
      </Tabs>
    </div>
  );
}
