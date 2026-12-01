import { useQuery } from "@tanstack/react-query";
import { Plus, Trash2 } from "lucide-react";
import * as React from "react";
import { toast } from "sonner";
import { Breadcrumbs, FieldShell, PageHeader, PermissionGate, StatusBadge } from "@/components/app/Common";
import { ErrorState, InlineError } from "@/components/app/States";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Select, Textarea } from "@/components/ui/form-controls";
import { Skeleton } from "@/components/ui/skeleton";
import { useInvalidate } from "@/features/resource/ResourcePage";
import { api, errorMessage, fieldErrors } from "@/lib/api";
import { P } from "@/lib/permissions";
import { formatDateTime } from "@/lib/utils";
import { useAuth } from "@/stores/authStore";

interface Accreditation { body: string; identifier?: string | null; validUntil?: string | null }
interface Profile {
  slug: string; institutionCode: string; name: string; legalName?: string | null; institutionType: string; status: string;
  timezone: string; locale?: string | null; description?: string | null; website?: string | null; email?: string | null;
  phone?: string | null; addressLine1?: string | null; addressLine2?: string | null; city?: string | null;
  stateRegion?: string | null; postalCode?: string | null; countryCode?: string | null; accreditations: Accreditation[];
  primaryColor?: string | null; logoUrl?: string | null; version: number; updatedAt: string;
}

const TYPES = ["university", "college", "institute", "school", "other"];

type TextKey =
  | "name" | "legalName" | "institutionCode" | "description" | "email" | "phone" | "website" | "addressLine1"
  | "addressLine2" | "city" | "stateRegion" | "postalCode" | "countryCode" | "timezone" | "locale" | "primaryColor" | "logoUrl";

interface Group {
  title: string;
  description?: string;
  fields: { name: TextKey; label: string; type?: string; textarea?: boolean; hint?: string; placeholder?: string; maxLength?: number }[];
}

const GROUPS: Group[] = [
  {
    title: "Identity",
    fields: [
      { name: "name", label: "Display name", maxLength: 120 },
      { name: "legalName", label: "Legal name", maxLength: 250, hint: "Changes to legal identity are recorded in the audit history." },
      { name: "institutionCode", label: "Institution code", maxLength: 50, hint: "Letters, numbers, dot, dash or underscore." },
      { name: "description", label: "Description", textarea: true, maxLength: 2000 },
    ],
  },
  {
    title: "Contact",
    fields: [
      { name: "email", label: "Primary email", type: "email", maxLength: 254 },
      { name: "phone", label: "Primary phone", placeholder: "+91 44 1234 5678", maxLength: 40 },
      { name: "website", label: "Website", placeholder: "https://www.example.edu", hint: "Must start with https://", maxLength: 300 },
    ],
  },
  {
    title: "Address",
    fields: [
      { name: "addressLine1", label: "Address line 1", maxLength: 200 },
      { name: "addressLine2", label: "Address line 2", maxLength: 200 },
      { name: "city", label: "City", maxLength: 100 },
      { name: "stateRegion", label: "State / region", maxLength: 100 },
      { name: "postalCode", label: "Postal code", maxLength: 30 },
      { name: "countryCode", label: "Country code", placeholder: "IN", hint: "Two letters (ISO 3166-1), e.g. IN.", maxLength: 2 },
    ],
  },
  {
    title: "Regional settings",
    description: "Used as defaults for new campuses. Changing the timezone never rewrites existing timestamps.",
    fields: [
      { name: "timezone", label: "Timezone", placeholder: "Asia/Kolkata", hint: "IANA name, e.g. Asia/Kolkata.", maxLength: 64 },
      { name: "locale", label: "Locale", placeholder: "en-IN", maxLength: 20 },
    ],
  },
  {
    title: "Branding",
    description: "Logo upload is not available yet; use a link to an existing image.",
    fields: [
      { name: "primaryColor", label: "Brand colour (hex)", placeholder: "#0E7490", maxLength: 7 },
      { name: "logoUrl", label: "Logo URL", maxLength: 500 },
    ],
  },
];

const ALL_TEXT = GROUPS.flatMap((g) => g.fields.map((f) => f.name));

