import { ArrowLeft, Check, Loader2 } from "lucide-react";
import type React from "react";
import { useEffect, useRef, useState } from "react";
import { Link, useBlocker, useNavigate, useParams } from "react-router";

import { type OrganizationType, type UpdateOrganizationPayload } from "@/api/platform";
import { useAuth } from "@/auth/AuthProvider";
import { can } from "@/auth/permissions";
import { ConfirmDialog } from "@/components/shared/ConfirmDialog";
import { useNotify } from "@/components/shared/Notifications";
import { PageHeader } from "@/components/shared/PageHeader";
import { describeError, ErrorState, LoadingState } from "@/components/shared/States";
import { Button, buttonVariants } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Checkbox, NativeSelect, Textarea } from "@/components/ui/primitives";
import {
  useCrmProfile,
  useOrganization,
  useUpdateCrmProfile,
  useUpdateOrganizationProfile,
} from "@/modules/organizations/queries";
import { usePlatformUserOptions } from "@/modules/platform-users/queries";
import { PlanSelect } from "@/modules/plans/PlanSelect";

const TYPE_OPTIONS: Array<{ value: OrganizationType; label: string }> = [
  { value: "CORPORATE", label: "Corporate" },
  { value: "UNIVERSITY", label: "University" },
  { value: "EDUCATION_GROUP", label: "Education Group" },
  { value: "SINGLE_INSTITUTION", label: "Single Institution" },
  { value: "TRAINING_PROVIDER", label: "Training Provider" },
];

const DATE_FORMAT_OPTIONS = [
  { value: "YYYY-MM-DD", label: "YYYY-MM-DD (ISO standard)" },
  { value: "DD/MM/YYYY", label: "DD/MM/YYYY" },
  { value: "MM/DD/YYYY", label: "MM/DD/YYYY" },
] as const;

