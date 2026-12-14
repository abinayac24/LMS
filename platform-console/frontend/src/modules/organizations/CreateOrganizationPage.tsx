import { useMutation } from "@tanstack/react-query";
import { ArrowLeft, Check, ExternalLink, Info, Loader2 } from "lucide-react";
import type React from "react";
import { useRef, useState } from "react";
import { Link, useBlocker, useNavigate } from "react-router";

import {
  createOrganization,
  type CreateOrganizationPayload,
  type CreateOrganizationResponse,
  type OrganizationType,
} from "@/api/platform";
import { useAuth } from "@/auth/AuthProvider";
import { can } from "@/auth/permissions";
import { ConfirmDialog } from "@/components/shared/ConfirmDialog";
import { useNotify } from "@/components/shared/Notifications";
import { PageHeader } from "@/components/shared/PageHeader";
import { describeError } from "@/components/shared/States";
import { Button, buttonVariants } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Checkbox, NativeSelect, Textarea } from "@/components/ui/primitives";
import { newIdempotencyKey } from "@/lib/idempotency";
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

export function CreateOrganizationPage() {
  const navigate = useNavigate();
  const notify = useNotify();
  const { permissions } = useAuth();
  const canCrm = can(permissions, "customer.create");
  const canChoosePlan = can(permissions, "plan.update") && can(permissions, "plan.view");

  // Client idempotency key: kept constant across retries of the same submission
  const [idempotencyKey] = useState<string>(() => newIdempotencyKey());
  const [isSubmittedSuccess, setIsSubmittedSuccess] = useState(false);
  // Set synchronously before navigating: state would still be stale inside the blocker.
  const createdRef = useRef(false);
  const [invitationNotice, setInvitationNotice] = useState<
    CreateOrganizationResponse["invitation"] | null
  >(null);

  // Form Fields State
  const [name, setName] = useState("");
  const [code, setCode] = useState("");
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

  const [adminFullName, setAdminFullName] = useState("");
  const [adminEmail, setAdminEmail] = useState("");
  const [leadSource, setLeadSource] = useState("");
  const [internalNotes, setInternalNotes] = useState("");

  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});

  // Dirty check: True if any field has been touched
  const isDirty =
    !isSubmittedSuccess &&
    Boolean(
      name ||
      code ||
      website ||
      description ||
      legalName ||
      registrationNumber ||
      taxId ||
      regLine1 ||
      regCity ||
      regPostalCode ||
      country ||
      primaryName ||
      primaryEmail ||
      adminFullName ||
      adminEmail ||
      leadSource ||
      internalNotes,
    );

  // Blocker for unsaved changes
  const blocker = useBlocker(
    ({ currentLocation, nextLocation }) =>
      isDirty && !createdRef.current && currentLocation.pathname !== nextLocation.pathname,
  );

  const createMutation = useMutation({
    mutationFn: (payload: CreateOrganizationPayload) => createOrganization(payload, idempotencyKey),
    onSuccess: (data) => {
      createdRef.current = true;
      setIsSubmittedSuccess(true);
      notify({
        tone: "success",
        title: "Organization created",
        description: `Organization "${data.organization.name}" was successfully created.`,
      });
      if (data.entitlements_pushed === false) {
        notify({
          tone: "error",
          title: "Plan saved, not yet applied",
          description:
            "The plan was recorded, but the institution service could not be reached. Use Apply on the Plans page to send it again.",
        });
      }
      if (data.invitation.email_queued === false) {
        setInvitationNotice(data.invitation);
      } else {
        navigate("/organizations");
      }
    },
    onError: (err: unknown) => {
      const desc = describeError(err);
      notify({
        tone: "error",
        title: "Failed to create organization",
        description: desc,
      });
    },
  });

  const validate = (): boolean => {
    const errors: Record<string, string> = {};
    if (!name.trim()) errors.name = "Organization name is required";
    if (!code.trim()) {
      errors.code = "Organization code is required";
    } else if (!/^[A-Z0-9_-]{2,32}$/.test(code.trim().toUpperCase())) {
      errors.code = "Code must be 2-32 characters: uppercase letters, digits, '_' or '-'";
    }

    const mw = Number.parseInt(maxCampuses, 10);
    if (Number.isNaN(mw) || mw < 1) {
      errors.maxCampuses = "Max campuses must be a positive integer";
    }

    if (!billingCurrency.trim() || billingCurrency.trim().length !== 3) {
      errors.billingCurrency = "Billing currency must be a 3-letter ISO code (e.g. USD)";
    }

    if (!adminFullName.trim()) errors.adminFullName = "Admin full name is required";
    if (!adminEmail.trim()) {
      errors.adminEmail = "Admin email is required";
    } else if (!adminEmail.includes("@")) {
      errors.adminEmail = "Enter a valid email address";
    }

    if (primaryEmail.trim() && !primaryEmail.includes("@")) {
      errors.primaryEmail = "Enter a valid email address";
    }
    if (billContactEmail.trim() && !billContactEmail.includes("@")) {
      errors.billContactEmail = "Enter a valid email address";
    }

    setFieldErrors(errors);
    return Object.keys(errors).length === 0;
  };

  const handleSubmit = (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (!validate() || createMutation.isPending) return;

    const payload: CreateOrganizationPayload = {
      name: name.trim(),
      code: code.trim().toUpperCase(),
      type,
      max_campuses: Number.parseInt(maxCampuses, 10) || 1,
      billing_currency: billingCurrency.trim().toUpperCase(),
      timezone: timezone.trim() || "UTC",
      locale: locale.trim() || "en",
      date_format: dateFormat,
      website: website.trim() || undefined,
      description: description.trim() || undefined,
      legal_name: legalName.trim() || undefined,
      registration_number: registrationNumber.trim() || undefined,
      tax_id: taxId.trim() || undefined,
      country: country.trim() || undefined,
      registered_address_line1: regLine1.trim() || undefined,
      registered_address_line2: regLine2.trim() || undefined,
      registered_city: regCity.trim() || undefined,
      registered_state: regState.trim() || undefined,
      registered_postal_code: regPostalCode.trim() || undefined,
      primary_contact_name: primaryName.trim() || undefined,
      primary_contact_designation: primaryDesignation.trim() || undefined,
      primary_contact_email: primaryEmail.trim() || undefined,
      primary_contact_phone: primaryPhone.trim() || undefined,
      primary_contact_alternate_phone: primaryAltPhone.trim() || undefined,
      billing_same_as_registered: billingSameAsRegistered,
      billing_contact_name: billContactName.trim() || undefined,
      billing_contact_email: billContactEmail.trim() || undefined,
      billing_contact_phone: billContactPhone.trim() || undefined,
      admin_full_name: adminFullName.trim(),
      admin_email: adminEmail.trim().toLowerCase(),
    };

    if (!billingSameAsRegistered) {
      payload.billing_address_line1 = billLine1.trim() || undefined;
      payload.billing_address_line2 = billLine2.trim() || undefined;
      payload.billing_city = billCity.trim() || undefined;
      payload.billing_state = billState.trim() || undefined;
      payload.billing_postal_code = billPostalCode.trim() || undefined;
      payload.billing_country = billCountry.trim() || undefined;
    }

    if (canChoosePlan && planId) payload.plan_id = planId;

    if (canCrm) {
      if (leadSource.trim()) payload.lead_source = leadSource.trim();
      if (internalNotes.trim()) payload.internal_notes = internalNotes.trim();
    }

    createMutation.mutate(payload);
  };

  return (
    <div className="space-y-6 pb-12">
      <ConfirmDialog
        open={blocker.state === "blocked"}
        onOpenChange={(open) => {
          if (!open) blocker.reset?.();
        }}
        title="Unsaved changes"
        description="You have unsaved changes in this organization form. Leaving will discard them."
        confirmLabel="Leave page"
        destructive
        onConfirm={() => blocker.proceed?.()}
      />

      <div className="flex items-center gap-4">
        <Link to="/organizations" className={buttonVariants({ variant: "ghost", size: "sm" })}>
          <ArrowLeft className="size-4" />
          Back to organizations
        </Link>
      </div>

      <PageHeader
        title="Create Organization"
        description="Provision a customer tenant organization and send an invitation to its initial administrator."
      />

      {invitationNotice ? (
        <div className="rounded-lg border border-warning/30 bg-warning/10 p-5 text-foreground">
          <div className="flex items-start gap-3">
            <Info className="mt-0.5 size-5 shrink-0 text-warning" />
            <div className="space-y-2">
              <h3 className="font-semibold text-foreground">
                Organization created, but invitation email was not queued
              </h3>
              <p className="text-sm text-muted-foreground">
                The organization was created successfully, but the invitation email could not be
                delivered automatically because outgoing mail is not configured.
              </p>
              <div className="pt-2">
                <Link
                  to="/platform-users/invitations"
                  className={buttonVariants({ variant: "default", size: "sm" })}
                >
                  View Invitations & Resend
                  <ExternalLink className="size-3.5" />
                </Link>
              </div>
            </div>
          </div>
        </div>
      ) : null}

      <form onSubmit={handleSubmit} className="space-y-8">
        {/* SECTION 1: Basic Information */}
        <div className="rounded-xl border border-border bg-card p-6 shadow-xs">
          <div className="mb-4 border-b border-border pb-3">
            <h2 className="text-base font-semibold text-foreground">1. Basic Information</h2>
            <p className="text-xs text-muted-foreground">General identification and limits.</p>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <Label htmlFor="org-name">Organization Name *</Label>
              <Input
                id="org-name"
                value={name}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => setName(e.target.value)}
                placeholder="Acme University"
                aria-invalid={Boolean(fieldErrors.name)}
              />
              {fieldErrors.name ? (
                <p className="mt-1 text-xs text-danger">{fieldErrors.name}</p>
              ) : null}
            </div>

            <div>
              <Label htmlFor="org-code">Organization Code *</Label>
              <Input
                id="org-code"
                value={code}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) =>
                  setCode(e.target.value.toUpperCase())
                }
                placeholder="ACME_UNI"
                className="font-mono uppercase"
                aria-invalid={Boolean(fieldErrors.code)}
              />
              <p className="mt-1 text-xs text-muted-foreground">
                2-32 characters: uppercase letters, digits, "_" or "-"
              </p>
              {fieldErrors.code ? (
                <p className="mt-1 text-xs text-danger">{fieldErrors.code}</p>
              ) : null}
            </div>

            <div>
              <Label htmlFor="org-type">Organization Type</Label>
              <NativeSelect
                id="org-type"
                value={type}
                onChange={(e: React.ChangeEvent<HTMLSelectElement>) =>
                  setType(e.target.value as OrganizationType)
                }
                aria-label="Organization Type"
              >
                {TYPE_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </NativeSelect>
            </div>

            <div>
              <Label htmlFor="org-max-campuses">Max Campuses *</Label>
              <Input
                id="org-max-campuses"
                type="number"
                min="1"
                value={maxCampuses}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) =>
                  setMaxCampuses(e.target.value)
                }
              />
              {fieldErrors.maxCampuses ? (
                <p className="mt-1 text-xs text-danger">{fieldErrors.maxCampuses}</p>
              ) : null}
            </div>

            {canChoosePlan ? (
              <PlanSelect
                id="org-plan"
                value={planId}
                onChange={setPlanId}
                noneLabel="No plan (no restrictions)"
                hint="The institution gets this plan's features and limits, and its term starts now."
              />
            ) : null}

            <div>
              <Label htmlFor="org-website">Website URL</Label>
              <Input
                id="org-website"
                type="url"
                value={website}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => setWebsite(e.target.value)}
                placeholder="https://example.com"
              />
            </div>

            <div className="sm:col-span-2">
              <Label htmlFor="org-description">Description</Label>
              <Textarea
                id="org-description"
                rows={2}
                value={description}
                onChange={(e: React.ChangeEvent<HTMLTextAreaElement>) =>
                  setDescription(e.target.value)
                }
                placeholder="Brief summary of the organization..."
              />
            </div>
          </div>
        </div>

        {/* SECTION 2: Localization & Formatting */}
        <div className="rounded-xl border border-border bg-card p-6 shadow-xs">
          <div className="mb-4 border-b border-border pb-3">
            <h2 className="text-base font-semibold text-foreground">
              2. Localization & Formatting
            </h2>
            <p className="text-xs text-muted-foreground">
              Date formatting, timezone, and language.
            </p>
          </div>
          <div className="grid gap-4 sm:grid-cols-3">
            <div>
              <Label htmlFor="org-timezone">Timezone</Label>
              <Input
                id="org-timezone"
                value={timezone}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => setTimezone(e.target.value)}
                placeholder="UTC"
              />
              <p className="mt-1 text-xs text-muted-foreground">
                Valid IANA timezone (e.g. America/New_York)
              </p>
            </div>

            <div>
              <Label htmlFor="org-locale">Locale</Label>
              <Input
                id="org-locale"
                value={locale}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => setLocale(e.target.value)}
                placeholder="en"
              />
            </div>

            <div>
              <Label htmlFor="org-date-format">Date Format</Label>
              <NativeSelect
                id="org-date-format"
                value={dateFormat}
                onChange={(e: React.ChangeEvent<HTMLSelectElement>) =>
                  setDateFormat(e.target.value as "YYYY-MM-DD" | "DD/MM/YYYY" | "MM/DD/YYYY")
                }
                aria-label="Date Format"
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

        {/* SECTION 3: Legal & Tax */}
        <div className="rounded-xl border border-border bg-card p-6 shadow-xs">
          <div className="mb-4 border-b border-border pb-3">
            <h2 className="text-base font-semibold text-foreground">3. Legal & Tax</h2>
            <p className="text-xs text-muted-foreground">Registered entity credentials.</p>
          </div>
          <div className="grid gap-4 sm:grid-cols-3">
            <div>
              <Label htmlFor="org-legal-name">Legal Entity Name</Label>
              <Input
                id="org-legal-name"
                value={legalName}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => setLegalName(e.target.value)}
                placeholder="Acme Education Inc."
              />
            </div>
            <div>
              <Label htmlFor="org-registration-number">Registration Number</Label>
              <Input
                id="org-registration-number"
                value={registrationNumber}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) =>
                  setRegistrationNumber(e.target.value)
                }
                placeholder="REG-12345"
              />
            </div>
            <div>
              <Label htmlFor="org-tax-id">Tax ID / VAT</Label>
              <Input
                id="org-tax-id"
                value={taxId}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => setTaxId(e.target.value)}
                placeholder="TAX-98765"
              />
            </div>
          </div>
        </div>

        {/* SECTION 4: Registered Address */}
        <div className="rounded-xl border border-border bg-card p-6 shadow-xs">
          <div className="mb-4 border-b border-border pb-3">
            <h2 className="text-base font-semibold text-foreground">4. Registered Address</h2>
            <p className="text-xs text-muted-foreground">Primary legal headquarters address.</p>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="sm:col-span-2">
              <Label htmlFor="org-reg-line1">Address Line 1</Label>
              <Input
                id="org-reg-line1"
                value={regLine1}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => setRegLine1(e.target.value)}
                placeholder="100 Market St"
              />
            </div>
            <div className="sm:col-span-2">
              <Label htmlFor="org-reg-line2">Address Line 2</Label>
              <Input
                id="org-reg-line2"
                value={regLine2}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => setRegLine2(e.target.value)}
                placeholder="Suite 500"
              />
            </div>
            <div>
              <Label htmlFor="org-reg-city">City</Label>
              <Input
                id="org-reg-city"
                value={regCity}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => setRegCity(e.target.value)}
                placeholder="San Francisco"
              />
            </div>
            <div>
              <Label htmlFor="org-reg-state">State / Province</Label>
              <Input
                id="org-reg-state"
                value={regState}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => setRegState(e.target.value)}
                placeholder="CA"
              />
            </div>
            <div>
              <Label htmlFor="org-reg-postal">Postal Code</Label>
              <Input
                id="org-reg-postal"
                value={regPostalCode}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) =>
                  setRegPostalCode(e.target.value)
                }
                placeholder="94105"
              />
            </div>
            <div>
              <Label htmlFor="org-reg-country">Country</Label>
              <Input
                id="org-reg-country"
                value={country}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => setCountry(e.target.value)}
                placeholder="United States"
              />
            </div>
          </div>
        </div>

        {/* SECTION 5: Primary Contact */}
        <div className="rounded-xl border border-border bg-card p-6 shadow-xs">
          <div className="mb-4 border-b border-border pb-3">
            <h2 className="text-base font-semibold text-foreground">5. Primary Contact</h2>
            <p className="text-xs text-muted-foreground">Main organizational representative.</p>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <Label htmlFor="org-prim-name">Contact Name</Label>
              <Input
                id="org-prim-name"
                value={primaryName}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) =>
                  setPrimaryName(e.target.value)
                }
                placeholder="Alice Smith"
              />
            </div>
            <div>
              <Label htmlFor="org-prim-designation">Designation</Label>
              <Input
                id="org-prim-designation"
                value={primaryDesignation}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) =>
                  setPrimaryDesignation(e.target.value)
                }
                placeholder="Head of Operations"
              />
            </div>
            <div>
              <Label htmlFor="org-prim-email">Contact Email</Label>
              <Input
                id="org-prim-email"
                type="email"
                value={primaryEmail}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) =>
                  setPrimaryEmail(e.target.value)
                }
                placeholder="alice@example.com"
              />
              {fieldErrors.primaryEmail ? (
                <p className="mt-1 text-xs text-danger">{fieldErrors.primaryEmail}</p>
              ) : null}
            </div>
            <div>
              <Label htmlFor="org-prim-phone">Phone Number</Label>
              <Input
                id="org-prim-phone"
                type="tel"
                value={primaryPhone}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) =>
                  setPrimaryPhone(e.target.value)
                }
                placeholder="+1-555-0100"
              />
            </div>
            <div>
              <Label htmlFor="org-prim-alt-phone">Alternate Phone</Label>
              <Input
                id="org-prim-alt-phone"
                type="tel"
                value={primaryAltPhone}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) =>
                  setPrimaryAltPhone(e.target.value)
                }
                placeholder="+1-555-0101"
              />
            </div>
          </div>
        </div>

        {/* SECTION 6: Billing & Currency */}
        <div className="rounded-xl border border-border bg-card p-6 shadow-xs">
          <div className="mb-4 border-b border-border pb-3">
            <h2 className="text-base font-semibold text-foreground">6. Billing & Currency</h2>
            <p className="text-xs text-muted-foreground">
              Invoicing details and currency configuration.
            </p>
          </div>
          <div className="grid gap-4 sm:grid-cols-3">
            <div>
              <Label htmlFor="org-currency">Billing Currency *</Label>
              <Input
                id="org-currency"
                value={billingCurrency}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) =>
                  setBillingCurrency(e.target.value.toUpperCase())
                }
                placeholder="USD"
                className="font-mono uppercase"
              />
              <p className="mt-1 text-xs text-muted-foreground">3-letter ISO currency code</p>
              {fieldErrors.billingCurrency ? (
                <p className="mt-1 text-xs text-danger">{fieldErrors.billingCurrency}</p>
              ) : null}
            </div>

            <div className="sm:col-span-3">
              <label className="flex items-center gap-2 cursor-pointer pt-2">
                <Checkbox
                  checked={billingSameAsRegistered}
                  onChange={(e: React.ChangeEvent<HTMLInputElement>) =>
                    setBillingSameAsRegistered(e.target.checked)
                  }
                />
                <span className="text-sm font-medium text-foreground">
                  Billing address is the same as registered address
                </span>
              </label>
            </div>

            {!billingSameAsRegistered ? (
              <div className="sm:col-span-3 grid gap-4 sm:grid-cols-2 rounded-lg border border-border bg-muted/20 p-4">
                <div className="sm:col-span-2">
                  <Label htmlFor="org-bill-line1">Billing Address Line 1</Label>
                  <Input
                    id="org-bill-line1"
                    value={billLine1}
                    onChange={(e: React.ChangeEvent<HTMLInputElement>) =>
                      setBillLine1(e.target.value)
                    }
                    placeholder="200 Billing Ave"
                  />
                </div>
                <div className="sm:col-span-2">
                  <Label htmlFor="org-bill-line2">Billing Address Line 2</Label>
                  <Input
                    id="org-bill-line2"
                    value={billLine2}
                    onChange={(e: React.ChangeEvent<HTMLInputElement>) =>
                      setBillLine2(e.target.value)
                    }
                    placeholder="Floor 4"
                  />
                </div>
                <div>
                  <Label htmlFor="org-bill-city">City</Label>
                  <Input
                    id="org-bill-city"
                    value={billCity}
                    onChange={(e: React.ChangeEvent<HTMLInputElement>) =>
                      setBillCity(e.target.value)
                    }
                  />
                </div>
                <div>
                  <Label htmlFor="org-bill-state">State / Province</Label>
                  <Input
                    id="org-bill-state"
                    value={billState}
                    onChange={(e: React.ChangeEvent<HTMLInputElement>) =>
                      setBillState(e.target.value)
                    }
                  />
                </div>
                <div>
                  <Label htmlFor="org-bill-postal">Postal Code</Label>
                  <Input
                    id="org-bill-postal"
                    value={billPostalCode}
                    onChange={(e: React.ChangeEvent<HTMLInputElement>) =>
                      setBillPostalCode(e.target.value)
                    }
                  />
                </div>
                <div>
                  <Label htmlFor="org-bill-country">Country</Label>
                  <Input
                    id="org-bill-country"
                    value={billCountry}
                    onChange={(e: React.ChangeEvent<HTMLInputElement>) =>
                      setBillCountry(e.target.value)
                    }
                  />
                </div>
              </div>
            ) : null}

            <div>
              <Label htmlFor="org-bill-contact-name">Billing Contact Name</Label>
              <Input
                id="org-bill-contact-name"
                value={billContactName}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) =>
                  setBillContactName(e.target.value)
                }
                placeholder="Bob Billing"
              />
            </div>
            <div>
              <Label htmlFor="org-bill-contact-email">Billing Contact Email</Label>
              <Input
                id="org-bill-contact-email"
                type="email"
                value={billContactEmail}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) =>
                  setBillContactEmail(e.target.value)
                }
                placeholder="billing@example.com"
              />
              {fieldErrors.billContactEmail ? (
                <p className="mt-1 text-xs text-danger">{fieldErrors.billContactEmail}</p>
              ) : null}
            </div>
            <div>
              <Label htmlFor="org-bill-contact-phone">Billing Contact Phone</Label>
              <Input
                id="org-bill-contact-phone"
                type="tel"
                value={billContactPhone}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) =>
                  setBillContactPhone(e.target.value)
                }
                placeholder="+1-555-0102"
              />
            </div>
          </div>
        </div>

        {/* SECTION 7: Initial Administrator & CRM */}
        <div className="rounded-xl border border-border bg-card p-6 shadow-xs">
          <div className="mb-4 border-b border-border pb-3">
            <h2 className="text-base font-semibold text-foreground">
              7. Initial Administrator & Customer Details
            </h2>
            <p className="text-xs text-muted-foreground">
              Invitation recipient and optional internal customer notes.
            </p>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <Label htmlFor="org-admin-name">Admin Full Name *</Label>
              <Input
                id="org-admin-name"
                value={adminFullName}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) =>
                  setAdminFullName(e.target.value)
                }
                placeholder="Jane Doe"
                aria-invalid={Boolean(fieldErrors.adminFullName)}
              />
              {fieldErrors.adminFullName ? (
                <p className="mt-1 text-xs text-danger">{fieldErrors.adminFullName}</p>
              ) : null}
            </div>

            <div>
              <Label htmlFor="org-admin-email">Admin Email *</Label>
              <Input
                id="org-admin-email"
                type="email"
                value={adminEmail}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => setAdminEmail(e.target.value)}
                placeholder="admin@example.com"
                aria-invalid={Boolean(fieldErrors.adminEmail)}
              />
              <p className="mt-1 text-xs text-muted-foreground">
                An invitation token will be generated for this email.
              </p>
              {fieldErrors.adminEmail ? (
                <p className="mt-1 text-xs text-danger">{fieldErrors.adminEmail}</p>
              ) : null}
            </div>

            {/* Internal CRM Section: Rendered ONLY if the user holds customer.create */}
            {canCrm ? (
              <div className="sm:col-span-2 pt-4 border-t border-border mt-2 space-y-4">
                <div>
                  <h3 className="text-sm font-semibold text-foreground">
                    Internal Customer Info (CRM)
                  </h3>
                  <p className="text-xs text-muted-foreground">
                    Restricted internal metadata visible only to staff with customer permissions.
                  </p>
                </div>
                <div>
                  <Label htmlFor="org-lead-source">Lead Source</Label>
                  <Input
                    id="org-lead-source"
                    value={leadSource}
                    onChange={(e: React.ChangeEvent<HTMLInputElement>) =>
                      setLeadSource(e.target.value)
                    }
                    placeholder="Inbound Website, Conference, Direct Referral..."
                  />
                </div>
                <div>
                  <Label htmlFor="org-internal-notes">Internal Notes</Label>
                  <Textarea
                    id="org-internal-notes"
                    rows={3}
                    value={internalNotes}
                    onChange={(e: React.ChangeEvent<HTMLTextAreaElement>) =>
                      setInternalNotes(e.target.value)
                    }
                    placeholder="Contract negotiation notes, key stakeholders, SLA requirements..."
                  />
                </div>
              </div>
            ) : null}
          </div>
        </div>

        {/* Submit Actions */}
        <div className="flex items-center justify-end gap-3 pt-4">
          <Link
            to="/organizations"
            className={buttonVariants({ variant: "outline", size: "default" })}
          >
            Cancel
          </Link>
          <Button
            type="submit"
            variant="default"
            size="default"
            disabled={createMutation.isPending}
          >
            {createMutation.isPending ? (
              <>
                <Loader2 className="size-4 animate-spin" />
                Creating organization...
              </>
            ) : (
              <>
                <Check className="size-4" />
                Create Organization
              </>
            )}
          </Button>
        </div>
      </form>
    </div>
  );
}