export function InstitutionProfilePage() {
  const invalidate = useInvalidate();
  const can = useAuth((s) => s.can);
  const canEdit = can(P.INSTITUTION_UPDATE);
  const query = useQuery({ queryKey: ["/institution/profile"], queryFn: async () => (await api.get<Profile>("/institution/profile")).data });
  const [values, setValues] = React.useState<Record<string, string>>({});
  const [type, setType] = React.useState("university");
  const [accreditations, setAccreditations] = React.useState<Accreditation[]>([]);
  const [errors, setErrors] = React.useState<Record<string, string>>({});
  const [formError, setFormError] = React.useState<string | null>(null);
  const [saving, setSaving] = React.useState(false);

  React.useEffect(() => {
    const p = query.data;
    if (!p) return;
    setValues(Object.fromEntries(ALL_TEXT.map((k) => [k, (p[k] as string | null | undefined) ?? ""])));
    setType(p.institutionType);
    setAccreditations(p.accreditations.map((a) => ({ ...a })));
  }, [query.data]);

  async function save(e: React.FormEvent) {
    e.preventDefault();
    setErrors({});
    setFormError(null);
    setSaving(true);
    try {
      await api.patch("/institution/profile", {
        ...Object.fromEntries(ALL_TEXT.map((k) => [k, (values[k] ?? "").trim()])),
        institutionType: type,
        accreditations: accreditations
          .filter((a) => a.body.trim())
          .map((a) => ({ body: a.body.trim(), identifier: a.identifier?.trim() || null, validUntil: a.validUntil || null })),
        version: query.data?.version,
      });
      invalidate("/institution/profile");
      await query.refetch();
      toast.success("Institution profile updated");
    } catch (err) {
      const mapped = fieldErrors(err);
      setErrors(mapped);
      if (Object.keys(mapped).length === 0) setFormError(errorMessage(err));
      else setFormError("Please fix the highlighted fields.");
    } finally {
      setSaving(false);
    }
  }

  const setAcc = (i: number, patch: Partial<Accreditation>) =>
    setAccreditations((list) => list.map((a, idx) => (idx === i ? { ...a, ...patch } : a)));

  return (
    <div className="space-y-5">
      <Breadcrumbs items={[{ label: "Institution" }, { label: "Profile" }]} />
      <PageHeader title="Institution profile" description="The institution's own details and regional defaults." />
      {query.isLoading ? (
        <Skeleton className="h-96 w-full" />
      ) : query.error ? (
        <ErrorState error={query.error} onRetry={() => query.refetch()} />
      ) : (
        <form onSubmit={save} className="space-y-5" noValidate>
          <Card>
            <CardHeader>
              <CardTitle>{query.data?.name}</CardTitle>
              <CardDescription>
                Platform identifier <code className="rounded bg-muted px-1.5 py-0.5 text-xs">{query.data?.slug}</code> (read-only) ·{" "}
                <StatusBadge status={query.data?.status} /> · Last updated {formatDateTime(query.data?.updatedAt)} · Version {query.data?.version}
              </CardDescription>
            </CardHeader>
          </Card>

          {GROUPS.map((group, gi) => (
            <Card key={group.title}>
              <CardHeader>
                <CardTitle>{group.title}</CardTitle>
                {group.description && <CardDescription>{group.description}</CardDescription>}
              </CardHeader>
              <CardContent className="grid gap-4 sm:grid-cols-2">
                {gi === 0 && (
                  <FieldShell id="profile-type" label="Institution type" error={errors.institutionType}>
                    <Select id="profile-type" value={type} disabled={!canEdit} onChange={(e) => setType(e.target.value)}>
                      {TYPES.map((t) => <option key={t} value={t} className="capitalize">{t[0].toUpperCase() + t.slice(1)}</option>)}
                    </Select>
                  </FieldShell>
                )}
                {group.fields.map((f) => {
                  const id = `profile-${f.name}`;
                  const common = {
                    id, value: values[f.name] ?? "", disabled: !canEdit, maxLength: f.maxLength, placeholder: f.placeholder,
                    "aria-invalid": !!errors[f.name],
                    onChange: (e: React.ChangeEvent<HTMLInputElement & HTMLTextAreaElement>) => setValues((s) => ({ ...s, [f.name]: e.target.value })),
                  };
                  return (
                    <div key={f.name} className={f.textarea ? "sm:col-span-2" : undefined}>
                      <FieldShell id={id} label={f.label} error={errors[f.name]} hint={f.hint}>
                        {f.textarea ? <Textarea {...common} /> : <Input type={f.type ?? "text"} {...common} />}
                      </FieldShell>
                    </div>
                  );
                })}
              </CardContent>
            </Card>
          ))}

          <Card>
            <CardHeader>
              <CardTitle>Accreditations</CardTitle>
              <CardDescription>Approvals and rankings, for example NAAC, NBA or AICTE. Add as many as you need.</CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              {accreditations.length === 0 && <p className="text-sm text-muted-foreground">No accreditations added.</p>}
              {accreditations.map((a, i) => (
                <div key={i} className="grid gap-3 sm:grid-cols-[1fr_1fr_11rem_auto] sm:items-end">
                  <FieldShell id={`acc-body-${i}`} label="Accrediting body">
                    <Input id={`acc-body-${i}`} value={a.body} disabled={!canEdit} maxLength={120} onChange={(e) => setAcc(i, { body: e.target.value })} />
                  </FieldShell>
                  <FieldShell id={`acc-id-${i}`} label="Grade / identifier">
                    <Input id={`acc-id-${i}`} value={a.identifier ?? ""} disabled={!canEdit} maxLength={80} onChange={(e) => setAcc(i, { identifier: e.target.value })} />
                  </FieldShell>
                  <FieldShell id={`acc-valid-${i}`} label="Valid until">
                    <Input id={`acc-valid-${i}`} type="date" value={a.validUntil ?? ""} disabled={!canEdit} onChange={(e) => setAcc(i, { validUntil: e.target.value })} />
                  </FieldShell>
                  {canEdit && (
                    <Button type="button" variant="ghost" size="icon" aria-label="Remove accreditation" onClick={() => setAccreditations((l) => l.filter((_, idx) => idx !== i))}>
                      <Trash2 />
                    </Button>
                  )}
                </div>
              ))}
              {errors.accreditations && <p role="alert" className="text-xs text-danger-text">{errors.accreditations}</p>}
              <PermissionGate permission={P.INSTITUTION_UPDATE}>
                <Button type="button" variant="outline" size="sm" onClick={() => setAccreditations((l) => [...l, { body: "" }])}>
                  <Plus /> Add accreditation
                </Button>
              </PermissionGate>
            </CardContent>
          </Card>

          <div className="space-y-3">
            <InlineError message={formError} />
            <PermissionGate permission={P.INSTITUTION_UPDATE}>
              <Button type="submit" loading={saving}>
                Save profile
              </Button>
            </PermissionGate>
          </div>
        </form>
      )}
    </div>
  );
}