export function OrganizationEditPage() {
  const { orgId = "" } = useParams();
  const navigate = useNavigate();
  const notify = useNotify();
  const { permissions } = useAuth();

  const canCrm = can(permissions, "customer.view_all") || can(permissions, "customer.update");
  const canUpdateCrm = can(permissions, "customer.update");
  const canChoosePlan = can(permissions, "plan.update") && can(permissions, "plan.view");

  const orgQuery = useOrganization(orgId);
  const crmQuery = useCrmProfile(orgId, canCrm);
  const usersQuery = usePlatformUserOptions(canCrm);
  const updateMutation = useUpdateOrganizationProfile(orgId);
  const updateCrmMutation = useUpdateCrmProfile(orgId);

  const org = orgQuery.data;
  const crm = crmQuery.data;

  // Form Fields State
  const [name, setName] = useState("");
  const [type, setType] = useState<OrganizationType>("CORPORATE");
  const [maxCampuses, setMaxCampuses] = useState("1");
  const [planId, setPlanId] = useState("");
  const [website, setWebsite] = useState("");
  const [description, setDescription] = useState("");

  const [timezone, setTimezone] = useState("UTC");
  const [locale, setLocale] = useState("en");
  const [dateFormat, setDateFormat] = useState<"YYYY-MM-DD" | "DD/MM/YYYY" | "MM/DD/YYYY">(
    "YYYY-MM-DD",
  );

  const [legalName, setLegalName] = useState("");
  const [registrationNumber, setRegistrationNumber] = useState("");
  const [taxId, setTaxId] = useState("");

  const [regLine1, setRegLine1] = useState("");
  const [regLine2, setRegLine2] = useState("");
  const [regCity, setRegCity] = useState("");
  const [regState, setRegState] = useState("");
  const [regPostalCode, setRegPostalCode] = useState("");
  const [country, setCountry] = useState("");

  const [primaryName, setPrimaryName] = useState("");
  const [primaryDesignation, setPrimaryDesignation] = useState("");
  const [primaryEmail, setPrimaryEmail] = useState("");
  const [primaryPhone, setPrimaryPhone] = useState("");
  const [primaryAltPhone, setPrimaryAltPhone] = useState("");

  const [billingCurrency, setBillingCurrency] = useState("USD");
  const [billingSameAsRegistered, setBillingSameAsRegistered] = useState(true);
  const [billLine1, setBillLine1] = useState("");
  const [billLine2, setBillLine2] = useState("");
  const [billCity, setBillCity] = useState("");
  const [billState, setBillState] = useState("");
  const [billPostalCode, setBillPostalCode] = useState("");
  const [billCountry, setBillCountry] = useState("");
  const [billContactName, setBillContactName] = useState("");
  const [billContactEmail, setBillContactEmail] = useState("");
  const [billContactPhone, setBillContactPhone] = useState("");

  // Administrator Invitation State
  const [adminEmail, setAdminEmail] = useState("");
  const [resendInvitation, setResendInvitation] = useState(false);
  const [revokePreviousAdmin, setRevokePreviousAdmin] = useState(false);

  // CRM State
  const [leadSource, setLeadSource] = useState("");
  const [internalNotes, setInternalNotes] = useState("");
  const [accountManagerId, setAccountManagerId] = useState("");

  const [isSubmittedSuccess, setIsSubmittedSuccess] = useState(false);
  const [isDirty, setIsDirty] = useState(false);
  // Set synchronously right before navigating after a save: state would still be stale inside the blocker.
  const savedRef = useRef(false);

  // Prepopulate form when data arrives
  useEffect(() => {
    if (!org) return;
    setName(org.name || "");
    setType(org.type);
    setMaxCampuses(String(org.max_campuses || 1));
    setPlanId(org.subscription?.plan_id ?? "");
    setWebsite(org.website || "");
    setDescription(org.description || "");
    setTimezone(org.timezone || "UTC");
    setLocale(org.locale || "en");
    setDateFormat(org.date_format || "YYYY-MM-DD");
    setLegalName(org.legal_name || "");
    setRegistrationNumber(org.registration_number || "");
    setTaxId(org.tax_id || "");
    setRegLine1(org.registered_address_line1 || "");
    setRegLine2(org.registered_address_line2 || "");
    setRegCity(org.registered_city || "");
    setRegState(org.registered_state || "");
    setRegPostalCode(org.registered_postal_code || "");
    setCountry(org.country || "");
    setPrimaryName(org.primary_contact_name || "");
    setPrimaryDesignation(org.primary_contact_designation || "");
    setPrimaryEmail(org.primary_contact_email || "");
    setPrimaryPhone(org.primary_contact_phone || "");
    setPrimaryAltPhone(org.primary_contact_alternate_phone || "");
    setBillingCurrency(org.billing_currency || "USD");
    setBillingSameAsRegistered(org.billing_same_as_registered);
    setBillLine1(org.billing_address_line1 || "");
    setBillLine2(org.billing_address_line2 || "");
    setBillCity(org.billing_city || "");
    setBillState(org.billing_state || "");
    setBillPostalCode(org.billing_postal_code || "");
    setBillCountry(org.billing_country || "");
    setBillContactName(org.billing_contact_name || "");
    setBillContactEmail(org.billing_contact_email || "");
    setBillContactPhone(org.billing_contact_phone || "");
    setAdminEmail(org.admin_email || org.primary_contact_email || "");
  }, [org]);

  // Prepopulate CRM data when it arrives
  useEffect(() => {
    if (!crm) return;
    setLeadSource(crm.lead_source || "");
    setInternalNotes(crm.internal_notes || "");
    setAccountManagerId(crm.account_manager_id || "");
  }, [crm]);

  // Administrator rules (mirrored and enforced by the API):
  //  - the e-mail field only records the administrator; ONLY "Send invitation" emails anyone;
  //  - "Revoke" suspends every administrator that existed before this save, even if the e-mail is
  //    unchanged;
  //  - the same person cannot be revoked and invited at once; an activated admin needs no invite.
  const currentAdminEmail = (org?.admin_email ?? "").trim().toLowerCase();
  const typedAdminEmail = adminEmail.trim().toLowerCase();
  const adminEmailChanged = typedAdminEmail !== "" && typedAdminEmail !== currentAdminEmail;
  let adminError: string | null = null;
  if (resendInvitation && revokePreviousAdmin && !adminEmailChanged) {
    adminError =
      "You cannot revoke and invite the same administrator. Change the Admin Email to a new person, or untick one option.";
  } else if (
    resendInvitation &&
    !adminEmailChanged &&
    org?.admin_invitation_status === "ACCEPTED"
  ) {
    adminError =
      "This administrator has already activated the account, so no invitation is needed.";
  }
  const [confirmRevokeOpen, setConfirmRevokeOpen] = useState(false);

  // Dirty navigation blocker
  const blocker = useBlocker(
    ({ currentLocation, nextLocation }) =>
      isDirty &&
      !isSubmittedSuccess &&
      !savedRef.current &&
      currentLocation.pathname !== nextLocation.pathname,
  );

  const handleSubmit = (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (!org || updateMutation.isPending) return;
    if (adminError) {
      notify({ tone: "error", title: "Check the administrator options", description: adminError });
      return;
    }
    if (revokePreviousAdmin) {
      setConfirmRevokeOpen(true); // revoking signs people out at once: ask first
      return;
    }
    void save();
  };

  const save = async () => {
    if (!org || updateMutation.isPending) return;

    const payload: UpdateOrganizationPayload = {
      version: org.version,
      name: name.trim(),
      type,
      max_campuses: Number.parseInt(maxCampuses, 10) || 1,
      billing_currency: billingCurrency.trim().toUpperCase(),
      timezone: timezone.trim() || "UTC",
      locale: locale.trim() || "en",
      date_format: dateFormat,
      website: website.trim() || null,
      description: description.trim() || null,
      legal_name: legalName.trim() || null,
      registration_number: registrationNumber.trim() || null,
      tax_id: taxId.trim() || null,
      registered_address_line1: regLine1.trim() || null,
      registered_address_line2: regLine2.trim() || null,
      registered_city: regCity.trim() || null,
      registered_state: regState.trim() || null,
      registered_postal_code: regPostalCode.trim() || null,
      country: country.trim() || null,
      primary_contact_name: primaryName.trim() || null,
      primary_contact_designation: primaryDesignation.trim() || null,
      primary_contact_email: primaryEmail.trim() || null,
      primary_contact_phone: primaryPhone.trim() || null,
      primary_contact_alternate_phone: primaryAltPhone.trim() || null,
      billing_same_as_registered: billingSameAsRegistered,
      billing_contact_name: billContactName.trim() || null,
      billing_contact_email: billContactEmail.trim() || null,
      billing_contact_phone: billContactPhone.trim() || null,
      admin_email: adminEmail.trim() || null,
      resend_admin_invitation: resendInvitation,
      revoke_previous_admin: revokePreviousAdmin,
    };

    if (!billingSameAsRegistered) {
      payload.billing_address_line1 = billLine1.trim() || null;
      payload.billing_address_line2 = billLine2.trim() || null;
      payload.billing_city = billCity.trim() || null;
      payload.billing_state = billState.trim() || null;
      payload.billing_postal_code = billPostalCode.trim() || null;
      payload.billing_country = billCountry.trim() || null;
    }

    const currentPlanId = org.subscription?.plan_id ?? "";
    if (canChoosePlan && planId && planId !== currentPlanId) payload.plan_id = planId;

    try {
      const updated = await updateMutation.mutateAsync(payload);
      if (canUpdateCrm && crm) {
        const trimmedLead = leadSource.trim() || null;
        const trimmedNotes = internalNotes.trim() || null;
        const chosenMgr = accountManagerId.trim() || null;
        const currentLead = crm.lead_source || null;
        const currentNotes = crm.internal_notes || null;
        const currentMgr = crm.account_manager_id || null;

        if (
          trimmedLead !== currentLead ||
          trimmedNotes !== currentNotes ||
          chosenMgr !== currentMgr
        ) {
          await updateCrmMutation.mutateAsync({
            version: crm.version,
            lead_source: trimmedLead,
            internal_notes: trimmedNotes,
            account_manager_id: chosenMgr,
          });
        }
      }
      savedRef.current = true;
      setIsSubmittedSuccess(true);
      const change = updated.admin_change;
      const notes: string[] = [];
      if (payload.plan_id) {
        notes.push(
          updated.entitlements_pushed === false
            ? "Plan changed, but the institution service could not be reached yet: use Apply on the Plans page."
            : "Plan changed.",
        );
      }
      if (change?.created) notes.push("New administrator recorded.");
      if (change && change.revoked > 0) {
        notes.push(`${change.revoked} previous administrator(s) revoked and signed out.`);
      }
      if (change?.invited) {
        notes.push(
          change.email_queued
            ? "Invitation email sent."
            : "Invitation created, but the email could not be sent.",
        );
      } else if (change?.created) {
        notes.push("No invitation was sent.");
      }
      notify({
        tone: "success",
        title: "Organization updated",
        description: ["Organization profile has been saved successfully.", ...notes].join(" "),
      });
      navigate(`/organizations/${orgId}`);
    } catch (err) {
      notify({
        tone: "error",
        title: "Failed to update organization",
        description: describeError(err),
      });
    }
  };

  if (orgQuery.isPending) {
    return <LoadingState label="Loading organization…" rows={5} />;
  }
  if (orgQuery.isError || !org) {
    return <ErrorState error={orgQuery.error} onRetry={() => void orgQuery.refetch()} />;
  }

  return (
    <div className="space-y-6 pb-12">
      <ConfirmDialog
        open={blocker.state === "blocked"}
        onOpenChange={(open) => {
          if (!open) blocker.reset?.();
        }}
        title="Unsaved changes"
        description="You have unsaved changes in this organization profile. Leaving will discard them."
        confirmLabel="Leave page"
        destructive
        onConfirm={() => blocker.proceed?.()}
      />

      <ConfirmDialog
        open={confirmRevokeOpen}
        onOpenChange={setConfirmRevokeOpen}
        title="Revoke administrator access?"
        description="Every current administrator of this organization will be suspended and signed out immediately. Until a new administrator is invited and accepts, nobody can sign in as institution admin."
        confirmLabel="Revoke and save"
        destructive
        onConfirm={async () => {
          setConfirmRevokeOpen(false);
          await save();
        }}
      />

      <div className="flex items-center gap-4">
        <Link
          to={`/organizations/${orgId}`}
          className={buttonVariants({ variant: "ghost", size: "sm" })}
        >
          <ArrowLeft className="size-4" />
          Back to organization
        </Link>
      </div>

      <PageHeader
        title={`Edit ${org.name}`}
        description={`Organization code: ${org.code} | Current version: ${org.version}`}
      />

      <form onSubmit={handleSubmit} onChange={() => setIsDirty(true)} className="space-y-8">
        {/* Section 1: Basic Information */}
        <div className="rounded-xl border border-border bg-card p-6 shadow-xs">
          <div className="mb-4 border-b border-border pb-3">
            <h2 className="text-base font-semibold text-foreground">1. Basic Information</h2>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <Label htmlFor="edit-name">Organization Name *</Label>
              <Input
                id="edit-name"
                value={name}
                onChange={(e) => setName(e.target.value)}
                required
              />
            </div>

            <div>
              <Label htmlFor="edit-type">Organization Type</Label>
              <NativeSelect
                id="edit-type"
                value={type}
                onChange={(e) => setType(e.target.value as OrganizationType)}
              >
                {TYPE_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </NativeSelect>
            </div>

            <div>
              <Label htmlFor="edit-max-ws">Max Campuses *</Label>
              <Input
                id="edit-max-ws"
                type="number"
                min="1"
                value={maxCampuses}
                onChange={(e) => setMaxCampuses(e.target.value)}
                required
              />
              <p className="mt-1 text-xs text-muted-foreground">
                Currently active campuses: {org.active_campuses}. The institution cannot add
                campuses beyond this limit.
              </p>
            </div>

            {canChoosePlan ? (
              <PlanSelect
                id="edit-plan"
                value={planId}
                onChange={setPlanId}
                noneLabel={org.subscription ? undefined : "No plan (no restrictions)"}
                hint={
                  org.subscription
                    ? "Changing the plan starts a new term on the new plan from now."
                    : "Choosing a plan applies its features and limits, and starts its term now."
                }
              />
            ) : null}

            <div>
              <Label htmlFor="edit-website">Website URL</Label>
              <Input
                id="edit-website"
                type="url"
                value={website}
                onChange={(e) => setWebsite(e.target.value)}
              />
            </div>

            <div className="sm:col-span-2">
              <Label htmlFor="edit-description">Description</Label>
              <Textarea
                id="edit-description"
                rows={2}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
              />
            </div>
          </div>
        </div>

        {/* Section 2: Localization */}
        <div className="rounded-xl border border-border bg-card p-6 shadow-xs">
          <div className="mb-4 border-b border-border pb-3">
            <h2 className="text-base font-semibold text-foreground">
              2. Localization & Formatting
            </h2>
          </div>
          <div className="grid gap-4 sm:grid-cols-3">
            <div>
              <Label htmlFor="edit-timezone">Timezone</Label>
              <Input
                id="edit-timezone"
                value={timezone}
                onChange={(e) => setTimezone(e.target.value)}
              />
            </div>
            <div>
              <Label htmlFor="edit-locale">Locale</Label>
              <Input id="edit-locale" value={locale} onChange={(e) => setLocale(e.target.value)} />
            </div>
            <div>
              <Label htmlFor="edit-date-format">Date Format</Label>
              <NativeSelect
                id="edit-date-format"
                value={dateFormat}
                onChange={(e) =>
                  setDateFormat(e.target.value as "YYYY-MM-DD" | "DD/MM/YYYY" | "MM/DD/YYYY")
                }
              >
                {DATE_FORMAT_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </NativeSelect>
            </div>
          </div>
        </div>

        {/* Section 3: Legal & Headquarters */}
        <div className="rounded-xl border border-border bg-card p-6 shadow-xs">
          <div className="mb-4 border-b border-border pb-3">
            <h2 className="text-base font-semibold text-foreground">3. Legal & Headquarters</h2>
          </div>
          <div className="grid gap-4 sm:grid-cols-3">
            <div>
              <Label htmlFor="edit-legal-name">Legal Entity Name</Label>
              <Input
                id="edit-legal-name"
                value={legalName}
                onChange={(e) => setLegalName(e.target.value)}
              />
            </div>
            <div>
              <Label htmlFor="edit-reg-num">Registration Number</Label>
              <Input
                id="edit-reg-num"
                value={registrationNumber}
                onChange={(e) => setRegistrationNumber(e.target.value)}
              />
            </div>
            <div>
              <Label htmlFor="edit-tax-id">Tax ID / VAT</Label>
              <Input id="edit-tax-id" value={taxId} onChange={(e) => setTaxId(e.target.value)} />
            </div>

            <div className="sm:col-span-3 grid gap-4 sm:grid-cols-2 pt-2 border-t border-border">
              <div className="sm:col-span-2">
                <Label htmlFor="edit-reg-l1">Address Line 1</Label>
                <Input
                  id="edit-reg-l1"
                  value={regLine1}
                  onChange={(e) => setRegLine1(e.target.value)}
                />
              </div>
              <div className="sm:col-span-2">
                <Label htmlFor="edit-reg-l2">Address Line 2</Label>
                <Input
                  id="edit-reg-l2"
                  value={regLine2}
                  onChange={(e) => setRegLine2(e.target.value)}
                />
              </div>
              <div>
                <Label htmlFor="edit-reg-city">City</Label>
                <Input
                  id="edit-reg-city"
                  value={regCity}
                  onChange={(e) => setRegCity(e.target.value)}
                />
              </div>
              <div>
                <Label htmlFor="edit-reg-state">State / Province</Label>
                <Input
                  id="edit-reg-state"
                  value={regState}
                  onChange={(e) => setRegState(e.target.value)}
                />
              </div>
              <div>
                <Label htmlFor="edit-reg-zip">Postal Code</Label>
                <Input
                  id="edit-reg-zip"
                  value={regPostalCode}
                  onChange={(e) => setRegPostalCode(e.target.value)}
                />
              </div>
              <div>
                <Label htmlFor="edit-reg-country">Country</Label>
                <Input
                  id="edit-reg-country"
                  value={country}
                  onChange={(e) => setCountry(e.target.value)}
                />
              </div>
            </div>
          </div>
        </div>

        {/* Section 4: Primary Contact */}
        <div className="rounded-xl border border-border bg-card p-6 shadow-xs">
          <div className="mb-4 border-b border-border pb-3">
            <h2 className="text-base font-semibold text-foreground">4. Primary Contact</h2>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <Label htmlFor="edit-prim-name">Contact Name</Label>
              <Input
                id="edit-prim-name"
                value={primaryName}
                onChange={(e) => setPrimaryName(e.target.value)}
              />
            </div>
            <div>
              <Label htmlFor="edit-prim-desig">Designation</Label>
              <Input
                id="edit-prim-desig"
                value={primaryDesignation}
                onChange={(e) => setPrimaryDesignation(e.target.value)}
              />
            </div>
            <div>
              <Label htmlFor="edit-prim-email">Email</Label>
              <Input
                id="edit-prim-email"
                type="email"
                value={primaryEmail}
                onChange={(e) => setPrimaryEmail(e.target.value)}
              />
            </div>
            <div>
              <Label htmlFor="edit-prim-phone">Phone Number</Label>
              <Input
                id="edit-prim-phone"
                type="tel"
                value={primaryPhone}
                onChange={(e) => setPrimaryPhone(e.target.value)}
              />
            </div>
          </div>
        </div>

        {/* Section 5: Billing & Currency */}
        <div className="rounded-xl border border-border bg-card p-6 shadow-xs">
          <div className="mb-4 border-b border-border pb-3">
            <h2 className="text-base font-semibold text-foreground">5. Billing & Currency</h2>
          </div>
          <div className="grid gap-4 sm:grid-cols-3">
            <div>
              <Label htmlFor="edit-currency">Billing Currency *</Label>
              <Input
                id="edit-currency"
                value={billingCurrency}
                onChange={(e) => setBillingCurrency(e.target.value.toUpperCase())}
                className="font-mono uppercase"
                required
              />
            </div>

            <div className="sm:col-span-3">
              <label className="flex items-center gap-2 cursor-pointer pt-2">
                <Checkbox
                  checked={billingSameAsRegistered}
                  onChange={(e) => setBillingSameAsRegistered(e.target.checked)}
                />
                <span className="text-sm font-medium text-foreground">
                  Billing address is the same as registered address
                </span>
              </label>
              <p className="mt-1 text-xs text-muted-foreground">
                When checked, registered address changes will automatically synchronize to billing.
              </p>
            </div>

            {!billingSameAsRegistered ? (
              <div className="sm:col-span-3 grid gap-4 sm:grid-cols-2 rounded-lg border border-border bg-muted/20 p-4">
                <div className="sm:col-span-2">
                  <Label htmlFor="edit-bill-l1">Billing Address Line 1</Label>
                  <Input
                    id="edit-bill-l1"
                    value={billLine1}
                    onChange={(e) => setBillLine1(e.target.value)}
                  />
                </div>
                <div className="sm:col-span-2">
                  <Label htmlFor="edit-bill-l2">Billing Address Line 2</Label>
                  <Input
                    id="edit-bill-l2"
                    value={billLine2}
                    onChange={(e) => setBillLine2(e.target.value)}
                  />
                </div>
                <div>
                  <Label htmlFor="edit-bill-city">City</Label>
                  <Input
                    id="edit-bill-city"
                    value={billCity}
                    onChange={(e) => setBillCity(e.target.value)}
                  />
                </div>
                <div>
                  <Label htmlFor="edit-bill-state">State / Province</Label>
                  <Input
                    id="edit-bill-state"
                    value={billState}
                    onChange={(e) => setBillState(e.target.value)}
                  />
                </div>
                <div>
                  <Label htmlFor="edit-bill-zip">Postal Code</Label>
                  <Input
                    id="edit-bill-zip"
                    value={billPostalCode}
                    onChange={(e) => setBillPostalCode(e.target.value)}
                  />
                </div>
                <div>
                  <Label htmlFor="edit-bill-country">Country</Label>
                  <Input
                    id="edit-bill-country"
                    value={billCountry}
                    onChange={(e) => setBillCountry(e.target.value)}
                  />
                </div>
              </div>
            ) : null}

            <div>
              <Label htmlFor="edit-bill-name">Billing Contact Name</Label>
              <Input
                id="edit-bill-name"
                value={billContactName}
                onChange={(e) => setBillContactName(e.target.value)}
              />
            </div>
            <div>
              <Label htmlFor="edit-bill-email">Billing Contact Email</Label>
              <Input
                id="edit-bill-email"
                type="email"
                value={billContactEmail}
                onChange={(e) => setBillContactEmail(e.target.value)}
              />
            </div>
            <div>
              <Label htmlFor="edit-bill-phone">Billing Contact Phone</Label>
              <Input
                id="edit-bill-phone"
                type="tel"
                value={billContactPhone}
                onChange={(e) => setBillContactPhone(e.target.value)}
              />
            </div>
          </div>
        </div>

        {/* SECTION 7: Administrator & Customer Details */}
        <div className="rounded-xl border border-border bg-card p-6 shadow-xs">
          <div className="mb-4 border-b border-border pb-3">
            <h2 className="text-base font-semibold text-foreground">
              7. Initial Administrator & Customer Details
            </h2>
            <p className="text-xs text-muted-foreground">
              Administrator contact reference and internal customer CRM details.
            </p>
          </div>

          <div className="space-y-6">
            <div className="rounded-lg border border-border bg-muted/20 p-4 space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <h3 className="text-sm font-semibold text-foreground">
                    Initial Organization Administrator
                  </h3>
                  <p className="text-xs text-muted-foreground">
                    Initial administrator credentials & invitation management.
                  </p>
                </div>
                {org?.admin_invitation_status ? (
                  <span className="text-xs font-mono px-2 py-0.5 rounded bg-muted border border-border">
                    Status: {org.admin_invitation_status}
                  </span>
                ) : null}
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <Label htmlFor="edit-admin-email">Admin Email *</Label>
                  <Input
                    id="edit-admin-email"
                    type="email"
                    value={adminEmail}
                    onChange={(e) => setAdminEmail(e.target.value)}
                    placeholder="admin@organization.edu"
                  />
                  <p className="text-xs text-muted-foreground mt-1">
                    You can update the admin email address at any time.
                  </p>
                </div>

                <div className="flex flex-col justify-end space-y-3 pb-1">
                  <div>
                    <div className="flex items-center gap-2">
                      <Checkbox
                        id="edit-resend-invite"
                        checked={resendInvitation}
                        onChange={(e) => setResendInvitation(e.target.checked)}
                      />
                      <Label
                        htmlFor="edit-resend-invite"
                        className="cursor-pointer text-sm font-normal"
                      >
                        Send invitation to this admin email
                      </Label>
                    </div>
                    <p className="text-xs text-muted-foreground ml-6 mt-0.5">
                      The only option that emails an invitation (to the Admin Email above). If
                      unchecked, nobody is emailed: a new admin is only recorded. Also restores a
                      revoked admin.
                    </p>
                  </div>

                  <div>
                    <div className="flex items-center gap-2">
                      <Checkbox
                        id="edit-revoke-prev-admin"
                        checked={revokePreviousAdmin}
                        onChange={(e) => setRevokePreviousAdmin(e.target.checked)}
                      />
                      <Label
                        htmlFor="edit-revoke-prev-admin"
                        className="cursor-pointer text-sm font-medium text-amber-700 dark:text-amber-400"
                      >
                        Immediately revoke previous administrator access
                      </Label>
                    </div>
                    <p className="text-xs text-muted-foreground ml-6 mt-0.5">
                      Suspends every current administrator and signs them out immediately, even if
                      the email is unchanged. Invite them again later to restore access.
                    </p>
                  </div>

                  {adminError ? (
                    <p role="alert" className="text-xs font-medium text-destructive">
                      {adminError}
                    </p>
                  ) : null}
                </div>
              </div>
            </div>

            {canCrm ? (
              <div className="space-y-4 pt-2">
                <div>
                  <h3 className="text-sm font-semibold text-foreground">
                    Internal Customer Info (CRM)
                  </h3>
                  <p className="text-xs text-muted-foreground">
                    Restricted internal customer metadata visible only to staff with customer
                    permissions.
                  </p>
                </div>
                <div className="grid gap-4 sm:grid-cols-2">
                  <div>
                    <Label htmlFor="edit-lead-source">Lead Source</Label>
                    <Input
                      id="edit-lead-source"
                      value={leadSource}
                      disabled={!canUpdateCrm}
                      onChange={(e) => setLeadSource(e.target.value)}
                      placeholder="Inbound Website, Conference, Direct Referral..."
                    />
                  </div>
                  <div>
                    <Label htmlFor="edit-account-manager">Account Manager</Label>
                    <NativeSelect
                      id="edit-account-manager"
                      value={accountManagerId}
                      disabled={!canUpdateCrm}
                      onChange={(e) => setAccountManagerId(e.target.value)}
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
                    <Label htmlFor="edit-internal-notes">Internal Notes</Label>
                    <Textarea
                      id="edit-internal-notes"
                      rows={3}
                      value={internalNotes}
                      disabled={!canUpdateCrm}
                      onChange={(e) => setInternalNotes(e.target.value)}
                      placeholder="Contract negotiation notes, key stakeholders, SLA requirements..."
                    />
                  </div>
                </div>
              </div>
            ) : null}
          </div>
        </div>

        {/* Actions */}
        <div className="flex items-center justify-end gap-3 pt-4">
          <Link
            to={`/organizations/${orgId}`}
            className={buttonVariants({ variant: "outline", size: "default" })}
          >
            Cancel
          </Link>
          <Button
            type="submit"
            variant="default"
            size="default"
            disabled={updateMutation.isPending}
          >
            {updateMutation.isPending ? (
              <>
                <Loader2 className="size-4 animate-spin" />
                Saving changes...
              </>
            ) : (
              <>
                <Check className="size-4" />
                Save Changes
              </>
            )}
          </Button>
        </div>
      </form>
    </div>
  );
}
